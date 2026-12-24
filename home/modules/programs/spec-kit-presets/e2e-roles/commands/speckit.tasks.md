---
description: Map acceptance checks and dependencies to independently deliverable features.
strategy: wrap
---

## Before task generation

Require contracts/index.md and a READY contract-review.md matching the current input hashes.
If missing, stale or blocked, stop and return to /speckit.plan; do not dispatch Astra here.
Map each invariant to implementing and consuming tasks and at least one acceptance check by ID.
Include an explicit mapping table for existing tasks when retrofitting a feature.

## Architecture maintenance

Read plan.md Architecture impact. For each affected ARCH ID assign producer/consumer checks
to affected milestones; prefer executable boundary tests. For A1–A3 schedule any necessary
documentation reconciliation after behavior verification, before final freeze, with one writer
after lane integration. No architecture tasks for A0.

{CORE_TEMPLATE}

## Feature delivery graph

Override template parallel examples and optional testing rules. A feature is one coherent
independently acceptable capability within the specification. Group its implementation,
consumers, tests and integration under one owner. Files, layers, line counts and checkboxes
are not dispatch boundaries. Split only for separate outcomes or necessary safety gates.

For each milestone provide a delivery table:
| Feature | Outcome | Covered task IDs | Prerequisites | Owned paths | Acceptance checks |
| --- | --- | --- | --- | --- | --- |

Map every task once to a feature or explicit gate. Preserve legacy IDs and approvals.
Check for cycles, missing criteria and hidden dependencies through state, recovery,
shared files and consumers. Require failing then passing tests for behavior changes.
Mark [P] only for independently testable features with stable interfaces and disjoint
ownership. Assign shared wiring to one integrating executor. Schedule by readiness, not
global waves. Allow at most three concurrent writers in separate worktrees.

Require a fresh independent review and verification per completed feature, not per step.
Cap review at two rounds including focused Critical repair review; escalate remaining
Critical findings. Only confirmed Critical bugs justify review-driven refactoring. Make the smallest
necessary fix. Do not assign repairs, cleanup or another review for Important or Minor
notes, style or speculative improvements. When no Critical remains, advance to the next
required gate. Never reset the review budget by renaming or splitting work.
Mandatory checks always block on failure. Verify integrated milestones,
audit seams and retain human gates. Schedule E2E only at phase end and final acceptance.
Run timing, benchmark and GPU measurements alone.
