# Three entry dimensions

A medical encyclopedia entry can be produced at three sizes. The difference is
not padding: each size changes the evidence depth, the number of teaching
objects, and the review burden.

**The full monografia is the default and the source document.** Always write
and validate it first. By default it targets **25,000–35,000 words** and
includes **6–10 licensed instrumental images**; a shorter or image-less text
is a draft, not the monografia. Standard and scheda are *derived* from it on
request with `derive.py`, never researched or written from scratch. On
activation the only mandatory gate is the output language (Italian or English);
do not infer a request for a shorter format.

| | **Scheda sinottica** | **Voce enciclopedica standard** | **Monografia didattica** |
|---|---|---|---|
| Pages (A4) | 8–12 | 20–30 | 60–100 |
| Body words | 2,500–4,000 | 6,000–10,000 | 25,000–35,000 |
| Tables | 2–3 | 5–7 | 12–18 |
| Diagrams (SVG) | 2–3 | 4–6 | 10–15 |
| Graphs | 0–1 | 1–3 | 4–8 |
| AI illustrations (cap) | 1–2 (2) | 1–3 (3) | 6–10 (10) |
| Instrumental images | 1–2 | 2–3 | 6–10 |
| References | 8–12 | 20–30 | 50–80 |
| Chapters | 1 | 1 (or 2–3 short chapters) | 8–12 |
| Reviewers | 1 | 1–2 | 3+ (multidisciplinary) |
| Production | 1–2 days | 4–7 days | 3–6 weeks |
| Use | handout, primary care, quick reference | medical-school lecture, departmental protocol, CME | course module, advanced CME, clinical reference |

## 1. Scheda sinottica

**Question it answers:** “What do I need to know and do at the point of care?”

- **Structure:** key points (5–7), definition, epidemiology in one paragraph,
  etiology/risk factors, clinical picture with red flags, diagnosis (one
  algorithm), treatment (one dosing table), prevention, patient advice.
- **Evidence:** guidelines and one or two systematic reviews; no exhaustive
  historical review.
- **Figures:** one diagnostic or treatment algorithm, one mechanism/transmission
  schematic, optional timeline. One or two AI illustrations (Netter style,
  `.illustration`) for the single concept that most needs a picture. One
  instrumental image or a two-panel plate.
- **Validation:** full section contract, citation resolution, dosing caveats,
  red flags, disclaimer.
- **`book.yaml`:** `profile: entry`, `length: brief`, `target_pages: 10`,
  `imaging: required`.

## 2. Voce enciclopedica standard

**Question it answers:** “How do I teach, diagnose, treat and follow this
condition, with the evidence behind each choice?”

- **Structure:** the full 15-section contract (abstract, key points, definition,
  epidemiology, etiology, pathophysiology, clinical presentation, diagnosis,
  differential, treatment, prevention, prognosis, special populations,
  controversies, patient education), plus optional cases and self-assessment.
- **Evidence:** current guidelines, systematic reviews/meta-analyses, landmark
  trials, and institutional epidemiology; 20–30 verified references.
- **Figures:** transmission/risk layers, pathophysiology, natural-history
  timeline, diagnostic algorithm, treatment algorithm, prevention/One Health.
  One to three graphs for quantitative claims. One to three AI illustrations
  for anatomy or mechanism. A three-panel instrumental plate
  (e.g. MRI + echocardiography + CT) is ideal.
- **Validation:** all sections, red flags, dosing table with renal/hepatic and
  population caveats, special populations, controversies, imaging credits.
- **`book.yaml`:** `profile: entry`, `length: standard`, `target_pages: 30`,
  `imaging: required`.

## 3. Monografia didattica

**Question it answers:** “What is the full state of the art, including
controversies, variants, and the evidence network?”

- **Structure:** 8–12 chapters, each a self-contained entry; book-level
  apparatus (preface, methods, evidence grading, abbreviations, glossary,
  detailed index); final “Sintesi e prospettive” chapter; cases and
  self-assessment.
- **Evidence:** 50–80 references, including guidelines, systematic reviews,
  RCTs, large cohorts, regulatory labels and epidemiology; evidence tables per
  chapter.
- **Figures:** 10–15 original diagrams, 5–8 graphs, 6–10 AI illustrations
  (the hard cap is 10 for the whole document), **6–10 licensed instrumental
  images** (three or more plates), plus tables (12–18). The instrumental images
  are part of the default deliverable, sourced from PMC Open Access,
  Wikimedia Commons or CDC/NIH/NCI with verified licence and recorded credit.
  Each AI illustration carries a short in-image `internal_caption` and an
  expanded caption below the figure.
- **Completion criteria:** at least **25,000 words** (target 25,000–35,000) and
  **6–10 licensed instrumental images**. A shorter or image-less text is a
  draft, not the monografia.
- **Validation:** section contract per chapter, citation/evidence matrix,
  duplicate/retracted checks, imaging licences, clinical review by at least
  three reviewers.
- **`book.yaml`:** `profile: treatise`, `length: monograph`,
  `target_pages: 80`, `imaging: required`.

## Derived formats (standard and scheda)

Write the monografia first. When the user asks for a shorter format:

```bash
python3 scripts/derive.py ./monografia --to standard --out ./standard
python3 scripts/derive.py ./monografia --to scheda --out ./scheda
```

The script copies references, figures and front matter, adapts `book.yaml`
(`dimension`, `document_type`, `target_pages`, `illustration_max`,
`derived_from`), trims illustration credits to the target cap, and writes a
section-by-section `DERIVATION.md` source map. `--mode draft` (default)
extracts a buildable first pass; `--mode scaffold` gives headings only.

The derived document must then be **rewritten**: condense the prose, keep the
citation keys, and cut figures/tables to budget. It is an independent entry,
not truncated source text. Publish it under
`deploy/home/<entry>/{standard|scheda}/`.

## Project phases (all dimensions)

| Phase | Scheda | Standard | Monografia |
|---|---|---|---|
| 0. Intake and scope | 15 min | 30 min | 1–2 h |
| 1. Research and evidence table | 2–4 h | 1–2 days | 5–10 days |
| 2. Outline and budget | 30 min | 2–4 h | 1 day |
| 3. Draft | 4–8 h | 2–4 days | 2–3 weeks |
| 4. Figures and images | 2–4 h | 1–2 days | 3–5 days |
| 5. References and citations | 1–2 h | 1 day | 2–3 days |
| 6. Validation | 15 min | 1 h | 2–4 h |
| 7. Build all formats | minutes | minutes | minutes |
| 8. Clinical review and release | 1 reviewer | 1–2 reviewers | 3+ reviewers |

## Selection rule

**The default is the full monografia**, with at least 25,000 words and 6–10
licensed instrumental images. Write it first for every topic; it is the source
of truth. A standard entry or scheda is a **derived** deliverable requested by
the user, not a shortcut that replaces the monografia. When you derive one,
choose the size that fits the reader's question (a 10-page scheda for
point-of-care use, a 30-page entry for teaching), then condense the completed
monografia with `derive.py`.

## Related tooling

- `scripts/plan.py --dimension scheda|standard|monografia` prints the budget.
- `scripts/new_book.py` scaffolds a project; the default dimension is
  `monografia`.
- `scripts/derive.py` derives standard/scheda from a completed monografia.
- `scripts/illustrate.py` generates the AI illustrations from
  `figures/illustrations.yaml` (cap 10/3/2 per dimension).
- `scripts/validate.py` checks `target_pages`, section contract, references,
  figure credits, the per-dimension illustration cap, in-image captions and
  imaging requirements.
