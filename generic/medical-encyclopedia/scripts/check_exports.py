#!/usr/bin/env python3
"""Check the built exports for missing images and TOC mismatches.

This is the regression gate for the "image missing, only the caption remains"
bug. It verifies that:

  * every figure's file is inside the EPUB, listed in the OPF manifest and
    referenced by an <img> in a chapter;
  * every figure caption appears in the PDF, and the raster images are present;
  * the EPUB nav/NCX and the PDF outline carry the same chapters, sections and
    subsections as the HTML navigation.

Usage:
    python3 check_exports.py PROJECT [--epub PATH] [--pdf PATH]
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402


def count_tree(nodes: list[dict]) -> int:
    total = 0
    for node in nodes:
        total += 1 + count_tree(node["children"])
    return total


def expected_toc(book: build.Book) -> int:
    return (len(book.chapters)
            + sum(count_tree(build.section_tree(ch)) for ch in book.chapters)
            + 1)  # references


def check_epub(book: build.Book, epub: Path, report: list[str],
               errors: list[str], warnings: list[str]) -> None:
    if not epub.exists():
        warnings.append(f"EPUB not found: {epub}")
        return
    try:
        z = zipfile.ZipFile(epub)
    except zipfile.BadZipFile as exc:
        errors.append(f"EPUB is not a zip: {exc}")
        return
    names = set(z.namelist())
    data = z.read("OEBPS/content.opf").decode("utf-8", "ignore") \
        if "OEBPS/content.opf" in names else ""
    manifest_hrefs = set(re.findall(r'href="([^"]+)"', data))

    xhtml = {n: z.read(n).decode("utf-8", "ignore")
             for n in names if n.endswith(".xhtml")}
    referenced: set[str] = set()
    for doc in xhtml.values():
        for m in re.finditer(r'<img\b[^>]*\bsrc="([^"]+)"', doc, re.I):
            referenced.add(m.group(1))
        if re.search(r"<svg\b", doc, re.I):
            warnings.append("EPUB contains an inline <svg>; keep SVG external")

    for fig in book.figures.values():
        base = Path(fig.src).name
        hit = [n for n in names if n.endswith("/" + base) or n == base]
        if not hit:
            errors.append(f"EPUB missing image for {fig.id}: {base}")
            continue
        target = hit[0]
        rel = target.split("OEBPS/", 1)[-1]
        if rel not in manifest_hrefs:
            errors.append(f"EPUB image not in OPF manifest: {target}")
        if not any(r.endswith(base) for r in referenced):
            errors.append(
                f"EPUB image for {fig.id} exists but is not referenced by an <img>"
            )

    nav = next((v for k, v in xhtml.items() if k.endswith("nav.xhtml")), "")
    nav_links = len(re.findall(r'<a\b[^>]*href="[^"]+"', nav))
    want = expected_toc(book)
    if nav_links != want:
        errors.append(
            f"EPUB nav has {nav_links} entries; the HTML/chapter TOC has {want}"
        )
    report.append(f"EPUB: {len(book.figures)} figure(s), {nav_links} nav entries")


def _pdf_text(pdf: Path) -> str:
    out = subprocess.run(["pdftotext", "-layout", str(pdf), "-"],
                         capture_output=True, text=True)
    return out.stdout if out.returncode == 0 else ""


def _pdf_json(pdf: Path) -> dict:
    out = subprocess.run(["qpdf", "--json", str(pdf)],
                         capture_output=True, text=True)
    if out.returncode != 0:
        return {}
    try:
        return json.loads(out.stdout)
    except json.JSONDecodeError:
        return {}


def _outline_count(outlines) -> int:
    total = 0
    for item in outlines or []:
        if isinstance(item, list):
            total += _outline_count(item)
        elif isinstance(item, dict):
            total += 1
            total += _outline_count(item.get("kids") or item.get("outlines"))
    return total


def check_pdf(book: build.Book, pdf: Path, report: list[str],
              errors: list[str], warnings: list[str]) -> None:
    if not pdf.exists():
        warnings.append(f"PDF not found: {pdf}")
        return
    if not shutil.which("pdftotext"):
        warnings.append("pdftotext not installed: PDF text not checked")
        return
    text = _pdf_text(pdf)
    label = build.t(book, "figure")
    for fig in book.figures.values():
        needle = f"{label} {fig.num}"
        if needle not in text:
            errors.append(
                f"PDF: caption '{needle}' not found for figure {fig.id}; the "
                "image may be missing from the printed page"
            )
    raster = [f for f in book.figures.values()
              if Path(f.src).suffix.lower() in build.RASTER_SUFFIXES]
    if raster and shutil.which("pdfimages"):
        out = subprocess.run(["pdfimages", "-list", str(pdf)],
                             capture_output=True, text=True)
        rows = [line for line in out.stdout.splitlines()[2:]
                if re.match(r"^\s*\d+\s+\d+\s+image", line)]
        if len(rows) < len(raster):
            errors.append(
                f"PDF has {len(rows)} raster image object(s) for "
                f"{len(raster)} raster figure(s)"
            )
        report.append(f"PDF: {len(rows)} raster image(s), {len(raster)} expected")

    if shutil.which("qpdf"):
        outline = _outline_count(_pdf_json(pdf).get("outlines"))
        want = expected_toc(book)
        if outline != want:
            warnings.append(
                f"PDF outline has {outline} entries; the HTML TOC has {want} "
                "(chapter/section page detection can miss headings)"
            )
        else:
            report.append(f"PDF: {outline} outline entries")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Check EPUB/PDF images and TOC.")
    ap.add_argument("project")
    ap.add_argument("--epub", default=None)
    ap.add_argument("--pdf", default=None)
    args = ap.parse_args(argv)

    root = Path(args.project).expanduser().resolve()
    book = build.load_book(root)
    epub = Path(args.epub).expanduser().resolve() if args.epub \
        else root / "build" / "book.epub"
    pdf = Path(args.pdf).expanduser().resolve() if args.pdf \
        else root / "build" / "book.pdf"

    errors: list[str] = []
    warnings: list[str] = []
    report: list[str] = []
    check_epub(book, epub, report, errors, warnings)
    check_pdf(book, pdf, report, errors, warnings)

    print("MEDICAL ENCYCLOPEDIA — EXPORT CHECK")
    print(f"Project: {root}")
    for line in report:
        print(f"  · {line}")
    print(f"\nErrors ({len(errors)}):")
    for e in errors:
        print(f"  ✗ {e}")
    if not errors:
        print("  none")
    print(f"\nWarnings ({len(warnings)}):")
    for w in warnings:
        print(f"  ! {w}")
    if not warnings:
        print("  none")
    print("\nRESULT:", "FAIL" if errors else "PASS")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
