# Template: Presentation Deck (`slides`)

**Use when:** presenting an executive summary, architecture walkthrough, proposal pitch, or recap best consumed one focused frame at a time.

## Page Structure & Layout

- Each slide is a `<section class="slide">` filling the viewport (`min-height: 100svh`) inside a `scroll-snap-type: y mandatory` container, with `scroll-snap-align: start`.
- Add a tiny (~15 lines) keyboard listener for `ArrowDown`/`ArrowRight`/`Space` and `ArrowUp`/`ArrowLeft` to step between slides, plus a discreet slide counter (`3 / 8`) in the corner.
- **One claim per slide:** headline states the takeaway (not a vague topic label), body has at most 1 visual/table or 3–5 short bullets.
- Keep generous whitespace; never cram a multi-screen document into one slide.
- Include `@media print` rules with `break-after: page` so the deck exports cleanly to PDF.

## Slide Arc (typical 6–10 slides)

1. **Title & Bottom Line**: topic, context, and the single main conclusion.
2. **Context / Problem**: why this matters now (concrete numbers or constraints).
3. **Core Evidence / Architecture / Comparison** (3–5 slides): one visual, table, or decision per slide.
4. **Trade-offs / Risks**: honest constraints and mitigations.
5. **Next Steps / Decision**: concrete actions or open choices.

## Avoid

- Dense paragraphs or tiny fonts to squeeze content onto one slide.
- Auto-playing animations or gimmicky transitions.
