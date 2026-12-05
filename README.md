# my-skill

Reusable skills for **Claude Code** and for **agent-agnostic** workflows.

The first skill in this repository is **`medical-encyclopedia`**: it produces
evidence-based medical entries and multi-chapter treatises with detailed
indexes, original SVG diagrams, licensed instrumental images, tables and
verified references, exportable as HTML, a multi-page HTML site, Markdown and
EPUB — plus an optional PDF with detailed bookmarks.

> **In breve (italiano).** Questo repository contiene la skill
> `medical-encyclopedia` in due versioni: una per Claude Code e una generica,
> utilizzabile con qualsiasi agente o modello. Produce voci enciclopediche e
> trattati medici con indice dettagliato, figure, tabelle, immagini strumentali
> e riferimenti verificati, esportabili in HTML, sito, Markdown, EPUB e PDF.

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

- **Three dimensions**: scheda (8–12 pp), voce standard (20–30 pp), monografia
  (60–100 pp).
- **Detailed index everywhere**: HTML/site sidebar and index page, Markdown TOC
  with anchors, EPUB nested `nav`/`NCX` plus a visible index page, PDF outline
  with chapter/section bookmarks.
- **Original SVG diagrams**: flowchart, layers, timeline, bars, line, forest
  plot, plus custom anatomical schematics.
- **Instrumental images**: 2–3 licensed RX/CT/MRI/echo images per standard
  clinical entry, with source and licence recorded in `figures/credits.yaml`.
- **Evidence discipline**: verified PMID/DOI references, guideline-first
  hierarchy, explicit dosing caveats, red flags, special populations,
  controversies, patient education.
- **Validation**: section contract, unresolved citations, figure/table IDs,
  raster-image credits, page target, EPUB structure.
- **Outputs**: monolithic HTML, HTML site, Markdown + images, EPUB 3,
  optional A4 PDF with detailed bookmarks.

### Requirements

| Dependency | Needed for | Install |
|---|---|---|
| Python 3.10+ (tested 3.13) | all scripts | system package manager |
| `markdown` | HTML/EPUB build | `python3 -m pip install --user markdown` |
| `PyYAML` | book metadata, references | `python3 -m pip install --user pyyaml` |
| Pillow (optional) | generated cover | `python3 -m pip install --user pillow` |
| Chromium/Chrome (optional) | PDF print | system package |
| `pdftotext` (optional) | PDF bookmark page mapping | `poppler-utils` |
| Ghostscript `gs` (optional) | PDF bookmark injection | `ghostscript` |

The core HTML/site/Markdown/EPUB build only needs Python, `markdown` and
`PyYAML`. Pillow and the PDF toolchain are optional.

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
natural language (“crea una voce enciclopedica sulla brucellosi…”).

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
# 1. scaffold a standard entry (~30 pages)
python3 "$SKILL_DIR/scripts/new_book.py" \
  "Brucellosi: diagnosi e trattamento" \
  --author "Autore" --lang it --dimension standard --out ./brucellosi

# 2. write content/ and figures/, add verified references

# 3. validate
python3 "$SKILL_DIR/scripts/validate.py" ./brucellosi

# 4. build all formats
python3 "$SKILL_DIR/scripts/build.py" ./brucellosi --formats all

# 5. optional: A4 PDF with detailed bookmarks
python3 "$SKILL_DIR/scripts/pdf_bookmarks.py" ./brucellosi \
  --html ./brucellosi/build/book.html --out ./brucellosi/build/book.pdf

# 6. check the EPUB
python3 "$SKILL_DIR/scripts/check_epub.py" ./brucellosi/build/book.epub
```

## Project layout produced by the skill

```
<project>/
├── book.yaml                 # title, authors, language, profile, dimension, page target
├── content/
│   ├── 00-frontmatter.md
│   └── 01-....md
├── figures/
│   ├── fig-01-....svg
│   ├── tavola-01-....jpg
│   └── credits.yaml          # source + licence for raster images
├── references.yaml           # verified records (PMID/DOI/ISBN/URL)
└── build/
    ├── book.html
    ├── site/
    ├── markdown/
    ├── book.epub
    └── book.pdf              # optional
```

## Three dimensions

| | **Scheda sinottica** | **Voce standard** | **Monografia didattica** |
|---|---:|---:|---:|
| Pages (A4) | 8–12 | 20–30 | 60–100 |
| Words | 2,500–4,000 | 6,000–10,000 | 25,000–35,000 |
| Tables | 2–3 | 5–7 | 12–18 |
| SVG diagrams | 2–3 | 4–6 | 10–15 |
| Graphs | 0–1 | 1–3 | 4–8 |
| Instrumental images | 1–2 | 2–3 | 6–10 |
| References | 8–12 | 20–30 | 50–80 |
| Chapters | 1 | 1 (or 2–3) | 8–12 |
| Reviewers | 1 | 1–2 | 3+ |

Full budgets, phases and selection rules:
`generic/medical-encyclopedia/references/entry-dimensions.md` (also in the
Claude Code version). Print a budget with:

```bash
python3 "$SKILL_DIR/scripts/plan.py" --dimension standard --topic "Brucellosi"
```

## Validation and quality gates

```bash
python3 "$SKILL_DIR/scripts/validate.py" ./project
python3 "$SKILL_DIR/scripts/check_epub.py" ./project/build/book.epub
```

`validate.py` checks:

- required metadata and section contract;
- citation keys and reference identifiers;
- unresolved cross-references;
- figure files, SVG title/description, raster-image credits;
- table captions;
- placeholders;
- page target (if `target_pages` is set);
- disclaimer and imaging requirement.

`check_epub.py` checks the ZIP/`mimetype`, `container.xml`, OPF manifest/spine,
XHTML well-formedness, `nav.xhtml` and `toc.ncx`.

## Detailed index and bookmarks

- **HTML/site**: chapter + section TOC, collapsible section lists in the
  sidebar, full detailed index page.
- **Markdown**: linked TOC with explicit anchors.
- **EPUB**: nested `nav.xhtml`, nested `toc.ncx`, visible `indice.xhtml`.
- **PDF**: visible detailed index and a PDF outline generated by
  `pdf_bookmarks.py` (chapter/section page destinations).

## Tested

The skill was tested end-to-end on a brucellosis entry:

- 30 A4 pages, 6,325 words;
- 8 figures (7 SVG diagrams + 1 three-panel instrumental plate: MRI,
  echocardiography, CT);
- 7 tables, 25 verified references;
- `validate.py` PASS, `check_epub.py` PASS;
- PDF: 30 pages, 64 outline entries (3 chapters, 61 sections).

The three dimensions were smoke-tested with `new_book.py --dimension
scheda|standard|monografia`, `plan.py`, and a fresh standard project build.

## Medical and legal notice

This is educational reference material, not medical advice. The skill enforces
a disclaimer, citation resolution, dosing caveats and image credits, but
**clinical review by a qualified professional remains mandatory** before
clinical use or publication. Do not include fabricated references or clinical
images; do not reproduce copyrighted text or images without permission.

## Troubleshooting

- `Missing dependency: markdown/pyyaml` — install with
  `python3 -m pip install --user markdown pyyaml`.
- No cover generated — install Pillow; the book still builds.
- PDF bookmarks missing — check `chromium`, `pdftotext` and `gs`; see
  `references/export-formats.md`.
- Raster image warning — add an entry to `figures/credits.yaml` with `source`,
  `license` and `url`.
- EPUB check failure — run `check_epub.py` and inspect the named file; the
  builder prints the path.
- Too many/few pages — adjust `target_pages` and the word/figure budget in
  `references/entry-dimensions.md`.

## License

No license has been specified for this repository. Add a `LICENSE` file before
redistributing or using it commercially.
