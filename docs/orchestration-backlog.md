# Orchestration backlog

Inefficiencies in Spec Kit `e2e-roles` orchestration, across projects. Written by the daily audit; format
and rules in `.agents/skills/orchestration-audit/SKILL.md`. Nothing here is applied without approval.

## The whole run stays stopped after a quota reset when the orchestrator's own model was out

- Status: applied in 2.15.0
- Scope: preset
- Evidence: 2026-12-26, yeuta 001-raw-photo-editor implementation, preset 2.1.2 to 2.2.0: orchestrator and
  leads shared one Gemini quota and stopped together twice. Stop 03:06, reset about 04:58, resumed 06:09 by
  the owner (71 min lost after the reset). Stop 07:26, reset about 13:58, resumed 14:46 by the owner (48 min
  lost). The quota itself cost about 500 min more. F05, whose lead was on another model, resumed itself at
  08:22 and 10:55. F08, F10 and F12 were also paused by the owner's scope from 06:09, so their longer waits do
  not count here. Path: `<yeuta git dir>/speckit/001-raw-photo-editor/status.md`, 06:09 and 14:47 entries;
  orchestrator session `2026-12-26T07-07-45-554Z_01a2b12d-4c11-72e7-8d88-8d8cf88f7028.jsonl`.
- Proposal: run a per-session external deterministic watchdog (`e2e-watchdog` /
  `references/watchdog.py`, transient `systemd-run --user` timer) on the orchestrator session so
  a quota reset wakes it with zero LLM tokens or prompt-cache burn while healthy, with 5-layer
  cleanup (stable installed path, explicit stop, self-stop on missing/archived/integrated/deleted
  run dir, TTL/stale cap, and runtime-only units).
- Expected gain, risk and how to check it worked: about 2 h in this window. Risk: idle beats cost tokens, and a
  beat must respect an owner pause. Check: time from reset to first orchestrator turn stays under one interval.

## Missing test coverage is found only after the candidate was reviewed

- Status: applied in 2.15.0
- Scope: preset
- Evidence: 2026-12-26, yeuta 001-raw-photo-editor implementation, preset 2.2.1 to 2.3.0: test names and rows
  were compared with the design only after 2-3 review rounds. F06: 13 test prefixes matched no test, 15 rows
  uncovered. F09: 37 of 40 rows not fully covered after review round 3 said OK. F07: the race gate never ran
  the file-lock tests. F09 then spent 17:28 to 20:02 (154 min) on test batches a to c2 before its slice
  freeze; these found real defects in batches c1 and c2. Path: status.md 17:21 to 17:28 entries,
  `features/F09/coverage-check.md`, `features/F06/coverage-map.md`, `features/F07/coverage-map.md`.
- Evidence: 2026-12-26, sachi, yeuta 001-raw-photo-editor implementation, F08, first frozen 20:57 under preset
  2.6.0 (same phase, so not `ready`): review round 1, reported 21:16, had 0 missing rows but 6 unproven ones, for
  example a lens test that measured private helpers instead of the required `develop.Render`. The test map now
  catches absent tests, not tests that prove too little. The same round had 9 Criticals, so no separate cost is
  known. Path: `features/F08/status.md` lines 69 and 78, `features/F08/reviewer-1-A.md`.
- Proposal: preset 2.6.0+ requires a test map before the first freeze; 2.15.0 explicitly clarifies in
  `references/reviewer.md` that testing private helpers instead of the required production entrypoint is `unproven`.
- Expected gain, risk and how to check it worked: avoids a second freeze and review per feature. Check: features
  first frozen under 2.6.0 or later have no unmatched test names or empty rows in their first review.

## Contract revisions are published without the project's full check, so the first feature to integrate repairs them

- Status: applied in 2.15.0
- Scope: preset
- Evidence: 2026-12-26, yeuta 001-raw-photo-editor implementation, preset 2.1.2: contract revision r2 (55024f3)
  was published after build, vet and unit tests. F04's post-merge check at 06:42 found 3 failures from it: a
  forbidden import, an outdated tool schema and 12 uncovered request arguments, one of which let an update
  ignore a filter and change extra photos. F04 needed a repair and a review (27 min, to 07:09) and another
  full check. All 7 other features had already built on r2. Path: status.md 06:42 and 07:09 entries,
  `features/F04/verifier-3.md`.
- Proposal: before publishing a contract revision that contains code, run the project's full check on it.
  Only the contract tests that wait for a producer may fail, each listed by name.
- Expected gain, risk and how to check it worked: about 45 min on the integration path. Risk: one full check
  (about 20 min here) per code-bearing revision. Check: no post-merge failure traces back to a contract commit.

## The first full project check of a feature runs only after its slices were reviewed

- Status: applied in 2.15.0
- Scope: preset
- Evidence: 2026-12-26 to 2026-12-27, sachi, yeuta 001-raw-photo-editor implementation, preset 2.7.0 to 2.9.0.
  F05: slices 1 and 2 were reviewed at 00:08 to 00:23 and repairs re-reviewed by 02:44; the first full test run
  (03:59, 18 min, run by the lead) had 33 failures in 2 packages, by first reading about 10 possible product bugs
  and at least 12 outdated tests. F05 is first in the integration order, and its first complete `just check` was
  still open at 09:00. F12: the first `just check` on its frozen tree (20:13) stopped at lint, and the full test
  run at 21:01 failed in 2 packages; the first green one was at 02:37. Repair time was not separable from other
  work. Path: status.md 03:33 and 05:03 entries, `evidence/F05/attempt-psm17pnv`, `evidence/F12/attempt-z9ecbcm3`,
  `evidence/F12/attempt-r56fxq1l`, `evidence/F12/attempt-4n1v16ku`.
- Evidence: 2026-12-28, sachi, yeuta 001-raw-photo-editor implementation, before 2.15.0 was installed, so not a
  regression: F07's join review said OK at 09:54 under preset 2.13.0; the full check, reported at 10:22, failed 11
  tests, among them four direct writes outside the catalog transaction. F10 (2.14.1) was in join review round 3 when
  the lead's early check at 23:26 found 14 lint issues and two red boundary tests. Repairs were combined with other
  work, so no separate cost. Path: `features/F07/status.md` 10:22 entry, `features/F10/status.md` 23:26 entry.
- Proposal: run cheap repo-wide build and lint before every slice freeze, and run the full unit test
  suite before launching the final reviewer (instead of in parallel with final review) so review never
  runs on a broken tree.
- Expected gain, risk and how to check it worked: failures surface while the slice is still being written. Risk:
  about 20 min of heavy checks per feature. Check: the first check of a final candidate shows no unlisted failure.

## Benchmarks prepare their data in a way the product never does, so their passes are not valid

- Status: applied in 2.15.0
- Scope: preset
- Evidence: 2026-12-27, sachi, yeuta 001-raw-photo-editor implementation, preset 2.9.0: F12's desktop SC-002 and
  SC-013 benchmarks ran `ANALYZE`, which the application never runs. That hid lookups that read every shared
  entry (200 lookups: 3.7 s without statistics, 1 ms with them) and blocked the desktop about 8 s on a small sync.
  F05 found it in its own benchmarks and spent about 65 min on diagnosis (04:18 to 05:24). All earlier F12
  numbers are void, including 46 min of runs at 20:13 to 21:01, and five other features must check their lookups
  when they join. Path: status.md 05:03 and 05:23 entries, `features/F12/known-defects-c3760b5.md` D9,
  `evidence/F12/attempt-2utx0fr5`, `evidence/F12/attempt-f53ogx3h`.
- Evidence: 2026-12-28, sachi, yeuta 001-raw-photo-editor implementation, preset 2.13.0, before 2.15.0 was
  installed: F06-R3-0 measured with a test setup that compared the whole search table at every commit. Two runs
  (19:18 and 19:51, 91 min) gave private times that were withdrawn at 21:01; a 19 min run replaced them. These
  numbers were for a design decision, not a performance row, so the applied reviewer rule would not cover them.
  Path: status.md 21:01 entry, `features/F06/execute-r3-0-result.md`, `evidence/F06-r3-0/attempt-2du15em_`.
- Proposal: in `references/reviewer.md`, for each performance row, compare the benchmark's setup with what the
  product does. Any setup step the product does not perform makes the row unproven unless the design allows it.
- Expected gain, risk and how to check it worked: about 2 h here, plus the later joins. Risk: a few minutes per
  benchmark review. Check: no accepted benchmark number is withdrawn because of its setup.

## Parallel features drain a shared quota and stop the feature that the others wait for

- Status: rejected: owner prefers not to special-case shared executor quota scheduling
- Scope: preset
- Evidence: 2026-12-27, sachi, yeuta 001-raw-photo-editor implementation, preset 2.9.0 to 2.11.0: all executors
  used one Astra quota. After the 06:24 reset it lasted until 08:16, with F05, F07 and F08 running, and F10 from
  08:14. F05, which F12 and then all others wait for, stopped in the middle of a repair until 11:24 (188 min, 44
  of them before this audit ended). F08 became a candidate in that time but cannot integrate before F12-R1. The
  owner had asked for three running features at 07:21; the orchestrator's earlier order was F05 first. Path:
  status.md 03:59, 07:21, 08:14, 08:16 and 08:20 entries.
- Evidence: 2026-12-27 to 2026-12-28, sachi, yeuta 001-raw-photo-editor implementation, preset 2.13.0 (same
  phase, so not `ready`): two more windows. F07 and F10 emptied Astra at 18:27, so F06's join, ready at 20:04,
  started at 21:28 (84 min). F10, last in the order, then ran beside F06 and F08 and wrote about twice F06's
  output until the quota ended at 23:02. F06 needed a blocking repair at 23:58 and got it at 02:28 (150 min, partly
  covered by a running `just check`). At 23:58 the orchestrator ordered F06 alone first; F06 was integrated at
  03:51. Path: status.md 23:58 entry, `features/F06/status.md` lines 281 to 303, `features/F10/status.md` lines
  123 to 149.
- Proposal: in the launch gate, when running executors share one quota, let the feature first in the integration
  order use it alone while it is unfinished; start others only on a different quota or when that feature is blocked.
- Expected gain, risk and how to check it worked: up to one quota wait per window on the critical path. Risk:
  less parallel work, and quota left unused if the first feature is slow. The owner must weigh this against
  three running features. Check: the first feature in the order never waits on a quota that a later one used.

## A lead that waits in `ask_user` cannot receive its executor's report

- Status: applied in 2.15.0
- Scope: preset
- Evidence: 2026-12-27, sachi, yeuta 001-raw-photo-editor implementation, preset 2.11.0: F10's lead asked the
  owner two questions about one model at 11:28 and stayed inside the tool call until 17:22. Its executor finished
  at 12:19; that report and two executor messages reached the lead only at 17:22, and the executor restarted at
  17:24 (305 min idle while F10 held a running slot). Part of the next work did not depend on the answer, for
  example the test file access repairs made at 17:28. F10 is late in the integration order, so the delay to the
  whole run is not known. Path: `features/F10/status.md`, `features/F10/execute-5-result.md`, lead session
  `2026-12-26T07-20-26-282Z_01a2b138-e7a9-73d5-96b0-868a76701274.jsonl` 11:28 to 17:24.
- Proposal: `references/feature-lead.md` says to continue all work the answer does not affect, but the open call
  prevents it. Before a lead calls `ask_user`, its executor brief must hold all work that does not need the answer,
  and the call gets a timeout (for example 30 min). After a timeout the lead handles waiting messages, keeps
  `decision` set in state.json and asks again when it is next idle.
- Expected gain, risk and how to check it worked: up to 5 h of one executor here. Risk: the question disappears
  from the owner's view between two calls. Check: no executor report waits over 30 min behind an open question.

## Code without a caller in the product passes review, and the defect appears at a later join

- Status: applied in 2.15.0
- Scope: preset
- Evidence: 2026-12-27 to 2026-12-28, sachi, yeuta 001-raw-photo-editor implementation, preset 2.13.0. F06 was a
  reviewed candidate, but its stack conflict resolver had no production caller: Keep and Discard did not work, and
  Discard left the stack stuck. The join review found it at 23:58; repair, second review and gates ran from 02:28
  to 03:51 (83 min, after the quota wait counted above). F12 was integrated with `ReverseManaged`, which only F07
  will call; its undo of a managed move never ended for a photo with aliases and history. F07 found it at 04:39 and
  repairs it in its own join (cost not separable). Path: `features/F06/reviewer-join-1.md`, status.md 04:39 entry,
  `features/F07/execute-18-result.md`.
- Proposal: in `references/reviewer.md`, list each new function or branch that only tests call. The feature either
  connects it and tests it through the entry path, or names the later feature that will, with one test on realistic
  stored data (history, links, restart).
- Expected gain, risk and how to check it worked: about 80 min here on the integration path. Risk: a few minutes
  per review. Check: no join review finds a resolver or hook of a reviewed candidate without a caller.

## State that depends on the order of events is reviewed case by case, so each round finds another order

- Status: open
- Scope: preset
- Evidence: 2026-12-28 to 2026-12-29, sachi, yeuta 001-raw-photo-editor implementation, preset 2.13.0 to 2.14.1.
  F05's save queue was already integrated. F05-R1 and R2 repaired single orders of edit, conflict, Keep and Discard;
  reviews rejected three of these repairs, and one repair added a new silent overwrite. A test that generates event
  orders then reproduced all eight known findings on the old code (184 and 52 of 556 orders failed), and the queue
  was rebuilt against it: 10:05 to 13:48 (223 min, about 19 of them quota). F10's join had the same pattern with
  held edits, reverts and restarts: four review rounds blocked, first at 22:03, and the fifth passed at 03:40 (337
  min, 123 of them quota), on the integration path. Path: `features/F05/status.md` 10:05 to 13:47 entries,
  `features/F05/r2-design.md`, `features/F10/reviewer-join-1-S.md` to `reviewer-join-5.md`.
- Proposal: none yet for the preset text. Direction: when a feature queues, retries, merges or undoes writes, its
  design lists the events and the rules that must always hold, and a seeded test that generates event orders passes
  before the first freeze. After one review finds a wrong order, extend that test before repairing the single case.
- Expected gain, risk and how to check it worked: part of about 200 min each in F05 and F10. Risk: up to an hour to
  write the test, and a weak model of the events gives false confidence. Check: no second review round of such a
  feature reports a new order of known events.

## Code that can destroy user data gets its complete review only after the feature passed its normal reviews

- Status: open
- Scope: preset
- Evidence: 2026-12-28, sachi, yeuta 001-raw-photo-editor implementation, preset 2.13.0: F07's join review said OK
  with 0 Criticals at 09:54 and listed unread parts, among them deletion code. The orchestrator then ordered one
  review of every place that unlinks, renames or overwrites a file. At 10:03 it found five blocking defects; one
  could delete the last copy of a folder's photos. Repair and difference review took until 12:47 (164 min, about 16
  of them quota). The full check also failed at 10:22, so part of this time was needed anyway. None of it was
  integrated. Path: status.md 09:56 and 10:04 entries, `features/F07/reviewer-join.md` "Not read",
  `features/F07/reviewer-deletion-brief.md`, `features/F07/reviewer-deletion.md`.
- Proposal: none yet for the preset text. Direction: if a feature can delete, move or overwrite user data, its first
  review of that code lists every such place with the proof that it is safe, including rollback, cancel and recovery.
  A review that leaves one of these places unread is INCOMPLETE.
- Expected gain, risk and how to check it worked: up to about 150 min here, and no data loss if nobody asks for the
  extra review. Risk: one more focused review for these features. Check: no destructive place is first read after
  the feature became a candidate.
