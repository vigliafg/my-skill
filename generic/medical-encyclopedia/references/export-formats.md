# Export formats

One source, five outputs (monolithic HTML, portable site, Markdown, EPUB, PDF),
published into a fixed delivery tree. The builder is deterministic: same input,
same output.

## Delivery tree — `deploy/home/`

```
deploy/home/
└── <entry-slug>/
    ├── <document-type>/                  # scheda | standard | monografia
    │   ├── <entry>-<type>.html
    │   ├── <entry>-<type>.site.zip
    │   ├── <entry>-<type>.md.zip
    │   ├── <entry>-<type>.epub
    │   └── <entry>-<type>.pdf
    ├── images/                           # images used by every document type
    └── assets-and-working.zip            # content/, figures/, yaml, report
```

`build.py` writes raw formats to `build/` and the delivery files above to
`--deploy-home` (default `PROJECT/deploy/home`). Several document types share
one entry folder; only the formats produced by the current build are replaced,
so a partial build (`--formats pdf`) never deletes the already deployed HTML,
site, Markdown or EPUB. The monografia's `assets-and-working.zip` is never
overwritten by a derived format. Use `--no-deploy` to skip the tree.

## 1. Monolithic HTML — `build/book.html`

A single file containing everything:

- Inline CSS, inline JavaScript, inline SVG figures, base64 raster images
  (including the AI illustrations, up to the dimension cap).
- Generated title page, detailed table of contents (chapters, sections,
  subsections), all chapters, references.
- A collapsible left navigation sidebar (chapters, sections, subsections h2–h4)
  on every page, smaller than body text, with the reader's collapse state
  remembered.
- No network requests: works offline, from a USB stick, as an email attachment.
- Print-ready: A4 page size, chapter page breaks, hidden navigation.
- Theme toggle (light/dark/auto) stored in `localStorage` with a safe fallback.

Use it for review, archiving, and sending to a reader who should not install
anything. Size grows with raster images; prefer SVG. If the file exceeds
~20 MB, consider the site or EPUB instead.

Check: open in a browser, use the TOC, open a figure, print preview.

## 2. HTML site — `build/site/` + `build/site.zip`

```
site/
├── index.html            # cover + TOC + description
├── 00-frontmatter.html
├── 01-....html
├── ...
├── riferimenti.html      # references.html in English
├── assets/book.css
├── assets/book.js
└── figures/              # image files copied; SVG inlined in pages
                          # plus credits.yaml / illustrations.yaml
```

- Sidebar TOC grouped by part, nested to h4 (chapters/sections/subsections),
  with a client-side filter, a desktop collapse/expand control and a
  `localStorage` memo; the index page shows the full detailed TOC.
- Previous/next navigation, chapter opener, breadcrumb back to index.
- Same CSS and theme behaviour as the monolithic book.
- Relative links only: the directory can be hosted anywhere or opened from
  disk.
- `site.zip` is generated from the folder with `index.html` at the archive
  root. A recipient unzips it into any folder and double-clicks `index.html`;
  no server, no absolute path, no remote font.

Check: `python3 -m http.server -d build/site 8000`, then browse every chapter
and both directions of every cross-reference. Then unzip `site.zip` into a
fresh directory and repeat from `file://`.

## 3. Markdown + images — `build/markdown/` + `build/markdown.zip`

```
markdown/
├── book.md               # single concatenated manuscript
├── content/              # one file per chapter, original syntax
├── figures/              # all figures (SVG, PNG, JPG) + credits.yaml
├── references.md         # numbered reference list
└── README.md             # build metadata, licence, disclaimer
```

- `book.md` is the manuscript for editing or CMS import: chapter titles as
  `#`, a detailed linked TOC with explicit anchors, citations as `[n]`,
  references at the end.
- `content/` preserves the source Markdown with `[@key]` citations, so a human
  editor can keep working with the builder.
- Image paths are relative (`figures/...`), so the folder is portable.
- `markdown.zip` contains the whole folder with `book.md` at its root; unzip
  anywhere and open `book.md`.
- The Markdown export is a rendering; edit `content/` and rebuild, do not edit
  the export.

Check: unzip `markdown.zip` into a fresh folder, open `book.md` in a Markdown
previewer; confirm every image path resolves.

## 4. EPUB — `build/book.epub`

EPUB 3 with an EPUB 2 NCX fallback:

- `mimetype` first, stored uncompressed.
- `META-INF/container.xml`.
- `OEBPS/content.opf` with title, creators, language, identifier, date, rights,
  description, cover.
- `OEBPS/nav.xhtml` and `OEBPS/toc.ncx`, both nested to subsection level
  (h2–h4), plus a visible `indice.xhtml` page. They carry the same entries as
  the HTML sidebar.
- Title page, chapters, references.
- CSS simplified for e-readers. **SVG is not inlined**: every `.svg` figure is
  copied to `OEBPS/images/` and referenced with `<img src="images/….svg"/>`,
  with a manifest entry of type `image/svg+xml`. Many readers ignore inline
  `<svg>`, which used to leave only the caption on screen; external SVG fixes
  that. Raster images are copied the same way, including AI illustrations with
  their captions and credits.
- Cover PNG generated from `book.yaml` if no `cover:` is supplied.

The EPUB is intentionally conservative: no JavaScript, no fixed layout, no
remote fonts, no dark-mode override. Readers control themes.

Check:

```bash
python3 ~/.claude/skills/medical-encyclopedia/scripts/check_epub.py build/book.epub
python3 ~/.claude/skills/medical-encyclopedia/scripts/check_exports.py .
```

`check_exports.py` fails if a figure's image is absent from the EPUB or the
OPF manifest, if the PDF lacks a figure caption or raster image, or if the
EPUB/PDF TOC disagrees with the HTML one.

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
- The PDF is always reprinted from the monolithic HTML when `--html` is
  supplied; an existing `book.pdf` is not reused, because reusing it would keep
  the old outline and append a second copy of every bookmark.
- Outline entries for every chapter, section and subsection (h2–h4), nested
  with `/Count`, located by scanning the printed page text. This is the same
  heading tree the HTML sidebar and EPUB nav use.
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
- `site.zip` and `markdown.zip` are rebuilt from the folders, with their entry
  file at the archive root.
- Every generated page has the book language and title, and all chrome
  (contents, chapter, table, previous/next, references, cover, EPUB nav) is
  localised to that language.
- The disclaimer is present in the title page, front matter and site footer.
- A monografia has at least **25,000 words** (target 25,000–35,000) and
  **6–10 licensed instrumental images** (2–3 standard, 1–2 scheda), each with
  source, licence and URL.
- AI illustrations respect the dimension cap (10/3/2), carry a legible
  `internal_caption` and a credit, and are never counted as instrumental
  images.
- The HTML sidebar/index, EPUB nav/NCX and PDF outline list the same chapters,
  sections and subsections.
- No figure can ship with its caption but without its image: SVG is external in
  EPUB, and `check_exports.py` enforces this.
- The delivery tree is `deploy/home/<entry>/<document-type>/` with `images/`
  and `assets-and-working.zip`.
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
