# Content schema

The source is Markdown + YAML front matter. The builder adds numbering, links,
captions and references; authors write content, not HTML.

## 1. Chapter files

`content/NN-slug.md`

```markdown
---
title: "Eziologia e microbiologia"
slug: "eziologia"
part: "Parte I — Fondamenti"
summary: "Agenti causali, fattori di rischio e implicazioni diagnostiche."
keywords: ["eziologia", "microbiologia", "fattori di rischio"]
---

## Definizione

Testo…
```

- `title` — required; used in the TOC and chapter opener.
- `slug` — required; unique; used in filenames.
- `part` — optional; groups chapters in the TOC.
- `summary` — optional; 1–2 sentences, shown in the TOC and chapter opener.
- `keywords` — optional; used by site search and metadata.
- `number` — optional; override automatic chapter numbering (front matter uses
  `number: 0`).
- `kind` — optional; `frontmatter`, `chapter` (default), `appendix`.

Filename order is reading order. Do not rely on `title` sorting.

## 2. Headings

- The chapter title is supplied by the build (`<h1>`). Start body sections at
  `##`; subsections at `###`; sub-subsections at `####`; avoid `#` in chapter
  bodies. h2–h4 all appear, nested, in the collapsible sidebar and in the
  EPUB/PDF tables of contents.
- Explicit ids are optional but recommended for cross-referenced sections:

```markdown
## Diagnosi {#sec-diagnosi}
```

- The builder assigns an id to every heading that lacks one and links
  `@sec-diagnosi` to it.

## 3. Callouts

```markdown
::: callout danger "Red flags"
Dispnea a riposo, cianosi, SpO₂ < 90%, instabilità emodinamica.
:::
```

- Kinds: `note`, `tip`, `warning`, `danger`, `evidence`, `dose`, `key`,
  `quote`, `aside`.
- `quote` renders an attributed quotation in its own gold-tinted box; `aside`
  renders an *inciso* (a short clarification) in a quieter tinted box. Both
  are boxes, never bare rules.
- The quoted title is optional. If omitted, a default title per kind is used.
- Callouts may contain paragraphs, lists, tables and figures. Do not nest
  callouts; the validator flags it.
- Shorthand `::: keypoints` is accepted and maps to `key`; `::: inciso` maps to
  `aside` and `::: citazione` maps to `quote`.

## 4. Figures

```markdown
![Rapporto tra esposizione, danno alveolare e risposta infiammatoria.](figures/fig-02.svg){#fig-02 .diagram data-credit="Originale."}
```

- `#fig-…` — required for numbered figures and cross-references.
- `.diagram`, `.plate`, `.wide` — optional classes. `.plate` = full-width plate.
- `data-credit="…"` — optional; shown after the caption.
- Alt text — required; it becomes the caption and the accessible description.
- Supported formats: `.svg` (preferred; inlined in HTML/EPUB), `.png`, `.jpg`,
  `.webp` (copied and, in monolithic HTML, base64-embedded).
- Raster images require an entry in `figures/credits.yaml`:

```yaml
fig-07.jpg:
  source: "Autore / istituzione"
  license: "CC BY 4.0"
  url: "https://…"
```

### 4.1 AI illustrations (monografia max 10, standard 3, scheda 2)

Write the prompts in `figures/illustrations.yaml`, not in the chapter file:

```yaml
style: netter
model: auto
aspect_ratio: "4:3"
items:
  - id: fig-12
    file: figures/fig-12.png
    internal_caption: "Alveolo e rete capillare"
    caption: >
      Anatomia delle vie aeree e dell'unità alveolare; il dettaglio mostra la
      barriera alveolo-capillare e il rapporto con i capillari.
    prompt: >
      Coronal section of the right lung and bronchial tree, with a detail of
      the alveolus and its capillary network.
```

`internal_caption` is the short line rendered **inside** the image (≤90
characters, in the book language). `caption` is the fuller caption below the
image, which expands the internal line with detail; the `.illustration`
Markdown alt/caption is that expanded text.

The expanded caption must **decode** the image, not restate its title. Name the
panels, structures, steps or mechanisms in order; a caption that says only
“Mechanisms of anti-osteoporosis drugs” leaves the figure mute. If the image
has four panels, the caption maps all four.

Generate with `illustrate.py`; then reference the PNG as a normal figure, with
the `.illustration` class and an explicit credit:

```markdown
![Anatomia delle vie aeree e dell'unità alveolare.](figures/fig-12.png){#fig-12 .illustration data-credit="Illustrazione originale generata con FLUX (AI); non è un'immagine clinica."}
```

`credits.yaml` gets a machine-written entry:

```yaml
fig-12.png:
  kind: illustration
  generated_by: ai
  source: "Original AI illustration generated with … via OpenRouter"
  license: "Original model output. …"
  model: "black-forest-labs/flux-3-image-klein"
  style: netter
  prompt: "…"
  internal_caption: "Alveolo e rete capillare"
  cost_usd: 0.009
  reviewed_against_text: true
```

Rules:

- Caps: 10 AI illustrations for a monografia, 3 for a standard entry, 2 for a
  scheda. The script refuses more and `validate.py` treats more as an error.
- Never use an AI illustration as a radiograph, a histology slide, a patient
  photograph or evidence. Keep licensed instrumental images separate.
- Exactly one short explanatory caption inside the image (`internal_caption`),
  composited by `illustrate.py` into a clean bottom band so it stays legible;
  the Markdown caption below expands it. No other labels, arrows or letters.
- Set `reviewed_against_text: true` only after checking the anatomy against
  the text and a standard reference, and after checking the in-image caption
  for legibility and spelling.

### 4.2 Instrumental images (RX, CT, MRI, DXA, echocardiography)

A monografia includes **6–10 licensed instrumental images** by default (2–3
for a standard entry, 1–2 for a scheda). They are clinical images, separate
from AI illustrations, and each needs a verified licence and credit.

```markdown
![RX del torace, proiezione laterale: consolidamento lobare inferiore destro.](figures/rx-01.jpg){#fig-rx-01 .clinical data-credit="Fonte: Autori, CC BY 4.0."}
```

`figures/credits.yaml` must carry source, licence and URL:

```yaml
rx-01.jpg:
  source: "Authors. Title. Journal. Year;Volume(Issue):Pages."
  license: "CC BY 4.0"
  url: "https://doi.org/…"
```

Rules:

- Verify the licence on the source page (PMC `license_code`, Wikimedia file
  page, CDC/NIH/NCI terms); prefer CC BY, CC BY-SA or CC0/public domain.
- No patient-identifiable data; caption modality, side/level, finding and
  clinical context; cite the source article in the text.
- Compose an A/B/C plate when several modalities share one caption.
- Never substitute an AI illustration for an instrumental image.

### 4.3 Caption metadata for every figure

Fill `figures/captions.yaml`, keyed by figure id, for all figure types (AI,
clinical, SVG, charts, plates):

```yaml
fig-06:
  type: mechanistic
  panels:
    A: "Bisfosfonati: inibizione dell'osteoclasta"
    B: "Denosumab: blocco di RANKL"
    C: "PTH analoghi: stimolazione degli osteoblasti"
    D: "Romosozumab: blocco della sclerostina"
  key_terms: ["osteoclasta", "RANKL", "denosumab", "sclerostina", "osteoblasta"]
  take_home: "La scelta del farmaco dipende dal rischio e dal meccanismo."
```

- `type` — anatomical, mechanistic, comparative, topographic, clinical,
  algorithm, timeline, chart, plate, diagram.
- `panels` — optional A/B/C/D map; every letter must appear in the caption.
- `key_terms` — specific terms the caption should use (at least three).
- `take_home` — one sentence with the clinical implication.
- `modality` — required for clinical images (DXA, RX, CT, MRI, echo, …).

`illustrate.py` composites A/B/C/D labels and a short legend for AI images.
`caption_lint.py` (also run by `validate.py`) enforces the caption contract:
minimum length by type, panel mapping, key terms, take-home and no
generic-only captions.

## 5. Tables

GFM pipe tables, followed by a caption line:

```markdown
| Farmaco | Dose adulto | Via | Note |
|---|---|---|---|
| Amoxicillina | 1 g | OS | ogni 8 h |
| Ceftriaxone | 2 g | EV | ogni 24 h |

: Terapia empirica iniziale della CAP ambulatoriale. {#tab-03}
```

- The caption line starts with `: ` immediately after the table (blank lines
  allowed).
- `{#tab-…}` — required for numbered tables and cross-references.
- Captions are rendered above the table as **Tabella N — …**.
- For wide tables, keep columns short and use a `dose` callout for caveats.
- Avoid merged cells (GFM does not support them); split the table or use a
  figure instead.

## 6. Citations

```markdown
La CAP è una delle principali cause di ospedalizzazione [@idsa2019; @who2023].
```

- `references.yaml` supplies the record; the builder numbers by first citation.
- Multiple keys: separate with `;` inside one bracket.
- Page numbers: `[@idsa2019, p. 12]` — the key is extracted, the locator is
  ignored by the builder (keep it for the reader only if you also put it in the
  sentence; otherwise omit).
- Unresolved key = validation error.

## 7. Cross-references

```markdown
Come mostrato in @fig-02 e nella @tab-03, la diagnosi si basa su…
Si veda anche la @sec-diagnosi.
```

- `@fig-ID`, `@tab-ID`, `@sec-ID` become linked labels (**Fig. 2**,
  **Tabella 3**, section title).
- References to chapters: `@ch-slug` becomes a link to the chapter title.

## 8. Footnotes

Standard Markdown footnotes work and are rendered per chapter:

```markdown
Il segno è descritto in letteratura.[^1]

[^1]: Fonte primaria: …
```

Prefer inline citations for evidence; use footnotes for editorial notes.

## 9. Emphasis, lists, quotes

- `**bold**` for key terms; `*italic*` for Latin terms and emphasis.
- Use `-` lists and `1.` lists; nest with two spaces.
- Blockquotes for historical or guideline quotations; keep them short and cite.
- Inline code for formulas, scores or exact strings: `` `CURB-65` ``.
- Do not use raw HTML unless the validator explicitly allows it; the builder
  sanitizes unknown blocks.

## 10. Front matter chapter

`content/00-frontmatter.md` is a normal chapter with `kind: frontmatter` and
`number: 0`. Recommended sections:

- **Come usare quest'opera**
- **Metodo e gradi dell'evidenza**
- **Abbreviazioni**
- **Avvertenza**
- **Conflitti di interesse**

The builder prepends a generated title page, so do not repeat the book title as
a heading in this file.

## 11. References file

See `references/medical-evidence.md` for verification rules and the full record
schema. Minimal record:

```yaml
- key: who2023
  type: guideline
  authors: "World Health Organization"
  title: "…"
  year: 2023
  url: "https://…"
```

## 12. Complete example

```markdown
---
title: "Polmonite acquisita in comunità"
slug: "cap"
part: "Parte II — Forme cliniche"
summary: "Diagnosi, stratificazione e terapia della CAP dell'adulto."
---

## Punti chiave

- La diagnosi è clinico-radiologica; la radiografia del torace resta il primo
  esame nell'ambulatorio e in pronto soccorso [@idsa2019].
- La stratificazione con CURB-65 o PSI guida il sito di cura [@idsa2019].

::: callout danger "Red flags"
SpO₂ < 90% in aria ambiente, ipotensione, alterazione dello stato mentale,
FR > 30/min.
:::

## Diagnosi {#sec-diagnosi}

### Imaging

La radiografia del torace mostra un infiltrato nuovo…

![Algoritmo diagnostico della CAP.](figures/fig-02.svg){#fig-02 .diagram}

## Trattamento {#sec-trattamento}

| Farmaco | Dose adulto | Note |
|---|---|---|
| Amoxicillina | 1 g ogni 8 h | prima scelta, paziente ambulatoriale |
| Ceftriaxone | 2 g/die EV | ricovero, associazione con macrolide |

: Terapia empirica della CAP dell'adulto. {#tab-03}

Come mostrato in @tab-03, la scelta dipende dal sito di cura e dalle
comorbilità [@idsa2019].
```
