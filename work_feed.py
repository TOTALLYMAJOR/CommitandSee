"""Read-only work evidence, conservative inactivity rules and idempotent accounting.

The database is derived observation storage, never a task/approval authority.
No source writes or network calls occur in this module.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
import uuid
from zoneinfo import ZoneInfo

VERSION = 1
POLICY = "work-feed-v1"
THRESHOLDS = {"worktree": 86400, "branch": 259200, "pr": 604800, "task": 604800}
APP_ID = 0x43574631


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)


def digest(value):
    return hashlib.sha256(encoded(value).encode()).hexdigest()


def instant(value):
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return result.astimezone(timezone.utc) if result.tzinfo else None
    except (AttributeError, TypeError, ValueError, OverflowError):
        return None


def iso(value):
    return value.astimezone(timezone.utc).isoformat()


def day_window(now, zone="America/Chicago"):
    local = now.astimezone(ZoneInfo(zone))
    start = local.replace(hour=0, minute=0, second=0, microsecond=0)
    return iso(start), iso(start + timedelta(days=1))


def source_state(source, now):
    observed = instant(source.get("observed_at"))
    age = (now - observed).total_seconds() if observed else None
    fresh = age is not None and 0 <= age <= source.get("freshness_seconds", 120)
    return {**source, "freshness": "fresh" if fresh else "stale" if age is not None else "unknown",
            "age_seconds": age, "last_success_at": source.get("last_success_at")}


class EvidenceStore:
    """One transaction per reconciliation; every operation opens its own connection."""
    def __init__(self, path):
        original = Path(path).expanduser()
        if original.is_symlink() or any(p.is_symlink() or (hasattr(p, "is_junction") and p.is_junction()) for p in original.parents):
            raise ValueError("Work-feed storage must not traverse links")
        self.path = Path(path).expanduser().resolve()
        for suffix in ("", "-journal", "-wal", "-shm"):
            artifact = Path(str(self.path) + suffix)
            if artifact.is_symlink() or (artifact.exists() and (not artifact.is_file() or artifact.stat().st_nlink > 1)):
                raise ValueError("Unsafe work-feed storage artifact")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            app = db.execute("PRAGMA application_id").fetchone()[0]
            tables = db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            if (tables and app != APP_ID) or db.execute("PRAGMA user_version").fetchone()[0] not in (0, VERSION):
                raise ValueError("Unsupported work-feed database; no migration performed")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS entities(id TEXT PRIMARY KEY, data TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY, repo TEXT NOT NULL,
                    occurred TEXT NOT NULL, category TEXT NOT NULL, data TEXT NOT NULL, auth_key TEXT);
                CREATE TABLE IF NOT EXISTS cursors(id TEXT PRIMARY KEY, data TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS baselines(id TEXT PRIMARY KEY, data TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS reports(id TEXT NOT NULL, revision INTEGER NOT NULL,
                    data TEXT NOT NULL, PRIMARY KEY(id,revision));
                CREATE INDEX IF NOT EXISTS events_window ON events(occurred,repo);
            """)
            db.execute(f"PRAGMA application_id={APP_ID}")
            db.execute(f"PRAGMA user_version={VERSION}")

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        try:
            with db:
                yield db
        finally:
            db.close()

    def cursor(self, key, value=None):
        with self.connect() as db:
            if value is not None:
                db.execute("INSERT OR REPLACE INTO cursors VALUES (?,?)", (key, encoded(value)))
            row = db.execute("SELECT data FROM cursors WHERE id=?", (key,)).fetchone()
            return json.loads(row[0]) if row else {}

    def baseline(self, key, day, current=None):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            rows = db.execute("SELECT data FROM baselines WHERE id LIKE ?", (key + ":%",)).fetchall()
            prior = [json.loads(row[0]) for row in rows if json.loads(row[0])["day"] < day]
            if current:
                existing = db.execute("SELECT data FROM baselines WHERE id=?", (key + ":" + day,)).fetchone()
                if not existing or current["observed_at"] > json.loads(existing[0])["observed_at"]:
                    db.execute("INSERT OR REPLACE INTO baselines VALUES (?,?)", (key + ":" + day, encoded({**current, "day": day})))
            return max(prior, key=lambda row: row["day"]) if prior else None

    def reconcile(self, observations, events, sources, loc, *, now, scope, thresholds=None, zone="America/Chicago"):
        thresholds = {**THRESHOLDS, **(thresholds or {})}
        source_map = {s["id"]: source_state(s, now) for s in sources}
        findings, errors = [], []
        run_id = uuid.uuid4().hex
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            supplied = {row["id"] for row in observations}
            observations = list(observations)
            for entity_id, raw in db.execute("SELECT id,data FROM entities"):
                prior = json.loads(raw).get("observation")
                if prior and prior.get("auth") and prior["auth"] != source_map.get(prior["source_id"], {}).get("auth"):
                    continue
                if prior and entity_id not in supplied and prior.get("repo_id") in scope and prior.get("source_id") in source_map:
                    observations.append({**prior, "complete": False,
                                         "limitations": list(dict.fromkeys([*prior.get("limitations", []), "Entity missing from latest source observation; last known evidence retained"]))})
            for row in observations:
                row = dict(row)
                entity_id = row["id"]
                old = db.execute("SELECT data FROM entities WHERE id=?", (entity_id,)).fetchone()
                old = json.loads(old[0]) if old else {}
                source = source_map.get(row["source_id"], {})
                observed = instant(row.get("observed_at"))
                last_seen = instant(old.get("last_seen"))
                usable = (row.get("complete") is True and source.get("status") == "ok"
                          and source.get("freshness") == "fresh" and observed is not None and observed <= now)
                gap = (observed - last_seen).total_seconds() if observed and last_seen else None
                continuous = usable and old.get("usable") and gap is not None and 0 <= gap <= min(source.get("freshness_seconds", 120), row.get("coverage_gap_seconds", 900))
                changed = bool(old and usable and row.get("revision") != old.get("revision"))
                since = old.get("continuous_since") if continuous else row.get("observed_at") if usable else None
                changed_at = row.get("observed_at") if changed or not old else old.get("last_changed_at")
                if changed and row["kind"] in ("worktree", "branch"):
                    sequence = old.get("sequence", 0) + 1
                    # Only material revision changes count; polling and first sight do not.
                    events.append({"id": f"transition:{entity_id}:{sequence}", "repo_id": row["repo_id"],
                                   "entity_id": entity_id, "category": row["kind"] + "_change",
                                   "occurred_at": row["observed_at"], "source_id": row["source_id"],
                                   "evidence": row.get("evidence", []), "auth": row.get("auth")})
                else:
                    sequence = old.get("sequence", 0)
                last = instant(row.get("last_activity_at"))
                if row["kind"] in ("worktree", "branch"):
                    last = instant(changed_at)
                history_since = instant(row.get("history_complete_since")) or instant(since)
                threshold = thresholds[row["kind"]]
                classification, reason = "unknown", "Current observation or inactivity coverage is incomplete"
                eligible = row.get("active") is True
                if usable and row.get("state") == "paused":
                    classification, reason = "exempt", "Paused in native task authority"
                elif usable and row.get("active") is False:
                    classification, reason = "exempt", "No active work under this rule"
                elif usable and eligible and last and last <= now:
                    idle = (now - last).total_seconds()
                    if idle < threshold:
                        classification, reason = "within threshold", "Qualifying activity is inside the inactivity threshold"
                    elif history_since and history_since <= now - timedelta(seconds=threshold):
                        classification = "potentially forgotten"
                        reason = "No qualifying activity in the covered inactivity interval"
                        if row.get("state") == "blocked":
                            classification, reason = "waiting", "Native task is blocked; owner review may be needed"
                finding = {**row, "finding_id": digest([entity_id, row["kind"], POLICY]), "rule": row["kind"],
                           "policy_version": POLICY, "threshold_seconds": threshold,
                           "classification": classification, "reason": reason, "evaluated_at": iso(now),
                           "last_activity_at": iso(last) if last else None,
                           "first_observed_at": old.get("first_observed_at", row.get("observed_at")),
                           "continuous_since": since, "freshness": source.get("freshness", "unknown"),
                           "freshness_seconds": source.get("freshness_seconds"),
                           "last_success_at": source.get("last_success_at"), "observation_gap_seconds": gap if not continuous else None}
                findings.append(finding)
                db.execute("INSERT OR REPLACE INTO entities VALUES (?,?)", (entity_id, encoded({
                    "revision": row.get("revision") if usable else old.get("revision"), "sequence": sequence,
                    "last_seen": row.get("observed_at") if usable else old.get("last_seen"),
                    "last_changed_at": changed_at, "continuous_since": since, "usable": bool(usable),
                    "first_observed_at": finding["first_observed_at"], "observation": row})))
            for event in events:
                occurred = instant(event.get("occurred_at"))
                if not occurred or occurred > now or event.get("repo_id") not in scope:
                    errors.append("Event timestamp or repository scope unknown; event excluded from totals")
                    continue
                event = {**event, "occurred_at": iso(occurred)}
                previous = db.execute("SELECT data FROM events WHERE id=?", (event["id"],)).fetchone()
                if previous:
                    previous = json.loads(previous[0])
                    if any(previous.get(k) != event.get(k) for k in ("repo_id", "occurred_at", "category", "entity_id")):
                        errors.append("Conflicting immutable event identity; original retained: " + event["id"])
                    elif event.get("auth") and previous.get("auth") != event.get("auth"):
                        db.execute("UPDATE events SET data=?,auth_key=? WHERE id=?", (encoded({**previous, "auth": event["auth"]}), encoded(event["auth"]), event["id"]))
                    continue
                db.execute("INSERT INTO events VALUES (?,?,?,?,?,?)", (event["id"], event["repo_id"],
                    event["occurred_at"], event["category"], encoded(event), encoded(event["auth"]) if event.get("auth") else None))
            start, end = day_window(now, zone)
            placeholders = ",".join("?" for _ in scope)
            # Native GitHub evidence is session-scoped even when its event identity persists.
            allowed_auth = sorted({encoded(s.get("auth")) for s in sources if s.get("status") == "ok" and s.get("auth")})
            auth_places = ",".join("?" for _ in allowed_auth)
            predicate = f"repo IN ({placeholders}) AND (auth_key IS NULL OR auth_key IN ({auth_places}))"
            params = [*scope, *allowed_auth]
            retained = [json.loads(row[0]) for row in db.execute(
                f"SELECT data FROM events WHERE {predicate} ORDER BY occurred DESC,id LIMIT 201", params)]
            totals = dict(db.execute(f"SELECT category,count(*) FROM events WHERE {predicate} AND category!='journal_evidence' GROUP BY category", params))
            window_totals = dict(db.execute(f"SELECT category,count(*) FROM events WHERE {predicate} AND category!='journal_evidence' AND occurred>=? AND occurred<? GROUP BY category", [*params, start, end]))
            evidence_count = db.execute(f"SELECT count(*) FROM events WHERE {predicate} AND category='journal_evidence'", params).fetchone()[0]
            for finding in findings:
                finding["related_evidence"], finding["unresolved_links"] = [], []
                for link in finding.get("links", [])[:50]:
                    match = db.execute(f"SELECT data FROM events WHERE id=? AND {predicate}", [link, *params]).fetchone()
                    if match:
                        finding["related_evidence"].append(json.loads(match[0]))
                    else:
                        finding["unresolved_links"].append(link)
            key = digest([sorted(scope), start, end, POLICY, thresholds])
            previous = db.execute("SELECT revision FROM reports WHERE id=? ORDER BY revision DESC LIMIT 1", (key,)).fetchone()
            revision = previous[0] + 1 if previous else 1
            report = {"id": key, "revision": revision, "run_id": run_id, "policy_version": POLICY,
                      "window_start": start, "window_end": end, "timezone": zone,
                      "evaluated_at": iso(now), "scope": sorted(scope), "window_totals": window_totals,
                      "cumulative_totals": totals, "accounting": "Unique source events; never summed report totals",
                      "journal_evidence_records": evidence_count,
                      "coverage": "complete" if not errors and sources and all(s.get("status") == "ok" and s.get("freshness") == "fresh" for s in source_map.values()) else "partial",
                      "counts_meaning": "Observed events only; missing sources are not zero activity"}
            db.execute("INSERT INTO reports VALUES (?,?,?)", (key, revision, encoded(report)))
        order = {"potentially forgotten": 0, "waiting": 1, "unknown": 2, "within threshold": 3, "exempt": 4}
        return {"schema_version": VERSION, "policy_version": POLICY, "generated_at": iso(now),
                "findings": sorted(findings, key=lambda f: (order[f["classification"]], f["id"])),
                "sources": list(source_map.values()), "loc": loc, "events": retained[:200],
                "events_limited": len(retained) > 200, "report": report, "errors": sorted(set(errors))}


def audit_text(feed):
    report = feed.get("report", {})
    lines = ["CommitandSee read-only work audit", "Report: " + str(report.get("id", "unknown")),
             "Revision / run: " + str(report.get("revision", "unknown")) + " / " + str(report.get("run_id", "unknown")),
             "Evaluated at: " + str(feed.get("generated_at", "unknown")),
             f"Window: [{report.get('window_start', 'unknown')}, {report.get('window_end', 'unknown')})",
             "Native task and approval authority unchanged.", ""]
    for source in feed.get("sources", []):
        lines.append(f"Source {source['id']}: {source.get('status')} / {source.get('freshness')}; observed {source.get('observed_at')}; last success {source.get('last_success_at')}; attempted {source.get('attempted_at')}; {source.get('reason', '')}")
    for finding in feed.get("findings", []):
        lines.extend(["", f"Finding {finding['finding_id']}: {finding['classification']}",
                      f"Entity: {finding['id']} | native state: {finding.get('native_state') or finding.get('state', 'unknown')}",
                      f"Rule: {finding['rule']} / {finding['threshold_seconds']} seconds",
                      f"Last activity: {finding.get('last_activity_at')} | observed: {finding.get('observed_at')}",
                      f"Freshness: {finding.get('freshness')} | last success: {finding.get('last_success_at')} | continuous since: {finding.get('continuous_since')}",
                      f"Reason: {finding['reason']}", "Evidence: " + encoded(finding.get("evidence", [])),
                      "Linked evidence: " + encoded(finding.get("related_evidence", [])),
                      "Unresolved links: " + encoded(finding.get("unresolved_links", [])),
                      "Missing evidence: " + encoded(finding.get("limitations", [])),
                      "Review: inspect native evidence; no action performed."])
    lines += ["", "LOC comparisons: " + encoded(feed.get("loc", [])),
              "Window activity: " + encoded(report.get("window_totals", {})),
              "Cumulative observed activity: " + encoded(report.get("cumulative_totals", {})),
              "Journal evidence (excluded from activity): " + str(report.get("journal_evidence_records", "unknown")),
              "Corrections: reruns replace this window's report; late events belong to their occurrence window."]
    return "\n".join(lines) + "\n"
