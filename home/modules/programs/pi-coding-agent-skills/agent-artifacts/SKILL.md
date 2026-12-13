---
name: agent-artifacts
description: Create and publish visual HTML, React/TSX, and Markdown artifacts with browser previews from Pi. Automatically selects the right presentation template from context for comparisons, reviews, briefs, postmortems, data reports, and slide decks, or updates and restores existing artifacts.
---

# Agent artifacts

Use the `artifact_publish`, `artifact_list`, and `artifact_get` tools supplied by the agent-artifacts Pi extension. Discover them through tool search when they are not in the current tool list. The extension is installed through Nix Home Manager on sachi, asako and kazuki; the service runs only on sachi and every host publishes to it. The gallery is https://artifacts.sachi.m.mado.moe and is reachable through the LAN/Tailscale gateway.

## When to publish vs. reply in plain text

- **Stay in plain text** for short answers, simple explanations, or linear prose that reads cleanly in chat.
- **Publish an HTML artifact** when the user asks for a visual/page/report/deck, OR when the result naturally has spatial, tabular, or multi-part structure that suffers in chat — e.g. a table with **4+ rows × 3+ columns**, a multi-option comparison, a multi-finding code/plan review, an investigation timeline, or a structured metrics/test report. Return a crisp 1–3 sentence summary in chat plus the clickable `previewUrl`.

## Automatic template routing (decide from context)

Infer the best presentation format directly from the conversation context and source material — do not ask the user to pick a template unless they have an explicit preference.

1. **Diagram-first or codebase architecture work → `archify`:** For architecture, workflow, sequence, data-flow, lifecycle/state, ERD, class, tree, waterfall diagrams, or repository Code Analysis, use the `archify` skill (outputs under `~/.cache/archify/<project-name>/`), then publish the finalized HTML with `artifact_publish` using `kind: "html"` (including sibling drilldown `.html` files in `files`).
2. **Result presentation → load only the matching template + `references/design-system.md`:** Do not read all templates. Read [Design System & Editorial Bar](references/design-system.md) and the single best-fit template below (for hybrid content, pick one primary template and borrow a section pattern if needed):

| Context signals | Template (read on demand) | Default `kind` |
|---|---|---|
| Comparing 2–5 options, tools, architectures, plans, or trade-offs | [Comparison Matrix](references/template-comparison.md) | `html` |
| PR/diff review, code audit, security/efficiency audit, or plan review with severity findings | [Code / PR / Plan Review](references/template-review.md) | `html` |
| Technical write-up, research synthesis, design proposal, or structured explanation | [Editorial / Research Brief](references/template-brief.md) | `html` |
| Bug root-cause analysis, incident postmortem, debugging trace, or chronological history | [Investigation / Postmortem](references/template-postmortem.md) | `html` |
| Benchmark results, test/E2E matrices, CSV/JSON summaries, KPIs, or 4+×3+ tables | [Data / Metrics Report](references/template-data-report.md) | `html` (or `react` with `recharts` for multi-series charts) |
| Executive walkthrough, pitch, recap, or frame-by-frame presentation | [Presentation Deck](references/template-slides.md) | `html` |

3. **Core presentation rules (always enforce):**
   - **First viewport = the answer:** lead with the verdict, conclusion, or primary visual/table; never use decorative gradient hero banners.
   - **High signal, restrained colour:** use semantic colours only for status/severity/delta; never add self-referential metadata cards ("12 sections found") or wrap ordinary sentences in callouts.
   - **Light theme by default, override on request:** default to the light palette (`color-scheme: light` and the light CSS tokens) without automatic `prefers-color-scheme` switching. Support explicit overrides via `data-theme="dark"` (when the user asks for dark mode) or `?theme=dark` / `?theme=light` in the URL.
   - **Fact-check before publishing:** verify every cited file path, symbol name, metric, and timestamp against observed evidence so clean typography never masks inaccuracies.

## Create and publish

1. Use the absolute session work directory provided by the extension's artifact guidance, with a subdirectory for each artifact. Keep working files outside the current project unless the user explicitly asks to use project files. If guidance is unavailable, inspect `AGENT_ARTIFACTS_CONFIG` or the default `~/.config/agent-artifacts/config.json` to identify workDir; use a fresh subdirectory there.
2. Write complete, self-contained source files using normal file tools. Choose `html` for plain HTML/CSS/JS, `react` for JSX/TSX, or `markdown` for documents.
3. Call `artifact_publish` with `title`, `kind`, an absolute `entrypoint`, and an explicit `files` array containing the entrypoint and every local import, stylesheet, script and image. All files must be ordinary files under the entrypoint's parent directory. Globs, directory recursion, symlinks and path escapes are rejected.
4. Return the resulting `previewUrl` as a clickable link. Include `revisionUrl` when a fixed, reproducible snapshot is useful. Preview follows the global Latest publication; the revision URL pins saved bytes. In Paseo desktop the user can open the URL in a workspace browser beside the conversation.

Example tool arguments (replace the work path with the current session directory):

```json
{"title":"Auth options comparison","kind":"html","entrypoint":"/absolute/session/work/auth-compare/index.html","files":["/absolute/session/work/auth-compare/index.html"]}
```

React entrypoints must default-export a component. Available packaged imports are `react`, `react-dom`, `lucide-react`, `recharts`, and their public subpaths. Tailwind v4 utilities (`@tailwindcss/browser`) are available locally. Include local CSS and asset imports in `files`. Use relative asset URLs. Do not install dependencies or depend on a public CDN for these libraries. HTML and Markdown may also include explicitly listed relative assets. Default React and Recharts styling to the light theme without `prefers-color-scheme` auto-switching, using CSS tokens so explicit dark overrides work when requested (see [Design System & Editorial Bar](references/design-system.md)).

Use `kind: "react"` for dashboards, stateful UI mockups, and `recharts` data visuals rather than wrapping Archify's viewer in React. For scientific/publication figures, create a standalone export with appropriate plotting tools.

## Update, browse and restore

Call `artifact_list({})` to find artifacts referenced on the active conversation branch. To publish an update, pass that artifact's `id` to `artifact_publish`, retain its `kind`, and include the complete updated file set. Edits to working files become visible only after successful publication. A failed build preserves the previous preview: fix the reported problem and retry.

Call `artifact_get({"id":"<uuid>"})` to read saved sources for the branch's revision. Add `revision` to inspect another committed revision. Add `restoreTo` to restore exact saved bytes into a new, nonexistent directory; existing directories are rejected. Restore does not publish or advance branch references. Text responses have a total 64 KiB limit; binary originals and full sources are available through the viewer/download links.

`/artifacts` displays the gallery link; `/artifacts <id>` displays a branch-referenced pinned link without another agent turn. New unrelated sessions start with no artifact references. Forks inherit references; global Latest may differ from the revision referenced on this branch.

## Availability and trust

The extension publishes to the configured internal service URL; the service has no publish token, so access is limited by its loopback bind and the gateway. If tools are missing after activation, reload or restart Pi. If publication cannot reach the service, inspect `systemctl --user status agent-artifacts` and `journalctl --user -u agent-artifacts` on sachi; do not launch a second writer or change the configured bind address. The default config path is discovered even when an existing Pi/Paseo process has not inherited `AGENT_ARTIFACTS_CONFIG`.

Published browser content executes without sandboxing. Read endpoints expose saved sources to clients allowed by the gateway. Publish trusted content, exclude credentials and private unrelated files, and keep the service bound to loopback. Do not alter Nix configuration, activate services or expose the backend merely to produce an artifact.
