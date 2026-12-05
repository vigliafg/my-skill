# Design system

The output should read like a well-made medical reference book: quiet paper,
strong typographic hierarchy, dense but legible tables, diagrams that explain
rather than decorate. No dashboard chrome, no gradients, no stock-photo hero.

## 1. Palette

Defined as CSS custom properties in `assets/styles/book.css`.

| Token | Light | Dark | Use |
|---|---|---|---|
| `--paper` | `#fbfaf7` | `#121416` | page background |
| `--surface` | `#ffffff` | `#191c1f` | cards, tables |
| `--ink` | `#1f2328` | `#e8e6e1` | body text |
| `--muted` | `#5b6570` | `#a7b0b8` | captions, metadata |
| `--line` | `#d9d4c8` | `#30363c` | rules, borders |
| `--accent` | `#0b6e69` | `#4fb3a9` | links, chapter numbers, key marks |
| `--accent-soft` | `#e6f2f0` | `#16302e` | tinted backgrounds |
| `--warn` | `#9a3412` | `#fdba74` | warnings |
| `--warn-soft` | `#fff1e6` | `#3a2418` | warning background |
| `--danger` | `#b91c1c` | `#fca5a5` | red flags, contraindications |
| `--danger-soft` | `#fdecec` | `#3a1a1a` | danger background |
| `--info` | `#1d4ed8` | `#93c5fd` | notes |
| `--info-soft` | `#eef2ff` | `#1a2440` | note background |
| `--ok` | `#166534` | `#86efac` | evidence/tips |

Rules:

- Body text and background must reach WCAG AA (4.5:1). The tokens above do.
- Never use colour alone to carry meaning: pair it with a label, icon or border
  style.
- Diagrams use `var(--accent)`, `var(--muted)`, `var(--danger)` with hex
  fallbacks so the same SVG works standalone and inlined.

## 2. Typography

- **Body**: `"Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif`
  — 18px / 1.65 on screen, 10.5pt / 1.42 in print.
- **Headings**: `ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto,
  "Helvetica Neue", Arial, sans-serif` — tight leading, slight negative
  tracking.
- **UI / captions / tables**: same sans stack, 0.9–0.95rem.
- **Numbers**: `font-variant-numeric: tabular-nums` in tables and doses.
- Measure: 68–74 characters per line; never full-bleed prose on desktop.
- No external font downloads: offline EPUB and monolithic HTML must work
  without network access.

Hierarchy:

| Element | Size | Weight | Notes |
|---|---|---|---|
| Book title | 2.6–3.4rem | 650 | title page only |
| Chapter number | 0.95rem | 600 | uppercase, accent, letter-spaced |
| Chapter title | 2.0–2.5rem | 650 | `text-wrap: balance` |
| Section `h2` | 1.45rem | 650 | rule above, 2.5rem space |
| Subsection `h3` | 1.15rem | 650 | 2rem space |
| Body | 1.05–1.125rem | 400 | |
| Caption | 0.88rem | 400 | muted, rule above |
| Table | 0.9rem | 400 | header 600 |

## 3. Layout

### Site / monolithic

- Desktop: `grid-template-columns: 280px minmax(0, 1fr)`.
- Sidebar: book title, search field, TOC grouped by part, current chapter
  highlighted; sticky, independently scrollable.
- Content: centered `max-width: 74ch`, generous margins (`clamp(1.25rem, 4vw,
  4rem)`), chapter opener with number, title, summary.
- Mobile: sidebar becomes a `<details>` block above the content; no horizontal
  page scroll; tables scroll inside `.table-wrap`.
- Print: hide sidebar, TOC, buttons; `@page A4`, 20mm margins; chapter starts on
  a new page; figures and tables avoid page breaks.

### EPUB

- No grid, no fixed positioning, no dark-mode media query (reader controls
  themes). `body { margin: 5%; }`, relative sizes, `page-break-before: always`
  for chapters. Tables get `width: 100%` and small type.

## 4. Components

### Chapter opener

```
CHAPTER 04
Eziologia e microbiologia
Agenti causali, fattori di rischio e implicazioni diagnostiche.
────────────────────────────────────────
```

### Callouts

- Left border 4px, tinted background, 12px radius on the right side.
- Uppercase 0.78rem label in the accent/warn/danger colour.
- `danger` = red flags; `warning` = cautions; `dose` = prescribing box;
  `evidence` = strength/quality summary; `key` = key points.

### Figures

- Full content width; caption below, separated by a hairline.
- Label: **Fig. N.** in accent, caption in ink, credit in muted.
- SVG diagrams: 12–16px padding, rounded 10px surface, 1px border.
- `.plate` spans the full content width and may use a tinted background.

### Tables

- Caption above (Fig. N style), header row tinted, hairline row rules, zebra
  optional and very light.
- Numeric columns right-aligned or tabular; units in the header.
- Wide tables scroll horizontally on screen; in print they shrink to fit. For
  a genuinely wide matrix, split it into two tables or redesign it as a plate
  figure.
- Never use vertical borders; never centre prose cells.

### Citations

- Superscript bracketed number, accent colour, no underline until hover.
- References list: hanging indent, number in accent, `:target` highlight.

## 5. Diagram style

- Canvas: 16:9 or 4:3, viewBox with 24px padding.
- Node: rounded rectangle (8px), 1.5px stroke, surface fill; decision =
  diamond or hexagon; terminal = accent fill with paper text.
- Arrow: 1.5px, small triangular marker, labels on the edge with a paper-coloured
  background so they remain legible.
- Type: 14–16px sans; title not inside the SVG (the Markdown caption owns it).
- Max 9 nodes per row/level; split rather than shrink below 12px.
- Colour semantics: accent = action/positive, amber = decision/caution, red =
  danger/stop, muted = neutral.
- Always include `<title>` and `<desc>`; `role="img"`.
- Forest plots: log scale when ratios, null line at 1 (or 0 for differences),
  squares sized by weight if available, CI whiskers, summary diamond.

## 6. Accessibility

- Semantic landmarks: `header`, `nav`, `main`, `article`, `footer`.
- Skip link to `#main`.
- One `h1` per page; headings in order.
- Alt text on every image; SVG `<title>`/`<desc>`; decorative SVG `aria-hidden`.
- Tables: `<thead>`, `<th scope="col">`, caption.
- Focus visible; theme toggle is a real `<button>`; no keyboard traps.
- `prefers-reduced-motion` respected (the only motion is a smooth scroll).
- Colour contrast AA; links distinguishable by more than colour (underline on
  hover/focus).
- Language set on `<html lang="…">`.

## 7. Voice and typography details

- Use the International System (SI) units; give conventional units in
  parentheses when useful.
- Decimal comma in Italian, decimal point in English. Be consistent.
- Drug names: lowercase generic (amoxicillina), capitalise brand names; give
  both once.
- Avoid ALL CAPS in prose; use small caps only for labels.
- Use the serial comma only in English.
- Prefer short paragraphs (3–6 sentences) and informative headings.

## 8. Print

- A4, margins 20mm top/bottom, 18mm left/right.
- Running header: book title (verso), chapter title (recto) if the renderer
  supports it; otherwise omit.
- Page numbers via CSS paged media where supported; the HTML print dialog adds
  its own.
- Chapter opener starts a new page; `figure`, `table`, `.callout` avoid breaks.
- Links print in ink colour without URL decoration; references remain readable.
