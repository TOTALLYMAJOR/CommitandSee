"""Disposable evidence-store and native Git work-feed checks."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch
import git_dashboard
from git_metrics import collect_repository
from github_auth import _api_path, GitHubAuthError
from work_feed import EvidenceStore, audit_text, day_window, digest, iso, instant
from work_feed_sources import journal_records, publication, RemoteReader, sanitize, source, task_records

NOW = datetime(2026, 12, 10, 18, tzinfo=timezone.utc)


class AccountingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "feed.sqlite3"
        self.store = EvidenceStore(self.path)

    def reconcile(self, now=NOW, revision="a", events=None, complete=True, kind="worktree", **extra):
        row = {"id": "entity", "repo_id": "repo", "kind": kind, "source_id": "source", "state": "dirty",
               "active": True, "complete": complete, "revision": revision, "observed_at": iso(now), **extra}
        return self.store.reconcile([row], list(events or []), [source("source", now)], [], now=now,
                                    scope={"repo"}, thresholds={"worktree": 60, "task": 60})

    def test_identical_runs_restart_and_transition_replay(self):
        first = self.reconcile()
        second = self.reconcile(NOW + timedelta(seconds=30))
        self.assertEqual(first["report"]["id"], second["report"]["id"])
        self.assertEqual(second["report"]["cumulative_totals"], {})
        self.store = EvidenceStore(self.path)
        changed = self.reconcile(NOW + timedelta(seconds=60), revision="b")
        repeated = self.reconcile(NOW + timedelta(seconds=90), revision="b")
        self.assertEqual(changed["report"]["cumulative_totals"], {"worktree_change": 1})
        self.assertEqual(repeated["report"]["cumulative_totals"], {"worktree_change": 1})
        back = self.reconcile(NOW + timedelta(seconds=100), revision="a")
        self.assertEqual(back["report"]["cumulative_totals"], {"worktree_change": 2})

    def test_continuity_gap_failure_and_recovery(self):
        self.reconcile()
        stale = self.reconcile(NOW + timedelta(seconds=60))
        self.assertEqual(stale["findings"][0]["classification"], "potentially forgotten")
        gap = self.reconcile(NOW + timedelta(seconds=300))
        self.assertEqual(gap["findings"][0]["classification"], "unknown")
        failed = self.reconcile(NOW + timedelta(seconds=330), complete=False)
        self.assertEqual(failed["findings"][0]["classification"], "unknown")
        recovered = self.reconcile(NOW + timedelta(seconds=360))
        self.assertEqual(recovered["findings"][0]["classification"], "unknown")

    def test_late_event_is_not_added_to_current_window(self):
        event = {"id": "commit:repo:abc", "repo_id": "repo", "category": "commit", "occurred_at": iso(NOW - timedelta(days=1))}
        result = self.reconcile(events=[event, event])
        self.assertEqual(result["report"]["cumulative_totals"], {"commit": 1})
        self.assertEqual(result["report"]["window_totals"], {})
        self.assertEqual(self.reconcile(events=[event])["report"]["cumulative_totals"], {"commit": 1})
        self.assertEqual(self.reconcile(NOW - timedelta(days=1), events=[event])["report"]["window_totals"], {"commit": 1})

    def test_immutable_collision_is_reported(self):
        event = {"id": "x", "repo_id": "repo", "category": "commit", "occurred_at": iso(NOW)}
        self.reconcile(events=[event])
        result = self.reconcile(events=[{**event, "category": "task_update"}])
        self.assertTrue(result["errors"])
        self.assertEqual(result["report"]["cumulative_totals"], {"commit": 1})

    def test_future_and_naive_time_are_unknown(self):
        result = self.reconcile(events=[{"id": "x", "repo_id": "repo", "category": "commit", "occurred_at": "2026-12-10T18:00:00"}])
        self.assertEqual(result["report"]["cumulative_totals"], {})
        result = self.reconcile(kind="task", last_activity_at=iso(NOW + timedelta(days=1)), history_complete_since=iso(NOW-timedelta(days=2)))
        self.assertEqual(result["findings"][0]["classification"], "unknown")

    def test_native_paused_blocked_and_closed_states(self):
        args = dict(kind="task", last_activity_at=iso(NOW-timedelta(days=2)), history_complete_since=iso(NOW-timedelta(days=3)))
        self.assertEqual(self.reconcile(state="paused", **args)["findings"][0]["classification"], "exempt")
        self.assertEqual(self.reconcile(state="blocked", **args)["findings"][0]["classification"], "waiting")
        self.assertEqual(self.reconcile(state="closed", active=False, **args)["findings"][0]["classification"], "exempt")

    def test_dst_windows(self):
        for month, day, hours in ((3, 8, 23), (11, 1, 25)):
            start, end = day_window(datetime(2026, month, day, 18, tzinfo=timezone.utc))
            self.assertEqual((instant(end)-instant(start)).total_seconds(), hours*3600)

    def test_report_contains_evidence_and_unknowns(self):
        report = audit_text(self.reconcile(complete=False))
        self.assertIn("unknown", report)
        self.assertIn("Native task and approval authority unchanged", report)

    def test_reports_about_reports_are_not_work_activity(self):
        event = {"id": "journal:1", "repo_id": "repo", "category": "journal_evidence", "occurred_at": iso(NOW)}
        result = self.reconcile(events=[event, event])
        self.assertEqual(result["report"]["cumulative_totals"], {})
        self.assertEqual(result["report"]["journal_evidence_records"], 1)

    def test_missing_entity_retains_unknown_evidence(self):
        self.reconcile()
        result = self.store.reconcile([], [], [source("source", NOW, status="unknown")], [], now=NOW, scope={"repo"})
        self.assertEqual(result["findings"][0]["classification"], "unknown")
        self.assertIn("last known", result["findings"][0]["limitations"][-1])

    def test_explicit_links_join_without_changing_native_task_state(self):
        event = {"id": "commit:repo:abc", "repo_id": "repo", "category": "commit", "occurred_at": iso(NOW)}
        result = self.reconcile(kind="task", state="active", links=[event["id"], "absent"], events=[event])
        finding = result["findings"][0]
        self.assertEqual(finding["related_evidence"][0]["id"], event["id"])
        self.assertEqual(finding["unresolved_links"], ["absent"])
        self.assertEqual(finding["state"], "active")

    def test_no_authorization_leak_through_linked_evidence(self):
        feed = {"findings": [{"related_evidence": [{"auth": {"account": 1, "generation": 1}, "evidence": ["private"]}]}], "report": {}}
        self.assertEqual(sanitize(feed, {})["findings"][0]["related_evidence"], [])

    def test_journal_replay_partial_tail_and_corruption(self):
        path = Path(self.tmp.name) / "journal.jsonl"
        repo = {"id": "r", "path": self.tmp.name}
        record = {"recordId": "1", "timestampUtc": iso(NOW), "cwd": self.tmp.name,
                  "previousRecordSha256": None, "captureStatus": "complete", "event": "report", "ask": "PRIVATE CONTENT — café\ud800"}
        import hashlib
        record["recordSha256"] = hashlib.sha256(json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8", errors="backslashreplace")).hexdigest()
        path.write_text(json.dumps(record) + "\n", encoding="utf-8")
        events, status, cursor = journal_records(str(path), self.store, [repo], NOW)
        self.assertEqual(len(events), 1)
        self.assertNotIn("PRIVATE CONTENT", json.dumps(events))
        self.assertEqual(status["status"], "ok")
        with patch("work_feed_sources.Path.resolve", side_effect=OSError("unresolvable path")):
            _, limited, pending = journal_records(str(path), self.store, [repo], NOW)
        self.assertEqual(limited["status"], "partial")
        self.assertEqual(pending["value"]["unresolved_paths"], 1)
        self.store.cursor(pending["id"], pending["value"])
        self.assertEqual(journal_records(str(path), self.store, [repo], NOW)[1]["status"], "partial")
        self.store.cursor(cursor["id"], cursor["value"])
        self.assertEqual(journal_records(str(path), self.store, [repo], NOW)[0], [])
        with path.open("a") as stream:
            stream.write('{"incomplete":')
        self.assertEqual(journal_records(str(path), self.store, [repo], NOW)[1]["status"], "partial")
        path.write_text("{}\n", encoding="utf-8")
        self.assertEqual(journal_records(str(path), self.store, [repo], NOW)[1]["status"], "unknown")

    def test_task_adapter_requires_explicit_activity(self):
        path = Path(self.tmp.name)/"tasks.json"
        path.write_text(json.dumps([{"id": "T1", "state": "doing", "updated": iso(NOW), "title": "Test"}]))
        adapter = {"id": "native", "path": str(path), "repository": "repo", "fields": {"id": "id", "state": "state", "updated_at": "updated", "title": "title"}, "states": {"doing": "active"}}
        before = path.read_bytes()
        rows, events, status = task_records(adapter, [{"id": "r", "path": "repo"}], NOW)
        self.assertFalse(rows[0]["complete"])
        self.assertIsNone(rows[0]["last_activity_at"])
        self.assertEqual(events, [])
        self.assertEqual(path.read_bytes(), before)

    def test_authorization_loss_removes_private_evidence_and_totals(self):
        feed = {"findings": [{"auth": {"account": 1, "generation": 4}, "title": "private"}],
                "events": [{"auth": {"account": 1, "generation": 4}}], "sources": [], "report": {"cumulative_totals": {"pr_activity": 3}}}
        result = sanitize(feed, {"status": "disconnected"})
        self.assertEqual(result["findings"], [])
        self.assertNotIn("cumulative_totals", result["report"])

    def test_api_allowlist_rejects_mutation_and_untrusted_paths(self):
        for path in ("/repos/owner/repo/branches?per_page=100&page=1", "/repos/owner/repo/issues?state=all&page=1", "/repos/owner/repo/issues/1/timeline?page=1", "/repos/owner/repo/pulls/1"):
            self.assertEqual(_api_path(path), path)
        for path in ("https://evil.test/repos/a/b/issues", "/repos/a/b/pulls/1/merge", "/repos/a/b/issues?state=closed", "/repos/a/b/issues/1/timeline?page=9999", "/repos/a/../issues"):
            with self.assertRaises(GitHubAuthError):
                _api_path(path)


class LocalFeedTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=Path.cwd())
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        git_config = self.root / "test.gitconfig"
        git_config.write_text('[safe]\n\tdirectory = ' + self.repo.as_posix() + '\n', encoding='utf-8')
        self.env = patch.dict(os.environ, {"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": str(git_config),
            "GIT_AUTHOR_NAME": "Test", "GIT_COMMITTER_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example.invalid", "GIT_COMMITTER_EMAIL": "test@example.invalid"})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.git("init", "-b", "main")
        self.file = self.repo / "file.txt"
        self.file.write_text("one\ntwo\n")
        self.git("add", ".")
        self.git("commit", "-m", "baseline")
        self.config = dict(git_dashboard.DEFAULTS, repositories=[{"name": "Fixture", "product": "Test", "path": str(self.repo), "ref": "HEAD", "exclude_globs": []}])
        self.state = self.root / "observations.json"

    def git(self, *args):
        result = subprocess.run(["git", "-C", str(self.repo), *args], capture_output=True)
        if result.returncode:
            raise RuntimeError(result.stderr.decode())
        return result.stdout.decode().strip()

    def test_real_git_replay_touch_change_and_loc_preserve_source(self):
        self.file.write_text("one\ntwo\nthree\n")
        collector = git_dashboard.DashboardCollector(self.config, self.state)
        self.addCleanup(collector.auth.close)
        first = collector.collect()["work_feed"]
        self.assertIn("report", first, first)
        self.assertEqual(first["report"]["cumulative_totals"], {"commit": 1})
        before = {p.relative_to(self.repo): p.read_bytes() for p in self.repo.rglob("*") if p.is_file()}
        second = collector.collect()["work_feed"]
        after = {p.relative_to(self.repo): p.read_bytes() for p in self.repo.rglob("*") if p.is_file()}
        self.assertEqual(before, after, "checkout and Git metadata unchanged")
        self.assertEqual(second["report"]["cumulative_totals"], first["report"]["cumulative_totals"])
        self.file.touch()
        touched = collector.collect()["work_feed"]
        self.assertEqual(touched["report"]["cumulative_totals"], first["report"]["cumulative_totals"])
        self.file.write_text("one\ntwo\nthree\nfour\n")
        changed = collector.collect()["work_feed"]
        self.assertEqual(changed["report"]["cumulative_totals"]["worktree_change"], 1)
        net = next(v for v in changed["loc"] if v["measure"] == "net")
        self.assertEqual(net["values"]["added"], 2)
        self.assertIsNotNone(net["baseline"])

    def test_native_store_snapshot_and_duplicate_prevention(self):
        store = self.repo / ".dev/tasks/active"
        store.mkdir(parents=True)
        declaration = {"role": "active", "parser": "task-store", "path": ".dev/tasks"}
        manifest = {"kind": "DevelopmentControlPlane", "apiVersion": "devctl.design-intelligence/v2",
                    "spec": {"tasks": {"root": ".dev/tasks"},
                             "planes": {"intent": {"backlog": {"sources": [declaration]}}}}}
        (self.repo / "devctl.yaml").write_text(json.dumps(manifest))
        task = {"schemaVersion": 3, "id": "T1", "title": "Test", "status": "STAGED",
                "acceptanceDecision": {"decision": "PRIVATE DETAILS"}}
        from unittest.mock import patch
        from native_backlogs import discover
        for count in (1000, 1001):
            blobs = {f".dev/tasks/active/T{i}.json": dict(task, id=f"T{i}") for i in range(count)}
            blobs["devctl.yaml"] = manifest
            with patch("native_backlogs._blobs", return_value=blobs):
                rows, reason = discover(None, None)
                self.assertEqual(len(rows), 1000 if count == 1000 else 0)
                self.assertEqual(bool(reason), count > 1000)
        path = store / "T1.json"
        path.write_text(json.dumps(task))
        self.git("add", ".")
        self.git("commit", "-m", "native store")
        path.write_text("uncommitted")
        collector = git_dashboard.DashboardCollector(self.config, self.state)
        self.addCleanup(collector.auth.close)
        first = collector.collect()["work_feed"]
        tasks = [r for r in first["findings"] if r["kind"] == "task"]
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["native_state"], "STAGED")
        self.assertEqual(tasks[0]["classification"], "unknown")
        self.assertIn(self.git("rev-parse", "HEAD"), tasks[0]["evidence"])
        self.assertNotIn("PRIVATE DETAILS", json.dumps(first))
        self.assertEqual(path.read_text(), "uncommitted")
        self.assertEqual(first["report"]["cumulative_totals"], collector.collect()["work_feed"]["report"]["cumulative_totals"])

    def test_ambiguous_backlogs_and_remote_logout(self):
        from native_backlogs import discover
        from work_feed_sources import discovered_records
        from git_metrics import _Git, _git_capabilities
        git = _Git(self.repo, _git_capabilities()[1])
        data = [{"id": 1, "title": "private task", "status": "open"}]
        (self.repo / "tasks.json").write_text(json.dumps(data))
        self.git("add", ".")
        self.git("commit", "-m", "tasks")
        head = self.git("rev-parse", "HEAD")
        url = "https://github.com/owner/test"
        repo = dict(url=url, path=url, source_kind="github", github_generation=1, github_account_id=2,
                    head=head, collected_at=iso(NOW))
        rows, src = discovered_records(repo, discover(git, head), NOW, "session")
        self.assertEqual(len(rows), 1)
        self.assertNotIn("private task", json.dumps(sanitize({"findings": rows, "sources": [src]}, {})))
        (self.repo / "backlog.json").write_text(json.dumps(data))
        self.git("add", ".")
        self.git("commit", "-m", "ambiguous")
        self.assertFalse(discover(git, self.git("rev-parse", "HEAD"))[0])

    def test_staged_and_unstaged_cancellation_not_summed(self):
        self.file.write_text("replacement\n")
        self.git("add", ".")
        self.file.write_text("one\ntwo\n")
        collector = git_dashboard.DashboardCollector(self.config, self.state)
        self.addCleanup(collector.auth.close)
        feed = collector.collect()["work_feed"]
        metrics = {r["measure"]: r["values"] for r in feed["loc"]}
        self.assertEqual(metrics["net"]["added"], 0)
        self.assertEqual(metrics["net"]["deleted"], 0)
        self.assertGreater(metrics["staged"]["added"], 0)
        self.assertGreater(metrics["unstaged"]["added"], 0)

    def test_publication_requires_remote_and_local_objects(self):
        repo = collect_repository(self.repo)
        self.assertEqual(publication(repo, None, NOW)[0]["state"], "unknown")
        remote = {"complete": True, "branches": [{"commit": {"sha": repo["head"]}}], "observed_at": iso(NOW)}
        self.assertEqual(publication(repo, remote, NOW)[0]["state"], "published")
        remote["branches"][0]["commit"]["sha"] = "f"*40
        self.assertEqual(publication(repo, remote, NOW)[0]["state"], "unknown")

    def test_storage_under_repository_is_refused(self):
        collector = git_dashboard.DashboardCollector(self.config, self.repo / "state.json")
        self.addCleanup(collector.auth.close)
        feed = collector.collect()["work_feed"]
        self.assertEqual(feed["status"], "unknown")
        self.assertFalse((self.repo / "state.json.feed.sqlite3").exists())

    def test_remote_fixture_native_status_and_partial_history(self):
        reader = RemoteReader(Mock())
        reader.signature = "test"
        repo = {"id": "r", "name": "fixture", "url": "https://github.com/owner/repo"}
        def response(method, url):
            if "/branches?" in url:
                return [{"commit": {"sha": "a"*40}}]
            if "/issues?" in url:
                return [{"number": 1, "state": "open", "title": "Review", "created_at": iso(NOW-timedelta(days=10)), "pull_request": {"url": "ignored"}}]
            if "/timeline?" in url:
                return [{"id": 7, "event": "reviewed", "user": {"type": "User"}, "submitted_at": iso(NOW-timedelta(days=1))}]
            if "/pulls/1" in url:
                return {"head": {"sha": "b"*40}, "merged_at": None}
            raise AssertionError(url)
        with patch("work_feed_sources._request_json", side_effect=response):
            reader._collect([repo], {"status": "disconnected"}, "test")
        row = reader.results[repo["url"]]["observations"][0]
        self.assertEqual(row["state"], "open")
        self.assertEqual(row["last_activity_at"], iso(NOW-timedelta(days=1)))
        with patch("work_feed_sources._request_json", side_effect=GitHubAuthError("offline", "offline")):
            reader._collect([repo], {"status": "disconnected"}, "test")
        self.assertFalse(reader.results[repo["url"]]["observations"][0]["complete"])
