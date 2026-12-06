# Medical evidence, safety and licensing

This file is the editorial rulebook. Read it before researching and before
writing treatment sections.

## 1. Evidence hierarchy

Prefer, in this order:

1. **Clinical practice guidelines** from major societies (ATS/IDSA, NICE, WHO,
   ERS, ESCMID, IDSA, AAP, ACOG, KDIGO, NCCN, ESC) — current version, with
   date and jurisdiction.
2. **Systematic reviews and meta-analyses** (Cochrane first; then PubMed
   `systematic review[pt]` / `meta-analysis[pt]`).
3. **Randomised controlled trials** — large, pragmatic, patient-important
   outcomes.
4. **Prospective cohorts and registries** — epidemiology, prognosis, rare harms.
5. **Case-control, cross-sectional, case series** — only when higher evidence
   is absent.
6. **Expert opinion / narrative review** — labelled as such, never as evidence.

Do not cite a guideline for a claim it does not make. Do not cite a primary
study as if it were a guideline.

## 2. Search protocol

Use PubMed/PMC E-utilities. No API key is required; 3 requests/second is the
safe limit (10/s with a key). Put a `sleep 0.35` between calls.

### 2.1 Count and scope

```bash
q='("community-acquired pneumonia"[tiab]) AND (diagnosis[tiab] OR treatment[tiab])'
enc=$(python3 -c "import urllib.parse,sys;print(urllib.parse.quote(sys.argv[1]))" "$q")
curl -s "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&term=$enc&retmode=json&retmax=0"
```

### 2.2 Retrieve PMIDs

```bash
curl -s "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&term=$enc&retmode=json&retmax=40&sort=relevance"
```

### 2.3 Fetch metadata and abstracts

```bash
ids="31573350,...."
curl -s "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&id=$ids&retmode=xml"
```

Extract title, journal, year, volume, issue, pages, DOI, PMID, authors,
abstract. Verify that the title and year match what you intend to cite.

### 2.4 PMC open access

```bash
# count articles in the OA subset
curl -s "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pmc&term=%22pneumonia%22%5Btiab%5D%20AND%20%22open%20access%22%5Bfilter%5D&retmode=json&retmax=0"
```

Full text is available in the public S3 bucket `pmc-oa-opendata`:

```bash
curl -s "https://pmc-oa-opendata.s3.amazonaws.com/PMC7212558.1/PMC7212558.1.json"
curl -s "https://pmc-oa-opendata.s3.amazonaws.com/PMC7212558.1/PMC7212558.1.txt"
curl -s "https://pmc-oa-opendata.s3.amazonaws.com/PMC7212558.1/PMC7212558.1.xml"
```

The JSON carries `license_code` (e.g. `CC BY`, `CC BY-NC`, `CC BY-NC-ND`,
`CC0`, `TDM`, `None`), `is_retracted`, `pmid`, `doi`. Filter before reading
full text at scale.

### 2.5 Guidelines and regulatory sources

- WHO: `who.int/publications` — guidance, often CC BY-NC-SA.
- NICE: `nice.org.uk/guidance` — UK, free, reuse terms apply.
- ATS/IDSA: journal supplements, often free; check the article licence.
- FDA labels: `accessdata.fda.gov`; EMA: `ema.europa.eu` — authoritative for
  approved indications, doses, contraindications.
- National registries and ECDC/GBD for epidemiology.

### 2.6 Search log

Keep a table in the front matter:

| Chapter | Question | Query | Database | Date | Hits screened | Included |
|---|---|---|---|---|---|---|
| 01 | … | … | PubMed | 2026-12-05 | 120 | 14 |

This is not a formal PRISMA review, but it makes the method auditable.

## 3. Reference verification

A reference is usable only if:

- the title and first author match the source;
- the year is correct;
- it has a PMID, DOI, ISBN or stable URL;
- it is not retracted (check PubMed/PMC `is_retracted` or the article page);
- the claim you attach to it is actually supported.

Minimum record:

```yaml
- key: idsa2019
  type: guideline
  authors: "Metlay JP; Waterer GW; Long AC; et al."
  title: "Diagnosis and Treatment of Adults with Community-acquired Pneumonia"
  journal: "Am J Respir Crit Care Med"
  year: 2019
  volume: "200"
  issue: "7"
  pages: "e45-e67"
  doi: "10.1164/rccm.201908-1581ST"
  pmid: "31573350"
```

`type`: `guideline`, `systematic_review`, `rct`, `cohort`, `review`, `book`,
`report`, `web`, `label`.

If you cannot verify a record, either drop it or mark the claim as uncertain.
Never invent an identifier to satisfy the validator.

If PubMed/PMC is unreachable, stop and tell the user. Do not fall back on
remembered citations: write only what you can support with sources the user
supplied, and label the draft as unverified.

## 4. Evidence grading in prose

Use explicit labels:

- **Raccomandazione forte, qualità alta** — "si raccomanda".
- **Raccomandazione condizionale, qualità moderata** — "si suggerisce".
- **Evidenza bassa / molto bassa** — "può essere considerato", "dati limitati".
- **Consenso di esperti** — "per consenso", with the source.

For each major recommendation, state:

1. the recommendation;
2. the strength and quality;
3. the supporting source;
4. the main caveat (population, setting, availability).

Example:

> Nei pazienti ambulatoriali senza comorbilità, l'amoxicillina è la prima
> scelta (raccomandazione forte, qualità moderata) [@idsa2019]. La copertura
> dei patogeni atipici è raccomandata solo in presenza di fattori di rischio o
> di epidemiologia locale rilevante.

## 5. Drug dosing rules

A dosing table must state:

- **Population** (adult, paediatric with weight band, renal impairment).
- **Drug, dose, route, frequency, duration.**
- **Indication** and setting (outpatient, ward, ICU).
- **Renal/hepatic adjustment** when relevant.
- **Key interactions and contraindications.**
- **Monitoring** (levels, renal function, ECG, etc.).
- **Source** — guideline/label citation in the table caption or a note.

Never:

- invent a dose or a regimen;
- present an unapproved use as standard;
- omit the "verify against the label" caveat;
- give a dose for a named patient.

For paediatric doses, use weight-based units (mg/kg) and state the maximum.
For renal dosing, state the eGFR/CrCl threshold and the adjustment.

## 6. Safety and scope

- **Emergency red flags** belong in a `danger` callout near the clinical
  presentation, not buried in a table.
- **When to refer/admit** criteria must be explicit and sourced.
- **Pregnancy and lactation** need a dedicated subsection when the drug or
  disease affects them.
- **Immunocompromised** patients often have different pathogens and different
  evidence; do not extrapolate silently.
- **Jurisdiction**: drug availability, vaccination schedules and guideline
  thresholds differ. State the default and flag exceptions.
- **Uncertainty**: mark controversies and evidence gaps; do not manufacture
  consensus.

## 7. Copyright and licensing

### 7.1 Text

- **Do not copy** from Merck Manual, UpToDate, DynaMed, BMJ Best Practice or
  any all-rights-reserved source. Facts are not copyrightable; expression is.
  Synthesize in your own words and cite.
- **Merck Manual / MSD Manuals**: the terms of use prohibit reproduction,
  modification, redistribution, scraping, data mining and use for AI training.
  Do not include it in the corpus, do not paraphrase it wholesale, and do not
  cite it as the source of a recommendation. Use the primary literature and
  guidelines instead.
- **PubMed abstracts**: NLM does not claim copyright, but publishers may.
  Use them to identify evidence; do not republish long excerpts.
- **PMC open access**: reuse only under the article's licence.
  - `CC BY`, `CC BY-SA`, `CC0`, public domain — reusable with attribution.
  - `CC BY-NC` — non-commercial outputs only.
  - `CC BY-NC-ND` — no adapted/derivative text; avoid for a treatise.
  - `None` / `TDM` — do not reuse.
- **MedlinePlus / US government works** — generally public domain; attribute
  NLM. Images may be licensed separately.
- **NCBI Bookshelf** — licence is per book; check the title page. StatPearls is
  generally CC BY, but verify the chapter.

### 7.2 Images

- Original SVG schematics: you own them; mark `data-credit="Originale."`.
- User-supplied images: record source, licence and permission in
  `figures/credits.yaml`.
- Never use a copyrighted clinical image without permission, even if it is
  publicly viewable.
- Never generate a fake radiograph, histology slide or patient photograph.
- Redraw a concept as a schematic rather than copying a figure.

**Sourcing instrumental images (RX/CT/MRI/DXA/echo).**

**Default:** a monografia includes **6–10 licensed instrumental images**
(2–3 for a standard entry, 1–2 for a scheda). Sourcing is part of the work,
not an optional add-on. If none can be licensed, say so explicitly and mark
the entry incomplete.

1. Find an open-access case report with the relevant modality:
   `brucellosis[tiab] AND (MRI[tiab] OR tomography[tiab] OR echocardiography[tiab]) AND "open access"[filter]`
   in PMC.
2. Verify the article licence before use:
   `https://pmc-oa-opendata.s3.amazonaws.com/PMC<id>.1/PMC<id>.1.json`
   and read `license_code`. Prefer `CC BY`; use `CC BY-NC` only for
   non-commercial output; avoid `ND`.
3. Read the article XML and locate the figure:
   `.../PMC<id>.1/PMC<id>.1.xml`, elements `<fig>`, `<caption>`,
   `<graphic xlink:href="...">`.
4. Download the media file from the same S3 prefix:
   `.../PMC<id>.1/<graphic href>`.
5. Record in `figures/credits.yaml`:

```yaml
img-01-mri.jpg:
  source: "Authors. Title. Journal. Year;Volume(Issue):Pages."
  license: "CC BY 4.0"
  url: "https://doi.org/..."
```

6. Caption with modality, level/side, finding and clinical context; put the
   attribution in the caption (`data-credit`) and in `credits.yaml`.
7. For three modalities, compose a single A/B/C plate with PIL/ImageMagick and
   use one figure with one caption; this controls the page budget.
8. Check for patient identifiers (names, faces, dates of birth, hospital
   numbers). Crop or choose another image if present. Hospital names on
   ultrasound stills are usually acceptable but prefer cropping when easy.

**Other sources.**

- Wikimedia Commons: prefer CC BY / CC BY-SA / CC0; check the file page.
- CDC PHIL, NIH, NCI Visuals Online: often public domain; credit the institution.
- Radiopaedia: CC BY-NC-SA; only for non-commercial, share-alike outputs; avoid
  in an all-rights-reserved book.
- Do not scrape hospitals' websites or use images from papers without a
  licence, even if the article is free to read.

### 7.3 AI-generated illustrations

AI illustrations are permitted only as **original didactic art**, never as
clinical evidence.

- Caps: **10 for a monografia, 3 for a standard entry, 2 for a scheda**;
  `illustrate.py` refuses more and the validator treats more as an error.
- Generate only through `illustrate.py`, so the model, prompt, in-image
  caption, date, cost and licence land in `figures/credits.yaml`. Do not paste
  an image from a chat UI.
- The prompt must describe one anatomical/physiological/pathophysiological
  concept. The artwork itself is wordless; `illustrate.py` composites the single
  short `internal_caption` (≤90 characters, book language) into a clean bottom
  band. No labels, arrows, signatures, watermarks or borders. The Markdown
  caption below expands it.
- Never depict a real patient, a named person, a specific copyrighted plate, a
  fake radiograph, histology or photograph.
- Review against the text and a standard reference; regenerate if a structure
  is wrong. Only then set `reviewed_against_text: true`.
- Caption as an original AI illustration; never let it stand in for an
  instrumental image or count toward `imaging_count`.
- Check the current FLUX/OpenRouter terms for the intended use (especially
  commercial). The generated file is model output, not a CC-licensed work.

### 7.4 Output licence

`book.yaml.license` governs the book, not the sources. A restrictive output
licence does not remove the attribution obligations of CC BY sources. Include
a "Crediti e licenze" section in the front matter when you reuse CC BY
material.

## 8. Quality checklist before build

- [ ] A monografia has at least 25,000 words (target 25,000–35,000).
- [ ] A monografia has 6–10 licensed instrumental images (2–3 standard, 1–2
      scheda), each with source, licence and URL in `figures/credits.yaml`.
- [ ] Every chapter has key points and references.
- [ ] Every treatment claim has a source.
- [ ] Every dose has population, route, frequency, duration and caveat.
- [ ] Red flags present in clinical chapters.
- [ ] Special populations covered.
- [ ] Controversies and evidence gaps stated.
- [ ] AI illustrations within cap (10/3/2), Netter style, `.illustration`,
      legible `internal_caption`, credited and `reviewed_against_text: true`;
      none used as clinical imaging.
- [ ] Date cut-off stated.
- [ ] Disclaimer present.
- [ ] No fabricated references, images or patient data.
- [ ] Licences recorded for non-original material.
- [ ] Validator exits 0; EPUB checker exits 0; export checker exits 0.
- [ ] No figure shows only its caption in EPUB or PDF.
- [ ] HTML sidebar, EPUB nav and PDF outline carry the same h2–h4 TOC.
- [ ] Delivery tree present under `deploy/home/<entry>/<document-type>/`.
