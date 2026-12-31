# Starting a Codex Harness: Evidence and Scenario Guidance

Research date: 2026-11-16. The recommendations in this report remain proposals.

## Constitution ratified on 2026-12-15

The owner approved the constitution reviewed as `1.0.0-draft.1`. Its normalized
Git blob matched the recorded prefix `82dfe74`. The constitution in the
`speckit-adoption` worktree now records version `1.0.0` and the ratification date.
The temporary review note was removed. Direct file checks confirmed that the
five principles, constraints, release gates and amendment rules were preserved
and that both contributor guide links resolve.

This entry supersedes the earlier pending status. The constitution remains
uncommitted in that worktree. Integration into main and automated enforcement
are separate from this approval.

## Constitution correction completed: 2026-12-06

At the owner's explicit request, the adoption worktree's constitution was corrected
to `1.0.0-draft.1`, marked Draft, and left pending owner ratification. Its governance
paragraph now describes proposed authority until ratification. Repeated runtime,
test, demo-generation, and checksum procedures now reference the existing
`CONTRIBUTING.md` sections. Core principles and design constraints were preserved.

Validation passed: file readback, exact preservation of the core-principle block,
reference targets and heading anchors, removal of the obsolete ratification claim,
and trailing-whitespace checks. These were documentation checks, not application or
release tests. Graph MCP timed out and the CLI could not create its secure
coordination endpoint; the checks used authorized direct-source evidence.

The December 5 status defect is resolved in the draft. Ratification, broader rule
provenance review, integration into main, and skill activation remain unestablished.
This correction neither commits the files nor adopts the constitution as policy.

## Repository revalidation: 2026-12-05

**Verdict: the governance concerns remain valid; the skill-availability advice needs qualification.** This section supersedes the November local-state statements where they differ. The earlier external-source research remains a dated assessment; upstream projects and the literature were not re-researched in this pass.

| Earlier finding | Current evidence | Result |
| --- | --- | --- |
| Main and adoption are separate worktrees | `git worktree list --porcelain` still shows `main` and `speckit-adoption`, both at `b4f3a63d60121f255be7accc3e2ef02a218a7d6a` | Still valid |
| Spec Kit is not adopted through the checked paths on main | Main has no root `AGENTS.md`, `.agents/skills`, `.codex/skills`, or `.specify/memory/constitution.md`; adoption still reports untracked `.agents/` and `.specify/` | Still valid within those exact paths |
| Constitution claims premature ratification | Direct read still shows `initial ratification`, an assertion of governing authority, and `Ratified: 2026-11-16`; owner ratification remains unestablished in this conversation | Correction still needed |
| Constitution repeats operational details | Its runtime, test, demo-generation, and release sections overlap the current `CONTRIBUTING.md` | Reference existing authorities during revision |
| Matt's documentation skills are locally present | `writing-for-agents/SKILL.md` and `grill-with-docs/SKILL.md` remain readable under the user-level `.agents/skills` directory | Files present; discovery, provenance, and upstream parity not established |
| Superpowers 7.0.1 is cached at the cited path | The previously inspected `superpowers/7.0.1/skills/using-superpowers/SKILL.md` path is absent | November presence claim is stale; no claim about every possible installation |

The current advertised host skill catalog supplies `ad-docs` and `ad-plan` entry points. The inspected `ad-docs` instructions route specialist procedures through a retained-recipe catalog and require preserving current authority. The inspected `ad-plan` catalog still names `grill-with-docs` and Superpowers recipes; a catalog reference alone does not establish that its source remains present or usable. Use the advertised documentation entry point for this host, and verify any retained recipe before invoking it. Matt's authoring principles remain a reasonable candidate method, not a newly measured advantage or an automatically active repository workflow.

The direct constitution read confirms the status defect and duplicated operating guidance, not the correctness or implementation of every product rule. Main's `docs/UI-DESIGN.md` now has an uncommitted modification, along with additional preview/critique artifacts. This pass preserved those changes and did not assess visual direction. Any future constitution edit must consult the then-current design authority rather than freezing the November presentation description.

**Evidence boundary:** Verify-tier discovery attempted the advertised/normalized graph MCP route, which timed out. The installed CLI fallback failed with `MODULE_NOT_FOUND` for its `codebase-memory-mcp/bin.js` target. No working graph route remained for an index repair or coverage check. Graph-backed document conclusions are `GRAPH_COVERAGE_BLOCKED`; the bounded Git, file-presence, contributor-guide, skill, and constitution findings above are `DIRECT_SOURCE_VERIFIED` under the standing recovery authorization. This is not a repository-wide absence or architecture audit.

The constitution's observed SHA-256 is `F4B9CAE3E8A3D6572F00649CB8BF432BFBAB997D9AB0E38C7E6466AC065803F4`. This identifies the inspected bytes; no earlier hash comparison or approval is implied. The report remains untracked, so commit chronology cannot establish its freshness. The check used actual file contents and worktree state.

**Next action:** revise the constitution's draft/ratification status, substantiate proposed rules, and replace duplicated procedures with references. This revalidation changed only this report. It did not edit or ratify the constitution, enable skills, repair global tooling, run application tests, or establish release readiness.

## Recommendation

Start with Codex's existing execution environment, a concise repository instruction entry point, reproducible run/check commands, explicit task outcomes, and a reliable review loop. Add durable plans for substantial work and skills for recurring procedures. Keep GitHub Spec Kit as an optional specification workflow for changes that benefit from it. Do not make its complete feature workflow the entry requirement for every repair.

For the immediate governing-document task, use the locally available Matt Pocock `writing-for-agents` guidance as the authoring method. Use `grill-with-docs` when consequential terminology or decisions remain unresolved. Retain the owner's Spec Kit selection for specification artifacts. Evaluate Superpowers separately if a coordinated development lifecycle is wanted. This recommendation follows the installed-skill comparison below; it is not a measured performance ranking or activation of those workflows.

This is a synthesis of converging vendor guidance and mixed empirical evidence, not a measured industry-wide consensus. The strongest agreement concerns relevant context, observable verification, scoped work, and separation of guidance from enforcement. There is no demonstrated universal best directory tree, instruction length, agent count, or document generator.

Here, a **harness** means the environment around the model: tool access, permissions, context selection, execution, feedback, recovery, and evidence. Governing documents describe parts of that environment. They do not themselves implement access controls, verify a release, or establish owner approval.

## What the primary sources establish

**OpenAI product guidance.** Codex's current best-practices guide recommends stating the goal, relevant context, constraints, and completion criteria; planning difficult or ambiguous tasks; keeping `AGENTS.md` short and practical; adding rules after repeated mistakes; and creating focused skills from proven recurring work. It recommends adding integrations when they remove a real manual loop. This supports incremental configuration rather than a mandatory large starting package. [OpenAI: Best practices](https://learn.chatgpt.com/guides/best-practices)

**OpenAI engineering experience.** Its February 11, 2026 harness report describes an approximately 100-line `AGENTS.md` used as a navigation entry point, with deeper repository documents, executable validation, and observable application behavior. Small changes use lightweight plans; complex changes use versioned execution plans. This is experience from one unusually agent-oriented environment, not a requirement to copy its entire documentation or observability stack. [OpenAI: Harness engineering](https://openai.com/index/harness-engineering/)

**Newer OpenAI guidance sharpens this advice.** Read documents when relevant, rather than requiring the whole stack before a typo fix. Oversized skill catalogs and broad triggers can waste context; reassess recipes as models change. This does not revoke existing owner requirements. [OpenAI: Rethinking skills and prompts](https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra)

**Anthropic product guidance.** Current Claude Code guidance distinguishes model-interpreted instructions from controls executed by the harness. It recommends concise persistent instructions containing information the agent cannot readily infer, useful checks, task-specific skills, and deterministic enforcement for rules without exceptions. A stronger adjective in a prompt is not equivalent to a permission boundary or CI gate. [Anthropic: Best practices](https://code.claude.com/docs/en/best-practices)

**GitHub product guidance.** GitHub distinguishes persistent instructions, skills for particular tasks, tools supplying capabilities, and hooks executing lifecycle logic. It explicitly says instructions do not guarantee compliance and advises specialized guidance when a procedure would distract from ordinary tasks. This is independent support for separating stable guidance from occasional workflows. [GitHub: Comparing customizations](https://docs.github.com/en/copilot/concepts/customizations/comparing-customizations)

**Long-running work is model-dependent.** Anthropic's November 2025 experiment used initialization, incremental features, progress artifacts, and browser verification to address incomplete handoffs and premature completion. Its March 2026 follow-up removed explicit context resets when a different model made them unnecessary, while exploring planner/generator/evaluator roles. These are engineering experiments, not proof that every task requires several agents or a perpetual loop. The durable lesson is to retain sufficient state and test outcomes; reassess orchestration as models change. [Earlier experiment](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents), [March 2026 follow-up](https://www.anthropic.com/research/harness-design-long-running-apps)

**Empirical findings are mixed.** Gloaguen et al., version 3 revised September 29, 2026, report that repository context files did not generally improve success and raised inference costs by over 20% on average in their evaluated settings. They identify non-standard practices as a useful application. Separately, Lulla et al., version 2 revised March 30, 2026, studied 10 repositories and 124 pull requests and reported 28.64% lower median runtime and 16.58% fewer output tokens, with comparable completion behavior. Different tasks, measures, and experimental designs prevent treating these numbers as interchangeable. Neither predicts CommitandSee's improvement. The appropriate response is a local comparison, not a universal claim that instruction files help or hurt. [Gloaguen et al. v3](https://arxiv.org/abs/2602.11988v3), [Lulla et al. v2](https://arxiv.org/abs/2601.20404v2)

## Proposed minimum starting structure

The following is our proposed allocation of responsibilities, not a vendor-mandated scaffold. Reuse existing files and commands wherever possible; filenames marked optional are examples, not files created by this research.

```text
AGENTS.md                         concise repository entry point
README.md / CONTRIBUTING.md       existing setup and contribution authority
docs/<existing-design-docs>.md    maintained product/architecture decisions
existing test commands and CI     executable checks and merge requirements

Optional when justified:
docs/<TASK>-PLAN.md               substantial task, decisions, progress, proof
.agents/skills/<job>/SKILL.md     proven recurring specialist workflow
.codex/config.toml               required shared runtime configuration
.specify/ + feature artifacts    selected Spec Kit workflow
```

The entry point should answer six practical questions: what is this project; which existing documents govern it; how does it run; which checks apply; what boundaries must be preserved; and what evidence constitutes completion? Prefer a few links to maintained authorities over repeated copies of their contents. Record facts that prevent actual mistakes. Remove generic programming advice that consumes attention without changing a decision.

Keep five responsibilities distinct:

| Responsibility | Recommended home | Acceptance evidence |
| --- | --- | --- |
| Product intent and accepted tradeoffs | Existing design documents and explicit owner decisions | Decision status, scope, and owner approval where required |
| Agent orientation | Small `AGENTS.md` plus relevant local guidance | A fresh task finds the right commands and constraints |
| Repeatable execution | Existing scripts; a skill when a procedure recurs | Procedure succeeds on a representative task |
| Mandatory boundaries | Runtime permissions, validated hooks, tests, CI, branch controls as applicable | A relevant prohibited action or failing condition is actually blocked |
| Continuity and evidence | One task record plus Git/CI artifacts | Another session can identify revision, completed work, remaining work, and checks |

A task brief can be short: requested behavior, relevant context, scope boundaries, observable completion, and unresolved decisions. Longer work benefits from a maintained execution plan containing progress, decisions, recovery, and verification. OpenAI's execution-plan cookbook supplies one concrete pattern, including self-contained handoffs and demonstrable behavior; it should be adapted to project size. [OpenAI: Using PLANS.md for multi-hour problem solving](https://developers.openai.com/cookbook/articles/codex_exec_plans)

Verify controls in the actual execution environment. OpenAI distinguishes what the sandbox technically permits from when approval is required. Its command-network proxy does not govern every connector, MCP, browser, or computer-use surface; those have separate controls. Therefore, a passing shell restriction test cannot establish equivalent restrictions across all tools. [OpenAI: Agent approvals and security](https://learn.chatgpt.com/docs/agent-approvals-security)

## Scenario handling

This matrix is our operational synthesis, incorporating the owner's supplied boundaries. It is proposed guidance, not a claim that these routes are already enforced.

| Situation | Proportionate route | Evidence and escalation boundary |
| --- | --- | --- |
| Tiny, unambiguous fix | Read applicable guidance, make the bounded edit, inspect the diff, run the relevant lightweight check. | Show changed behavior or corrected content. Do not require a constitution rewrite or feature specification. |
| Reproducible bug | Capture the failing input or user flow, identify the owning component, repair the cause, add a regression check when useful. | Demonstrate failure before and success after where practical; distinguish inability to reproduce from a proven fix. |
| Failed, flaky, or unavailable validation | Diagnose within scope; distinguish the change's regression from infrastructure or pre-existing failure. Rerun when evidence justifies it. | Preserve acceptance criteria. Report unresolved checks; do not weaken tests or repeatedly rerun until a lucky pass appears. |
| Ambiguous feature | Resolve consequential behavior and compatibility questions, then write a small specification and acceptance examples. Use Spec Kit when its traceability pays for its overhead. | Get decisions that materially change product intent. Routine implementation choices stay with the agent within authority. |
| Security change or data migration | Make the affected assets, privilege boundaries, compatibility, recovery, and verification explicit before execution. Use isolated fixtures and independent review when warranted. | Passing unit tests alone do not establish security or recoverability. Escalate destructive or otherwise unauthorized actions at the actual boundary. |
| Tool outage or stale graph | Identify the failed capability, use the ordered recovery path, and bound the affected claim. Apply only an authorized source fallback. | Report `GRAPH_COVERAGE_BLOCKED` for unsupported graph conclusions. Tool absence does not prove source absence; continue unrelated supported work. |
| Dirty worktree | Record branch, revision, and existing changes; assign ownership and use isolation when changes could collide. | Preserve unrelated work. Do not automatically stash, reset, clean, or include another contributor's files in a commit. |
| Compaction, interruption, or resume | Maintain one concise checkpoint with objective, accepted decisions, revision, owned changes, checks, blockers, and next step; refresh facts that may have changed. | A saved plan is continuity evidence, not authorization for new scope or proof that a formerly passing check still passes. |
| Parallel agents | Delegate independently verifiable work only when allowed and useful; specify file ownership, inputs, outputs, and integration responsibility. | Integrating agent reviews compatibility and combined behavior. Agent agreement is not independent product acceptance. |
| Release or deployment | Identify the exact candidate and run the existing release requirements; link outputs to that revision and artifact. | Separate local tests, CI, package verification, deployment, and user acceptance. A focused test cannot unlock a broader release gate. |
| Contradictory documents | Identify the conflicting statements, applicability, status, and governing authority; resolve supported parts and surface only the unresolved decision. | Do not silently promote a draft, generated file, timestamp, journal record, or newer-looking document into authority. Record the resolution once. |

After repeated failures, improve the smallest responsible layer. A missing test command belongs in discoverable setup guidance; a recurring procedure may merit a skill; an invariant may require a test; a permission violation requires an actual access boundary. Avoid adding the same warning to every document.

## Where Spec Kit fits

Spec Kit is useful for generating and maintaining structured change artifacts, especially when requirements, compatibility, and implementation tasks need explicit agreement. Its current existing-project guidance says to capture actual guardrails and begin with a bounded change, rather than retrospectively specifying the whole system. It warns that initialization may replace conflicting managed paths. [Spec Kit: Existing projects](https://github.github.com/spec-kit/how-to/existing-projects.html)

The current quickstart offers shorter and fuller feature paths and separate bug-fixing and idea-assessment processes. Its active feature state is not determined solely by the checked-out branch. These details matter when running several worktrees: verify the active feature rather than assuming Git isolation selects it. [Spec Kit: Quickstart](https://github.github.com/spec-kit/quickstart.html)

For CommitandSee, retain Spec Kit as the selected candidate for specification work, but establish the lightweight operating baseline first. Its expected benefit is clearer requirements-to-task traceability. Its expected cost is additional artifacts, review, and synchronization. Both are hypotheses until measured here. Generating a constitution does not validate its rules or enforce them.

Keep a single authority for each policy. A constitution can contain durable product principles while `AGENTS.md` routes agents to those principles and existing contributor guidance. Do not reproduce whole global instruction sets inside it. Define whether completed specifications remain maintained records or historical delivery artifacts; otherwise future agents may mistake old intent for current behavior.

## Installed-skill comparison: Matt Pocock, Superpowers, and Spec Kit

Follow-up evaluation: 2026-11-16, America/Chicago. The initial research omitted these existing alternatives. This comparison uses actual local skill instructions, upstream source, and the constitution draft; community praise is not treated as validation.

| Candidate | Best fit for this task | Cost or limitation | Recommendation |
| --- | --- | --- | --- |
| Matt: `writing-for-agents` | Editing agent instructions and linked governing documents | Writing guidance cannot establish product facts, approval, or enforcement | Primary authoring method |
| Matt: `grill-with-docs` | Resolving unclear domain language and consequential decisions | Requires owner interaction and can introduce glossary/ADR files | Use only for unresolved decisions; preserve existing document conventions |
| Superpowers 7.0.1 | Coordinated design, planning, implementation, review, and verification | Adds lifecycle procedures and potentially overlapping plans or review gates | Consider for a separate execution pilot, not this documentation task |
| Spec Kit adoption scaffold | Constitution and structured feature artifacts | Requires maintaining generated artifacts and checking template/hook behavior | Keep the selected specification workflow; scope it to suitable changes |

Matt's authoring guidance concentrates on conditional context pointers, progressive disclosure, checkable completion, and a single authoritative location for each meaning. It also advises pruning facts that are cheap to discover from the environment. These are useful editing criteria, not proof of its stronger claims about model cognition or guaranteed consistency. [Matt: writing-for-agents](https://github.com/mattpocock/skills/blob/main/skills/productivity/writing-for-agents/SKILL.md)

Local `grill-with-docs` contains the interview and documentation procedure itself and names `CONTEXT.md`. Current upstream instead provides a user-invoked router to `grilling` and `domain-modeling`. This is verified content drift; the local installation's exact upstream commit is unknown. Reconcile dependencies and document naming before updating or enabling it as a standard workflow. A skill's presence does not prove automatic discovery or successful execution. [Matt: current grill-with-docs](https://github.com/mattpocock/skills/blob/main/skills/engineering/grill-with-docs/SKILL.md)

Superpowers describes a complete development methodology, while its local `writing-plans` skill specifies task interfaces, tests, review focus, execution handoff, and a default plan directory. Those facilities address implementation coordination. Importing them merely to edit governance would introduce responsibilities beyond this task. Its cached Codex reference also disagrees with this session's actual tool contract about full-history model overrides; actual tools and governing instructions take precedence. No agent was dispatched to test that discrepancy. [Superpowers workflow](https://github.com/obra/superpowers#the-basic-workflow)

### Verified local availability

- Matt-named skill files were read under `C:/Users/Administrator/.agents/skills/`: `writing-for-agents/SKILL.md` and `grill-with-docs/SKILL.md`. Exact package provenance and revision remain unverified.
- Superpowers files were read under `C:/Users/Administrator/.codex/plugins/cache/openai-curated-remote/superpowers/7.0.1/skills/`: `using-superpowers`, its Codex reference, and `writing-plans`. Cache presence is verified; enabled status is not.
- Main has no root `AGENTS.md`, `.agents/skills`, or `.codex/skills` at the previously checked paths. Supplied/global instructions still apply. The Spec Kit files are in the separate adoption worktree, not active on main through those paths.
- The local Spec Kit constitution skill requires a template resolver, checks for extension hooks, and permits a TODO when ratification is unknown. These instructions were inspected as evidence, not executed during this comparison.

### Applying the authoring criteria to the constitution draft

Direct-source inspection of `.specify/memory/constitution.md` found a substantive set of observer, evidence, privacy, bounded-operation, and verification principles. Their complete implementation and authority provenance were not audited. Four proposed corrections make the draft easier to govern:

1. **Correct status first.** Replace the claim of initial ratification and dated ratification footer with an explicit draft status and pending owner ratification. Change the opening governance assertion to describe a proposed contract until adoption is confirmed. The conversation's agreement to evaluate tooling is not ratification.
2. **Keep durable rules together.** Retain the observer boundary, evidence qualification, privacy, and verification distinctions. Link operational test instructions to `CONTRIBUTING.md`; link presentation details to the existing design brief. This avoids silently divergent copies.
3. **Qualify rule provenance.** For each proposed rule, identify an existing source or an explicit owner decision; otherwise label it proposed. Blanket owner approval for runtime dependencies and isolation for every change deserve this check. The current read of `CONTRIBUTING.md` does not establish every extra restriction in the constitution.
4. **Make completion inspectable.** Before adoption, check links, resolve contradictions, identify unknown approval dates, and demonstrate that a fresh task can find applicable checks. Document guidance remains separate from permission and CI enforcement.

For example, a proposed routing sentence is: "For development setup and validation commands, use `CONTRIBUTING.md`; report each executed check and any remaining validation gap." This is a drafting example, not an adopted instruction. Spec Kit's own existing-project guidance supports deriving principles from existing evidence or explicitly agreed standards. [Spec Kit adoption guidance](https://github.github.com/spec-kit/how-to/existing-projects.html)

### Proposed routing for this project

Use `writing-for-agents` when authoring or revising agent-facing documents. If the task reveals a consequential unresolved concept, invoke the appropriate interview workflow and capture the actual decision. For a substantial feature selected for Spec Kit, keep its spec/plan/tasks as that feature's records. Avoid generating a second Superpowers plan for the same work unless a deliberate migration defines which record owns progress. Routine fixes continue through the existing focused validation workflow.

The next bounded pilot is one governing-document revision with a before/after review: no invented authority, one home per rule, working references, and discoverable checks. Then compare task outcomes using the pilot below. No new plugin installation is needed to assess the already readable authoring skill.

## Application to the current workspace

This section uses the coordinating agent's verified workspace observations, not an independent repository audit. The main checkout is `C:/Users/Administrator/Projects/CommitandSee`, branch `main`, revision `b4f3a63d60121f255be7accc3e2ef02a218a7d6a`, with pre-existing user changes preserved. Repository documentation uses flat uppercase hyphenated Markdown filenames. Source and contributor observations were obtained through the owner's bounded fallback authorization after graph recovery remained insufficient.

At the follow-up, the selected main graph generation was `2026-11-16T22:18:49Z`. The exact sibling adoption worktree was newly indexed at `2026-11-17T05:49:04Z` (UTC). Each received one bounded index attempt, but material Markdown paths still reported `metadata_changed`. Findings for these files are `DIRECT_SOURCE_VERIFIED` under the standing recovery authorization; graph-backed conclusions for those paths remain `GRAPH_COVERAGE_BLOCKED`. Indexed revision equivalence is unverified. This research neither needs nor claims exhaustive architecture knowledge.

The Spec Kit adoption scaffold remains in `C:/Users/Administrator/Projects/CommitandSee-speckit-adoption`, branch `speckit-adoption`, at the same base revision as main. Git reports untracked `.agents/` and `.specify/` directories there. Direct inspection confirms that the constitution labels a ratification date while owner approval remains unestablished. Recommended correction: explicitly mark it draft and leave ratification pending until the owner approves it. That correction is not applied by this report. Generated artifacts, a risk-pattern scan, and a clean tracked diff check do not establish comprehensive safety, approved governance, or valid untracked file contents.

For this project, preserve the already identified Python/browser verification routes, synthetic or disposable repository fixtures, and separation between observed repository state and live remote evidence. These existing distinctions are more valuable starting constraints than importing an unrelated enterprise workflow.

## A measurable adoption pilot

Run a small comparison before expanding the harness. Suggested pilot: six to ten representative tasks spanning a simple repair, a user-flow bug, an ambiguous feature, and one recovery scenario. This is an operational learning sample, not a statistically conclusive benchmark.

1. Freeze task definitions and acceptance criteria before execution. Record model, client, tool configuration, revision, and environment.
2. Compare the current workflow with the concise baseline on matched tasks or isolated repeated snapshots. Keep existing security and owner boundaries constant. Counterbalance order where feasible to reduce learning effects.
3. Trial Spec Kit separately on the feature tasks. Do not confound its effect with simultaneous model, tool, or permission changes.
4. Record successful acceptance, regressions, unsupported completion claims, owner clarification/correction count, time to first useful check, total elapsed time, token/cost data when available, and document maintenance effort. Missing telemetry remains unknown.
5. Keep an addition only if it addresses an observed failure or improves the chosen measures without violating the quality criteria. If evidence is inconclusive, retain the simpler configuration and gather another representative task.

Proposed acceptance is explicit: no loss of protected user work; no false ratification or completion claims; required checks tied to the candidate; and successful resumption from the task record. Establish a local time/cost baseline before choosing numerical performance targets. No speed, cost, or defect reduction is asserted by this research.

## Limits and development impact

This report compares primary vendor documentation, engineering accounts, and two original research abstracts; it is not a systematic literature review or a full reproduction of either study. Product documentation changes, benchmark settings differ, and vendor examples may reflect scale unlike this repository. Recheck workflow-specific commands against the installed release when adopting them.

Development impact: a reviewable baseline, scenario matrix, installed-skill comparison, concrete constitution findings, and evaluation plan now exist in one cited research artifact. The comparison establishes a proposed authoring method and identifies version and authority gaps. No runtime controls, governing policies, application code, Spec Kit adoption files, or release state were changed by this report.
