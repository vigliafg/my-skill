# Design system

The output should read like a well-made medical reference book: warm paper,
strong editorial hierarchy, dense but legible tables, diagrams and illustrations
that explain rather than decorate. No dashboard chrome, no gradients as
ornament, no stock-photo hero.

The visual signature is deliberately restrained: **ink on warm ivory, deep
teal for action, muted gold for structure** (rules, kickers, figure labels,
numbers). Gold is a rule and label colour, never body text.

This is a *hallmark* system in the sense of
[`nutlope/hallmark`](https://github.com/nutlope/hallmark): one recognisable
identity across the monolithic book, the site, the EPUB and the PDF. The
anti-slop rules follow [`pbakaus/impeccable`](https://github.com/pbakaus/impeccable):
one type family for display, one for UI; no purple gradients; no nested cards;
no decorative boxes; no kicker/eyebrow above a heading; no one-sided border as
a card decoration; no stock-photo hero; motion only where it clarifies. The
identity is carried by paper tone, serif display type, hairline rules and a
two-colour accent, not by effects.

## 1. Palette

Defined as CSS custom properties in `assets/styles/book.css`.

| Token | Light | Dark | Use |
|---|---|---|---|
| `--paper` | `#f3eee2` | `#131411` | page background |
| `--paper-deep` | `#e9e2d2` | `#0e0f0c` | recessed paper |
| `--surface` | `#fdf9ef` | `#1b1c17` | cards, tables, figures |
| `--surface-2` | `#f8f2e7` | `#171814` | sidebar, table heads |
| `--ink` | `#1d1c18` | `#ebe4d5` | body text |
| `--ink-soft` | `#3c382f` | `#d6cdbb` | secondary text |
| `--muted` | `#6d6558` | `#a89f8d` | captions, metadata |
| `--line` | `#dcd2bf` | `#34322b` | rules, borders |
| `--line-strong` | `#c3b69c` | `#4b473c` | emphasised rules |
| `--accent` | `#135e57` | `#78c5b8` | links, chapter marks, actions |
| `--accent-ink` | `#0c4640` | `#9bd8cc` | hover / strong accent |
| `--accent-soft` | `#e4efec` | `#16302c` | tinted backgrounds |
| `--gold` | `#8c672c` | `#d2ac6b` | kickers, figure/table labels, numbers |
| `--gold-soft` | `#f2e8d4` | `#2a241a` | dose callout background |
| `--warn` | `#8a4b1f` | `#e5a571` | warnings |
| `--warn-soft` | `#fbeee1` | `#33251a` | warning background |
| `--danger` | `#a62b2b` | `#ef9a92` | red flags, contraindications |
| `--danger-soft` | `#fbe9e6` | `#331c1a` | danger background |
| `--info` | `#244f86` | `#9dbce8` | notes |
| `--info-soft` | `#eaf0f8` | `#1a2432` | note background |
| `--ok` | `#2f6340` | `#9bcc9f` | tips, evidence |

Rules:

- Body text and background must reach WCAG AA (4.5:1). The tokens above do.
- Use gold for labels, rules and numbering; if gold text is smaller than
  0.8rem, use the darker light-mode value, not a brighter tint.
- Never use colour alone to carry meaning: pair it with a label, icon or border
  style.
- Diagrams use `var(--accent)`, `var(--gold)`, `var(--muted)`, `var(--danger)`
  with hex fallbacks so the same SVG works standalone and inlined.

## 2. Typography

Three voices, deliberately distinct:

- **Body** — `--serif`: `"Iowan Old Style", "Palatino Linotype", "Book Antiqua",
  Palatino, "URW Palladio L", Georgia, serif`; 18–19px / 1.72 on screen,
  10.5pt / 1.45 in print, `--ink`. Justified prose is allowed in EPUB; keep
  screen text ragged-right.
- **Display** — `--serif-display`: `"Baskerville", "Libre Baskerville",
  "Hoefler Text", "Iowan Old Style", Palatino, Georgia, serif` for chapter
  titles, h2 and quotations; weight 600, tight tracking (`-0.03em`),
  `text-wrap: balance`. h2 is `--accent-ink`, chapter titles `--ink`. This is
  the editorial signature: the book reads as a book, not as a manual.
- **UI** — `--sans` for captions, tables and interface; `--sans-narrow` for h3,
  which is set in `--gold`; h4 is uppercase, tracked, in `--muted`. Captions
  are `--muted`, figure labels `--gold`.
- A decorative drop cap opens each chapter (3.15em, `--accent`). It is
  ornamental only; never rely on it for meaning.
- **Numbers**: `font-variant-numeric: tabular-nums` in tables and doses.
- Measure: 68–74 characters per line; never full-bleed prose on desktop.
- No external font downloads: offline EPUB and monolithic HTML must work
  without network access.
- The chapter opener uses a drop cap on the first paragraph (3.5em, accent).
  It is decorative; never rely on it to carry meaning.

Hierarchy:

| Element | Size | Weight | Notes |
|---|---|---|---|
| Book title | 2.55–4.2rem | 600 | serif, title page only |
| Chapter title | 2.05–2.85rem | 600 | display serif, ink, tight tracking; no kicker above |
| Section `h2` | 1.38–1.62rem | 600 | display serif, accent-ink, hairline above + gold rule |
| Subsection `h3` | 0.97rem | 700 | narrow sans, gold |
| Sub-subsection `h4` | 0.79rem | 700 | sans, uppercase, tracked, muted |
| Body | 1.03–1.13rem | 400 | text serif, ink |
| Caption | 0.8rem | 400 | sans, muted, hairline above |
| Quote | 1.06em italic | 400 | display serif, gold-tinted box |
| Aside | 0.9rem | 400 | sans, surface-2 box |
| Table | 0.84rem | 400 | header 700 |

## 3. Layout

### Site / monolithic

- Desktop: `grid-template-columns: 296px minmax(0, 1fr)`; the sidebar is
  paper-toned, with a short gold spine mark beside the book title.
- Sidebar: book title, search field, TOC grouped by part, current chapter
  marked with a gold left rule; sticky, independently scrollable. It lists
  chapters, sections and subsections (h2–h4) as a nested tree; each level is
  smaller than the one above and all are smaller than body text (0.78rem at the
  top, 0.66rem at h4).
- Collapse/expand: a real `<button data-sidebar-toggle>` hides the sidebar on
  desktop (0-width grid column) and shows a floating reopen control; the choice
  persists in `localStorage`, and the control reports `aria-expanded`. On
  phones the sidebar is already a stacked `<details>` block.
- Content: centered `max-width: 71ch`, generous margins (`clamp(1.25rem, 4.2vw,
  4.5rem)`), chapter opener with kicker, serif title, summary, and a hairline
  rule with an accent segment and a gold diamond.
- Mobile: sidebar becomes a `<details>` block above the content; no horizontal
  page scroll; tables scroll inside `.table-wrap`.
- Print: hide sidebar, TOC, buttons; `@page A4`, 18mm/16mm margins; chapter
  starts on a new page; figures and tables avoid page breaks.

### EPUB

- No grid, no fixed positioning, no dark-mode media query (reader controls
  themes). `body { margin: 5%; }`, relative sizes, `page-break-before: always`
  for chapters. Tables get `width: 100%` and small type. Serif body, serif
  chapter titles, sans h3/h4, gold kickers and figure labels.

## 4. Components

### Chapter opener

```
Eziologia e microbiologia
Agenti causali, fattori di rischio e implicazioni diagnostiche.
────────────────────────────────────────
```

No kicker, no "Capitolo NN" line: the heading carries its own weight and the
sidebar/site header carries the sequence.

### Callouts

- Full 1px border in a tinted semantic colour, tinted background, 6px radius.
  No one-sided bar.
- Sentence-case 0.8rem label in the semantic colour, no tracking.
- `danger` = red flags; `warning` = cautions; `dose` = prescribing box (gold);
  `evidence` = strength/quality summary; `key` = key points.
- `quote` = an attributed quotation in the display serif, italic, gold-tinted
  box with a large decorative quote mark. `aside` = an *inciso*: a quieter
  tinted panel in the UI face, smaller than body, for a clarification that
  should not break the argument. Both are real boxes, never a bare rule.
- Markdown `>` blockquotes use the same gold-tinted box treatment, so a
  quotation is never left as an unframed italic paragraph.

### Figures

- Full content width; caption below, separated by a hairline.
- Label: **Fig. N.** in gold, caption in muted, credit italic and muted.
- SVG diagrams and raster figures sit in a surface panel with 1px border,
  8px radius, 12–14px padding and a very soft shadow.
- `.plate` spans the full content width and may use a tinted background.
- `.illustration` is reserved for AI-generated original art: slightly tighter
  padding and a surface-to-surface-2 wash; never use it for clinical imaging.
- An AI illustration carries a short **in-image** caption (composited by
  `illustrate.py`) and, below the figure, a fuller caption that **decodes** the
  image: panels, structures, steps and mechanisms are named in order, never
  merely restated from the title. The credit follows the caption in italic.
- Captions follow `references/caption-system.md`: internal anchor, external
  decode, take-home. Multi-panel images get programmatic A/B/C labels and a
  legend line; `caption_lint.py` rejects title-only captions.
- Figures never float; they are full-width and break-safe.

### Tables

- Caption above, header row tinted with a 2px accent top rule and a strong
  hairline below, hairline row rules, very light zebra.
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

## 5.1 AI illustration style ("netter")

The illustration style is part of the identity, not a per-image choice. It is
an original didactic idiom inspired by mid-century clinical atlases:

- **Medium**: gouache and watercolour on warm ivory paper; visible but restrained
  brushwork, soft dimensional shading, fine anatomical linework.
- **Palette**: terracotta, ochre, olive, muted blue, warm cream; no neon, no
  photographic skin, no 3D-render gloss.
- **Composition**: one structure or mechanism per image, centered or in a
  three-quarter section; generous negative space; optional circular detail
  inset; no full-bleed scene.
- **In-image text**: exactly one short explanatory caption (`internal_caption`,
  ≤90 characters, book language) in a clean band at the lower edge, composited
  by `illustrate.py` with Pillow so it is legible; the generated artwork itself
  is wordless. Nothing else: no labels, arrows, letters, signatures, watermarks,
  borders or measurements. The Markdown caption expands the short line; an SVG
  overlay, if needed, carries pointers.
- **Never**: photorealism, radiology imitation, patient identity, surgical
  gore, a real person's likeness, or a specific copyrighted plate.
- **Review**: compare with a standard anatomy/pathophysiology reference; set
  `reviewed_against_text: true` only then. Regenerate rather than ship a
  beautiful but wrong structure.

Caps: 10 for a monografia, 3 for a standard entry, 2 for a scheda — always with
the `.illustration` figure class, an `internal_caption`, an explicit AI credit
and a fuller caption below. They complement diagrams and instrumental images;
they never replace either.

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

- A4, margins 18mm top/bottom, 16mm left/right.
- Running header: book title (verso), chapter title (recto) if the renderer
  supports it; otherwise omit.
- Page numbers via CSS paged media where supported; the HTML print dialog adds
  its own.
- Chapter opener starts a new page; `figure`, `table`, `.callout` avoid breaks.
- Links print in ink colour without URL decoration; references remain readable.

## 9. Hallmark / Impeccable compliance

The CSS and markup are checked against the two upstream skills that shaped this
system:

- **Hallmark ([nutlope/hallmark](https://github.com/nutlope/hallmark))** —
  colour and type tokens live in `:root`; `overflow-x: clip` on `html` and
  `body`; every control has `:focus-visible`, `:active` and `:disabled`;
  `prefers-reduced-motion` fallback; no tracked-capital labels, no kicker above
  a heading, no middle-dot meta strings, no em dashes in generated copy;
  headings use `text-wrap: balance`, body uses `text-wrap: pretty`.
- **Impeccable ([pbakaus/impeccable](https://github.com/pbakaus/impeccable))** —
  no eyebrow, no one-sided border bar on a rounded box (callouts use a full
  border + tint + label), 71ch measure, body above 16px, obvious role scale,
  no decorative motion, contrast and states checked on the rendered page.
- **Waivers.** Hallmark's `7b` ("pure #fff") fires on the near-white warm tokens
  (`--paper: #f3eee2`, `--surface: #fdf9ef`) because the detector treats
  near-white as white. That is intentional: a pure white page is exactly what
  the ivory paper avoids. `sloplint` otherwise reports **0 FAIL, 0 WARN** on a
  built sample; the remaining `7b` reflexes are this waiver.
- **SVG diagrams** carry their own `:root:not(html)` token block so a standalone
  `.svg` opens correctly, while an inlined SVG inherits the page's light or dark
  tokens. No hex fallback is needed inside the page.
