# Running checks

Applies to every agent that runs checks: executors and the E2E verifier.

**Verification bar**: read `verification-bar.md`, next to this file. Do not be too strict: gates are the build,
the core journey and data flow tests, and the checks the project declares mandatory.

## Order

Run the brief's cheap format, compile, boundary and inventory checks first. Fix (executor) or report
(E2E verifier) failures before broad suites, repeated race runs or benchmarks. Rerun a failed gate alone
first. Repeats cover only new or changed tests with concurrency risk.

## Evidence

- For each evidence command use
  `python3 <absolute evidence.py> <run-dir>/evidence/<assignment> <source-id> <check-id> -- <command> [args...]`
  with an explicit Bash timeout. Wrap the entire locked invocation, not individual queue stages.
- The source ID of a gate run is the git tree hash of the frozen candidate, untracked files included:
  `(export GIT_INDEX_FILE="$(mktemp -u)"; git read-tree HEAD && git add -A && git write-tree; rm -f "$GIT_INDEX_FILE")`.
  On a clean checkout it equals `git rev-parse HEAD^{tree}`. Compute it before and after the gate
  run; if it changed, the run is invalid. Never edit while gates run.
- Development runs before the freeze may use any new snapshot ID; they are diagnostic only.
- The printed attempt directory contains start.json, output.log and (only on completion) result.json.
  Never reuse, edit or delete it. Keep credentials out of argv and logs.
- Report every attempt including failures. No result.json means incomplete. A later pass does not
  erase a failure: explain its cause.

## Gate audit

The lead writes the gate list as JSON (format in audit_gates.py) with the exact argv of each check
and, in `tests`, the required tests from the executor's test map. Choose argv that select the required tests;
keep optional suites out of the list, because any failure or skip in a listed check fails the audit. After the gate run:
`python3 <absolute audit_gates.py> <gate list> <run-dir>/evidence/<assignment>`. It checks source,
cwd, argv, exit code, skipped, cached or unrun tests, and required tests that did not pass. Exit 0
means every gate is proven. Run `go test` gates with `-v -count=1`. For other test runners check in
output.log that the tests ran.

## Heavy checks

- Full suites, repeated race runs, benchmarks, GPU, timing, Gradle and E2E go through qex. Read
  `~/.config/qex/AGENT.md` first, then run `agent-job run <profile> -- <command>` synchronously. Run
  other checks directly, under the locks named in the brief.
- Take existing build or device locks before qex admission, for example
  `flock --close <lock> agent-job run ...`. Do not queue both a parent command and its children.
- Set the command timeout to cover queueing and execution. Keep the same job id after an interruption.
- If a declaration or the user's cost choice is missing, or qex rejects the job, report the blocker.
  Do not lower the claims or run the job outside qex.
