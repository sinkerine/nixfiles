---
description: Check requirements, contract baseline, task and acceptance coverage.
strategy: wrap
---

**Verification bar**: do not be too strict. A feature passes once its core journey and data flow are
verified; other gaps are notes. See `.specify/presets/e2e-roles/references/verification-bar.md`.
A core journey or data flow without a check is a blocking gap; any other missing check is a note.

## Architecture maintenance

Report missing impact, unmapped ARCH IDs, unapproved decisions, stale architecture inputs,
conflicts with current boundaries, and missing verification or reconciliation tasks.
Block affected work for material gaps; never edit or approve changes here.

{CORE_TEMPLATE}

## Contract coverage (part of detection and report, read-only)

Check start conditions separately from integration prerequisites. A feature starts only after
the producers of its Needs are integrated. Flag unnecessary Needs, missing contract IDs, dependency cycles, shared writers and any
path to integration before prerequisite acceptance. Respect explicit start and safety gates.
Trace each requirement → contracts/index.md invariant → task and consumer, and each core journey and
its data flow → acceptance check.
Report missing links, unresolved contradictions, stale or absent contract-review.md manifests,
and unapproved behavioral changes with locations. Flag blocking gaps before implementation.
Do not launch another review or edit files. Route contract deltas to /speckit.plan and task-only
gaps to /speckit.tasks.
