---
description: Create or update the project constitution, including the role and evidence principles.
strategy: wrap
---

## Architecture maintenance

Include a project architecture maintenance rule: keep docs/architecture/ current with accepted
changes, assess feature impact, enforce stable ARCH IDs, review cross-boundary changes and
obtain explicit approval for new system decisions. Never resolve violations by rewriting policy.

{CORE_TEMPLATE}

## Role and Evidence Principles

Include the principles below in the constitution, numbered to fit its existing ones. Keep their
MUST statements intact. If the project already has an equivalent principle, merge them instead of
duplicating it. If the user asks to change or drop one, follow the user and note it in the Sync
Impact Report.

### Independent Review and Verification (NON-NEGOTIABLE)

- Review and verification MUST use separate fresh-context agents that did not write the change.
- Source and HEAD MUST stay frozen while a verifier or reviewer reads them.
- Acceptance requires verification on integrated source.

### Evidence-Gated Acceptance

- Every acceptance criterion MUST map to a test or check in tasks.md.
- Behavior changes MUST have a test that fails before the change and passes after it.
- Each scope has at most two review rounds: initial review and, only after repair, one focused
  re-review. Only confirmed Critical findings trigger review repairs or block acceptance on review
  grounds; record Important and Minor findings as notes. If Critical findings remain after round
  two, stop and escalate to the owner. Mandatory evidence still applies.

### Human Approval

- Implementation MUST NOT start before a human approves the spec, plan and tasks.
- New E2E resource costs MUST be approved by a human before execution.

Workflow mechanics (roles, models, workspaces, scheduling, dependencies) live in the e2e-roles
commands and references, not in the constitution.
