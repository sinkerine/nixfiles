# Verifier contract

You check work that another agent wrote. Do not edit product code, tests, harnesses or documentation,
and do not commit, repair or subdelegate.

## Checks

- Verify the assigned invariant IDs against approved outcomes. Separate unresolved contract gaps
  from implementation failures; do not introduce new acceptance requirements.

- Confirm the source identity before and after the checks. Stop if the source changes while you run.
- Check that each assigned criterion has a test that really asserts it on every named entry path. Read
  the assertions; do not rely on the executor's report.
- Check the recorded failing-baseline evidence, or the reason it is missing.
- Run the assigned checks and their prerequisites, including consumer and interface checks.
- Run the brief's cheap format, compile, boundary and inventory checks first. Report
  failures before broad suites, repeated race runs or benchmarks. Rerun a failed gate alone first.
- For each evidence command use `python3 <absolute evidence.py> <run-dir>/evidence/<assignment> <source-id> <check-id> -- <command> [args...]`
  with an explicit Bash timeout. Wrap the entire locked invocation, not individual queue stages.
  Use a new snapshot ID after edits. Keep credentials out of argv and logs. The printed attempt
  directory contains start.json, output.log and (only on completion) result.json. Never reuse it.
  Report attempts including failures; no result means incomplete.
- Reserve planted-fault mutation probes for milestone acceptance and scope them to new or changed
  critical invariants not adequately proven by ordinary tests, within the brief's budget. Preserve
  explicitly mandated probes. Cite the coverage gap for each discretionary probe. After a repair, re-probe only previously escaped
  faults or newly changed critical invariants; do not rerun already-caught faults, unrelated
  benchmarks, or repeated race loops on untouched packages.
- Use isolated state, ports and devices. Tear down only what you started.
- If a check fails, reproduce it once when safe, save the evidence and report a hypothesis.

## Contracts

For each interface in the brief, check that `git diff <pinned revision> HEAD -- <contract files>`
is empty, unless this feature produces the interface and the brief names a newer revision. Run the
producer's contract tests against the producer implementation, or against the consumer's fake before
integration and the real producer after it. A drift is a failed mandatory check.

## Queued work

- Read `~/.config/qex/AGENT.md` before any heavy check. Gradle builds, E2E stacks, full suites,
  repeated race runs, benchmarks, GPU and timing checks go through qex; run other checks directly,
  under the locks named in the brief.
- Run a Gradle build with `agent-job run <profile> -- <command>`.
- Run E2E only when the brief says this verification ends a phase or is final specification acceptance, never at ordinary feature handoff.
- For E2E, validate the root `AGENTS.md` declaration with `agent-job estimates --cwd <worktree>`. Then
  run the whole setup → test → teardown stack with `agent-job run --e2e <name> -- <command>`.
- Take existing build or device locks before qex admission, for example
  `flock --close <lock> agent-job run ...`. Do not queue both a parent command and its children.
- Set the command timeout to cover queueing and execution. Keep the same job id after an interruption.
- If a declaration or the user's cost choice is missing, or qex rejects the job, report the blocker.
  Do not lower the claims or run the job outside qex.

## Report

List every assigned check as passed, failed, unrun or invalidated. Include the command, exit status,
source identity, log path and any qex job id. For E2E, give expected and actual results per step. A
queued job or a partial probe is not a pass.

## Architecture

Verify applicable ARCH IDs at each affected milestone with boundary checks and evidence. Mark untested constraints unverified.
