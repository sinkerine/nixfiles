# Design System & Editorial Bar

Read this reference before authoring any `kind: "html"` or `kind: "react"` presentation artifact. It provides a restrained, self-contained visual base, dynamic light/dark theming, and strict editorial discipline so results read like crisp technical publications rather than generic AI-styled pages.

## 1. Editorial Discipline (Read Every Time)

- **First viewport = the answer.** Open immediately with the conclusion, verdict, or primary visual/table. Never waste the top half of the screen on a decorative gradient hero banner.
- **High signal, no filler.** No throat-clearing intros ("In this report we will explore…"), no restating the title in prose, no emoji spam.
- **One claim per figure.** Wrap diagrams, charts, and visual callouts in `<figure>` with a one-sentence `<figcaption>` stating the takeaway. Do not repeat in prose what the figure already labels.
- **Concrete over abstract.** Name exact files, symbols, versions, commands, timestamps, and numbers.
- **Earn the colour.** Use semantic colours (`--good`, `--warn`, `--bad`, `--info`) only when colour carries meaning (status, delta, severity, winner). Everything else stays neutral ink.
- **No self-referential metadata cards.** Count the *subject* ("4 failing suites", "3 services affected"), never the *artifact's own production* ("12 sections", "8 takeaways found", "2,400 words").
- **Anti-slop bans:**
  - Do not wrap ordinary sentences in callout boxes; reserve callouts for genuine cruxes or warnings (at most one per key turning point).
  - Do not use decorative pill badges or left-border accent bars on every heading/card.
  - Do not force every section into the same `lede → callout → table` rhythm.
  - **Information test:** if converting a visual block back into plain prose loses nothing, drop the widget and write the sentence.

## 2. Base CSS Tokens & Starter Stylesheet

Embed this compact base in `<style>` (zero external fonts or CDN requests). Add only the layout rules required by the chosen template.

```css
:root {
  --bg: #faf9f6;
  --surface: #ffffff;
  --surface-subtle: #f3f1ec;
  --ink: #18181b;
  --ink-muted: #52525b;
  --border: #e4e1d8;
  --accent: #b45309;
  --good: #15803d;
  --good-bg: #f0fdf4;
  --warn: #a16207;
  --warn-bg: #fefce8;
  --bad: #b91c1c;
  --bad-bg: #fef2f2;
  --info: #1d4ed8;
  --info-bg: #eff6ff;
  --font-display: ui-serif, Georgia, Cambria, "Times New Roman", serif;
  --font-sans: ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  --font-mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  --measure: 78ch;
  --radius: 6px;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --bg: #121214;
    --surface: #1b1b1f;
    --surface-subtle: #232329;
    --ink: #ececef;
    --ink-muted: #a1a1aa;
    --border: #2e2e36;
    --accent: #f59e0b;
    --good: #4ade80;
    --good-bg: #052e16;
    --warn: #facc15;
    --warn-bg: #2e2305;
    --bad: #f87171;
    --bad-bg: #350c0c;
    --info: #60a5fa;
    --info-bg: #0c1f3f;
  }
}
:root[data-theme="dark"] {
  --bg: #121214;
  --surface: #1b1b1f;
  --surface-subtle: #232329;
  --ink: #ececef;
  --ink-muted: #a1a1aa;
  --border: #2e2e36;
  --accent: #f59e0b;
  --good: #4ade80;
  --good-bg: #052e16;
  --warn: #facc15;
  --warn-bg: #2e2305;
  --bad: #f87171;
  --bad-bg: #350c0c;
  --info: #60a5fa;
  --info-bg: #0c1f3f;
}
*, *::before, *::after { box-sizing: border-box; }
html { color-scheme: light dark; }
html[data-theme="light"] { color-scheme: light; }
html[data-theme="dark"] { color-scheme: dark; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--ink);
  font: 15px/1.65 var(--font-sans);
  -webkit-font-smoothing: antialiased;
}
main { max-width: 1120px; margin: 0 auto; padding: 28px 24px 64px; }
h1, h2, h3 { line-height: 1.25; margin: 0 0 0.5em; letter-spacing: -0.015em; }
h1 { font-family: var(--font-display); font-size: clamp(1.6rem, 2.6vw, 2.2rem); font-weight: 600; }
h2 { font-size: 1.15rem; margin-top: 2rem; padding-bottom: 0.35rem; border-bottom: 1px solid var(--border); }
h3 { font-size: 0.98rem; margin-top: 1.25rem; }
p, ul, ol { max-width: var(--measure); margin: 0 0 0.9rem; }
.lede { font-size: 1.05rem; color: var(--ink-muted); max-width: var(--measure); margin-bottom: 1.25rem; }
.meta { font-size: 0.82rem; color: var(--ink-muted); font-family: var(--font-mono); }
code, pre { font-family: var(--font-mono); font-size: 0.88em; }
code { background: var(--surface-subtle); padding: 0.1em 0.35em; border-radius: 4px; }
pre { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); padding: 12px 14px; overflow-x: auto; }
pre code { background: none; padding: 0; }
.table-wrap { overflow-x: auto; border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface); margin: 1rem 0; }
table { width: 100%; border-collapse: collapse; font-size: 0.9rem; }
th, td { text-align: left; padding: 9px 12px; border-bottom: 1px solid var(--border); vertical-align: top; }
th { background: var(--surface-subtle); font-weight: 600; white-space: nowrap; }
tr:last-child td { border-bottom: none; }
.num { text-align: right; font-variant-numeric: tabular-nums; font-family: var(--font-mono); }
.badge { display: inline-block; padding: 1px 7px; border-radius: 999px; font-size: 0.78rem; font-weight: 600; font-family: var(--font-mono); }
.badge.good { color: var(--good); background: var(--good-bg); }
.badge.warn { color: var(--warn); background: var(--warn-bg); }
.badge.bad  { color: var(--bad);  background: var(--bad-bg); }
.badge.info { color: var(--info); background: var(--info-bg); }
figure { margin: 1.25rem 0; padding: 14px; background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); }
figcaption { margin-top: 8px; font-size: 0.86rem; color: var(--ink-muted); }
.verdict { background: var(--surface); border: 1px solid var(--border); border-left: 3px solid var(--accent); border-radius: var(--radius); padding: 14px 16px; margin: 0 0 1.5rem; }
@media print { body { background: #fff; color: #000; } main { max-width: none; padding: 0; } }
```

Include `<link rel="icon" href="data:,">` in `<head>` to avoid noisy `/favicon.ico` 404s.

### Dynamic Theme Contract (Browser `prefers-color-scheme`)

- **Default to `auto` (follow browser live):** omit `data-theme` on `<html>` so the page reacts immediately whenever the viewer's OS/browser switches between light and dark mode. Never read the agent host's theme state (the viewer browser may run on a different host or timezone).
- **Optional URL override (`?theme=light|dark`):** include this tiny script in `<head>` so a viewer can force a mode via query parameter without flashing:
  ```html
  <script>(function(){var t=new URLSearchParams(location.search).get('theme');if(t==='light'||t==='dark')document.documentElement.dataset.theme=t;})();</script>
  ```
- **No hardcoded surface or text hex colors:** use the CSS custom properties (`--bg`, `--surface`, `--surface-subtle`, `--ink`, `--ink-muted`, `--border`, `--accent`, `--good`/`--warn`/`--bad`/`--info`) everywhere — including inside inline `<svg>` (`fill="var(--ink)"`, `stroke="var(--border)"`, `fill="var(--surface)"`).
- **React & Recharts (`kind: "react"`):**
  - `@tailwindcss/browser` (Tailwind v4) activates `dark:` variants automatically from `prefers-color-scheme`. Always pair light utilities with `dark:` counterparts on page backgrounds, cards, borders, and text (or import a small local CSS file defining the `:root` tokens above and `html { color-scheme: light dark; }`).
  - Style Recharts `<CartesianGrid>`, `<XAxis>`, `<YAxis>`, and `<Tooltip>` with CSS variables (e.g. `stroke="var(--border)"`, `tick={{ fill: "var(--ink-muted)" }}`, `contentStyle={{ background: "var(--surface)", borderColor: "var(--border)", color: "var(--ink)" }}`) or subscribe to `window.matchMedia('(prefers-color-scheme: dark)')` so charts adapt live without reload.

## 3. Pre-Publish Verification Checklist

Before calling `artifact_publish`:
1. **Fact-check against evidence:** every cited file path, symbol name, metric, command, and date matches observed repository/tool output. Do not polish speculation into authoritative-looking numbers.
2. **Self-contained:** no external CDN scripts, stylesheets, or remote fonts.
3. **Dynamic light/dark theme:** follows `prefers-color-scheme` via `color-scheme: light dark` and semantic CSS tokens / `dark:` utilities (including inline SVGs and Recharts); no hardcoded light-only or dark-only backgrounds or text.
4. **Layout sanity:** wide tables and `<pre>` blocks sit inside scrollable containers (`.table-wrap`, `overflow-x: auto`) so `body` never overflows horizontally on narrow viewports.
5. **Sanitization:** no leaked tokens, secrets, or unrelated local paths; HTML entities in code snippets are properly escaped.
