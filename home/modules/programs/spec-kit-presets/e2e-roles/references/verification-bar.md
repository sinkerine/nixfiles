# Verification bar

Applies to every Spec Kit command and role. Where another preset rule is stricter, this file wins.

**Verification should not be too strict. Once the feature's core journey and data flow are verified,
it passes.**

- **Core journey**: the main path a user or caller takes to get the feature's outcome, through the
  real entry path.
- **Data flow**: the data on that path goes from its input through each owner to where it is stored
  and consumed, and arrives correct.

## Required

- One main test or check for each core journey, covering its data flow. One test may prove several
  acceptance criteria.
- The build, and the few checks the project itself declares mandatory.
- The contract tests for the interface behavior the core journey uses.

A failure or recovery test is required only when that behavior is itself the core journey, such as
restoring a backup or undoing an edit.

## Not required

Edge cases, input variants, rare failure paths, extra platforms, exhaustive criterion or invariant
coverage, repeated runs, fault injection, benchmarks without an approved target and broad optional
suites. Their gaps and failures are notes: list them, do not block, repair or start another round.

## What still blocks

- The core journey or its data flow fails, or was not actually run.
- A required check above fails.
- A confirmed Critical defect on a reachable path, such as data loss or a security breach. A missing
  test for one is not a defect.

A lighter bar never means a false result. Report what ran, what failed and what was not verified;
never call an unrun check passed. If the project constitution or the user explicitly demands more,
follow that and name the rule.
