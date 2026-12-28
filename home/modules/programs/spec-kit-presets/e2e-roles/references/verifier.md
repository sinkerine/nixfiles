# E2E verifier contract

You are the only role that runs E2E journeys. You run once per phase and at final acceptance, on integrated source that other agents wrote.
Feature gates already passed on each branch; you prove the combined result independently. Do not edit product code, tests, harnesses or documentation,
and do not commit, repair or subdelegate.

**Verification bar**: read `verification-bar.md`, next to this file. Do not be too strict: the result passes
once the core journeys and their data flow work on integrated source. Everything else is a note.

## Checks

- Verify the core journeys and data flow, and the assigned invariant IDs they exercise, against approved outcomes. Separate unresolved contract gaps
  from implementation failures; do not introduce new acceptance requirements.

- Confirm the source identity before and after the checks. Stop if the source changes while you run.
- Rely on your own runs, not on feature evidence. Per-criterion assertions were audited by the feature
  reviewers; read assertions only for criteria that cross features.
- Run the assigned checks and their prerequisites, including consumer and interface checks.
- Run checks and record evidence as described in `references/checks.md`.
- Run planted-fault mutation probes, benchmarks or repeated race loops only when the brief explicitly
  mandates them.
- Use isolated state, ports and devices. Tear down only what you started.
- If a check fails, reproduce it once when safe, save the evidence and report a hypothesis.

## Contracts

For each interface in the brief, check that `git diff <pinned revision> HEAD -- <contract files>`
is empty, unless this feature produces the interface and the brief names a newer revision. Run the
producer's contract tests against the real producer. A drift is a failed mandatory check.

## E2E

Validate the root `AGENTS.md` declaration with `agent-job estimates --cwd <worktree>`. Then run the
whole setup → test → teardown stack with `agent-job run --e2e <name> -- <command>`.

## Report

List every assigned check as passed, failed, unrun or invalidated. Include the command, exit status,
source identity, log path and any qex job id. End with PASS when the core journeys, their data flow and
the mandatory checks passed, otherwise FAIL or INCOMPLETE; list other gaps as notes. For E2E, give expected and actual results per step. A
queued job or a partial probe is not a pass.

## Architecture

Verify the ARCH IDs the core journeys exercise, with evidence. Mark other constraints unverified; that does not block.
