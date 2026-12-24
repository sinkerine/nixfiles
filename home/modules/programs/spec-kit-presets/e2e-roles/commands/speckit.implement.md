---
description: Execute tasks.md through separate executor, verifier and reviewer subagents.
strategy: wrap
---

**Role override**: this session is the orchestrator. Follow the prerequisite, checklist, context and
hook steps below, but replace every Outline step that sets up, executes, tracks or validates the work
(steps 4-9 in the default template) with the **Role Dispatch** section at the end. Do not implement,
test or repair anything in this session.

{CORE_TEMPLATE}

## Role Dispatch

This section supersedes the Outline steps named in the role override above, including parallel `[P]`
execution, which follows **Run a wave** below. Run the mandatory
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
   review counts. Confirm that any earlier executor has stopped before launching another, except the
   lanes of one wave.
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
examples here and under **Run a wave** show the primary executor model; use the fallback when it applies:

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
  reads and keep handoffs concise. Use one integrator per wave; for clean joins request only patch
  application and required combined checks, not a second implementation pass. Put optional full
  suites at integration, not every lane. Run repeats for concurrency risks, benchmarks for affected
  performance and optional mutations for critical gaps ordinary tests cannot prove. Keep all required
  gates. Record elapsed time to acceptance including repairs, model and first-pass failures by scope;
  use this rather than first patch latency to assess executor quality.

### Check cost per round

- Every implementation or repair round runs cheap preflight, static checks, builds that finish quickly
  and targeted tests of the changed behavior and its callers. Repeat runs (such as race x20) cover only
  new tests and tests whose behavior or product code changed in that round.
- Run the full mandatory list once per writing task, on the exact tree to be committed, after its last
  review. No commit until every item passes on that tree. Reuse passes from an identical tree. Include
  repeats that have not passed on unchanged code. After a failure, repair it, review the fix, then
  rerun the failed gate, affected tests and any gate whose inputs changed.
- Mark skipped checks "deferred to the pre-commit full run" in briefs and reports, never as passed.
- Before dispatch, add up expected check time from earlier evidence records. If it exceeds the expected
  coding time, narrow the repeats or split the task. Never drop a mandatory gate to save time.
- Tell the user the expected duration at launch, with its basis, and say so when a run goes well past it.
- Put the recurring review findings of this run into every brief, so the first attempt avoids them.

### Contract gate before dispatch

Check the feature's contract-review.md READY status and input hashes against contracts/index.md
and the listed sources on start or resume. Pass only applicable invariant IDs, resolved decisions
and test scenarios to each worker. Never launch routine Astra reviews here. Missing or stale
baselines and material contract gaps go back to /speckit.plan before affected writes. For an
in-flight legacy feature use one retrospective baseline covering remaining scope and inherited
boundaries. Do not reset task progress. Apply the review and verification rules below to violations of settled behavior.

### Run a wave

Before dispatch, check module scope against the task-generation sizing rules.
Dispatch only checkbox IDs; include every mapped requirement in its owner's brief.
If the scope cannot be reviewed coherently, pause for an approved split, update
ownership, dependencies and coverage, and refresh briefs before resuming. Never
silently narrow scope or reset prior evidence or repair budgets.

A step in a tasks.md **Execution** table with more than one lane is a wave. Without such a table, run
every task sequentially. Run each wave like this:

1. **Check**: compare the lanes' owned paths. If they overlap, or a lane needs another lane's result,
   run them in sequence and record why. Start fewer lanes when the host lacks memory or CPU for all.
2. **Prepare**: have the integrator make the shared-file changes the lanes need, such as types and
   migrations. Review preparation immediately, then commit the task-owned files, because managed worktrees start from a clean HEAD. The
   command's invocation authorizes these checkpoint commits on the feature branch, not a push or merge.
   If unrelated changes keep the worktree dirty, ask the user or run the lanes in sequence.
3. **Launch**: launch only workflows supporting immediate per-task review, one task per lane at a time, each with its own brief, owned paths, ports,
   databases and scratch directory. Use at most three lanes.
4. **Join**: after every lane clears its own immediate reviews, read their reports. Brief the integrator with the patch and
   handoff paths, the join order and the requested shared-file changes. If one lane fails, keep the
   finished patches, repair or rerun only the failed lane, then join.
5. **Commit** the joined result after its immediate integration review and checks pass, then start the next step.

```js workflow
const lanes = await runs.all([
  { key: "m1-s1-a", label: "Implement · M1 step 1 A", phase: "implementation", agent: "worker",
    model: "magpie/group/sol:medium", worktree: true,
    task: "Act only as a lane executor. Read <run dir>/m1-s1-a-brief.md and the contract it names, then complete the assignment. Do not subdelegate.",
    output: "<run dir>/m1-s1-a-result.md", outputMode: "file-only" },
  { key: "m1-s1-b", label: "Implement · M1 step 1 B", phase: "implementation", agent: "worker",
    model: "magpie/group/sol:medium", worktree: true,
    task: "Act only as a lane executor. Read <run dir>/m1-s1-b-brief.md and the contract it names, then complete the assignment. Do not subdelegate.",
    output: "<run dir>/m1-s1-b-result.md", outputMode: "file-only" },
]);
return lanes.map((l) => ({ ok: l.ok, runId: l.runId, report: l.outputReference, artifacts: l.artifactPaths }));
```

Lane checks guide the lane only. Acceptance evidence comes from the integrated source. Do not remove a
lane's worktree until its patch is joined and committed.

### Run the loop

1. **Implement one task** per assignment in graph order, including sequential lanes.
   Treat substantive preparation and integration changes as separate writing scopes.
   Do not bundle adjacent IDs. Follow the wave rules for independent worktrees.
2. **Review immediately** when each writer stops, without waiting for other lanes,
   phase end or milestone verification. Freeze that worktree and HEAD. Save the task
   diff (including untracked files), checks and criteria. Launch a fresh independent
   Reviewer on that task alone. Split large filesets into bounded parallel slices in
   the same round; require complete coverage. No further writes there until all
   readers finish. Block dependent tasks, join and commit until the review clears.
   If workflow completion would delay dispatch, run lanes sequentially instead.
3. **Repair Critical only**. Judge reachable findings against requirements. Record
   severity, disposition and evidence in status.md. Important and Minor are notes,
   not repair assignments. Consolidate confirmed Critical fixes for this task into
   one focused repair pass. Recheck affected behavior and callers, then immediately
   launch round two on the frozen repair diff and affected consumers only.
   Maximum two rounds per scope, including across restarts. No third pass or count
   reset by relabeling a repair. If Critical remains after round two, stop and
   escalate to the owner; never auto-accept. No repair means no second round.
4. **Verify** independently on frozen integrated milestone source. Mandatory failed
   checks or missing acceptance evidence still block regardless of review severity.
   Reverify affected checks after fixes; preserve all mandatory gates and count
   changed work against its existing scope. E2E only at phase end and final acceptance;
   rerun only affected journeys after repairs. Explicit phase/final review tasks audit
   integration, uncovered seams and prior evidence, not a batch of first reviews.
   Verifier, Reviewer and Owner decisions do not recursively trigger reviews.
5. **Mark progress** only after review and required integrated evidence pass and
   no child is running. Only tasks.md may be edited among feature documents here.
6. **Final verification**: all required checks on final source, including applicable
   E2E. Later changes invalidate affected evidence. Accept only with passing evidence,
   required approvals and no unresolved Critical defects. Commit only task-owned files
   with no child running. Do not merge, push or archive unless asked. Report omitted checks.
