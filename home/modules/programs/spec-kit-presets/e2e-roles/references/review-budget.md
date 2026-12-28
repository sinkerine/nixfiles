# Review budget

Applies to every read-only reviewer launch: contract, design, feature, focused and integration
reviews. The budget stops runaways; it must not decide when a normal review ends.

- Spend the budget on the core journey and data flow first (`verification-bar.md`); unread optional
  variants do not make a review incomplete.
- Pass `toolBudget` on every launch and resume. It replaces the agent's configured default, which
  may be sized for quick checks. Put it inside `options` for a direct `subagent` call, or on the
  `runs.run` item in a workflow.
- Count the files the reviewer must read: changed files, contracts and evidence, plus known callers.
  `soft = 30 + files`, `hard = 1.5 x soft`, rounded up. The 30 covers searches and callers.
  Example: 20 files give `{ soft: 50, hard: 75 }`.
- Over 90 files, split the review by module or boundary, each part with its own budget, plus one
  part for the seams between them. All parts together are one review round.
- Each review slice has its own budget and its own two rounds. At most three slices per feature,
  plus the final review.
- Omit `block`, so only reading and searching stop at the hard limit.
- State the budget and file count in the brief. Ask for the riskiest areas first and a list of
  anything not examined.
- A review that stops on its budget or timeout with assigned scope unread is INCOMPLETE, never a
  pass. Keep its findings and resume the same run on the unread scope with a new budget. This
  continues the same round. If it is incomplete again, split the rest or escalate.
- Set `timeoutMs` when the review may need longer than the default run limit.
- These numbers are starting values. Record calls used in the status file and adjust from them.
- Do not set a hard tool budget on executors, the E2E verifier or other agents that change files or run checks.
