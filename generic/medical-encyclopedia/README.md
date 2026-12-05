# Medical Encyclopedia — generic version

Agent-agnostic version of the `medical-encyclopedia` skill. It produces
evidence-based medical entries and treatises with detailed indexes, original
SVG diagrams, licensed instrumental images, tables and verified references,
exportable as HTML, HTML site, Markdown and EPUB (plus an optional bookmarked
PDF).

Use it with any agent that can read files and run shell commands: Codex,
Cursor, Gemini CLI, a local LLM, a custom agent, or a human editor.

## Requirements

| Dependency | Needed for | Install |
|---|---|---|
| Python 3.10+ (tested 3.13) | all scripts | system package manager |
| `markdown` | HTML/EPUB build | `python3 -m pip install --user markdown` |
| `PyYAML` | book metadata and references | `python3 -m pip install --user pyyaml` |
| Pillow (optional) | generated cover | `python3 -m pip install --user pillow` |
| Chromium/Chrome (optional) | PDF print | system package |
| `pdftotext` (optional) | PDF bookmark page mapping | `poppler-utils` |
| Ghostscript `gs` (optional) | PDF bookmark injection | `ghostscript` |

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
   imaging, dimensions, build commands).
2. `PROMPT.md` — a shorter system prompt to paste into a chat or agent.
3. `references/` — detailed rules for content syntax, medical evidence,
   design, exports and the three dimensions.

Then ask, for example:

> Crea una voce enciclopedica sulla brucellosi, in italiano, per studenti di
> medicina clinica, circa 30 pagine, con figure, tabelle e 2–3 immagini
> strumentali. Esporta HTML, sito, Markdown ed EPUB.

The agent should scaffold a project, research PubMed/PMC and guidelines, draft
chapter by chapter, generate figures, validate references and build the outputs.

## Quick start

```bash
# 1. scaffold (choose a dimension: scheda | standard | monografia)
python3 "$SKILL_DIR/scripts/new_book.py" \
  "Brucellosi: diagnosi e trattamento" \
  --author "Autore" --lang it --dimension standard --out ./brucellosi

# 2. write content/ and figures/, then validate
python3 "$SKILL_DIR/scripts/validate.py" ./brucellosi

# 3. build all formats
python3 "$SKILL_DIR/scripts/build.py" ./brucellosi --formats all

# 4. optional: print PDF with detailed bookmarks
python3 "$SKILL_DIR/scripts/pdf_bookmarks.py" ./brucellosi \
  --html ./brucellosi/build/book.html --out ./brucellosi/build/book.pdf
```

## Outputs

```
build/book.html          # monolithic HTML
build/site/index.html    # multi-page site
build/markdown/book.md   # Markdown + figures
build/book.epub          # EPUB 3
build/book.pdf           # optional, bookmarked
```

## The three dimensions

| | Scheda | Voce standard | Monografia |
|---|---:|---:|---:|
| Pages | 8–12 | 20–30 | 60–100 |
| Words | 2,500–4,000 | 6,000–10,000 | 25,000–35,000 |
| Tables | 2–3 | 5–7 | 12–18 |
| SVG diagrams | 2–3 | 4–6 | 10–15 |
| Graphs | 0–1 | 1–3 | 4–8 |
| Instrumental images | 1–2 | 2–3 | 6–10 |
| References | 8–12 | 20–30 | 50–80 |

Full budgets and project phases: `references/entry-dimensions.md`. Print a
budget with:

```bash
python3 "$SKILL_DIR/scripts/plan.py" --dimension standard --topic "Brucellosi"
```

## Medical and legal notice

This is educational reference material, not medical advice. The builder
enforces a disclaimer, citation resolution, dosing caveats and image credits,
but **clinical review by a qualified professional remains mandatory** before
clinical use or publication. Do not include fabricated references or clinical
images; do not reproduce copyrighted text or images without permission.

## License

No license has been specified for this repository. Add a `LICENSE` file before
redistributing or using it commercially.
