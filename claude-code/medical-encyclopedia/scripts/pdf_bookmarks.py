#!/usr/bin/env python3
"""Add a detailed PDF outline (bookmarks) to a Chromium-printed book.

Usage:
    python3 pdf_bookmarks.py PROJECT --pdf build/book.pdf --out build/book-linked.pdf
    python3 pdf_bookmarks.py PROJECT --html build/book.html --out build/book.pdf

Requires: chromium (or chromium-browser/google-chrome), pdftotext, ghostscript.
The PDF must be printed from the monolithic HTML, so page order matches the
book chapters. Headings (h2–h4) are located by scanning page text; the outline
is nested to the same depth as the HTML sidebar and the EPUB nav.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402


def t_references(book) -> str:
    return build.t(book, "references")


def _descendants(children: list) -> int:
    total = 0
    for _, _, kids in children:
        total += 1 + _descendants(kids)
    return total


def norm(value: str) -> str:
    value = unicodedata.normalize("NFKD", value)
    value = "".join(c for c in value if not unicodedata.combining(c))
    value = value.lower()
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def pdf_string(value: str) -> str:
    """PDF string literal: ASCII uses (escaped), non-ASCII uses UTF-16BE hex."""
    if all(ord(c) < 128 for c in value):
        return "(" + value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") + ")"
    return "<FEFF" + value.encode("utf-16-be").hex().upper() + ">"


def page_count(pdf: Path) -> int:
    out = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, check=True)
    m = re.search(r"^Pages:\s+(\d+)", out.stdout, re.M)
    if not m:
        raise RuntimeError("pdfinfo did not report a page count")
    return int(m.group(1))


def page_text(pdf: Path, page: int) -> str:
    out = subprocess.run(
        ["pdftotext", "-layout", "-f", str(page), "-l", str(page), str(pdf), "-"],
        capture_output=True, text=True, check=True,
    )
    return out.stdout


def find_page(pages: list[str], title: str, start: int) -> int:
    target = norm(title)
    if not target:
        return start
    # Exact line match first, then substring.
    for i in range(max(0, start - 1), len(pages)):
        lines = [norm(line) for line in pages[i].splitlines() if line.strip()]
        if target in lines:
            return i + 1
        if any(line.startswith(target + " ") or line == target for line in lines):
            return i + 1
    for i in range(max(0, start - 1), len(pages)):
        if target in norm(pages[i]):
            return i + 1
    return start


def chromium() -> str:
    for name in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable"):
        path = shutil.which(name)
        if path:
            return path
    raise RuntimeError("Chromium/Chrome not found; install it or pass an existing --pdf")


def print_pdf(html: Path, out: Path) -> None:
    exe = chromium()
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [exe, "--headless", "--no-sandbox", "--disable-gpu",
         f"--print-to-pdf={out}", "--no-pdf-header-footer", html.resolve().as_uri()],
        check=True, capture_output=True, text=True,
    )


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Add detailed PDF bookmarks.")
    ap.add_argument("project")
    ap.add_argument("--pdf", help="existing PDF (printed from book.html)")
    ap.add_argument("--html", help="monolithic HTML; print to PDF if --pdf is absent")
    ap.add_argument("--out", required=True)
    ap.add_argument("--skip-pages", type=int, default=2,
                    help="cover/TOC pages to skip when locating headings (default 2)")
    args = ap.parse_args(argv)

    root = Path(args.project).expanduser().resolve()
    out = Path(args.out).expanduser().resolve()
    if args.pdf:
        pdf = Path(args.pdf).expanduser().resolve()
        if not pdf.exists():
            ap.error(f"PDF not found: {pdf}")
    else:
        if not args.html:
            ap.error("provide --pdf or --html")
        pdf = out
        # Always reprint from HTML: reusing an existing PDF would preserve its
        # old outline and append a second copy of every bookmark.
        if pdf.exists():
            pdf.unlink()
        print_pdf(Path(args.html).expanduser().resolve(), pdf)

    book = build.load_book(root)
    total = page_count(pdf)
    pages = [page_text(pdf, i) for i in range(1, total + 1)]

    # A node is (title, page, children). Chapters contain the same heading tree
    # the HTML sidebar renders, so the PDF outline matches the HTML/EPUB TOC.
    def collect(nodes: list[dict], cursor: int):
        out = []
        for node in nodes:
            h = node["h"]
            page = find_page(pages, h.title, cursor)
            cursor = page
            label = f"{h.number} {h.title}" if h.number else h.title
            children, cursor = collect(node["children"], cursor)
            out.append((label, page, children))
        return out, cursor

    entries: list[tuple[str, int, list]] = []
    cursor = args.skip_pages + 1
    for ch in book.chapters:
        page = find_page(pages, ch.title, cursor)
        cursor = page
        label = f"{ch.number}. {ch.title}" if ch.number > 0 else ch.title
        children, cursor = collect(build.section_tree(ch), cursor)
        entries.append((label, page, children))
    ref_label = t_references(book)
    ref_page = find_page(pages, ref_label, cursor)
    if ref_page == cursor and not any(
            "riferimenti" in p.lower() or "references" in p.lower()
            for p in pages[cursor - 1:]):
        ref_page = find_page(pages, "References", cursor)
    entries.append((ref_label, ref_page, []))

    def emit(items: list[tuple[str, int, list]]) -> list[str]:
        lines: list[str] = []
        for title, page, children in items:
            count = f" /Count {len(children)}" if children else ""
            lines.append(f"[ /Title {pdf_string(title)}{count} /Page {page} /OUT pdfmark")
            lines.extend(emit(children))
        return lines

    lines = emit(entries)
    total_entries = sum(1 + _descendants(c) for _, _, c in entries)
    leaf_entries = sum(_descendants(c) for _, _, c in entries)

    with tempfile.TemporaryDirectory() as td:
        marks = Path(td) / "outline.ps"
        marks.write_text("\n".join(lines) + "\n", encoding="utf-8")
        tmp_out = Path(td) / "linked.pdf"
        subprocess.run(
            ["gs", "-q", "-dBATCH", "-dNOPAUSE", "-sDEVICE=pdfwrite",
             f"-sOutputFile={tmp_out}", str(pdf), str(marks)],
            check=True, capture_output=True, text=True,
        )
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(tmp_out, out)

    print(f"wrote {out} with {total_entries} outline entries "
          f"({len(entries)} chapters, {total_entries - len(entries)} sections "
          "and subsections)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
