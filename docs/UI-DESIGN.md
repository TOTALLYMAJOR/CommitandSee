# Live dashboard UI direction

## Local commit history · 30 December 2026

The owner selected the supplied Git history screenshot's visual style and
Canvas + HTML. Keep the Attention Queue and inline inspection. Use a charcoal
surface, 37px rows, colored branch paths, outlined refs and compact metadata.
Draw only ancestry on canvas. HTML buttons retain subject, author, hash,
selection and parent details. Search moves through matches without hiding
intervening ancestry. Narrow screens prioritize the subject and hash.
Use local initials and browser fonts. No copied assets or external requests.

In live mode choose a registered local repository and load its snapshot.
Compare merge 2640158 to Git parents e67c98d and d5e4802. Show at most 200
commits, identify partial history and cached refs, and distinguish the latest
worktree observation from this on-demand read. Read declared WALE task-store
counts and up to 100 task IDs at HEAD only. Show native status, dependency IDs
and whether evidence was recorded. Keep titles and evidence bodies private.
These observations cannot attest to agents, checks or releases.
Owner decision for CAS-06, CAS-07 and CAS-18: only verified WALE-native
records bound to this repository and the entire commit ID can establish agent
or check activity. Otherwise show unavailable. Never use a name, subject,
prefix, operator text or task status as a substitute. Keep this data out of exports. See CAS-01 through CAS-18 in backlog.json.

During a live scan, enable history once Git identifies the registered local
checkout. Mark unobserved worktrees as unknown. Update the observation label
as the dashboard refreshes without replacing the selected graph snapshot.
The analytics scan and the graph have different coverage. A visible graph
does not mean that worktree or history statistics have finished loading.
Visual acceptance and release qualification remain open.

## Attention Queue local concept — November 17, 2026

The owner requested a local preview after selecting the Attention Queue direction
and the existing Python plus native HTML/JavaScript stack. The isolated preview
is at `previews/attention-preview.html`, generated from the current dashboard
template and synthetic demo data. Scope filters precede an attention and coverage
summary, then the review queue. Analytics is collapsed initially. Existing inline
inspection remains available; the offered desktop side-panel alternative remains
unselected. No production collector or application template is changed by this
preview. No packages, accounts, or external assets are added.

First observable proof: native Chromium rendered the local file at 1440x1000 and
390x844 without document overflow. Mixed, clean, and unavailable sample states,
Analytics expansion, and explicitly illustrative file diffs were exercised.
This is implemented prototype evidence, not owner visual acceptance or a live
repository feature. Watchers, metadata classification, and churn filtering are
not implemented by this composition preview. Runtime and battery costs remain
unmeasured. Rebuild and validation details are in `previews/README.md`.

Owner selected November 5, 2026: the supplied black/navy glass dashboard,
emerald and indigo accents, six metrics, paired charts, repository table, review
tabs, and animated topographic background. The follow-up technology choice was
local CSS, inline SVG icons, and native WebGL. No CDN or new packages.

The existing collector schema, safe text rendering, independent evidence states,
accessible native selects, keyboard charts, tables, exports, and CSP are retained.
The background is decorative: reduced motion draws a static frame; hidden tabs
pause animation. Rendering is capped at approximately 30 frames/second, DPR 1.5,
and two million pixels. CSS supplies a fallback, including when a software
renderer is reported. Battery/GPU cost is unmeasured; earlier browser captures
produced WebGL ReadPixels performance warnings.

The added local repository dialog accepts an existing absolute checkout path,
optional display name, and product. Same-origin loopback POST writes only the
application-owned registry beside the fixed dashboard configuration, outside
monitored repositories. The base JSON remains unchanged. It validates Git
identity, rejects shared common-directory duplicates, preserves unrelated config
fields, and rejects externally changed config. It does not clone or fetch.
Static reports cannot add repositories. WSL users enter Linux or /mnt/c paths.

First implemented proof: actual live portfolio captured at 1440x1000 and mobile
390x844, no page overflow or external asset requests observed. Native browser
form submission inserted a disposable Git fixture, persisted it, and subsequently
showed an observed row. Repository filtering survived automatic refresh. This is
local implementation evidence, not owner visual acceptance or release proof.

The portfolio configuration selected 72 source checkouts using locally available
commits since November 5, 2025; linked worktrees were deduplicated. Independent
clones remain separate and can share history. This is not a GitHub updatedAt
query. Discovery exclusions and failures are retained in the private local
repository-discovery-12-months.json report, outside version control. Full scan
cost, especially Windows-mounted checkouts, remains an operational limitation.

## Owner correction: keep local, allow public

The owner clarified that repository insertion must also accept public remote
repositories. The existing local option remains. The same dialog now defaults
to Public GitHub repository and offers Local checkout. No visual direction was
reopened. Published default-branch history comes from an anonymous, isolated bare
Git cache outside monitored worktrees. Local work, unpublished commits, stashes,
PRs and CI remain explicitly unobserved for a public-only source.

First real public proof: browser submission of octocat/Hello-World persisted its
canonical URL and collected default branch master at
7fd1a60b01f91b314f59955a4e4d4e80d8edf11d alongside the existing local fixture.
This public sample has no commits in the selected recent window; the observed
zero history count is distinct from its unavailable local-work counts.

## Review fixes and repository removal — November 5, 2026

OWNER INTENT: fix the five reproduced review defects and add repository removal.
The owner selected removal only; GitHub sign-in/import is outside this change.
The existing visual direction and local CSS, SVG, and native WebGL technology
remain selected. No new runtime package, account, paid service, or external asset
is required.

AGENT INFERENCE: use the existing repository table for a Remove action with a
confirmation naming the source. Removing a row stops monitoring and records
removal overrides in the companion registry; it does not delete checkout files, observation
history, or public caches. Combined linked-worktree aliases are removed together.
Sources also passed with --repo remain controlled by the launch command.
AGENT ADDITION: none.

The registry transaction must succeed before removal is shown as complete.
Failed writes retain the row; a completed in-flight scan must not restore it.
Removing the selected repository returns filtering to the remaining selection.
Automatic refresh must preserve chart keyboard focus and selected dates, plus
expanded changed-path details. A delayed add response must not erase input in a
subsequently reopened form.

First implemented proof: a disposable local repository was removed through the
live page and remained absent after collector restart. The remaining repository,
unrelated configuration metadata, and both fixtures' checkout and Git bytes were
preserved. Desktop 1440x1000 and mobile 390x844 captures showed the retained row
and Remove control without document overflow. Browser regressions cover refresh
interaction continuity and delayed form completion. See VERIFICATION.md for the
execution boundaries; this is local validation, not owner visual acceptance.

Follow-up accessibility refinements preserve this direction: chart containers
are named groups around their keyboard sliders; review panels accept keyboard
focus; a disappearing worktree returns focus to its review panel; the repository
dialog wraps keyboard focus at its boundaries. Automated checks cover desktop,
mobile, and dialog states, with manual keyboard assertions in the browser suite.

## Working-tree diff review — owner selections November 14, 2026

OWNER INTENT: compare the working tree with HEAD using separate staged and
unstaged views, identify untracked files, expand a file to read its diff, and show
a compact overview of file counts, change types, additions, and deletions.

The owner selected nested Staged / Unstaged / Untracked views inside the existing
worktree disclosure. The overview precedes the tabs; file rows identify their Git
change type and expand in place. The existing black/navy glass direction, emerald
and indigo accents, review hierarchy, responsive behavior, and reduced-motion
handling remain unchanged.

The owner selected bounded on-demand diff retrieval through the existing local
Python server. The snapshot keeps status, fingerprints, and aggregate counts;
opening a file sends its observed repository, worktree, layer, path, and fingerprint
to a same-origin endpoint. The endpoint accepts only registered local worktrees and
observed paths, rechecks the fingerprint before and after reading, disables external
diffs and text conversion, and returns at most 512 KiB / 4,000 displayed lines.
Binary content is labeled but not rendered. Diff content stays outside snapshots
and exports. No package, external asset, paid service, or repository write was added.
AGENT ADDITION: none.

First implemented proof: four focused Python tests passed for staged/unstaged/
untracked separation, unobserved and stale-request rejection, and loopback serving.
A live browser flow against this checkout expanded the Unstaged dashboard file and
rendered its real diff; desktop and emulated 390x844 checks reported no document or
change-panel overflow. The optional Playwright regression is present but was not
executed in this restored checkout because the Playwright module is not installed.
These are local implementation checks, not owner visual acceptance or release proof.

## Social preview — owner direction selected November 5, 2026

OWNER INTENT: a product-first GitHub sharing image, with the CommitandSee name,
a short headline, and a labeled demo dashboard crop. Retain the existing dark
and emerald identity. This is repository presentation, not an app redesign.
AGENT INFERENCE: make the name and core promise readable at sharing-card size;
use the bundled synthetic demo so no private workspace data enters the asset.
AGENT ADDITION: none. The owner selected reproducible local HTML/CSS composition
with an actual demo screenshot. The final 1280×640 PNG shows the headline beside
the actual metrics and charts, with an uncut synthetic-data label. The renderer
blocks network requests. The PNG and source are in docs/images/social-preview.png
and docs/social-preview.html; rendering is implementation proof, not owner visual
acceptance or evidence that GitHub Settings has been updated.

## Portable startup — owner request November 5, 2026

The owner requested an installer or portable ZIP that opens the dashboard in a
browser and named PyInstaller as a bundling option. The implementation uses a
Windows-specific one-folder ZIP: Python is bundled, Git is checked as a prerequisite,
saved data is outside the extracted program, and the existing dashboard handles
repository setup. The console remains visible for errors and Ctrl+C shutdown.
This is a startup/distribution addition within the existing app direction; no
new app skin, installed service, or automatic updater is introduced. Native
executable validation is recorded separately in VERIFICATION.md.

## Windows application icon — owner selections November 15, 2026

OWNER INTENT: give CommitandSee a recognizable icon when the portable executable
appears in the Windows taskbar. The owner selected the C+S monogram direction and
the deterministic Pillow generation pipeline; no custom adjustment was requested.

AGENT INFERENCE: use a dark-green rounded tile with a mint C and gold S, matching
the README banner while remaining text-free and legible at small taskbar sizes.
The letters are custom geometric strokes rather than a bundled font. The checked-in
PNG is the design proof and the multi-resolution ICO is embedded by PyInstaller.

Constraints and assumptions: preserve the existing dashboard visual direction,
add no runtime dependency, include 16- through 256-pixel icon frames, and keep the
asset regenerable. The first observable proof is the generated PNG; final proof is
the icon extracted from and displayed by the packaged executable on Windows.

## GitHub repository picker — owner selections November 5, 2026

OWNER INTENT: connect a GitHub account, search the repositories it can access,
select repositories, then add only that selection. The owner selected the
searchable picker first and built-in read-only GitHub App device authorization
second. This later authorization opens GitHub sign-in and private-history import;
it supersedes the earlier removal-only exclusion for this feature. It does not
change the selected glass skin, native controls, CSS/SVG/WebGL technology,
existing charts, local-checkout flow, or manual public-URL flow.

AGENT INFERENCE: a **Connect GitHub** control opens a **GitHub repositories**
dialog. **Sign in with GitHub** displays a code and a link to GitHub; credentials
are entered on GitHub, not in the dashboard. After authorization, a searchable
checkbox list and **Add selected** action allow deliberate source selection.
Signing in and discovering repositories do not automatically register or fetch
all of them. AGENT ADDITION: none.

| State | User-visible behavior and relationship |
| --- | --- |
| Publisher setup absent or invalid | Explain the missing configuration and link the setup guide; ordinary users use the bundled registration, and local/public repository controls remain usable |
| Signed out | Offer sign-in and explain that credentials last for the app session |
| Device authorization pending | Show the code and GitHub link with pending feedback and cancellation; keep the dialog usable by keyboard |
| Expired or declined authorization | Explain the result and offer a fresh sign-in |
| Signed in, loading repositories | Show a genuine loading state without invented repository results |
| No accessible repositories | Explain app installation, repository selection, and possible organization approval; offer **Configure repository access on GitHub** and **Refresh list** |
| Repositories available | Search by repository name, select explicit rows, and add only the selected sources; preserve failed additions for correction |
| Added | Persist non-secret source choices in the companion registry and show queued collection in the existing repository table |
| Disconnected or app exited | Forget session credentials; keep saved choices and mark authenticated sources **Sign in required** rather than clean or zero |

The GitHub App requests Contents and Metadata read access only, supports
installation on any account, and uses device authorization without an embedded
client secret or private key. User authorization and repository installation
grants are separate. Organization approval is external and must not be presented
as complete merely because the user is signed in. The owner supplied the official
CommitandSee registration, which is bundled as public defaults; ordinary users
do not enter Client IDs or register an app. Publisher overrides use
`github_app.client_id` and `github_app.app_slug`, with environment overrides
documented in [GITHUB-APP-SETUP.md](GITHUB-APP-SETUP.md).

Access and refresh tokens are memory-only and forgotten on disconnect or process
exit. Closing the browser tab does not end the process. Saved selections survive
restart. Disconnect clears the app's collected authenticated results, but it
does not delete downloaded private Git objects; removal also retains caches.
Explicit cache deletion after stopping the app is a separate user action.
Private source metadata and exports must not be treated as public sample data.

Remote **GitHub repository** rows provide published default-branch history,
including authorized private history. They cannot establish local changes,
stashes, unpublished commits, PR state, or CI. Local sources remain necessary for
local-work visibility. Keyboard focus, status announcements, narrow layouts,
reduced motion, cancellation, expired authorization, empty access, access failure,
and partial add results must remain usable within the existing direction.

First local integration proof: an actual loopback HTTP flow using the auth core
and a stub provider completed authorization, selected import, disconnect, and
restart in 0.579 seconds. Credentials were absent from responses and saved files.
This is local fixture evidence, not GitHub authorization. A separate public API
read matched the owner-supplied CommitandSee registration, Client ID, slug, and
read-only Contents/Metadata permissions with no subscribed events.

First provider-backed proof: the owner completed GitHub device authorization in
an isolated local source preview, selected one private repository through the
picker, and observed its collected history. Safe HTTP counters confirmed a
connected session, one authenticated repository, one private repository, history
available for that repository, and zero collection errors. This record excludes
the account identity, repository name/path, device code, and all tokens.

The source Python suite ran 145 tests: 141 passed and four platform-specific
checks skipped, in 27.224 seconds. The final browser suites passed 26 cases in
each of Chromium, Firefox, and WebKit, including cross-tab session changes,
failed status verification, keyboard controls, and a 500-repository picker at
desktop and mobile sizes. All 27 scoped axe scans reported no tested violations.
Native portable validation is recorded in VERIFICATION.md. Organization-policy
variants, complete visual acceptance, and release acceptance are not established
by the single live flow. The owner's acknowledgement resolved the reported
private repository issue; it was not full release acceptance. The older
v0.2.0-rc.1 binary does not contain this feature.

## Work feed implementation proof — 2026-12-10

The approved Attention Queue direction is extended within the existing Python
standard-library server and HTML/JavaScript interface. Findings precede collapsed
analytics; native status, inactivity thresholds, source freshness, evidence and
LOC baselines are expandable. No new visual direction or framework is introduced.

An isolated live Git/task fixture passed the browser journey for repeated polling,
one content edit, evidence expansion, native task reconciliation, audit download,
keyboard access and narrow-screen overflow. The complete browser run recorded
60 passes, zero failures and two optional accessibility skips. Desktop and mobile
captures were inspected at `output/playwright/work-feed-desktop.png` and
`output/playwright/work-feed-mobile.png`. These establish tested fixture behavior,
not owner visual acceptance, live private GitHub access or deployment.
