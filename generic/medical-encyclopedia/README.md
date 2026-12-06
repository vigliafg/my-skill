# Medical Encyclopedia — generic version

Agent-agnostic version of the `medical-encyclopedia` skill. It produces
evidence-based medical entries and treatises with detailed indexes, original
SVG diagrams, licensed instrumental images, AI illustrations with in-image
captions, tables and verified references, exportable as HTML, HTML site,
Markdown, EPUB and PDF, and published into a fixed delivery tree.

Use it with any agent that can read files and run shell commands: Codex,
Cursor, Gemini CLI, a local LLM, a custom agent, or a human editor.

## Requirements

| Dependency | Needed for | Install |
|---|---|---|
| Python 3.10+ (tested 3.13) | all scripts | system package manager |
| `markdown` | HTML/EPUB build | `python3 -m pip install --user markdown` |
| `PyYAML` | book metadata and references | `python3 -m pip install --user pyyaml` |
| Pillow (strongly recommended) | cover, image optimisation, **in-image captions** | `python3 -m pip install --user pillow` |
| Chromium/Chrome (for PDF) | PDF print | system package |
| `pdftotext` (for PDF) | PDF bookmark page mapping | `poppler-utils` |
| Ghostscript `gs` (for PDF) | PDF bookmark injection | `ghostscript` |
| `qpdf`, `pdfimages` (optional) | deeper export checks | system package |
| OpenRouter key (for AI illustrations) | `illustrate.py` | `OPENROUTER_API_KEY` or `~/openru.txt` |

## Setup

```bash
git clone https://github.com/vigliafg/my-skill.git
export SKILL_DIR="$PWD/my-skill/generic/medical-encyclopedia"
```

Keep `scripts/`, `references/` and `assets/` together: the scripts locate
their assets relative to their own path.

## How to use it with an agent

Point the agent at:

1. `AGENTS.md` — the full playbook (contracts, evidence rules, figures,
   imaging, dimensions, build commands, deployment).
2. `PROMPT.md` — a shorter system prompt to paste into a chat or agent.
3. `references/` — detailed rules for content syntax, medical evidence,
   design, exports, the three dimensions and captions (`caption-system.md`).

Then ask, for example:

> Crea una monografia sull'osteoporosi, in italiano, per clinici, con 25.000+
> parole, 6–10 immagini strumentali con licenza verificata e illustrazioni
> didattiche. Esporta HTML, sito, Markdown, EPUB e PDF.

The agent should scaffold a monografia, research PubMed/PMC and guidelines,
draft chapter by chapter, source licensed images, generate figures, validate
references and build the delivery tree.

## Quick start

```bash
# 1. scaffold (default: monografia; standard/scheda are derived later)
python3 "$SKILL_DIR/scripts/new_book.py" \
  "Osteoporosi: fisiopatologia, diagnosi e trattamento" \
  --author "Autore" --lang it --out ./osteoporosi

# 2. write content/ toward 25,000+ words and add 6–10 licensed instrumental
#    images; fill figures/captions.yaml with type/panels/key_terms/take_home
python3 "$SKILL_DIR/scripts/validate.py" ./osteoporosi

# 3. lint captions (also run by validate.py)
python3 "$SKILL_DIR/scripts/caption_lint.py" ./osteoporosi

# 4. build all formats and publish the delivery tree
python3 "$SKILL_DIR/scripts/build.py" ./osteoporosi --formats all

# 5. prove images and TOCs in EPUB/PDF
python3 "$SKILL_DIR/scripts/check_exports.py" ./osteoporosi

# 6. optional AI illustrations (with in-image captions and A/B/C labels)
python3 "$SKILL_DIR/scripts/illustrate.py" ./osteoporosi

# 7. derive standard/scheda only on request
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

## The three dimensions

**The monografia is the default and the source.** Standard and scheda are
derived from it on request.

| | Scheda | Voce standard | Monografia |
|---|---:|---:|---:|
| Pages | 8–12 | 20–30 | 60–100 |
| Words | 2,500–4,000 | 6,000–10,000 | 25,000–35,000 |
| Tables | 2–3 | 5–7 | 12–18 |
| SVG diagrams | 2–3 | 4–6 | 10–15 |
| AI illustrations (cap) | 1–2 (2) | 1–3 (3) | 6–10 (10) |
| Instrumental images | 1–2 | 2–3 | 6–10 |
| References | 8–12 | 20–30 | 50–80 |

Full budgets and project phases: `references/entry-dimensions.md`. Print a
budget with:

```bash
python3 "$SKILL_DIR/scripts/plan.py" --dimension monografia --topic "Osteoporosi"
```

## Key features in this version

- **Deployment tree**: all five deliverables under
  `deploy/home/<entry>/<document-type>/`, with a shared `images/` folder and an
  `assets-and-working.zip`.
- **Collapsible left sidebar** on every HTML page, nested to h4, with a
  persisted collapse state and a fixed grid placement (no content squeeze).
- **TOC parity**: HTML sidebar/index, EPUB nav/NCX and PDF outline all use the
  same h2–h4 heading tree; `check_exports.py` verifies it.
- **EPUB image fix**: SVG is kept as external `OEBPS/images/*.svg` with a
  manifest entry, so readers do not show a caption without its image.
- **AI illustrations**: up to 10 for a monografia, with a short
  `internal_caption` composited into the image and an expanded caption below.
- **Caption system**: every figure carries an internal anchor, an external
  decode and a take-home; multi-panel images get A/B/C labels; `caption_lint.py`
  rejects title-only captions and checks panel maps, key terms and take-home.
  Rules and templates: `references/caption-system.md`.
- **Derived formats**: `derive.py` scaffolds standard/scheda from a completed
  monografia with a source map and word budget.
- **PDF integrity**: the PDF is always reprinted from HTML, so bookmarks are
  never duplicated on rebuilds; partial builds do not delete other formats.

## Medical and legal notice

This is educational reference material, not medical advice. The builder
enforces a disclaimer, citation resolution, dosing caveats and image credits,
but **clinical review by a qualified professional remains mandatory** before
clinical use or publication. Do not include fabricated references or clinical
images; do not reproduce copyrighted text or images without permission.

## License

No license has been specified for this repository. Add a `LICENSE` file before
redistributing or using it commercially.
