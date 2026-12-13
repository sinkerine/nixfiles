# Template: Comparison Matrix (`comparison`)

**Use when:** comparing 2–5 options, tools, architectures, plans, libraries, or trade-offs where the reader needs to decide or understand differences at a glance.

## Page Structure

1. **Header + Recommendation Box (`.verdict`)** — visible in the first viewport:
   - Title + compact metadata line (context/scope, date).
   - Clear recommendation or "Choose X if…, Choose Y if…" decision rule in 2–4 lines.
2. **Comparison Matrix (primary visual)**:
   - **Options as columns, criteria as rows** — never the reverse when there are 2–5 options.
   - Highlight the recommended column subtly (light border or tinted header, not loud colour).
   - Keep cell values scannable: lead each cell with a short judgment or metric, followed by 1 concise clause if needed. Use semantic badges (`good` / `warn` / `bad`) sparingly for decisive differences only.
3. **Key Trade-offs / Differentiators**:
   - Cover only the 2–4 dimensions where options materially diverge; skip dimensions where all options are equivalent.
4. **Per-Option Notes (optional, compact)**:
   - Short structured blocks (Best for / Watch out for / Evidence) only when details do not fit in the matrix.

## Avoid

- Repeating the entire matrix in prose paragraphs below the table.
- Comparing a single real option against strawman alternatives.
- Unweighted scorecards with made-up 1–10 numbers; use factual observations or explicit evidence.
