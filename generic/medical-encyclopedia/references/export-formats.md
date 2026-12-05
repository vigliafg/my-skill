# Export formats

One source, four core outputs plus an optional PDF. The builder is deterministic: same input, same output.

## 1. Monolithic HTML — `build/book.html`

A single file containing everything:

- Inline CSS, inline JavaScript, inline SVG figures, base64 raster images.
- Generated title page, detailed table of contents (chapters, sections,
  subsections), all chapters, references.
- No network requests: works offline, from a USB stick, as an email attachment.
- Print-ready: A4 page size, chapter page breaks, hidden navigation.
- Theme toggle (light/dark/auto) stored in `localStorage` with a safe fallback.

Use it for review, archiving, and sending to a reader who should not install
anything. Size grows with raster images; prefer SVG. If the file exceeds
~20 MB, consider the site or EPUB instead.

Check: open in a browser, use the TOC, open a figure, print preview.

## 2. HTML site — `build/site/`

```
site/
├── index.html            # cover + TOC + description
├── 00-frontmatter.html
├── 01-....html
├── ...
├── riferimenti.html
├── assets/book.css
├── assets/book.js
└── figures/              # raster images copied; SVG inlined in pages
```

- Sidebar TOC grouped by part, with collapsible section lists and a
  client-side filter; the index page shows the full detailed TOC.
- Previous/next navigation, chapter opener, breadcrumb back to index.
- Same CSS and theme behaviour as the monolithic book.
- Relative links only: the directory can be hosted anywhere or opened from
  disk.

Check: `python3 -m http.server -d build/site 8000`, then browse every chapter
and both directions of every cross-reference.

## 3. Markdown + images — `build/markdown/`

```
markdown/
├── book.md               # single concatenated manuscript
├── content/              # one file per chapter, original syntax
├── figures/              # all figures
├── references.md         # numbered reference list
└── README.md             # build metadata, licence, disclaimer
```

- `book.md` is the manuscript for editing or CMS import: chapter titles as
  `#`, a detailed linked TOC with explicit anchors, citations as `[n]`,
  references at the end.
- `content/` preserves the source Markdown with `[@key]` citations, so a human
  editor can keep working with the builder.
- Image paths are relative (`figures/...`), so the folder is portable.
- The Markdown export is a rendering; edit `content/` and rebuild, do not edit
  the export.

Check: open `book.md` in a Markdown previewer; confirm image paths resolve.

## 4. EPUB — `build/book.epub`

EPUB 3 with an EPUB 2 NCX fallback:

- `mimetype` first, stored uncompressed.
- `META-INF/container.xml`.
- `OEBPS/content.opf` with title, creators, language, identifier, date, rights,
  description, cover.
- `OEBPS/nav.xhtml` and `OEBPS/toc.ncx`, both nested to section level, plus a
  visible `indice.xhtml` page.
- Title page, chapters, references.
- CSS simplified for e-readers; SVG inlined; raster images copied.
- Cover PNG generated from `book.yaml` if no `cover:` is supplied.

The EPUB is intentionally conservative: no JavaScript, no fixed layout, no
remote fonts, no dark-mode override. Readers control themes.

Check:

```bash
python3 ~/.claude/skills/medical-encyclopedia/scripts/check_epub.py build/book.epub
```

If `epubcheck` is installed, run it too:

```bash
epubcheck build/book.epub
```

## 5. PDF (optional) — `build/book.pdf`

The PDF is printed from the monolithic HTML with Chromium and then post-
processed to add a **detailed outline** (bookmarks) with Ghostscript:

```bash
python3 ~/.claude/skills/medical-encyclopedia/scripts/pdf_bookmarks.py . \
  --html build/book.html --out build/book.pdf
```

- A4, print CSS, chapter page breaks, header/footer hidden.
- Outline entries for every chapter, section and subsection, located by
  scanning the printed page text.
- 30-page test produced 64 outline entries (3 chapters, 61 sections).
- Requires `chromium` (or Chrome), `pdftotext` (Poppler) and `gs`
  (Ghostscript). If one is missing, use the HTML print dialog or install the
  tool.
- The printed book also contains the visible detailed index page, so the PDF is
  readable even in a viewer that ignores the outline.

Check:

```bash
pdfinfo build/book.pdf | grep Pages
qpdf --json build/book.pdf | python3 -c "import sys,json; print(len(json.load(sys.stdin)['outlines']))"
```

## 6. What the builder guarantees

- Figure, table and citation numbers are global and stable across formats.
- Cross-references resolve to the right chapter and format.
- Every generated page has the book language and title.
- The disclaimer is present in the title page, front matter and site footer.
- Source files are never modified.

## 7. Known limitations

- GFM tables do not support merged cells; split them or use a figure.
- The Markdown export does not include generated numbering inside captions in
  the same visual form; it keeps caption text and ids.
- Complex custom SVG is inlined as-is; the builder does not sanitize it. Only
  use SVG you authored or trust.
- EPUB readers vary in CSS support; the EPUB stylesheet is deliberately plain.
- `check_epub.py` validates structure and XHTML well-formedness, not every
  EPUB conformance rule; run `epubcheck` when available.
