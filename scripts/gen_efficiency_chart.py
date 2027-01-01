#!/usr/bin/env python3
"""Generate samples/token_efficiency_chart.svg from codec/reports/version_efficiency.json.

Standard library only (no third-party packages).

    python scripts/gen_efficiency_chart.py
    python scripts/gen_efficiency_chart.py --data codec/reports/version_efficiency.json --out samples/token_efficiency_chart.svg

Every number drawn on the chart comes from the JSON file: add a version to
"versions" and its measured results under each suite, rerun, and the chart
extends to the right on its own. Missing measurements stay null and are skipped.
"""
from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA = ROOT / "codec" / "reports" / "version_efficiency.json"
DEFAULT_OUT = ROOT / "samples" / "token_efficiency_chart.svg"

SANS = ("Arial, 'Liberation Sans', 'Helvetica Neue', 'Apple SD Gothic Neo', "
        "'Malgun Gothic', 'Noto Sans CJK KR', sans-serif")
MONO = ("'JetBrains Mono', 'Noto Sans Mono CJK KR', 'D2Coding', 'SF Mono', Menlo, "
        "Consolas, 'Liberation Mono', monospace")

# Helvetica / Arial advance widths (per 1000 em) for the glyphs used in labels.
_W = {
    " ": 278, "!": 278, '"': 355, "#": 556, "$": 556, "%": 889, "&": 667, "'": 191,
    "(": 333, ")": 333, "*": 389, "+": 584, ",": 278, "-": 333, ".": 278, "/": 278,
    "0": 556, "1": 556, "2": 556, "3": 556, "4": 556, "5": 556, "6": 556, "7": 556,
    "8": 556, "9": 556, ":": 278, ";": 278, "<": 584, "=": 584, ">": 584, "?": 556,
    "@": 1015, "A": 667, "B": 667, "C": 722, "D": 722, "E": 667, "F": 611, "G": 778,
    "H": 722, "I": 278, "J": 500, "K": 667, "L": 556, "M": 833, "N": 722, "O": 778,
    "P": 667, "Q": 778, "R": 722, "S": 667, "T": 611, "U": 722, "V": 667, "W": 944,
    "X": 667, "Y": 667, "Z": 611, "[": 278, "\\": 278, "]": 278, "^": 469, "_": 556,
    "`": 333, "a": 556, "b": 556, "c": 500, "d": 556, "e": 556, "f": 278, "g": 556,
    "h": 556, "i": 222, "j": 222, "k": 500, "l": 222, "m": 833, "n": 556, "o": 556,
    "p": 556, "q": 556, "r": 333, "s": 500, "t": 278, "u": 556, "v": 500, "w": 722,
    "x": 500, "y": 500, "z": 500, "{": 334, "|": 260, "}": 334, "~": 584,
    "−": 584, "–": 556, "—": 1000, "·": 278, "→": 1000, "↓": 556, "▼": 556, "✓": 667,
}

SUITE_COLORS = ["#4f46e5", "#d97706", "#059669", "#0284c7", "#e11d48"]
SUITE_TEXT = ["#3730a3", "#b45309", "#047857", "#0369a1", "#be123c"]
BAR_GRADIENTS = [("#94a3b8", "#64748b"), ("#818cf8", "#4f46e5"), ("#34d399", "#059669"),
                 ("#38bdf8", "#0284c7"), ("#fbbf24", "#d97706"), ("#fb7185", "#e11d48")]

LABEL_FS = 11.5
EMPH_FS = 12.5


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def text_width(s: str, fs: float, bold: bool = False) -> float:
    w = 0.0
    for ch in s:
        if ch in _W:
            w += _W[ch]
        elif ord(ch) >= 0x1100:
            w += 1000.0
        else:
            w += 556.0
    w = w / 1000.0 * fs
    return w * 1.04 if bold else w


def fmt_pct(v: float) -> str:
    if abs(v) < 0.05:
        return "0.0%"
    return f"{'−' if v < 0 else '+'}{abs(v):.1f}%"


def fmt_delta(v: float) -> str:
    if abs(v) < 0.05:
        return "0.0%"
    return f"{'−' if v < 0 else '+'}{abs(v):.1f}%"


def pct_overhead(tokens, korean):
    if tokens is None or korean in (None, 0):
        return None
    return round((tokens - korean) / korean * 100.0, 1)


def f1(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".") if abs(v - round(v)) > 1e-9 else str(int(round(v)))


# ----------------------------------------------------------------------------
# Collision-aware label placement
# ----------------------------------------------------------------------------
def _box(anchor: str, tx: float, ty: float, w: float, fs: float):
    if anchor == "start":
        x0 = tx
    elif anchor == "middle":
        x0 = tx - w / 2.0
    else:
        x0 = tx - w
    return (x0, ty - fs * 0.95, x0 + w, ty + 2.5)


def _overlaps(a, b, pad=1.0) -> bool:
    return not (a[2] + pad <= b[0] or b[2] + pad <= a[0] or a[3] + pad <= b[1] or b[3] + pad <= a[1])


def _inside(box, bounds) -> bool:
    return box[0] >= bounds[0] and box[1] >= bounds[1] and box[2] <= bounds[2] and box[3] <= bounds[3]


def place_label(text, fs, px, py, r, obstacles, bounds):
    """Return (anchor, tx, ty, box) for the first candidate that collides with nothing."""
    w = text_width(text, fs, bold=True) + 1.0
    dx = r + 7.0
    cands = [
        ("start", px + dx, py + 4.0),
        ("start", px + dx, py - 8.0),
        ("start", px + dx, py + 16.0),
        ("middle", px, py - r - 4.0),
        ("middle", px, py + r + 13.0),
        ("end", px - dx, py + 4.0),
        ("end", px - dx, py - 8.0),
        ("end", px - dx, py + 16.0),
    ]
    best = None
    best_cost = None
    for i, (anchor, tx, ty) in enumerate(cands):
        box = _box(anchor, tx, ty, w, fs)
        if not _inside(box, bounds):
            continue
        cost = 0.0
        for ob in obstacles:
            if _overlaps(box, ob):
                ox = max(0.0, min(box[2], ob[2]) - max(box[0], ob[0]))
                oy = max(0.0, min(box[3], ob[3]) - max(box[1], ob[1]))
                cost += ox * oy + 50.0
        if cost == 0.0:
            return anchor, tx, ty, box
        if best_cost is None or cost < best_cost:
            best, best_cost = (anchor, tx, ty, box), cost
    return best if best is not None else ("start", px + dx, py + 4.0, _box("start", px + dx, py + 4.0, w, fs))


# ----------------------------------------------------------------------------
# SVG building blocks
# ----------------------------------------------------------------------------
class Svg:
    def __init__(self):
        self.parts: list[str] = []

    def add(self, s: str):
        self.parts.append(s)

    def text(self, x, y, s, fs, fill="#0f172a", weight=None, anchor=None, family=SANS,
             opacity=None, ls=None, indent="  "):
        attrs = [f'x="{f1(x)}"', f'y="{f1(y)}"', f'font-size="{f1(fs)}"']
        if weight:
            attrs.append(f'font-weight="{weight}"')
        if anchor and anchor != "start":
            attrs.append(f'text-anchor="{anchor}"')
        attrs.append(f'fill="{fill}"')
        if opacity is not None:
            attrs.append(f'fill-opacity="{opacity}"')
        if ls is not None:
            attrs.append(f'letter-spacing="{ls}"')
        attrs.append(f'font-family="{family}"')
        self.add(f'{indent}<text {" ".join(attrs)}>{esc(s)}</text>')


def top_round_rect(x, y, w, h, r, bottom_round=False):
    r = min(r, w / 2.0, h / 2.0 if bottom_round else h)
    if h <= 0:
        return ""
    if bottom_round:
        return (f"M {f1(x)},{f1(y + r)} Q {f1(x)},{f1(y)} {f1(x + r)},{f1(y)} "
                f"L {f1(x + w - r)},{f1(y)} Q {f1(x + w)},{f1(y)} {f1(x + w)},{f1(y + r)} "
                f"L {f1(x + w)},{f1(y + h - r)} Q {f1(x + w)},{f1(y + h)} {f1(x + w - r)},{f1(y + h)} "
                f"L {f1(x + r)},{f1(y + h)} Q {f1(x)},{f1(y + h)} {f1(x)},{f1(y + h - r)} Z")
    return (f"M {f1(x)},{f1(y + h)} L {f1(x)},{f1(y + r)} Q {f1(x)},{f1(y)} {f1(x + r)},{f1(y)} "
            f"L {f1(x + w - r)},{f1(y)} Q {f1(x + w)},{f1(y)} {f1(x + w)},{f1(y + r)} "
            f"L {f1(x + w)},{f1(y + h)} Z")


def marker_shape(shape: str, cx: float, cy: float, r: float, fill: str, stroke: str, sw: float) -> str:
    if shape == "circle":
        return f'<circle cx="{f1(cx)}" cy="{f1(cy)}" r="{f1(r)}" fill="{fill}" stroke="{stroke}" stroke-width="{f1(sw)}" />'
    if shape == "square":
        return (f'<rect x="{f1(cx - r)}" y="{f1(cy - r)}" width="{f1(2 * r)}" height="{f1(2 * r)}" rx="1.5" '
                f'fill="{fill}" stroke="{stroke}" stroke-width="{f1(sw)}" />')
    return (f'<path d="M {f1(cx)},{f1(cy - r)} L {f1(cx + r)},{f1(cy)} L {f1(cx)},{f1(cy + r)} '
            f'L {f1(cx - r)},{f1(cy)} Z" fill="{fill}" stroke="{stroke}" stroke-width="{f1(sw)}" />')


# ----------------------------------------------------------------------------
# Build
# ----------------------------------------------------------------------------
def build_svg(data: dict) -> str:
    versions = data["versions"]
    tokenizers = {t["id"]: t for t in data["tokenizers"]}
    suites = {s["id"]: s for s in data["suites"]}
    suite_index = {s["id"]: i for i, s in enumerate(data["suites"])}

    series_cfg = (data.get("chart") or {}).get("series")
    if not series_cfg:
        series_cfg = [{"suite": s["id"], "tokenizer": t["id"]} for s in data["suites"] for t in data["tokenizers"]]

    n_ver = len(versions)
    ver_index = {v["id"]: i for i, v in enumerate(versions)}

    # ---------------- canvas geometry ----------------
    slots = n_ver + 1                # always keep one slot open for the next version
    W = 1200 + max(0, slots - 4) * 150
    M = 28
    RIGHT_W = 444
    GAP = 20
    LEFT_X = M
    RIGHT_X = W - M - RIGHT_W
    LEFT_W = RIGHT_X - GAP - LEFT_X
    PANEL_Y = 94

    lp_r = LEFT_X + LEFT_W
    rp_r = RIGHT_X + RIGHT_W

    # left plot
    px0, px1 = LEFT_X + 62, lp_r - 26
    py0, py1 = 200, 478
    YMIN, YMAX = -14.0, 28.0
    slot_w = (px1 - px0) / slots
    vx = [px0 + (i + 0.5) * slot_w for i in range(n_ver)]

    def y_of(v):
        return py0 + (YMAX - v) / (YMAX - YMIN) * (py1 - py0)

    # ---------------- series ----------------
    points = []
    lines = []
    for si, cfg in enumerate(series_cfg):
        sid, tid = cfg["suite"], cfg["tokenizer"]
        suite = suites[sid]
        tok = tokenizers[tid]
        key = tok["key"]
        ko = suite["korean"].get(key)
        color_idx = suite_index[sid] % len(SUITE_COLORS)
        color = SUITE_COLORS[color_idx]
        bpe = tid == "bpe_cl100k"
        s_points = []
        for v in versions:
            res = suite["results"].get(v["id"])
            if not res:
                continue
            val = res.get(key)
            if val is None:
                continue
            p = pct_overhead(val, ko)
            if p is None:
                continue
            pt = {
                "x": vx[ver_index[v["id"]]], "y": y_of(p), "pct": p,
                "value": val, "ko": ko, "suite": sid, "suite_idx": color_idx,
                "tok": tid, "bpe": bpe, "ver": v["id"], "color": color,
                "tcolor": SUITE_TEXT[color_idx],
            }
            s_points.append(pt)
            points.append(pt)
        if len(s_points) >= 2:
            lines.append((s_points, color, bpe))

    # ---------------- marker styles ----------------
    def style_for(pt):
        shape = ["circle", "square", "diamond"][pt["suite_idx"] % 3]
        bpe = pt["bpe"]
        if shape == "diamond":
            r = 7.0 if bpe else 5.5
        else:
            r = 5.0 if bpe else 4.0
        emphasized = bpe and pt["suite_idx"] >= 1
        halo = (13.5 if shape == "diamond" else 11.0) if emphasized else 0.0
        return shape, r, emphasized, halo

    for pt in points:
        shape, r, emph, halo = style_for(pt)
        pt.update(shape=shape, r=r, emph=emph, halo=halo)

    # ---------------- left panel manual texts / obstacles ----------------
    L_TITLE_Y = 128
    L_SUB_Y = 149
    L_DIVIDER_Y = 536
    legend_rows = []
    _tmp_x = LEFT_X + 30
    _row = []
    for cfg in series_cfg:
        sid, tid = cfg["suite"], cfg["tokenizer"]
        label = f"{suites[sid]['short']} · {tokenizers[tid]['short']}"
        sw = 28 + 8 + text_width(label, 12.0)
        if _row and _tmp_x + sw > lp_r - 24:
            legend_rows.append(_row)
            _row, _tmp_x = [], LEFT_X + 30
        _row.append((_tmp_x, label, suites[sid], tokenizers[tid], tid == "bpe_cl100k",
                     SUITE_COLORS[suite_index[sid] % len(SUITE_COLORS)]))
        _tmp_x += sw + 22
    if _row:
        legend_rows.append(_row)
    LEGEND_Y0 = L_DIVIDER_Y + 24
    panel_bottom = max(612, LEGEND_Y0 + (len(legend_rows) - 1) * 26 + 26)
    H = panel_bottom + 88

    # ghost slot (next version placeholder)
    ghost = None
    if slots > n_ver:
        gx0 = px0 + n_ver * slot_w + 10
        gx1 = px1 - 6
        gy0, gy1 = py0 + 10, py1 - 10
        ghost = (gx0, gy0, gx1, gy1)

    obstacles = [(px0, y_of(0) - 3.0, px1, y_of(0) + 3.0)]  # 0% baseline
    # marker boxes
    for pt in points:
        rr = max(pt["r"] + 3.5, pt["halo"] + 2.0)
        obstacles.append((pt["x"] - rr, pt["y"] - rr, pt["x"] + rr, pt["y"] + rr))
    # line samples
    for sp, color, bpe in lines:
        for a, b in zip(sp, sp[1:]):
            dx, dy = b["x"] - a["x"], b["y"] - a["y"]
            dist = max((dx * dx + dy * dy) ** 0.5, 1e-6)
            n = max(1, int(dist / 6))
            for k in range(n + 1):
                sx = a["x"] + dx * k / n
                sy = a["y"] + dy * k / n
                obstacles.append((sx - 3.0, sy - 3.0, sx + 3.0, sy + 3.0))
    # manual labels
    base_label = "Korean baseline · 0%"
    base_x, base_y = px0 + 10, y_of(0) - 8
    obstacles.append(_box("start", base_x, base_y, text_width(base_label, 10.5, bold=True) + 1, 10.5))
    zone_label = "▼ below 0% = shorter than Korean"
    zone_x, zone_y = px0 + 10, py1 - 10
    obstacles.append(_box("start", zone_x, zone_y, text_width(zone_label, 10.5, bold=True) + 1, 10.5))
    if ghost:
        gcx = (ghost[0] + ghost[2]) / 2.0
        gcy = (ghost[1] + ghost[3]) / 2.0
        for s, fs, dy in (("next version", 12.0, -6), ("one JSON entry each", 9.5, 12)):
            w = text_width(s, fs, bold=(fs > 10))
            obstacles.append(_box("middle", gcx, gcy + dy, w + 1, fs))

    bounds = (px0 + 4, py0 - 18, lp_r - 10, L_DIVIDER_Y - 12)

    # label placement: left to right, top to bottom
    labels = []
    order = sorted(points, key=lambda p: (round(p["x"], 1), p["y"]))
    for pt in order:
        fs = EMPH_FS if pt["emph"] else LABEL_FS
        text = fmt_delta(pt["pct"])
        r_eff = max(pt["r"], pt["halo"])
        anchor, tx, ty, box = place_label(text, fs, pt["x"], pt["y"], r_eff, obstacles, bounds)
        obstacles.append(box)
        labels.append((anchor, tx, ty, text, fs, pt["tcolor"], pt["emph"]))

    # ---------------- right panel numbers ----------------
    bars = []
    for v in versions:
        dec = 0
        tot = 0
        for s in data["suites"]:
            res = s["results"].get(v["id"])
            if res and res.get("auto_decomposed") is not None:
                dec += res["auto_decomposed"]
                tot += s["n_sentences"]
        rate = (dec / tot * 100.0) if tot else 0.0
        bars.append({"v": v, "dec": dec, "tot": tot, "rate": rate})

    latest = bars[-1] if bars else None

    # ================= SVG =================
    svg = Svg()
    title = "Tokyeol token efficiency by codec version — token overhead vs. Korean baseline and unseen-sentence auto-decomposition"
    desc = ("Two panels. Left: token overhead versus the Korean source (0% line) by codec version, "
            "for the 3R 14-sentence set with approx_tokens and tiktoken cl100k_base, U1–U6 with cl100k_base "
            "and the 5R set with cl100k_base; lower is better and points below 0% are shorter than Korean. "
            "Right: share of unseen sentences automatically decomposed instead of whole-sentence fallback, "
            "0% at v0.2 to 100% at v0.3.5.")
    svg.add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'role="img" aria-labelledby="effTitle effDesc">')
    svg.add(f'  <title id="effTitle">{esc(title)}</title>')
    svg.add(f'  <desc id="effDesc">{esc(desc)}</desc>')
    svg.add('  <defs>')
    svg.add('    <linearGradient id="effBg" x1="0%" y1="0%" x2="0%" y2="100%">')
    svg.add('      <stop offset="0%" stop-color="#ffffff" />')
    svg.add('      <stop offset="100%" stop-color="#eef2f7" />')
    svg.add('    </linearGradient>')
    n_grad = max(len(versions), len(BAR_GRADIENTS))
    for i in range(min(n_grad, len(BAR_GRADIENTS))):
        c_top, c_bot = BAR_GRADIENTS[i % len(BAR_GRADIENTS)]
        svg.add(f'    <linearGradient id="effBar{i}" x1="0%" y1="0%" x2="0%" y2="100%">')
        svg.add(f'      <stop offset="0%" stop-color="{c_top}" />')
        svg.add(f'      <stop offset="100%" stop-color="{c_bot}" />')
        svg.add('    </linearGradient>')
    svg.add('  </defs>')
    svg.add(f'  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="22" fill="url(#effBg)" stroke="#cbd5e1" stroke-width="1.5" />')

    # header
    svg.text(36, 46, data.get("title", "Tokyeol token efficiency by codec version"), 24, "#0f172a", 700)
    svg.text(36, 70, "How many extra tokens Tokyeol costs compared with the Korean source — lower is better; below the 0% line it spends fewer tokens than Korean.",
             13, "#475569")

    # ---------------- left panel ----------------
    svg.add(f'  <rect x="{LEFT_X}" y="{PANEL_Y}" width="{LEFT_W}" height="{panel_bottom - PANEL_Y}" rx="16" fill="#ffffff" fill-opacity="0.92" stroke="#e2e8f0" stroke-width="1.2" />')
    svg.text(LEFT_X + 24, L_TITLE_Y, "Token overhead vs. Korean baseline", 17, "#0f172a", 700)
    svg.text(LEFT_X + 24, L_SUB_Y, "Extra tokens vs. Korean source (%). 0% = same as Korean; below 0% = shorter.", 11.5, "#64748b")

    # ghost future slot (under everything so tints and the 0% line run through it)
    gcx = gcy = 0.0
    if ghost:
        gx0, gy0, gx1, gy1 = ghost
        svg.add(f'  <rect x="{f1(gx0)}" y="{f1(gy0)}" width="{f1(gx1 - gx0)}" height="{f1(gy1 - gy0)}" rx="12" fill="#f8fafc" fill-opacity="0.8" stroke="#cbd5e1" stroke-width="1.3" stroke-dasharray="5 5" />')
        gcx = (gx0 + gx1) / 2.0
        gcy = (gy0 + gy1) / 2.0

    # green zone below zero
    svg.add(f'  <rect x="{f1(px0)}" y="{f1(y_of(0))}" width="{f1(px1 - px0)}" height="{f1(py1 - y_of(0))}" fill="#10b981" fill-opacity="0.08" />')

    # grid + y ticks
    ticks = [-10, 0, 10, 20]
    for t in ticks:
        ty = y_of(t)
        if t != 0:
            svg.add(f'  <line x1="{f1(px0)}" y1="{f1(ty)}" x2="{f1(px1)}" y2="{f1(ty)}" stroke="#e2e8f0" stroke-width="1" />')
            svg.text(px0 - 12, ty + 4, fmt_delta(t).replace(".0", ""), 11, "#64748b", anchor="end")
        else:
            svg.add(f'  <line x1="{f1(px0)}" y1="{f1(ty)}" x2="{f1(px1)}" y2="{f1(ty)}" stroke="#475569" stroke-width="1.6" stroke-dasharray="7 5" />')
            svg.text(px0 - 12, ty + 4, "0%", 11.5, "#0f172a", 700, anchor="end")

    # vertical version guides
    for i, v in enumerate(versions):
        x = vx[i]
        svg.add(f'  <line x1="{f1(x)}" y1="{f1(py0)}" x2="{f1(x)}" y2="{f1(py1)}" stroke="#e2e8f0" stroke-width="1" stroke-dasharray="3 5" />')

    # ghost texts on top of the grid
    if ghost:
        svg.text(gcx, gcy - 6, "next version", 12, "#94a3b8", 700, anchor="middle")
        svg.text(gcx, gcy + 12, "one JSON entry each", 9.5, "#94a3b8", anchor="middle")

    # baseline caption
    svg.text(base_x, base_y, base_label, 10.5, "#334155", 700)
    svg.text(zone_x, zone_y, zone_label, 10.5, "#047857", 700)

    # series lines
    for sp, color, bpe in lines:
        pts_attr = " ".join(f"{f1(p['x'])},{f1(p['y'])}" for p in sp)
        if bpe:
            svg.add(f'  <polyline points="{pts_attr}" fill="none" stroke="{color}" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" />')
        else:
            svg.add(f'  <polyline points="{pts_attr}" fill="none" stroke="{color}" stroke-width="2.2" stroke-dasharray="7 5" stroke-opacity="0.8" stroke-linecap="round" stroke-linejoin="round" />')

    # halos, then markers
    for pt in points:
        if pt["halo"]:
            svg.add(f'  <circle cx="{f1(pt["x"])}" cy="{f1(pt["y"])}" r="{f1(pt["halo"])}" fill="{pt["color"]}" fill-opacity="0.14" />')
    for pt in points:
        if pt["bpe"]:
            el = marker_shape(pt["shape"], pt["x"], pt["y"], pt["r"], pt["color"], "#ffffff", 1.6)
        else:
            el = marker_shape(pt["shape"], pt["x"], pt["y"], pt["r"], "#ffffff", pt["color"], 2.0)
        svg.add("  " + el)

    # labels
    for anchor, tx, ty, text, fs, tcolor, emph in labels:
        svg.text(tx, ty, text, fs, tcolor, 700 if (emph or fs >= LABEL_FS) else None, anchor=anchor)

    # x labels (versions)
    for i, v in enumerate(versions):
        svg.text(vx[i], py1 + 24, v["label"], 13, "#0f172a", 700, anchor="middle")
        if v.get("note"):
            svg.text(vx[i], py1 + 40, v["note"], 10, "#64748b", anchor="middle")

    # legend
    svg.add(f'  <line x1="{LEFT_X + 24}" y1="{L_DIVIDER_Y}" x2="{lp_r - 24}" y2="{L_DIVIDER_Y}" stroke="#e2e8f0" stroke-width="1" />')
    for r_i, row in enumerate(legend_rows):
        ly = LEGEND_Y0 + r_i * 26
        for (lx, label, suite, tok, bpe, color) in row:
            mid_x = lx + 14
            if bpe:
                svg.add(f'  <line x1="{f1(lx)}" y1="{f1(ly - 4)}" x2="{f1(lx + 28)}" y2="{f1(ly - 4)}" stroke="{color}" stroke-width="2.8" stroke-linecap="round" />')
                el = marker_shape(["circle", "square", "diamond"][suite_index[suite["id"]] % 3], mid_x, ly - 4, 4.5, color, "#ffffff", 1.3)
            else:
                svg.add(f'  <line x1="{f1(lx)}" y1="{f1(ly - 4)}" x2="{f1(lx + 28)}" y2="{f1(ly - 4)}" stroke="{color}" stroke-width="2.2" stroke-dasharray="7 5" stroke-opacity="0.8" stroke-linecap="round" />')
                el = marker_shape(["circle", "square", "diamond"][suite_index[suite["id"]] % 3], mid_x, ly - 4, 4.0, "#ffffff", color, 2.0)
            svg.add("  " + el)
            svg.text(lx + 36, ly, label, 12, "#334155")

    # ---------------- right panel ----------------
    svg.add(f'  <rect x="{RIGHT_X}" y="{PANEL_Y}" width="{RIGHT_W}" height="{panel_bottom - PANEL_Y}" rx="16" fill="#ffffff" fill-opacity="0.92" stroke="#e2e8f0" stroke-width="1.2" />')
    svg.text(RIGHT_X + 24, L_TITLE_Y, "Unseen sentence auto-decomposition", 17, "#0f172a", 700)
    svg.text(RIGHT_X + 24, L_SUB_Y, "Share of unseen sentences parsed structurally, not whole-sentence fallback (%)", 11.5, "#64748b")

    rx0, rx1 = RIGHT_X + 54, rp_r - 26
    ry0, ry1 = 232, 482
    rh = ry1 - ry0

    def yr(rate):
        return ry1 - rate / 100.0 * rh

    for t in (0, 25, 50, 75, 100):
        ty = yr(t)
        if t == 0:
            svg.add(f'  <line x1="{f1(rx0)}" y1="{f1(ty)}" x2="{f1(rx1)}" y2="{f1(ty)}" stroke="#cbd5e1" stroke-width="1.3" />')
        else:
            svg.add(f'  <line x1="{f1(rx0)}" y1="{f1(ty)}" x2="{f1(rx1)}" y2="{f1(ty)}" stroke="#e2e8f0" stroke-width="1" />')
        svg.text(rx0 - 10, ty + 4, f"{t}%", 11, "#64748b", anchor="end")

    n_bars = len(bars)
    b_slot = (rx1 - rx0) / max(n_bars, 1)
    bar_w = min(76.0, b_slot * 0.56)
    big_fs = 22.0 if bar_w >= 64 else max(13.0, bar_w * 0.34)
    small_fs = 11.5 if bar_w >= 64 else max(9.5, bar_w * 0.2)
    for i, b in enumerate(bars):
        cx = rx0 + (i + 0.5) * b_slot
        bx = cx - bar_w / 2.0
        svg.add(f'  <path d="{top_round_rect(bx, ry0, bar_w, rh, 10)}" fill="#f1f5f9" />')
        h = b["rate"] / 100.0 * rh
        gi = i % len(BAR_GRADIENTS)
        if h >= 1.0:
            svg.add(f'  <path d="{top_round_rect(bx, ry1 - h, bar_w, h, 10)}" fill="url(#effBar{gi})" />')
            if h >= 80.0:
                big_y = ry1 - h + 14 + big_fs
                small_y = big_y + 18
                svg.text(cx, big_y, f"{b['rate']:.0f}%", big_fs, "#ffffff", 700, anchor="middle")
                svg.text(cx, small_y, f"{b['dec']}/{b['tot']}", small_fs, "#ffffff", 600, anchor="middle", opacity=0.95)
            else:
                big_y = ry1 - h - 26
                small_y = ry1 - h - 8
                svg.text(cx, big_y, f"{b['rate']:.0f}%", big_fs, "#475569", 700, anchor="middle")
                svg.text(cx, small_y, f"{b['dec']}/{b['tot']}", small_fs, "#64748b", anchor="middle")
        else:
            svg.text(cx, ry1 - 26, "0%", big_fs, "#64748b", 700, anchor="middle")
            svg.text(cx, ry1 - 8, f"{b['dec']}/{b['tot']}", small_fs, "#64748b", anchor="middle")
        v = b["v"]
        svg.text(cx, ry1 + 26, v["label"], 13, "#0f172a", 700, anchor="middle")
        if v.get("note"):
            svg.text(cx, ry1 + 42, v["note"], 10, "#64748b", anchor="middle")

    # right-panel caption
    svg.text(RIGHT_X + 24, ry1 + 78, "Each bar aggregates the unseen suites measured for that version:", 10.5, "#64748b")
    svg.text(RIGHT_X + 24, ry1 + 94, "label = sentences decomposed / sentences tested.", 10.5, "#64748b")

    # ---------------- footer ----------------
    fy = panel_bottom + 20
    svg.add(f'  <line x1="{LEFT_X}" y1="{fy}" x2="{W - M}" y2="{fy}" stroke="#e2e8f0" stroke-width="1" />')
    svg.add(f'  <text x="36" y="{fy + 26}" font-size="11.5" fill="#64748b" font-family="{SANS}">'
            f'Korean baseline = 0% · Measured with approx_tokens &amp; tiktoken cl100k_base · Regenerate: '
            f'<tspan font-family="{MONO}" fill="#334155">python scripts/gen_efficiency_chart.py</tspan></text>')
    svg.add(f'  <text x="36" y="{fy + 46}" font-size="10.5" fill="#94a3b8" font-family="{SANS}">'
            f'v0.1 predates the conversational unseen benchmark · v0.2 cl100k_base not measured (skipped, never estimated) · '
            f'Data: codec/reports/version_efficiency.json</text>')
    svg.add('</svg>')
    return "\n".join(svg.parts) + "\n"


def main():
    ap = argparse.ArgumentParser(description="Generate the Tokyeol version token-efficiency SVG chart.")
    ap.add_argument("--data", default=str(DEFAULT_DATA), help="path to version_efficiency.json")
    ap.add_argument("--out", default=str(DEFAULT_OUT), help="output SVG path")
    args = ap.parse_args()

    data = json.loads(Path(args.data).read_text(encoding="utf-8"))

    # validate references so a bad edit fails loudly
    ver_ids = [v["id"] for v in data["versions"]]
    tok_ids = [t["id"] for t in data["tokenizers"]]
    suite_ids = [s["id"] for s in data["suites"]]
    for cfg in (data.get("chart") or {}).get("series", []):
        if cfg["suite"] not in suite_ids:
            raise SystemExit(f"chart.series references unknown suite: {cfg['suite']}")
        if cfg["tokenizer"] not in tok_ids:
            raise SystemExit(f"chart.series references unknown tokenizer: {cfg['tokenizer']}")
    for s in data["suites"]:
        for vid in s["results"]:
            if vid not in ver_ids:
                raise SystemExit(f"suite {s['id']} has results for unknown version: {vid}")

    svg = build_svg(data)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(svg, encoding="utf-8")
    print(f"wrote {out} ({len(svg.encode('utf-8'))} bytes, {len(data['versions'])} versions)")


if __name__ == "__main__":
    main()
