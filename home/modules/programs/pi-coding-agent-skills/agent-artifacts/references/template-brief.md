# Template: Editorial / Research Brief (`brief`)

**Use when:** presenting a structured explanation, technical write-up, investigation summary, design proposal, or research synthesis that is primarily reading-oriented.

## Page Structure

1. **Title + Executive Conclusion (`.verdict`)** — visible in the first viewport:
   - State the thesis or bottom-line answer up front in 2–4 sentences.
   - Optional compact metadata line (scope, sources, date).
2. **Two-Column Reading Layout** (collapses to single column below `960px`):
   - **Left/Right sticky TOC** (`width: 210px`, `position: sticky; top: 24px`) for briefs with 4+ sections. Omit TOC for short briefs.
   - **Main column** constrained to `--measure` (`~78ch`) for comfortable reading.
3. **Argument-Driven Sections**:
   - Section headings should state a claim or specific topic ("Cache invalidation races on cold restart"), not generic placeholders ("Overview", "Details", "Summary").
   - Lead each section with a one-line `.lede` framing what it establishes.
   - Mix prose with purpose-built visual anchors where structure exists: inline SVG diagram, compact evidence table, or code excerpt wrapped in `<figure>`.
4. **References / Evidence Appendix**:
   - Compact list of verified files, URLs, or commands backing the claims.

## Avoid

- Wall-to-wall 1200px lines of prose.
- Turning every paragraph into a card or bullet list.
- Decorative hero graphics that add no information.
