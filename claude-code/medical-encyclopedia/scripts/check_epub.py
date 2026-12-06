#!/usr/bin/env python3
"""Structural checks for an EPUB produced by build.py.

Usage: python3 check_epub.py book.epub
"""

from __future__ import annotations

import argparse
import posixpath
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

NS = {
    "opf": "http://www.idpf.org/2007/opf",
    "dc": "http://purl.org/dc/elements/1.1/",
    "container": "urn:oasis:names:tc:opendocument:xmlns:container",
    "xhtml": "http://www.w3.org/1999/xhtml",
}


def check(path: Path) -> int:
    errors: list[str] = []
    warnings: list[str] = []

    if not path.exists():
        print(f"ERROR: {path} not found")
        return 1
    try:
        z = zipfile.ZipFile(path)
    except zipfile.BadZipFile as e:
        print(f"ERROR: not a zip file: {e}")
        return 1

    names = z.namelist()
    if not names or names[0] != "mimetype":
        errors.append("mimetype is not the first entry")
    else:
        info = z.getinfo("mimetype")
        if info.compress_type != zipfile.ZIP_STORED:
            errors.append("mimetype must be stored uncompressed")
        if z.read("mimetype") != b"application/epub+zip":
            errors.append("mimetype content is wrong")

    if "META-INF/container.xml" not in names:
        errors.append("META-INF/container.xml missing")
        print_report(errors, warnings, len(names))
        return 1

    try:
        container = ET.fromstring(z.read("META-INF/container.xml"))
        rootfile = container.find(".//container:rootfile", NS)
        opf_path = rootfile.get("full-path") if rootfile is not None else None
    except ET.ParseError as e:
        errors.append(f"container.xml is not well-formed: {e}")
        opf_path = None

    if not opf_path or opf_path not in names:
        errors.append(f"OPF not found: {opf_path}")
        print_report(errors, warnings, len(names))
        return 1

    try:
        opf = ET.fromstring(z.read(opf_path))
    except ET.ParseError as e:
        errors.append(f"OPF is not well-formed: {e}")
        print_report(errors, warnings, len(names))
        return 1

    title = opf.find(".//dc:title", NS)
    lang = opf.find(".//dc:language", NS)
    ident = opf.find(".//dc:identifier", NS)
    if title is None or not (title.text or "").strip():
        errors.append("OPF: missing dc:title")
    if lang is None or not (lang.text or "").strip():
        errors.append("OPF: missing dc:language")
    if ident is None or not (ident.text or "").strip():
        errors.append("OPF: missing dc:identifier")

    base = Path(opf_path).parent
    manifest_ids: dict[str, str] = {}
    manifest_files: list[str] = []
    for item in opf.findall(".//opf:manifest/opf:item", NS):
        item_id = item.get("id")
        href = item.get("href")
        if not item_id or not href:
            errors.append("OPF manifest item missing id/href")
            continue
        manifest_ids[item_id] = href
        full = (base / href).as_posix()
        manifest_files.append(full)
        if full not in names:
            errors.append(f"OPF manifest references missing file: {full}")

    spine = opf.find(".//opf:spine", NS)
    if spine is None:
        errors.append("OPF: missing spine")
    else:
        for itemref in spine.findall("opf:itemref", NS):
            idref = itemref.get("idref")
            if idref not in manifest_ids:
                errors.append(f"OPF spine references unknown manifest id: {idref}")

    # Well-formedness of all XHTML.
    xhtml_count = 0
    for name in names:
        if name.endswith((".xhtml", ".html")):
            xhtml_count += 1
            try:
                ET.fromstring(z.read(name))
            except ET.ParseError as e:
                errors.append(f"XHTML not well-formed: {name}: {e}")

    nav = [n for n in names if n.endswith("nav.xhtml")]
    if not nav:
        errors.append("nav.xhtml missing")
    else:
        nav_data = z.read(nav[0]).decode("utf-8", "ignore")
        if 'epub:type="toc"' not in nav_data and "epub:type='toc'" not in nav_data:
            errors.append("nav.xhtml has no epub:type=\"toc\" navigation")

    if not any(n.endswith("toc.ncx") for n in names):
        warnings.append("toc.ncx missing (EPUB2 fallback)")

    # Every <img> must resolve to a file inside the archive and to an OPF
    # manifest item. This is the check that would have caught the old bug where
    # SVG figures were inlined and then vanished in readers that ignore inline
    # SVG, leaving only the caption.
    manifest_set = set(manifest_files)
    img_refs = 0
    inline_svg = 0
    for name in names:
        if not name.endswith((".xhtml", ".html")):
            continue
        data = z.read(name).decode("utf-8", "ignore")
        inline_svg += len(re.findall(r"<svg\b", data, re.I))
        base = posixpath.dirname(name)
        for m in re.finditer(r'<img\b[^>]*\bsrc="([^"]+)"', data, re.I):
            src = m.group(1).strip()
            if not src or src.startswith(("data:", "http://", "https://")):
                continue
            img_refs += 1
            target = posixpath.normpath(posixpath.join(base, src))
            if target not in names:
                errors.append(f"{name}: image not found in EPUB: {target}")
            elif target not in manifest_set:
                errors.append(f"{name}: image missing from OPF manifest: {target}")
    if img_refs == 0:
        warnings.append("no <img> references found; check that figures are present")
    if inline_svg:
        warnings.append(
            f"{inline_svg} inline <svg> element(s) found: some EPUB readers do "
            "not render them; keep SVG as external image files"
        )

    # SVG manifest entries need the right media type.
    for item in opf.findall(".//opf:manifest/opf:item", NS):
        href = item.get("href") or ""
        mime = item.get("media-type") or ""
        if href.lower().endswith(".svg") and mime != "image/svg+xml":
            errors.append(f"OPF manifest: SVG {href} has media-type {mime!r}")

    # Unreferenced files (except mimetype/container).
    referenced = set(manifest_files)
    referenced.add("mimetype")
    referenced.add("META-INF/container.xml")
    referenced.add(opf_path)
    for name in names:
        if name not in referenced and not name.endswith("/"):
            warnings.append(f"file not referenced by OPF manifest: {name}")

    print_report(errors, warnings, len(names), title.text if title is not None else "")
    return 1 if errors else 0


def print_report(errors, warnings, entries, title=""):
    print("MEDICAL ENCYCLOPEDIA — EPUB CHECK")
    if title:
        print(f"Title: {title}")
    print(f"Entries: {entries}")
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


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Check EPUB structure.")
    ap.add_argument("epub")
    args = ap.parse_args(argv)
    return check(Path(args.epub).expanduser().resolve())


if __name__ == "__main__":
    raise SystemExit(main())
