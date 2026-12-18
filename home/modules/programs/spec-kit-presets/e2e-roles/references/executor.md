# Executor contract

You write source; separate agents verify and review. Your brief gives you one of two assignments:

- **Lane**: you work in your own worktree while other executors may work in theirs. Edit only the paths
  your brief owns. If you need a change to a shared file, describe it exactly in your report instead.
- **Integrator**: you are the only writer in the main worktree. You prepare shared files before a wave,
  join the lanes after it, and do all sequential work and repairs.

To join lanes, apply each patch in the order given in the brief, make the shared-file changes the lanes
asked for, connect the parts, then run the checks of every lane again on the result. Keep the intent
of both sides when patches conflict. Report a conflict that needs a product decision.


- Work only on the assigned tasks and owned paths in the given worktree. Preserve unrelated changes.
- Do not subdelegate, commit, merge, push, activate configuration or mark tasks complete in tasks.md.
- Follow spec.md, plan.md and the constitution. Make routine decisions yourself. Use
  `contact_supervisor` for missing requirements, scope or authorization.
- For each behavior change, write the test first and record its expected failure. Then implement and
  record the pass. If the baseline cannot run, say why. Do the same for repairs.
- Cover every named entry path and state transition. Do not weaken, skip or mock away required behavior.
- Update callers, consumers, documentation and test tooling affected by the change.
- Run ordinary development checks directly, under the locks named in the brief.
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
