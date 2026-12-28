# Orchestration backlog

Inefficiencies in Spec Kit `e2e-roles` orchestration, across projects. Written by the daily audit; format
and rules in `.agents/skills/orchestration-audit/SKILL.md`. Nothing here is applied without approval.

## The whole run stays stopped after a quota reset when the orchestrator's own model was out

- Status: open
- Scope: preset
- Evidence: 2026-12-26, yeuta 001-raw-photo-editor implementation, preset 2.1.2 to 2.2.0: orchestrator and
  leads shared one Gemini quota and stopped together twice. Stop 03:06, reset about 04:58, resumed 06:09 by
  the owner (71 min lost after the reset). Stop 07:26, reset about 13:58, resumed 14:46 by the owner (48 min
  lost). The quota itself cost about 500 min more. F05, whose lead was on another model, resumed itself at
  08:22 and 10:55. F08, F10 and F12 were also paused by the owner's scope from 06:09, so their longer waits do
  not count here. Path: `<yeuta git dir>/speckit/001-raw-photo-editor/status.md`, 06:09 and 14:47 entries;
  orchestrator session `2026-12-26T07-07-45-554Z_01a2b12d-4c11-72e7-8d88-8d8cf88f7028.jsonl`.
- Proposal: while any feature is unfinished, keep one recurring Paseo heartbeat on the orchestrator tab, so a
  beat after the reset restarts it and it resumes the leads. Preset 2.7.0 covers only executor and reviewer
  quotas (`references/feature-lead.md`), where the lead is still able to set a wakeup.
- Expected gain, risk and how to check it worked: about 2 h in this window. Risk: idle beats cost tokens, and a
  beat must respect an owner pause. Check: time from reset to first orchestrator turn stays under one interval.

## Missing test coverage is found only after the candidate was reviewed

- Status: open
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
- Proposal: none yet. Preset 2.6.0 and later already require a test map before the first freeze; see whether it is enough.
- Expected gain, risk and how to check it worked: avoids a second freeze and review per feature. Check: features
  first frozen under 2.6.0 or later have no unmatched test names or empty rows in their first review.

## Contract revisions are published without the project's full check, so the first feature to integrate repairs them

- Status: open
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

- Status: open
- Scope: preset
- Evidence: 2026-12-26 to 2026-12-27, sachi, yeuta 001-raw-photo-editor implementation, preset 2.7.0 to 2.9.0.
  F05: slices 1 and 2 were reviewed at 00:08 to 00:23 and repairs re-reviewed by 02:44; the first full test run
  (03:59, 18 min, run by the lead) had 33 failures in 2 packages, by first reading about 10 possible product bugs
  and at least 12 outdated tests. F05 is first in the integration order, and its first complete `just check` was
  still open at 09:00. F12: the first `just check` on its frozen tree (20:13) stopped at lint, and the full test
  run at 21:01 failed in 2 packages; the first green one was at 02:37. Repair time was not separable from other
  work. Path: status.md 03:33 and 05:03 entries, `evidence/F05/attempt-psm17pnv`, `evidence/F12/attempt-z9ecbcm3`,
  `evidence/F12/attempt-r56fxq1l`, `evidence/F12/attempt-4n1v16ku`.
- Proposal: before a feature's first slice freeze, run the project's full check once as a diagnostic, and give
  the reviewer the list of failures with their causes. `references/executor.md` now tells executors to leave
  optional broad suites to integration.
- Expected gain, risk and how to check it worked: failures surface while the slice is still being written. Risk:
  about 20 min of heavy checks per feature. Check: the first check of a final candidate shows no unlisted failure.

## Benchmarks prepare their data in a way the product never does, so their passes are not valid

- Status: open
- Scope: preset
- Evidence: 2026-12-27, sachi, yeuta 001-raw-photo-editor implementation, preset 2.9.0: F12's desktop SC-002 and
  SC-013 benchmarks ran `ANALYZE`, which the application never runs. That hid lookups that read every shared
  entry (200 lookups: 3.7 s without statistics, 1 ms with them) and blocked the desktop about 8 s on a small sync.
  F05 found it in its own benchmarks and spent about 65 min on diagnosis (04:18 to 05:24). All earlier F12
  numbers are void, including 46 min of runs at 20:13 to 21:01, and five other features must check their lookups
  when they join. Path: status.md 05:03 and 05:23 entries, `features/F12/known-defects-c3760b5.md` D9,
  `evidence/F12/attempt-2utx0fr5`, `evidence/F12/attempt-f53ogx3h`.
- Proposal: in `references/reviewer.md`, for each performance row, compare the benchmark's setup with what the
  product does. Any setup step the product does not perform makes the row unproven unless the design allows it.
- Expected gain, risk and how to check it worked: about 2 h here, plus the later joins. Risk: a few minutes per
  benchmark review. Check: no accepted benchmark number is withdrawn because of its setup.

## Parallel features drain a shared quota and stop the feature that the others wait for

- Status: open
- Scope: preset
- Evidence: 2026-12-27, sachi, yeuta 001-raw-photo-editor implementation, preset 2.9.0 to 2.11.0: all executors
  used one Astra quota. After the 06:24 reset it lasted until 08:16, with F05, F07 and F08 running, and F10 from
  08:14. F05, which F12 and then all others wait for, stopped in the middle of a repair until 11:24 (188 min, 44
  of them before this audit ended). F08 became a candidate in that time but cannot integrate before F12-R1. The
  owner had asked for three running features at 07:21; the orchestrator's earlier order was F05 first. Path:
  status.md 03:59, 07:21, 08:14, 08:16 and 08:20 entries.
- Proposal: in the launch gate, when running executors share one quota, let the feature first in the integration
  order use it alone while it is unfinished; start others only on a different quota or when that feature is blocked.
- Expected gain, risk and how to check it worked: up to one quota wait per window on the critical path. Risk:
  less parallel work, and quota left unused if the first feature is slow. The owner must weigh this against
  three running features. Check: the first feature in the order never waits on a quota that a later one used.
