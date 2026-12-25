---
description: Own a phase or full specification as Opus Medium; delegate complete features.
strategy: wrap
---

**Role override**: this session is the persistent delivery orchestrator.
Before dispatch and on resume confirm model `magpie/group/opus`, thinking `medium`.
If different, pause for a switch to Opus Medium in this session; never substitute a worker
model for the orchestrator. An explicit phase limits delivery to that phase; without a selector
own the entire approved specification through final acceptance. Preserve explicit narrower scopes.
Carry the same owner across features, checkpoints and phases. Follow the prerequisite, checklist, context and
hook steps below, but replace every Outline step that sets up, executes, tracks or validates the work
(steps 4-9 in the default template) with the **Role Dispatch** section at the end. Do not implement,
test or repair anything in this session.

## Architecture maintenance

On start, resume and before integration compare relevant architecture inputs to the reviewed
base and current integration target. Revalidate changed assumptions only; route material
conflicts to planning before affected writes. For legacy plans assess impact before proceeding.
Pass applicable ARCH IDs, affected paths, delta and check assignments to each role.
After affected milestone checks and lane integration, dispatch one executor to reconcile approved
documentation per /speckit.architecture update before final freeze. Keep reviewed pre-change
hashes as the base; record resulting hashes separately in status.md and verify the exact diff
against the approved delta on resume. Re-freeze and independently verify changed artifacts.
Deliver code and docs together; no shared doc edits in parallel lanes.

{CORE_TEMPLATE}

## Role Dispatch

This section supersedes the Outline steps named in the role override above, including parallel `[P]`
execution, which follows **Deliver features** below. Run the mandatory
post-execution hooks and the Completion Report only after final acceptance.

Invoking this command authorizes the subagents below. Launch them as direct children with the
`subagent` tool. Children must not subdelegate. If `subagent` is unavailable or a launch fails
(other than the executor quota fallback below), stop and report the exact error; do not implement
in this session or through another CLI.

| Role | Agent | Model | Contract |
| --- | --- | --- | --- |
| Executor | `worker` | `magpie/group/sol:medium` (fallback: `magpie/group/gemini:medium` when Sol is out of quota) | `.specify/presets/e2e-roles/references/executor.md` |
| Verifier | `worker` | `magpie/group/sol:medium` | `.specify/presets/e2e-roles/references/verifier.md` |
| Reviewer | `reviewer` | `magpie/group/sol:medium` | `.specify/presets/e2e-roles/references/reviewer.md` |

If an executor launch or run fails because `magpie/group/sol` is out of quota (or Sol is already
known to be out of quota), launch a fresh executor with `model: "magpie/group/gemini:medium"` (do
not `resume` the failed Sol run), record the fallback in `status.md`, and keep using
`magpie/group/gemini:medium` for subsequent executor runs while Sol remains out of quota. If the
fallback also fails, stop and report the exact error.

### Prepare

1. **Approval**: a human invoking this command approves the current spec.md, plan.md and tasks.md.
   If an agent or hook invoked it, or those files changed materially since the human last saw them,
   ask for explicit approval first. Material changes during the run need renewed approval.
2. **Run directory**: use `<git dir>/speckit/<feature directory name>`, with `<git dir>` from
   `git rev-parse --absolute-git-dir`. Keep its `status.md` current: host, phase, active and accepted
   milestones, base commit, approval, child run ids, review rounds, rulings, E2E cost choices,
   evidence paths, any user pause, and the next action. If it already exists, resume from it and keep the
   review counts. Track each feature's dependencies, criteria, state, worktree, candidate,
   latest run IDs and evidence. Reconcile live work before dispatch; never duplicate an owner.
3. **Coverage**: check that each acceptance criterion maps to a task and a test or check. If not, stop
   and suggest `__SPECKIT_COMMAND_ANALYZE__` or `__SPECKIT_COMMAND_TASKS__`.
4. **E2E**: read the root `AGENTS.md` for E2E instructions, exemptions and `qex-e2e` declarations. E2E
   runs when a feature is first added, unless the repository says otherwise, and only once each phase
   is complete: in the last verification of the phase and in final verification, never for single
   tasks, waves or other milestones. Without phases, it runs once in final verification. If the journey is
   missing, ask for it or for an explicit exemption. Before a new declaration or workload variant
   runs, including a probe, propose its CPU, RAM, worker limits, scope and queueing effect, and wait
   for the user's choice. The executor records that choice in `AGENTS.md`.

### Resume after a host move

`workspace-dispatch` moves the worktree and the run directory, but not running children. When a
workspace handoff resumes this run:

1. Read the handoff, `status.md` and the latest reports. Keep approvals, review counts, rulings, E2E
   cost choices and any user pause. The move itself approves nothing and does not end a pause.
2. Child run ids and qex job ids from the other host are dead. Launch fresh children with the same
   roles and models. Tell a new executor to continue from the partial diff and the last report.
3. Check that this host has the tools, devices and qex budget for the remaining work. Report what is
   missing instead of lowering a check.
4. Evidence still counts when the source matches and the check does not depend on the host. Run the
   other checks again.
5. Record the new host in `status.md`, then continue from the next action. Before any merge the user
   asks for, return the workspace to its home host unless they say otherwise.

### Launch children

Write a brief to the run directory for each assignment. Include the absolute worktree, the source
identity, the absolute contract path, the paths of spec.md, plan.md, tasks.md and
`.specify/memory/constitution.md`, the task ids and criteria in scope, the owned paths, the exact
commands and locks, and the report path. Give paths and line ranges instead of pasting documents.

Use this shape for every role, changing the key, label, phase, agent, model and file names. The
examples here show the primary executor model; use the fallback when it applies:

```js workflow
const child = await runs.run("execute-m1", {
  label: "Implement · M1", phase: "implementation", agent: "worker",
  model: "magpie/group/sol:medium",
  task: "Act only as the executor. Read <run dir>/executor-brief.md and the contract it names, then complete the assignment. Do not subdelegate.",
  notifyOnComplete: true,
  output: "<run dir>/execute-m1-result.md", outputMode: "file-only",
});
return { ok: child.ok, runId: child.runId, report: child.outputReference };
```

Send it in the same reply as `subagent({workflow: true, async: true, cwd: "<worktree>"})`. To continue
the same role, use a new key with `resume: "<latest run id>"` and omit `agent` and `model`. Never resume
a child under another role. After launching, yield; completion wakes this session.

### Checkpoint and verification budget

- Before dispatch, list pending checks in the brief and link it in status.md. Include the absolute
  path to references/evidence.py beside the contracts, source identity, locks, cheap preflight,
  required full gates and command deadlines. Use the main checkout's contracts even in detached lanes.
- On each executor/verifier runs.run (including parallel and resumed children), set
  `control: { activeNoticeAfterMs: 1260000 }` for a 20-minute maximum command, or use the
  longest explicit Bash timeout in that brief plus 60 seconds, in milliseconds. Keep short tasks at
  the default. Never disable failure, supervisor, idle or completion signals. Bound each command
  separately; include queue and teardown time. Do not poll or narrate healthy work. On an alert,
  compare per-command output growth, completed attempts and job state against the last checkpoint.
  Reset the inactivity window on progress, not the absolute deadline. Intervene on failure, blocked
  requests, missed deadlines or unexpected silence beyond the brief's quiet window.
- After launch record child run ID and role. At each handoff update status.md with source, host,
  passed/failed/pending/invalidated check IDs, attempt paths, job IDs and next action. Before reload
  drain children. After interruption reconcile live runs and jobs with the brief and attempt records
  first. Reattach to live work; never double-submit. Missing results are incomplete. Resume only
  outstanding or invalidated work on matching source and environment; require new evidence for it.
- Lanes prove changed behavior and consumers. Deduplicate identical joined checks on the integrated
  source. Keep independent verification separate. For repairs map changed paths and dependencies to
  affected checks and rerun those. Broaden on uncertain impact. Never waive project,
  phase, review, repetition or final acceptance requirements. Report decisions, blockers, failures
  and completed milestones, not routine progress.
- Give workers exact paths, relevant excerpts, settled contracts and check IDs. Batch independent
  reads and keep handoffs concise. Use one writer at a time for integration; for clean joins request only patch
  application and required combined checks, not a second implementation pass. Put optional full
  suites at integration, not every lane. Run repeats for concurrency risks, benchmarks for affected
  performance and optional mutations for critical gaps ordinary tests cannot prove. Keep all required
  gates. Record elapsed time to acceptance including repairs, model and first-pass failures by scope;
  use this rather than first patch latency to assess executor quality.

### Check cost per round

- Every implementation or repair round runs cheap preflight, static checks, builds that finish quickly
  and targeted tests of the changed behavior and its callers. Repeat runs (such as race x20) cover only
  new tests and tests whose behavior or product code changed in that round.
- Run the full mandatory list once per integrated feature on the exact tree to be committed.
  Overlap independent review and checks when isolation permits. No commit until every item passes on that tree. Reuse passes from an identical tree. Include
  repeats that have not passed on unchanged code. After a failure, repair it, review the fix, then
  rerun the failed gate, affected tests and any gate whose inputs changed.
- Mark skipped checks "deferred to the pre-commit full run" in briefs and reports, never as passed.
- Before dispatch, add up expected check time from earlier evidence records. If it exceeds the expected
  coding time, consolidate duplicate checks and narrow only optional repeats. Never drop a mandatory gate to save time.
- Tell the user the expected duration at launch, with its basis, and say so when a run goes well past it.
- Put the recurring review findings of this run into every brief, so the first attempt avoids them.

### Contract gate before dispatch

Check the feature's contract-review.md READY status and input hashes against contracts/index.md
and the listed sources on start or resume. Pass only applicable invariant IDs, resolved decisions
and test scenarios to each worker. Never launch routine Astra reviews here. Missing or stale
baselines and material contract gaps go back to /speckit.plan before affected writes. For an
in-flight legacy feature use one retrospective baseline covering remaining scope and inherited
boundaries. Do not reset task progress. Apply the review and verification rules below to violations of settled behavior.

### Deliver features

1. Map approved tasks to independently acceptable outcomes in status.md. One executor owns
   each feature end to end, including tests and repairs. Checkboxes are coverage, not dispatches.
   Bundle coupled IDs within a feature; preserve all dependencies, explicit safety checkpoints,
   shared-file ownership, milestone and human gates. For legacy Execution tables retain required
   ordering; do not restart completed slices or reset budgets. Reconcile existing assignments first.
2. Dispatch independent work continuously within approved scope, including while upstream
   candidates undergo review, verification or repair. Do not wait for prerequisite acceptance
   to start work that can be implemented and tested against stable reviewed contracts.
   Contract-ready means a current READY receipt, settled interface and failure semantics,
   named producers and consumers, disjoint ownership and independently runnable checks.
   The orchestrator confirms the interface with its producer and freezes it by recording
   the reviewed revision and consumer assumptions before dispatch. Record each dependency's contract IDs and revision, permitted work, blocked work and
   integration prerequisites in status.md and the executor brief. Reassess on resume and
   each contract, capacity or gate change. Preserve explicit start gates and approvals.
   Defer work needing unavailable producer code or shared wiring; never assume an API.
   If a contract changes, pause affected work, invalidate affected evidence, reconcile the
   baseline through the contract gate and recheck consumers before relying on their work.
   Require disjoint source and test ownership, independent checks and sufficient resources.
   Use separate worktrees from a clean integrated HEAD, isolated databases, ports and scratch;
   cap concurrent executors at three. Otherwise serialize. Keep shared changes with one integrating
   executor. Use independent asynchronous launches so a slow sibling cannot delay a ready result.
   For managed lanes add worktree: true to the run above and retain the returned patch and worktree.
   Resolve cross-feature questions; leave implementation sequence and routine choices to the owner.
3. Freeze each complete candidate (base, HEAD, diff including untracked content and source identity).
   Directly launch a fresh independent Reviewer and a separate fresh Verifier for applicable checks.
   Run in parallel when safe; serialize exclusive checks and respect gate order. No writes to that
   tree until both finish. Other isolated features may continue. Require full feature coverage;
   split large reviews into bounded file slices in one round, not extra implementation assignments.
4. Consolidate confirmed Critical findings and failed mandatory checks for the original executor.
   Resume its latest run for focused repairs. Record all dispositions; Important and Minor are notes.
   Only confirmed Critical bugs justify review-driven refactoring. Make the smallest
   necessary fix. Do not assign repairs, cleanup or another review for Important or Minor
   notes, style or speculative improvements. When no Critical remains, advance to the next
   required gate. Never reset the review budget by renaming or splitting work.
   Reverify affected checks independently. Round two covers only Critical fixes and
   affected callers. Keep the two-round
   cap per scope across resumes; escalate unresolved Critical defects or further required review
   to the owner rather than restarting or accepting. Missing evidence blocks acceptance.
5. Before joining a dependent feature, require integrated acceptance of every prerequisite
   and confirm the accepted interfaces still match the recorded contracts. For early starts,
   have the executor rebase onto the current accepted base in isolation, resolve conflicts,
   then freeze the combined candidate for step 3. Independently rerun all required feature
   and consumer checks there before integration; pre-rebase results are diagnostic only,
   overriding evidence reuse. If the base moves, repeat this gate. Never join partial work.
   Join cleared patches serially through an executor on the integration tree, preserving unrelated
   work. Review new wiring, conflicts and affected seams; independently verify on frozen integrated
   source. Reuse matching evidence only; invalidate affected checks after changes. No duplicate full
   review of unchanged work. Commit only approved feature files after mandatory checks and review,
   with no active child on that tree. Invocation authorizes these local checkpoints, not merge,
   push or archive. Retain isolated worktrees until joined and committed.
6. Mark covered IDs in tasks.md only after integrated acceptance. Release newly unblocked
   work immediately. Keep scope, approvals and pauses across resumptions. Escalate blockers without
   declaring completion. At milestone and phase boundaries verify integrated coverage and audit
   remaining seams. E2E only at phase end and final acceptance; rerun affected journeys after fixes.
   Continue across approved phases for full-spec delivery. Require all applicable checks on final
   source, reviews and owner decisions before reporting success. Report omissions and blockers.
