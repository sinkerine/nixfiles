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
- Every writing task MUST have exactly one executor. Executors MAY write at the same time only in
  separate worktrees, on lanes that the task graph in tasks.md marks as independent and whose paths
  do not overlap. At most three MAY run at once.
- One executor MUST integrate each wave, and only it MAY write files shared between lanes. Nothing is
  accepted until it is verified on the integrated source.
- Verification and review MUST use separate fresh-context agents that did not write the change.
- Source and HEAD MUST stay frozen while a verifier or reviewer reads them.

### Evidence-Gated Acceptance

- Every acceptance criterion MUST map to a test or check in tasks.md.
- Behavior changes MUST have a test that fails before the change and passes after it.
- Each milestone in tasks.md MUST end with verification, and the feature MUST end with independent review.
- Each implementation task MUST receive independent review immediately on completion,
  before dependent work or integration. Do not batch first reviews.
- Each scope has at most two rounds: initial review and, only after repair, one
  focused re-review. Only confirmed Critical findings trigger review repairs or
  block acceptance. Record Important and Minor notes. If Critical findings remain
  after round two, stop and escalate to the owner. Mandatory evidence still applies.

### Human Approval

- Implementation MUST NOT start before a human approves the spec, plan and tasks.
- New E2E resource costs MUST be approved by a human before execution.
