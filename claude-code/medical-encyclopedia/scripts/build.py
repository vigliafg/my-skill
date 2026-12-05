#!/usr/bin/env python3
"""Build a medical encyclopedia project into four formats.

Usage:
    python3 build.py PROJECT [--formats all|html,site,md,epub] [--out build]
"""

from __future__ import annotations

import argparse
import base64
import html
import io
import json
import mimetypes
import re
import shutil
import sys
import unicodedata
import uuid
import zipfile
from collections import OrderedDict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    import markdown
except ImportError:  # pragma: no cover
    sys.exit("Missing dependency: python3 -m pip install --user markdown pyyaml")

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("Missing dependency: python3 -m pip install --user markdown pyyaml")

SKILL = Path(__file__).resolve().parent.parent
ASSETS = SKILL / "assets"
DEFAULT_DISCLAIMER = (
    "Quest'opera è materiale educativo e di riferimento. Non sostituisce il "
    "giudizio clinico, le linee guida locali, il foglietto illustrativo o la "
    "consulenza di un professionista sanitario. Le dosi e le indicazioni vanno "
    "verificate sulla fonte primaria e adattate al singolo paziente."
)

CALLOUT_TITLES = {
    "note": "Nota",
    "tip": "Suggerimento",
    "warning": "Attenzione",
    "danger": "Allarme",
    "evidence": "Evidenza",
    "dose": "Dose",
    "key": "Punti chiave",
}

CALLOUT_ALIASES = {"keypoints": "key", "key-points": "key", "box": "note"}


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

@dataclass
class Figure:
    id: str
    num: int
    caption: str
    src: str
    alt: str
    credit: str
    classes: str
    chapter: str


@dataclass
class Table:
    id: str
    num: int
    caption: str
    chapter: str


@dataclass
class Heading:
    level: int
    id: str
    title: str
    chapter: str
    number: str = ""


@dataclass
class Chapter:
    path: Path
    meta: dict
    raw_body: str
    body: str
    number: int
    slug: str
    title: str
    kind: str
    part: str
    summary: str
    out_name: str = ""
    html: str = ""
    figures: list[Figure] = field(default_factory=list)
    tables: list[Table] = field(default_factory=list)
    headings: list[Heading] = field(default_factory=list)


@dataclass
class Book:
    root: Path
    meta: dict
    chapters: list[Chapter]
    references: dict[str, dict]
    figures: dict[str, Figure] = field(default_factory=dict)
    tables: dict[str, Table] = field(default_factory=dict)
    sections: dict[str, Heading] = field(default_factory=dict)
    chapters_by_slug: dict[str, Chapter] = field(default_factory=dict)
    cite_order: list[str] = field(default_factory=list)
    cite_num: dict[str, int] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Utilities
# ---------------------------------------------------------------------------

def slugify(value: str) -> str:
    value = unicodedata.normalize("NFKD", str(value))
    value = "".join(c for c in value if not unicodedata.combining(c))
    value = value.lower()
    value = re.sub(r"[^a-z0-9]+", "-", value).strip("-")
    return value or "sezione"


def esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def strip_tags(value: str) -> str:
    value = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", value,
                   flags=re.S | re.I)
    value = re.sub(r"<[^>]+>", " ", value)
    return html.unescape(re.sub(r"\s+", " ", value)).strip()


def split_front_matter(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        return {}, text
    lines = text.splitlines()
    if lines[0].strip() != "---":
        return {}, text
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            meta = yaml.safe_load("\n".join(lines[1:i])) or {}
            body = "\n".join(lines[i + 1:]).lstrip("\n")
            return meta, body
    return {}, text


def parse_attrs(raw: str) -> tuple[str, str, dict[str, str]]:
    """Parse ``{#id .class key="value"}`` into id, classes, attrs."""
    ident = ""
    classes: list[str] = []
    attrs: dict[str, str] = {}
    for m in re.finditer(r'([\w-]+)\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|(\S+))'
                         r'|#([\w-]+)|\.([\w-]+)', raw):
        if m.group(5):
            ident = m.group(5)
        elif m.group(6):
            classes.append(m.group(6))
        else:
            key = m.group(1)
            val = m.group(2) if m.group(2) is not None else (
                m.group(3) if m.group(3) is not None else m.group(4))
            attrs[key] = val
    return ident, " ".join(classes), attrs


def load_yaml(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return default if data is None else data


# ---------------------------------------------------------------------------
# Loading and structural preparation
# ---------------------------------------------------------------------------

def load_book(root: Path) -> Book:
    meta_path = root / "book.yaml"
    if not meta_path.exists():
        raise SystemExit(f"book.yaml not found in {root}")
    meta = yaml.safe_load(meta_path.read_text(encoding="utf-8")) or {}
    if not meta.get("title"):
        raise SystemExit("book.yaml must define 'title'")

    content_dir = root / "content"
    if not content_dir.is_dir():
        raise SystemExit(f"content/ not found in {root}")

    refs_raw = load_yaml(root / "references.yaml", [])
    references: dict[str, dict] = {}
    if isinstance(refs_raw, list):
        for rec in refs_raw:
            if isinstance(rec, dict) and rec.get("key"):
                references[str(rec["key"])] = rec

    chapters: list[Chapter] = []
    counter = 1
    for path in sorted(content_dir.glob("*.md")):
        fm, body = split_front_matter(path.read_text(encoding="utf-8"))
        title = str(fm.get("title") or path.stem)
        slug = str(fm.get("slug") or slugify(title))
        kind = str(fm.get("kind") or "chapter")
        if fm.get("number") is not None:
            number = int(fm["number"])
        elif kind == "frontmatter":
            number = 0
        else:
            number = counter
            counter += 1
        if number > 0:
            counter = max(counter, number + 1)
        ch = Chapter(
            path=path, meta=fm, raw_body=body, body=body, number=number,
            slug=slug, title=title, kind=kind,
            part=str(fm.get("part") or ""),
            summary=str(fm.get("summary") or ""),
        )
        ch.out_name = f"{number:02d}-{slug}.html"
        chapters.append(ch)

    if not chapters:
        raise SystemExit("no chapters found in content/")

    book = Book(root=root, meta=meta, chapters=chapters,
                references=references)
    for ch in chapters:
        if ch.slug in book.chapters_by_slug:
            book.warnings.append(f"duplicate chapter slug: {ch.slug}")
        book.chapters_by_slug[ch.slug] = ch
    prepare_structure(book)
    return book


def find_table_blocks(lines: list[str]) -> list[tuple[int, int]]:
    sep = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$")
    blocks: list[tuple[int, int]] = []
    i = 0
    while i < len(lines) - 1:
        if "|" in lines[i] and sep.match(lines[i + 1]):
            j = i + 1
            while j + 1 < len(lines) and lines[j + 1].strip() and "|" in lines[j + 1]:
                j += 1
            blocks.append((i, j))
            i = j + 1
        else:
            i += 1
    return blocks


def prepare_tables(body: str, chapter: Chapter, start_num: int) -> tuple[str, list[Table]]:
    lines = body.splitlines()
    blocks = find_table_blocks(lines)
    if not blocks:
        return body, []

    tables: list[Table] = []
    removals: set[int] = set()
    inserts: dict[int, str] = {}
    for idx, (start, end) in enumerate(blocks):
        # Look for a caption after the table, skipping blank lines.
        k = end + 1
        while k < len(lines) and not lines[k].strip():
            k += 1
        if k >= len(lines):
            continue
        m = re.match(r"^:\s+(.+?)\s*$", lines[k])
        if not m:
            continue
        caption_raw = m.group(1).strip()
        id_match = re.search(r"\{#([\w-]+)\}", caption_raw)
        if id_match:
            tab_id = id_match.group(1)
            caption = re.sub(r"\s*\{#[^}]*\}\s*", "", caption_raw).strip()
        else:
            tab_id = f"tab-{chapter.slug}-{len(tables) + 1}"
            caption = caption_raw
        num = start_num + len(tables) + 1
        tables.append(Table(id=tab_id, num=num, caption=caption,
                            chapter=chapter.slug))
        removals.add(k)
        inserts.setdefault(end, f"<!--TABCAP:{tab_id}:{caption}-->")

    if not tables:
        return body, []
    out: list[str] = []
    for i, line in enumerate(lines):
        if i in removals:
            continue
        out.append(line)
        if i in inserts:
            out.append("")
            out.append(inserts[i])
    return "\n".join(out), tables


def prepare_figures(body: str, chapter: Chapter, start_num: int) -> tuple[str, list[Figure]]:
    pattern = re.compile(
        r'!\[([^\]]*)\]\(([^)\s]+)(?:\s+"[^"]*")?\)\{([^}]*)\}')
    figures: list[Figure] = []
    for m in pattern.finditer(body):
        alt, src, attrs_raw = m.group(1), m.group(2), m.group(3)
        ident, classes, attrs = parse_attrs(attrs_raw)
        if not ident.startswith("fig-"):
            continue
        num = start_num + len(figures) + 1
        figures.append(Figure(
            id=ident, num=num, caption=alt, src=src, alt=alt,
            credit=attrs.get("data-credit", attrs.get("credit", "")),
            classes=classes, chapter=chapter.slug,
        ))
    return body, figures


def prepare_headings(body: str, chapter: Chapter, seen: set[str]) -> tuple[str, list[Heading]]:
    headings: list[Heading] = []
    out: list[str] = []
    for line in body.splitlines():
        m = re.match(r"^(#{2,6})\s+(.+?)\s*$", line)
        if not m:
            out.append(line)
            continue
        level = len(m.group(1))
        raw_title = m.group(2)
        id_match = re.search(r"\{#([\w-]+)\}\s*$", raw_title)
        if id_match:
            ident = id_match.group(1)
            title = re.sub(r"\s*\{#[^}]*\}\s*$", "", raw_title).strip()
        else:
            title = raw_title.strip()
            ident = slugify(title)
            base = ident
            n = 2
            while ident in seen:
                ident = f"{base}-{n}"
                n += 1
            line = f"{m.group(1)} {title} {{#{ident}}}"
        seen.add(ident)
        headings.append(Heading(level=level, id=ident, title=title,
                                chapter=chapter.slug))
        out.append(line)
    return "\n".join(out), headings


def assign_heading_numbers(ch: Chapter) -> None:
    """Hierarchical section numbers for the detailed table of contents."""
    if ch.kind == "frontmatter":
        for h in ch.headings:
            h.number = ""
        return
    counters = [0, 0, 0]
    for h in ch.headings:
        if h.level == 2:
            counters[0] += 1
            counters[1] = 0
            counters[2] = 0
            h.number = (f"{ch.number}.{counters[0]}" if ch.number > 0
                        else str(counters[0]))
        elif h.level == 3:
            if counters[0] == 0:
                counters[0] = 1
            counters[1] += 1
            counters[2] = 0
            h.number = (f"{ch.number}.{counters[0]}.{counters[1]}"
                        if ch.number > 0 else f"{counters[0]}.{counters[1]}")
        elif h.level == 4:
            if counters[0] == 0:
                counters[0] = 1
            if counters[1] == 0:
                counters[1] = 1
            counters[2] += 1
            h.number = (f"{ch.number}.{counters[0]}.{counters[1]}.{counters[2]}"
                        if ch.number > 0
                        else f"{counters[0]}.{counters[1]}.{counters[2]}")
        else:
            h.number = ""


def prepare_structure(book: Book) -> None:
    fig_num = 0
    tab_num = 0
    seen_sections: set[str] = set()
    for ch in book.chapters:
        body, ch.tables = prepare_tables(ch.body, ch, tab_num)
        tab_num += len(ch.tables)
        body, ch.figures = prepare_figures(body, ch, fig_num)
        fig_num += len(ch.figures)
        body, ch.headings = prepare_headings(body, ch, seen_sections)
        assign_heading_numbers(ch)
        ch.body = body
        for f in ch.figures:
            if f.id in book.figures:
                book.warnings.append(f"duplicate figure id: {f.id}")
            book.figures[f.id] = f
        for t in ch.tables:
            if t.id in book.tables:
                book.warnings.append(f"duplicate table id: {t.id}")
            book.tables[t.id] = t
        for h in ch.headings:
            book.sections[h.id] = h

    # Citations, in order of first appearance.
    for ch in book.chapters:
        for m in re.finditer(r"\[([^\]]*@[^\]]*)\]", ch.body):
            for key in re.findall(r"@([\w.:-]+)", m.group(1)):
                if key not in book.cite_num:
                    book.cite_order.append(key)
                    book.cite_num[key] = len(book.cite_order)


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

def cite_html(keys: list[str], book: Book) -> str:
    parts = []
    for key in sorted(keys, key=lambda k: book.cite_num.get(k, 10**6)):
        num = book.cite_num.get(key)
        if num is None:
            continue
        parts.append(f'<a href="riferimenti.html#ref-{esc(key)}">{num}</a>')
    if not parts:
        return ""
    return f'<sup class="cite">[{", ".join(parts)}]</sup>'


def replace_citations(body: str, book: Book) -> str:
    def repl(m):
        inner = m.group(1)
        keys = re.findall(r"@([\w.:-]+)", inner)
        return cite_html(keys, book) or m.group(0)
    return re.sub(r"\[([^\]]*@[^\]]*)\]", repl, body)


def replace_xrefs(body: str, book: Book) -> str:
    def repl(m):
        kind = m.group(1)
        ident = f"{kind}-{m.group(2)}"
        if kind == "fig":
            fig = book.figures.get(ident)
            if not fig:
                return m.group(0)
            ch = book.chapters_by_slug.get(fig.chapter)
            target = f"{ch.out_name}#{fig.id}" if ch else f"#{fig.id}"
            return f'<a class="xref" href="{target}">Fig. {fig.num}</a>'
        if kind == "tab":
            tab = book.tables.get(ident)
            if not tab:
                return m.group(0)
            ch = book.chapters_by_slug.get(tab.chapter)
            target = f"{ch.out_name}#{tab.id}" if ch else f"#{tab.id}"
            return f'<a class="xref" href="{target}">Tabella {tab.num}</a>'
        if kind == "sec":
            sect = book.sections.get(ident)
            if not sect:
                return m.group(0)
            ch = book.chapters_by_slug.get(sect.chapter)
            target = f"{ch.out_name}#{sect.id}" if ch else f"#{sect.id}"
            return f'<a class="xref" href="{target}">{esc(sect.title)}</a>'
        if kind == "ch":
            ch = book.chapters_by_slug.get(m.group(2))
            if not ch:
                return m.group(0)
            return f'<a class="xref" href="{ch.out_name}">{esc(ch.title)}</a>'
        return m.group(0)
    return re.sub(r"@(fig|tab|sec|ch)-([\w-]+)", repl, body)


def replace_callouts(body: str) -> str:
    pattern = re.compile(
        r"^:::\s*(?:callout\s+)?([\w-]+)\s*(?:\"([^\"]*)\")?\s*$"
        r"(.*?)"
        r"^:::\s*$",
        re.M | re.S,
    )

    def repl(m):
        kind_raw = m.group(1).lower()
        title = m.group(2)
        inner = m.group(3).strip("\n")
        kind = CALLOUT_ALIASES.get(kind_raw, kind_raw)
        if kind not in CALLOUT_TITLES:
            return m.group(0)
        if not title:
            title = CALLOUT_TITLES[kind]
        return (f'\n<div class="callout callout-{kind}" markdown="1">\n'
                f'<div class="callout-title">{esc(title)}</div>\n\n'
                f'{inner}\n\n</div>\n')
    return pattern.sub(repl, body)


def wrap_figures(out: str, book: Book) -> str:
    pattern = re.compile(
        r'<p>\s*(<img\b[^>]*\bid="(fig-[\w-]+)"[^>]*>)\s*</p>',
        re.I | re.S,
    )

    def repl(m):
        img_tag, fig_id = m.group(1), m.group(2)
        fig = book.figures.get(fig_id)
        if not fig:
            return m.group(0)
        # The <figure> owns the id; remove it from the inner <img> to avoid
        # duplicate anchor targets in HTML/EPUB.
        img_tag = re.sub(r'\s+id="[^"]*"', '', img_tag, count=1)
        src = re.search(r'\bsrc="([^"]*)"', img_tag)
        alt = re.search(r'\balt="([^"]*)"', img_tag)
        alt_text = html.unescape(alt.group(1)) if alt else fig.caption
        classes = "figure"
        if "plate" in fig.classes.split():
            classes += " plate"
        if "wide" in fig.classes.split():
            classes += " wide"
        credit = (f'<span class="credit">{esc(fig.credit)}</span>'
                  if fig.credit else "")
        return (
            f'<figure class="{classes}" id="{esc(fig.id)}">\n'
            f'{img_tag}\n'
            f'<figcaption><span class="fig-label">Fig. {fig.num}.</span> '
            f'{esc(fig.caption)}{credit}</figcaption>\n'
            f'</figure>'
        )
    return pattern.sub(repl, out)


def wrap_tables(out: str, book: Book) -> str:
    pattern = re.compile(
        r'(<table\b.*?</table>)\s*<!--TABCAP:([\w-]+):(.*?)-->',
        re.S,
    )

    def repl(m):
        table_html, tab_id, caption = m.group(1), m.group(2), m.group(3)
        tab = book.tables.get(tab_id)
        num = tab.num if tab else 0
        return (
            f'<figure class="table-figure" id="{esc(tab_id)}">\n'
            f'<figcaption><span class="tab-label">Tabella {num}.</span> '
            f'{esc(caption)}</figcaption>\n'
            f'<div class="table-wrap">{table_html}</div>\n'
            f'</figure>'
        )
    return pattern.sub(repl, out)


def render_chapter(ch: Chapter, book: Book) -> None:
    body = ch.body
    body = replace_citations(body, book)
    body = replace_xrefs(body, book)
    body = replace_callouts(body)

    md = markdown.Markdown(
        extensions=["extra", "sane_lists", "toc"],
        extension_configs={
            "toc": {"permalink": False, "toc_depth": "2-4", "slugify": slugify}
        },
        output_format="html5",
    )
    out = md.convert(body)
    out = wrap_figures(out, book)
    out = wrap_tables(out, book)
    out = re.sub(r"<p>\s*</p>", "", out)
    out = re.sub(r"\n{3,}", "\n\n", out)

    number = ""
    if ch.number > 0:
        number = f'<p class="chapter-kicker">Capitolo {ch.number}</p>'
    summary = (f'<p class="chapter-summary">{esc(ch.summary)}</p>'
               if ch.summary else "")
    ch.html = (
        f'<section class="chapter" id="ch-{ch.number:02d}">\n'
        f'<header class="chapter-header">\n{number}\n'
        f'<h1 class="chapter-title">{esc(ch.title)}</h1>\n{summary}\n'
        f'<div class="chapter-rule"></div>\n</header>\n'
        f'{out}\n</section>'
    )


# ---------------------------------------------------------------------------
# References
# ---------------------------------------------------------------------------

def format_reference(rec: dict) -> str:
    authors = rec.get("authors") or rec.get("author") or ""
    if isinstance(authors, list):
        authors = ", ".join(str(a) for a in authors)
    title = str(rec.get("title", "")).strip()
    journal = str(rec.get("journal", "")).strip()
    year = str(rec.get("year", "")).strip()
    volume = str(rec.get("volume", "")).strip()
    issue = str(rec.get("issue", "")).strip()
    pages = str(rec.get("pages", "")).strip()
    doi = str(rec.get("doi", "")).strip()
    pmid = str(rec.get("pmid", "")).strip()
    url = str(rec.get("url", "")).strip()
    accessed = str(rec.get("accessed", "")).strip()
    publisher = str(rec.get("publisher", "")).strip()
    place = str(rec.get("place", "")).strip()
    edition = str(rec.get("edition", "")).strip()
    isbn = str(rec.get("isbn", "")).strip()
    typ = str(rec.get("type", "")).lower()

    parts: list[str] = []
    if authors:
        parts.append(f"{esc(str(authors).rstrip('.'))}.")
    if title:
        title = title.rstrip('.')
        parts.append(f"<em>{esc(title)}</em>." if typ in ("book", "report")
                     else f"{esc(title)}.")
    if typ == "book":
        book_bits = []
        if edition:
            book_bits.append(f"{esc(edition)} ed.")
        if place:
            book_bits.append(esc(place))
        if publisher:
            book_bits.append(esc(publisher))
        if year:
            book_bits.append(esc(year))
        if book_bits:
            parts.append(", ".join(book_bits) + ".")
        if isbn:
            parts.append(f"ISBN {esc(isbn)}.")
    else:
        tail = ""
        if journal:
            tail = f"<em>{esc(journal)}</em>"
        if year:
            tail += (". " if tail else "") + esc(year)
        if volume:
            tail += f";{esc(volume)}"
            if issue:
                tail += f"({esc(issue)})"
        if pages:
            tail += f":{esc(pages)}"
        if tail:
            parts.append(tail + ".")
        if publisher and typ in ("report",):
            parts.append(esc(publisher) + ".")
    if doi:
        parts.append(f'<span class="ref-doi">doi: <a href="https://doi.org/{esc(doi)}">{esc(doi)}</a></span>')
    if pmid:
        parts.append(f'<span class="ref-pmid">PMID: <a href="https://pubmed.ncbi.nlm.nih.gov/{esc(pmid)}/">{esc(pmid)}</a></span>')
    if url:
        label = esc(url)
        parts.append(f'<a href="{esc(url)}">{label}</a>')
    if accessed:
        parts.append(f"Consultato il {esc(accessed)}.")
    return " ".join(p for p in parts if p)


def render_references(book: Book) -> str:
    cited = [k for k in book.cite_order if k in book.references]
    missing = [k for k in book.cite_order if k not in book.references]
    for k in missing:
        book.warnings.append(f"citation key not found in references.yaml: {k}")
    items = []
    for key in cited:
        rec = book.references[key]
        items.append(f'<li id="ref-{esc(key)}">{format_reference(rec)}</li>')
    if book.meta.get("include_uncited"):
        for key, rec in book.references.items():
            if key not in book.cite_num:
                items.append(f'<li id="ref-{esc(key)}">{format_reference(rec)}</li>')
    if not items:
        items.append("<li>Nessun riferimento citato.</li>")
    return ('<section class="chapter" id="riferimenti">\n'
            '<header class="chapter-header">\n'
            '<p class="chapter-kicker">Apparato</p>\n'
            '<h1 class="chapter-title">Riferimenti bibliografici</h1>\n'
            '<div class="chapter-rule"></div>\n</header>\n'
            f'<ol class="refs">\n{"".join(items)}\n</ol>\n</section>')


# ---------------------------------------------------------------------------
# TOC and page shell
# ---------------------------------------------------------------------------

def toc_groups(book: Book):
    groups: "OrderedDict[str, list[Chapter]]" = OrderedDict()
    for ch in book.chapters:
        part = ch.part
        if not part:
            part = "Prefazione" if ch.kind == "frontmatter" else ""
        groups.setdefault(part, []).append(ch)
    return groups


def chapter_href(ch: Chapter, mode: str) -> str:
    if mode == "monolithic":
        return f"#ch-{ch.number:02d}"
    if mode == "epub":
        return ch.out_name.replace(".html", ".xhtml")
    return ch.out_name


def section_href(ch: Chapter, h: Heading, mode: str) -> str:
    if mode == "monolithic":
        return f"#{h.id}"
    return f"{chapter_href(ch, mode)}#{h.id}"


def chapter_sections(ch: Chapter) -> list[Heading]:
    return [h for h in ch.headings if h.level in (2, 3)]


def section_label(h: Heading) -> str:
    num = (f'<span class="toc-num">{esc(h.number)}</span>'
           if h.number else "")
    return f"{num} {esc(h.title)}" if num else esc(h.title)


def build_toc(book: Book, mode: str, current_slug: str | None = None) -> str:
    """Collapsible, detailed sidebar navigation (chapters + sections)."""
    groups = toc_groups(book)
    out = ['<nav class="toc" aria-label="Indice dettagliato">']
    for part, chapters in groups.items():
        if part:
            out.append(f'<p class="toc-part">{esc(part)}</p>')
        out.append('<ul class="toc-list">')
        for ch in chapters:
            href = chapter_href(ch, mode)
            active = " is-active" if current_slug == ch.slug else ""
            num = (f'<span class="toc-num">{ch.number:02d}</span>'
                   if ch.number > 0 else '<span class="toc-num">·</span>')
            search = f"{ch.title} {ch.meta.get('keywords', '')}"
            out.append(f'<li class="toc-chapter">')
            out.append(
                f'<a class="toc-link{active}" href="{href}" '
                f'data-search="{esc(search.lower())}">{num} {esc(ch.title)}</a>'
            )
            sections = chapter_sections(ch)
            if sections:
                open_attr = " open" if current_slug == ch.slug else ""
                out.append(f'<details class="toc-sub-details"{open_attr}>'
                           '<summary>Sezioni</summary><ul class="toc-sub">')
                for h in sections:
                    out.append(
                        f'<li><a class="toc-sublink" '
                        f'href="{section_href(ch, h, mode)}">'
                        f'{section_label(h)}</a></li>'
                    )
                out.append('</ul></details>')
            out.append('</li>')
        out.append('</ul>')
    if mode == "monolithic":
        href = "#riferimenti"
    elif mode == "epub":
        href = "riferimenti.xhtml"
    else:
        href = "riferimenti.html"
    out.append('<p class="toc-part">Apparato</p><ul class="toc-list">'
               f'<li><a class="toc-link" href="{href}">'
               '<span class="toc-num">·</span>Riferimenti bibliografici</a></li>'
               '</ul>')
    out.append("</nav>")
    out.append('<p class="toc-empty" style="display:none">Nessun capitolo trovato.</p>')
    return "\n".join(out)


def build_detailed_toc(book: Book, mode: str) -> str:
    """Full, always-expanded index for the index page / printed book."""
    groups = toc_groups(book)
    out = ['<ul class="toc-detailed">']
    for part, chapters in groups.items():
        if part:
            out.append(f'<li class="toc-part-item"><p class="toc-part">'
                       f'{esc(part)}</p></li>')
        for ch in chapters:
            href = chapter_href(ch, mode)
            num = (f'<span class="toc-num">{ch.number:02d}</span>'
                   if ch.number > 0 else '<span class="toc-num">·</span>')
            out.append(f'<li class="toc-detailed-chapter">')
            out.append(f'<a class="toc-link" href="{href}">{num} {esc(ch.title)}</a>')
            sections = chapter_sections(ch)
            if sections:
                out.append('<ul class="toc-sub">')
                for h in sections:
                    out.append(
                        f'<li><a class="toc-sublink" '
                        f'href="{section_href(ch, h, mode)}">'
                        f'{section_label(h)}</a></li>'
                    )
                out.append('</ul>')
            out.append('</li>')
    if mode == "monolithic":
        href = "#riferimenti"
    elif mode == "epub":
        href = "riferimenti.xhtml"
    else:
        href = "riferimenti.html"
    out.append(f'<li class="toc-detailed-chapter"><a class="toc-link" href="{href}">'
               '<span class="toc-num">·</span>Riferimenti bibliografici</a></li>')
    out.append('</ul>')
    return "\n".join(out)


def build_epub_nav(book: Book) -> str:
    groups = toc_groups(book)
    out = ["<ol>"]
    for part, chapters in groups.items():
        if part:
            out.append(f"<li><span>{esc(part)}</span><ol>")
            for ch in chapters:
                href = ch.out_name.replace(".html", ".xhtml")
                out.append(f'<li><a href="{href}">{esc(ch.title)}</a>')
                sections = chapter_sections(ch)
                if sections:
                    out.append("<ol>")
                    for h in sections:
                        out.append(f'<li><a href="{href}#{h.id}">'
                                   f'{esc(h.number + " " if h.number else "")}'
                                   f'{esc(h.title)}</a></li>')
                    out.append("</ol>")
                out.append("</li>")
            out.append("</ol></li>")
        else:
            for ch in chapters:
                href = ch.out_name.replace(".html", ".xhtml")
                out.append(f'<li><a href="{href}">{esc(ch.title)}</a>')
                sections = chapter_sections(ch)
                if sections:
                    out.append("<ol>")
                    for h in sections:
                        out.append(f'<li><a href="{href}#{h.id}">'
                                   f'{esc(h.number + " " if h.number else "")}'
                                   f'{esc(h.title)}</a></li>')
                    out.append("</ol>")
                out.append("</li>")
    out.append('<li><a href="riferimenti.xhtml">Riferimenti bibliografici</a></li>')
    out.append("</ol>")
    return "".join(out)


def theme_toggle() -> str:
    return ('<button class="icon-btn" type="button" data-theme-toggle '
            'aria-label="Cambia tema">'
            '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            'stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="4"/>'
            '<path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4'
            'M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>'
            'Tema</button>')


def page_shell(book: Book, title: str, content: str, toc: str,
               *, mode: str = "site", css: str = "", js: str = "",
               body_class: str = "") -> str:
    lang = book.meta.get("language", "it")
    book_home = "#main" if mode == "monolithic" else "index.html"
    description = str(book.meta.get("description", "")).strip()
    accent = str(book.meta.get("accent", "")).strip()
    head_assets = ""
    if mode == "monolithic":
        head_assets = f"<style>\n{css}\n</style>"
        if accent:
            head_assets += f"\n<style>:root{{--accent:{esc(accent)}}}</style>"
        end_assets = f"<script>\n{js}\n</script>"
        css_link = ""
    else:
        css_link = '<link rel="stylesheet" href="assets/book.css">'
        if accent:
            css_link += f'\n<style>:root{{--accent:{esc(accent)}}}</style>'
        head_assets = css_link
        end_assets = '<script src="assets/book.js" defer></script>'
    disclaimer = esc(book.meta.get("disclaimer") or DEFAULT_DISCLAIMER)
    footer = (
        '<footer class="site-footer">'
        f'<p>{disclaimer}</p>'
        f'<p>{esc(book.meta.get("license", ""))}</p>'
        '</footer>'
    )
    return f"""<!doctype html>
<html lang="{esc(lang)}" data-theme="auto">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
{head_assets}
</head>
<body class="{body_class}">
<a class="skip-link" href="#main">Salta al contenuto</a>
<div class="layout">
<aside class="sidebar">
<div class="sidebar-inner">
<a class="book-id" href="{book_home}">{esc(book.meta.get('title', ''))}</a>
<p class="book-title">{esc(book.meta.get('title', ''))}</p>
<p class="book-subtitle">{esc(book.meta.get('subtitle', ''))}</p>
<div class="controls">{theme_toggle()}<button class="icon-btn" type="button" data-print aria-label="Stampa">Stampa</button></div>
<input class="toc-search" type="search" placeholder="Cerca nell'indice…" aria-label="Cerca nell'indice" data-toc-search>
<details class="toc-details" open>
<summary>Indice</summary>
{toc}
</details>
</div>
</aside>
<main class="content" id="main">
<div class="page">
{content}
</div>
</main>
</div>
{footer}
{end_assets}
</body>
</html>
"""


def cover_html(book: Book, *, for_site: bool = True,
               cover_path: Path | None = None) -> str:
    meta = book.meta
    authors = meta.get("authors") or []
    if isinstance(authors, str):
        authors = [authors]
    author_line = ", ".join(str(a) for a in authors)
    date = meta.get("date", "")
    edition = meta.get("edition", "")
    description = str(meta.get("description", "")).strip()
    disclaimer = esc(meta.get("disclaimer") or DEFAULT_DISCLAIMER)
    cover_img = ""
    if for_site and cover_path and cover_path.exists():
        cover_img = (f'<img src="assets/{esc(cover_path.name)}" alt="" '
                     'style="max-width:280px;border-radius:10px;border:1px solid var(--line);margin-bottom:1.5rem">')
    return f"""<header class="cover">
<p class="cover-kicker">Opera di riferimento medico</p>
{cover_img}
<h1 class="cover-title">{esc(meta.get('title', ''))}</h1>
<p class="cover-subtitle">{esc(meta.get('subtitle', ''))}</p>
<p class="cover-meta"><span>{esc(author_line)}</span><span>Edizione {esc(edition)}</span><span>{esc(date)}</span></p>
<p class="cover-abstract">{esc(description)}</p>
<p class="cover-abstract" style="font-size:.88rem;color:var(--muted)">{disclaimer}</p>
</header>"""


# ---------------------------------------------------------------------------
# HTML asset handling
# ---------------------------------------------------------------------------

def inline_svgs(fragment: str, root: Path) -> str:
    pattern = re.compile(
        r'<img\b([^>]*?)\bsrc="([^"]+\.svg)"([^>]*)>', re.I)

    def repl(m):
        before, src, after = m.group(1), m.group(2), m.group(3)
        path = (root / src).resolve()
        if not path.exists():
            return m.group(0)
        svg = path.read_text(encoding="utf-8")
        svg = re.sub(r"<\?xml[^>]*\?>\s*", "", svg)
        alt = re.search(r'\balt="([^"]*)"', before + " " + after)
        label = esc(html.unescape(alt.group(1))) if alt else ""
        return (f'<div class="svg-wrap" role="img" aria-label="{label}">\n'
                f'{svg}\n</div>')
    return pattern.sub(repl, fragment)


def inline_raster(fragment: str, root: Path) -> str:
    pattern = re.compile(r'(<img\b[^>]*?\bsrc=")([^"]+\.(?:png|jpe?g|webp|gif))(")', re.I)

    def repl(m):
        path = (root / m.group(2)).resolve()
        if not path.exists():
            return m.group(0)
        mime = mimetypes.guess_type(path.name)[0] or "image/png"
        data = base64.b64encode(path.read_bytes()).decode("ascii")
        return f'{m.group(1)}data:{mime};base64,{data}{m.group(3)}'
    return pattern.sub(repl, fragment)


def rewrite_for_epub(fragment: str) -> str:
    fragment = fragment.replace('href="riferimenti.html', 'href="riferimenti.xhtml')
    fragment = re.sub(r'href="(\d\d-[^"]+?)\.html', r'href="\1.xhtml', fragment)
    fragment = fragment.replace('src="figures/', 'src="images/')
    return fragment


def rewrite_for_monolithic(fragment: str, book: Book) -> str:
    mapping = {ch.out_name: f"#ch-{ch.number:02d}" for ch in book.chapters}
    mapping["riferimenti.html"] = "#riferimenti"

    def repl(m):
        target = m.group(1)
        frag = m.group(2) or ""
        if target == "riferimenti.html":
            return f'href="{frag or "#riferimenti"}"'
        if target in mapping:
            # In the monolithic book every chapter is on the same page, so a
            # fragment alone is the correct target.
            return f'href="{frag}"' if frag else f'href="{mapping[target]}"'
        return m.group(0)
    return re.sub(r'href="([^"#]+\.html)(#[^"]*)?"', repl, fragment)


# ---------------------------------------------------------------------------
# Builders
# ---------------------------------------------------------------------------

def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def build_site(book: Book, out: Path, css: str, js: str,
               cover_path: Path | None = None) -> None:
    site = out / "site"
    if site.exists():
        shutil.rmtree(site)
    (site / "assets").mkdir(parents=True)
    (site / "figures").mkdir()
    write_text(site / "assets" / "book.css", css)
    write_text(site / "assets" / "book.js", js)
    if cover_path and cover_path.exists():
        shutil.copy2(cover_path, site / "assets" / cover_path.name)

    # Copy figures (SVG is also inlined, but keep the files for reuse).
    figdir = book.root / "figures"
    if figdir.is_dir():
        for f in figdir.iterdir():
            if f.is_file():
                shutil.copy2(f, site / "figures" / f.name)

    toc_site = build_toc(book, "site")

    # Index: full, always-expanded detailed TOC.
    home_toc = ('<div class="home-toc"><h2>Indice dettagliato</h2>'
                + build_detailed_toc(book, "site") + "</div>")
    index_content = cover_html(book, cover_path=cover_path) + home_toc
    write_text(site / "index.html",
               page_shell(book, book.meta["title"], index_content, toc_site,
                          mode="site", css=css, js=js))

    for i, ch in enumerate(book.chapters):
        body = inline_svgs(ch.html, book.root)
        body = inline_raster(body, book.root)
        prev_link = ""
        next_link = ""
        if i > 0:
            p = book.chapters[i - 1]
            prev_link = (f'<a href="{p.out_name}"><span class="dir">Precedente</span>'
                         f'{esc(p.title)}</a>')
        if i + 1 < len(book.chapters):
            n = book.chapters[i + 1]
            next_link = (f'<a class="next" href="{n.out_name}"><span class="dir">Successivo</span>'
                         f'{esc(n.title)}</a>')
        pager = f'<nav class="pager" aria-label="Navigazione capitoli">{prev_link}{next_link}</nav>'
        header = ('<header class="site-header"><div class="crumbs">'
                  f'<a href="index.html">{esc(book.meta["title"])}</a>'
                  f'<span>/</span><span>{esc(ch.title)}</span></div>'
                  f'<span>{ch.number:02d}</span></header>')
        page_toc = build_toc(book, "site", current_slug=ch.slug)
        write_text(site / ch.out_name,
                   page_shell(book, f"{ch.title} — {book.meta['title']}",
                              header + body + pager, page_toc,
                              mode="site", css=css, js=js))

    refs = render_references(book)
    refs = inline_svgs(refs, book.root)
    header = ('<header class="site-header"><div class="crumbs">'
              f'<a href="index.html">{esc(book.meta["title"])}</a>'
              '<span>/</span><span>Riferimenti</span></div></header>')
    write_text(site / "riferimenti.html",
               page_shell(book, f"Riferimenti — {book.meta['title']}",
                          header + refs, toc_site, mode="site", css=css, js=js))


def build_monolithic(book: Book, out: Path, css: str, js: str) -> None:
    toc_mono = build_toc(book, "monolithic")
    parts = [cover_html(book, for_site=False)]
    parts.append('<section class="detailed-toc" id="indice-dettagliato">'
                 '<h2>Indice dettagliato</h2>'
                 + build_detailed_toc(book, "monolithic") + '</section>')
    for ch in book.chapters:
        body = inline_svgs(ch.html, book.root)
        body = inline_raster(body, book.root)
        body = rewrite_for_monolithic(body, book)
        parts.append(body)
    refs = inline_svgs(render_references(book), book.root)
    parts.append(refs)
    content = "\n".join(parts)
    html_doc = page_shell(book, book.meta["title"], content, toc_mono,
                          mode="monolithic", css=css, js=js,
                          body_class="monolithic")
    write_text(out / "book.html", html_doc)


def md_cite(body: str, book: Book) -> str:
    def repl(m):
        keys = re.findall(r"@([\w.:-]+)", m.group(1))
        nums = [str(book.cite_num[k]) for k in
                sorted(keys, key=lambda k: book.cite_num.get(k, 10**6))
                if k in book.cite_num]
        return f"[{', '.join(nums)}]" if nums else m.group(0)
    return re.sub(r"\[([^\]]*@[^\]]*)\]", repl, body)


def md_xrefs(body: str, book: Book) -> str:
    def repl(m):
        kind = m.group(1)
        ident = f"{kind}-{m.group(2)}"
        if kind == "fig" and ident in book.figures:
            return f"Fig. {book.figures[ident].num}"
        if kind == "tab" and ident in book.tables:
            return f"Tabella {book.tables[ident].num}"
        if kind == "sec" and ident in book.sections:
            return book.sections[ident].title
        if kind == "ch" and m.group(2) in book.chapters_by_slug:
            return book.chapters_by_slug[m.group(2)].title
        return m.group(0)
    return re.sub(r"@(fig|tab|sec|ch)-([\w-]+)", repl, body)


def reference_text(rec: dict) -> str:
    authors = rec.get("authors") or rec.get("author") or ""
    if isinstance(authors, list):
        authors = ", ".join(str(a) for a in authors)
    bits = []
    if authors:
        bits.append(f"{str(authors).rstrip('.')}.")
    title = str(rec.get("title", "")).strip().rstrip(".")
    if title:
        bits.append(f"{title}.")
    journal = str(rec.get("journal", "")).strip()
    year = str(rec.get("year", "")).strip()
    volume = str(rec.get("volume", "")).strip()
    issue = str(rec.get("issue", "")).strip()
    pages = str(rec.get("pages", "")).strip()
    tail = ""
    if journal:
        tail = journal
    if year:
        tail += (". " if tail else "") + year
    if volume:
        tail += f";{volume}"
        if issue:
            tail += f"({issue})"
    if pages:
        tail += f":{pages}"
    if tail:
        bits.append(tail + ".")
    doi = str(rec.get("doi", "")).strip()
    pmid = str(rec.get("pmid", "")).strip()
    url = str(rec.get("url", "")).strip()
    if doi:
        bits.append(f"doi:{doi}.")
    if pmid:
        bits.append(f"PMID:{pmid}.")
    if url:
        bits.append(url)
    return " ".join(bits)


def md_callouts(body: str) -> str:
    pattern = re.compile(
        r"^:::\s*(?:callout\s+)?([\w-]+)\s*(?:\"([^\"]*)\")?\s*$"
        r"(.*?)"
        r"^:::\s*$",
        re.M | re.S,
    )

    def repl(m):
        kind_raw = m.group(1).lower()
        kind = CALLOUT_ALIASES.get(kind_raw, kind_raw)
        title = m.group(2) or CALLOUT_TITLES.get(kind, kind_raw.title())
        inner = m.group(3).strip("\n")
        lines = [f"> **{title}**", ">"]
        for line in inner.splitlines():
            lines.append(f"> {line}" if line.strip() else ">")
        return "\n".join(lines) + "\n"
    return pattern.sub(repl, body)


def md_anchor_id(ch: Chapter, title: str, used: set[str]) -> str:
    base = f"{ch.slug}-{slugify(title)}"
    ident = base
    n = 2
    while ident in used:
        ident = f"{base}-{n}"
        n += 1
    used.add(ident)
    return ident


def md_prepare_chapter(ch: Chapter) -> tuple[str, list[tuple[int, str, str, str]]]:
    """Strip heading ids, add explicit anchors, return TOC entries."""
    used: set[str] = set()
    out: list[str] = []
    entries: list[tuple[int, str, str, str]] = []
    for line in ch.raw_body.splitlines():
        m = re.match(r"^(#{2,6})\s+(.+?)\s*$", line)
        if not m:
            out.append(line)
            continue
        level = len(m.group(1))
        title = re.sub(r"\s*\{#[^}]*\}\s*$", "", m.group(2)).strip()
        anchor = md_anchor_id(ch, title, used)
        number = ""
        for h in ch.headings:
            if h.level == level and h.title == title:
                number = h.number
                break
        entries.append((level, title, anchor, number))
        out.append(f'<a id="{anchor}"></a>')
        out.append(f"{m.group(1)} {title}")
    return "\n".join(out), entries


def md_detailed_toc(book: Book,
                    prepared: dict[str, list[tuple[int, str, str, str]]]) -> list[str]:
    lines = ["## Indice dettagliato", ""]
    for ch in book.chapters:
        marker = f"{ch.number}." if ch.number > 0 else "·"
        lines.append(f"- [{marker} {ch.title}](#ch-{ch.slug})")
        for level, title, anchor, number in prepared.get(ch.slug, []):
            if level not in (2, 3):
                continue
            indent = "  " if level == 2 else "    "
            label = f"{number} {title}" if number else title
            lines.append(f"{indent}- [{label}](#{anchor})")
    lines.append("- [Riferimenti bibliografici](#riferimenti)")
    lines.append("")
    return lines


def build_markdown(book: Book, out: Path) -> None:
    md = out / "markdown"
    if md.exists():
        shutil.rmtree(md)
    (md / "content").mkdir(parents=True)
    (md / "figures").mkdir()

    # Copy source chapters and figures.
    for ch in book.chapters:
        shutil.copy2(ch.path, md / "content" / ch.path.name)
    figdir = book.root / "figures"
    if figdir.is_dir():
        for f in figdir.iterdir():
            if f.is_file():
                shutil.copy2(f, md / "figures" / f.name)

    lines: list[str] = []
    lines.append("---")
    for key in ("title", "subtitle", "edition", "date", "language"):
        if book.meta.get(key):
            lines.append(f"{key}: {json.dumps(str(book.meta[key]), ensure_ascii=False)}")
    authors = book.meta.get("authors") or []
    if isinstance(authors, str):
        authors = [authors]
    if authors:
        lines.append("authors:")
        for a in authors:
            lines.append(f"  - {json.dumps(str(a), ensure_ascii=False)}")
    lines.append("---")
    lines.append("")
    lines.append(f"# {book.meta['title']}")
    if book.meta.get("subtitle"):
        lines.append("")
        lines.append(f"## {book.meta['subtitle']}")
    lines.append("")
    lines.append(str(book.meta.get("description", "")).strip())
    lines.append("")
    disclaimer = book.meta.get("disclaimer") or DEFAULT_DISCLAIMER
    lines.append(f"> **Avvertenza.** {disclaimer}")
    lines.append("")
    prepared: dict[str, list[tuple[int, str, str, str]]] = {}
    bodies: dict[str, str] = {}
    for ch in book.chapters:
        body, entries = md_prepare_chapter(ch)
        bodies[ch.slug] = body
        prepared[ch.slug] = entries

    lines.extend(md_detailed_toc(book, prepared))

    for ch in book.chapters:
        body = md_callouts(bodies[ch.slug])
        body = md_cite(body, book)
        body = md_xrefs(body, book)
        lines.append("")
        lines.append("---")
        lines.append("")
        lines.append(f'<a id="ch-{ch.slug}"></a>')
        lines.append("")
        lines.append(f"# {ch.title}")
        if ch.summary:
            lines.append("")
            lines.append(f"*{ch.summary}*")
        lines.append("")
        lines.append(body.strip())
        lines.append("")

    lines.append("")
    lines.append('<a id="riferimenti"></a>')
    lines.append("")
    lines.append("# Riferimenti bibliografici")
    lines.append("")
    for k in book.cite_order:
        rec = book.references.get(k)
        if rec:
            lines.append(f"{book.cite_num[k]}. {reference_text(rec)}")
            lines.append("")
    write_text(md / "book.md", "\n".join(lines))

    ref_lines = ["# Riferimenti bibliografici", ""]
    for k in book.cite_order:
        rec = book.references.get(k)
        if rec:
            ref_lines.append(f"{book.cite_num[k]}. {reference_text(rec)}")
            ref_lines.append("")
    write_text(md / "references.md", "\n".join(ref_lines))

    readme = f"""# {book.meta['title']}

Questo pacchetto è stato generato da `medical-encyclopedia`.

- `book.md` — manoscritto unico, citazioni numerate, figure in `figures/`.
- `content/` — sorgenti Markdown con citazioni `[@key]`.
- `references.md` — elenco numerato dei riferimenti.
- `figures/` — figure originali.

**Licenza:** {book.meta.get('license', '')}

**Avvertenza:** {book.meta.get('disclaimer') or DEFAULT_DISCLAIMER}

Per modificare: editare `content/` e `references.yaml`, poi ricostruire con
`build.py`. Non editare `book.md`: è un export.
"""
    write_text(md / "README.md", readme)


def make_cover(book: Book, path: Path) -> bool:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        return False
    W, H = 1600, 2400
    paper = "#fbfaf7"
    ink = "#1f2328"
    muted = "#5b6570"
    accent = str(book.meta.get("accent") or "#0b6e69")
    img = Image.new("RGB", (W, H), paper)
    d = ImageDraw.Draw(img)

    font_candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSerif.ttf",
    ]
    sans_candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
    ]

    def font(paths, size):
        for p in paths:
            if Path(p).exists():
                return ImageFont.truetype(p, size)
        return ImageFont.load_default()

    serif = lambda s: font(font_candidates, s)
    sans = lambda s: font(sans_candidates, s)

    d.rectangle([0, 0, W, 28], fill=accent)
    d.text((110, 150), "OPERA DI RIFERIMENTO MEDICO", font=sans(30), fill=accent)

    title = str(book.meta.get("title", ""))
    f_title = serif(92)
    words = title.split()
    lines, line = [], ""
    for w in words:
        trial = (line + " " + w).strip()
        if d.textlength(trial, font=f_title) <= W - 220:
            line = trial
        else:
            lines.append(line)
            line = w
    if line:
        lines.append(line)
    y = 270
    for line in lines:
        d.text((110, y), line, font=f_title, fill=ink)
        y += 108

    subtitle = str(book.meta.get("subtitle", ""))
    if subtitle:
        d.text((110, y + 20), subtitle, font=sans(44), fill=muted)
        y += 100

    d.line([110, y + 70, W - 110, y + 70], fill="#d9d4c8", width=2)
    d.rectangle([110, y + 70, 260, y + 76], fill=accent)

    authors = book.meta.get("authors") or []
    if isinstance(authors, str):
        authors = [authors]
    d.text((110, y + 120), ", ".join(str(a) for a in authors), font=sans(40), fill=ink)
    d.text((110, y + 180), f"Edizione {book.meta.get('edition', '')} · {book.meta.get('date', '')}",
           font=sans(32), fill=muted)

    disclaimer = book.meta.get("disclaimer") or DEFAULT_DISCLAIMER
    f_small = sans(26)
    words = disclaimer.split()
    lines, line = [], ""
    for w in words:
        trial = (line + " " + w).strip()
        if d.textlength(trial, font=f_small) <= W - 220:
            line = trial
        else:
            lines.append(line)
            line = w
    if line:
        lines.append(line)
    y = H - 110 - len(lines) * 34
    for line in lines:
        d.text((110, y), line, font=f_small, fill=muted)
        y += 34

    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, "PNG")
    return True


def xhtml_doc(title: str, body: str, lang: str, css: str = "style.css") -> str:
    body = to_xhtml(body)
    return f"""<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="{esc(lang)}" xml:lang="{esc(lang)}">
<head>
<meta charset="utf-8"/>
<title>{esc(title)}</title>
<link rel="stylesheet" type="text/css" href="{css}"/>
</head>
<body>
{body}
</body>
</html>
"""


def to_xhtml(fragment: str) -> str:
    s = fragment
    s = re.sub(r"<br\s*/?>", "<br/>", s, flags=re.I)
    s = re.sub(r"<hr\s*/?>", "<hr/>", s, flags=re.I)
    s = re.sub(r"<img\b([^>]*?)\s*/?>", r"<img\1/>", s, flags=re.I)
    s = re.sub(r"<meta\b([^>]*?)\s*/?>", r"<meta\1/>", s, flags=re.I)
    s = re.sub(r"<link\b([^>]*?)\s*/?>", r"<link\1/>", s, flags=re.I)
    s = re.sub(r"<input\b([^>]*?)\s*/?>", r"<input\1/>", s, flags=re.I)
    named = {
        "nbsp": "&#160;", "mdash": "&#8212;", "ndash": "&#8211;",
        "hellip": "&#8230;", "rsquo": "&#8217;", "lsquo": "&#8216;",
        "ldquo": "&#8220;", "rdquo": "&#8221;", "times": "&#215;",
    }
    for k, v in named.items():
        s = s.replace(f"&{k};", v)
    s = re.sub(r"&(?!#\d+;|#x[0-9a-fA-F]+;|amp;|lt;|gt;|quot;|apos;)",
               "&amp;", s)
    return s


def build_epub(book: Book, out: Path, cover_path: Path | None) -> None:
    epub = out / "book.epub"
    tmp = out / "_epub"
    if tmp.exists():
        shutil.rmtree(tmp)
    oebps = tmp / "OEBPS"
    images = oebps / "images"
    images.mkdir(parents=True)
    meta_inf = tmp / "META-INF"
    meta_inf.mkdir(parents=True)

    lang = str(book.meta.get("language", "it"))
    title = str(book.meta.get("title", ""))
    authors = book.meta.get("authors") or []
    if isinstance(authors, str):
        authors = [authors]
    identifier = str(uuid.uuid5(uuid.NAMESPACE_URL,
                                f"{title}|{','.join(map(str, authors))}|{book.meta.get('date','')}"))
    modified = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    write_text(tmp / "mimetype", "application/epub+zip")
    write_text(meta_inf / "container.xml", """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>
""")

    css = (ASSETS / "styles" / "epub.css").read_text(encoding="utf-8")
    write_text(oebps / "style.css", css)

    # Cover
    cover_manifest = ""
    cover_spine = ""
    if cover_path and cover_path.exists():
        ext = cover_path.suffix.lower() or ".png"
        cover_name = f"cover{ext}"
        cover_mime = mimetypes.guess_type(cover_name)[0] or "image/png"
        shutil.copy2(cover_path, oebps / cover_name)
        cover_xhtml = f"""<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="{esc(lang)}" xml:lang="{esc(lang)}">
<head><meta charset="utf-8"/><title>Copertina</title>
<link rel="stylesheet" type="text/css" href="style.css"/></head>
<body><div class="cover"><img src="{cover_name}" alt="{esc(title)}"/></div></body>
</html>
"""
        write_text(oebps / "cover.xhtml", cover_xhtml)
        cover_manifest = (f'<item id="cover-image" href="{cover_name}" media-type="{cover_mime}" properties="cover-image"/>'
                          '<item id="cover" href="cover.xhtml" media-type="application/xhtml+xml"/>')
        cover_spine = '<itemref idref="cover"/>'

    title_page = f"""<section class="chapter" id="titlepage">
<p class="chapter-kicker">Opera di riferimento medico</p>
<h1 class="chapter-title">{esc(title)}</h1>
<p class="chapter-summary">{esc(book.meta.get('subtitle', ''))}</p>
<p>{esc(', '.join(str(a) for a in authors))}</p>
<p>Edizione {esc(book.meta.get('edition', ''))} · {esc(book.meta.get('date', ''))}</p>
<p style="font-size:.85em;color:#5b6570">{esc(book.meta.get('disclaimer') or DEFAULT_DISCLAIMER)}</p>
</section>"""
    write_text(oebps / "title.xhtml", xhtml_doc(title, title_page, lang))

    indice_body = ('<section class="chapter" id="indice">'
                   '<header class="chapter-header">'
                   '<p class="chapter-kicker">Apparato</p>'
                   '<h1 class="chapter-title">Indice dettagliato</h1>'
                   '<div class="chapter-rule"></div></header>'
                   + build_detailed_toc(book, "epub") + '</section>')
    write_text(oebps / "indice.xhtml",
               xhtml_doc("Indice dettagliato", indice_body, lang))

    manifest_items = [
        '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
        '<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>',
        '<item id="css" href="style.css" media-type="text/css"/>',
        '<item id="title" href="title.xhtml" media-type="application/xhtml+xml"/>',
        '<item id="indice" href="indice.xhtml" media-type="application/xhtml+xml"/>',
    ]
    spine_items = ([cover_spine, '<itemref idref="title"/>', '<itemref idref="indice"/>']
                   if cover_spine else
                   ['<itemref idref="title"/>', '<itemref idref="indice"/>'])

    # Chapters
    for ch in book.chapters:
        body = inline_svgs(ch.html, book.root)
        body = rewrite_for_epub(body)
        xhtml = xhtml_doc(ch.title, body, lang)
        fname = ch.out_name.replace(".html", ".xhtml")
        write_text(oebps / fname, xhtml)
        cid = f"ch{ch.number:02d}" if ch.number > 0 else "frontmatter"
        manifest_items.append(f'<item id="{cid}" href="{fname}" media-type="application/xhtml+xml"/>')
        spine_items.append(f'<itemref idref="{cid}"/>')

    refs = render_references(book)
    refs_body = inline_svgs(refs, book.root)
    refs_body = rewrite_for_epub(refs_body)
    write_text(oebps / "riferimenti.xhtml",
               xhtml_doc("Riferimenti bibliografici", refs_body, lang))
    manifest_items.append('<item id="refs" href="riferimenti.xhtml" media-type="application/xhtml+xml"/>')
    spine_items.append('<itemref idref="refs"/>')

    # Raster images
    figdir = book.root / "figures"
    if figdir.is_dir():
        for f in figdir.iterdir():
            if f.is_file() and f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".gif"):
                shutil.copy2(f, images / f.name)
                mime = mimetypes.guess_type(f.name)[0] or "image/png"
                manifest_items.append(
                    f'<item id="img-{slugify(f.stem)}" href="images/{esc(f.name)}" media-type="{mime}"/>')

    # Nav
    nav_body = f'<nav epub:type="toc" id="toc"><h1>Indice</h1>{build_epub_nav(book)}</nav>'
    write_text(oebps / "nav.xhtml", xhtml_doc("Indice", nav_body, lang))

    # NCX
    points = []
    order = 1
    for ch in book.chapters:
        fname = ch.out_name.replace(".html", ".xhtml")
        inner = []
        for h in chapter_sections(ch):
            order += 1
            label = (f"{h.number} {h.title}" if h.number else h.title)
            inner.append(f'<navPoint id="np{order}" playOrder="{order}">'
                         f'<navLabel><text>{esc(label)}</text></navLabel>'
                         f'<content src="{fname}#{h.id}"/></navPoint>')
        order += 1
        points.append(f'<navPoint id="np{order}" playOrder="{order}">'
                      f'<navLabel><text>{esc(ch.title)}</text></navLabel>'
                      f'<content src="{fname}"/>{"".join(inner)}</navPoint>')
    order += 1
    points.append(f'<navPoint id="nprefs" playOrder="{order}">'
                  '<navLabel><text>Riferimenti bibliografici</text></navLabel>'
                  '<content src="riferimenti.xhtml"/></navPoint>')
    ncx = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE ncx PUBLIC "-//NISO//DTD ncx 2005-1//EN" "http://www.daisy.org/z3986/2005/ncx-2005-1.dtd">
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1" xml:lang="{esc(lang)}">
<head><meta name="dtb:uid" content="urn:uuid:{identifier}"/><meta name="dtb:depth" content="2"/></head>
<docTitle><text>{esc(title)}</text></docTitle>
<navMap>{''.join(points)}</navMap>
</ncx>
"""
    write_text(oebps / "toc.ncx", ncx)

    creators = "".join(f'<dc:creator>{esc(a)}</dc:creator>' for a in authors)
    manifest = "\n    ".join(manifest_items + ([cover_manifest] if cover_manifest else []))
    spine = "\n    ".join(spine_items)
    rights = esc(book.meta.get("license", ""))
    description = esc(book.meta.get("description", ""))
    opf = f"""<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="{esc(lang)}">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="bookid">urn:uuid:{identifier}</dc:identifier>
<dc:title>{esc(title)}</dc:title>
{creators}
<dc:language>{esc(lang)}</dc:language>
<dc:date>{esc(book.meta.get('date', ''))}</dc:date>
<dc:publisher>{esc(book.meta.get('publisher', ''))}</dc:publisher>
<dc:rights>{rights}</dc:rights>
<dc:description>{description}</dc:description>
<meta property="dcterms:modified">{modified}</meta>
</metadata>
<manifest>
    {manifest}
</manifest>
<spine toc="ncx">
    {spine}
</spine>
</package>
"""
    write_text(oebps / "content.opf", opf)

    if epub.exists():
        epub.unlink()
    with zipfile.ZipFile(epub, "w") as z:
        z.write(tmp / "mimetype", "mimetype", compress_type=zipfile.ZIP_STORED)
        for f in sorted(tmp.rglob("*")):
            if f.is_file() and f.name != "mimetype":
                z.write(f, f.relative_to(tmp).as_posix(), compress_type=zipfile.ZIP_DEFLATED)
    shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------

def report(book: Book, out: Path) -> dict:
    words = 0
    for ch in book.chapters:
        words += len(strip_tags(ch.html).split())
    pages = round(words / 350, 1)
    pages_visual = round(words / 350 + 0.55 * len(book.figures)
                         + 0.45 * len(book.tables), 1)
    data = {
        "title": book.meta.get("title"),
        "chapters": len(book.chapters),
        "words": words,
        "estimated_pages": pages,
        "estimated_pages_with_figures": pages_visual,
        "figures": len(book.figures),
        "tables": len(book.tables),
        "citations": len(book.cite_order),
        "references": len(book.references),
        "warnings": book.warnings,
        "outputs": [str(p) for p in sorted(out.rglob("*")) if p.is_file()],
    }
    return data


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Build a medical encyclopedia project.")
    ap.add_argument("project", help="project directory containing book.yaml and content/")
    ap.add_argument("--formats", default="all",
                    help="all or comma-separated: html,site,md,epub")
    ap.add_argument("--out", default="build", help="output directory")
    ap.add_argument("--no-cover", action="store_true", help="skip cover generation")
    args = ap.parse_args(argv)

    root = Path(args.project).expanduser().resolve()
    out = (root / args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)

    book = load_book(root)
    css = (ASSETS / "styles" / "book.css").read_text(encoding="utf-8")
    js_path = ASSETS / "scripts" / "book.js"
    js = js_path.read_text(encoding="utf-8") if js_path.exists() else ""

    for ch in book.chapters:
        render_chapter(ch, book)

    formats = {f.strip().lower() for f in args.formats.split(",")}
    if "all" in formats:
        formats = {"html", "site", "md", "epub"}
    unknown = formats - {"html", "site", "md", "epub"}
    if unknown:
        ap.error(f"unknown format(s): {', '.join(sorted(unknown))}")

    cover_path = None
    custom_cover = book.meta.get("cover")
    if custom_cover and not args.no_cover:
        src = (root / str(custom_cover)).resolve()
        if src.exists():
            cover_path = out / f"cover{src.suffix.lower()}"
            shutil.copy2(src, cover_path)
        else:
            book.warnings.append(f"cover not found: {custom_cover}")
    if cover_path is None and not args.no_cover:
        candidate = out / "cover.png"
        if make_cover(book, candidate):
            cover_path = candidate
        else:
            book.warnings.append("Pillow not available: cover not generated")

    if "html" in formats:
        build_monolithic(book, out, css, js)
    if "site" in formats:
        build_site(book, out, css, js, cover_path)
    if "md" in formats:
        build_markdown(book, out)
    if "epub" in formats:
        build_epub(book, out, cover_path)

    data = report(book, out)
    write_text(out / "build-report.json",
               json.dumps(data, ensure_ascii=False, indent=2))
    print(json.dumps({k: data[k] for k in
                      ("title", "chapters", "words", "estimated_pages",
                       "estimated_pages_with_figures", "figures", "tables",
                       "citations", "references")},
                     ensure_ascii=False, indent=2))
    if book.warnings:
        print("\nWarnings:", file=sys.stderr)
        for w in book.warnings:
            print(f"  - {w}", file=sys.stderr)
    print(f"\nOutputs in {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
