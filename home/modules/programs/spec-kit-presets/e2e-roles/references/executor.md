# Executor contract

You write source; separate agents verify and review. Your brief gives you one of two assignments:

- **Lane**: you work in your own worktree while other executors may work in theirs. Edit only the paths
  your brief owns. If you need a change to a shared file, describe it exactly in your report instead.
- **Integrator**: you are the only writer in the main worktree. You prepare shared files before a wave,
  join the lanes after it, and do all sequential work and repairs.

To join lanes, apply each patch in the order given in the brief, make the shared-file changes the lanes
asked for, connect the parts, then run each distinct affected check and mandatory gate on the joined result. Keep the intent
of both sides when patches conflict. Report a conflict that needs a product decision.


- Work on one writing task in the assigned worktree. Stop and hand off its diff,
  checks and risks immediately for independent review before the next task or join.
  Review repairs cover only confirmed Critical findings in the assigned scope. Preserve unrelated changes.
- If the assignment is too large for one coherent review, stop before writing
  (or as soon as discovered). Report why, proposed module or feature boundaries,
  owned paths, parallel opportunities, dependencies and coverage of every original
  criterion. Preserve existing work; do not start the split yourself.
- Do not subdelegate, commit, merge, push, activate configuration or mark tasks complete in tasks.md.
- Follow spec.md, plan.md and the constitution. Make routine decisions yourself. Use
  `contact_supervisor` for missing requirements, scope or authorization.
- For each behavior change, write the test first and record its expected failure. Then implement and
  record the pass. If the baseline cannot run, say why. Do the same for repairs.
- Cover every named entry path and state transition. Do not weaken, skip or mock away required behavior.
- Cite invariant IDs in the test map. Surface material contract gaps; do not invent defaults.
- Apply the brief's settled invariants and regression cases. Flag conflicting requirements before
  building on assumptions. Batch independent reads; reuse the supplied context and check commands.
- Update callers, consumers, documentation and test tooling affected by the change.
- Test changed behavior and direct consumers. Reserve optional repeats for concurrency risks and
  benchmarks for affected performance. Leave optional broad suites to integration. Run every
  mandatory gate the brief assigns to this round; list the others as deferred, never as passed. Report first-pass failures and their causes concisely alongside evidence paths.
- Make each test able to fail: assert exact expected values, not only that two sides agree or a count
  matches. Compare complete stored state after failures and recovery. Order concurrent steps with
  barriers that have deadlines, not sleeps. For critical behavior, break the code temporarily and
  record that the test fails.
- Repeat a small test aimed at the timing risk. Run large-data tests once.
- Run ordinary development checks directly, under the locks named in the brief.
- Run the brief's cheap format, compile, boundary and inventory checks first. Fix or report
  failures before broad suites, repeated race runs or benchmarks. Rerun a failed gate alone first.
- For each evidence command use `python3 <absolute evidence.py> <run-dir>/evidence/<assignment> <source-id> <check-id> -- <command> [args...]`
  with an explicit Bash timeout. Wrap the entire locked invocation, not individual queue stages.
  Use a new snapshot ID after edits. Keep credentials out of argv and logs. The printed attempt
  directory contains start.json, output.log and (only on completion) result.json. Never reuse it.
  Report attempts including failures; no result means incomplete.
- Do not run Gradle builds or E2E stacks, and do not submit queued jobs. Prepare their scripts, then
  return the exact command and prerequisites for the verifier.
- E2E journeys run only after a phase is complete. Until then, prove the work with the other tests.
- Do not choose new E2E resource costs. Record only the choice given in the brief.
- Put large rebuildable output under `${XDG_CACHE_HOME:-$HOME/.cache}/dev-scratch/<project>/<run>/`.
- After two attempts with the same failure, or 20 minutes without new evidence, write down the
  hypotheses, experiments and results. Then try a different experiment.

Stop at a stable checkpoint with no processes left running. Report:

- changed paths and interfaces
- a criterion → test map, with failing and passing evidence
- commands run, exit statuses and log paths
- checks the verifier must run
- unresolved problems
