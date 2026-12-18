---
description: Generate a dependency-ordered tasks.md with waves of independent lanes.
strategy: wrap
---

{CORE_TEMPLATE}

## Task Graph

This section overrides the template's rules on `[P]`, parallel examples and optional tests.

Tests are required: each behavior change names its test, and each acceptance criterion maps to a task.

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
