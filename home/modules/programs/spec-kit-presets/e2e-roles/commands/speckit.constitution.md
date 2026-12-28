---
description: Create or update the project constitution, including the role and evidence principles.
strategy: wrap
---

**Verification bar**: do not be too strict. A feature passes once its core journey and data flow are
verified; other gaps are notes. See `.specify/presets/e2e-roles/references/verification-bar.md`.

## Architecture maintenance

Include a project architecture maintenance rule: keep docs/architecture/ current with accepted
changes, assess feature impact, enforce stable ARCH IDs, review cross-boundary changes and
obtain explicit approval for new system decisions. Never resolve violations by rewriting policy.

{CORE_TEMPLATE}

## Role and Evidence Principles

Include the principles below in the constitution, numbered to fit its existing ones. Keep their
MUST statements intact. If the project already has an equivalent principle, merge them instead of
duplicating it. If the user asks to change or drop one, follow the user and note it in the Sync
Impact Report. When updating a constitution that holds an older, stricter version of these principles,
replace that wording and note it there.

### Independent Review and Verification (NON-NEGOTIABLE)

- Every completed feature MUST pass review by a fresh-context agent that did not write the change.
- Every mandatory check of a feature (build, core journey, data flow and the checks the project declares
  mandatory) MUST pass on its frozen candidate before integration, with
  recorded evidence checked by an agent that did not write the change.
- Every phase and the final result MUST pass verification on integrated source, run by a
  fresh-context agent that wrote none of it.
- Source and HEAD MUST stay frozen during a review, gate run or verification.

### Evidence-Gated Acceptance

- Verification MUST NOT be stricter than needed: a feature passes once its core journey and data flow
  are verified. Gaps in edge cases, variants and other criteria are notes and do not block.
- Every core journey and its data flow MUST map to a test or check in tasks.md.
- A changed core journey MUST have a test that fails before the change and passes after it.
- Each scope has at most two review rounds: initial review and, only after repair, one focused
  re-review. Only confirmed Critical findings trigger review repairs or block acceptance on review
  grounds; record Important and Minor findings as notes. If Critical findings remain after round
  two, stop and escalate to the owner. Core journey and data flow evidence still applies.

### Human Approval

- Implementation MUST NOT start before a human approves the spec, plan and tasks.
- New E2E resource costs MUST be approved by a human before execution.

Workflow mechanics (roles, models, workspaces, scheduling, dependencies) live in the e2e-roles
commands and references, not in the constitution.
