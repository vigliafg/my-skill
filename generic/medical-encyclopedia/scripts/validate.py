#!/usr/bin/env python3
"""Validate a medical-encyclopedia project before building.

Usage:
    python3 validate.py PROJECT [--strict]

Exit codes: 0 = no errors (warnings allowed), 1 = errors (or warnings with
--strict).
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402
import caption_lint  # noqa: E402

REQUIRED_SECTIONS = {
    "key points": ["punti chiave", "key points"],
    "definition": ["definizione", "definition"],
    "epidemiology": ["epidemiologia", "epidemiology"],
    "etiology": ["eziologia", "etiology", "aetiology"],
    "pathophysiology": ["fisiopatologia", "pathophysiology"],
    "clinical presentation": ["presentazione", "clinical presentation",
                              "clinical features"],
    "diagnosis": ["diagnosi", "diagnosis"],
    "treatment": ["trattamento", "treatment", "management"],
    "prevention": ["prevenzione", "prevention"],
    "prognosis": ["prognosi", "prognosis"],
}

PLACEHOLDERS = re.compile(
    r"\b(TODO|TBD|FIXME|Lorem ipsum|da completare|placeholder|XXX)\b",
    re.I,
)
LENGTH_TARGETS = {
    "brief": (2_500, 6_000),
    "standard": (6_000, 25_000),
    "monograph": (25_000, 35_000),
    "treatise": (70_000, 140_000),
}


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)


def text_of(ch: build.Chapter) -> str:
    return build.strip_tags(ch.html or ch.body).lower()


def has_heading(ch: build.Chapter, needle: str) -> bool:
    needle = needle.lower()
    return any(needle in h.title.lower() for h in ch.headings)


def has_any_heading(ch: build.Chapter, needles: list[str]) -> bool:
    return any(has_heading(ch, n) for n in needles)


def check_book_meta(book: build.Book, rep: Report) -> None:
    meta = book.meta
    for field in ("title", "language", "date", "literature_cutoff"):
        if not meta.get(field):
            rep.error(f"book.yaml: missing required field '{field}'")
    if not meta.get("authors"):
        rep.warn("book.yaml: no authors listed")
    if meta.get("language") not in ("it", "en"):
        rep.warn(f"book.yaml: language '{meta.get('language')}' is not it/en; templates are bilingual")
    if meta.get("profile") not in ("entry", "treatise"):
        rep.warn("book.yaml: profile should be 'entry' or 'treatise'")
    if meta.get("length") not in LENGTH_TARGETS:
        rep.warn("book.yaml: length should be brief/standard/monograph/treatise")
    if meta.get("illustrations") not in (None, "allowed", "required", "off"):
        rep.warn("book.yaml: illustrations should be allowed/required/off")
    doc_type = build.document_type(book)
    cap = build.illustration_limit(book)
    try:
        declared_max = int(meta.get("illustration_max", cap))
    except (TypeError, ValueError):
        declared_max = cap
        rep.warn("book.yaml: illustration_max must be an integer")
    if declared_max > cap:
        rep.warn(
            f"book.yaml: illustration_max {declared_max} exceeds the {doc_type} "
            f"limit of {cap} AI illustrations per document"
        )
    if not meta.get("disclaimer"):
        rep.warn("book.yaml: no explicit disclaimer; the build will use the default")
    cover = meta.get("cover")
    if cover:
        suffix = Path(str(cover)).suffix.lower()
        if suffix not in (".png", ".jpg", ".jpeg"):
            rep.warn("book.yaml: cover should be .png or .jpg for the widest EPUB support")


def check_chapters(book: build.Book, rep: Report) -> None:
    profile = book.meta.get("profile", "entry")
    slugs = set()
    numbers: set[int] = set()
    for ch in book.chapters:
        where = ch.path.name
        if not ch.title.strip():
            rep.error(f"{where}: empty title")
        if not ch.slug.strip():
            rep.error(f"{where}: empty slug")
        if ch.slug in slugs:
            rep.error(f"{where}: duplicate slug '{ch.slug}'")
        slugs.add(ch.slug)
        if ch.number < 0:
            rep.error(f"{where}: negative chapter number")
        if ch.number > 0 and ch.number in numbers:
            rep.error(f"{where}: duplicate chapter number {ch.number}")
        if ch.number > 0:
            numbers.add(ch.number)
        if ch.kind != "frontmatter" and len(ch.raw_body.split()) < 80:
            rep.warn(f"{where}: very short chapter ({len(ch.raw_body.split())} words)")
        if PLACEHOLDERS.search(ch.raw_body):
            rep.error(f"{where}: placeholder text found (TODO/TBD/Lorem/…)")

        # Citation keys resolve (also in front matter).
        for m in re.finditer(r"\[([^\]]*@[^\]]*)\]", ch.body):
            for key in re.findall(r"@([\w.:-]+)", m.group(1)):
                if key not in book.references:
                    rep.error(f"{where}: citation key '{key}' not found in references.yaml")

        # Cross-references resolve.
        for kind, ident in re.findall(r"@(fig|tab|sec|ch)-([\w-]+)", ch.body):
            if kind == "ch":
                if ident not in book.chapters_by_slug:
                    rep.error(f"{where}: unresolved cross-reference '@ch-{ident}'")
                continue
            full = f"{kind}-{ident}"
            ok = {
                "fig": book.figures,
                "tab": book.tables,
                "sec": book.sections,
            }[kind]
            if full not in ok:
                rep.error(f"{where}: unresolved cross-reference '@{full}'")

        # Front matter is apparatus, not a clinical entry.
        if ch.kind == "frontmatter":
            continue

        # Required sections (entry profile is stricter).
        if profile == "entry":
            missing = [label for label, synonyms in REQUIRED_SECTIONS.items()
                       if not has_any_heading(ch, synonyms)]
            if missing:
                rep.warn(f"{where}: missing sections: {', '.join(missing)}")
        else:
            if not has_any_heading(ch, ["punti chiave", "key points"]):
                rep.warn(f"{where}: no key-points section")
            # Citations are inline; the book-level references chapter is generated.

        # Clinical safety and evidence.
        if profile == "entry":
            if "danger" not in ch.raw_body and "red flag" not in text_of(ch):
                rep.warn(f"{where}: no red-flags callout")
            if ch.kind != "frontmatter" and not re.search(r"\[@[\w.:-]+\]", ch.raw_body):
                rep.warn(f"{where}: no inline citations")
            if has_any_heading(ch, ["trattamento", "treatment", "management"]) and "dose" not in ch.raw_body:
                rep.warn(f"{where}: treatment section without a 'dose' callout")


def check_figures(book: build.Book, rep: Report) -> None:
    credits_path = book.root / "figures" / "credits.yaml"
    credits = build.load_yaml(credits_path, {}) if credits_path.exists() else {}
    if not isinstance(credits, dict):
        credits = {}
    referenced = {Path(f.src).name for f in book.figures.values()
                  if Path(f.src).suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".gif")}
    illustrations = build.illustration_credits(book)

    cap = build.illustration_limit(book)
    if len(illustrations) > cap:
        rep.error(
            f"too many AI illustrations: {len(illustrations)} recorded in "
            f"figures/credits.yaml; the {build.document_type(book)} limit is "
            f"{cap} per document"
        )
    mode = book.meta.get("illustrations", "allowed")
    if mode == "off" and illustrations:
        rep.error("book.yaml sets illustrations: off but AI illustrations are present")
    if mode == "required" and not illustrations:
        rep.warn("book.yaml sets illustrations: required but none are recorded")
    for name, entry in illustrations.items():
        if name not in referenced:
            rep.warn(f"AI illustration {name} is recorded but not referenced by any figure")
        if not entry.get("license"):
            rep.error(f"AI illustration {name}: credit has no license")
        for field in ("model", "prompt"):
            if not entry.get(field):
                rep.warn(f"AI illustration {name}: credit has no {field}")
        if not entry.get("internal_caption"):
            rep.warn(
                f"AI illustration {name}: no internal_caption; illustrations "
                "should carry a short explanatory caption inside the image "
                "(the Markdown caption then expands it)"
            )
        if entry.get("reviewed_against_text") is not True:
            rep.warn(
                f"AI illustration {name}: not reviewed against the text; "
                "set reviewed_against_text: true after anatomical/clinical review"
            )

    for fig in book.figures.values():
        where = fig.chapter
        path = (book.root / fig.src).resolve()
        if fig.src.startswith(("http://", "https://")):
            rep.warn(f"{where}: figure {fig.id} uses a remote URL; EPUB/monolithic need a local file")
        elif not path.exists():
            rep.error(f"{where}: figure {fig.id} file not found: {fig.src}")
        if not fig.alt.strip():
            rep.warn(f"{where}: figure {fig.id} has empty alt text")
        if path.suffix.lower() == ".svg" and path.exists():
            svg = path.read_text(encoding="utf-8", errors="ignore")
            if "<title" not in svg:
                rep.warn(f"{where}: figure {fig.id} SVG has no <title>")
            if "<desc" not in svg:
                rep.warn(f"{where}: figure {fig.id} SVG has no <desc>")
        if path.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".gif"):
            entry = credits.get(path.name) or credits.get(fig.src)
            if not entry:
                rep.error(f"{where}: raster figure {fig.id} missing credit in figures/credits.yaml")
            elif not isinstance(entry, dict) or not entry.get("license"):
                rep.warn(f"{where}: raster figure {fig.id} credit has no license")
            elif ("illustration" not in fig.classes.split()
                  and path.name not in illustrations):
                if not entry.get("source"):
                    rep.warn(f"{where}: instrumental image {fig.id} credit has no source")
                if not entry.get("url"):
                    rep.warn(f"{where}: instrumental image {fig.id} credit has no URL")
            if "illustration" not in fig.classes.split() and path.name in illustrations:
                rep.warn(
                    f"{where}: figure {fig.id} is an AI illustration but lacks the "
                    ".illustration class and may be mistaken for a clinical image"
                )

    doc_type = build.document_type(book)
    minimum_imaging = {"monografia": 6, "standard": 2, "scheda": 1}.get(
        doc_type, 2)
    raster = [f for f in book.figures.values()
              if Path(f.src).suffix.lower() in
              (".png", ".jpg", ".jpeg", ".webp", ".gif")
              and Path(f.src).name not in illustrations]
    count = len(raster)
    declared = book.meta.get("imaging_count")
    if declared is not None:
        try:
            if int(declared) != count and count >= minimum_imaging:
                rep.warn(
                    f"book.yaml imaging_count {declared} does not match the "
                    f"{count} raster instrumental image(s) actually referenced"
                )
        except (TypeError, ValueError):
            rep.warn("book.yaml: imaging_count must be an integer")
    mode = book.meta.get("imaging", "required")
    if mode == "required" and count < minimum_imaging:
        msg = (
            f"{doc_type}: {count} instrumental image(s); the default requires "
            f"at least {minimum_imaging} licensed RX/CT/MRI/DXA images "
            "(6–10 for a monografia). AI illustrations do not count. Source "
            "them from PMC Open Access, Wikimedia Commons or CDC/NIH/NCI, "
            "verify the licence and record credit; if none can be licensed, "
            "mark the entry incomplete."
        )
        if doc_type == "monografia":
            rep.error(msg)
        else:
            rep.warn(msg)
    elif mode == "optional" and count == 0:
        rep.warn(
            "imaging: optional is set but the skill default is required with "
            "6–10 licensed instrumental images for a monografia. Set it to "
            "optional only when the user explicitly asks."
        )


def check_captions(book: build.Book, rep: Report) -> None:
    errors, warnings = caption_lint.lint_book(book)
    for error in errors:
        rep.error(error)
    for warning in warnings:
        rep.warn(warning)


def check_tables(book: build.Book, rep: Report) -> None:
    for ch in book.chapters:
        lines = ch.raw_body.splitlines()
        blocks = build.find_table_blocks(lines)
        captioned = len(ch.tables)
        if len(blocks) > captioned:
            rep.warn(
                f"{ch.path.name}: {len(blocks) - captioned} table(s) without a "
                "': caption {#tab-id}' line"
            )
    for tab in book.tables.values():
        if not tab.caption.strip():
            rep.warn(f"table {tab.id}: empty caption")


def check_references(book: build.Book, rep: Report) -> None:
    for key, rec in book.references.items():
        if not rec.get("title"):
            rep.error(f"references.yaml: '{key}' has no title")
        if not rec.get("year"):
            rep.error(f"references.yaml: '{key}' has no year")
        ident = rec.get("doi") or rec.get("pmid") or rec.get("isbn") or rec.get("url")
        if not ident:
            rep.error(f"references.yaml: '{key}' has no doi/pmid/isbn/url")
        doi = str(rec.get("doi", ""))
        if doi and not re.match(r"^10\.\d{4,9}/\S+$", doi):
            rep.warn(f"references.yaml: '{key}' DOI looks malformed: {doi}")
        pmid = str(rec.get("pmid", ""))
        if pmid and not pmid.isdigit():
            rep.warn(f"references.yaml: '{key}' PMID is not numeric: {pmid}")
        url = str(rec.get("url", ""))
        if url and not re.match(r"^https?://", url):
            rep.warn(f"references.yaml: '{key}' URL does not start with http(s): {url}")
        if rec.get("type") == "guideline" and not (rec.get("doi") or rec.get("url") or rec.get("pmid")):
            rep.warn(f"references.yaml: guideline '{key}' has no DOI/URL")

    for key in book.cite_order:
        if key not in book.references:
            rep.error(f"citation '{key}' has no entry in references.yaml")
    for key in book.references:
        if key not in book.cite_num:
            rep.warn(f"references.yaml: '{key}' is never cited")


def check_safety(book: build.Book, rep: Report) -> None:
    front = "\n".join(ch.raw_body for ch in book.chapters
                      if ch.kind == "frontmatter").lower()
    disclaimer = str(book.meta.get("disclaimer", "")).lower()
    combined = front + "\n" + disclaimer
    if not any(s in combined for s in (
            "non sostituisce", "non intende sostituire", "not a substitute",
            "does not replace", "not intended to replace")):
        rep.warn("no explicit medical disclaimer found in book.yaml or front matter")
    if "letteratura" not in front and "literature" not in front:
        rep.warn("front matter does not state the literature cut-off / method")


def check_length(book: build.Book, rep: Report) -> None:
    target = book.meta.get("target_pages")
    words = sum(len(build.strip_tags(ch.html or ch.body).split())
                for ch in book.chapters)
    doc_type = build.document_type(book)
    if doc_type == "monografia" and words < 25_000:
        rep.warn(
            f"monografia has {words:,} words; the default target is "
            "25,000–35,000. Expand pathophysiology, evidence tables, special "
            "populations and worked reasoning; a shorter text is a draft."
        )
    if target:
        target = float(target)
        estimate = (words / 350 + 0.9 * len(book.figures)
                    + 0.7 * len(book.tables) + 0.4 * len(book.chapters))
        if estimate > target * 1.15:
            rep.warn(f"target_pages {target:g}: estimate {estimate:.1f} pages, "
                     "above target; trim or split")
        elif estimate < target * 0.65:
            rep.warn(f"target_pages {target:g}: estimate {estimate:.1f} pages, "
                     "below target; expand the outline")
        return
    length = book.meta.get("length", "standard")
    low, high = LENGTH_TARGETS.get(length, LENGTH_TARGETS["standard"])
    if words < low * 0.6:
        rep.warn(
            f"length '{length}': {words} words, below the target range "
            f"{low:,}–{high:,}; expand the outline rather than padding"
        )
    elif words > high * 1.4:
        rep.warn(f"length '{length}': {words} words, well above {high:,}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Validate a medical encyclopedia project.")
    ap.add_argument("project")
    ap.add_argument("--strict", action="store_true",
                    help="treat warnings as errors")
    args = ap.parse_args(argv)
    root = Path(args.project).expanduser().resolve()
    rep = Report()
    try:
        book = build.load_book(root)
    except SystemExit as e:
        print(f"ERROR: {e}")
        return 1
    for w in book.warnings:
        rep.warn(w)

    check_book_meta(book, rep)
    check_chapters(book, rep)
    check_figures(book, rep)
    check_captions(book, rep)
    check_tables(book, rep)
    check_references(book, rep)
    check_safety(book, rep)
    check_length(book, rep)

    words = sum(len(build.strip_tags(ch.html or ch.body).split())
                for ch in book.chapters)
    print("MEDICAL ENCYCLOPEDIA — VALIDATION")
    print(f"Project: {root}")
    print(f"Chapters: {len(book.chapters)} | Words: {words:,} | "
          f"Est. pages: {words / 350:.1f} | Figures: {len(book.figures)} | "
          f"Illustrations: {len(build.illustration_credits(book))} | "
          f"Tables: {len(book.tables)} | Citations: {len(book.cite_order)}")
    print(f"\nErrors ({len(rep.errors)}):")
    for e in rep.errors:
        print(f"  ✗ {e}")
    if not rep.errors:
        print("  none")
    print(f"\nWarnings ({len(rep.warnings)}):")
    for w in rep.warnings:
        print(f"  ! {w}")
    if not rep.warnings:
        print("  none")

    failed = bool(rep.errors) or (args.strict and bool(rep.warnings))
    print("\nRESULT:", "FAIL" if failed else "PASS")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
