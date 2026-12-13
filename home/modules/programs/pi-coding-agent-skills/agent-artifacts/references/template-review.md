# Template: Code / PR / Plan Review (`review`)

**Use when:** presenting a code review, diff audit, security/efficiency review, or plan/spec review with findings of varying severity.

## Page Structure

1. **Verdict Strip (`.verdict`)** — visible in the first viewport:
   - Overall status badge (`Approve` / `Approve with notes` / `Changes requested` / `Blocked`), scope (files/commits/plan reviewed), and a 2–3 sentence summary of the main risk or takeaway.
   - Compact severity tally of actual findings (e.g. `1 Blocker · 2 Important · 3 Minor`).
2. **Findings Summary Table**:
   - Columns: `Severity`, `Location` (`path:line` or section), `Issue`, `Impact`.
   - Ordered strictly by severity (blockers first).
3. **Detailed Findings**:
   - One focused block per material finding (group trivial nits into a single compact list at the bottom):
     - Header: severity badge + short declarative title + exact `file:line` reference.
     - Minimal code/diff excerpt showing only the relevant lines (with `+` / `-` line highlighting via subtle `--good-bg` / `--bad-bg`).
     - **Why it matters** (concrete failure mode) and **Suggested fix** (exact patch or rule).
4. **Verification / Coverage Note**:
   - Concise list of what was checked (commands/tests run, files inspected) and any blind spots not verified.

## Avoid

- Dumping full unmodified files or giant raw diffs.
- Inflating style preferences into high-severity findings.
- Generic praise filler sections ("Overall great job!").
