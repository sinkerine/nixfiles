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
