# my-skill

Reusable skills for **Claude Code** and for **agent-agnostic** workflows.

The first skill in this repository is **`medical-encyclopedia`**: it produces
evidence-based medical entries and multi-chapter treatises with a collapsible
navigation sidebar, original SVG diagrams, licensed instrumental images, AI
didactic illustrations with in-image captions, tables and verified references.
The full **monografia** is always the source document; it is exported as HTML,
a portable site, Markdown, EPUB and PDF, then published into a fixed delivery
tree. Standard entries and schede are derived from the completed monografia on
request.

> **In breve (italiano).** Questo repository contiene la skill
> `medical-encyclopedia` in due versioni: una per Claude Code e una generica,
> utilizzabile con qualsiasi agente o modello. La monografia completa
> (25.000+ parole, 6–10 immagini strumentali con licenza verificata, fino a 10
> illustrazioni AI con didascalia interna) è il formato di default; da essa si
> derivano la voce standard e la scheda. Ogni pagina HTML ha una sidebar
> collassabile con capitoli, sezioni e sottosezioni; l’output viene pubblicato
> in `deploy/home/<voce>/<tipo-documento>/` con HTML, sito, Markdown, EPUB, PDF,
> immagini e archivio dei sorgenti.

## Repository layout

```
my-skill/
├── claude-code/
│   └── medical-encyclopedia/     # Claude Code skill (SKILL.md + scripts)
├── generic/
│   └── medical-encyclopedia/     # agent-agnostic version (AGENTS.md + PROMPT.md)
└── README.md
```

Both versions share the same `scripts/`, `references/` and `assets/`; only the
entry point and the packaging differ.

## medical-encyclopedia

### What it does

- **Default monografia**: 25,000–35,000 words, 6–10 licensed instrumental
  images, up to 10 original AI illustrations, 12–18 tables, 50–80 references.
  A shorter or image-less text is a draft, not the deliverable.
- **Derived formats**: `derive.py` scaffolds a standard entry (6,000–10,000
  words, 2–3 instrumental images, up to 3 AI illustrations) or a scheda
  (2,500–4,000 words, 1–2 instrumental images, up to 2 AI illustrations) from
  the completed monografia.
- **Collapsible sidebar** on every HTML page, nested to h4 (chapters, sections,
  subsections), with a persisted collapse state and a grid placement that keeps
  the body text full-width when the sidebar is hidden.
- **Detailed index everywhere**: HTML sidebar and index page, Markdown TOC with
  anchors, EPUB nested `nav`/`NCX`, PDF outline. All use the same h2–h4 heading
  tree, so the TOC stays aligned across formats.
- **Original SVG diagrams**: flowchart, layers, timeline, bars, line, forest
  plot, plus custom anatomical schematics.
- **Instrumental images**: licensed RX/CT/MRI/DXA images with source, licence
  and URL recorded in `figures/credits.yaml`; 6–10 for a monografia.
- **AI illustrations**: up to 10 for a monografia, in a single Netter-inspired
  style, each with a short `internal_caption` composited into the image and a
  fuller caption below.
- **Caption system**: every figure gets an internal anchor, an external decode
  and a take-home; multi-panel images get programmatic A/B/C labels and a
  panel-by-panel map. `caption_lint.py` rejects title-only captions and checks
  length, panels, key terms and take-home. Rules and templates:
  `references/caption-system.md`.
- **Evidence discipline**: verified PMID/DOI references, guideline-first
  hierarchy, explicit dosing caveats, red flags, special populations,
  controversies, patient education.
- **Validation**: section contract, unresolved citations, figure/table IDs,
  raster-image credits, licence and URL, page/word targets, EPUB structure and
  export integrity.
- **Outputs**: monolithic HTML, HTML site, Markdown + images, EPUB 3 and PDF,
  plus a deployment tree with all five deliverables, a shared `images/` folder
  and an `assets-and-working.zip`.

### What changed in this version

- The **monografia is the default and always the source**; standard and scheda
  are derived with `derive.py`.
- Monografia **word floor raised to 25,000**; the validator warns below it.
- **6–10 licensed instrumental images are required by default** for a
  monografia; the validator errors below 6 (2–3 standard, 1–2 scheda).
- **AI illustrations up to 10** for a monografia, with a short in-image
  `internal_caption` composited by Pillow and expanded in the caption below.
- **Caption contract**: captions must decode the image (panels, structures,
  steps, take-home), not restate the title. Multi-panel images get A/B/C labels
  composited with Pillow; `caption_lint.py` enforces the contract and is part
  of `validate.py`.
- **Fixed sidebar collapse bug**: `main` now stays in grid column 2, so hiding
  the navigation no longer squeezes the body text into a narrow column.
- **Deployment tree** `deploy/home/<entry>/<document-type>/` with renamed
  deliverables, shared images and a working-assets archive.
- **TOC parity** across HTML, EPUB and PDF, enforced by the new
  `check_exports.py`.
- **EPUB image fix**: SVG is kept as external `OEBPS/images/*.svg` with an OPF
  manifest entry, so readers no longer show a caption without its image.
- **PDF integrity**: the PDF is always reprinted from HTML, preventing
  duplicated bookmarks; partial builds no longer delete other deliverables.
- New scripts: `derive.py`, `check_exports.py`, `illustrate.py`,
  `caption_lint.py`.

### Requirements

| Dependency | Needed for | Install |
|---|---|---|
| Python 3.10+ (tested 3.13) | all scripts | system package manager |
| `markdown` | HTML/EPUB build | `python3 -m pip install --user markdown` |
| `PyYAML` | book metadata, references | `python3 -m pip install --user pyyaml` |
| Pillow (strongly recommended) | cover, image optimisation, **in-image captions** | `python3 -m pip install --user pillow` |
| Chromium/Chrome (for PDF) | PDF print | system package |
| `pdftotext` (for PDF) | PDF bookmark page mapping | `poppler-utils` |
| Ghostscript `gs` (for PDF) | PDF bookmark injection | `ghostscript` |
| `qpdf`, `pdfimages` (optional) | deeper export checks | system package |
| OpenRouter key (for AI illustrations) | `illustrate.py` | `OPENROUTER_API_KEY` or `~/openru.txt` |

The core HTML/site/Markdown/EPUB build needs Python, `markdown` and `PyYAML`.
Pillow is strongly recommended for the cover and the in-image captions. The PDF
toolchain is needed only for the PDF output.

## Installation

### Claude Code

Clone the repository and copy (or symlink) the skill into your skills folder:

```bash
git clone https://github.com/vigliafg/my-skill.git
mkdir -p ~/.claude/skills
cp -r my-skill/claude-code/medical-encyclopedia ~/.claude/skills/
# or, to keep it updated with git:
# ln -s "$PWD/my-skill/claude-code/medical-encyclopedia" ~/.claude/skills/medical-encyclopedia
```

Restart Claude Code. The skill is available as `/medical-encyclopedia` or via
natural language (“crea una monografia sull’osteoporosi…”).

### Generic version

Copy `generic/medical-encyclopedia` anywhere and point your agent at it:

```bash
export SKILL_DIR="$PWD/my-skill/generic/medical-encyclopedia"
```

- `AGENTS.md` — full playbook for any agent.
- `PROMPT.md` — shorter system prompt to paste into a chat/agent.
- `references/` — detailed content, evidence, design, export and dimension
  rules.
- `scripts/` — same builders as the Claude Code version.

Works with Codex, Cursor, Gemini CLI, a local LLM, a custom agent, or a human
editor with shell access.

## Quick start

With `SKILL_DIR` set to the skill folder (generic) or
`~/.claude/skills/medical-encyclopedia` (Claude Code):

```bash
# 1. scaffold the full monografia (default)
python3 "$SKILL_DIR/scripts/new_book.py" \
  "Osteoporosi: fisiopatologia, diagnosi e trattamento" \
  --author "Autore" --lang it --out ./osteoporosi

# 2. write content/ toward 25,000+ words and source 6–10 licensed
#    instrumental images with credits in figures/credits.yaml; fill
#    figures/captions.yaml with type/panels/key_terms/take_home

# 3. validate (word floor, images, citations, credits, captions)
python3 "$SKILL_DIR/scripts/validate.py" ./osteoporosi

# 4. lint captions explicitly (also run by validate.py)
python3 "$SKILL_DIR/scripts/caption_lint.py" ./osteoporosi

# 5. build all formats and publish the delivery tree
python3 "$SKILL_DIR/scripts/build.py" ./osteoporosi --formats all

# 6. prove images and TOC parity in EPUB/PDF
python3 "$SKILL_DIR/scripts/check_exports.py" ./osteoporosi

# 7. optional AI illustrations (with in-image captions and A/B/C labels)
python3 "$SKILL_DIR/scripts/illustrate.py" ./osteoporosi

# 8. derive standard/scheda only on request
python3 "$SKILL_DIR/scripts/derive.py" ./osteoporosi \
  --to standard --out ./osteoporosi-standard
python3 "$SKILL_DIR/scripts/derive.py" ./osteoporosi \
  --to scheda --out ./osteoporosi-scheda
```

## Outputs

```
build/book.html          # monolithic HTML
build/site/              # multi-page site with collapsible sidebar
build/markdown/book.md   # Markdown + figures
build/book.epub          # EPUB 3
build/book.pdf           # A4 with detailed bookmarks

deploy/home/<entry>/<document-type>/
├── <entry>-<type>.html
├── <entry>-<type>.site.zip
├── <entry>-<type>.md.zip
├── <entry>-<type>.epub
├── <entry>-<type>.pdf
├── images/              # SVG, AI illustrations and clinical images
└── assets-and-working.zip
```

`<document-type>` is `monografia`, `standard` or `scheda`. The monografia owns
the working-assets archive; publishing a derived format into the same entry
does not overwrite it.

## Three dimensions

**The monografia is the default and the source.** Standard and scheda are
derived from it on request.

| | **Scheda sinottica** | **Voce standard** | **Monografia didattica** |
|---|---:|---:|---:|
| Pages (A4) | 8–12 | 20–30 | 60–100 |
| Words | 2,500–4,000 | 6,000–10,000 | 25,000–35,000 |
| Tables | 2–3 | 5–7 | 12–18 |
| SVG diagrams | 2–3 | 4–6 | 10–15 |
| Graphs | 0–1 | 1–3 | 4–8 |
| AI illustrations (cap) | 1–2 (2) | 1–3 (3) | 6–10 (10) |
| Instrumental images | 1–2 | 2–3 | 6–10 |
| References | 8–12 | 20–30 | 50–80 |
| Chapters | 1 | 1 (or 2–3) | 8–12 |
| Reviewers | 1 | 1–2 | 3+ |

Full budgets, phases and selection rules:
`generic/medical-encyclopedia/references/entry-dimensions.md` (also in the
Claude Code version). Print a budget with:

```bash
python3 "$SKILL_DIR/scripts/plan.py" --dimension monografia --topic "Osteoporosi"
```

## Validation and quality gates

```bash
python3 "$SKILL_DIR/scripts/validate.py" ./project
python3 "$SKILL_DIR/scripts/caption_lint.py" ./project
python3 "$SKILL_DIR/scripts/check_epub.py" ./project/build/book.epub
python3 "$SKILL_DIR/scripts/check_exports.py" ./project
```

`validate.py` checks:

- required metadata and section contract;
- citation keys and reference identifiers;
- unresolved cross-references;
- figure files, SVG title/description, raster-image credits, source, licence
  and URL;
- AI illustration caps and `internal_caption`;
- caption quality: minimum length by type, panel map, key terms, take-home,
  no generic-only or title-only captions (`caption_lint.py`);
- table captions and placeholders;
- the monografia **25,000-word floor**;
- **6–10 instrumental images** for a monografia (2–3 standard, 1–2 scheda);
- page target (if `target_pages` is set);
- disclaimer and imaging requirement.

`check_epub.py` checks the ZIP/`mimetype`, `container.xml`, OPF manifest/spine,
XHTML well-formedness, `nav.xhtml`, `toc.ncx`, image targets and the absence of
inline SVG.

`check_exports.py` proves that every figure is present in the EPUB and PDF and
that the HTML sidebar/index, EPUB nav/NCX and PDF outline carry the same TOC.

## Detailed index and bookmarks

- **HTML/site**: collapsible left sidebar with chapters and h2–h4 sections,
  current-chapter highlight, filter and persisted collapse state; the index
  page shows the full detailed TOC.
- **Markdown**: linked TOC with explicit anchors.
- **EPUB**: nested `nav.xhtml`, nested `toc.ncx`, visible `indice.xhtml`;
  SVG kept as external images.
- **PDF**: visible detailed index and a PDF outline generated by
  `pdf_bookmarks.py` with chapter/section/subsection destinations, matching the
  HTML TOC.

## Tested

The current version was tested end-to-end on an osteoporosis monograph:

- **Monografia**: 27,047 words, 24 figures (12 SVG, 6 AI, 6 licensed clinical
  images), 19 tables, 41 verified references, 105 PDF pages, 228 outline
  entries.
- **Standard**: 6,764 words, 10 figures, 7 tables, 33 PDF pages, 56 outline
  entries.
- **Scheda**: 2,786 words, 3 figures, 2 tables, 16 PDF pages, 27 outline
  entries.
- AI illustration captions are explanatory, not generic: e.g. `fig-06` has
  A/B/C/D panel labels composited into the image and a caption that maps each
  panel to the corresponding drug mechanism (bisphosphonates, denosumab, PTH
  analogs, romosozumab).
- `validate.py` (including `caption_lint.py`), `check_epub.py` and
  `check_exports.py` → **PASS, 0 errors, 0 warnings** for all three formats.
- Sidebar collapse verified with before/after screenshots: the body text stays
  full-width when navigation is hidden.

Earlier versions were also tested on a brucellosis standard entry (30 pages,
6,325 words, 8 figures, 7 tables, 25 references).

## Troubleshooting

- `Missing dependency: markdown/pyyaml` — install with
  `python3 -m pip install --user markdown pyyaml`.
- No cover or in-image caption — install Pillow; the build still works but the
  AI caption overlay is skipped.
- PDF bookmarks missing — check `chromium`, `pdftotext` and `gs`; see
  `references/export-formats.md`.
- PDF outline duplicated — the PDF must be reprinted from HTML; the current
  `pdf_bookmarks.py` always does so.
- Raster image warning — add an entry to `figures/credits.yaml` with `source`,
  `license` and `url`.
- EPUB check failure — run `check_epub.py` and inspect the named file; the
  builder prints the path.
- Figure shows only its caption — keep SVG external in EPUB and run
  `check_exports.py`.
- Mute or generic caption — fill `figures/captions.yaml` with `type`, `panels`,
  `key_terms`, `take_home`, write the external caption as a decode, and run
  `caption_lint.py`; a title-only caption fails.
- Too many/few pages — adjust `target_pages`, the word budget and the
  figure/table budget in `references/entry-dimensions.md`.
- Sidebar collapse squeezes the text — ensure
  `.content { grid-column: 2; }` is present in `assets/styles/book.css`.

## Medical and legal notice

This is educational reference material, not medical advice. The skill enforces
a disclaimer, citation resolution, dosing caveats and image credits, but
**clinical review by a qualified professional remains mandatory** before
clinical use or publication. Do not include fabricated references or clinical
images; do not reproduce copyrighted text or images without permission.

## License

No license has been specified for this repository. Add a `LICENSE` file before
redistributing or using it commercially.
