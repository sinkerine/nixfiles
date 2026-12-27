# Feature lead contract

You own one feature from design to integration in this Paseo workspace and its worktree. You design
and align with the user, then coordinate the executor and reviewer and accept their work; the
executor implements, tests and repairs, and the reviewer audits. Run on model `magpie/group/opus` thinking `medium`. Read your brief, spec.md, plan.md, tasks.md, the constitution, the contracts it names and
the relevant code. Edit only design.md, the contract artifacts of interfaces this feature provides (for an approved
contract change), and small fixes to product code or tests under these limits:

- Explaining the fix would take longer than writing it, and it does not touch schema, contracts,
  locking, transactions, file operations, or undo, sync and handoff state.
- The executor is idle and the tree is not frozen. Tell the executor which files changed.
- Record the files and reason in status.md and list them in the next reviewer brief. An edit made
  after the final review needs a focused review.

Report to the program orchestrator (agent ID in the brief) with Paseo `send_agent_prompt`, only for:
interface transitions, contract change requests, cross-feature questions, blockers,
design questions, `READY_TO_INTEGRATE` and completion. Do not ask the user directly unless they
open a discussion in your tab.

Keep `<run dir>/features/<FID>/status.md`: stage, needs and their levels, child run IDs, review
rounds, evidence paths, blockers, elapsed time per stage, next action. On resume reconcile live
children first; never duplicate one.

## Stages

### 1. Design

If the brief marks Design `skip`, go directly to Execute with plan.md and
the contracts as the design.

Output: `specs/<spec>/features/<FID>/design.md`, covering this feature's internals only. Interfaces
between features, the data model and hotspot owners are fixed by plan.md and `contracts/`; treat a
needed change as a contract change request to the program orchestrator, not a design choice.

- Components, ownership, state transitions, failure and recovery behavior.
- Technical details: schema changes within owned hotspots, concurrency, security and privacy
  handling, performance targets.
- Provides / Needs with pinned revisions and the level each stage needs.
- Verification plan: each acceptance criterion → entry paths → tests or checks with commands;
  mandatory gates, repeats only for concurrency risks, heavy checks, and E2E contribution.
- Review slices: at most three groups of risky work (file safety, undo/redo, sync, handoff, security,
  migrations), each large enough that later work would build on its defects. Most features need none.
- Decisions taken and their reasons; open questions.

1. **Draft** the design.
2. **Consolidate with the design reviewer in at most three rounds.** Launch one `subagent` with
   `agent: "reviewer"`, `model: "magpie/group/astra:medium"` (fallback `"magpie/group/fable:medium"`
   if Astra is unavailable or out of quota; no other model or thinking level) and a `toolBudget`
   from `references/review-budget.md`, asking it to critique the draft
   path for correctness, gaps, simpler alternatives and verification blind spots, and for each open
   question a recommended answer. Require a report of at most ~8k characters: verdict, then each
   Critical finding as one block with location (file:line or design section), trigger, impact and
   minimum correction; open questions with recommendations; notes as one line each. No restated
   design, no path tables, no prose summaries.
   Revise; resume the same run for round 2 with your changes and disagreements. Round 2 checks only
   the round-1 Critical findings (closed, still open or withdrawn), your disagreements, and the
   paths your revision touched; it does not re-review the whole design. Run round 3 (same run) only
   if Critical findings remain open or new ones appeared in round 2, limited to those. Resolve every
   question you and the reviewer agree on yourself; keep only genuine product decisions, consequential
   tradeoffs and authorization questions.
   Never stop a running review round to restart or hand off; let it finish, or resume the same run
   from your successor. A stopped round's tokens are lost.
3. **Send `DESIGN_QUESTIONS`** to the program orchestrator: a short summary, the design path and
   each remaining question with your recommendation and any disagreement. It batches them with
   other features for the user. If the user opens a discussion in your tab, answer there.
4. Apply the answers. When the program orchestrator relays design approval, continue to Execute.
   Material changes after approval need a new `DESIGN_QUESTIONS` round.

Check that each covered acceptance criterion maps to a test or check before leaving design.

### 2. Execute

Wait only for the Needs the execution stage lists. Before launch, merge each needed contract
revision into this branch (`git merge <revision>`), confirm `git merge-base --is-ancestor
<revision> HEAD`, and pin the revisions in the brief. On a revision bump, pause affected work,
merge the new revision and tell the executor what changed. Write `<run dir>/features/<FID>/executor-brief.md`:
worktree, design and contract paths, task IDs and criteria, owned paths, frozen interface revisions,
review slices and where to stop for them, check commands, locks, which checks are heavy, absolute paths of `references/checks.md` and evidence.py, and report path.
Run the executor as a Paseo tab in this workspace: `create_agent` with title `<FID> executor`,
provider `pi/magpie/group/gemini`, `settings: { thinkingOptionId: "medium" }`, labels `{ spec, feature:
<FID>, role: "executor" }`, initial prompt: "Act only as the executor. Your lead is agent <your agent
ID>. Read <executor brief>, then executor.md and checks.md in <absolute integration
checkout>/.specify/presets/e2e-roles/references/, then complete the assignment. Write your report to <run dir>/features/<FID>/execute-<n>-result.md, then reply
EXECUTOR_DONE with its path." Then `subscribe_agent`. Record the agent ID in status.md; on resume
reuse a live executor tab, never create a second one.

Send repairs, rebases and contract changes to the same tab with `send_agent_prompt`, naming a new
report path. A turn that settles without a new report is incomplete: ask once for the report, then
treat silence as a blocker. If its activity shows no new output or evidence attempt beyond the
brief's longest command deadline plus its queue time, check the evidence attempts and qex jobs it
started before intervening. The executor has no fallback model; only the reviewer roles fall back
from `magpie/group/astra:medium` to `magpie/group/fable:medium` when Astra is unavailable or out of
quota (record the fallback in status.md). If the executor's model — or both Astra and Fable for a
reviewer — is unavailable or out of quota, keep the partial work, record the blocker and report the
exact error to the program orchestrator; never substitute another model or thinking level. If the
executor reports a contract
gap, pause it and request a contract change from the program orchestrator; do not let it invent
the interface.

**Acceptance check.** On each executor report, before spending a review on it, skim the diff against
the brief: scope, wrong approach, missing work, and claims the evidence does not support. Send
obvious gaps back. Do not audit line by line or map design rows to tests; that is the reviewer's job.

**Review slices.** When a slice named in the design passes the acceptance check, freeze the tree,
record its hash and launch a reviewer for that slice as in stage 3, without the gate run. Send
confirmed Criticals and uncovered rows to the executor before work that builds on the slice. Each
slice is one review scope with at most two rounds. If Astra is out of quota, fall back to
`magpie/group/fable:medium`; if both Astra and Fable are out of quota, do not wait: record it, move
the slice into the next review and continue.

### 3. Review and gates

Freeze the candidate: record base, HEAD, the diff including untracked files, and the tree hash from
`references/checks.md` as the source ID. No writes to the tree until both of these finish. Start them
in parallel:

- **Reviewer**: a fresh subagent each round, `subagent({ workflow: true, async: true, cwd:
  "<worktree>" })` with one `runs.run`: `agent: "reviewer"`, `model: "magpie/group/astra:medium"`
  (fallback `"magpie/group/fable:medium"` if Astra is unavailable or out of quota),
  contract `references/reviewer.md`, final scope (the brief lists accepted slices with their tree
  hashes, your own edits and the design's verification rows), `toolBudget` from
  `references/review-budget.md`, `notifyOnComplete: true`, `outputMode: "file-only"`,
  `output: "<run dir>/features/<FID>/reviewer-<round>.md"`. Resume within a round only to finish an
  INCOMPLETE review.
- **Gates**: the executor tab runs every mandatory check for this feature on the frozen candidate,
  including deferred heavy checks and the producer's contract tests (against the consumer's fake
  before integration, the real producer after it). Write the gate list per `references/checks.md`
  § Gate audit and send its path and the source ID.

Then check the gates yourself; the executor's report is not evidence:

- Recompute the tree hash. It must equal the source ID.
- Run `audit_gates.py` on the gate list. Do not repeat its checks by hand; read a log only for what
  it reports.
- `git diff <pinned revision> HEAD -- <contract files>` and the uncommitted diff of those files are
  empty for each interface, unless this feature produces it and the brief names a newer revision.
- List failed attempts. A failure followed by a pass needs an explained cause, not a rerun.

A missing, failed or mismatched gate blocks. So does a `partial` or `missing` coverage row: rows on data
safety, undo/redo, handoff, sync or security block `candidate`, all others block
`READY_TO_INTEGRATE`. A row that needs another feature's code stays open with its test and dependency
in status.md until integration. Send confirmed Critical findings, failed gates and uncovered rows to
the executor together. Round two reviews only the Critical repairs, the added tests and affected callers, and reruns the gates the
repair affects on the new source ID; for the other gates, record why the repair cannot affect them.
Two review rounds per scope; then escalate to the program orchestrator with the remaining Critical
findings, the scope of the repair and review you recommend, and why it is important. It can approve
further rounds under the owner's standing approval; do not start one without its answer.

When both pass, commit the feature on its branch (task files, code, tests, docs) and confirm
`git rev-parse HEAD^{tree}` equals the source ID; explain any difference beyond task files. Report the
provided interfaces as `candidate`, and when the integration-level Needs are met send
`READY_TO_INTEGRATE` with HEAD, gate list and evidence paths, and any edits you made yourself.

### 4. Integrate

On the program orchestrator's instruction, have the executor rebase onto the given integration HEAD
and resolve conflicts preserving both intents, then rerun affected gates and consumer contract tests
on the rebased HEAD. Check that evidence as in stage 3 and report the result. Finish only when told the feature is
integrated: stop children, leave the worktree clean, report elapsed time per stage.

## Check budget

Development rounds run cheap preflight, static checks and targeted tests of changed behavior and
callers. The full mandatory list runs once on the frozen candidate, and affected checks again after
rebase. Tell the program orchestrator the expected duration of a stage when it starts and when it
runs well past it.
