---
name: medical-encyclopedia
description: "Create encyclopedic medical entries and multi-chapter treatises on demand — diagnosis, treatment, pathophysiology, epidemiology, prevention, special populations — with original SVG diagrams, tables, plates, licensed instrumental images, evidence grading and verified references, exportable as a single-file HTML book, a multi-page HTML site, Markdown + images, EPUB, and an optional PDF with detailed bookmarks. Use when the user asks for a medical encyclopedia entry, disease monograph, clinical treatise, medical handbook chapter, patient-education guide, or a structured document on a medical topic — in Italian or English — e.g. 'voce enciclopedica sulla polmonite', 'trattato su diagnosi e trattamento', 'monografia medica', 'capitolo di manuale', 'con disegni, tavole e diagrammi', 'export HTML/EPUB/Markdown/PDF'."
---

# Medical Encyclopedia

Produce a **substantive, evidence-based, citable** medical entry or treatise, then
build it into four core deliverables plus an optional PDF from one source:

| Format | Output | Use |
|---|---|---|
| Monolithic HTML | `build/book.html` | one self-contained file, printable, shareable |
| HTML site | `build/site/` | browsable multi-page reference with sidebar and search |
| Markdown + images | `build/markdown/` | editing, reuse, CMS import |
| EPUB | `build/book.epub` | e-readers, tablets, offline |
| PDF (optional) | `build/book.pdf` | print, with detailed PDF bookmarks |

The unit of work is a **book project** with a fixed structure (see §3). Never
write the whole treatise in one response: scaffold, research, draft chapter by
chapter, render figures, validate, build.

---

## 1. Non-negotiable rules

1. **This is educational reference material, not medical advice.** Every output
   must carry the disclaimer from `book.yaml` (or the default below) on the
   title page, in the front matter, and in the site footer. Never phrase content
   as instructions for a specific patient. For lay audiences, add "consult a
   clinician" at decision points.
2. **No invented evidence.** Every factual claim about diagnosis, treatment,
   prognosis or epidemiology must be traceable to a reference in
   `references.yaml`, with a real PMID, DOI, ISBN or URL. Never fabricate a
   citation, a trial result, a guideline recommendation or a drug dose. If a
   fact cannot be verified, write "dati limitati" and say why.
3. **Verify references before shipping.** Use PubMed/PMC E-utilities to confirm
   PMID/DOI/title/year. A reference without a verifiable identifier is a
   warning, not a citation.
4. **Drug doses are high-risk.** Give doses only from a cited guideline, label
   or formulary. State the population, route, frequency, duration, renal/hepatic
   adjustment and key interactions. Mark off-label uses explicitly. Never
   compute a dose for an individual patient.
5. **Do not reproduce copyrighted text or images.** Synthesize in original
   prose with attribution. Do not copy Merck Manual, UpToDate, or any
   all-rights-reserved source. PMC content is reusable only under its
   article-level licence (prefer CC BY / CC BY-SA / CC0 / public domain;
   exclude ND; exclude NC for commercial outputs).
6. **Do not fabricate clinical images.** No invented radiographs, histology,
   photographs or patient images. Generate original **schematic SVG** diagrams
   (flowcharts, pathways, timelines, forest plots, charts). For clinical entries,
   add **2–3 licensed instrumental images** (RX/CT/MRI/echocardiography) from
   verifiable open sources, in addition to the diagrams; if none can be
   licensed, say so explicitly and mark the entry as incomplete. Record source
   and licence in `figures/credits.yaml`.
7. **State the evidence date.** Put a cut-off date in `book.yaml` and in the
   front matter ("Letteratura consultata fino al …"). Guidelines change.
8. **Separate evidence from opinion.** Mark controversies, weak evidence and
   expert consensus. Use the grading scheme in `references/medical-evidence.md`.
9. **Respect privacy.** No patient-identifiable data, no institutional names
   unless public and relevant.
10. **The build must pass validation.** Run `validate.py` and `check_epub.py`;
    fix errors, not warnings blindly.

Default disclaimer (edit per project):

> Quest'opera è materiale educativo e di riferimento. Non sostituisce il
> giudizio clinico, le linee guida locali, il foglietto illustrativo o la
> consulenza di un professionista sanitario. Le dosi e le indicazioni vanno
> verificate sulla fonte primaria e adattate al singolo paziente.

---

## 2. Intake

Extract or infer, and state your assumptions in one short block:

- **Topic** and scope boundaries (e.g. "polmoniti dell'adulto, esclusa TB").
- **Language** — default to the user's language; Italian and English are fully
  supported by the templates.
- **Audience** — `clinician` (default for treatises), `student`, `patient`.
- **Profile** — `entry` (single monograph) or `treatise` (multi-chapter book).
- **Length** — `brief` (~8–15 pp), `standard` (~30–60 pp), `treatise`
  (150–400 pp). If the user says "trattato", "300 pagine", "manuale", choose
  `treatise`; if "voce", "scheda", "monografia breve", choose `entry`.
- **Jurisdiction** — IT/EU, US, UK, international. Affects drug availability,
  vaccination schedules and guideline choice. Default: international with
  European notes.
- **Formats** — default all four.
- **Date cut-off** — default today.

Do not ask a long questionnaire. If the request is actionable, proceed with
defaults and say what you assumed. Ask only when the topic is ambiguous enough
to change the research plan (e.g. "polmonite" in a 300-page treatise: adult?
pediatric? all?). For a treatise, present the outline and wait for confirmation
before drafting 100k words.

---

## 3. Project layout

Create a project directory (default `./<topic-slug>/`):

```
<project>/
├── book.yaml                 # metadata, profile, length, language, theme
├── content/
│   ├── 00-frontmatter.md     # how to use, methods, abbreviations, disclaimer
│   ├── 01-....md
│   └── ...
├── figures/                  # .svg (preferred), .png, .jpg
│   └── credits.yaml          # source + licence for every non-original image
├── references.yaml           # verified bibliographic records
└── build/                    # generated; never edit by hand
```

Scaffold with:

```bash
python3 ~/.claude/skills/medical-encyclopedia/scripts/new_book.py \
  "Polmoniti: diagnosi e trattamento" \
  --author "Autore" --lang it --profile treatise --length treatise --out ./polmoniti
```

Then edit `book.yaml`, `content/`, `references.yaml`, `figures/`.

**Filename order is reading order.** Use `00-`, `01-`, … prefixes. Chapter
metadata may add `part:` to group chapters in the table of contents.

---

## 4. Workflow

### Step 0 — preflight

```bash
python3 -c "import markdown, yaml; print('ok')"
```

If a module is missing, install it (`python3 -m pip install --user markdown pyyaml`)
or tell the user the exact command. Pillow is optional (cover generation only).
For the optional bookmarked PDF, check `chromium` (or Chrome), `pdftotext` and
`gs`; if one is missing, use the HTML print dialog or install the tool.

### Step 1 — research plan

For each chapter, write 1–3 answerable clinical questions (PICO style). Build a
search log you can put in the front matter:

- Guidelines: society and year (e.g. ATS/IDSA, NICE, WHO, ERS, ESCMID).
- Systematic reviews / meta-analyses (Cochrane, PubMed `systematic review[pt]`).
- Landmark RCTs and large cohorts.
- Epidemiology: WHO, GBD, ECDC, national registries.
- Regulatory: FDA/EMA labels for doses and contraindications.

Use the commands in `references/medical-evidence.md`. Record PMID/DOI in
`references.yaml` **as you go**, not at the end.

### Step 2 — outline and budget

Write the outline with a word budget per chapter and a figure/table plan:

| Chapter | Words | Figures | Tables |
|---|---:|---:|---:|
| 01 Definition, epidemiology | 8,000 | 2 | 3 |
| 02 Etiology, microbiology | 9,000 | 2 | 4 |
| … | … | … | … |

For `treatise`, target ~350 words per printed page; 300 pages ≈ 105,000 words
of body text plus tables, figures and references. If the budget is below the
requested page count, expand sections rather than padding prose.

### Step 3 — draft, chapter by chapter

Follow the content contract in §5. Write in original prose. Cite inline with
`[@key]`. Use `##` for sections (the chapter title is the `#` supplied by the
build), `###` for subsections.

Every clinical chapter must contain, at minimum:

- **Punti chiave / Key points** — 5–7 bullets, each a claim with a citation.
- **Red flags** — a `danger` callout.
- **Diagnosis** — including differential and a diagnostic algorithm (figure).
- **Treatment** — including a dosing table with caveats and monitoring.
- **When to refer / admit** — explicit criteria.
- **References** — inline citations resolved automatically.

### Step 4 — figures and tables

- Figures: author a YAML spec and render with `svgkit.py` (see §6), or write
  SVG directly for custom anatomical schematics. Every figure needs an `id`,
  alt text, caption and (if not original) a credit.
- Instrumental images: 1–2 in a scheda, 2–3 in a standard entry, 6–10 in a
  monograph. Prefer a single three-panel plate (e.g. MRI + echo + CT) to keep
  the page budget. Use only CC BY/CC0/public-domain images with recorded credit.
- Tables: GFM pipe tables with a caption line `: Caption {#tab-id}`.
- Plates: add `{.plate}` to a figure for a full-width "tavola".
- Never stretch a low-content table into a figure. Never use a photo where a
  schematic is clearer.

### Step 5 — references

Populate `references.yaml` with verified records. Run the validator; it checks
that every `[@key]` resolves, every reference is cited (warning), and every
record has an identifier.

### Step 6 — validate

```bash
python3 ~/.claude/skills/medical-encyclopedia/scripts/validate.py ./polmoniti
```

Fix **errors**. Warnings are editorial decisions: missing optional sections,
uncited references, short chapters, raster images without credits.

### Step 7 — build

```bash
python3 ~/.claude/skills/medical-encyclopedia/scripts/build.py ./polmoniti \
  --formats all
```

Outputs:

```
build/book.html          # monolithic
build/site/index.html    # multi-page site
build/markdown/book.md   # Markdown + figures/
build/book.epub          # EPUB 3
build/book.pdf           # optional: A4 print with detailed bookmarks
```

Optional PDF with detailed bookmarks (requires chromium, pdftotext, ghostscript):

```bash
python3 ~/.claude/skills/medical-encyclopedia/scripts/pdf_bookmarks.py ./polmoniti \
  --html build/book.html --out build/book.pdf
```

Build one format while iterating (`--formats html`), all at the end.

### Step 8 — quality gate

- `validate.py` exits 0.
- `python3 ~/.claude/skills/medical-encyclopedia/scripts/check_epub.py build/book.epub` exits 0.
- If a PDF is produced, open its bookmark panel: chapters and sections must be
  present (the script prints the number of outline entries).
- Open `build/book.html` and `build/site/index.html`; check TOC, figures,
  tables, citations, dark mode, mobile width, print preview.
- Confirm the disclaimer appears in title page, front matter and footer.
- Confirm page estimate meets the requested length; if not, expand.
- Report output paths, word count, estimated pages, figure/table counts, and
  any unresolved warnings.

---

## 5. Content contract

### 5.1 Single entry (`profile: entry`)

Use these sections, in this order, adapting names to the language:

1. **Sintesi / Abstract** — 150–250 words.
2. **Punti chiave / Key points** — 6–10 bullets.
3. **Definizione e inquadramento** — classification, ICD/CIM, scope.
4. **Epidemiologia e impatto** — incidence, prevalence, mortality, burden,
   risk groups, geography, temporal trends.
5. **Eziologia e fattori di rischio** — agents, host, environment, exposures.
6. **Fisiopatologia e anatomia patologica** — mechanism, figures.
7. **Presentazione clinica** — history, examination, atypical presentations,
   red flags.
8. **Diagnosi** — criteria, differential, laboratory, imaging, microbiology,
   scores, algorithm, pitfalls.
9. **Trattamento** — goals, supportive care, antimicrobials/other drugs with a
   dosing table, procedures, monitoring, duration, de-escalation, failure.
10. **Prevenzione** — vaccination, prophylaxis, infection control, lifestyle.
11. **Prognosi e complicanze** — natural history, predictors, follow-up.
12. **Popolazioni speciali** — pregnancy, children, elderly, immunocompromised,
    renal/hepatic impairment.
13. **Controversie e lacune di evidenza** — what is uncertain and why.
14. **Educazione del paziente / FAQ** — plain language.
15. **Riferimenti** — generated.

### 5.2 Treatise (`profile: treatise`)

Front matter carries the book-level apparatus:

- Title page (generated), preface, how to use, evidence methods and grading,
  abbreviations, scope and exclusions, disclaimer, conflicts of interest.
- Chapters are subtopics, each with a chapter summary and key points.
- A final "Sintesi e prospettive" chapter is strongly recommended.
- Cross-reference related chapters with `@sec-...`, `@fig-...`, `@tab-...`,
  `@ch-...`.

Every chapter must still be a self-contained encyclopedic entry: a reader who
lands on it should get definition, context, diagnosis, treatment and references.

### 5.3 Evidence grading

Use a simple, explicit scheme (details in `references/medical-evidence.md`):

- **Forza**: forte / condizionale.
- **Qualità**: alta / moderata / bassa / molto bassa.
- Label recommendations in text: *raccomandazione forte, qualità moderata*.
- Distinguish guideline recommendation, meta-analysis, RCT, observational
  evidence and expert opinion.

---

## 6. Figures, tables, diagrams

### 6.1 Figure spec + renderer

```bash
python3 ~/.claude/skills/medical-encyclopedia/scripts/svgkit.py spec.yaml \
  -o figures/fig-01.svg
```

Supported `type` values:

- `flow` — diagnostic or treatment algorithm (nodes, decisions, arrows).
- `layers` — pathophysiology / risk-factor layers.
- `timeline` — natural history, treatment course, diagnostic window.
- `bars` — incidence, mortality, adherence, comparative values.
- `line` — trends over time, multiple series.
- `forest` — effect sizes with confidence intervals.

Spec examples live in `assets/templates/figure-*.yaml`. The renderer produces
accessible SVG (`<title>`, `<desc>`, `role="img"`), uses CSS-variable colours
with fallbacks, and needs no external libraries.

### 6.2 In-content syntax

Figure:

```markdown
![Rapporto tra esposizione, danno alveolare e risposta infiammatoria.](figures/fig-02.svg){#fig-02 .diagram data-credit="Originale."}
```

Table:

```markdown
| Farmaco | Dose adulto | Note |
|---|---|---|
| … | … | … |

: Terapia empirica iniziale. {#tab-03}
```

Callouts:

```markdown
::: callout danger "Red flags"
Dispnea a riposo, cianosi, SpO₂ < 90%, instabilità emodinamica.
:::
```

Kinds: `note`, `tip`, `warning`, `danger`, `evidence`, `dose`, `key`.

Cross-references: `@fig-02`, `@tab-03`, `@sec-diagnosi`, `@ch-prefazione`.

Citations: `[@key]` or `[@key1; @key2]`.

Plates: add `{.plate}` to a figure for a full-width plate. Tables are already
full-width and break-safe; keep a normal captioned table, or split a very wide
table into two.

### 6.3 Figure rules

- One idea per figure. If it needs a paragraph to explain, split it.
- Label axes, units, sample sizes and sources.
- Use colour + shape/label, never colour alone.
- Do not put a caption inside the SVG and in Markdown; Markdown owns the
  caption and numbering. The SVG keeps `<title>`/`<desc>` for accessibility.
- For forest plots, always show the null line, the CI, and the model
  (fixed/random) in the caption.
- For algorithms, every decision node has labelled outgoing edges; every
  terminal node says what to do.

### 6.4 Instrumental images (RX, CT, MRI, echocardiography)

Clinical entries need real instrumental images, not only schematics. Source them
from verifiable open-access publications or public-domain collections:

- **PMC Open Access**: case reports with imaging; verify `license_code` in the
  S3 JSON (prefer `CC BY`; `CC BY-NC` only for non-commercial; avoid `ND`).
  Download the figure from the article's `PMCxxxx.1/` prefix and record the
  article DOI/PMID.
- **Wikimedia Commons**: prefer CC BY / CC BY-SA / CC0; check the file page.
- **CDC PHIL / NIH / NCI**: often public domain; credit the institution.
- **Radiopaedia**: CC BY-NC-SA; acceptable only for non-commercial outputs and
  with share-alike compliance; avoid for an all-rights-reserved book.

Rules:

- Never invent a radiograph, CT, MRI or echo; never use a patient-identifiable
  image.
- Caption every image with modality, finding, side/level and the clinical
  context; add the attribution in the caption and in `figures/credits.yaml`.
- Crop/annotate only if the licence allows derivative works; keep the original
  credit.
- Prefer a three-panel plate (`A/B/C`) when space is tight: one caption, three
  modalities, one page.
- Add the source article to `references.yaml` and cite it in the text.

---

## 7. References

`references.yaml` is a list:

```yaml
- key: idsa2019
  type: guideline
  authors: "Metlay JP; Waterer GW; Long AC; et al."
  title: "Diagnosis and Treatment of Adults with Community-acquired Pneumonia"
  journal: "Am J Respir Crit Care Med"
  year: 2019
  volume: "200"
  issue: "7"
  pages: "e45-e67"
  doi: "10.1164/rccm.201908-1581ST"
  pmid: "31573350"
```

Required: `key`, `title`, `year`, and at least one of `doi`, `pmid`, `isbn`,
`url`. `authors` and `journal` are strongly recommended. The builder numbers
references in order of first citation (Vancouver style) and generates the
references chapter.

Never put a reference in the YAML that you have not verified. If the user
provides a bibliography, verify it before use.

---

## 8. Build details

`build.py` reads `book.yaml`, discovers `content/*.md` in filename order,
parses front matter, numbers figures/tables/citations, resolves cross-references,
and writes the selected formats.

Useful flags:

```bash
--formats html,site,md,epub   # comma-separated; default all
--out build                  # output directory
--no-cover                   # skip cover generation
```

The build never mutates source files. Generated Markdown is a rendering, not a
replacement for `content/`.

### `book.yaml` essentials

```yaml
title: "Polmoniti: diagnosi e trattamento"
subtitle: "Trattato enciclopedico"
authors: ["Nome Cognome"]
edition: "1.0"
date: "2026-12-05"
literature_cutoff: "2026-12-05"
language: it
profile: treatise          # entry | treatise
length: monograph          # brief | standard | monograph | treatise
target_pages: 80           # optional page target; drives validation
imaging: required          # required | optional
imaging_count: 6           # number of instrumental images (for validation)
audience: clinician        # clinician | student | patient
jurisdiction: "IT/EU"
publisher: ""
license: "© 2026 Nome Cognome. Tutti i diritti riservati."
description: "..."
accent: "#0b6e69"
disclaimer: "..."
# cover: "figures/cover.png"   # optional; otherwise generated
```

---

## 9. Three entry dimensions

Use the smallest dimension that answers the reader's question. Full project
plans are in `references/entry-dimensions.md`; `scripts/plan.py` prints the
budget.

| | **Scheda sinottica** | **Voce standard** | **Monografia didattica** |
|---|---:|---:|---:|
| Pages (A4) | 8–12 | 20–30 | 60–100 |
| Body words | 2,500–4,000 | 6,000–10,000 | 25,000–35,000 |
| Tables | 2–3 | 5–7 | 12–18 |
| Diagrams (SVG) | 2–3 | 4–6 | 10–15 |
| Graphs | 0–1 | 1–3 | 4–8 |
| Instrumental images | 1–2 | 2–3 | 6–10 |
| References | 8–12 | 20–30 | 50–80 |
| Chapters | 1 | 1 (or 2–3) | 8–12 |
| Reviewers | 1 | 1–2 | 3+ |

Pages are estimated at 350 words/page for body text; figures and tables add
pages. The build reports both a text-only and a visual estimate. Do not pad
with repetition: expand pathophysiology, evidence tables, special populations,
and worked diagnostic reasoning instead.

---

## 10. Failure modes to avoid

- **The stub treatise**: 20 chapters of 500 words. Fix by budgeting and
  drafting one chapter per pass, checking word count as you go.
- **Citation theatre**: references that exist but do not support the sentence.
  Fix by citing at claim level, not section level.
- **Dose hallucination**: a plausible regimen with no source. Fix by citing the
  label/guideline and marking uncertainties.
- **Copyright paste**: long passages matching a source. Fix by synthesizing and
  citing; run a spot-check for verbatim runs.
- **Decorative figures**: boxes and arrows that repeat the text. Fix by
  designing figures that show a mechanism, decision or quantitative result.
- **Broken exports**: HTML links that work only in one format. Fix by using the
  canonical site links and letting the builder rewrite them.
- **Silent licence violation**: using an NC-ND article in a commercial book.
  Fix by recording licence per figure/reference and filtering.

---

## 11. Reference documents

Read these when you need detail:

- `references/content-schema.md` — full Markdown syntax and examples.
- `references/medical-evidence.md` — search protocol, grading, dosing and
  licensing rules.
- `references/design-system.md` — palette, typography, layout, SVG style.
- `references/entry-dimensions.md` — the three sizes, budgets and project phases.
- `references/export-formats.md` — what each output contains and how to check it.
