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

Declare dependencies on interfaces, never on whole features, following
`.specify/presets/e2e-roles/references/dependencies.md` for levels, default needs, hotspots and cycles.

Map every task once to a feature or explicit gate. Preserve legacy IDs and approvals.
Check for cycles, missing criteria and hidden dependencies through state, recovery,
shared files and consumers. Require failing then passing tests for behavior changes.
For each dependency name the reviewed contract IDs and any explicit start gates.
List every upstream prerequisite in the Needs column: a feature starts only after the producers of
all its Needs are integrated, so declare only real dependencies and prefer splits that leave
features independent. Order features so producers come first. Mark [P] for independently testable work with stable interfaces
and disjoint ownership; keep one feature owner. Preserve explicit legacy start restrictions
until the owner approves changing them. Schedule a rebase and a new gate run
of each feature on the current integration HEAD before integration. Assign shared wiring to one integrating executor. Schedule by readiness, not
global waves. Each feature has one executor in its own worktree; at most three
features run concurrently, and only features that do not depend on each other.

Schedule one final independent review and one gate run per completed feature, plus at most three
review slices for risky work named in its design; never one per step. Schedule one
independent verification with E2E on integrated source per phase and at final acceptance. Review
rounds and repair rules follow the constitution. Mandatory checks always block on failure. Retain
human gates. Run timing, benchmark and GPU measurements alone.
