"""Bounded source adapters for the work feed. All source operations are reads."""
from __future__ import annotations

import copy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import threading
import time
import uuid

from git_metrics import _Git, _git_capabilities, _worktree, parse_numstat, GitError
from github_auth import API_ROOT, GitHubAuthError, _request_json
from public_repositories import public_url
from native_backlogs import discover
from work_feed import EvidenceStore, THRESHOLDS, digest, encoded, instant, iso, day_window

SHA = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")
MAX_FILE = 8 * 1024 * 1024


def options(raw, base):
    raw = {} if raw is None else raw
    if not isinstance(raw, dict) or set(raw) - {"enabled", "github", "journal", "task_sources", "thresholds", "discover_tasks"}:
        raise ValueError("Invalid work_feed configuration")
    result = {"enabled": True, "github": True, "journal": str(Path.home() / ".codex/audit/development-provenance.jsonl"),
              "task_sources": [], "discover_tasks": True, "thresholds": dict(THRESHOLDS), **raw}
    if any(type(result[k]) is not bool for k in ("enabled", "github", "discover_tasks")):
        raise ValueError("work_feed enabled/github must be booleans")
    thresholds = result["thresholds"]
    if not isinstance(thresholds, dict) or set(thresholds) - THRESHOLDS.keys() or any(type(v) is not int or not 1 <= v <= 31536000 for v in thresholds.values()):
        raise ValueError("work_feed thresholds must be integer seconds from 1 to 31536000")
    result["thresholds"] = {**THRESHOLDS, **thresholds}
    if result["journal"] is not None:
        if not isinstance(result["journal"], str) or not result["journal"]:
            raise ValueError("work_feed journal must be a path or null")
        result["journal"] = str((base / Path(result["journal"]).expanduser()).resolve())
    if not isinstance(result["task_sources"], list) or len(result["task_sources"]) > 100:
        raise ValueError("work_feed task_sources must be a bounded list")
    seen = set()
    for task in result["task_sources"]:
        required = {"id", "path", "repository", "fields", "states"}
        if not isinstance(task, dict) or not required <= task.keys() or set(task) - required - {"records_key", "history_complete_since"}:
            raise ValueError("Task adapters require id, path, repository, fields and states")
        if any(not isinstance(task[k], str) or not task[k] for k in ("id", "path", "repository")) or task["id"] in seen:
            raise ValueError("Task adapter identities must be unique nonempty strings")
        seen.add(task["id"])
        if not isinstance(task["fields"], dict) or not {"id", "state", "updated_at"} <= task["fields"].keys() or any(not isinstance(v, str) for v in task["fields"].values()):
            raise ValueError("Task field mappings must include native id, state and updated_at")
        if not isinstance(task["states"], dict) or any(v not in ("active", "paused", "blocked", "closed") for v in task["states"].values()):
            raise ValueError("Task states must map explicitly to active, paused, blocked or closed")
        task["path"] = str((base / Path(task["path"]).expanduser()).resolve())
    return result


def source(key, now, *, status="ok", reason="", remote=False, **extra):
    return {"id": key, "status": status, "observed_at": iso(now) if status in ("ok", "partial") else None,
            "attempted_at": iso(now),
            "last_success_at": iso(now) if status == "ok" else None,
            "freshness_seconds": 900 if remote else 120, "reason": reason, **extra}


def repository_key(repo):
    return (repo.get("github_url") or repo.get("url") or "local:" + str(repo["id"])).lower()


def fingerprint(tree):
    """Hash changed contents, not mtimes. Do not follow symlinks/reparse paths."""
    root = Path(tree["path"]).resolve()
    git = _Git(root, _git_capabilities()[1])
    hasher = hashlib.sha256()
    hasher.update(str(tree.get("head")).encode())
    hasher.update(git.run("diff", "--cached", "--raw", "--no-ext-diff", "--no-textconv", "--abbrev=64", "-z", "--", limit=MAX_FILE))
    budget = 32 * 1024 * 1024
    for item in tree.get("files", []):
        hasher.update(encoded({k: item.get(k) for k in ("path", "old_path", "kind", "index", "worktree")}).encode())
        path = root / item["path"]
        if not path.resolve().is_relative_to(root):
            raise ValueError("Changed path leaves the observed worktree")
        for parent in [path, *path.parents]:
            if parent == root:
                break
            if parent.is_symlink() or (hasattr(parent, "is_junction") and parent.is_junction()):
                raise ValueError("Symlink/reparse content is not followed")
        try:
            before = path.stat()
        except FileNotFoundError:
            hasher.update(b"deleted")
            continue
        if not stat.S_ISREG(before.st_mode) or before.st_size > MAX_FILE or before.st_size > budget:
            raise ValueError("Content fingerprint exceeds safe file/byte bounds")
        with path.open("rb") as stream:
            data = stream.read(min(MAX_FILE, budget) + 1)
        after = path.stat()
        if len(data) != before.st_size or (before.st_mtime_ns, before.st_ctime_ns, before.st_ino) != (after.st_mtime_ns, after.st_ctime_ns, after.st_ino):
            raise ValueError("File changed during content observation")
        budget -= len(data)
        hasher.update(data)
    check = _worktree(git, {"branch": tree.get("branch"), "HEAD": tree.get("head")}, ())
    if check.get("fingerprint") != tree.get("fingerprint"):
        raise ValueError("Working state changed during feed observation")
    return hasher.hexdigest()


def compare_loc(path, baseline, target, excludes):
    if not baseline or not target or not SHA.fullmatch(baseline) or not SHA.fullmatch(target):
        return None
    git = _Git(Path(path), _git_capabilities()[1])
    return parse_numstat(git.run("diff", "--numstat", "-z", "--find-renames", "-l1000", "--no-ext-diff",
                                 "--no-textconv", "--ignore-submodules=dirty", baseline, target, "--"), excludes)


def local_records(repo, store, now, zone):
    key = repository_key(repo)
    sid = "git:" + str(repo["id"])
    observed = repo.get("collected_at")
    src = source(sid, now, status="ok" if repo.get("status") in ("ok", "partial") else "unknown",
                 repo_id=key, observed_at=observed, last_success_at=observed if repo.get("status") in ("ok", "partial") else None)
    rows, events, loc = [], [], []
    for tree in repo.get("worktrees", []):
        limitations, revision = [], None
        try:
            revision = fingerprint(tree) if tree.get("status") == "ok" else None
        except (OSError, ValueError, GitError):
            limitations.append("Content fingerprint unavailable or inconsistent")
        entity = sid + ":worktree:" + digest(tree["path"])
        rows.append({"id": entity, "repo_id": key, "repository_id": repo["id"], "title": repo["name"] + " / " + (tree.get("branch") or tree["path"]),
                     "kind": "worktree", "source_id": sid, "authority": "local Git", "observed_at": observed,
                     "revision": revision, "complete": revision is not None, "state": "dirty" if tree.get("dirty") else "clean",
                     "active": tree.get("dirty"), "evidence": [tree["path"], tree.get("head"), revision], "limitations": limitations})
        for layer, label in (("staged", "HEAD → index"), ("unstaged", "index → tracked working files"), ("net", "HEAD → tracked working files")):
            value = (tree.get("loc") or {}).get(layer)
            loc.append({"repo_id": key, "entity_id": entity, "measure": layer, "baseline": tree.get("head") if layer != "unstaged" else "index:" + str(revision),
                        "target": revision, "comparison": label, "values": value,
                        "status": "ok" if value is not None else "unknown", "observed_at": observed,
                        "exclusions": repo.get("exclude_globs", []), "metric_version": 1,
                        "limitations": ["Untracked files excluded", "Binary files have no numeric LOC", *tree.get("errors", [])]})
    for commit in (repo.get("history") or {}).get("events", []):
        events.append({"id": "commit:" + key + ":" + commit["sha"], "repo_id": key, "category": "commit",
                       "occurred_at": iso(datetime.fromtimestamp(commit["epoch"], timezone.utc)), "source_id": sid, "evidence": [commit["sha"]]})
    if repo.get("common_dir"):
        day = day_window(now, zone)[0]
        prior = store.baseline("daily:" + str(repo["id"]), day)
        value, limitation = None, "No prior complete daily baseline"
        try:
            if prior:
                value = compare_loc(repo["path"], prior["sha"], repo.get("head"), repo.get("exclude_globs", []))
                limitation = "" if value is not None else "Baseline or target unavailable"
        except (GitError, OSError, ValueError):
            limitation = "Baseline objects unavailable; no fetch attempted"
        loc.append({"repo_id": key, "measure": "daily", "baseline": prior.get("sha") if prior else None,
                    "baseline_observed_at": prior.get("observed_at") if prior else None,
                    "target": repo.get("head"), "values": value, "status": "ok" if value is not None else "unknown",
                    "observed_at": observed, "exclusions": repo.get("exclude_globs", []), "metric_version": 1,
                    "limitations": [limitation] if limitation else []})
        if repo.get("source_status", {}).get("history") == "ok" and repo.get("head"):
            store.baseline("daily:" + str(repo["id"]), day, {"sha": repo["head"], "observed_at": observed})
        for branch in repo.get("branches", []):
            value, baseline = None, None
            try:
                if repo.get("head"):
                    git = _Git(Path(repo["path"]), _git_capabilities()[1])
                    baseline = git.run("merge-base", repo["head"], branch["sha"], allow=(0, 1)).decode().strip() or None
                    value = compare_loc(repo["path"], baseline, branch["sha"], repo.get("exclude_globs", []))
            except (GitError, OSError, ValueError):
                pass
            loc.append({"repo_id": key, "measure": "branch", "branch": branch["name"], "baseline": baseline,
                        "target": branch["sha"], "values": value, "status": "ok" if value is not None else "unknown",
                        "comparison_ref": repo.get("ref"), "observed_at": observed, "metric_version": 1,
                        "exclusions": repo.get("exclude_globs", [])})
    history_source = source(sid + ":history", now, status=repo.get("source_status", {}).get("history", "unknown"),
                            repo_id=key, observed_at=(repo.get("history") or {}).get("collected_at", observed),
                            reason="Selected-ref commit history; truncated/shallow data is partial")
    return rows, events, [src, history_source], loc


def _field(record, dotted):
    value = record
    for part in dotted.split("."):
        value = value.get(part) if isinstance(value, dict) else None
    return value


def task_records(adapter, repositories, now):
    sid = "task:" + adapter["id"]
    configured_repository = adapter["repository"]
    if Path(configured_repository).is_absolute():
        configured_repository = str(Path(configured_repository).resolve())
    key = next((repository_key(r) for r in repositories if configured_repository in (r.get("path"), r.get("id"), r.get("github_url"), r.get("url"))), None)
    rows, events = [], []
    try:
        if not key:
            raise ValueError("Configured task repository is not observed")
        with Path(adapter["path"]).open("rb") as stream:
            raw = stream.read(MAX_FILE + 1)
        if len(raw) > MAX_FILE:
            raise ValueError("Task source exceeds 8 MiB")
        payload = json.loads(raw)
        records = _field(payload, adapter["records_key"]) if adapter.get("records_key") else payload
        if not isinstance(records, list) or len(records) > 10000:
            raise ValueError("Task adapter requires a bounded JSON array")
        seen = set()
        for record in records:
            mapped = {k: _field(record, v) for k, v in adapter["fields"].items()}
            native = mapped.get("id")
            if not isinstance(native, (str, int)) or isinstance(native, bool) or str(native) in seen:
                raise ValueError("Missing or duplicate native task identity")
            seen.add(str(native))
            entity = sid + ":" + str(native)
            state = adapter["states"].get(str(mapped.get("state")))
            activity = mapped.get("last_activity_at")
            row = {"id": entity, "repo_id": key, "kind": "task", "source_id": sid, "authority": adapter["id"],
                   "title": str(mapped.get("title") or native)[:300], "state": state or "unknown", "native_state": mapped.get("state"),
                   "active": state in ("active", "blocked") if state else None, "observed_at": iso(now),
                   "revision": digest([state, activity]), "last_activity_at": activity,
                   "history_complete_since": adapter.get("history_complete_since"),
                   "complete": state is not None and instant(activity) is not None,
                   "owner": mapped.get("owner"), "approval_reference": mapped.get("approval_reference"),
                   "evidence": [adapter["path"], str(native), mapped.get("updated_at")],
                   "limitations": [] if activity else ["No explicit substantive activity timestamp; updated_at alone is not activity"]}
            row["links"] = [v for v in mapped.get("links", []) if isinstance(v, str)][:50] if isinstance(mapped.get("links"), list) else []
            if isinstance(mapped.get("commit_sha"), str) and SHA.fullmatch(mapped["commit_sha"]):
                row["links"].append("commit:" + key + ":" + mapped["commit_sha"])
            rows.append(row)
            if mapped.get("event_id") and instant(activity):
                events.append({"id": sid + ":event:" + str(mapped["event_id"]), "repo_id": key, "entity_id": entity,
                               "category": "task_update", "source_id": sid, "occurred_at": activity, "evidence": row["evidence"]})
        return rows, events, source(sid, now, repo_id=key)
    except (OSError, ValueError, TypeError, KeyError):
        return [], [], source(sid, now, status="unknown", repo_id=key, reason="Task source missing, unmapped, malformed or exceeds limits")


def discovered_records(repo, batch, now, session):
    key = repository_key(repo)
    sid = "backlog:" + key
    remote = bool(repo.get("url"))
    auth = None
    if repo.get("source_kind") == "github" and batch is not None:
        auth = {"account": repo.get("github_account_id"), "generation": repo.get("github_generation"),
                "session": session}
    if not remote and repo.get("head") and repo.get("common_dir"):
        batch = discover(_Git(Path(repo["path"]), _git_capabilities()[1]), repo["head"])
    tasks, reason = batch or ([], "No verified Git revision available for backlog discovery")
    observed = repo.get("collected_at")
    status = source(sid, now, repo_id=key, remote=remote, auth=auth, status="unknown" if reason else "ok",
                    observed_at=observed if not reason else None, last_success_at=observed if not reason else None,
                    reason=reason or f"{len(tasks)} native tasks at {repo['head']}")
    rows = []
    for native, task in tasks:
        state = task["state"]
        activity = instant(task["activity"]) if isinstance(task["activity"], str) else None
        valid = state != "unknown" and (state in ("paused", "closed") or bool(activity and activity <= now))
        rows.append({"id": sid + ":" + native, "repo_id": key, "kind": "task", "source_id": sid,
                     "authority": task["path"], "title": task["title"], "native_state": task["native_state"],
                     "state": state, "active": state not in ("paused", "closed"), "auth": auth,
                     "observed_at": observed, "last_activity_at": iso(activity) if activity else None,
                     "revision": digest([state, task["activity"] if activity else None]), "complete": valid,
                     "evidence": [repo["path"], repo["head"], task["path"], native],
                     "limitations": [] if valid else ["Unmapped task status or missing valid substantive activity time"]})
    return rows, status


def journal_records(path, store, repositories, now):
    sid = "journal:" + digest(path)
    cursor = store.cursor(sid)
    events = []
    unresolved_paths = cursor.get("unresolved_paths", 0)
    try:
        with Path(path).open("rb") as stream:
            metadata = os.fstat(stream.fileno())
            identity = [metadata.st_dev, metadata.st_ino]
            if cursor and (metadata.st_size < cursor.get("offset", 0) or cursor.get("identity") != identity):
                return [], source(sid, now, status="unknown", reason="Journal was truncated or replaced; retained evidence is historical"), None
            stream.seek(cursor.get("offset", 0))
            previous = cursor.get("previous")
            count, start = 0, stream.tell()
            while stream.tell() - start < MAX_FILE and count < 10000:
                position = stream.tell()
                line = stream.readline(1024 * 1024 + 1)
                if not line:
                    break
                if len(line) > 1024 * 1024 or not line.endswith(b"\n"):
                    stream.seek(position)
                    break
                record = json.loads(line)
                claimed = record.get("recordSha256")
                unsigned = {k: v for k, v in record.items() if k != "recordSha256"}
                # Canonical hook format retains Unicode in compact, sorted UTF-8 JSON.
                actual = hashlib.sha256(json.dumps(unsigned, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8", errors="backslashreplace")).hexdigest()
                if not claimed or actual != claimed or (previous and record.get("previousRecordSha256") != previous):
                    return [], source(sid, now, status="unknown", reason=f"Journal hash or chain verification failed at byte {position}"), None
                previous = claimed
                count += 1
                cwd = record.get("cwd")
                try:
                    repo = next((r for r in repositories if not r.get("url") and cwd and Path(cwd).resolve() in
                                 [Path(p).resolve() for p in [r.get("path", ""), *[w["path"] for w in r.get("worktrees", [])]]]), None)
                except (OSError, ValueError):
                    unresolved_paths += 1
                    repo = None
                if repo and isinstance(record.get("recordId"), str):
                    # Journal entries are evidence records, never inferred coding activity.
                    events.append({"id": sid + ":" + record["recordId"], "repo_id": repository_key(repo),
                                   "category": "journal_evidence", "source_id": sid,
                                   "occurred_at": record.get("timestampUtc"),
                                   "evidence": [record["recordId"], claimed],
                                   "session_id": record.get("sessionId"), "turn_id": record.get("turnId"),
                                   "capture_status": record.get("captureStatus"), "truncated": record.get("truncated", False)})
            offset = stream.tell()
            complete = offset == metadata.st_size and not unresolved_paths
        return (events, source(sid, now, status="ok" if complete else "partial",
                               reason="Verified journal records; entries do not imply work completion" if complete else f"Journal catch-up, incomplete final record, or unresolved repository paths ({unresolved_paths})"),
                {"id": sid, "value": {"offset": offset, "identity": identity, "previous": previous, "unresolved_paths": unresolved_paths}})
    except (OSError, ValueError, TypeError, KeyError) as exc:
        return [], source(sid, now, status="unknown", reason="Journal unavailable or malformed: " + type(exc).__name__), None


class RemoteReader:
    """One bounded background worker. Results are immutable and session-scoped."""
    def __init__(self, auth):
        self.auth, self.lock = auth, threading.Lock()
        self.results, self.worker, self.next_at, self.signature = {}, None, 0, None
        self.session = uuid.uuid4().hex

    def read(self, repositories, enabled):
        status = self.auth.status()
        signature = digest([[(r.get("id"), r.get("github_url"), r.get("github_generation")) for r in repositories],
                            status.get("generation"), (status.get("user") or {}).get("id")])
        with self.lock:
            if signature != self.signature:
                self.results = {}
            if enabled and (not self.worker or not self.worker.is_alive()) and (signature != self.signature or time.monotonic() >= self.next_at):
                self.signature = signature
                self.next_at = time.monotonic() + 300
                self.worker = threading.Thread(target=self._collect, args=(copy.deepcopy(repositories), status, signature), daemon=True, name="work-feed-github")
                self.worker.start()
            return copy.deepcopy(self.results)

    def _collect(self, repositories, status, signature):
        began, calls = time.monotonic(), 0
        results = {}
        for repo in repositories:
            url = repo.get("github_url") or repo.get("url")
            if not url:
                continue
            key = repository_key(repo)
            selected = next((r for r in repositories if r.get("source_kind") == "github" and r.get("url") == url
                             and not r.get("authentication_required") and r.get("github_generation") == status.get("generation")), None)
            auth = {"generation": status.get("generation"), "account": selected.get("github_account_id"), "session": self.session} if selected else None
            now = datetime.now(timezone.utc)
            sid = "github:" + key
            rows, events, sources, branches = [], [], [], []
            def request(path):
                nonlocal calls
                if calls >= 40 or time.monotonic() - began > 25:
                    raise ValueError("GitHub observation budget reached")
                calls += 1
                return self.auth.request_json(path, expected_session=(auth["generation"], auth["account"])) if auth else _request_json("GET", API_ROOT + path)
            def pages(path):
                collected = []
                for page in range(1, 6):
                    batch = request(path + ("&" if "?" in path else "?") + f"per_page=100&page={page}")
                    if not isinstance(batch, list) or any(not isinstance(x, dict) for x in batch):
                        raise ValueError("Invalid GitHub list")
                    collected.extend(batch)
                    if len(batch) < 100:
                        return collected
                raise ValueError("GitHub pagination incomplete")
            try:
                prefix = "/repos/" + public_url(url).removeprefix("https://github.com/")
                branches = pages(prefix + "/branches")
                issues = pages(prefix + "/issues?state=all")
                for item in issues:
                    number = item.get("number")
                    if type(number) is not int or number < 1 or item.get("state") not in ("open", "closed"):
                        raise ValueError("Invalid issue identity")
                    entity = sid + ":issue:" + str(number)
                    entity_source = entity + ":timeline"
                    kind = "pr" if item.get("pull_request") else "task"
                    last = instant(item.get("created_at"))
                    evidence = [url + ("/pull/" if kind == "pr" else "/issues/") + str(number)]
                    complete, head = True, None
                    try:
                        timeline = pages(prefix + f"/issues/{number}/timeline")
                        for event in timeline:
                            event_type = event.get("event")
                            actor = event.get("actor") or event.get("user") or {}
                            timestamp = event.get("submitted_at") or event.get("created_at") or (event.get("committer") or {}).get("date")
                            at = instant(timestamp)
                            qualifies = event_type in ("commented", "reviewed", "closed", "reopened", "merged", "committed", "head_ref_force_pushed")
                            if qualifies and not at:
                                complete = False
                            if qualifies and actor.get("type") != "Bot" and at:
                                last = max(last, at) if last else at
                                native = event.get("node_id") or event.get("id") or event.get("sha")
                                if native:
                                    if event_type == "committed" and SHA.fullmatch(str(event.get("sha", ""))):
                                        events.append({"id": "commit:" + key + ":" + event["sha"], "repo_id": key,
                                                       "category": "commit", "occurred_at": iso(at), "source_id": entity_source,
                                                       "evidence": [event["sha"]], "auth": auth})
                                    else:
                                        events.append({"id": sid + ":" + event_type + ":" + str(native), "repo_id": key,
                                                       "entity_id": entity, "category": "pr_activity" if kind == "pr" else "task_update",
                                                       "occurred_at": iso(at), "source_id": entity_source, "evidence": evidence, "auth": auth})
                        if kind == "pr":
                            detail = request(prefix + f"/pulls/{number}")
                            head = detail.get("head", {}).get("sha")
                            if not isinstance(head, str) or not SHA.fullmatch(head):
                                complete = False
                            with self.lock:
                                previous = next((r for r in self.results.get(key, {}).get("observations", []) if r["id"] == entity), None)
                            if previous:
                                previous_activity = instant(previous.get("last_activity_at"))
                                if previous_activity:
                                    last = max(last, previous_activity) if last else previous_activity
                                if head and previous.get("head_sha") and previous["head_sha"] != head:
                                    last = now
                                    events.append({"id": entity + ":head:" + head + ":" + iso(now), "repo_id": key,
                                                   "entity_id": entity, "category": "pr_activity", "occurred_at": iso(now),
                                                   "source_id": entity_source, "evidence": [*evidence, head], "auth": auth})
                            if detail.get("merged_at"):
                                item["state"] = "merged"
                    except (ValueError, GitHubAuthError, TypeError, KeyError):
                        complete = False
                    sources.append(source(entity_source, now, status="ok" if complete else "unknown", remote=True,
                                          repo_id=key, auth=auth, reason="Native timeline" if complete else "Timeline or PR detail incomplete"))
                    rows.append({"id": entity, "repo_id": key, "kind": kind, "source_id": entity_source,
                                 "authority": "GitHub", "title": str(item.get("title", number))[:300], "state": item["state"],
                                 "active": item["state"] == "open", "complete": complete and last is not None,
                                 "revision": digest([item["state"], iso(last) if last else None, head]),
                                 "head_sha": head,
                                 "last_activity_at": iso(last) if last else None, "history_complete_since": item.get("created_at"),
                                 "observed_at": iso(now), "evidence": evidence, "auth": auth,
                                 "limitations": [] if complete else ["Native event pagination or PR detail incomplete"]})
                sources.append(source(sid, now, remote=True, repo_id=key, auth=auth))
                results[key] = {"observations": rows, "events": events, "sources": sources, "branches": branches,
                                "complete": True, "observed_at": iso(now), "auth": auth}
            except (ValueError, GitHubAuthError, OSError, TypeError, KeyError) as error:
                with self.lock:
                    self.next_at = max(self.next_at, time.monotonic() + max(300, getattr(error, "retry_after", 300)))
                results[key] = {"observations": rows, "events": events, "sources": [*sources, source(sid, now,
                    status="unknown", remote=True, repo_id=key, auth=auth, reason="GitHub unavailable, rate limited or pagination incomplete")],
                    "branches": [], "complete": False, "observed_at": iso(now), "auth": auth}
        with self.lock:
            if signature == self.signature:
                for key, result in results.items():
                    prior = self.results.get(key)
                    if not result["complete"] and prior:
                        # Retain last known evidence without presenting it as current.
                        existing = {r["id"] for r in result["observations"]}
                        result["observations"].extend({**r, "complete": False} for r in prior["observations"] if r["id"] not in existing)
                        known = {s["id"] for s in result["sources"]}
                        result["sources"].extend({**s, "status": "unknown", "reason": "Latest remote refresh incomplete; last known evidence retained"}
                                                 for s in prior["sources"] if s["id"] not in known)
                self.results = results


def publication(repo, remote, now):
    rows = []
    key, sid = repository_key(repo), "github:" + repository_key(repo)
    for branch in repo.get("branches", []):
        known, published = False, None
        refs = []
        if remote and remote.get("complete"):
            try:
                refs = [b["commit"]["sha"] for b in remote["branches"]]
                git = _Git(Path(repo["path"]), _git_capabilities()[1])
                results = []
                for ref in refs:
                    if not SHA.fullmatch(ref):
                        raise ValueError("Invalid ref")
                    if ref == branch["sha"]:
                        results.append(True)
                    else:
                        ancestor = git.run("merge-base", branch["sha"], ref, allow=(0, 1)).decode().strip()
                        results.append(ancestor == branch["sha"])
                published = any(results)
                known = bool(refs) and (published or (repo.get("history") or {}).get("shallow") is False)
            except (GitError, ValueError, KeyError, OSError):
                pass
        rows.append({"id": "branch:" + str(repo["id"]) + ":" + branch["name"], "repo_id": key,
                     "kind": "branch", "source_id": sid, "authority": "local Git + GitHub branches",
                     "title": repo["name"] + " / " + branch["name"], "state": "published" if known and published else "unpublished" if known else "unknown",
                     "active": not published if known else None, "complete": known, "revision": digest([branch["sha"], published]),
                     "observed_at": repo.get("collected_at"), "publication_observed_at": remote.get("observed_at") if remote else None,
                     "coverage_gap_seconds": 120, "evidence": [branch["sha"], *refs],
                     "auth": remote.get("auth") if remote else None,
                     "limitations": ["Publication scope: enumerated GitHub branches; tags and PR-only refs are not asserted"]})
    return rows


class WorkFeed:
    def __init__(self, config, state_path, auth):
        self.config, self.state_path, self.auth = config, state_path, auth
        self.settings = config.get("work_feed", {"enabled": True, "github": False, "journal": None, "task_sources": [], "thresholds": THRESHOLDS})
        self.store = None
        self.remote = RemoteReader(auth)

    def collect(self, snapshot, backlogs=None):
        if not self.settings.get("enabled"):
            return {"schema_version": 1, "status": "disabled", "findings": [], "sources": [], "loc": [], "events": []}
        if not self.state_path:
            return {"schema_version": 1, "status": "unknown", "findings": [], "sources": [], "loc": [], "events": [],
                    "errors": ["Persistent work feed requires --state outside monitored repositories"]}
        repositories = snapshot["repositories"]
        destination = Path(str(self.state_path) + ".feed.sqlite3").expanduser()
        # Resolve all observed Git locations before opening any writable artifact.
        protected = [Path(p).resolve() for r in repositories if not r.get("url") for p in
                     [r.get("path"), r.get("common_dir"), *[w["path"] for w in r.get("worktrees", [])]] if p]
        if any(destination.resolve().is_relative_to(p) for p in protected):
            raise ValueError("Work-feed storage must be outside monitored worktrees and Git directories")
        if self.store is None:
            self.store = EvidenceStore(destination)
        now = datetime.now(timezone.utc)
        zone = self.config.get("timezone", "America/Chicago")
        timezone_note = None
        try:
            day_window(now, zone)
        except (KeyError, ValueError):
            zone, timezone_note = "UTC", "Configured timezone unavailable; report windows explicitly use UTC"
        observations, events, sources, loc, cursors = [], [], [], [], []
        remote_results = self.remote.read(repositories, self.settings.get("github", False) and snapshot.get("live", False))
        for repo in repositories:
            if not repo.get("url"):
                rows, found, statuses, comparisons = local_records(repo, self.store, now, zone)
                observations.extend(rows)
                events.extend(found)
                sources.extend(statuses)
                loc.extend(comparisons)
            key = repository_key(repo)
            remote = remote_results.get(key)
            if remote:
                observations.extend(remote["observations"])
                events.extend(remote["events"])
                sources.extend(remote["sources"])
            else:
                sources.append(source("github:" + key, now, status="unknown", remote=True, repo_id=key,
                                      reason="GitHub observation pending, disabled, or repository identity unavailable"))
            if not repo.get("url"):
                observations.extend(publication(repo, remote, now))
        if self.settings.get("journal"):
            found, status, cursor = journal_records(self.settings["journal"], self.store, repositories, now)
            events.extend(found)
            sources.append(status)
            if cursor:
                cursors.append(cursor)
        else:
            sources.append(source("journal", now, status="unknown", reason="No provenance journal configured"))
        for adapter in self.settings.get("task_sources", []):
            rows, found, status = task_records(adapter, repositories, now)
            observations.extend(rows)
            events.extend(found)
            sources.append(status)
        if self.settings.get("discover_tasks", True):
            mapped = {s.get("repo_id") for s in sources if s["id"].startswith("task:")}
            explicit = {a["repository"] for a in self.settings.get("task_sources", [])}
            mapped.update(repository_key(r) for r in repositories
                          if explicit.intersection(r.get(k) for k in ("id", "path", "url", "github_url")))
            for repo in sorted(repositories, key=lambda r: bool(r.get("url"))):
                key = repository_key(repo)
                if key in mapped:
                    continue
                mapped.add(key)
                rows, status = discovered_records(repo, (backlogs or {}).get(repo.get("url")), now, self.remote.session)
                observations.extend(rows)
                sources.append(status)
        elif not self.settings.get("task_sources"):
            sources.append(source("local-tasks", now, status="unknown", reason="No native local-task adapter configured"))
        if timezone_note:
            sources.append(source("report-timezone", now, status="unknown", reason=timezone_note))
        result = self.store.reconcile(observations, events, sources, loc, now=now,
                                      scope={repository_key(r) for r in repositories}, thresholds=self.settings.get("thresholds"), zone=zone)
        # Commit events before advancing the journal cursor: crash replay is idempotent.
        for cursor in cursors:
            self.store.cursor(cursor["id"], cursor["value"])
        return result


def sanitize(feed, status):
    """Do not let a historical feed bypass existing GitHub logout/session isolation."""
    removed = False
    def permitted(auth):
        return not auth or (status.get("status") == "connected" and auth.get("generation") == status.get("generation")
                            and auth.get("account") == (status.get("user") or {}).get("id"))
    now = datetime.now(timezone.utc)
    from work_feed import source_state
    feed["sources"] = [source_state(s, now) for s in feed.get("sources", [])]
    for finding in feed.get("findings", []):
        related = finding.get("related_evidence", [])
        finding["related_evidence"] = [e for e in related if permitted(e.get("auth"))]
        removed = removed or len(finding["related_evidence"]) != len(related)
        observed = instant(finding.get("observed_at"))
        if not observed or not 0 <= (now - observed).total_seconds() <= (finding.get("freshness_seconds") or 120):
            finding["classification"] = "unknown"
            finding["freshness"] = "stale" if observed else "unknown"
            finding["reason"] = "Current observation is stale or unavailable; retained evidence is historical"
    for field in ("findings", "events", "sources"):
        kept = []
        for row in feed.get(field, []):
            auth = row.get("auth")
            if not permitted(auth):
                removed = True
            else:
                kept.append(row)
        feed[field] = kept
    if removed:
        feed["report"] = {"coverage": "unknown", "counts_meaning": "GitHub session changed; accounting withheld until reconciliation"}
        feed.setdefault("errors", []).append("Session-bound GitHub evidence removed")
    return feed
