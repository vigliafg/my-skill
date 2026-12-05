# Three entry dimensions

A medical encyclopedia entry can be produced at three sizes. The difference is
not padding: each size changes the evidence depth, the number of teaching
objects, and the review burden.

| | **Scheda sinottica** | **Voce enciclopedica standard** | **Monografia didattica** |
|---|---|---|---|
| Pages (A4) | 8–12 | 20–30 | 60–100 |
| Body words | 2,500–4,000 | 6,000–10,000 | 25,000–35,000 |
| Tables | 2–3 | 5–7 | 12–18 |
| Diagrams (SVG) | 2–3 | 4–6 | 10–15 |
| Graphs | 0–1 | 1–3 | 4–8 |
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
  schematic, optional timeline. One instrumental image or a two-panel plate.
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
  One to three graphs for quantitative claims. A three-panel instrumental plate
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
- **Figures:** 10–15 original diagrams, 5–8 graphs, 6–10 instrumental images
  (three or more plates), plus tables (12–18).
- **Validation:** section contract per chapter, citation/evidence matrix,
  duplicate/retracted checks, imaging licences, clinical review by at least
  three reviewers.
- **`book.yaml`:** `profile: treatise`, `length: monograph`,
  `target_pages: 80`, `imaging: required`.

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

Choose the **smallest dimension that answers the reader's question**. A
30-page entry is not “better” than a 10-page scheda; it is appropriate when the
reader needs mechanisms, evidence grading, special populations and teaching
cases. Escalate to a monograph only when the topic has multiple clinical
variants, a large evidence base, or is used as a course module.

## Related tooling

- `scripts/plan.py --dimension scheda|standard|monografia` prints the budget.
- `scripts/new_book.py --dimension ...` scaffolds the matching project.
- `scripts/validate.py` checks `target_pages`, section contract, references,
  figure credits and imaging requirements.
