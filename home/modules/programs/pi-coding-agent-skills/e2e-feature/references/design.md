# Independent visible Gemini design and Opus design-review tabs

Design uses `pi/magpie/group/gemini` with high thinking, and the post-approval design-review round uses `pi/magpie/group/opus` with high thinking. Each runs in its own top-level Paseo agent and visible Desktop tab. Executor, reviewer and verifier remain direct Pi subagents. Do not use a Pi subagent, agent-scoped creation or a create-then-detach sequence for design or design review.

## Launch and visible-tab gate

Capture the orchestrator's `$PASEO_AGENT_ID` for the explicit handoff before launching design. If it is empty, omit the automatic handoff command from the brief and wait for the user to report that the approved plan is ready. Keep the independent visible design-tab requirement.

Write `<run dir>/design-brief.md` with the original request, preflight findings, exact worktree/branch/workspace, plan path, v2 plan requirements, known constraints, E2E classification, resource choices or unresolved proposals, and the approval/handoff contract below. Include that the Sol executor owns implementation and repairs, with separate Sol review/verification; the design agent must not implement, run tests, commit or subdelegate.

Launch into the orchestrator's existing feature workspace. Unset parentage only for this command, retaining the orchestrator's environment and daemon connection settings:

```bash
env -u PASEO_AGENT_ID paseo run --no-wait --json \
  --provider pi/magpie/group/gemini --thinking high \
  --workspace <workspace id> \
  --cwd <worktree> --title "Design: <feature>" \
  "Read <run dir>/design-brief.md and follow its design, approval and handoff instructions."
```

Capture the returned design agent id. Inspect it with `paseo inspect <design agent id> --json`; require `ParentAgentId` to be `null`, verify the intended workspace/worktree, and confirm Gemini with high thinking. Then run `paseo agent open <design agent id> --json` and require a successful open result. Creation or presence in the workspace agent list alone does not satisfy the visible-tab gate.

Record the design agent id, workspace, model/thinking, independence evidence and successful opening in run state. Tell the user the `Design: <feature>` tab is open and will request final plan approval before handoff. If placement, independence, model or opening fails, preserve the existing agent id and exact error and report the infrastructure blocker. Stop handoff until corrected; do not create duplicate sessions, substitute a subagent, install Desktop or change daemon configuration. Do not silently substitute another model on quota exhaustion.

## Design, approval and handoff brief

Require the design agent to explore the code and maintain `docs/features/<feature>-plan.md` with all sections required by the v2 skill, within the skill's plan size and heading rules. It may ask the user for missing requirements. Default to one coherent executor task; extra sequential milestones need justified dependency/checkpoint boundaries. Keep implementation, setup/tooling and repair ownership with the executor, and independent review/verification with separate children.

Once the plan is complete, the design agent presents its file link, design summary, acceptance criteria and material tradeoffs to the user in its own tab. It calls `ask_user` for final approval of that exact plan, offering approval or requested changes, and waits for an explicit approving answer. If changes are requested, revise and ask again. Do not send `PLAN_READY` until approval exists.

Record the reviewed plan revision, approval question/reference and explicit user answer in the plan's **Approval** section. Correlated asynchronous user answers count; pending receipts, silence, timeout/cancellation, unrelated messages and model assertions do not. Inspect existing question/result evidence before treating approval as missing, and never open a duplicate pending question. Approval/status metadata alone does not invalidate the reviewed content. Material changes to scope, behavior, acceptance criteria, design or authorization require renewed human approval.

After approval, save the final plan and send this handoff to the captured orchestrator agent id:

```bash
paseo send <orchestrator agent id> --no-wait --prompt "PLAN_READY <worktree>/docs/features/<feature>-plan.md: approved by the user. <one-line summary and approval record reference>"
```

Then tell the user the approved plan has been handed off. Never claim approval the user did not give. Later orchestrator questions before design review return to this same tab with `paseo send --no-wait`; revised material design requires renewed approval before another `PLAN_READY`. The orchestrator verifies and reuses the approval record, archives the design tab, and launches the independent Opus design-review tab below before committing the final plan, creating the execution goal and starting implementation.

## Opus design-review round

After `PLAN_READY` passes completeness and approval verification, archive the Gemini design tab (`paseo archive <design agent id>`) so only one writer owns `docs/features/<feature>-plan.md` at a time.

### Launch and visible-tab gate

Write `<run dir>/design-review-brief.md` with the original request, approved plan path and initial approval reference, exact worktree/branch/workspace, known environment constraints, E2E classification, and the audit/approval/handoff contract below. Include that the design-review agent must not implement, run tests, commit or subdelegate; its only writable surface is `docs/features/<feature>-plan.md` (and sibling `docs/features/<feature>/` notes if needed) when applying user-approved audit updates.

Launch into the orchestrator's existing feature workspace with parentage unset only for this command:

```bash
env -u PASEO_AGENT_ID paseo run --no-wait --json \
  --provider pi/magpie/group/opus --thinking high \
  --workspace <workspace id> \
  --cwd <worktree> --title "Design Review: <feature>" \
  "Read <run dir>/design-review-brief.md and follow its audit, approval and handoff instructions."
```

Capture the returned design-review agent id. Inspect it with `paseo inspect <design review agent id> --json`; require `ParentAgentId` to be `null`, verify the intended workspace/worktree, and confirm Opus with high thinking. Then run `paseo agent open <design review agent id> --json` and require a successful open result.

Record the design-review agent id, workspace, model/thinking, independence evidence and successful opening in run state. Tell the user the `Design Review: <feature>` tab is open to audit the approved plan for missing cases and handling. Apply the same infrastructure-blocker rules as the design tab: preserve the existing agent id and exact error on failure, stop handoff until corrected, and never substitute a subagent or another model on quota exhaustion.

### Audit, approval and handoff brief

Require the design-review agent to read `docs/features/<feature>-plan.md` and inspect the real codebase to audit missing cases and handling: edge cases, failure/error/recovery paths, state/lifecycle/concurrency transitions, retry/resume/cancellation, boundary inputs, external contracts/callers, protected state/side-effect boundaries, and missing acceptance/test coverage. Focus on concrete missing cases and weak handling — omit style preferences and hypothetical impossible states.

Handle the audit result in one of three ways:

1. **No material gaps found**: Leave the approved plan unchanged (or record editorial-only clarifications with a reason), do not ask for duplicate approval, tell the user the audit found no material gaps, and send the handoff immediately.
2. **Missing cases or handling gaps found**: Present the concrete findings (missing case, codebase evidence, impact and proposed handling/plan update) to the user in the `Design Review: <feature>` tab and call `ask_user` so the user can choose which additions to adopt or decline all.
   - If the user declines all findings, leave the approved plan unchanged and send the handoff.
   - If the user adopts material changes, update `docs/features/<feature>-plan.md` (keeping it under 40 KB with all required sections, `AC`/`D` numbering and criterion → test mappings intact), record the updated plan revision, audit summary and explicit approving answer in the plan's **Approval** section, then send the handoff. If the user requests further revisions, revise and confirm with `ask_user` before handoff.

After the audit settles, send this handoff to the captured orchestrator agent id (omit when `$PASEO_AGENT_ID` was empty and wait for the user's report):

```bash
paseo send <orchestrator agent id> --no-wait --prompt "DESIGN_REVIEW_READY <worktree>/docs/features/<feature>-plan.md: <no material gaps | reviewed; no changes adopted | updated and approved by the user>. <one-line summary and approval record reference>"
```

Then tell the user the design review has been handed off. Later orchestrator questions about missing approval or incomplete plan updates return to this same tab with `paseo send <design review agent id> --no-wait`. Once verified, the orchestrator records the final approval and audit reference in `<run dir>/approval.md`, commits the final approved plan, archives the design-review tab with `paseo archive <design review agent id>`, and creates the execution goal.

## Waiting and recovery

After opening either tab (and bounded read-only host checks during initial design), the orchestrator yields. Do not poll the design or design-review tab or treat ordinary turn-finished notices as handoff. Only `PLAN_READY`, `DESIGN_REVIEW_READY` or a user report that the phase is ready triggers plan/approval checks, and neither bypasses them. Before a goal exists, use the native Paseo message delivery; after a goal exists, a later design dependency may use the shared source-specific wait contract. A separate design or design-review agent does not hold Pi subagent continuation automatically.

Preserve the active design or design-review agent id, audit findings and approved plan across interruption or host moves. Reuse a live correctly placed tab when possible. If a supported move requires recreation, first confirm the old writer stopped, preserve decisions, audit findings and approval evidence, then launch and open a new independent Gemini (for design) or Opus (for design review) tab with the same gates. Do not recreate a completed design or design-review phase or request duplicate approval merely because execution moved hosts.
