#!/usr/bin/env python3
"""svgkit — original, accessible SVG diagrams for medical reference works.

Usage:
    python3 svgkit.py spec.yaml -o figures/fig-01.svg
    python3 svgkit.py spec.yaml --stdout

Supported types: flow, layers, timeline, bars, line, forest.
No third-party dependencies; output is plain SVG with CSS-variable colours
and hex fallbacks, so it works inline (theme-aware) and standalone.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from xml.sax.saxutils import escape

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None

# ---------------------------------------------------------------------------
# Design tokens (fallbacks match assets/styles/book.css)
# ---------------------------------------------------------------------------

INK = "var(--ink)"
MUTED = "var(--muted)"
LINE = "var(--line)"
PAPER = "var(--paper)"
SURFACE = "var(--surface)"
ACCENT = "var(--accent)"
ACCENT_SOFT = "var(--accent-soft)"
WARN = "var(--warn)"
WARN_SOFT = "var(--warn-soft)"
DANGER = "var(--danger)"
DANGER_SOFT = "var(--danger-soft)"
INFO = "var(--info)"
INFO_SOFT = "var(--info-soft)"
OK = "var(--ok)"
OK_SOFT = "var(--ok-soft)"

# `:root:not(html)` matches the SVG document root when the file is opened
# standalone, but never matches when the SVG is inlined in an HTML page (whose
# root is <html>). The same palette therefore serves both cases without
# overriding the page's dark-mode tokens.
SVG_TOKENS = """
  :root:not(html) {
    --paper: #f3eee2;
    --surface: #fdf9ef;
    --ink: #1d1c18;
    --muted: #6d6558;
    --line: #dcd2bf;
    --accent: #135e57;
    --accent-soft: #e4efec;
    --warn: #8a4b1f;
    --warn-soft: #fbeee1;
    --danger: #a62b2b;
    --danger-soft: #fbe9e6;
    --info: #244f86;
    --info-soft: #eaf0f8;
    --ok: #2f6340;
    --ok-soft: #e9f2e8;
  }
"""

FONT = ("ui-sans-serif, system-ui, -apple-system, 'Segoe UI', Roboto, "
        "'Helvetica Neue', Arial, sans-serif")

SVG_STYLE = f"""{SVG_TOKENS}
  .ink {{ fill: {INK}; }}
  .muted {{ fill: {MUTED}; }}
  .accent {{ fill: {ACCENT}; }}
  .on-accent {{ fill: {PAPER}; }}
  .line {{ stroke: {LINE}; }}
  .accent-stroke {{ stroke: {ACCENT}; }}
  .danger {{ fill: {DANGER}; }}
  .danger-stroke {{ stroke: {DANGER}; }}
  .warn {{ fill: {WARN}; }}
  .warn-stroke {{ stroke: {WARN}; }}
  .surface {{ fill: {SURFACE}; }}
  text {{ font-family: var(--sans, {FONT}); }}
"""


def _classes_for(fill: str) -> str:
    """Map explicit colours to CSS classes when possible."""
    mapping = {
        INK: "ink", MUTED: "muted", ACCENT: "accent", PAPER: "on-accent",
        SURFACE: "surface", LINE: "line", DANGER: "danger", WARN: "warn",
        ACCENT_SOFT: "accent-soft", WARN_SOFT: "warn-soft",
        DANGER_SOFT: "danger-soft", INFO: "info", INFO_SOFT: "info-soft",
        OK: "ok", OK_SOFT: "ok-soft",
    }
    return mapping.get(fill, "")


def esc(text) -> str:
    return escape(str(text).replace("'", "’"), {'"': "&quot;"})


def wrap(text: str, max_chars: int) -> list[str]:
    """Greedy word wrap; preserves explicit newlines."""
    out: list[str] = []
    for paragraph in str(text).split("\n"):
        words = paragraph.split()
        if not words:
            out.append("")
            continue
        line = words[0]
        for w in words[1:]:
            if len(line) + 1 + len(w) <= max_chars:
                line += " " + w
            else:
                out.append(line)
                line = w
        out.append(line)
    return out


def text_block(x, y, lines, size=15, fill=INK, anchor="middle",
               weight="400", line_height=None, cls=""):
    lh = line_height or size * 1.28
    spans = "".join(
        f'<tspan x="{x:.1f}" dy="{0 if i == 0 else lh:.1f}">{esc(line)}</tspan>'
        for i, line in enumerate(lines)
    )
    c = cls or _classes_for(fill)
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" '
            f'text-anchor="{anchor}" font-weight="{weight}" class="{c}">'
            f'{spans}</text>')


def marker_defs() -> str:
    return f"""
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5"
            markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="{MUTED}"/>
    </marker>
    <marker id="arrow-accent" viewBox="0 0 10 10" refX="9" refY="5"
            markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="{ACCENT}"/>
    </marker>
  </defs>"""


def svg_doc(width, height, body, title, desc=""):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}"
     width="{width}" height="{height}" role="img" aria-labelledby="fig-title">
  <title id="fig-title">{esc(title)}</title>
  <desc>{esc(desc or title)}</desc>
  <style>{SVG_STYLE}</style>{marker_defs()}
  <rect x="0" y="0" width="{width}" height="{height}" fill="{PAPER}"/>
{body}
</svg>
"""


# ---------------------------------------------------------------------------
# Layout helpers
# ---------------------------------------------------------------------------

def _text_width(text, size):
    return len(str(text)) * size * 0.56


def _node_size(label, kind, max_width=280):
    size = 15
    chars = max(10, int((max_width - 36) / (size * 0.56)))
    lines = wrap(label, chars)
    width = min(max_width, max(150, max(_text_width(l, size) for l in lines) + 36))
    height = max(58, len(lines) * size * 1.28 + 30)
    if kind == "decision":
        width = max(width, 190)
        height = max(height, 104)
    return width, height, lines


def _levels(nodes, edges):
    """Longest-path layering for a DAG; falls back to input order on cycles."""
    ids = [n["id"] for n in nodes]
    incoming = {i: 0 for i in ids}
    adj = {i: [] for i in ids}
    for e in edges:
        if e["from"] in adj and e["to"] in incoming:
            adj[e["from"]].append(e["to"])
            incoming[e["to"]] += 1
    level = {i: 0 for i in ids}
    queue = [i for i in ids if incoming[i] == 0]
    seen = 0
    while queue:
        cur = queue.pop(0)
        seen += 1
        for nxt in adj[cur]:
            level[nxt] = max(level[nxt], level[cur] + 1)
            incoming[nxt] -= 1
            if incoming[nxt] == 0:
                queue.append(nxt)
    if seen != len(ids):  # cycle: use declaration order
        return {i: idx for idx, i in enumerate(ids)}
    return level


def _arrow(x1, y1, x2, y2, label="", dashed=False, accent=False):
    stroke = ACCENT if accent else MUTED
    marker = "arrow-accent" if accent else "arrow"
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    # Cubic curve with a gentle vertical bias
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    if abs(y2 - y1) >= abs(x2 - x1):
        cx1, cy1 = x1, my
        cx2, cy2 = x2, my
    else:
        cx1, cy1 = mx, y1
        cx2, cy2 = mx, y2
    path = (f'<path d="M {x1:.1f} {y1:.1f} C {cx1:.1f} {cy1:.1f}, '
            f'{cx2:.1f} {cy2:.1f}, {x2:.1f} {y2:.1f}" fill="none" '
            f'stroke="{stroke}" stroke-width="1.6" marker-end="url(#{marker})"{dash}/>')
    out = [path]
    if label:
        lines = wrap(label, 22)
        w = max(_text_width(l, 13) for l in lines) + 14
        h = len(lines) * 16 + 8
        out.append(f'<rect x="{mx - w / 2:.1f}" y="{my - h / 2:.1f}" width="{w:.1f}" '
                   f'height="{h:.1f}" rx="5" fill="{PAPER}" stroke="{LINE}" stroke-width="1"/>')
        out.append(text_block(mx, my - (len(lines) - 1) * 8 + 4, lines, 13, MUTED))
    return "\n".join(out)


def _node(x, y, w, h, label, kind="process", lines=None):
    size = 15
    lines = lines or wrap(label, max(10, int((w - 36) / (size * 0.56))))
    fills = {
        "start": (ACCENT, ACCENT, PAPER),
        "end": (ACCENT, ACCENT, PAPER),
        "process": (SURFACE, LINE, INK),
        "decision": (WARN_SOFT, WARN, INK),
        "warning": (DANGER_SOFT, DANGER, INK),
        "note": (INFO_SOFT, INFO, INK),
    }
    fill, stroke, txt = fills.get(kind, fills["process"])
    if kind == "decision":
        # Diamond
        pts = f"{x + w / 2:.1f},{y:.1f} {x + w:.1f},{y + h / 2:.1f} " \
              f"{x + w / 2:.1f},{y + h:.1f} {x:.1f},{y + h / 2:.1f}"
        shape = (f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" '
                 f'stroke-width="1.6"/>')
        ty = y + h / 2 - (len(lines) - 1) * size * 0.64 + 4
        return shape + text_block(x + w / 2, ty, lines, size, txt)
    shape = (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
             f'rx="9" fill="{fill}" stroke="{stroke}" stroke-width="1.6"/>')
    ty = y + h / 2 - (len(lines) - 1) * size * 0.64 + 4
    return shape + text_block(x + w / 2, ty, lines, size, txt)


# ---------------------------------------------------------------------------
# Renderers
# ---------------------------------------------------------------------------

def render_flow(spec):
    nodes = spec.get("nodes") or []
    edges = spec.get("edges") or []
    if not nodes:
        raise ValueError("flow: 'nodes' is required")
    direction = spec.get("direction", "vertical")
    node_map = {n["id"]: n for n in nodes}
    levels = _levels(nodes, edges)

    if direction == "horizontal":
        levels = {k: v for k, v in levels.items()}
        groups: dict[int, list] = {}
        for n in nodes:
            groups.setdefault(levels[n["id"]], []).append(n)
        max_per_level = max(len(v) for v in groups.values())
        gap_x, gap_y = 80, 46
        sizes = {}
        for n in nodes:
            sizes[n["id"]] = _node_size(n.get("label", ""), n.get("kind", "process"))
        col_w = max(s[0] for s in sizes.values()) + gap_x
        row_h = max(s[1] for s in sizes.values()) + gap_y
        width = 60 + len(groups) * col_w
        height = 60 + max_per_level * row_h
        pos = {}
        for lvl, group in groups.items():
            for idx, n in enumerate(group):
                w, h, _ = sizes[n["id"]]
                x = 30 + lvl * col_w + (col_w - gap_x - w) / 2
                y = 30 + idx * row_h + (row_h - gap_y - h) / 2
                pos[n["id"]] = (x, y, w, h)
        body = []
        for e in edges:
            if e["from"] not in pos or e["to"] not in pos:
                continue
            x1, y1, w1, h1 = pos[e["from"]]
            x2, y2, w2, h2 = pos[e["to"]]
            if x2 > x1:
                p1, p2 = (x1 + w1, y1 + h1 / 2), (x2, y2 + h2 / 2)
            else:
                p1, p2 = (x1 + w1 / 2, y1 + h1), (x2 + w2 / 2, y2)
            body.append(_arrow(*p1, *p2, e.get("label", ""),
                               bool(e.get("dashed")), bool(e.get("accent"))))
        for n in nodes:
            x, y, w, h = pos[n["id"]]
            body.append(_node(x, y, w, h, n.get("label", ""), n.get("kind", "process")))
    else:
        groups: dict[int, list] = {}
        for n in nodes:
            groups.setdefault(levels[n["id"]], []).append(n)
        gap_x, gap_y = 46, 84
        sizes = {n["id"]: _node_size(n.get("label", ""), n.get("kind", "process"))
                 for n in nodes}
        level_h = max(s[1] for s in sizes.values()) + gap_y
        max_row_w = max(sum(sizes[n["id"]][0] for n in g) + gap_x * (len(g) - 1)
                        for g in groups.values())
        width = max(760, max_row_w + 100)
        height = 50 + len(groups) * level_h
        pos = {}
        for lvl, group in groups.items():
            total = sum(sizes[n["id"]][0] for n in group) + gap_x * (len(group) - 1)
            x = (width - total) / 2
            for n in group:
                w, h, _ = sizes[n["id"]]
                y = 30 + lvl * level_h + (level_h - gap_y - h) / 2
                pos[n["id"]] = (x, y, w, h)
                x += w + gap_x
        body = []
        for e in edges:
            if e["from"] not in pos or e["to"] not in pos:
                continue
            x1, y1, w1, h1 = pos[e["from"]]
            x2, y2, w2, h2 = pos[e["to"]]
            if abs(y2 - y1) >= abs(x2 - x1):
                p1, p2 = (x1 + w1 / 2, y1 + h1), (x2 + w2 / 2, y2)
            else:
                p1, p2 = (x1 + w1, y1 + h1 / 2), (x2, y2 + h2 / 2)
            body.append(_arrow(*p1, *p2, e.get("label", ""),
                               bool(e.get("dashed")), bool(e.get("accent"))))
        for n in nodes:
            x, y, w, h = pos[n["id"]]
            body.append(_node(x, y, w, h, n.get("label", ""), n.get("kind", "process")))

    return int(width), int(height), "\n".join(body)


def render_layers(spec):
    layers = spec.get("layers") or []
    if not layers:
        raise ValueError("layers: 'layers' is required")
    width = int(spec.get("width", 960))
    label_w = 190
    pad = 24
    chip_h = 30
    gap = 8
    y = 24
    body = []
    for idx, layer in enumerate(layers):
        items = layer.get("items") or []
        label = layer.get("label", "")
        # chip layout
        rows, row, row_w = [], [], 0
        max_w = width - label_w - 2 * pad - 18
        for item in items:
            w = min(max_w, max(90, _text_width(item, 13) + 26))
            if row and row_w + gap + w > max_w:
                rows.append(row)
                row, row_w = [], 0
            row.append((item, w))
            row_w += (gap if row_w else 0) + w
        if row:
            rows.append(row)
        band_h = max(62, len(rows) * (chip_h + gap) + gap + 18)
        body.append(f'<rect x="{pad}" y="{y}" width="{width - 2 * pad}" height="{band_h}" '
                    f'rx="12" fill="{SURFACE}" stroke="{LINE}" stroke-width="1.2"/>')
        body.append(f'<rect x="{pad}" y="{y}" width="6" height="{band_h}" rx="3" fill="{ACCENT}"/>')
        body.append(text_block(pad + 22, y + band_h / 2 + 5,
                               wrap(label, 22), 15, INK, anchor="start", weight="600"))
        cy = y + gap + 10
        for r in rows:
            cx = pad + label_w
            for item, w in r:
                body.append(f'<rect x="{cx}" y="{cy}" width="{w}" height="{chip_h}" '
                            f'rx="15" fill="{ACCENT_SOFT}" stroke="{ACCENT}" stroke-width="1"/>')
                body.append(text_block(cx + w / 2, cy + 20, [item], 13, INK))
                cx += w + gap
            cy += chip_h + gap
        y += band_h
        if idx < len(layers) - 1:
            cx = width / 2
            body.append(f'<path d="M {cx} {y + 2} L {cx} {y + 26}" stroke="{ACCENT}" '
                        f'stroke-width="1.6" marker-end="url(#arrow-accent)"/>')
            y += 34
    return width, int(y + 16), "\n".join(body)


def render_timeline(spec):
    events = spec.get("events") or []
    if not events:
        raise ValueError("timeline: 'events' is required")
    n = len(events)
    width = max(int(spec.get("width", 960)), n * 150 + 80)
    height = int(spec.get("height", 360))
    axis_y = height / 2
    x0, x1 = 60, width - 60
    step = (x1 - x0) / max(1, n - 1)
    body = [f'<line x1="{x0}" y1="{axis_y}" x2="{x1}" y2="{axis_y}" '
            f'stroke="{LINE}" stroke-width="2"/>']
    for i, ev in enumerate(events):
        x = x0 + i * step
        above = i % 2 == 0
        body.append(f'<circle cx="{x}" cy="{axis_y}" r="6" fill="{ACCENT}" '
                    f'stroke="{PAPER}" stroke-width="2"/>')
        ty = axis_y - 18 if above else axis_y + 30
        body.append(f'<line x1="{x}" y1="{axis_y}" x2="{x}" y2="{ty}" '
                    f'stroke="{LINE}" stroke-width="1"/>')
        time_lines = wrap(ev.get("time", ""), 16)
        label_lines = wrap(ev.get("label", ""), 22)
        detail_lines = wrap(ev.get("detail", ""), 26)
        anchor_y = ty - 8 if above else ty + 16
        body.append(text_block(x, anchor_y, time_lines, 12, ACCENT,
                               weight="700"))
        body.append(text_block(x, anchor_y + (18 if above else 18), label_lines, 14, INK,
                               weight="600"))
        if detail_lines:
            body.append(text_block(x, anchor_y + 18 + len(label_lines) * 18, detail_lines,
                                   12, MUTED))
    return width, height, "\n".join(body)


def _axis_ticks(vmin, vmax, count=4):
    if vmax == vmin:
        vmax = vmin + 1
    step = (vmax - vmin) / count
    return [vmin + i * step for i in range(count + 1)]


def render_bars(spec):
    data = spec.get("series") or spec.get("bars") or []
    if not data:
        raise ValueError("bars: 'series' is required")
    unit = spec.get("unit", "")
    horizontal = spec.get("orientation", "vertical") == "horizontal"
    width = int(spec.get("width", 960))
    height = int(spec.get("height", 460))
    values = [float(d.get("value", 0)) for d in data]
    vmin, vmax = min(0, min(values)), max(0, max(values))
    body = []
    if horizontal:
        left, right, top, bottom = 210, 80, 40, 50
        plot_w = width - left - right
        plot_h = height - top - bottom
        rows = len(data)
        bar_h = min(38, plot_h / max(1, rows) * 0.62)
        span = vmax - vmin or 1
        for t in _axis_ticks(vmin, vmax, 4):
            x = left + (t - vmin) / span * plot_w
            body.append(f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{top + plot_h}" '
                        f'stroke="{LINE}" stroke-width="1" stroke-dasharray="3 4"/>')
            body.append(text_block(x, top + plot_h + 20, [f"{t:g}{unit}"], 12, MUTED))
        for i, d in enumerate(data):
            v = float(d.get("value", 0))
            y = top + (i + 0.5) * plot_h / rows
            x0 = left + (0 - vmin) / span * plot_w
            x1 = left + (v - vmin) / span * plot_w
            body.append(f'<rect x="{min(x0, x1):.1f}" y="{y - bar_h / 2:.1f}" '
                        f'width="{abs(x1 - x0):.1f}" height="{bar_h:.1f}" rx="4" '
                        f'fill="{ACCENT}" opacity="0.88"/>')
            body.append(text_block(left - 12, y + 5, wrap(d.get("label", ""), 28),
                                   13, INK, anchor="end"))
            body.append(text_block(max(x0, x1) + 8, y + 5, [f"{v:g}{unit}"], 12, MUTED,
                                   anchor="start"))
    else:
        left, right, top, bottom = 70, 30, 30, 90
        plot_w = width - left - right
        plot_h = height - top - bottom
        span = vmax - vmin or 1
        for t in _axis_ticks(vmin, vmax, 4):
            y = top + plot_h - (t - vmin) / span * plot_h
            body.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left + plot_w}" y2="{y:.1f}" '
                        f'stroke="{LINE}" stroke-width="1" stroke-dasharray="3 4"/>')
            body.append(text_block(left - 10, y + 4, [f"{t:g}{unit}"], 12, MUTED,
                                   anchor="end"))
        slot = plot_w / len(data)
        bar_w = min(64, slot * 0.58)
        zero_y = top + plot_h - (0 - vmin) / span * plot_h
        for i, d in enumerate(data):
            v = float(d.get("value", 0))
            x = left + slot * (i + 0.5)
            y = top + plot_h - (v - vmin) / span * plot_h
            body.append(f'<rect x="{x - bar_w / 2:.1f}" y="{min(y, zero_y):.1f}" '
                        f'width="{bar_w:.1f}" height="{abs(zero_y - y):.1f}" rx="4" '
                        f'fill="{ACCENT}" opacity="0.88"/>')
            body.append(text_block(x, y - 8 if v >= 0 else y + 18, [f"{v:g}{unit}"],
                                   12, MUTED))
            body.append(text_block(x, top + plot_h + 20, wrap(d.get("label", ""), 18),
                                   12, INK))
        body.append(f'<line x1="{left}" y1="{zero_y:.1f}" x2="{left + plot_w}" '
                    f'y2="{zero_y:.1f}" stroke="{MUTED}" stroke-width="1.4"/>')
    return width, height, "\n".join(body)


def render_line(spec):
    series = spec.get("series") or []
    if not series:
        raise ValueError("line: 'series' is required")
    width = int(spec.get("width", 960))
    height = int(spec.get("height", 460))
    left, right, top, bottom = 70, 30, 30, 70
    plot_w, plot_h = width - left - right, height - top - bottom
    all_pts = [p for s in series for p in s.get("points", [])]
    if not all_pts:
        raise ValueError("line: series need points")
    xs = [float(p["x"]) for p in all_pts]
    ys = [float(p["y"]) for p in all_pts]
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(0, min(ys)), max(ys)
    if xmax == xmin: xmax = xmin + 1
    if ymax == ymin: ymax = ymin + 1
    colors = [ACCENT, WARN, INFO, OK, MUTED]
    body = []
    for t in _axis_ticks(ymin, ymax, 4):
        y = top + plot_h - (t - ymin) / (ymax - ymin) * plot_h
        body.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left + plot_w}" y2="{y:.1f}" '
                    f'stroke="{LINE}" stroke-width="1" stroke-dasharray="3 4"/>')
        body.append(text_block(left - 10, y + 4, [f"{t:g}"], 12, MUTED, anchor="end"))
    for i in range(5):
        xv = xmin + (xmax - xmin) * i / 4
        x = left + (xv - xmin) / (xmax - xmin) * plot_w
        body.append(text_block(x, top + plot_h + 22, [f"{xv:g}"], 12, MUTED))
    for si, s in enumerate(series):
        color = colors[si % len(colors)]
        pts = sorted(s.get("points", []), key=lambda p: float(p["x"]))
        d = " ".join(
            f'{"M" if j == 0 else "L"} {left + (float(p["x"]) - xmin) / (xmax - xmin) * plot_w:.1f} '
            f'{top + plot_h - (float(p["y"]) - ymin) / (ymax - ymin) * plot_h:.1f}'
            for j, p in enumerate(pts)
        )
        body.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2.2" '
                    f'stroke-linejoin="round"/>')
        for p in pts:
            px = left + (float(p["x"]) - xmin) / (xmax - xmin) * plot_w
            py = top + plot_h - (float(p["y"]) - ymin) / (ymax - ymin) * plot_h
            body.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4" fill="{color}" '
                        f'stroke="{PAPER}" stroke-width="1.5"/>')
        body.append(f'<rect x="{left + si * 150}" y="{top + 6}" width="12" height="3" '
                    f'fill="{color}"/>')
        body.append(text_block(left + si * 150 + 18, top + 11,
                               [s.get("label", f"Serie {si + 1}")], 12, INK,
                               anchor="start"))
    body.append(f'<line x1="{left}" y1="{top + plot_h}" x2="{left + plot_w}" '
                f'y2="{top + plot_h}" stroke="{MUTED}" stroke-width="1.4"/>')
    xl = spec.get("x_label")
    yl = spec.get("y_label")
    if xl:
        body.append(text_block(left + plot_w / 2, height - 16, [xl], 12, MUTED))
    if yl:
        body.append(f'<text x="18" y="{top + plot_h / 2}" font-size="12" '
                    f'text-anchor="middle" class="muted" '
                    f'transform="rotate(-90 18 {top + plot_h / 2})">{esc(yl)}</text>')
    return width, height, "\n".join(body)


def render_forest(spec):
    studies = spec.get("studies") or []
    if not studies:
        raise ValueError("forest: 'studies' is required")
    width = int(spec.get("width", 960))
    row_h = 38
    top, bottom = 46, 70
    height = int(spec.get("height", top + bottom + row_h * len(studies)))
    label_w = 250
    left, right = label_w + 20, 210
    plot_w = width - left - right
    null = float(spec.get("null", 1))
    scale = spec.get("scale", "log" if null == 1 else "linear")
    vals = [float(s.get("low", 0)) for s in studies] + \
           [float(s.get("high", 0)) for s in studies] + [null]
    if scale == "log":
        vals = [v for v in vals if v > 0]
        lo, hi = min(vals), max(vals)
        lo, hi = lo / 1.2, hi * 1.2
        tf = lambda v: (math.log(v) - math.log(lo)) / (math.log(hi) - math.log(lo))
    else:
        lo, hi = min(vals), max(vals)
        pad = (hi - lo) * 0.1 or 1
        lo, hi = lo - pad, hi + pad
        tf = lambda v: (v - lo) / (hi - lo)
    x_of = lambda v: left + tf(v) * plot_w
    body = []
    # grid + ticks
    ticks = spec.get("ticks")
    if not ticks:
        ticks = [lo, lo + (hi - lo) / 3, lo + 2 * (hi - lo) / 3, hi]
    for t in ticks:
        if t <= 0 and scale == "log":
            continue
        x = x_of(t)
        body.append(f'<line x1="{x:.1f}" y1="{top - 16}" x2="{x:.1f}" '
                    f'y2="{height - bottom + 8}" stroke="{LINE}" stroke-width="1" '
                    f'stroke-dasharray="3 4"/>')
        if abs(t) >= 10:
            label = f"{t:.0f}"
        elif abs(t) >= 1:
            label = f"{t:.2f}".rstrip("0").rstrip(".")
        else:
            label = f"{t:.2f}".rstrip("0").rstrip(".")
        body.append(text_block(x, height - bottom + 24, [label], 12, MUTED))
    # null line
    xn = x_of(null)
    body.append(f'<line x1="{xn:.1f}" y1="{top - 16}" x2="{xn:.1f}" '
                f'y2="{height - bottom + 8}" stroke="{MUTED}" stroke-width="1.6" '
                f'stroke-dasharray="5 4"/>')
    body.append(text_block(xn, top - 22, [spec.get("null_label", "nessun effetto")],
                           11, MUTED))
    for i, s in enumerate(studies):
        y = top + i * row_h + row_h / 2
        eff = float(s.get("effect", 0))
        low = float(s.get("low", eff))
        high = float(s.get("high", eff))
        weight = float(s.get("weight", 1))
        body.append(text_block(20, y + 4, wrap(s.get("label", ""), 34), 12, INK,
                               anchor="start"))
        body.append(f'<line x1="{x_of(low):.1f}" y1="{y}" x2="{x_of(high):.1f}" '
                    f'y2="{y}" stroke="{INK}" stroke-width="1.5"/>')
        body.append(f'<line x1="{x_of(low):.1f}" y1="{y - 5}" x2="{x_of(low):.1f}" '
                    f'y2="{y + 5}" stroke="{INK}" stroke-width="1.5"/>')
        body.append(f'<line x1="{x_of(high):.1f}" y1="{y - 5}" x2="{x_of(high):.1f}" '
                    f'y2="{y + 5}" stroke="{INK}" stroke-width="1.5"/>')
        size = min(14, 7 + 2.2 * math.sqrt(max(weight, 0.1)))
        body.append(f'<rect x="{x_of(eff) - size / 2:.1f}" y="{y - size / 2:.1f}" '
                    f'width="{size:.1f}" height="{size:.1f}" fill="{ACCENT}" '
                    f'stroke="{PAPER}" stroke-width="1"/>')
        body.append(text_block(width - 16, y + 4,
                               [f"{eff:g} ({low:g}-{high:g})"], 12, MUTED,
                               anchor="end"))
    summary = spec.get("summary")
    if summary:
        y = height - bottom + 44
        eff, low, high = (float(summary.get(k, null)) for k in ("effect", "low", "high"))
        x1, x2, xm = x_of(low), x_of(high), x_of(eff)
        pts = f"{x1:.1f},{y} {xm:.1f},{y - 10} {x2:.1f},{y} {xm:.1f},{y + 10}"
        body.append(f'<polygon points="{pts}" fill="{ACCENT}" opacity="0.85"/>')
        body.append(text_block(20, y + 4, [summary.get("label", "Totale")], 12, INK,
                               anchor="start", weight="700"))
    body.append(f'<line x1="{left}" y1="{height - bottom + 8}" x2="{width - right}" '
                f'y2="{height - bottom + 8}" stroke="{MUTED}" stroke-width="1.2"/>')
    xl = spec.get("x_label")
    if xl:
        body.append(text_block((left + width - right) / 2, height - 8, [xl], 12, MUTED))
    return width, height, "\n".join(body)


RENDERERS = {
    "flow": render_flow,
    "layers": render_layers,
    "timeline": render_timeline,
    "bars": render_bars,
    "line": render_line,
    "forest": render_forest,
}


def render(spec: dict) -> str:
    typ = spec.get("type")
    if typ not in RENDERERS:
        raise ValueError(f"unknown figure type {typ!r}; choose from {sorted(RENDERERS)}")
    width, height, body = RENDERERS[typ](spec)
    title = spec.get("title", "")
    desc = spec.get("desc", "")
    return svg_doc(width, height, body, title, desc)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Render a medical figure spec to SVG.")
    ap.add_argument("spec", help="YAML spec file")
    ap.add_argument("-o", "--output", help="output SVG path")
    ap.add_argument("--stdout", action="store_true", help="print SVG to stdout")
    args = ap.parse_args(argv)
    if yaml is None:
        ap.error("PyYAML is required: python3 -m pip install --user pyyaml")
    spec = yaml.safe_load(Path(args.spec).read_text(encoding="utf-8"))
    if not isinstance(spec, dict):
        ap.error("spec must be a YAML mapping")
    svg = render(spec)
    if args.stdout or not args.output:
        sys.stdout.write(svg)
    else:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(svg, encoding="utf-8")
        print(f"wrote {out} ({len(svg)} bytes)")


if __name__ == "__main__":
    main()
