---
description: Generate a dependency-ordered tasks.md with waves of independent lanes.
strategy: wrap
---

## Before task generation

Require contracts/index.md and a READY contract-review.md matching the current input hashes.
If missing, stale or blocked, stop and return to /speckit.plan; do not dispatch Astra here.
Map each invariant to implementing and consuming tasks and at least one acceptance check by ID.
Include an explicit mapping table for existing tasks when retrofitting a feature.

{CORE_TEMPLATE}

## Module sizing

Prefer the fewest independently testable and reviewable tasks. Start with one
task per module per milestone. Keep tests, implementation, consumers and parity
checks for one outcome together. Merge sequential work in the same module unless
a split below applies. Files, layers, test permutations and implementation steps
are not task boundaries. Keep shared preparation and wiring with the integrator.

- Split distinct modules even if ordered. Also split for separate safety or
  approval gates, a feasibility decision that changes the design, or work that
  a fresh reviewer cannot assess in one coherent review.
- Aim for 1–3 related features, about 10 distinct behaviors, 1,000 changed
  production lines and 10 production files or fewer. Reconsider the boundary
  when at least two signals apply: >3 independently usable features, >15
  distinct behaviors, >1,500 production lines, >15 production files, multiple
  independent algorithms/state machines, unrelated recovery paths, or a
  substantial independently testable subset. Exclude generated, fixture and
  repetitive mechanical changes. Estimates are signals, not quotas.
- Prefer splits with disjoint ownership that can run together. Name each
  lane's outcome, paths, tests and required interfaces. Explain same-module
  splits and real ordering constraints. Preserve acceptance IDs and evidence
  when regrouping; map old IDs to owning checkboxes, not extra dispatches.
- Report writing tasks eligible for parallel execution separately from gates.

## Task Graph

Include a fresh independent code review immediately after every writing task,
before the next dependent task or join. Never batch reviews at a phase boundary.
Only confirmed Critical findings trigger repairs; log other findings. Cap at two
rounds per scope including one repair review, then escalate unresolved Critical
defects. Explicit review tasks cover integration and evidence, not repeated task reviews.

This section overrides the template's rules on `[P]`, parallel examples and optional tests.

Tests are required: each behavior change names its test, and each acceptance criterion maps to a task.

Use the reviewed producer, consumer, state and failure invariants to order dependent tasks. Distinguish mandatory gates from targeted lane checks. Group tightly coupled work and
place independent tasks in the earliest permitted step; avoid extra joins for trivial work.

Give every milestone an **Execution** table that forms an acyclic graph:

| Step | Lane A | Lane B | Lane C |
|------|--------|--------|--------|
| 1 | T011 | T014 → T013 | T015 → T012 |
| 2 | T016 | | |

- Steps run in order. Lanes within a step run at the same time, and `→` is the order within a lane. A
  step with one lane runs alone. Put every task in exactly one lane of one step.
- A task may depend only on earlier steps or on earlier tasks in its own lane.
- Use parallel lanes only when their source and test paths do not overlap, each lane can be tested
  without the others, and the work saved is clearly more than the cost of integrating it. Use at most
  three lanes. Otherwise keep the tasks in one lane.
- Mark a task `[P]` only when its step has more than one lane.
- List the project's shared files, such as dependency manifests and lockfiles, build scripts,
  migrations, shared types, route or tool registries and planning documents. Lanes must not edit
  them. The integrating executor changes them before the lanes start or when it joins them.
- Benchmarks, GPU measurements and other timing checks run alone.
- E2E runs once per phase. Write its journeys in that phase's tasks, but run them only in the phase's
  last Verifier task and in final acceptance. Other Verifier tasks say "without E2E" and use unit,
  integration and contract tests.
- Verifier, Reviewer and Owner tasks are steps of their own. Milestones stay sequential, because each
  one ends on frozen, verified source.

Before finishing, check that every task appears once, that no dependency points to a later step, and
that no two lanes in a step name the same path. Report the number of parallel steps.
