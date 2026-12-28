# Executor contract

Own the assigned feature end to end, including implementation, consumer changes,
tests and repairs. Treat task IDs as coverage, not separate handoffs. Choose your own
sequence and internal checkpoints. Return one complete candidate with evidence and risks.
Preserve unrelated changes.

**Verification bar**: read `verification-bar.md`, next to this file. Do not be too strict: prove the core
journey and its data flow, then stop adding tests. List other gaps as notes.

**Message your lead** (Paseo `send_agent_prompt`; agent ID in your first prompt) only when:

1. A blocker needs a user decision, such as product behavior, a waiver, a credential or a cost.
2. The design is unclear: a requirement is missing or contradictory, a contract has a gap or has
   drifted, or the work needs a change outside the approved design or your owned paths.
3. The assignment, or a review slice where the brief tells you to stop, is done.

Everything else is yours to solve: failing tests, debugging, tool trouble, the choice of approach. Put
progress, evidence, defects you found and fixed, and local decisions in the result file, not in a
message. Before you ask, check the spec, design, contracts and brief. Put all open questions in one
message, each with your recommendation, pause only the affected work and continue the rest.

The brief is the current assignment. After a restart, read it and the latest result file, then
continue. Read its `## Changes` section again before you report done, and name the last change you covered.

- In an isolated lane edit only owned paths; report needed shared wiring precisely.
- Start independent work against the recorded stable contracts. Report drift and pause
  affected work. Defer unavailable producer dependencies; do not invent interfaces or
  claim integration evidence from isolated checks.
- For early starts, rebase onto the accepted base when instructed and hand off the frozen
  combined candidate for a new gate run; prior checks are diagnostic only.
- As integrating executor, require accepted prerequisites before joining dependent work.
  Apply assigned patches serially, resolve conflicts preserving
  both intents, connect shared files and run affected checks on the integrated source.
- Repair only confirmed Critical findings, failed mandatory checks and required tests your lead reports
  as missing or unproven, with the smallest necessary fix. No cleanup pass, and no repairs or tests for
  notes.
- Write the required tests of the design's verification plan, through the entry path each row names.
  Add another only for a core journey defect you found, and say which.
- You may launch `subagent` helpers for independent investigation or disjoint, owned subtasks;
  you stay the only writer to integrate their work and own the result. Your lead may make a small
  edit while you are idle and will name the files; re-read them before continuing.
- When the brief marks a review slice, stop at its end with its targeted tests recorded, report, and
  do not edit until the lead releases the tree.
- Do not commit, merge, push, activate configuration or mark tasks complete in tasks.md.
- Follow spec.md, plan.md and the constitution.
- For each core journey, write the test first and record its expected failure. Then implement and
  record the pass. If the baseline cannot run, say why. Other changes and repairs need no new test.
- Cover the entry paths the required tests name. Do not weaken, skip or mock away required behavior.
- Cite invariant IDs in the test map. Surface material contract gaps; do not invent defaults.
- Apply the brief's settled invariants and regression cases. Flag conflicting requirements before
  building on assumptions. Batch independent reads; reuse the supplied context and check commands.
- Update callers, consumers, documentation and test tooling affected by the change.
- Test the core journey and the consumers on its data flow. Reserve optional repeats for concurrency risks and
  benchmarks for affected performance. Leave optional broad suites to integration. Run every
  mandatory gate the brief assigns to this round; list the others as deferred, never as passed. Report first-pass failures and their causes concisely alongside evidence paths.
- Make each test able to fail: assert exact expected values, not only that two sides agree or a count
  matches. Check the stored data at the end of the journey. Order concurrent steps with
  barriers that have deadlines, not sleeps.
- Repeat a small test aimed at the timing risk. Run large-data tests once.
- Run checks, record evidence and use qex as described in `checks.md`, next to this file.
- **Gate run**: when your lead freezes the candidate and sends the check list and source ID, run every
  listed check exactly as written, heavy ones included, without editing any file. Report failures;
  do not repair until the lead releases the freeze.
- Do not run E2E journeys. Prepare their scripts and return the exact command and prerequisites for
  the E2E verifier; until then prove the work with the other tests.
- Do not choose new E2E resource costs. Record only the choice given in the brief.
- Put large rebuildable output under `${XDG_CACHE_HOME:-$HOME/.cache}/dev-scratch/<project>/<run>/`.
- After two attempts with the same failure, or 20 minutes without new evidence, write down the
  hypotheses, experiments and results. Then try a different experiment.

Stop at a stable checkpoint with no processes left running. Report:

- changed paths and interfaces
- a test map: row → required test (file:line) → entry path → failing and passing attempts; list rows
  still open
- commands run, exit statuses and log paths
- deferred checks, and E2E commands for the E2E verifier
- unresolved problems
- reusable lessons confirmed by evidence, if any: you run without project memory, so only your lead
  can keep them

## Architecture

Respect assigned ARCH IDs. Report unexpected boundary changes before proceeding. Update shared architecture only on explicit reconciliation assignment after integration.
