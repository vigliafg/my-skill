#!/usr/bin/env python3
"""Derive a standard entry or a scheda from a full monografia project.

The default production order is: write the FULL monografia first, then derive
the shorter formats on request. This script scaffolds the derived project from
the source (references, figures, front matter, figure credits) and produces
either:

  --mode draft     a buildable first-pass condensation extracted from the
                   source sections (review and rewrite before release), or
  --mode scaffold  empty target headings with a source map and word budget.

Usage:
    python3 derive.py SOURCE --to standard --out ./polmoniti-standard
    python3 derive.py SOURCE --to scheda --mode scaffold --out ./polmoniti-scheda
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import unicodedata
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("Missing dependency: python3 -m pip install --user pyyaml")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402

TARGETS = {
    "standard": {
        "profile": "entry",
        "length": "standard",
        "target_pages": 30,
        "words": 8_000,
        "illustrations": 3,
        "subtitle_it": "Voce enciclopedica",
        "subtitle_en": "Encyclopedic entry",
        "sections": [
            ("Sintesi", 250),
            ("Punti chiave", 300),
            ("Definizione e inquadramento", 500),
            ("Epidemiologia e impatto", 700),
            ("Eziologia e microbiologia", 700),
            ("Trasmissione e fattori di rischio", 600),
            ("Fisiopatologia", 800),
            ("Presentazione clinica", 700),
            ("Diagnosi e algoritmo", 900),
            ("Diagnosi differenziale", 500),
            ("Trattamento e tabella dosi", 1_100),
            ("Complicanze e popolazioni speciali", 600),
            ("Prevenzione", 400),
            ("Prognosi e follow-up", 400),
            ("Controversie e lacune di evidenza", 350),
            ("Casi clinici e autovalutazione", 400),
            ("Educazione del paziente", 350),
        ],
    },
    "scheda": {
        "profile": "entry",
        "length": "brief",
        "target_pages": 10,
        "words": 3_200,
        "illustrations": 2,
        "subtitle_it": "Scheda sinottica",
        "subtitle_en": "Quick reference",
        "sections": [
            ("Punti chiave", 250),
            ("Definizione", 250),
            ("Epidemiologia", 300),
            ("Eziologia e fattori di rischio", 350),
            ("Presentazione clinica e red flags", 450),
            ("Diagnosi e algoritmo", 600),
            ("Trattamento e tabella dosi", 700),
            ("Prevenzione", 250),
            ("Educazione del paziente", 250),
        ],
    },
}

STOPWORDS = {
    "e", "ed", "il", "lo", "la", "i", "gli", "le", "di", "del", "della", "dei",
    "delle", "da", "dal", "dalla", "in", "nel", "nella", "su", "sul", "per",
    "con", "tra", "fra", "a", "al", "alla", "ai", "alle", "o", "od", "un",
    "uno", "una", "the", "and", "of", "for", "with", "in", "on", "to", "a",
    "an", "or", "at", "by", "from", "as", "is", "are",
}

KEY_SYNONYMS = {
    "sintesi": ["sintesi", "abstract", "riassunto", "summary"],
    "punti": ["punti chiave", "key points", "keypoint"],
    "definizione": ["definizione", "definition", "inquadramento", "scope"],
    "epidemiologia": ["epidemiologia", "epidemiology", "impatto", "burden"],
    "eziologia": ["eziologia", "etiology", "aetiology", "microbiologia"],
    "trasmissione": ["trasmissione", "transmission", "fattori di rischio",
                     "risk factors"],
    "fisiopatologia": ["fisiopatologia", "pathophysiology", "meccanismo"],
    "presentazione": ["presentazione", "clinical presentation", "clinica",
                      "sintomi", "red flags"],
    "diagnosi": ["diagnosi", "diagnosis", "algoritmo", "algorithm"],
    "differenziale": ["differenziale", "differential"],
    "trattamento": ["trattamento", "treatment", "management", "terapia"],
    "complicanze": ["complicanze", "popolazioni speciali", "complications",
                    "special populations"],
    "prevenzione": ["prevenzione", "prevention", "profilassi"],
    "prognosi": ["prognosi", "prognosis", "follow-up"],
    "controversie": ["controversie", "lacune", "controversies", "gaps"],
    "casi": ["casi clinici", "clinical cases", "autovalutazione"],
    "educazione": ["educazione", "patient education", "consigli"],
}


def norm(value: str) -> str:
    value = unicodedata.normalize("NFKD", str(value))
    value = "".join(c for c in value if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def tokens(value: str) -> set[str]:
    return {t for t in norm(value).split() if len(t) > 2 and t not in STOPWORDS}


def score(target: str, source_title: str) -> float:
    t = norm(target)
    s = norm(source_title)
    target_tokens = tokens(target)
    score_value = 0.0
    if not target_tokens:
        return 0.0
    overlap = target_tokens & tokens(source_title)
    score_value += 2.0 * len(overlap) / len(target_tokens)
    if t and (t in s or s in t):
        score_value += 1.0
    for key, synonyms in KEY_SYNONYMS.items():
        if key in target_tokens:
            for syn in synonyms:
                if norm(syn) in s:
                    score_value += 1.5
                    break
    return score_value


def split_sections(ch: build.Chapter) -> list[dict]:
    """Split raw chapter Markdown into h2–h4 sections with their body text."""
    out: list[dict] = []
    current = {"chapter": ch, "title": ch.title, "level": 1, "lines": []}
    for line in ch.raw_body.splitlines():
        m = re.match(r"^(#{2,4})\s+(.+?)\s*$", line)
        if m:
            out.append(current)
            title = re.sub(r"\s*\{#[^}]*\}\s*$", "", m.group(2)).strip()
            current = {"chapter": ch, "title": title,
                       "level": len(m.group(1)), "lines": []}
        else:
            current["lines"].append(line)
    out.append(current)
    return out


def bullets_from(text: str, limit: int = 7) -> list[str]:
    return [line.strip() for line in text.splitlines()
            if re.match(r"^\s*[-*]\s+\S", line)][:limit]


def truncate_words(text: str, budget: int) -> str:
    """Trim to a word budget, keeping whole paragraphs and callout blocks."""
    blocks = re.split(r"\n{2,}", text.strip())
    kept: list[str] = []
    used = 0
    for block in blocks:
        words = len(block.split())
        if kept and used + words > budget:
            break
        kept.append(block.strip())
        used += words
        if used >= budget:
            break
    return "\n\n".join(kept).strip()


def trim_illustration_credits(root: Path, cap: int) -> set[str]:
    """Keep at most `cap` AI illustrations in credits.yaml; return dropped files."""
    path = root / "figures" / "credits.yaml"
    if not path.exists():
        return set()
    data = build.load_yaml(path, {})
    if not isinstance(data, dict):
        return set()
    ai = [name for name, entry in data.items()
          if isinstance(entry, dict)
          and (entry.get("kind") == "illustration"
               or entry.get("generated_by") == "ai")]
    dropped = set(sorted(ai)[cap:])
    for name in dropped:
        data.pop(name, None)
    path.write_text(
        "# Managed by derive.py — only the illustrations kept for this format.\n"
        + yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=100),
        encoding="utf-8")
    return dropped


def trim_illustration_spec(root: Path, dropped: set[str], cap: int) -> None:
    path = root / "figures" / "illustrations.yaml"
    if not path.exists():
        return
    data = build.load_yaml(path, {})
    if not isinstance(data, dict):
        return
    items = []
    for item in (data.get("items") or []):
        file_name = Path(str(item.get("file") or f"figures/{item.get('id')}.png")).name
        if file_name not in dropped:
            items.append(item)
    data["items"] = items[:cap]
    path.write_text(
        "# Managed by derive.py — illustrations kept for this derived format.\n"
        + yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=100),
        encoding="utf-8")


def remove_dropped_images(text: str, dropped: set[str]) -> str:
    if not dropped:
        return text
    out = []
    for line in text.splitlines():
        m = re.search(r"!\[[^\]]*\]\(([^)]+)\)", line)
        if m and Path(m.group(1)).name in dropped:
            continue
        out.append(line)
    return "\n".join(out)


def build_content(book: build.Book, target: dict, *, mode: str,
                  lang: str, dropped: set[str]) -> tuple[str, list[str]]:
    sections = split_sections_for_source(book)
    lines: list[str] = []
    plan: list[str] = ["# Derivation plan", "",
                       f"Source: {book.meta.get('title', '')}", ""]

    for title, budget in target["sections"]:
        ranked = sorted(
            ((score(title, s["title"]), i, s) for i, s in enumerate(sections)),
            key=lambda x: (-x[0], x[1]),
        )
        matches = [s for sc, _, s in ranked if sc > 0.4][:2]
        lines.append(f"## {title}")
        lines.append("")
        sources = ", ".join(
            f"{s['chapter'].title} › {s['title']}" for s in matches) or "—"
        plan.append(f"- **{title}** ({budget} words) → {sources}")

        if mode == "scaffold":
            if matches:
                lines.append("> **Fonte:** " + "; ".join(
                    f"{s['chapter'].title} › {s['title']}" for s in matches))
            else:
                lines.append("> **Fonte:** da selezionare nel documento completo.")
            lines.append("")
            lines.append(f"*Budget: {budget} parole. Sintetizza le sezioni "
                         "fonte, conservando le citazioni.*")
            lines.append("")
            continue

        if not matches:
            lines.append("*Sezione da scrivere sintetizzando il documento "
                         "completo.*")
            lines.append("")
            continue

        if "punti" in tokens(title):
            bullets: list[str] = []
            for s in matches:
                bullets.extend(bullets_from("\n".join(s["lines"])))
            if bullets:
                lines.extend(bullets[:7])
                lines.append("")
                continue

        merged = "\n\n".join("\n".join(s["lines"]).strip() for s in matches)
        merged = remove_dropped_images(merged, dropped)
        lines.append(truncate_words(merged, budget))
        lines.append("")

    return "\n".join(lines).strip() + "\n", plan


def split_sections_for_source(book: build.Book) -> list[dict]:
    sections: list[dict] = []
    for ch in book.chapters:
        if ch.kind == "frontmatter":
            continue
        sections.extend(split_sections(ch))
    return sections


def copy_figures(source: Path, dest: Path) -> None:
    src_fig = source / "figures"
    dst_fig = dest / "figures"
    dst_fig.mkdir(parents=True, exist_ok=True)
    if not src_fig.is_dir():
        return
    for f in sorted(src_fig.rglob("*")):
        if not f.is_file():
            continue
        rel = f.relative_to(src_fig)
        target = dst_fig / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, target)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="Derive standard/scheda from a full monografia.")
    ap.add_argument("project", help="source monografia project")
    ap.add_argument("--to", required=True, choices=sorted(TARGETS))
    ap.add_argument("--out", required=True, help="derived project directory")
    ap.add_argument("--mode", default="draft", choices=["draft", "scaffold"])
    args = ap.parse_args(argv)

    source = Path(args.project).expanduser().resolve()
    dest = Path(args.out).expanduser().resolve()
    if source == dest:
        raise SystemExit("--out must differ from the source project")
    book = build.load_book(source)
    target = TARGETS[args.to]
    lang = build.lang_of(book)

    (dest / "content").mkdir(parents=True, exist_ok=True)
    (dest / "figures").mkdir(parents=True, exist_ok=True)
    (dest / "build").mkdir(exist_ok=True)

    # References and figures are shared with the source.
    shutil.copy2(source / "references.yaml", dest / "references.yaml")
    copy_figures(source, dest)
    dropped = trim_illustration_credits(dest, target["illustrations"])
    trim_illustration_spec(dest, dropped, target["illustrations"])

    # Adapted book.yaml.
    meta = dict(book.meta)
    meta.update({
        "profile": target["profile"],
        "length": target["length"],
        "dimension": args.to,
        "document_type": args.to,
        "target_pages": target["target_pages"],
        "illustration_max": target["illustrations"],
        "subtitle": (target["subtitle_it"] if lang == "it"
                     else target["subtitle_en"]),
        "derived_from": book.meta.get("title", ""),
        "derivation_mode": args.mode,
    })
    (dest / "book.yaml").write_text(
        "# Derived by medical-encyclopedia/derive.py — review before release.\n"
        + yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=100),
        encoding="utf-8")

    # Front matter: copy the source apparatus, adapted.
    front = next((ch for ch in book.chapters if ch.kind == "frontmatter"), None)
    if front is not None:
        header = (
            "---\n"
            f"title: {json.dumps(front.title, ensure_ascii=False)}\n"
            "slug: \"prefazione\"\n"
            "kind: frontmatter\n"
            "---\n\n"
        )
        (dest / "content" / "00-frontmatter.md").write_text(
            header + front.raw_body.strip() + "\n", encoding="utf-8")
    else:
        (dest / "content" / "00-frontmatter.md").write_text(
            "---\ntitle: \"Avvertenza e metodo\"\nslug: \"prefazione\"\n"
            "kind: frontmatter\n---\n\n## Avvertenza\n\n"
            + str(book.meta.get("disclaimer", "")) + "\n", encoding="utf-8")

    body, plan = build_content(book, target, mode=args.mode,
                               lang=lang, dropped=dropped)
    slug = build.slugify(book.meta.get("title", args.to))
    title_value = book.meta.get("title", args.to)
    summary_value = (target["subtitle_it"] if lang == "it"
                     else target["subtitle_en"])
    chapter = (
        "---\n"
        f"title: {json.dumps(str(title_value), ensure_ascii=False)}\n"
        f'slug: "{slug}"\n'
        f"summary: {json.dumps(summary_value, ensure_ascii=False)}\n"
        "---\n\n"
        + body
    )
    (dest / "content" / "01-entry.md").write_text(chapter, encoding="utf-8")

    plan_text = "\n".join(plan) + (
        "\n\n## Before release\n\n"
        "- Rewrite the extracted prose; do not ship mechanical concatenation.\n"
        "- Keep every citation key valid and every claim supported.\n"
        "- Trim figures and tables to the budget of this format.\n"
        "- Run validate.py and build.py.\n"
    )
    (dest / "DERIVATION.md").write_text(plan_text, encoding="utf-8")
    (dest / "OUTLINE.md").write_text(
        f"# Outline — {book.meta.get('title', '')} ({args.to})\n\n"
        f"Target: {target['target_pages']} pages, about {target['words']:,} "
        f"words, {target['illustrations']} AI illustrations.\n\n"
        + "\n".join(f"- {title} ({budget} words)"
                    for title, budget in target["sections"]) + "\n",
        encoding="utf-8")

    print(f"Derived {args.to} project: {dest}")
    print(f"Mode: {args.mode}")
    print(f"Next: review DERIVATION.md and content/, then "
          f"validate.py . && build.py . --formats all")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
