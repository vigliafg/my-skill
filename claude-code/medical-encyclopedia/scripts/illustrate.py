#!/usr/bin/env python3
"""Generate original medical illustrations with FLUX via OpenRouter.

The per-document cap is 10 for a monografia, 3 for a standard entry and 2 for a
scheda (``illustration_max`` in book.yaml can lower it). This script is the
only sanctioned way to create them: it records model, prompt, in-image caption,
cost and licence in ``figures/credits.yaml`` so build and validation can audit
them.

Usage:
    python3 illustrate.py PROJECT                    # generate the spec
    python3 illustrate.py PROJECT --only fig-12      # one item
    python3 illustrate.py PROJECT --dry-run          # print requests only
    python3 illustrate.py PROJECT --model klein      # pin a model
    python3 illustrate.py PROJECT --force            # regenerate existing

Spec: ``figures/illustrations.yaml`` (see assets/templates/illustrations.yaml).

Key lookup, in order:
    1. $OPENROUTER_API_KEY
    2. ~/openru.txt
    3. ~/.openru.txt

The key is never printed. Only the 1K tier is supported by design: it is the
cheapest tier, and the UI only needs web-resolution art.
"""

from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("Missing dependency: python3 -m pip install --user pyyaml")

API = "https://openrouter.ai/api/v1"
ILLUSTRATION_LIMITS = {"scheda": 2, "standard": 3, "monografia": 10}
MAX_ILLUSTRATIONS = 10
MAX_INTERNAL_CAPTION = 90
IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".webp")
CAPTION_TYPES = {
    "anatomical", "mechanistic", "comparative", "topographic", "clinical",
    "algorithm", "timeline", "chart", "plate", "diagram",
}
PANEL_RE = re.compile(r"^[A-H]$")

MODELS = {
    "klein": "black-forest-labs/flux-3-image-klein",
    "3.1": "black-forest-labs/flux-3-1-image",
    "legacy": "black-forest-labs/flux-3-image",
}

STYLE = (
    "Editorial medical illustration in the tradition of mid-century clinical "
    "anatomy atlases: gouache and watercolour on warm ivory paper, precise "
    "anatomical linework, soft dimensional shading, restrained palette of "
    "terracotta, ochre, olive and muted blue, clean uncluttered composition, "
    "generous negative space. Educational schematic, not a photograph, not a "
    "radiological image."
)
STYLE_SUFFIX = (
    " No text, no labels, no arrows, no watermark, no border, no signature, "
    "no patient identity. One clear concept per image; anatomically plausible."
)
# The short in-image caption is composited after generation (see
# overlay_internal_caption), so the model is asked for a wordless plate.
NO_TEXT_SUFFIX = " No text at all in the generated artwork."


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

def read_key() -> str:
    env = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if env:
        return env
    for path in (Path.home() / "openru.txt", Path.home() / ".openru.txt"):
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                line = line.split("=", 1)[1].strip().strip("'\"")
            return line
    raise SystemExit(
        "OpenRouter key not found. Set OPENROUTER_API_KEY or put the key in "
        "~/openru.txt"
    )


def book_limit(root: Path) -> tuple[int, str]:
    """Return (cap, language) from book.yaml. Monografia defaults to 10."""
    meta = load_yaml(root / "book.yaml", {})
    if not isinstance(meta, dict):
        meta = {}
    lang = str(meta.get("language") or "it").strip().lower()[:2]
    if lang not in ("it", "en"):
        lang = "it"
    dim = str(meta.get("document_type") or meta.get("dimension") or "").lower()
    if dim not in ILLUSTRATION_LIMITS:
        length = str(meta.get("length") or "").lower()
        dim = ("scheda" if length == "brief" else
               "standard" if length == "standard" else "monografia")
    cap = ILLUSTRATION_LIMITS.get(dim, MAX_ILLUSTRATIONS)
    try:
        declared = int(meta.get("illustration_max") or 0)
    except (TypeError, ValueError):
        declared = 0
    if declared > 0:
        cap = min(declared, cap)
    return cap, lang


def load_spec(path: Path, limit: int = MAX_ILLUSTRATIONS) -> dict:
    if not path.exists():
        raise SystemExit(f"illustration spec not found: {path}")
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise SystemExit("illustrations.yaml must be a mapping with an 'items' list")
    items = data.get("items") or []
    if not isinstance(items, list):
        raise SystemExit("illustrations.yaml: 'items' must be a list")
    if len(items) > limit:
        raise SystemExit(
            f"illustrations.yaml has {len(items)} items; this document allows at "
            f"most {limit} (monografia 10, standard 3, scheda 2)"
        )
    seen: set[str] = set()
    for item in items:
        if not isinstance(item, dict):
            raise SystemExit("illustrations.yaml: every item must be a mapping")
        ident = str(item.get("id", "")).strip()
        if not re.fullmatch(r"fig-[\w-]+", ident):
            raise SystemExit(f"illustrations.yaml: invalid id {ident!r} (use fig-…)")
        if ident in seen:
            raise SystemExit(f"illustrations.yaml: duplicate id {ident!r}")
        seen.add(ident)
        if not str(item.get("prompt", "")).strip():
            raise SystemExit(f"illustrations.yaml: item {ident} has no prompt")
        internal = str(item.get("internal_caption") or "").strip()
        if len(internal) > MAX_INTERNAL_CAPTION:
            raise SystemExit(
                f"illustrations.yaml: item {ident} internal_caption is "
                f"{len(internal)} chars; keep it short (≤{MAX_INTERNAL_CAPTION})"
            )
        typ = str(item.get("type") or "").strip().lower()
        if typ and typ not in CAPTION_TYPES:
            raise SystemExit(
                f"illustrations.yaml: item {ident} has unknown type {typ!r}; "
                f"use one of {sorted(CAPTION_TYPES)}"
            )
        panels = item.get("panels")
        if panels is not None:
            if isinstance(panels, dict):
                labels = [str(k) for k in panels]
            elif isinstance(panels, list):
                labels = [chr(65 + i) for i in range(len(panels))]
            else:
                raise SystemExit(
                    f"illustrations.yaml: item {ident} panels must be a "
                    "mapping or a list"
                )
            if len(labels) > 8:
                raise SystemExit(
                    f"illustrations.yaml: item {ident} has {len(labels)} "
                    "panels; the maximum is 8"
                )
            if any(not PANEL_RE.fullmatch(label) for label in labels):
                raise SystemExit(
                    f"illustrations.yaml: item {ident} panel labels must be "
                    "A–H"
                )
        layout = str(item.get("panel_layout") or "vertical").lower()
        if layout not in ("vertical", "horizontal", "grid"):
            raise SystemExit(
                f"illustrations.yaml: item {ident} panel_layout must be "
                "vertical, horizontal or grid"
            )
        key_terms = item.get("key_terms")
        if key_terms is not None and not isinstance(key_terms, list):
            raise SystemExit(
                f"illustrations.yaml: item {ident} key_terms must be a list"
            )
    return data


def panel_map(item: dict) -> dict[str, str]:
    panels = item.get("panels")
    if isinstance(panels, dict):
        return {str(k): str(v) for k, v in panels.items()}
    if isinstance(panels, list):
        return {chr(65 + i): str(v) for i, v in enumerate(panels)}
    return {}


def panel_legend(item: dict, limit: int = 26) -> list[str]:
    """Short A/B/C labels for the in-image band."""
    legend: list[str] = []
    for label, text in panel_map(item).items():
        short = re.split(r"[:;]", text.strip(), 1)[0].strip()
        if not short:
            short = text.strip()
        if len(short) > limit:
            short = short[: limit - 1].rstrip() + "…"
        legend.append(f"{label} {short}")
    return legend


def load_yaml(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return default if data is None else data


def write_yaml(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "# Managed by illustrate.py — source, licence and review state per image.\n"
        + yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=100),
        encoding="utf-8",
    )


# ---------------------------------------------------------------------------
# Model pricing (1K only)
# ---------------------------------------------------------------------------

def _get_json(url: str, key: str, *, timeout: int = 60) -> dict:
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    })
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.load(resp)


def one_k_price(model_id: str, key: str) -> float | None:
    """Return the cheapest 1K price for a model, or None if unknown."""
    try:
        data = _get_json(f"{API}/images/models/{model_id}/endpoints", key)
    except Exception:
        return None
    prices: list[float] = []
    for endpoint in data.get("endpoints", []):
        for row in endpoint.get("pricing", []):
            variant = str(row.get("variant", "")).lower()
            if variant in ("1k", "low_1k", "high_1k"):
                try:
                    prices.append(float(row["cost_usd"]))
                except (KeyError, TypeError, ValueError):
                    pass
    return min(prices) if prices else None


def choose_model(choice: str, key: str) -> tuple[str, str | None, float | None]:
    """Return (model_id, quality, estimated_cost).

    ``auto`` compares the cheapest 1K rate of Klein and FLUX 3.1 and picks the
    lower one; ties go to Klein, the open-weights model with the most stable
    price. FLUX 3.1 needs an explicit ``quality`` argument.
    """
    choice = (choice or "auto").strip().lower()
    if choice in ("auto", "cheapest"):
        klein = one_k_price(MODELS["klein"], key)
        new = one_k_price(MODELS["3.1"], key)
        if new is not None and klein is not None and new < klein:
            return MODELS["3.1"], "low", new
        if klein is not None:
            return MODELS["klein"], None, klein
        if new is not None:
            return MODELS["3.1"], "low", new
        return MODELS["klein"], None, None
    if choice in ("klein", MODELS["klein"]):
        return MODELS["klein"], None, one_k_price(MODELS["klein"], key)
    if choice in ("3.1", "3-1", "3.1-low", MODELS["3.1"]):
        return MODELS["3.1"], "low", one_k_price(MODELS["3.1"], key)
    if choice in ("3.1-high", "3-1-high"):
        return MODELS["3.1"], "high", one_k_price(MODELS["3.1"], key)
    if choice == MODELS["legacy"]:
        return MODELS["legacy"], None, one_k_price(MODELS["legacy"], key)
    if "/" in choice:
        return choice, None, one_k_price(choice, key)
    raise SystemExit(f"unknown --model {choice!r}; use auto, klein, 3.1, or a model id")


# ---------------------------------------------------------------------------
# Generation
# ---------------------------------------------------------------------------

def build_prompt(item: dict, spec: dict, use_style: bool, lang: str = "it") -> str:
    prompt = str(item["prompt"]).strip()
    if not use_style:
        return prompt
    style_raw = str(spec.get("style") or "netter").strip()
    style = STYLE if style_raw.lower() in ("netter", "netter-style", "house") else style_raw
    return f"{style} {prompt}{STYLE_SUFFIX}{NO_TEXT_SUFFIX}"


def request_image(model: str, prompt: str, *, aspect: str, quality: str | None,
                  key: str) -> tuple[bytes, dict]:
    body: dict[str, Any] = {
        "model": model,
        "prompt": prompt,
        "resolution": "1K",
        "aspect_ratio": aspect,
        "output_format": "png",
        "n": 1,
        "response_format": "url",
    }
    if quality:
        body["quality"] = quality
    req = urllib.request.Request(
        f"{API}/images",
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://localhost/medical-encyclopedia",
            "X-Title": "medical-encyclopedia",
        },
    )
    last: Exception | None = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=300) as resp:
                payload = json.load(resp)
            break
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:600]
            last = RuntimeError(f"HTTP {exc.code}: {detail}")
            if exc.code not in (429, 500, 502, 503, 504):
                raise last
        except Exception as exc:  # network timeout, DNS, …
            last = exc
        time.sleep(2 + attempt * 3)
    else:
        raise RuntimeError(f"image request failed: {last}")

    items = payload.get("data") or []
    if not items:
        raise RuntimeError(f"no image returned: {json.dumps(payload)[:400]}")
    entry = items[0]
    if entry.get("b64_json"):
        data = base64.b64decode(entry["b64_json"])
    elif entry.get("url"):
        with urllib.request.urlopen(entry["url"], timeout=180) as resp:
            data = resp.read()
    else:
        raise RuntimeError("response has neither b64_json nor url")
    return data, payload.get("usage") or {}


def optimize_image(path: Path, max_width: int) -> None:
    """Optional: keep the archive small without visible quality loss."""
    if max_width <= 0:
        return
    try:
        from PIL import Image
    except Exception:
        return
    try:
        with Image.open(path) as img:
            img.load()
            if img.width > max_width:
                height = round(img.height * max_width / img.width)
                img = img.resize((max_width, height), Image.LANCZOS)
            if path.suffix.lower() in (".jpg", ".jpeg"):
                img.convert("RGB").save(path, "JPEG", quality=90, optimize=True)
            elif path.suffix.lower() == ".png":
                if img.mode not in ("RGB", "RGBA", "L"):
                    img = img.convert("RGB")
                img.save(path, "PNG", optimize=True)
    except Exception as exc:  # optimisation is never fatal
        print(f"  note: image optimisation skipped ({exc})")


def _fonts():
    serif = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSerif.ttf",
    ]
    sans = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
    ]
    return serif, sans


def _load_font(paths, size: int):
    from PIL import ImageFont
    for p in paths:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _wrap(draw, text: str, font, max_width: int) -> list[str]:
    lines, line = [], ""
    for word in text.split():
        trial = (line + " " + word).strip()
        if draw.textlength(trial, font=font) <= max_width:
            line = trial
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines or [""]


def overlay_internal_caption(path: Path, text: str,
                             legend: list[str] | None = None) -> bool:
    """Composite the anchor caption (and optional A/B/C legend) at the bottom.

    Rendering the text ourselves is deterministic and legible; generated text
    inside the artwork is not. The expanded caption still lives below the
    figure in the document.
    """
    if not text.strip():
        return False
    try:
        from PIL import Image, ImageDraw
    except Exception:
        print("  note: Pillow unavailable; in-image caption not composited")
        return False
    try:
        with Image.open(path) as src:
            img = src.convert("RGB")
        width, height = img.size
        pad = max(16, int(width * 0.035))
        paper = (243, 238, 226)
        ink = (29, 28, 24)
        muted = (109, 101, 88)
        gold = (140, 103, 44)
        serif, sans = _fonts()

        legend = [str(x) for x in (legend or []) if str(x).strip()]
        band_h = max(110 if legend else 78, int(height * (0.17 if legend else 0.13)))
        draw = ImageDraw.Draw(img)
        draw.rectangle([0, height - band_h, width, height], fill=paper)
        draw.rectangle([0, height - band_h, width, height - band_h + 3], fill=gold)

        size = max(18, min(48, int(width / 30)))
        while True:
            font = _load_font(serif, size)
            lines = _wrap(draw, text, font, width - 2 * pad)
            if len(lines) <= 2 or size <= 16:
                break
            size -= 2
        line_h = int(size * 1.32)

        legend_lines: list[str] = []
        legend_font = None
        legend_h = 0
        if legend:
            legend_size = max(12, min(22, int(width / 62)))
            legend_font = _load_font(sans, legend_size)
            legend_lines = _wrap(draw, " · ".join(legend), legend_font,
                                 width - 2 * pad)
            legend_h = len(legend_lines) * int(legend_size * 1.35) + 6

        total = len(lines) * line_h + legend_h
        y = height - band_h + (band_h - total) // 2 - 2
        for line in lines:
            w = draw.textlength(line, font=font)
            draw.text(((width - w) / 2, y), line, font=font, fill=ink)
            y += line_h
        if legend_font:
            y += 2
            for line in legend_lines:
                w = draw.textlength(line, font=legend_font)
                draw.text(((width - w) / 2, y), line, font=legend_font, fill=muted)
                y += int(legend_font.size * 1.35)
        img.save(path, "PNG", optimize=True)
        return True
    except Exception as exc:  # overlay is never fatal
        print(f"  note: in-image caption overlay skipped ({exc})")
        return False


def overlay_panel_labels(path: Path, labels: list[str],
                         layout: str = "vertical") -> bool:
    """Draw A/B/C/D labels in the corner of each panel (Pillow, not the model)."""
    if not labels:
        return False
    try:
        from PIL import Image, ImageDraw
    except Exception:
        print("  note: Pillow unavailable; panel labels not composited")
        return False
    try:
        with Image.open(path) as src:
            img = src.convert("RGB")
        width, height = img.size
        # Leave the bottom band for the caption; split the rest into panels.
        usable_h = int(height * 0.86)
        paper = (243, 238, 226)
        ink = (29, 28, 24)
        gold = (140, 103, 44)
        sans, _ = _fonts()
        n = len(labels)
        size = max(16, min(30, int(width / 48)))
        font = _load_font(_fonts()[1], size)
        box = size + 14
        draw = ImageDraw.Draw(img)

        def label_at(x0: int, y0: int, text: str) -> None:
            x, y = x0 + 12, y0 + 12
            draw.rounded_rectangle([x, y, x + box, y + box], radius=5,
                                   fill=paper, outline=gold, width=2)
            tw = draw.textlength(text, font=font)
            draw.text((x + (box - tw) / 2, y + 2), text, font=font, fill=ink)

        if layout == "horizontal":
            step = width / n
            for i, label in enumerate(labels):
                label_at(int(i * step), 0, label)
        elif layout == "grid":
            import math
            cols = max(1, math.ceil(math.sqrt(n)))
            rows = max(1, math.ceil(n / cols))
            w, h = width / cols, usable_h / rows
            for i, label in enumerate(labels):
                label_at(int((i % cols) * w), int((i // cols) * h), label)
        else:  # vertical
            step = usable_h / n
            for i, label in enumerate(labels):
                label_at(0, int(i * step), label)

        img.save(path, "PNG", optimize=True)
        return True
    except Exception as exc:  # overlay is never fatal
        print(f"  note: panel label overlay skipped ({exc})")
        return False


def update_credits(root: Path, item: dict, *, model: str, quality: str | None,
                   prompt: str, cost: float | None, usage: dict,
                   internal_caption: str = "",
                   caption_overlay: bool = False) -> None:
    path = root / "figures" / "credits.yaml"
    credits = load_yaml(path, {})
    if not isinstance(credits, dict):
        credits = {}
    file_name = Path(item.get("file") or f"figures/{item['id']}.png").name
    existing = credits.get(file_name)
    if not isinstance(existing, dict):
        existing = {}
    existing.update({
        "kind": "illustration",
        "generated_by": "ai",
        "source": f"Original AI illustration generated with {model} via OpenRouter",
        "license": (
            "Original model output. Verify FLUX/OpenRouter terms before "
            "commercial use; not a clinical or diagnostic image."
        ),
        "model": model,
        "quality": quality or "standard",
        "style": "netter",
        "prompt": prompt,
        "internal_caption": internal_caption,
        "caption_type": str(item.get("type") or ""),
        "panel_labels": list(panel_map(item).keys()),
        "key_terms": list(item.get("key_terms") or []),
        "take_home": str(item.get("take_home") or ""),
        "in_image_caption_composited": caption_overlay,
        "created": date.today().isoformat(),
        "cost_usd": round(float(cost), 6) if cost is not None else None,
        "image_tokens": usage.get("completion_tokens_details", {}).get("image_tokens"),
        "reviewed_against_text": bool(existing.get("reviewed_against_text", False)),
    })
    credits[file_name] = existing
    write_yaml(path, credits)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Generate medical illustrations via OpenRouter.")
    ap.add_argument("project")
    ap.add_argument("--spec", default=None,
                    help="spec file (default: PROJECT/figures/illustrations.yaml)")
    ap.add_argument("--only", action="append", default=None,
                    metavar="FIG-ID", help="generate only this item (repeatable)")
    ap.add_argument("--model", default=None,
                    help="auto (cheapest 1K), klein, 3.1, 3.1-high, or a model id")
    ap.add_argument("--aspect-ratio", default=None, help="default: spec or 4:3")
    ap.add_argument("--force", action="store_true", help="regenerate existing files")
    ap.add_argument("--dry-run", action="store_true", help="print requests, do not call")
    ap.add_argument("--no-style", action="store_true",
                    help="use the raw prompt without the Netter style envelope")
    ap.add_argument("--max-width", type=int, default=1600,
                    help="downscale wider images with Pillow (0 = keep original)")
    ap.add_argument("--no-caption-overlay", action="store_true",
                    help="do not composite internal_caption into the image")
    ap.add_argument("--overlay-only", action="store_true",
                    help="only composite A/B/C panel labels on existing images")
    args = ap.parse_args(argv)

    root = Path(args.project).expanduser().resolve()
    if not (root / "book.yaml").exists():
        raise SystemExit(f"book.yaml not found in {root}")
    spec_path = Path(args.spec).expanduser() if args.spec else root / "figures" / "illustrations.yaml"
    limit, lang = book_limit(root)
    spec = load_spec(spec_path, limit)

    items = list(spec.get("items") or [])
    if args.only:
        wanted = set(args.only)
        items = [i for i in items if str(i.get("id")) in wanted]
        missing = wanted - {str(i.get("id")) for i in items}
        if missing:
            raise SystemExit(f"unknown item(s): {', '.join(sorted(missing))}")

    if args.overlay_only:
        changed = 0
        for item in items:
            panels = panel_map(item)
            if not panels:
                continue
            rel = Path(str(item.get("file") or f"figures/{item['id']}.png"))
            dest = (root / rel).resolve()
            if not dest.exists():
                print(f"skip {item.get('id')}: {rel} not found")
                continue
            layout = str(item.get("panel_layout") or "vertical").lower()
            if overlay_panel_labels(dest, list(panels.keys()), layout):
                print(f"panel labels {item.get('id')}: {', '.join(panels)} → {rel}")
                changed += 1
        print(f"\nPanel overlays: {changed}")
        return 0

    use_style = not args.no_style
    model_choice = args.model or str(spec.get("model") or "auto")
    aspect = args.aspect_ratio or str(spec.get("aspect_ratio") or "4:3")

    key = ""
    if not args.dry_run:
        key = read_key()
        model, quality, cost = choose_model(model_choice, key)
        if cost is not None:
            print(f"Model: {model}" + (f" (quality {quality})" if quality else ""))
            print(f"1K price: ${cost:.4f}/image")
    else:
        if model_choice in ("auto", "cheapest", ""):
            model, quality = MODELS["klein"], None
        elif model_choice in ("3.1", "3-1", "3.1-low"):
            model, quality = MODELS["3.1"], "low"
        elif model_choice in ("3.1-high", "3-1-high"):
            model, quality = MODELS["3.1"], "high"
        elif model_choice == "klein":
            model, quality = MODELS["klein"], None
        else:
            model, quality = MODELS.get(model_choice, model_choice), None

    generated = 0
    skipped = 0
    total_cost = 0.0
    for item in items:
        ident = str(item["id"])
        rel = Path(str(item.get("file") or f"figures/{ident}.png"))
        if rel.is_absolute() or ".." in rel.parts:
            raise SystemExit(f"item {ident}: 'file' must be a relative path inside the project")
        dest = (root / rel).resolve()
        prompt = build_prompt(item, spec, use_style, lang)
        internal_caption = str(item.get("internal_caption") or "").strip()

        if dest.exists() and not args.force:
            print(f"skip {ident}: {rel} already exists (use --force to regenerate)")
            skipped += 1
            continue

        if args.dry_run:
            print(f"\n[{ident}] {rel}")
            print(f"  model: {model}")
            print(f"  aspect: {aspect} · resolution: 1K · quality: {quality or 'standard'}")
            print(f"  limit: {limit} per document · language: {lang}")
            if internal_caption:
                print(f"  in-image caption: {internal_caption}")
                if not args.no_caption_overlay:
                    print("  caption is composited into a clean bottom band after generation")
            panels = panel_map(item)
            if panels:
                print(f"  type: {item.get('type') or 'unspecified'}")
                print("  panels: " + "; ".join(f"{k}={v}" for k, v in panels.items()))
                print("  panel labels A/B/C… are composited; map them in the caption")
            if item.get("take_home"):
                print(f"  take-home: {item['take_home']}")
            print(f"  prompt: {prompt[:600]}{'…' if len(prompt) > 600 else ''}")
            continue

        print(f"generate {ident} → {rel}")
        data, usage = request_image(model, prompt, aspect=aspect,
                                    quality=quality, key=key)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        optimize_image(dest, args.max_width)
        overlaid = False
        panels = panel_map(item)
        if internal_caption and not args.no_caption_overlay:
            overlaid = overlay_internal_caption(
                dest, internal_caption,
                legend=panel_legend(item) if panels else None,
            )
        if panels:
            overlay_panel_labels(dest, list(panels.keys()),
                                 str(item.get("panel_layout") or "vertical"))
        spent = usage.get("cost")
        if isinstance(spent, (int, float)):
            total_cost += float(spent)
        update_credits(root, item, model=model, quality=quality, prompt=prompt,
                       cost=spent if isinstance(spent, (int, float)) else None,
                       usage=usage, internal_caption=internal_caption,
                       caption_overlay=overlaid)
        generated += 1
        print(f"  saved {dest.relative_to(root)} "
              f"({dest.stat().st_size / 1024:.0f} KB)"
              + (f", ${float(spent):.4f}" if isinstance(spent, (int, float)) else ""))
        time.sleep(1.2)

    print(f"\nGenerated: {generated} | skipped: {skipped}"
          + (f" | total: ${total_cost:.4f}" if total_cost else ""))
    if not args.dry_run and generated:
        print("Next: reference each file in content/ with "
              "{#fig-id .illustration data-credit=\"Illustrazione originale (AI).\"}")
        print("Then set reviewed_against_text: true in figures/credits.yaml "
              "after checking the image against the text.")
        print("Fill figures/captions.yaml with type, panels, key_terms and "
              "take_home, and run caption_lint.py.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
