---
description: Design the feature and review one contract baseline before tasks.
strategy: wrap
---

**Verification bar**: do not be too strict. A feature passes once its core journey and data flow are
verified; other gaps are notes. See `.specify/presets/e2e-roles/references/verification-bar.md`.
Name each feature's core journey and data flow in plan.md; plan checks for those only.

## Architecture maintenance

Before design read docs/architecture/{README,invariants}.md and relevant decisions. If absent,
record the gap and request /speckit.architecture init before decisions involving shared boundaries.
Include Architecture impact in plan.md: A0 none (justify), A1 local extension, A2 cross-component,
A3 system decision. List affected paths, ARCH IDs, consumers, dependencies, ownership changes,
checks and doc changes. For A2/A3 follow /speckit.architecture propose in the feature directory;
include the delta in the same independent contract review, not a second call. Require explicit
user approval for A3 before READY. Never rewrite shared architecture during planning.

{CORE_TEMPLATE}

## Contract baseline (required before completing design)

This extends Phase 1 before the completion report, post-plan hooks or handoff to tasks.
The planner defines contracts; a separate reviewer checks them. Keep one durable
`contracts/index.md` under the feature directory. For existing features retain settled rulings,
cite existing documents rather than duplicating them, and distinguish proposals from requirements.

1. Map each requirement to stable invariant IDs, producer and consumers, authoritative state,
   preconditions, observable outcomes and acceptance examples for the core journey and data flow. Cover applicable
   wire formats/defaults, identity, transitions, concurrency, retries, cancellation, partial success,
   recovery, user-visible errors and measurable performance limits. Link source sections. Record
   exclusions with reasons; do not prescribe private implementation details. Resolve known questions
   against approved sources first. Ask the user for material product decisions.
   For cross-feature dependencies name the reviewed contracts and any explicit start gates. A
   consumer feature starts only after its producers are integrated, so keep these dependencies few.
   Keep prerequisite acceptance as an integration gate even when implementation overlaps.
   Settle every cross-feature decision here: architecture, data model, the single owner of each
   shared hotspot (schema versions, migrations, registries, shared wiring) and every interface
   between features. For each interface write `contracts/IF-<name>.md` naming its producer plus
   its code artifacts: shared types, interface or schema definitions and contract tests that
   compile and fail until the producer implements them. Contract tests cover the behavior the core
   journeys use, not every variant. No implementation or fakes. These are
   the only cross-feature design inputs; feature leads design internals only.
2. Identify the baseline by feature and a sorted path → content hash manifest (git hash-object)
   of spec, plan, applicable constitution, data model, referenced decisions, applicable architecture files, feature delta, contract files and contract code artifacts.
   Include the index. Exclude the receipt, generated tasks and reports. Store the manifest in
   `contract-review.md` beside plan.md. Compare with the prior receipt before dispatch.
3. On the first baseline review the whole feature once, not per milestone, phase, task or lane.
   Reuse the receipt for unchanged behavior. For editorial changes document equivalence and refresh
   hashes without a call. For material requirement or interface changes, contradictions, or unresolved
   data-loss/security decisions review only the changed invariants and their consumers. A code bug,
   test addition or internal refactor is not a contract change.
4. This command authorizes one fresh, read-only direct Pi subagent per review, never the planner,
   executor or Sol implementation reviewer. Freeze source and HEAD. Write a brief outside the checkout
   naming the manifest, absolute input paths, relevant excerpts and
   `.specify/presets/e2e-roles/references/contract-reviewer.md`. Use subagents_enable if needed,
   then subagent with agent `reviewer`, model `magpie/group/astra:medium` (fallback
   `magpie/group/fable:medium` if Astra is unavailable or out of quota), the brief, and a
   `toolBudget` from `.specify/presets/e2e-roles/references/review-budget.md`. No other fallback,
   delegation by the child, or self-approval. On interruption reconcile the run ID and resume the
   same review. On unavailable tools, failed launch, changed inputs or incomplete coverage, stop
   before tasks and report the blocker.
5. Record review scope, revision, run ID, model, verdict, findings, resolutions, evidence and
   outstanding decisions in the receipt without private paths. Keep the original verdict distinct
   from gate status. Resolve findings, record user choices and refresh affected documents. Reuse
   reviewed alternatives; only a material delta outside reviewed options needs targeted review.
   Mark the gate READY only with complete coverage and no unresolved blockers; otherwise BLOCKED.
   This gate does not replace human approval, code review or independent verification.
6. When READY, commit the contract files and artifacts alone; that commit is revision r1 of
   every interface, recorded in contracts/index.md.
