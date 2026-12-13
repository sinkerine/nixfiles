# Template: Investigation / Postmortem / Timeline (`postmortem`)

**Use when:** presenting a bug root-cause analysis, incident postmortem, debugging trace, or chronological project/system history.

## Page Structure

1. **Root Cause & Impact Summary (`.verdict`)** — visible in the first viewport:
   - One-sentence root cause, affected scope/window, and current status (`Resolved` / `Mitigated` / `Open`).
2. **Chronological Timeline (primary visual)**:
   - Vertical spine (`border-left: 2px solid var(--border)`) with crisp timestamp markers (include timezone/offset when relevant), actor/component label, and concrete event description.
   - Mark the trigger event, detection point, and recovery point with semantic badges.
3. **Mechanism & Evidence**:
   - Show the exact failure chain (minimal log excerpt, stack trace, config diff, or small inline SVG flow) with annotations explaining *why* each step led to the next.
   - Separate **verified facts** from **hypotheses** explicitly if investigation is ongoing.
4. **Fixes & Follow-up Actions**:
   - Table with columns: `Action`, `Type` (Immediate fix / Prevention / Detection), `Status`, `Target`.

## Avoid

- Burying the root cause at the end of a long chronological narrative.
- Mixing UTC and local timestamps without labeling the timezone.
- Speculative blame or filler "lessons learned" platitudes.
