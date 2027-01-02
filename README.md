# CommitandSee

![CommitandSee banner](docs/images/commitandsee-readme-banner.svg)

**A local-first Git dashboard for unfinished work across repositories, branches, worktrees, and stashes.** Bring current working-tree state together with selected commit history so you can see what needs attention and where to pick up next.

The read-only **Work feed** joins local observations, GitHub branch/PR/Issue evidence,
the local provenance journal and native tasks discovered in Git or mapped explicitly.
Findings show
their rule, timestamps, coverage and explicit LOC baseline. Repeated scans update
reports without adding duplicate activity. See [Work feed and audit reporting](docs/WORK-FEED.md)
for configuration, defaults, authority boundaries and unknown states.

CommitandSee observes local checkouts read-only. It does not stage, commit, push, merge, reset, or delete work. It can also show published GitHub history for public repositories and, when configured, repositories you authorize through the GitHub App.

## Features

- Inspect staged, unstaged, untracked, and conflicted paths, linked worktrees, local branches, and stashes.
- Expand a worktree into separate staged, unstaged, and untracked views, then open a bounded per-file diff on demand.
- Group repositories by product and view commit activity and line-change trends over time.
- See ahead/behind comparisons against locally cached upstream refs and ancestry-based integration hints.
- Export a snapshot for offline review; examine exported data before sharing because it can contain project metadata.
- Use GitHub sign-in to select authorized repositories; private repository history is cached locally and remains on disk after disconnect/removal.

Diff content is not included in exported snapshots. File diffs are limited to 512 KiB and 4,000 displayed lines; binary content is identified but not rendered, and a changed fingerprint requires a fresh snapshot.

The dashboard is an observation aid, not authoritative GitHub pull-request, CI, deployment, or merge status. See [`VERIFICATION.md`](VERIFICATION.md) for checked behavior and limits.

## Quick start: Windows portable app

Check the [Releases page](https://github.com/TOTALLYMAJOR/CommitandSee/releases) for the current package and its release notes/checksum. The portable Windows package includes Python; **Git for Windows 2.37 or newer is required**.

1. Download and extract the complete ZIP (keep `_internal` beside the executable).
2. Open `CommitandSee.exe` and keep its console window open.
3. In the dashboard choose **Add repository → Local checkout** and enter an existing checkout's absolute path.

The app starts with an empty list and does not search your computer automatically. The launcher prints the dashboard URL if a browser tab does not open. Closing the tab does not stop the app; press Ctrl+C in the console to stop it.

To make the portable app available to devices on the same trusted private network, start it from PowerShell with:

```powershell
.\CommitandSee.exe --lan
```

The console prints one or more LAN URLs plus a fresh username and access key. Every request requires those credentials. If Windows Firewall asks, allow access only on **Private networks**. LAN mode uses unencrypted HTTP, so do not use it on public Wi-Fi or expose its port to the internet; use a VPN or an authenticated HTTPS reverse proxy for untrusted networks.

## Run from source

Requirements: Python 3.11+ and Git 2.37+. The source app does not require Node.js or third-party Python packages.

```bash
git clone https://github.com/TOTALLYMAJOR/CommitandSee.git
cd CommitandSee
python3 git_dashboard.py serve --repo /absolute/path/to/your/project
```

Open `http://127.0.0.1:8765`. On Windows, `py -3` can be used instead of `python3`. The server binds to loopback by default.

For authenticated access from other devices on the same trusted private network, add `--lan`. The console prints the private-network URL, username, and a new access key for that run:

```bash
python3 git_dashboard.py serve --lan --config /path/outside/your/checkouts/config.json
```

The default remains loopback-only. LAN mode does not provide HTTPS; never forward its port from your router or use it on an untrusted network.

For saved repository additions/removals, launch with a configuration file:

```bash
python3 git_dashboard.py serve --config /path/outside/your/checkouts/config.json
```

A minimal config is:

```json
{
  "title": "My workspace",
  "timezone": "UTC",
  "repositories": []
}
```

For an offline HTML report, run `python3 git_dashboard.py scan --repo /path/to/repo --output /path/to/activity.html`. See the [source setup and options](README.md#run-from-source) and [`config.example.json`](config.example.json) for additional configuration. Keep config and report files outside monitored repositories.

## Privacy and data

Local checkouts are inspected without changing their Git history or working files. The app stores observation state and downloaded remote Git objects in its application data/cache directories. Authenticated private history can contain private repository content even when no checkout is created. Disconnecting GitHub or removing a source **does not** erase downloaded caches.

The dashboard's JSON/HTML exports and repository paths may contain private information. Review exports before sharing, and never attach tokens, private config, or private repository data to an issue.

## Development

```bash
python3 -B -m unittest -v
npm install
npx playwright install chromium
node --test test_dashboard_browser.cjs
```

Node.js and Playwright are development-only requirements. Read [`CONTRIBUTING.md`](CONTRIBUTING.md) before opening a change.

## License

CommitandSee is licensed under the [MIT License](LICENSE).

### Preview this checkout

Double-click `preview_history.py` with Python associated, or run `python -B preview_history.py`.
The browser opens Commit history on an available loopback port. Press Ctrl+C
in the launching terminal to stop the server and remove temporary observations.
