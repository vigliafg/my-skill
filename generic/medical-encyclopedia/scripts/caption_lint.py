#!/usr/bin/env python3
"""Lint figure captions so images are always decodable.

A caption must explain the image, not restate its title. The rules are in
``references/caption-system.md``. The linter checks figure captions and the
optional metadata in ``figures/captions.yaml`` / ``figures/illustrations.yaml``.

Usage:
    python3 caption_lint.py PROJECT
"""

from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from pathlib import Path

try:
    import yaml  # noqa: F401  (loaded through build.load_yaml)
except ImportError:  # pragma: no cover
    sys.exit("Missing dependency: python3 -m pip install --user pyyaml")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402

TYPES = {
    "anatomical", "mechanistic", "comparative", "topographic", "clinical",
    "algorithm", "timeline", "chart", "plate", "diagram",
}
MIN_WORDS = {
    "anatomical": 45,
    "mechanistic": 80,
    "comparative": 60,
    "topographic": 45,
    "clinical": 35,
    "algorithm": 40,
    "timeline": 40,
    "chart": 35,
    "plate": 50,
    "diagram": 40,
}
BANNED = (
    "schema che mostra",
    "figura che illustra",
    "rappresentazione di",
    "come si vede",
    "figura illustrativa",
    "immagine che mostra",
    "meccanismi d azione",
)


def norm(value: str) -> str:
    value = unicodedata.normalize("NFKD", str(value))
    value = "".join(c for c in value if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def load_meta(root: Path) -> dict[str, dict]:
    """Merge figures/captions.yaml and figures/illustrations.yaml by figure id."""
    captions = build.load_yaml(root / "figures" / "captions.yaml", {}) or {}
    spec = build.load_yaml(root / "figures" / "illustrations.yaml", {}) or {}
    items = {}
    if isinstance(spec, dict):
        for item in spec.get("items") or []:
            if isinstance(item, dict) and item.get("id"):
                items[str(item["id"])] = item
    meta: dict[str, dict] = {}
    if isinstance(captions, dict):
        for fid, rec in captions.items():
            if isinstance(rec, dict):
                meta[str(fid)] = dict(rec)
    for fid, item in items.items():
        base = meta.setdefault(fid, {})
        for key in ("type", "panels", "key_terms", "take_home", "internal_caption",
                    "panel_layout", "modality"):
            if key in item and key not in base:
                base[key] = item[key]
    return meta


def infer_type(fig: build.Figure, meta: dict) -> str:
    declared = str(meta.get("type") or "").strip().lower()
    if declared in TYPES:
        return declared
    classes = set(fig.classes.split())
    if "clinical" in classes:
        return "clinical"
    if "illustration" in classes:
        return "mechanistic"
    if "flow" in classes:
        return "algorithm"
    if "timeline" in classes:
        return "timeline"
    if "layers" in classes:
        return "diagram"
    return "diagram"


def _panels(meta: dict) -> dict[str, str]:
    raw = meta.get("panels")
    if isinstance(raw, dict):
        return {str(k): str(v) for k, v in raw.items()}
    if isinstance(raw, list):
        return {chr(65 + i): str(v) for i, v in enumerate(raw)}
    return {}


def lint_book(book: build.Book) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    meta = load_meta(book.root)
    credits = build.load_yaml(book.root / "figures" / "credits.yaml", {}) or {}
    if not isinstance(credits, dict):
        credits = {}

    for fig in book.figures.values():
        where = f"{fig.chapter}: figure {fig.id}"
        m = meta.get(fig.id, {})
        typ = infer_type(fig, m)
        caption = fig.caption.strip()
        cred = credits.get(Path(fig.src).name) or {}
        internal = str(cred.get("internal_caption") or "").strip() if isinstance(cred, dict) else ""
        if not internal:
            internal = str(m.get("internal_caption") or "").strip()

        if not caption:
            errors.append(f"{where}: empty caption")
            continue

        wc = len(caption.split())
        minimum = MIN_WORDS.get(typ, 35)
        if wc < minimum:
            errors.append(
                f"{where}: caption has {wc} words; a {typ} caption needs at "
                f"least {minimum}. Decode the image, do not restate its title."
            )
        if internal and norm(caption) == norm(internal):
            errors.append(
                f"{where}: caption repeats the internal anchor; expand it with "
                "the panel/structure map and a take-home"
            )

        low = norm(caption)
        for phrase in BANNED:
            if phrase in low and wc < max(minimum * 1.5, 24):
                errors.append(
                    f"{where}: generic-only caption ('{phrase}'); name the "
                    "panels, structures or steps"
                )
                break

        panels = _panels(m)
        for label in panels:
            if not re.search(rf"\b{re.escape(label)}\b", caption):
                errors.append(
                    f"{where}: panel {label} ({panels[label]}) is not mapped "
                    "in the caption"
                )

        terms = [str(t) for t in (m.get("key_terms") or []) if str(t).strip()]
        if terms:
            present = [t for t in terms if norm(t) in low]
            need = min(3, len(terms))
            if len(present) < need:
                warnings.append(
                    f"{where}: caption uses {len(present)}/{len(terms)} key "
                    f"terms (need {need}): {', '.join(terms)}"
                )

        if not str(m.get("take_home") or "").strip():
            warnings.append(f"{where}: no take_home in figures/captions.yaml")

        if typ == "clinical":
            modality = str(m.get("modality") or "").strip().lower()
            if modality and norm(modality) not in low:
                warnings.append(
                    f"{where}: clinical caption does not name the modality "
                    f"'{modality}'"
                )
            if not re.search(r"\b(destra|sinistra|destro|sinistro|lato|livello|l\d|d\d)\b", low):
                warnings.append(
                    f"{where}: clinical caption should state side/level when "
                    "relevant"
                )

        if wc > 220:
            warnings.append(
                f"{where}: caption is {wc} words; consider splitting or moving "
                "detail into the text"
            )

    return errors, warnings


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Lint medical figure captions.")
    ap.add_argument("project")
    args = ap.parse_args(argv)
    root = Path(args.project).expanduser().resolve()
    book = build.load_book(root)
    errors, warnings = lint_book(book)
    print("MEDICAL ENCYCLOPEDIA — CAPTION LINT")
    print(f"Project: {root}")
    print(f"Figures: {len(book.figures)}")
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
