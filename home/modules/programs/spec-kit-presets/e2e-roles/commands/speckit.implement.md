---
description: Deliver one or more features; each runs in its own Paseo worktree workspace with its own orchestrator.
strategy: wrap
---

**Role override**: this session is the program orchestrator. Before dispatch and on resume confirm
model `magpie/group/opus`, thinking `medium`; otherwise pause for a switch. Follow the prerequisite,
checklist, context and hook steps below, but replace every Outline step that sets up, executes,
tracks or validates the work (steps 4-9 in the default template) with **Program Delivery** at the
end. Do not design, implement, test or repair anything in this session.

**Verification bar**: do not be too strict. A feature passes once its core journey and data flow are
verified; other gaps are notes. See `.specify/presets/e2e-roles/references/verification-bar.md`.
Apply it to every gate, review and verification below, and put its path in every brief.

Arguments select scope: one feature ID, several (`F04 F06`), a phase, or nothing (every open feature
in tasks.md). Preserve explicit narrower scopes.

{CORE_TEMPLATE}

## Program Delivery

This section supersedes the replaced Outline steps, including `[P]` execution. Run post-execution
hooks and the Completion Report only after every selected feature is integrated.

Invoking this command authorizes: Paseo workspaces and agents below, local commits on feature
branches, fast-forwarding the integration branch, and archiving the workspace of an integrated feature
(§ Close a feature). It does not authorize merging into the repository default branch, pushing or any
other archiving; ask for those.

| Role | Runs as | Model | Contract |
| --- | --- | --- | --- |
| Program orchestrator | this session | `magpie/group/opus` medium | this file |
| Feature lead | Paseo agent, one per feature workspace | `pi/magpie/group/opus`, thinking `medium` | `.specify/presets/e2e-roles/references/feature-lead.md` |
| Design reviewer | feature lead's `subagent` | `magpie/group/astra:medium` (fallback `magpie/group/fable:medium` on Astra quota/unavailability) | `references/feature-lead.md` § Design |
| Executor | Paseo tab in the feature workspace | `pi/magpie/group/gemini`, thinking `medium` (fallback `pi/magpie/group/astra`, thinking `medium`, on Gemini quota/unavailability) | `references/executor.md` |
| Reviewer | feature lead's `subagent` | Gemini-written code: `magpie/group/astra:medium` (fallback `magpie/group/fable:medium` on Astra quota/unavailability). Any Astra-written code in scope: `magpie/group/opus:medium`, no fallback | `references/reviewer.md` |
| E2E verifier | this session's `subagent`, phase end and final acceptance only | `magpie/group/astra:medium` | `references/verifier.md` |

Only the executor and reviewer roles (Design reviewer, Reviewer, and phase-end cross-feature reviewer)
have a fallback model. Use it only when the assigned model is unavailable or out of quota, and record
it in status.md:

- Executor: the feature lead hands the partial work to a new `pi/magpie/group/astra` medium tab, per
  `references/feature-lead.md` § Execute.
- Reviewers assigned Astra: run a fresh reviewer on `magpie/group/fable:medium`.

Astra never reviews code an Astra executor wrote. When a code review scope, including a cross-feature
one, contains any such code, assign Opus from the start; it then has no fallback.

If a role has no permitted model left that is available and in quota, keep
its partial work, record the blocker in status.md and report the exact error; never substitute another
model or thinking level. Resume the same role on its assigned model once it is available.

Use Paseo MCP tools (`tool_search` "paseo", or codemode namespace `paseo`); fall back to the `paseo`
CLI. If workspace or agent creation fails, stop and report the exact error.

### Prepare

1. **Approval**: a human invoking this command approves the current spec.md, plan.md and tasks.md.
   Otherwise, or after material changes, ask for explicit approval first.
2. **Contract gate**: require a READY contract-review.md matching current inputs; otherwise return
   to `/speckit.plan`. Require every selected feature to declare `Provides` and `Needs` per the
   dependency model; otherwise return to `/speckit.tasks`.
3. **Run directory**: `<common>/speckit/<spec dir name>/`, with `<common>` from
   `git rev-parse --path-format=absolute --git-common-dir`, so every feature worktree sees it. Keep:
   - `status.md`: integration branch and HEAD, scope, approvals, user pauses, cross-feature rulings,
     and per feature its workspace ID, lead agent ID and branch. No stage, progress or candidate.
   - `features/<FID>/state.json`: stage, HEAD, open decision, blocker and next action, written only by
     that feature's lead. For the overview run
     `python3 .specify/presets/e2e-roles/references/overview.py <run directory>`; never copy it
     into status.md.
   - `deps.md`: the interface registry (below).
   - `features/<FID>/brief.md`: written by you, read by that feature's lead.
   On resume reconcile with `list_workspaces`/`list_agents` first; never create a second
   workspace or orchestrator for a feature that has a live one. Never move, re-register or
   replace a feature's workspace or lead while its review round or gate run is active; wait for
   it to finish so its result is not lost.
4. **Per-session watchdog**: on start and on resume (including after host dispatch), start the
   external per-session watchdog so a quota reset wakes you without burning LLM tokens or prompt
   cache while healthy:
   `e2e-watchdog start --agent "$PASEO_AGENT_ID" --run-dir "<run dir>"`
   (if `e2e-watchdog` is not yet on `PATH`, run `python3 <preset>/references/watchdog.py start ...`).
   On an owner pause/resume, run `e2e-watchdog pause --run-dir "<run dir>"` /
   `e2e-watchdog unpause --run-dir "<run dir>"`. When all selected features are closed, run
   `e2e-watchdog stop --agent "$PASEO_AGENT_ID" --run-dir "<run dir>"`.
5. **E2E**: read root `AGENTS.md` E2E declarations. E2E runs once at phase end and in final
   acceptance on the integration branch, never per feature. Missing journeys or new resource
   costs need the user's choice before they run.

### Dependency model

Read `.specify/presets/e2e-roles/references/dependencies.md`: interfaces, readiness levels, hotspots
and contract changes.

`deps.md` is a table: interface, producer, revision, level, consumers with the stage that needs it,
and waiters. You own it. Feature leads request transitions; you record them and notify each
waiting lead with `send_agent_prompt` immediately.

### Launch features

**Root project**: every feature workspace belongs to the repository's root Paseo project, never to a
project of its own. Before the first launch find the project whose path is the main worktree (first
entry of `git worktree list`) with `paseo project ls --json`; if there is none, register that path
with `paseo project create`. Record its ID in status.md and pass it as `projectId` in every
`create_workspace`, also with `isolation: "local"`: without it Paseo registers an adopted worktree as
a separate project. Check the returned `projectId` before creating an agent; if it differs, stop and
report.

**Launch gate**: keep up to three features running, never more, and none that blocks another. A
launched feature holds a slot while it can make progress. It gives the slot up when all its work is
blocked (`blocked_on` in state.json), when it is a candidate waiting to integrate, or when the user
pauses it. Rebasing and integrating a candidate needs no slot. Fill a free slot first with a launched
feature that is no longer blocked, then with a new one. Launch a new feature only when both hold:

- fewer than three features are running;
- the producer of every interface in its `Needs`, for any stage and at any level, is `integrated`.
  A frozen contract alone is not enough to launch.

This gate overrides looser start rules in tasks.md. Pick eligible features in tasks.md order, and
re-evaluate whenever a slot frees or a feature is integrated. Leave a slot empty rather than launch a dependent feature. List
queued features and what each waits for in status.md; create no workspace or lead for them. If nothing
is running and no selected feature is eligible, report what blocks each one and ask the user.

A feature that becomes unblocked while all slots are taken waits for the next free one. If more than
three are running on resume, hold the extra ones at their next stage boundary, never during a review
round or gate run. If a contract change makes one running feature depend on another, integrate the
producer first and pause only the affected consumer work; the consumer gives up its slot if nothing
else is left to do.

For each feature that passes the gate:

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

Inside a running feature, start each stage as soon as its needs are met. qex admits heavy checks by
host capacity.

### Coordinate

- You own what crosses features: contracts, schema, hotspots, shared undo, sync and handoff behavior,
  integration, and user decisions that reach beyond one feature. Leads decide local matters, and ask the
  user directly about decisions inside their feature, as defined in
  `references/feature-lead.md` § Decisions and reports. If a lead sends you either kind, answer
  "local, yours" or "ask the user directly" without analyzing it. Do not audit or log a feature's batches.
- React to feature reports; do not poll healthy work or narrate it. A subscription "finished" event
  that adds nothing to a report needs no action, reply or log entry. If a lead stops without a
  report, read its state.json before asking. Ask leads for no acknowledgements or estimates.
- Answer cross-feature questions; ask the user product questions that affect several features, always
  with `ask_user` so they show as waiting. Record rulings in status.md and send them only to affected feature leads.
- Review and repair decisions that leads escalate: the owner has given standing approval to follow the recommendation
  when the work is important: a Critical finding, a failed mandatory gate, or a required core journey
  or data flow test that is missing or unproven. This includes review rounds beyond the lead's own
  limit and the tests such work needs, and it is the owner decision the constitution requires. Weigh the lead's
  recommendation, decide without `ask_user`, record the decision and reason in status.md and tell the
  user. Still ask about product behavior, waiving a mandatory gate or accepting an open Critical,
  model or credit changes, and anything this command does not authorize. Unimportant findings stay
  notes.
- Apply interface transitions and contract changes per the dependency model. Contracts reach
  other worktrees only through the integration branch: on a `contract` transition, copy the
  producer's committed contract file (`git checkout <feature branch> -- contracts/IF-<name>.md`),
  commit it alone on the integration branch, and record that commit as the revision in deps.md.
  The producer's lead writes a new or revised contract on its branch; before copying it, run the
  targeted contract review of `/speckit.plan` step 3-5 on the changed interface. Before publishing
  any contract revision that contains code, run the project's full check on it; only contract tests
  that wait for a producer may fail, each listed by name.
  Consumers read it with `git show <revision>:contracts/IF-<name>.md` or rebase onto it.
- Checks run per `references/checks.md`. Put the project's locks and resource claims in every brief.

### Cross-feature design questions

Leads ask the user directly about questions inside their feature and for design approval. They send you
`DESIGN_QUESTIONS` (summary, design path, questions with recommendations) only for what reaches beyond
it. Answer what spec, plan or rulings already settle and resolve what you can. Put the rest to the user
in one deduplicated `ask_user` batch with recommended options first, waiting briefly for leads
designing in parallel. Send each affected lead its answers and record them in status.md.

### Integrate

Integration is a serial queue on the integration branch, in dependency order, first ready first.

1. A feature lead reports `READY_TO_INTEGRATE` with branch HEAD, review reports, gate list and
   evidence. Check that every required test in the final review's coverage table is `proven`,
   there or in the later test check. Do not ask for anything beyond the verification bar.
2. Check its `integrated`-level needs are met. Tell it to rebase onto the current integration
   HEAD; its executor resolves conflicts and reruns the affected gates and the consumer contract
   tests on the rebased HEAD; the lead checks that evidence. Pre-rebase evidence is diagnostic only.
   Run `references/audit_gates.py` on the rebased gate list yourself: a lead that edited code cannot
   be the only one to check its evidence.
3. With no other integration in flight, `git merge --ff-only <branch>` in this checkout. If the
   integration branch moved meanwhile, repeat step 2.
4. Mark its provided interfaces `integrated` and its task IDs complete in tasks.md, commit that,
   notify waiters, and tell the feature lead to finish. Then close the feature.

### Close a feature

An integrated feature is final. Close it as soon as its lead has finished:

1. Check that the worktree is clean, its HEAD is an ancestor of the integration HEAD, no job runs in
   it, and design, evidence, open notes and unfinished repair briefs are on the integration branch or
   in the run directory.
2. Archive its workspace, without asking and without `force`. If Paseo warns, resolve the cause or
   tell the user. Keep the branch ref. Record the archiving in status.md.
3. Remove what the feature leaves behind: its worktree if archiving did not remove it, every extra
   worktree made for its slices, reviews or trial merges, and test databases or services it started
   that nothing uses. Before removing a worktree with uncommitted files or commits no ref reaches,
   save its exact state under `refs/archive/worktrees/<name>`. Never touch what another feature uses.
   Confirm with `git worktree list` and `list_workspaces` that only active work is left.
4. Never reopen it, and assign nothing more to its lead or branch.

### Repair integrated code

A defect in integrated code is repaired by the **active** feature lead that found it or needs the
repair, on that lead's own branch, never on the branch of a closed feature. If several qualify, choose
the one that needs it first; only one lead owns a repair.

- The repair is its own commit with a failing test first. It is reviewed, gated and integrated with
  the owning feature. It still needs your ruling for contracts, schema, hotspots and shared undo,
  sync or handoff behavior.
- If no active lead needs it, record the defect, proof and proposed repair in `<run dir>/repairs.md`.
  Put the open entries into the brief of the next feature that needs them; the last selected feature
  takes all that remain. What blocks integration per the verification bar must be repaired before the
  Completion Report.
- If verification finds a blocker when every feature is closed, start one lead in one new workspace
  from the integration HEAD for all of them, and close it the same way.

At phase end and final acceptance launch a fresh E2E verifier (`subagent`, `magpie/group/astra:medium`,
`references/verifier.md`) on the integration branch to run the core E2E journeys, plus the mandatory
list and the data flow across integrated seams. It passes when those pass; other gaps are notes. There is no per-feature verifier; feature gates are run by the executor. This is the independent verification the constitution requires; never skip it. Launch a
fresh reviewer (`magpie/group/astra:medium`, fallback `magpie/group/fable:medium` on Astra
quota/unavailability; `magpie/group/opus:medium` only, if an Astra executor wrote any code in scope,
per the features' status.md; `toolBudget` from `references/review-budget.md`) for
cross-feature seams only when two or more features of the phase changed the same interface or
hotspot, or when tasks.md schedules one. Route failures per § Repair integrated code. Report completed features, open blockers, known limits and elapsed time per
feature and stage (design, execution, review and gates, waiting on dependencies, waiting on user).
