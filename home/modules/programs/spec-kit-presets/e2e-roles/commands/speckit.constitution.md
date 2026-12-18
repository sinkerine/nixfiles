---
description: Create or update the project constitution, including the role and evidence principles.
strategy: wrap
---

{CORE_TEMPLATE}

## Role and Evidence Principles

Include the principles below in the constitution, numbered to fit its existing ones. Keep their
MUST statements intact. If the project already has an equivalent principle, merge them instead of
duplicating it. If the user asks to change or drop one, follow the user and note it in the Sync
Impact Report.

### Independent Roles (NON-NEGOTIABLE)

- The orchestrator MUST NOT edit product code, tests or harnesses.
- One executor MUST be the only source writer. Writing tasks MUST NOT run in parallel.
- Verification and review MUST use separate fresh-context agents that did not write the change.
- Source and HEAD MUST stay frozen while a verifier or reviewer reads them.

### Evidence-Gated Acceptance

- Every acceptance criterion MUST map to a test or check in tasks.md.
- Behavior changes MUST have a test that fails before the change and passes after it.
- Each milestone in tasks.md MUST end with verification, and the feature MUST end with independent review.
- Each review scope MUST have at most three review rounds. Confirmed Critical or Important findings block acceptance.

### Human Approval

- Implementation MUST NOT start before a human approves the spec, plan and tasks.
- New E2E resource costs MUST be approved by a human before execution.
