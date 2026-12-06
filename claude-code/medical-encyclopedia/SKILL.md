---
name: medical-encyclopedia
description: "Create encyclopedic medical entries and treatises — diagnosis, treatment, pathophysiology, epidemiology, prevention, special populations — with SVG diagrams, up to ten Netter-inspired illustrations for a monograph (each with an in-image caption), 6–10 licensed instrumental images, 25,000+ words by default, tables, evidence grading and verified references. The full monografia is always produced first and is the source; standard and scheda are derived on request. Every HTML page has a collapsible left navigation sidebar; outputs deploy as monolithic HTML, site zip, Markdown+images zip, EPUB and PDF under home/<entry>/<document-type>/. Use for a medical encyclopedia entry, disease monograph, clinical treatise, handbook chapter or patient guide — in Italian or English — e.g. 'voce enciclopedica sulla polmonite', 'monografia medica', 'trattato su diagnosi e trattamento', 'con disegni e tavole', 'export HTML/EPUB/PDF'."
---

# Medical Encyclopedia

Produce a **substantive, evidence-based, citable** medical work, then build it
into five deliverables from one source and publish them into a fixed delivery
tree.

**The full monografia is the default and always the first document.** Standard
and scheda are *derived* from the completed monografia on request (§4.5); never
research them from scratch or infer a smaller size silently.

| Format | Raw output | Delivery file |
|---|---|---|
| Monolithic HTML | `build/book.html` | `<entry>-<type>.html` |
| HTML site | `build/site/` + `build/site.zip` | `<entry>-<type>.site.zip` |
| Markdown + images | `build/markdown/` + `build/markdown.zip` | `<entry>-<type>.md.zip` |
| EPUB | `build/book.epub` | `<entry>-<type>.epub` |
| PDF | `build/book.pdf` | `<entry>-<type>.pdf` |

The unit of work is a **book project** with a fixed structure (see §3). Never
write the whole treatise in one response: scaffold, research, draft chapter by
chapter, render figures and illustrations, validate, build, deploy.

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
   (flowcharts, pathways, timelines, forest plots, charts). Add **licensed
   instrumental images** (RX/CT/MRI/DXA/echocardiography) from verifiable open
   sources — 1–2 for a scheda, 2–3 for a standard entry, **6–10 for a
   monografia** — in addition to the diagrams. **This is the default, not an
   optional extra:** sourcing and licence verification are part of the work.
   If none can be licensed, say so explicitly and mark the entry as incomplete.
   Record source, licence and URL in `figures/credits.yaml`.
   **AI illustrations are allowed but strictly bounded:** a **monografia may
   carry up to ten**, a standard entry three, a scheda two. They are original,
   Netter-inspired, generated with `illustrate.py` (see §6.5). They are
   educational illustrations of anatomy, physiology or pathophysiology —
   never evidence of a real patient finding, never a substitute for a
   radiograph, and never counted as an instrumental image. Every one must
   carry a short **explanatory caption inside the image** (`internal_caption`,
   ≤90 characters, rendered in the book language) whose full Markdown caption
   below the figure expands and clarifies it; it is captioned as original AI
   art and reviewed against the text (`reviewed_against_text: true`).
7. **State the evidence date.** Put a cut-off date in `book.yaml` and in the
   front matter ("Letteratura consultata fino al …"). Guidelines change.
8. **Separate evidence from opinion.** Mark controversies, weak evidence and
   expert consensus. Use the grading scheme in `references/medical-evidence.md`.
9. **Respect privacy.** No patient-identifiable data, no institutional names
   unless public and relevant.
10. **The build must pass validation.** Run `validate.py`, `check_epub.py` and
    `check_exports.py`; fix errors, not warnings blindly.
11. **The language is a gate, not a default.** Confirm Italian or English
    before research or drafting. The *format* is not a question: the full
    monografia is the default source; standard and scheda are derived later.
    **The default monografia is 25,000–35,000 words.** A first pass below
    ~25,000 words is a draft, not a deliverable: expand pathophysiology,
    evidence tables, special populations and worked reasoning until the floor
    is met. Do not deliver a shorter "test edition" unless the user asks for it.
12. **TOC parity is mandatory.** The HTML page sidebars, the detailed HTML
    index, the EPUB nav/NCX and the PDF outline must list the same chapters,
    sections and subsections (h2–h4). A figure missing its image while its
    caption remains is a release blocker, in EPUB and in PDF.
13. **Every HTML page carries the left navigation sidebar.** It lists chapters,
    sections and subsections, is collapsible/expandable by the reader, and uses
    a smaller type size than the body text. It must work from `file://` with no
    server and no network.

Default disclaimer (edit per project):

> Quest'opera è materiale educativo e di riferimento. Non sostituisce il
> giudizio clinico, le linee guida locali, il foglietto illustrativo o la
> consulenza di un professionista sanitario. Le dosi e le indicazioni vanno
> verificate sulla fonte primaria e adattate al singolo paziente.

For English outputs the builder uses the matching English disclaimer; if
`book.yaml` omits one, the language of the book decides, never the author's.

---

## 2. Intake — language and scope

**Before research, before scaffolding, before drafting**, establish the
language and the scope. Do not ask the user to choose a size: the **full
monografia is always produced first** and is the source of truth.

1. **Output language — Italian or English.** Ask with `AskUserQuestion` unless
   the user has already said it. Every output must be monolingual: body text,
   captions, callout titles, navigation, cover, EPUB metadata and generated
   file names (`riferimenti` vs `references`). Do not mix languages.
2. **Derived formats — optional, later.** If the user asks for a standard entry
   or a scheda, still write the full monografia first, then produce the shorter
   format *from it* with `derive.py` (§4.5). Do not start a second research
   project, do not scale the full text mechanically, and do not infer a request
   for a shorter format.
   - **Scheda sinottica** — 8–12 A4 pages, 2,500–4,000 words, 2–3 diagrams,
     1–2 instrumental images, up to 2 AI illustrations. Point-of-care handout.
   - **Voce enciclopedica standard** — 20–30 pages, 6,000–10,000 words, 4–6
     diagrams, 2–3 instrumental images, up to 3 AI illustrations.
   - **Monografia didattica** — 60–100 pages, 8–12 chapters, 25,000–35,000
     words, 10–15 diagrams, 6–10 instrumental images, up to 10 AI
     illustrations (the default and always generated).

   A 150–400-page treatise is **not a fourth dimension**: build it as an
   extended monografia (8–12 chapters, `profile: treatise`) and confirm the
   chapter outline before drafting.

Then extract or infer, and state your assumptions in one short block:

- **Topic** and scope boundaries (e.g. "polmoniti dell'adulto, esclusa TB").
- **Audience** — `clinician` (default for treatises), `student`, `patient`.
- **Profile** — `treatise` for the monografia; `entry` only for derived
  standard/scheda projects.
- **Length** — **25,000–35,000 words for the default monografia**, 6,000–10,000
  for a derived standard entry, 2,500–4,000 for a derived scheda. This is a
  floor, not an aspiration: a shorter text is still a draft.
- **Jurisdiction** — IT/EU, US, UK, international. Affects drug availability,
  vaccination schedules and guideline choice. Default: international with
  European notes.
- **Formats** — default all five (monolithic HTML, portable site + zip,
  Markdown + zip, EPUB, PDF). PDF needs `chromium`, `pdftotext` and `gs`; if a
  tool is missing the build warns and the other four are still delivered.
- **Illustrations** — 6–10 AI illustrations for a monografia (hard cap 10),
  1–3 for a standard entry (cap 3), 1–2 for a scheda (cap 2); `off` if the user
  asks.
- **Instrumental images** — **6–10 licensed RX/CT/MRI/DXA for a monografia**,
  2–3 for a standard entry, 1–2 for a scheda. Default: `imaging: required`.
  Source them from PMC Open Access, Wikimedia Commons, CDC PHIL/NIH/NCI,
  verify the licence, record credit and URL, and cite the source article. If
  none can be licensed, mark the entry incomplete; do not silently omit them.
- **Date cut-off** — default today.

Do not ask a long questionnaire. Ask only when the topic is ambiguous enough
to change the research plan (e.g. "polmonite" in a monografia: adult?
pediatric? all?). For a multi-chapter work, present the outline and wait for
confirmation before drafting 100k words.

---

## 3. Project layout

Create a project directory (default `./<topic-slug>/`):

```
<project>/                                  # source (editable)
├── book.yaml                 # metadata, profile, length, language, document type
├── content/
│   ├── 00-frontmatter.md     # how to use, methods, abbreviations, disclaimer
│   ├── 01-....md
│   └── ...
├── figures/                  # .svg (preferred), .png, .jpg
│   ├── credits.yaml          # source + licence for every non-original image
│   └── illustrations.yaml    # prompts for the AI illustrations
├── references.yaml           # verified bibliographic records
├── build/                    # raw generated formats; never edit by hand
└── deploy/                   # generated delivery tree; never edit by hand
```

The deployment tree is fixed and shared by every format of the same entry:

```
deploy/home/
└── <entry-slug>/                     # one folder per encyclopedia entry
    ├── <document-type>/              # scheda | standard | monografia
    │   ├── <entry>-<type>.html       # monolithic HTML
    │   ├── <entry>-<type>.site.zip   # portable HTML site
    │   ├── <entry>-<type>.md.zip     # Markdown + images
    │   ├── <entry>-<type>.epub
    │   └── <entry>-<type>.pdf
    ├── images/                       # images used by every document type
    └── assets-and-working.zip        # sources: content/, figures/, yaml, report
```

`build.py` writes both `build/` (raw) and `deploy/home/` (delivery). The
`assets-and-working.zip` archive is owned by the monografia; publishing a
derived standard/scheda into the same entry does not overwrite it.

Scaffold with:

```bash
python3 ~/.claude/skills/medical-encyclopedia/scripts/new_book.py \
  "Polmoniti: diagnosi e trattamento" \
  --author "Autore" --lang it --out ./polmoniti
```

`--dimension` defaults to `monografia`; use `--dimension standard|scheda` only
for a project you will populate by derivation (§4.5).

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
or tell the user the exact command. Pillow is strongly recommended: it
generates the cover, optimises illustrations and **composites the in-image
caption**. `illustrate.py` needs `pyyaml` and network access to OpenRouter. For
the bookmarked PDF, check `chromium` (or Chrome), `pdftotext` and `gs`; if one
is missing, the build warns and skips only the PDF. `check_exports.py` uses
`qpdf` and `pdfimages` when available for the deeper PDF checks.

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

| Chapter | Words | Diagrams | Illustrations | Tables |
|---|---:|---:|---:|---:|
| 01 Definition, epidemiology | 8,000 | 2 | 0–1 | 3 |
| 02 Etiology, microbiology | 9,000 | 2 | 1 | 4 |
| … | … | … | … | … |

For an extended monografia, target ~350 words per printed page; 300 pages ≈
105,000 words of body text plus tables, figures and references. **The default
monografia budget is 25,000–35,000 words:** write the per-chapter budgets so
their sum clears 25,000, and treat any first pass below that as a draft to
expand, not a deliverable. A monografia allows up to ten AI illustrations:
spend them on the concepts that most need a picture, not evenly. Plan **6–10
licensed instrumental images** as a first-class part of the figure budget, not
as a later add-on. A derived standard entry gets at most three AI illustrations
and 2–3 instrumental images; a scheda at most two and 1–2.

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

Track the running word count. At the end of Step 3 a monografia below **25,000
words** is incomplete: return to the chapters that can carry more mechanism,
evidence tables, special populations, worked diagnostic reasoning and
patient-education depth. Expand with substance, never with repetition.

### Step 4 — figures, illustrations and tables

- Diagrams: author a YAML spec and render with `svgkit.py` (see §6), or write
  SVG directly for custom anatomical schematics. Every figure needs an `id`,
  alt text, caption and (if not original) a credit.
- **AI illustrations (monografia ≤10, standard ≤3, scheda ≤2):** write
  `figures/illustrations.yaml` with one prompt and one short `internal_caption`
  per concept, then run `illustrate.py` (see §6.5). The script picks the
  cheapest 1K FLUX endpoint, composites the short internal caption into a clean
  band at the bottom of the image, saves PNGs and records model, prompt,
  internal caption, cost and licence in `figures/credits.yaml`. Review each
  image against the text and set `reviewed_against_text: true`.
- Captions: for every figure fill `figures/captions.yaml` (`type`, `panels`,
  `key_terms`, `take_home`) and write the external caption as a decode, not a
  title. Multi-panel images get A/B/C labels via `illustrate.py`; the caption
  maps every panel. See `references/caption-system.md`.
- Instrumental images: **6–10 in a monografia (default)**, 2–3 in a standard
  entry, 1–2 in a scheda. Prefer a single three-panel plate (e.g. MRI + echo +
  CT or DXA + RX + RM) to keep the page budget. Use only CC BY/CC BY-SA/CC0/
  public-domain images with recorded credit. Verify the licence on the source
  page or the PMC `license_code`, download the file, record source, licence and
  URL in `figures/credits.yaml`, and cite the source article in the text.
  These are **separate** from AI illustrations and are never replaced by them.
  If 6–10 cannot be licensed, say so explicitly and mark the entry incomplete.
- Tables: GFM pipe tables with a caption line `: Caption {#tab-id}`.
- Plates: add `{.plate}` to a figure for a full-width "tavola".
- Never stretch a low-content table into a figure. Never use a photo where a
  schematic is clearer. Never use an AI illustration where a real instrumental
  image is required.

### Step 4.5 — derive standard or scheda (only on request)

The monografia is finished and validated before any shorter format exists. To
produce a standard entry or a scheda, derive it from the monografia rather than
starting a new project:

```bash
python3 ~/.claude/skills/medical-encyclopedia/scripts/derive.py ./polmoniti \
  --to standard --out ./polmoniti-standard
python3 ~/.claude/skills/medical-encyclopedia/scripts/derive.py ./polmoniti \
  --to scheda --out ./polmoniti-scheda --mode scaffold
```

`derive.py` copies `references.yaml`, the figure files and the front matter,
adapts `book.yaml` (`dimension`, `document_type`, `target_pages`,
`illustration_max`, `derived_from`), trims the illustration credits to the
target cap, and writes `DERIVATION.md` with a section-by-section source map and
word budget. `--mode draft` (default) produces a buildable first-pass
condensation; `--mode scaffold` produces headings and a source map only.

Then **rewrite** the derived content: condense the monografia's prose, keep the
citation keys, and cut figures/tables to the target budget. A derived document
must read as an independent entry, never as truncated source text. Build and
deploy it with the same commands; its folder under `deploy/home/<entry>/` is
`standard` or `scheda`.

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

Outputs (raw):

```
build/book.html          # monolithic
build/site/index.html    # multi-page site (portable folder)
build/site.zip           # same site as a zip; unzip anywhere → index.html
build/markdown/book.md   # Markdown + figures/
build/markdown.zip       # Markdown + images as a portable zip
build/book.epub          # EPUB 3
build/book.pdf           # A4 print with detailed bookmarks
```

Outputs (delivery, default `deploy/home/`):

```
deploy/home/<entry>/monografia/<entry>-monografia.html
deploy/home/<entry>/monografia/<entry>-monografia.site.zip
deploy/home/<entry>/monografia/<entry>-monografia.md.zip
deploy/home/<entry>/monografia/<entry>-monografia.epub
deploy/home/<entry>/monografia/<entry>-monografia.pdf
deploy/home/<entry>/images/…
deploy/home/<entry>/assets-and-working.zip
```

The two zip files are part of the deliverable, not a convenience: a recipient
must be able to unpack `site.zip` or `markdown.zip` in any folder and open
`index.html` / `book.md` with no server, no absolute paths and no missing
assets.

The PDF is printed from the monolithic HTML and post-processed for bookmarks
(requires chromium, pdftotext, ghostscript). The build calls this
automatically when `pdf` is in `--formats` (it is part of `all`):

```bash
python3 ~/.claude/skills/medical-encyclopedia/scripts/pdf_bookmarks.py ./polmoniti \
  --html build/book.html --out build/book.pdf
```

Build one format while iterating (`--formats html`), all at the end. Use
`--no-deploy` to keep only `build/`, and `--deploy-home DIR` to publish into a
different web root.

### Step 8 — quality gate

- `validate.py` exits 0.
- `python3 ~/.claude/skills/medical-encyclopedia/scripts/check_epub.py build/book.epub` exits 0.
- `python3 ~/.claude/skills/medical-encyclopedia/scripts/check_exports.py .` exits 0:
  every source figure has an image in the EPUB and a rendered figure in the
  PDF; no figure may show only its caption.
- `python3 ~/.claude/skills/medical-encyclopedia/scripts/caption_lint.py .`
  exits 0 (it also runs inside `validate.py`): no empty or generic captions,
  every panel mapped, key terms and take-home present.
- **TOC parity:** the HTML sidebar, detailed HTML index, EPUB nav/NCX and PDF
  outline list the same chapters, sections and subsections (h2–h4). Compare
  their counts; the PDF script prints the outline total.
- Open `build/book.html` and `build/site/index.html`; check TOC, figures,
  tables, citations, dark mode, mobile width, print preview, and the
  collapse/expand control of the left sidebar on both desktop and phone width.
- Unzip `build/site.zip` and `build/markdown.zip` into a fresh folder and open
  them: every link, stylesheet and image must resolve from `file://`.
- **Word count:** the monografia has at least **25,000 words** (target
  25,000–35,000). If it is below, expand the chapters before release; a
  shorter text is a draft, not the deliverable.
- **Instrumental images:** a monografia has **6–10 licensed** RX/CT/MRI/DXA
  images (2–3 standard, 1–2 scheda), each with source, licence and URL in
  `figures/credits.yaml` and the source article cited in the text. If any are
  missing and cannot be licensed, mark the entry incomplete.
- Count AI illustrations against the dimension cap (monografia 10, standard 3,
  scheda 2). Each needs `.illustration`, an explicit credit, a legible
  `internal_caption` inside the image, and `reviewed_against_text: true`;
  confirm none is used as an instrumental image.
- Inspect `deploy/home/<entry>/`: the `<document-type>/` folder holds exactly
  the five named deliverables, `images/` holds the figure files, and
  `assets-and-working.zip` unpacks to the sources.
- If the Hallmark skill is installed, run its `sloplint` on `build/site`
  (`--genre editorial`), fix every `FAIL`, and record the intentional `REFLEX`
  waivers in `references/design-system.md` §9.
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

Kinds: `note`, `tip`, `warning`, `danger`, `evidence`, `dose`, `key`, `quote`
(attributed quotation in its own gold box), `aside` (an *inciso* in a quieter
box). Markdown `>` blockquotes also render as a box.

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
- Captions follow `references/caption-system.md`: internal anchor, external
  decode, take-home, panel map. A caption that only restates the title fails
  `caption_lint.py`.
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

### 6.5 Original AI illustrations (Netter-inspired; monografia max 10)

These are **original didactic illustrations** of anatomy, physiology,
pathophysiology or a therapeutic mechanism. They are not photographs, not
radiographs and not evidence. Use them where a reader must see a structure or a
mechanism that prose and schematic SVG cannot carry.

**Style contract.** The house style is "netter": gouache and watercolour on
warm ivory paper, precise anatomical linework, soft dimensional shading,
restrained terracotta / ochre / olive / muted-blue palette, clean composition,
generous negative space. The script injects the full style envelope; prompts
describe only the **one concept** to depict.

**Generation.** The OpenRouter key lives in `~/openru.txt` (or
`$OPENROUTER_API_KEY`). Only the 1K tier is used: it is the cheapest tier and
plenty for web/EPUB. `model: auto` compares the live 1K price of FLUX 3 Image
Klein and FLUX 3.1 Image and picks the cheaper endpoint; on 2026-12-06 that was
FLUX 3.1 low at USD 0.0075 per image vs Klein at USD 0.009. Pin `klein`, `3.1`,
`3.1-high` or a full model id when reproducibility matters.

**Placement.** An illustration must be tied to a specific passage in the
treatise: it appears in the section that explains the structure or mechanism,
and the sentence before it (or the caption) makes the link explicit. Do not
collect illustrations in a gallery or use one as decoration.

Every illustration carries **two captions**:

- `internal_caption` — one short line (≤90 characters) rendered **inside the
  image**, in the book language. `illustrate.py` composites it with Pillow into
  a clean bottom band, so it is legible and language-correct instead of relying
  on the image model to draw text. It is the brief explanatory label the reader
  sees without scrolling to the caption.
- `caption` — the full caption **below** the image, which expands the internal
  line with anatomical or mechanistic detail and the AI credit.

The builder renders the internal line first in the figure caption, followed by
the expanded caption, so the text under the image always carries both.

**The caption must decode the image.** A caption that merely restates the title
(“Mechanisms of anti-osteoporosis drugs”) is not acceptable: it leaves the
figure mute. Name the panels, structures, steps or mechanisms shown, in order,
so a reader can decode the figure without guessing. If the image has four
panels, the caption maps all four; if it shows a sequence, the caption follows
the sequence. The internal line stays short; the expanded caption carries the
explanation.

**Caption contract.** Every figure needs an internal anchor, an external decode
and a take-home sentence; multi-panel images get programmatic A/B/C labels and
a panel-by-panel map. The full rules, budgets and templates for all figure
types are in `references/caption-system.md`. `caption_lint.py` (also run by
`validate.py`) enforces minimum length, panel mapping, key terms and take-home.
A caption that only restates the title fails.

```yaml
# figures/illustrations.yaml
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

```bash
python3 ~/.claude/skills/medical-encyclopedia/scripts/illustrate.py ./polmoniti
python3 ~/.claude/skills/medical-encyclopedia/scripts/illustrate.py ./polmoniti --dry-run
python3 ~/.claude/skills/medical-encyclopedia/scripts/illustrate.py ./polmoniti --only fig-12 --force
```

The script writes the PNG, optimises its size with Pillow when available, and
records `kind: illustration`, model, prompt, `internal_caption`, cost and
licence in `figures/credits.yaml`. It enforces the per-dimension cap
(monografia 10, standard 3, scheda 2) and refuses an unbounded
`illustration_max`.

**In-image caption quality.** The caption is composited by the script, not
drawn by the model, so it is legible and exact. Check that the band does not
cover important anatomy; if it does, crop the artwork or regenerate at a taller
aspect ratio. `--no-caption-overlay` skips the band. Never ask the model for
other labels, arrows or measurements inside the image; the Markdown caption and
the text carry those.

**Use in content.** The figure must carry the `.illustration` class so the
builder and validator distinguish it from clinical imaging:

```markdown
![Anatomia delle vie aeree e dell'unità alveolare.](figures/fig-12.png){#fig-12 .illustration data-credit="Illustrazione originale generata con FLUX (AI); non è un'immagine clinica."}
```

**Review gate.** Compare the image with the text and with a standard anatomy or
pathophysiology reference; regenerate if a structure is wrong. Check the
in-image caption for legibility and spelling. Then set
`reviewed_against_text: true` in `figures/credits.yaml`. The validator warns
until you do. Only the single short `internal_caption` may be rendered inside
the image; every other word, label and arrow belongs to the caption or the
prose, because generated text is unreliable.

**Hard limits.** Ten illustrations for a monografia, three for a standard entry,
two for a scheda — no exceptions. They do not count toward `imaging_count`;
they never replace a needed radiograph; they are never presented as a patient
image or as evidence. If a concept needs a quantitative chart, a decision
algorithm or a real image, use the SVG renderer or a licensed instrumental image
instead.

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
--formats html,site,md,epub,pdf  # comma-separated; default all
--out build                      # raw output directory
--deploy-home deploy/home        # delivery root (default)
--no-deploy                      # skip the delivery tree
--no-cover                       # skip cover generation
```

`--formats site` writes both `build/site/` and `build/site.zip`; `--formats md`
writes both `build/markdown/` and `build/markdown.zip`; `--formats pdf` also
builds the monolithic HTML it is printed from. The build never mutates source
files. Generated Markdown is a rendering, not a replacement for `content/`.
The delivery tree is rebuilt for the project's `document_type`, so several
derived formats can share one entry folder. A partial build replaces only the
formats it produced: `--formats pdf` updates HTML and PDF without deleting the
site, Markdown or EPUB already deployed.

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
dimension: monografia      # scheda | standard | monografia
document_type: monografia  # deployment folder name
target_pages: 80           # optional page target; drives validation
imaging: required          # required | optional (default: required)
imaging_count: 6           # instrumental images: 6–10 monografia, 2–3 standard, 1–2 scheda
illustrations: allowed     # allowed | required | off
illustration_max: 10       # scheda 2 | standard 3 | monografia 10
illustration_style: netter # house style for illustrate.py
# derived_from: "…"        # set by derive.py for standard/scheda
audience: clinician        # clinician | student | patient
jurisdiction: "IT/EU"
publisher: ""
license: "© 2026 Nome Cognome. Tutti i diritti riservati."
description: "..."
accent: "#135e57"
disclaimer: "..."
# cover: "figures/cover.png"   # optional; otherwise generated
```

---

## 9. Three entry dimensions

**The monografia is the default and the source.** Write it first. Produce a
standard entry or a scheda only when the user asks, and derive it from the
completed monografia (§4.5). Full project plans are in
`references/entry-dimensions.md`; `scripts/plan.py` prints the budget.

| | **Scheda sinottica** | **Voce standard** | **Monografia didattica** |
|---|---:|---:|---:|
| Pages (A4) | 8–12 | 20–30 | 60–100 |
| Body words | 2,500–4,000 | 6,000–10,000 | 25,000–35,000 |
| Tables | 2–3 | 5–7 | 12–18 |
| Diagrams (SVG) | 2–3 | 4–6 | 10–15 |
| Graphs | 0–1 | 1–3 | 4–8 |
| AI illustrations (cap) | 1–2 (2) | 1–3 (3) | 6–10 (10) |
| Instrumental images | 1–2 | 2–3 | 6–10 |
| References | 8–12 | 20–30 | 50–80 |
| Chapters | 1 | 1 (or 2–3) | 8–12 |
| Reviewers | 1 | 1–2 | 3+ |

Pages are estimated at 350 words/page for body text; figures and tables add
pages. The build reports both a text-only and a visual estimate. Do not pad
with repetition: expand pathophysiology, evidence tables, special populations,
and worked diagnostic reasoning instead.

**Completion criteria for the default monografia:** at least **25,000 words**
(target 25,000–35,000) and **6–10 licensed instrumental images** with verified
credit. These are not optional settings; they are part of what "monografia"
means in this skill.

---

## 10. Failure modes to avoid

- **The stub treatise**: 20 chapters of 500 words. Fix by budgeting and
  drafting one chapter per pass, checking word count as you go.
- **The under-length monograph**: 12,000 words delivered as a "monografia".
  Fix by budgeting to 25,000–35,000 and expanding mechanism, evidence tables,
  special populations and worked reasoning; never pad with repetition.
- **The image-less clinical monograph**: zero RX/CT/MRI/DXA images, only
  schematics and AI art. Fix by sourcing 6–10 licensed instrumental images
  (PMC OA, Wikimedia Commons, CDC/NIH/NCI), verifying the licence and recording
  the credit; if none can be licensed, mark the entry incomplete.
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
- **AI image theatre**: a beautiful generated plate that depicts the wrong
  anatomy, carries baked-in gibberish labels, or stands in for a radiograph.
  Fix with one concept per prompt, only the short `internal_caption` in-image,
  a fuller caption below, and `reviewed_against_text: true` only after real
  comparison with the text.
- **Illustration sprawl or famine**: a different visual style in every chapter,
  or more plates than the dimension allows. Fix with the per-dimension cap
  (monografia 10, standard 3, scheda 2), the single `netter` style envelope,
  and an `internal_caption` reviewed for legibility on every image.
- **Caption without image**: EPUB/PDF shows the figure caption but no image.
  In EPUB it was caused by inlining SVG, which some readers ignore. Fix by
  keeping SVG as external `images/*.svg` with an OPF manifest entry, and run
  `check_exports.py` before delivery.
- **Mute figure**: a beautiful image with a caption that only restates the
  title (“Mechanisms of …”) and no panel map. Fix with the caption contract:
  internal anchor, external decode, take-home, A/B/C panel labels and a
  `figures/captions.yaml` entry; `caption_lint.py` fails it.
- **TOC drift**: the HTML sidebar, EPUB nav and PDF outline disagree. Fix by
  rendering the same h2–h4 heading tree in all three (`TOC_HEADING_LEVELS` in
  `build.py`) and comparing counts.
- **Navigation that cannot be collapsed**: the sidebar is fixed. Fix with the
  `data-sidebar-toggle` control (desktop and mobile) and a persisted state.
- **Duplicated PDF bookmarks**: the PDF was reused instead of reprinted, so
  the old outline was kept and a second copy appended. Fix by always printing
  a fresh PDF from the monolithic HTML before adding the outline.
- **Deliverables disappearing after a partial build**: a build with
  `--formats pdf` must not delete the site/Markdown/EPUB already deployed.
  Fix by replacing only the formats actually produced.
- **Zip that only works on your machine**: absolute paths, remote fonts or
  missing assets. Fix by opening `site.zip` / `markdown.zip` from a fresh
  folder via `file://` before delivery.

---

## 11. Reference documents

Read these when you need detail:

- `references/content-schema.md` — full Markdown syntax and examples.
- `references/medical-evidence.md` — search protocol, grading, dosing and
  licensing rules.
- `references/design-system.md` — palette, typography, layout, SVG and
  illustration style.
- `references/entry-dimensions.md` — the three sizes, budgets and project phases.
- `references/export-formats.md` — what each output contains and how to check it.
- `references/caption-system.md` — caption contract, budgets and templates for
  every figure type (anatomical, mechanistic, comparative, clinical,
  algorithm, timeline, chart, plate).
- `scripts/caption_lint.py` — enforce captions that decode the image instead of
  restating the title.
- `assets/templates/illustrations.yaml` — starter spec for the AI
  illustrations, with `internal_caption` examples.
- `scripts/derive.py` — derive a standard entry or scheda from a completed
  monografia, with a source map and word budget.
- `scripts/check_exports.py` — verify EPUB/PDF images and TOC parity before
  delivery.
- `~/.claude/skills/hallmark` — design floor, theme material and `sloplint`
  (installed from `nutlope/hallmark`).
- `~/.claude/skills/impeccable` — craft floor, typesetting and audit guidance
  (installed from `pbakaus/impeccable`).
