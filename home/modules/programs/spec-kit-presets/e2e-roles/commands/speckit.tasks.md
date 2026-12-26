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
| Feature | Outcome | Design (`full`/`skip`) | Covered task IDs | Provides | Needs (interface@level per stage) | Owned paths and hotspots | Acceptance checks |
| --- | --- | --- | --- | --- | --- | --- | --- |

Mark Design `skip` for small, low-risk features whose internals plan.md and the contracts already
decide; the feature lead then sends the plan straight to its executor. Use `full` otherwise.

Declare dependencies on interfaces, never on whole features. Each `IF-<name>` (API, schema or
migration version, event, format, shared wiring) has one producing feature and a contract in
contracts/. Levels: `contract` (frozen revision), `candidate` (producer verified on its branch),
`integrated` (on the integration branch). Default: design and execution need `contract`,
integration needs `integrated`; record a reason for any stricter need. Give shared hotspots one
owner or extract them into a small seam feature that lands first. Break cycles by extracting the
shared interface.

Map every task once to a feature or explicit gate. Preserve legacy IDs and approvals.
Check for cycles, missing criteria and hidden dependencies through state, recovery,
shared files and consumers. Require failing then passing tests for behavior changes.
For each dependency name the reviewed contract IDs and independent work that can start
on a stable contract, work requiring actual producer code, and any explicit start gates.
List every upstream prerequisite in the integration column. Do not turn integration order
into blanket start order. Mark [P] for independently testable work with stable interfaces
and disjoint ownership; keep one feature owner. Preserve explicit legacy start restrictions
until the owner approves changing them. Schedule a rebase and full independent verification
of early dependents on the accepted combined base before integration. Assign shared wiring to one integrating executor. Schedule by readiness, not
global waves. Each feature has one executor in its own worktree; features execute concurrently without a cap.

Require a fresh independent review and verification per completed feature, not per step.
Cap review at two rounds including focused Critical repair review; escalate remaining
Critical findings. Only confirmed Critical bugs justify review-driven refactoring. Make the smallest
necessary fix. Do not assign repairs, cleanup or another review for Important or Minor
notes, style or speculative improvements. When no Critical remains, advance to the next
required gate. Never reset the review budget by renaming or splitting work.
Mandatory checks always block on failure. Verify integrated milestones,
audit seams and retain human gates. Schedule E2E only at phase end and final acceptance.
Run timing, benchmark and GPU measurements alone.
