#!/usr/bin/env python3
"""Add a detailed PDF outline (bookmarks) to a Chromium-printed book.

Usage:
    python3 pdf_bookmarks.py PROJECT --pdf build/book.pdf --out build/book-linked.pdf
    python3 pdf_bookmarks.py PROJECT --html build/book.html --out build/book.pdf

Requires: chromium (or chromium-browser/google-chrome), pdftotext, ghostscript.
The PDF must be printed from the monolithic HTML, so page order matches the
book chapters. Headings are located by scanning page text.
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
    pdf = Path(args.pdf).expanduser().resolve() if args.pdf else out
    if not pdf.exists():
        if not args.html:
            ap.error("provide --pdf or --html")
        print_pdf(Path(args.html).expanduser().resolve(), pdf)

    book = build.load_book(root)
    total = page_count(pdf)
    pages = [page_text(pdf, i) for i in range(1, total + 1)]

    # (level, title, page) where level 0 = chapter, 1 = section
    entries: list[tuple[int, str, int]] = []
    cursor = args.skip_pages + 1
    for ch in book.chapters:
        page = find_page(pages, ch.title, cursor)
        cursor = page
        sections = [h for h in ch.headings if h.level in (2, 3)]
        entries.append((0, f"{ch.number}. {ch.title}" if ch.number > 0 else ch.title, page))
        for h in sections:
            p = find_page(pages, h.title, cursor)
            cursor = p
            label = f"{h.number} {h.title}" if h.number else h.title
            entries.append((1, label, p))
    ref_page = find_page(pages, "Riferimenti bibliografici", cursor)
    entries.append((0, "Riferimenti bibliografici", ref_page))

    # Build pdfmark. A chapter with /Count N is followed by N section entries.
    lines: list[str] = []
    i = 0
    while i < len(entries):
        level, title, page = entries[i]
        if level == 0:
            children = 0
            j = i + 1
            while j < len(entries) and entries[j][0] == 1:
                children += 1
                j += 1
            count = f" /Count {children}" if children else ""
            lines.append(f"[ /Title {pdf_string(title)}{count} /Page {page} /OUT pdfmark")
            i += 1
        else:
            lines.append(f"[ /Title {pdf_string(title)} /Page {page} /OUT pdfmark")
            i += 1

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

    print(f"wrote {out} with {len(entries)} outline entries "
          f"({sum(1 for e in entries if e[0] == 0)} chapters, "
          f"{sum(1 for e in entries if e[0] == 1)} sections)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
