# Read-only work feed and audit reporting

The feed is an observer. Native Git, GitHub, task systems and approval records remain
authoritative. It does not change tasks, create comments, approve, close, stage,
commit, push, merge or fetch into monitored checkouts. SQLite stores derived
observations outside monitored worktrees and Git directories. Existing GitHub
history collection may still fetch into its own application cache.

## Run

Use the existing `serve` command with your configuration. The default local scan
interval is 30 seconds. `serve` supplies an observation-state path automatically.
For recurring `scan` reports, supply the **same** external `--state` path every run:

```powershell
python -B git_dashboard.py scan --config C:/monitor/config.json --state C:/monitor/observations.json --output C:/monitor/report.html --json C:/monitor/report.json --audit C:/monitor/audit.txt
```

Keep configuration and all report destinations outside monitored checkouts.
Without `--state`, a one-shot scan retains the original Git report but marks its
persistent feed unavailable. Storage is `<state>.feed.sqlite3`; do not delete it
between runs if you need continuity. This is a new application-owned database;
foreign application IDs and unsupported schema versions are refused, not migrated.
Set `work_feed.enabled` to false to disable collection without deleting evidence.

The Attention Queue appears before analytics. Expand a finding to inspect its
native status, rule, evidence and timestamps. Coverage, recent events and explicit
LOC comparisons have separate disclosures. The audit export includes the full
configured scope; dashboard filters do not silently change its accounting scope.

## Sources and configuration

`work_feed` accepts `enabled`, `github`, `journal`, `discover_tasks`, `task_sources`, and `thresholds`.
Unknown configuration keys are rejected. Thresholds are integer seconds.

The journal defaults to `~/.codex/audit/development-provenance.jsonl`; set `journal`
to another path or `null` to disable its reader. Only records matching configured
local checkout/worktree paths are retained. Raw asks, tool inputs and outputs are
not copied. The reader checks canonical record hashes and chain continuity as it
advances its bounded cursor. Truncation, replacement, malformed records, incomplete
last lines and catch-up limits remain visible. Previously consumed bytes are not
continuously rehashed. This is not an independent authenticity attestation.
Unresolvable historical repository paths do not discard other verified records.
Their count is persisted with the cursor and keeps journal coverage partial across
later batches; missing attribution is never silently upgraded to complete.

GitHub collection runs in one bounded background worker, no more often than every
five minutes for an unchanged scope. It honors rate-limit retry delays, caps each
cycle at 40 requests and stops starting requests after 25 seconds. Requests retain
the existing ten-second timeout and response-size cap. List pagination is capped
at five pages per resource; incomplete coverage is unknown. The next local scan
incorporates completed remote observations. A one-shot scan can therefore show
remote collection pending; use `serve` for continuous remote observations.

Public sources use anonymous GET requests. Credentials are used only for
repositories explicitly selected through the existing GitHub App session. Issues
and pull-request read permissions may be needed in addition to Contents; the app
does not expand permissions automatically. Logout/session changes remove private
feed evidence and withhold affected report totals. Derived storage, like existing
history caches, remains on disk; it is not a credential store.

### Automatic task discovery

By default the feed reads the monitored local commit and the fetched default
branch for remote repositories. It uses the existing authorized GitHub session
for private repositories. No extra checkout or task file is created. Set
`discover_tasks` to false to use only explicit mappings. An explicit mapping
for a repository takes precedence. A local and remote copy sharing a repository
identity use the local revision once. Uncommitted task edits are outside this
snapshot and can be read with the explicit file mapping below.

Supported sources are a JSON-formatted `devctl.yaml` v2 declaring one active
`.dev/tasks` task store (v2/v3 JSON packets), or a single root `tasks.json`
or `backlog.json` containing an array or a `tasks` array. Records require
unique IDs, titles and native status strings. The reader refuses ambiguous
sources, symbolic links, unsupported layouts and batches over 1,000 tasks or
8 MiB. It never runs project commands or follows manifest-supplied paths.

Findings carry the native ID, status, file path and exact commit. A missing
substantive `last_activity_at` leaves inactivity unknown for open work.
Commit dates and scans cannot reset that clock or create task activity events.
Completed and cancelled records are exempt. No detection grants approval or
changes the source. Unsupported sources stay unknown.

### Explicit file mappings

Use an explicit JSON mapping for other native local task files. No file is rewritten:

```json
{
  "work_feed": {
    "enabled": true,
    "github": true,
    "thresholds": {"worktree": 86400, "branch": 259200, "pr": 604800, "task": 604800},
    "task_sources": [{
      "id": "team-backlog",
      "path": "C:/work/project/tasks.json",
      "repository": "C:/work/project",
      "records_key": "tasks",
      "history_complete_since": "2026-12-01T00:00:00Z",
      "fields": {
        "id": "id", "title": "title", "state": "status", "updated_at": "updated_at",
        "last_activity_at": "last_substantive_activity_at", "event_id": "activity_event_id",
        "owner": "owner", "approval_reference": "approval_record"
      },
      "states": {"doing": "active", "paused": "paused", "blocked": "blocked", "done": "closed"}
    }]
  }
}
```

Replace the example timestamps/mappings with native evidence. `records_key` is
optional for a top-level array. Dotted field paths are supported. IDs must be
unique. `history_complete_since` is a source-owner coverage assertion, not a date
the feed invents. `updated_at` alone never establishes substantive activity.
Unmapped statuses, missing activity timestamps and unsupported formats are unknown.
An event ID is needed to count a native task update; polling does not create one.
GitHub Issues retain their own authority; no title-based cross-system matching is
performed. Evidence without an exact repository/native identity remains unjoined.
Optional `fields.commit_sha` maps an exact commit SHA in this repository;
`fields.links` maps an array of exact feed event IDs. Resolved evidence is shown
without changing task state. Unresolved links remain explicit unknowns.

## Rules and epistemic boundaries

| Rule | Default | Clock reset |
| --- | --- | --- |
| Dirty worktree | 24 hours | Observed content, index or HEAD change |
| Unpublished branch work | 72 hours | Branch-tip or verified publication-state change |
| Open PR | 7 days | Native timeline work/review/discussion/state event or observed head change |
| Active task | 7 days | Explicit native substantive activity timestamp |

Calendar time includes weekends. Paused tasks are exempt; blocked tasks show
`waiting`. Closed/clean entities are exempt only when their source is readable.
Bot discussion, label-only changes, audit reruns and journal summaries do not reset
activity clocks. First observations establish a baseline, not a new activity event.
Content hashing excludes timestamps, so merely touching a file is not activity.
Changed-content reads are bounded at 8 MiB/file and 32 MiB/worktree; unsupported
symlinks/reparse paths or concurrent changes make the fingerprint unknown.

Local evidence becomes stale after 120 seconds; remote evidence after 900 seconds.
Findings include source status, observed/last-success/evaluated timestamps,
continuous coverage, threshold, last activity, revision and evidence limitations.
An observation gap breaks the local inactivity interval. Historical data remains
inspectable but cannot establish current state. Unknown is never zero or clean.

Publication is checked against freshly enumerated **GitHub branches**, using exact
SHAs and locally available ancestry objects. Cached local remote refs alone are
insufficient. Missing objects are not fetched. Tags and PR-only refs are outside
this publication claim. A missing remote branch does not prove unpublished work.
PR state comes from GitHub; it never automatically closes a native task or grants
approval. Journal entries remain reported evidence, not test/deployment proof.

## LOC and accounting

Staged LOC is HEAD to index; unstaged LOC is index to tracked worktree; net LOC is
HEAD to tracked worktree. Never sum staged and unstaged to obtain net. Untracked
files are separate. Branch LOC uses the merge base with the selected history ref,
recording both exact SHAs. Daily LOC compares the last complete observation from a
prior local calendar day to the current selected-ref SHA; timestamps disclose gaps
and there is no fabricated midnight snapshot. Missing baselines/objects, conflicts
and unsupported observations yield unknown. Unborn staged comparisons use Git's
empty tree; net remains unknown. Binary files have no numeric LOC.

All comparisons record exclusions and metric version. Existing configured
exclusions apply; tracked tests/docs are included otherwise. Repository identity
is the accounting unit. Product filters select those repositories. No service or
workstream attribution is guessed. LOC is change volume, not productivity.

Commits use canonical repository identity plus SHA. Native events use source
identity plus native event ID; local transitions use worktree/branch identity plus
a persisted sequence. Journal IDs are retained as **evidence counts**, excluded
from activity totals so reports about reports cannot inflate work activity.

Daily windows are half-open `[start,end)` in the configured timezone (default
America/Chicago), persisted in UTC with DST-aware boundaries. Report keys include
scope, window and policy; executions have separate run IDs and increasing report
revisions. Unique event totals are queried from the evidence store, never summed
from reports. Late events belong to their occurrence window; rerunning that window
revises its totals. Identity conflicts are reported and the original is retained.
Totals are observed counts, not complete-work claims when coverage is partial.

## Audit template and verification

`--audit` writes a text report with report key/revision/run, window, source coverage,
findings, native status, rule/threshold, last activity, evidence, limitations, LOC
baselines and unique activity counts. `Export audit` offers equivalent feed data
from the dashboard. Neither performs the recommended human review actions.

Run `python -B -m unittest -v test_work_feed` for accounting and disposable Git
checks. Run the browser suite with an existing Playwright module and installed
browser. Provider fixtures establish adapter behavior, not live private-account
authorization or owner acceptance. Missing native task configuration remains an
operational unknown, not a reason to invent task records.

### Sample audit record (illustrative, not an observed finding)

```text
Report: <stable scope/window/policy key>; revision: <n>; run: <unique run ID>
Window: <UTC start inclusive> to <UTC end exclusive>; timezone: America/Chicago
Source: <native source ID>; coverage: complete | partial | unknown
Attempted: <UTC>; observed: <UTC or unknown>; last success: <UTC or unknown>
Finding: potentially forgotten | within threshold | waiting | exempt | unknown
Entity: <canonical repository + native entity ID>; owner: <native owner or unknown>
Native state / approval reference: <unchanged source values>
Rule: <rule ID>; threshold: <seconds>; last qualifying activity: <UTC or unknown>
Continuous coverage since: <UTC or unknown>; missing evidence: <limitations>
Evidence: <source locator, event IDs, exact SHAs>; explicit links: <resolved/unresolved>
LOC: <measure>; baseline: <exact SHA>; target: <SHA or observed tree fingerprint>
Added/deleted: <counts or unknown>; exclusions: <configured paths>; metric version: <v>
Accounting: <unique events by category>; journal evidence: <separate unique count>
Next action: owner reviews the native record; no state or approval mutation.
```

Provider contracts: [GitHub timeline events](https://docs.github.com/en/rest/issues/timeline),
[GitHub commit comparisons](https://docs.github.com/en/rest/commits/commits),
and [SQLite transaction handling](https://docs.python.org/3/library/sqlite3.html#transaction-control).
