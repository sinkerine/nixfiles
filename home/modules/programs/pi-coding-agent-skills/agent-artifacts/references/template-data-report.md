# Template: Data / Metrics / Test Report (`data-report`)

**Use when:** presenting benchmark results, audit metrics, test/E2E matrices, structured datasets, CSV/JSON summaries, or multi-column tables (especially 4+ rows × 3+ columns).

## Choosing `kind`

- Use `kind: "html"` with clean tables and simple inline SVG bars/sparklines when static presentation suffices.
- Use `kind: "react"` with `recharts` when multi-series charts, responsive tooltips, or dense numeric comparisons benefit from real charting.

## Page Structure

1. **Headline Findings (`.verdict`)** — visible in the first viewport:
   - Key takeaway + 3–5 **subject-level KPI tiles** (e.g. Pass rate, P95 latency, Delta vs baseline, Total cost) in a compact CSS grid. Include units and baseline deltas (`+12%`, `-40ms`) with semantic colour.
2. **Primary Visual / Chart**:
   - One clear chart (`<figure>` + claim `<figcaption>`) showing the main distribution, trend, or comparison. Label axes and units directly.
3. **Structured Data Table**:
   - Wrapped in `.table-wrap` for horizontal safety.
   - Right-align all numeric columns (`.num` with `tabular-nums`), keep headers concise, and visually highlight anomalies/regressions rather than colouring every cell.
   - Group rows or add clear section dividers when mixing categories.
4. **Methodology & Caveats**:
   - Compact footer block noting sample size, environment, time window, and measurement limits.

## Avoid

- Pie/donut charts with more than 5 slices (use a ranked horizontal bar chart instead).
- Unaligned numbers or inconsistent decimal precision.
- KPI cards that count report sections instead of real subject metrics.
