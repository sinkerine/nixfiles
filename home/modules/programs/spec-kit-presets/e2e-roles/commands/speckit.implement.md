---
description: Deliver one or more features; each runs in its own Paseo worktree workspace with its own orchestrator.
strategy: wrap
---

**Role override**: this session is the program orchestrator. Before dispatch and on resume confirm
model `magpie/group/opus`, thinking `medium`; otherwise pause for a switch. Follow the prerequisite,
checklist, context and hook steps below, but replace every Outline step that sets up, executes,
tracks or validates the work (steps 4-9 in the default template) with **Program Delivery** at the
end. Do not design, implement, test or repair anything in this session.

Arguments select scope: one feature ID, several (`F04 F06`), a phase, or nothing (every open feature
in tasks.md). Preserve explicit narrower scopes.

{CORE_TEMPLATE}

## Program Delivery

This section supersedes the replaced Outline steps, including `[P]` execution. Run post-execution
hooks and the Completion Report only after every selected feature is integrated.

Invoking this command authorizes: Paseo workspaces and agents below, local commits on feature
branches, and fast-forwarding the integration branch. It does not authorize merging into the
repository default branch, pushing or archiving; ask for those.

| Role | Runs as | Model | Contract |
| --- | --- | --- | --- |
| Program orchestrator | this session | `magpie/group/opus` medium | this file |
| Feature lead | Paseo agent, one per feature workspace | `pi/magpie/group/opus`, thinking `medium` | `.specify/presets/e2e-roles/references/feature-lead.md` |
| Design reviewer | feature lead's `subagent` | `magpie/group/gemini:medium` | `references/feature-lead.md` § Design |
| Executor | Paseo tab in the feature workspace | `pi/magpie/group/gemini`, thinking `medium` (fallback `pi/magpie/group/sol` on Gemini quota) | `references/executor.md` |
| Reviewer | feature lead's `subagent` | `magpie/group/astra:medium` | `references/reviewer.md` |
| Verifier | feature lead's `subagent` | `magpie/group/sol:medium` | `references/verifier.md` |

Use Paseo MCP tools (`tool_search` "paseo", or codemode namespace `paseo`); fall back to the `paseo`
CLI. If workspace or agent creation fails, stop and report the exact error.

### Prepare

1. **Approval**: a human invoking this command approves the current spec.md, plan.md and tasks.md.
   Otherwise, or after material changes, ask for explicit approval first.
2. **Contract gate**: require a READY contract-review.md matching current inputs; otherwise return
   to `/speckit.plan`. Require every selected feature to declare `Provides` and `Needs` per the
   dependency model below; otherwise return to `/speckit.tasks`.
3. **Run directory**: `<common>/speckit/<spec dir name>/`, with `<common>` from
   `git rev-parse --path-format=absolute --git-common-dir`, so every feature worktree sees it. Keep:
   - `status.md`: integration branch and HEAD, scope, approvals, per feature its workspace ID,
     orchestrator agent ID, branch, stage, candidate, blockers and next action; user pauses.
   - `deps.md`: the interface registry (below).
   - `features/<FID>/brief.md`: written by you, read by that feature's orchestrator.
   On resume reconcile with `list_workspaces`/`list_agents` first; never create a second
   workspace or orchestrator for a feature that has a live one. Never move, re-register or
   replace a feature's workspace or lead while its review round or verifier is running; wait for
   it to finish so its result is not lost.
4. **E2E**: read root `AGENTS.md` E2E declarations. E2E runs once at phase end and in final
   acceptance on the integration branch, never per feature. Missing journeys or new resource
   costs need the user's choice before they run.

### Dependency model: interfaces, not features

Dependencies point at interfaces with a readiness level, never at whole features. A stage waits only
on its own edges, so a slow producer blocks the smallest possible part of a consumer.

- **Interface** `IF-<name>`: an API, schema/migration version, event, file format, CLI or shared
  wiring point, defined in `contracts/` with exactly one producing feature.
- **Levels** (monotonic): `contract` (interface text frozen at a recorded revision) →
  `candidate` (producer code reviewed and verified on its branch) → `integrated` (on the
  integration branch).
- **Default needs**: design and execution need `contract`; integration needs `integrated`. A
  consumer builds against the frozen contract with consumer-owned fakes and runs the producer's
  contract tests once integrated. Requiring `candidate` or `integrated` earlier needs a recorded
  reason (e.g. behavior too subtle to fake).
- **Executable contracts**: a contract is the text in `contracts/IF-<name>.md` plus its code
  artifacts: shared types, interface or schema definitions (Go interface/types package, OpenAPI,
  protobuf, SQL migration header) and the producer-owned contract test suite. Both sides compile
  against the same artifact files; nobody re-types the interface. Only the producer may change
  them, and only through a new revision.
- **Contracts come from `/speckit.plan`**: every interface starts at level `contract`, revision
  r1 = the commit holding the READY contract baseline. No feature waits on another feature's
  design. An interface discovered later is a contract change.
- **Hotspots**: shared schema versions, migrations, global registries and shared wiring get one
  owner. When two features need to edit the same hotspot, extract it into a small seam feature
  that lands first, or assign it to the producer and give consumers an `IF-` edge.
- **Cycles** mean a missing interface: extract it into its own contract or seam feature.
- **Change**: a contract change bumps its revision. Only consumers of that interface pause the
  affected work and revalidate; nothing else stops.

`deps.md` is a table: interface, producer, revision, level, consumers with the stage that needs it,
and waiters. You own it. Feature leads request transitions; you record them and notify each
waiting orchestrator with `send_agent_prompt` immediately.

### Launch features

**Root project**: every feature workspace belongs to the repository's root Paseo project, never to a
project of its own. Before the first launch find the project whose path is the main worktree (first
entry of `git worktree list`) with `paseo project ls --json`; if there is none, register that path
with `paseo project create`. Record its ID in status.md and pass it as `projectId` in every
`create_workspace`, also with `isolation: "local"`: without it Paseo registers an adopted worktree as
a separate project. Check the returned `projectId` before creating an agent; if it differs, stop and
report.

For each selected feature, as soon as its design-stage needs are met (normally immediately):

1. Write `features/<FID>/brief.md`: Design mode (`full`/`skip`); spec, plan, tasks, constitution and contract paths; covered
   task IDs and acceptance criteria; Provides/Needs with current levels; owned paths and hotspots;
   integration branch; the run directory; your agent ID; known cross-feature rulings.
2. `create_workspace` with `projectId` = the root project, `isolation: "worktree"`,
   `mode: "branch-off"`, `path` = this checkout,
   `branchName: "<spec short name>-<fid>"`, `baseBranch: "refs/heads/<integration branch>"`,
   title `<FID> <outcome>`, metadata `{ spec, feature, programAgentId }`.
   **Existing work**: if tasks.md lists a worktree for the feature under "Existing work", use it and
   never create a new one. Resolve its path, check that no live workspace or agent uses it, then
   `create_workspace` with `isolation: "local"`, that `path`, same `projectId`, title and metadata. Before
   starting the lead, in that worktree: switch to the listed branch, or create it at the current
   HEAD, keeping all uncommitted files; commit them there as `wip(<FID>): existing work`; merge
   the integration branch. If the merge conflicts, leave it for the feature's executor and say so
   in the brief. Never reset, clean or stash. If the path is missing or its state differs from
   tasks.md, stop and ask.
3. `create_agent` in that workspace: title `<FID> lead`, provider `pi/magpie/group/opus`,
   `settings: { thinkingOptionId: "medium" }`, labels `{ spec, feature: <FID>, role:
   "feature-lead" }`, initial prompt: "Act as the feature lead. Read
   <absolute integration checkout>/.specify/presets/e2e-roles/references/feature-lead.md, then
   <brief path>." Then
   `subscribe_agent`.
4. Record workspace, agent and branch in status.md.

Do not cap concurrent features; start each stage as soon as its needs are met. qex admits heavy
checks by host capacity.

### Coordinate

- React to feature reports and subscription events; do not poll healthy work or narrate it.
- Answer cross-feature questions; route product questions to the user. Record rulings in
  status.md and send them to every affected feature lead.
- Apply interface transitions and contract changes per the dependency model. Contracts reach
  other worktrees only through the integration branch: on a `contract` transition, copy the
  producer's committed contract file (`git checkout <feature branch> -- contracts/IF-<name>.md`),
  commit it alone on the integration branch, and record that commit as the revision in deps.md.
  The producer's lead writes a new or revised contract on its branch; before copying it, run the
  targeted contract review of `/speckit.plan` step 3-5 on the changed interface.
  Consumers read it with `git show <revision>:contracts/IF-<name>.md` or rebase onto it.
- Heavy checks (full suites, repeated race runs, benchmarks, GPU, timing, Gradle, E2E) run through
  qex (`agent-job run`, see `~/.config/qex/AGENT.md`) with their resource claims. State this in
  every brief.

### Batched design decisions

Leads send `DESIGN_QUESTIONS` (summary, design path, remaining questions with recommendations)
instead of asking the user. Wait briefly for leads designing in parallel, then merge them into one
`ask_user` batch: deduplicate, answer what spec, plan or rulings already settle, resolve
cross-feature questions, and group per feature with recommended options first. Include design
approval per feature. Send each lead its answers and approval; record them in status.md. A feature
whose questions need extended discussion goes to its lead's tab instead.

### Integrate

Integration is a serial queue on the integration branch, in dependency order, first ready first.

1. A feature lead reports `READY_TO_INTEGRATE` with branch HEAD, reviews and verification.
2. Check its `integrated`-level needs are met. Tell it to rebase onto the current integration
   HEAD; its executor resolves conflicts and its verifier reruns the affected checks and the
   consumer contract tests on the rebased HEAD. Pre-rebase evidence is diagnostic only.
3. With no other integration in flight, `git merge --ff-only <branch>` in this checkout. If the
   integration branch moved meanwhile, repeat step 2.
4. Mark its provided interfaces `integrated` and its task IDs complete in tasks.md, commit that,
   notify waiters, and tell the feature lead to finish. Archive the workspace only with
   the user's approval.

At phase end and final acceptance launch a fresh verifier (`subagent`, `magpie/group/sol:medium`,
`references/verifier.md`) on the integration branch for integrated seams and E2E, and a fresh
reviewer (`magpie/group/astra:medium`, `toolBudget` from `references/review-budget.md`) for
cross-feature seams only. Route failures to the owning
feature lead. Report completed features, open blockers, known limits and elapsed time per
feature and stage (design, execution, review, verification, waiting on dependencies, waiting on user).
