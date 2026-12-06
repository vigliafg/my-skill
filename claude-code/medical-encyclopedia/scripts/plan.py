#!/usr/bin/env python3
"""Print the budget for one of the three medical-encyclopedia dimensions.

Usage:
    python3 plan.py --dimension standard
    python3 plan.py --dimension monografia --json
"""

from __future__ import annotations

import argparse
import json

DIMENSIONS = {
    "scheda": {
        "name": "Scheda sinottica",
        "pages": "8–12",
        "words": "2.500–4.000",
        "tables": "2–3",
        "diagrams": "2–3",
        "graphs": "0–1",
        "illustrations": "1–2 (max 2)",
        "images": "1–2",
        "references": "8–12",
        "chapters": "1",
        "reviewers": "1",
        "profile": "entry",
        "length": "brief",
        "target_pages": 10,
        "sections": [
            "Punti chiave", "Definizione", "Epidemiologia",
            "Eziologia e fattori di rischio", "Presentazione clinica e red flags",
            "Diagnosi e algoritmo", "Trattamento e tabella dosi",
            "Prevenzione", "Educazione del paziente",
        ],
    },
    "standard": {
        "name": "Voce enciclopedica standard",
        "pages": "20–30",
        "words": "6.000–10.000",
        "tables": "5–7",
        "diagrams": "4–6",
        "graphs": "1–3",
        "illustrations": "1–3 (max 3)",
        "images": "2–3",
        "references": "20–30",
        "chapters": "1 (o 2–3 brevi)",
        "reviewers": "1–2",
        "profile": "entry",
        "length": "standard",
        "target_pages": 30,
        "sections": [
            "Sintesi", "Punti chiave", "Definizione",
            "Epidemiologia e impatto", "Eziologia e microbiologia",
            "Trasmissione e fattori di rischio", "Fisiopatologia",
            "Presentazione clinica", "Diagnosi e algoritmo",
            "Diagnosi differenziale", "Trattamento e tabella dosi",
            "Complicanze e popolazioni speciali", "Prevenzione",
            "Prognosi e follow-up", "Controversie",
            "Casi clinici e autovalutazione", "Educazione del paziente",
        ],
    },
    "monografia": {
        "name": "Monografia didattica",
        "pages": "60–100",
        "words": "25.000–35.000",
        "tables": "12–18",
        "diagrams": "10–15",
        "graphs": "4–8",
        "illustrations": "6–10 (max 10)",
        "images": "6–10 (required)",
        "references": "50–80",
        "chapters": "8–12",
        "reviewers": "3+",
        "profile": "treatise",
        "length": "monograph",
        "target_pages": 80,
        "sections": [
            "Apparato del libro (prefazione, metodo, gradi dell'evidenza, "
            "abbreviazioni, glossario, indice dettagliato)",
            "8–12 capitoli, ciascuno con punti chiave, diagnosi, terapia, "
            "popolazioni speciali e riferimenti",
            "Tabelle di evidenza per capitolo",
            "Casi clinici e autovalutazione",
            "Sintesi e prospettive",
        ],
    },
}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Print a medical-encyclopedia budget.")
    ap.add_argument("--dimension", required=True,
                    choices=sorted(DIMENSIONS))
    ap.add_argument("--topic", default="argomento")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    d = DIMENSIONS[args.dimension]
    if args.json:
        print(json.dumps({"topic": args.topic, **d}, ensure_ascii=False, indent=2))
        return 0
    print(f"# {d['name']} — {args.topic}\n")
    print("| Voce | Budget |")
    print("|---|---|")
    for key, label in [
        ("pages", "Pagine A4"), ("words", "Parole"), ("tables", "Tabelle"),
        ("diagrams", "Diagrammi SVG"), ("graphs", "Grafici"),
        ("illustrations", "Illustrazioni AI"),
        ("images", "Immagini strumentali"), ("references", "Riferimenti"),
        ("chapters", "Capitoli"), ("reviewers", "Revisori"),
    ]:
        print(f"| {label} | {d[key]} |")
    print(f"\n`book.yaml`: `profile: {d['profile']}`, "
          f"`length: {d['length']}`, `target_pages: {d['target_pages']}`, "
          f"`document_type: {args.dimension}`\n")
    if args.dimension == "monografia":
        print("Default source document: the full monografia is always written "
              "first, with at least 25,000 words and 6–10 licensed instrumental "
              "images (`imaging: required`).\n")
    else:
        print("Derived format: produce it from the full monografia with "
              "`derive.py`; do not re-research from scratch.\n")
    print("## Sezioni")
    for s in d["sections"]:
        print(f"- {s}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
