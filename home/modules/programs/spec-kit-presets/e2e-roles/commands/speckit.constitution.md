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

### Independent Roles (NON-NEGOTIABLE)

- The orchestrator MUST NOT edit product code, tests or harnesses.
- One Opus Medium orchestrator MUST own the entire requested phase or specification.
- Each deliverable feature MUST have one executor for implementation and repairs.
  At most three executors MAY write concurrently, only in separate worktrees with
  independent outcomes and disjoint paths. One executor MUST integrate shared files
  at a time. Acceptance requires verification on integrated source.
- Verification and review MUST use separate fresh-context agents that did not write the change.
- Source and HEAD MUST stay frozen while a verifier or reviewer reads them.

### Evidence-Gated Acceptance

- Every acceptance criterion MUST map to a test or check in tasks.md.
- Behavior changes MUST have a test that fails before the change and passes after it.
- Each milestone in tasks.md MUST end with verification, and the feature MUST end with independent review.
- Each completed deliverable feature MUST receive independent review before integration
  and independent verification before acceptance. Internal checkboxes are not gates.
  Independent work within approved scope MUST start as capacity permits once its
  required contracts are stable and recorded, without waiting for upstream acceptance.
  Explicit start gates, safety checks and human approvals still apply. Dependent features
  MUST wait for accepted prerequisites before integration. The orchestrator freezes
  reviewed interfaces with their producers and pauses affected work on drift. Early
  dependents MUST rebase onto accepted prerequisites and undergo full independent
  verification on the combined candidate before integration; earlier checks do not count.
- Each scope has at most two rounds: initial review and, only after repair, one
  focused re-review. Only confirmed Critical findings trigger review repairs or
  block acceptance on review grounds. Record Important and Minor notes.
- Only confirmed Critical bugs justify review-driven refactoring. Make the smallest
  necessary fix. Do not assign repairs, cleanup or another review for Important or Minor
  notes, style or speculative improvements. When no Critical remains, advance to the next
  required gate. Never reset the review budget by renaming or splitting work.
  If Critical findings remain
  after round two, stop and escalate to the owner. Mandatory evidence still applies.

### Human Approval

- Implementation MUST NOT start before a human approves the spec, plan and tasks.
- New E2E resource costs MUST be approved by a human before execution.
