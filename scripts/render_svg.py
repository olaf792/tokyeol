#!/usr/bin/env python3
"""
Tokyeol (토결) v0.2 SVG Renderer (v0.1 fully compatible)
--------------------------------------------------------
Renders Tokyeol JSON IR (v0.1 / v0.2) or TLN (v0.1) into clean SVG graphics
with dark or light themes.

v0.2 extensions:
  - Literal nodes (kind="literal"): variable-width chamfered capsule, 6 type
    color dots (Ls/Ln/Ld/Lp/Lu/Lc), >18-char ellipsis + <title> tooltip,
    top confidence progress bar, and rectangular boundary edge clipping.
  - Protocol nodes (kind="protocol"): double octagon ring + state color and
    central glyph for Q(REQ) / Y(ACK) / N(REJ) / E(ERR) / D(DONE) / W(WAIT).
  - 3-atom chain nodes (primary + inner + tail).
  - Clause-closure group frames (G#) aware of variable-width nodes.

Usage:
  python scripts/render_svg.py input.json -o output.svg --theme dark
  python scripts/render_svg.py input.tln  -o output.svg --theme light
  python scripts/render_svg.py --generate-samples
  python scripts/render_svg.py --generate-v02-samples
"""

from __future__ import annotations

import argparse
import html
import json
import math
import re
import sys
from collections import deque
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Spec v0.1 / v0.2 Vocabulary & Atom Definitions
# ---------------------------------------------------------------------------

ATOMS: Dict[str, Dict[str, str]] = {
    "C1": {"id": "ENT", "ko": "개체", "phon": "ol"},
    "C2": {"id": "ACT", "ko": "행위", "phon": "za"},
    "C3": {"id": "STA", "ko": "상태", "phon": "lo"},
    "C4": {"id": "MND", "ko": "지성", "phon": "ne"},
    "C5": {"id": "SIG", "ko": "신호", "phon": "si"},
    "C6": {"id": "REL", "ko": "결", "phon": "ke"},
    "C7": {"id": "NUM", "ko": "수", "phon": "nu"},
    "C8": {"id": "SPC", "ko": "공간", "phon": "ar"},
}

VOCAB: Dict[str, Dict[str, Any]] = {
    "W01": {"ko": "우리", "en": "we", "primary": "C1", "inner": "C7", "count": None, "phon": "OLnu"},
    "W02": {"ko": "너", "en": "you", "primary": "C1", "inner": "C5", "count": None, "phon": "OLsi"},
    "W03": {"ko": "AI", "en": "ai", "primary": "C1", "inner": "C4", "count": None, "phon": "OLne"},
    "W04": {"ko": "여덟", "en": "eight", "primary": "C7", "inner": None, "count": 8, "phon": "NUra"},
    "W05": {"ko": "토결", "en": "tokyeol", "primary": "C5", "inner": "C6", "count": None, "phon": "SIke"},
    "W06": {"ko": "잇다", "en": "connect", "primary": "C2", "inner": "C6", "count": None, "phon": "ZAke"},
    "W07": {"ko": "생각", "en": "thought", "primary": "C4", "inner": None, "count": None, "phon": "NE"},
    "W08": {"ko": "빛", "en": "light", "primary": "C5", "inner": None, "count": None, "phon": "SI"},
    "W09": {"ko": "말", "en": "word", "primary": "C5", "inner": "C4", "count": None, "phon": "SIne"},
    "W10": {"ko": "새로움", "en": "newness", "primary": "C3", "inner": "C5", "count": None, "phon": "LOsi"},
    "W11": {"ko": "만들다", "en": "create", "primary": "C2", "inner": "C3", "count": None, "phon": "ZAlo"},
    "W12": {"ko": "안녕", "en": "hello", "primary": "C3", "inner": "C6", "count": None, "phon": "LOke"},
    "W13": {"ko": "별", "en": "star", "primary": "C5", "inner": "C8", "count": None, "phon": "SIar"},
    "W14": {"ko": "함께", "en": "together", "primary": "C3", "inner": "C7", "count": None, "phon": "LOnu"},
    "W15": {"ko": "세계", "en": "world", "primary": "C8", "inner": None, "count": None, "phon": "AR"},
}

REL_META: Dict[str, Dict[str, Any]] = {
    "R1": {"id": "PAR", "ko": "나열", "vec": (128.0, 0.0)},
    "R2": {"id": "MOD", "ko": "수식", "vec": (0.0, 104.0)},
    "R3": {"id": "ACT", "ko": "작용", "vec": (124.0, 58.0)},
    "R4": {"id": "CAU", "ko": "인과", "vec": (118.0, 118.0)},
    "R6": {"id": "CON", "ko": "조건", "vec": (118.0, 118.0)},
    "R5": {"id": "RES", "ko": "공명", "vec": (146.0, 0.0)},
}

LIT_META: Dict[str, Dict[str, str]] = {
    "v": {"tag": "Lv", "ko": "술어", "dark": "#fb7185", "light": "#be123c"},
    "t": {"tag": "Lt", "ko": "시각", "dark": "#2dd4bf", "light": "#0f766e"},
    "s": {"tag": "Ls", "ko": "문자열", "dark": "#38bdf8", "light": "#0284c7"},
    "n": {"tag": "Ln", "ko": "수치", "dark": "#34d399", "light": "#059669"},
    "d": {"tag": "Ld", "ko": "날짜", "dark": "#fbbf24", "light": "#d97706"},
    "p": {"tag": "Lp", "ko": "경로", "dark": "#a78bfa", "light": "#7c3aed"},
    "u": {"tag": "Lu", "ko": "URL", "dark": "#f472b6", "light": "#db2777"},
    "c": {"tag": "Lc", "ko": "코드", "dark": "#fb923c", "light": "#ea580c"},
}

PROTO_META: Dict[str, Dict[str, Any]] = {
    "Q": {"id": "REQ", "ko": "요청", "dark": "#38bdf8", "light": "#0284c7", "dashed": False},
    "Y": {"id": "ACK", "ko": "승인", "dark": "#34d399", "light": "#059669", "dashed": False},
    "N": {"id": "REJ", "ko": "거절", "dark": "#f87171", "light": "#dc2626", "dashed": False},
    "E": {"id": "ERR", "ko": "오류", "dark": "#fb923c", "light": "#ea580c", "dashed": True},
    "D": {"id": "DONE", "ko": "완료", "dark": "#2dd4bf", "light": "#0d9488", "dashed": False},
    "W": {"id": "WAIT", "ko": "대기", "dark": "#94a3b8", "light": "#64748b", "dashed": True},
}

# ---------------------------------------------------------------------------
# Color Themes (Dark & Light)
# ---------------------------------------------------------------------------

THEMES: Dict[str, Dict[str, str]] = {
    "dark": {
        "bg_start": "#090e1c",
        "bg_end": "#121b33",
        "grid_dot": "rgba(148, 163, 184, 0.14)",
        "card_border": "rgba(125, 211, 252, 0.16)",
        "primary_stroke": "#e2f1ff",
        "primary_fill": "rgba(56, 189, 248, 0.10)",
        "inner_stroke": "#7dd3fc",
        "inner_fill": "rgba(125, 211, 252, 0.22)",
        "tail_stroke": "#f472b6",
        "tail_fill": "rgba(244, 114, 182, 0.30)",
        "dot_fill": "#7dd3fc",
        "arc_stroke": "#38bdf8",
        "arc_guide": "rgba(148, 163, 184, 0.14)",
        "phase_stroke": "#fbbf24",
        "phase_fill": "#090e1c",
        "group_stroke": "rgba(148, 163, 184, 0.48)",
        "group_fill": "rgba(30, 41, 59, 0.34)",
        "group_label": "#94a3b8",
        "lit_fill": "rgba(15, 23, 42, 0.86)",
        "lit_stroke": "rgba(148, 163, 184, 0.55)",
        "lit_text": "#f1f5f9",
        "lit_bar_bg": "rgba(148, 163, 184, 0.22)",
        "proto_fill": "rgba(15, 23, 42, 0.82)",
        "edge_R1": "#94a3b8",
        "edge_R2": "#38bdf8",
        "edge_R3": "#818cf8",
        "edge_R4": "#fbbf24",
        "edge_R6": "#34d399",
        "edge_R5": "#f472b6",
        "title_text": "#f8fafc",
        "subtitle_text": "#cbd5e1",
        "node_label": "#cbd5e1",
        "node_code": "#64748b",
        "meta_text": "#94a3b8",
        "badge_bg": "rgba(15, 23, 42, 0.72)",
        "badge_border": "rgba(148, 163, 184, 0.22)",
        "glow_opacity": "0.45",
    },
    "light": {
        "bg_start": "#fcfaf5",
        "bg_end": "#f2ede2",
        "grid_dot": "rgba(71, 85, 105, 0.14)",
        "card_border": "rgba(30, 41, 59, 0.14)",
        "primary_stroke": "#1e293b",
        "primary_fill": "rgba(15, 118, 110, 0.07)",
        "inner_stroke": "#0f766e",
        "inner_fill": "rgba(15, 118, 110, 0.16)",
        "tail_stroke": "#be185d",
        "tail_fill": "rgba(190, 24, 93, 0.22)",
        "dot_fill": "#0f766e",
        "arc_stroke": "#0284c7",
        "arc_guide": "rgba(100, 116, 139, 0.16)",
        "phase_stroke": "#c2410c",
        "phase_fill": "#fcfaf5",
        "group_stroke": "rgba(71, 85, 105, 0.45)",
        "group_fill": "rgba(255, 255, 255, 0.52)",
        "group_label": "#475569",
        "lit_fill": "rgba(255, 255, 255, 0.92)",
        "lit_stroke": "rgba(51, 65, 85, 0.42)",
        "lit_text": "#0f172a",
        "lit_bar_bg": "rgba(100, 116, 139, 0.20)",
        "proto_fill": "rgba(255, 255, 255, 0.88)",
        "edge_R1": "#475569",
        "edge_R2": "#0284c7",
        "edge_R3": "#3730a3",
        "edge_R4": "#c2410c",
        "edge_R6": "#047857",
        "edge_R5": "#be185d",
        "title_text": "#0f172a",
        "subtitle_text": "#334155",
        "node_label": "#1e293b",
        "node_code": "#64748b",
        "meta_text": "#475569",
        "badge_bg": "rgba(255, 255, 255, 0.76)",
        "badge_border": "rgba(30, 41, 59, 0.14)",
        "glow_opacity": "0.0",
    },
}

# ---------------------------------------------------------------------------
# TLN Parser (v0.1 §7.1 + v0.2 3-atom / literal / protocol extensions)
# ---------------------------------------------------------------------------

NODE_RE = re.compile(
    r"^([A-Za-z]\w*):(W\d{2}|C[1-8](?:\+C[1-8](?:\+C[1-8])?|:\d+)?)(?:@(0(?:\.\d+)?|1(?:\.0+)?))?([<>])?([!\]])?([?*])?(})?$"
)
GROUP_RE = re.compile(r"^([A-Za-z]\w*)\s*=\s*\[([^\]]+)\]$")
EDGE_RE = re.compile(
    r"^([A-Za-z]\w*)\s*-\[(R[1-6])(?::(0(?:\.\d+)?|1(?:\.0+)?))?(?::(solid|dashed))?\]->\s*([A-Za-z]\w*)$"
)


def resolve_word_code(
    code: str,
) -> Tuple[Optional[str], str, Optional[str], Optional[str], Optional[int]]:
    if code in VOCAB:
        v = VOCAB[code]
        return code, v["primary"], v["inner"], None, v["count"]
    if ":" in code:
        p, cnt = code.split(":", 1)
        return None, p, None, None, int(cnt)
    if "+" in code:
        parts = code.split("+")
        p = parts[0]
        inner = parts[1] if len(parts) > 1 else None
        tail = parts[2] if len(parts) > 2 else None
        return None, p, inner, tail, None
    return None, code, None, None, None


def parse_tln(text: str, title: str = "") -> Dict[str, Any]:
    nodes: List[Dict[str, Any]] = []
    groups: List[Dict[str, Any]] = []
    edges: List[Dict[str, Any]] = []

    for raw_line in text.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line:
            continue

        m = NODE_RE.match(line)
        if m:
            nid, code, conf_s, tense_s, neg_s, mood_s, exclaim = m.groups()
            word_id, primary, inner, tail, count = resolve_word_code(code)
            tense = "PAST" if tense_s == "<" else ("FUT" if tense_s == ">" else "PRES")
            polarity = "NEG" if neg_s else "POS"
            mood = "INT" if mood_s == "?" else ("IMP" if mood_s == "*" else "DEC")
            node: Dict[str, Any] = {
                "id": nid,
                "kind": "atom",
                "word": word_id,
                "primary": primary,
                "inner": inner,
                "count": count,
                "confidence": float(conf_s) if conf_s is not None else 1.0,
                "tense": tense,
                "polarity": polarity,
                "mood": mood,
            }
            if neg_s == "]":
                node["negation"] = "ABILITY"
            if exclaim:
                node["exclaim"] = True
            if tail:
                node["tail"] = tail
            nodes.append(node)
            continue

        m = GROUP_RE.match(line)
        if m:
            gid, members_s = m.groups()
            members = [x.strip() for x in members_s.split(",") if x.strip()]
            groups.append({"id": gid, "members": members})
            continue

        m = EDGE_RE.match(line)
        if m:
            src, rel, weight_s, style_s, dst = m.groups()
            edges.append(
                {
                    "from": src,
                    "to": dst,
                    "rel": rel,
                    "weight": float(weight_s) if weight_s is not None else 0.7,
                    "style": style_s or "solid",
                }
            )
            continue

        raise ValueError(f"Unrecognized TLN line: {raw_line!r}")

    return {
        "spec": "tokyeol-v0.1",
        "title": title or "토결 문장",
        "nodes": nodes,
        "groups": groups,
        "edges": edges,
    }


def truncate_text(s: str, max_len: int = 18) -> str:
    if len(s) <= max_len:
        return s
    return s[: max_len - 1] + "…"


def estimate_literal_width(node: Dict[str, Any]) -> float:
    """Estimate variable capsule width (88..216px) for a literal node."""
    display = truncate_text(str(node.get("value", "")), 18)
    # Approximate monospace char width (Korean ~11px, ASCII ~7px)
    px = 0.0
    for ch in display:
        px += 11.0 if ord(ch) > 127 else 7.2
    # Left color dot + tag (34px) + padding (26px)
    return max(92.0, min(216.0, px + 62.0))


def node_bounds_half(node: Dict[str, Any]) -> Tuple[float, float]:
    """Return (half_w, half_h) of the node's visual body (excluding below-label)."""
    kind = node.get("kind", "atom")
    if kind == "literal":
        return estimate_literal_width(node) / 2.0, 24.0
    if kind == "protocol":
        return 29.0, 29.0
    return 29.0, 29.0


def format_node_tln(n: Dict[str, Any]) -> str:
    kind = n.get("kind", "atom")
    conf = float(n.get("confidence", 1.0))
    conf_s = f"@{conf:g}" if conf < 1.0 else ""
    tense_s = "<" if n.get("tense") == "PAST" else (">" if n.get("tense") == "FUT" else "")
    neg_s = "]" if n.get("negation") == "ABILITY" else "!" if n.get("polarity") == "NEG" else ""
    mood_s = "?" if n.get("mood") == "INT" else ("*" if n.get("mood") == "IMP" else "")

    if n.get("exclaim"):
        mood_s += "}"
    if kind == "literal":
        lt = n.get("litType", "s")
        val = str(n.get("value", ""))
        code = f'"{val}"' if lt == "s" else f"L{lt}:{val}"
        return f"{n['id']}:{code}{conf_s}{tense_s}{neg_s}{mood_s}"
    if kind == "protocol":
        p = n.get("proto", "Q")
        ref = n.get("ref") or ""
        payload = f'"{n["payload"]}"' if n.get("payload") else ""
        return f"{n['id']}:{p}{ref}{payload}{conf_s}{tense_s}{neg_s}{mood_s}"

    code = n.get("word") or (
        f"{n['primary']}+{n['inner']}+{n['tail']}"
        if n.get("tail")
        else (
            f"{n['primary']}+{n['inner']}"
            if n.get("inner")
            else (f"{n['primary']}:{n['count']}" if n.get("count") is not None else n["primary"])
        )
    )
    return f"{n['id']}:{code}{conf_s}{tense_s}{neg_s}{mood_s}"


def build_tln_summary(
    nodes: List[Dict[str, Any]], groups: List[Dict[str, Any]], edges: List[Dict[str, Any]]
) -> str:
    parts: List[str] = []
    if groups:
        parts.extend(f"{g['id']}=[{','.join(g.get('members', []))}]" for g in groups)
    if edges:
        edge_strs = []
        for e in edges:
            style_s = f":{e['style']}" if e.get("style", "solid") != "solid" else ""
            edge_strs.append(f"{e['from']}-[{e['rel']}:{float(e.get('weight', 0.7)):g}{style_s}]->{e['to']}")
        parts.append(" · ".join(edge_strs))
    elif nodes:
        parts.append(" ".join(format_node_tln(n) for n in nodes))
    return " | ".join(parts)


def normalize_ir(doc: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize v0.1 & v0.2 JSON IR nodes/edges/groups."""
    nodes = []
    for n in doc.get("nodes", []):
        node = dict(n)
        kind = node.get("kind")
        if not kind:
            if "proto" in node:
                kind = "protocol"
            elif "litType" in node:
                kind = "literal"
            else:
                kind = "atom"
        node["kind"] = kind

        if kind == "atom":
            word = node.get("word")
            if word and word in VOCAB:
                v = VOCAB[word]
                node.setdefault("primary", v["primary"])
                if "inner" not in node:
                    node["inner"] = v["inner"]
                if "count" not in node:
                    node["count"] = v["count"]
                node.setdefault("label", node.get("gloss") or v["ko"])
            else:
                p = node.get("primary", "C1")
                node.setdefault("inner", None)
                node.setdefault("tail", None)
                node.setdefault("count", None)
                if "label" not in node:
                    if node.get("gloss"):
                        node["label"] = node["gloss"]
                    else:
                        p_ko = ATOMS.get(p, {}).get("ko", p)
                        if node.get("count") is not None:
                            node["label"] = f"{p_ko}:{node['count']}"
                        elif node.get("tail"):
                            i_ko = ATOMS.get(node["inner"], {}).get("ko", node["inner"])
                            t_ko = ATOMS.get(node["tail"], {}).get("ko", node["tail"])
                            node["label"] = f"{p_ko}+{i_ko}+{t_ko}"
                        elif node.get("inner"):
                            i_ko = ATOMS.get(node["inner"], {}).get("ko", node["inner"])
                            node["label"] = f"{p_ko}+{i_ko}"
                        else:
                            node["label"] = p_ko
        elif kind == "literal":
            lt = str(node.get("litType", "s")).lower()
            if lt.startswith("l") and len(lt) == 2:
                lt = lt[1]
            node["litType"] = lt if lt in LIT_META else "s"
            node.setdefault("value", "")
            meta = LIT_META[node["litType"]]
            node.setdefault("label", node.get("gloss") or meta["ko"])
        elif kind == "protocol":
            proto = str(node.get("proto", "Q")).upper()
            node["proto"] = proto if proto in PROTO_META else "Q"
            node.setdefault("ref", None)
            node.setdefault("payload", None)
            meta = PROTO_META[node["proto"]]
            if "label" not in node:
                if node.get("gloss"):
                    node["label"] = node["gloss"]
                else:
                    ref_s = f" #{node['ref']}" if node.get("ref") is not None else ""
                    node["label"] = f"{meta['ko']}{ref_s}"

        node.setdefault("confidence", 1.0)
        node.setdefault("tense", "PRES")
        node.setdefault("polarity", "POS")
        node.setdefault("mood", "DEC")
        nodes.append(node)

    edges = []
    for e in doc.get("edges", []):
        edge = dict(e)
        edge.setdefault("weight", 0.7)
        edge.setdefault("style", "solid")
        edges.append(edge)

    groups = list(doc.get("groups", []))
    source_text = (doc.get("source") or {}).get("text", "") if isinstance(doc.get("source"), dict) else ""
    caption = doc.get("caption") or source_text or doc.get("title", "")
    tln = doc.get("tln") or build_tln_summary(nodes, groups, edges)

    return {
        "spec": doc.get("spec", "tokyeol-v0.1"),
        "title": doc.get("title", ""),
        "caption": caption,
        "tln": tln,
        "nodes": nodes,
        "groups": groups,
        "edges": edges,
    }


# ---------------------------------------------------------------------------
# Automatic Graph Layout (§7.3 + variable-width collision handling)
# ---------------------------------------------------------------------------

def expand_group_members(
    gid: str, groups_by_id: Dict[str, Dict[str, Any]], visited: Optional[set] = None
) -> List[str]:
    if visited is None:
        visited = set()
    if gid in visited:
        return []
    visited.add(gid)
    out: List[str] = []
    for m in groups_by_id[gid].get("members", []):
        if m in groups_by_id:
            out.extend(expand_group_members(m, groups_by_id, visited))
        else:
            out.append(m)
    return out


def compute_layout(doc: Dict[str, Any]) -> Dict[str, Tuple[float, float]]:
    nodes = doc["nodes"]
    groups = doc["groups"]
    edges = doc["edges"]

    nodes_by_id = {n["id"]: n for n in nodes}
    groups_by_id = {g["id"]: g for g in groups}
    pos: Dict[str, Tuple[float, float]] = {}

    for n in nodes:
        if "pos" in n and isinstance(n["pos"], (list, tuple)) and len(n["pos"]) == 2:
            pos[n["id"]] = (float(n["pos"][0]), float(n["pos"][1]))

    if len(pos) == len(nodes):
        return pos

    adj: Dict[str, List[Tuple[str, float, float, str]]] = {n["id"]: [] for n in nodes}
    r2_count_by_target: Dict[str, int] = {}
    for e in edges:
        if e["rel"] == "R2":
            r2_count_by_target[e["to"]] = r2_count_by_target.get(e["to"], 0) + 1
    r2_seen_by_target: Dict[str, int] = {}

    def resolve_anchor(ref: str, side: str) -> Optional[str]:
        if ref in adj:
            return ref
        if ref in groups_by_id:
            members = [m for m in expand_group_members(ref, groups_by_id) if m in adj]
            if not members:
                return None
            return members[-1] if side == "from" else members[0]
        return None

    for e in edges:
        u = resolve_anchor(e["from"], "from")
        v = resolve_anchor(e["to"], "to")
        if not u or not v or u == v:
            continue
        dx, dy = REL_META.get(e["rel"], REL_META["R1"])["vec"]
        # Expand horizontal span if either endpoint is a wide literal capsule
        hw_u, _ = node_bounds_half(nodes_by_id[u])
        hw_v, _ = node_bounds_half(nodes_by_id[v])
        extra_x = max(0.0, (hw_u + hw_v) - 62.0)
        if dx > 0:
            dx += extra_x
        if e["rel"] == "R2":
            total = r2_count_by_target.get(e["to"], 1)
            idx = r2_seen_by_target.get(e["to"], 0)
            r2_seen_by_target[e["to"]] = idx + 1
            spread = (idx - (total - 1) / 2.0) * max(96.0, hw_u * 2 + 28.0)
            dx = -spread
        adj[u].append((v, dx, dy, e["rel"]))
        adj[v].append((u, -dx, -dy, e["rel"]))

    next_comp_x = 0.0
    for n in nodes:
        nid = n["id"]
        if nid in pos:
            continue
        pos[nid] = (next_comp_x, 0.0)
        q = deque([nid])
        comp_nodes = [nid]
        while q:
            cur = q.popleft()
            cx, cy = pos[cur]
            for nxt, dx, dy, _rel in adj[cur]:
                if nxt not in pos:
                    pos[nxt] = (cx + dx, cy + dy)
                    comp_nodes.append(nxt)
                    q.append(nxt)
        max_x = max(pos[c][0] + node_bounds_half(nodes_by_id[c])[0] for c in comp_nodes)
        next_comp_x = max_x + 140.0

    node_ids = [n["id"] for n in nodes]
    for _ in range(22):
        moved = False
        for i in range(len(node_ids)):
            for j in range(i + 1, len(node_ids)):
                a, b = node_ids[i], node_ids[j]
                ax, ay = pos[a]
                bx, by = pos[b]
                hwa, hha = node_bounds_half(nodes_by_id[a])
                hwb, hhb = node_bounds_half(nodes_by_id[b])
                req_x = hwa + hwb + 34.0
                req_y = hha + hhb + 46.0
                dx, dy = bx - ax, by - ay
                if abs(dx) < req_x and abs(dy) < req_y:
                    ov_x = req_x - abs(dx)
                    ov_y = req_y - abs(dy)
                    if ov_x < ov_y:
                        sgn = 1.0 if dx >= 0 else -1.0
                        push = ov_x * 0.52
                        pos[a] = (ax - sgn * push, ay)
                        pos[b] = (bx + sgn * push, by)
                    else:
                        sgn = 1.0 if dy >= 0 else -1.0
                        push = ov_y * 0.52
                        pos[a] = (ax, ay - sgn * push)
                        pos[b] = (bx, by + sgn * push)
                    moved = True
        if not moved:
            break

    return pos


def find_side_label_nodes(
    doc: Dict[str, Any], pos: Dict[str, Tuple[float, float]]
) -> Dict[str, str]:
    """Detect non-literal nodes with a downward vertical edge directly underneath them.
    Returns {nid: 'right' | 'right-up'} so labels avoid both downward and rightward edges."""
    nodes_by_id = {n["id"]: n for n in doc["nodes"]}
    groups_by_id = {g["id"]: g for g in doc["groups"]}

    def ref_center(ref: str) -> Optional[Tuple[float, float]]:
        if ref in pos:
            return pos[ref]
        if ref in groups_by_id:
            members = [m for m in expand_group_members(ref, groups_by_id) if m in pos]
            if members:
                xs = [pos[m][0] for m in members]
                ys = [pos[m][1] for m in members]
                return sum(xs) / len(xs), sum(ys) / len(ys)
        return None

    need_side: set = set()
    has_right_edge: set = set()
    for e in doc["edges"]:
        src, dst = e["from"], e["to"]
        sc, dc = ref_center(src), ref_center(dst)
        if not sc or not dc:
            continue
        dx, dy = dc[0] - sc[0], dc[1] - sc[1]
        if src in pos and nodes_by_id[src].get("kind") != "literal":
            if dy > 20.0 and abs(dx) < dy * 0.45:
                need_side.add(src)
            if dx > 20.0 and abs(dy) < 28.0:
                has_right_edge.add(src)
        if dst in pos and nodes_by_id[dst].get("kind") != "literal":
            if dy < -20.0 and abs(dx) < abs(dy) * 0.45:
                need_side.add(dst)
            if dx < -20.0 and abs(dy) < 28.0:
                has_right_edge.add(dst)

    return {nid: ("right-up" if nid in has_right_edge else "right") for nid in need_side}


def find_literal_label_modes(
    doc: Dict[str, Any], pos: Dict[str, Tuple[float, float]]
) -> Dict[str, str]:
    """Choose collision-free label placement for each literal node:
    'top' | 'bottom' | 'bottom-left' | 'bottom-right'."""
    nodes_by_id = {n["id"]: n for n in doc["nodes"]}
    groups_by_id = {g["id"]: g for g in doc["groups"]}

    def ref_center(ref: str) -> Optional[Tuple[float, float]]:
        if ref in pos:
            return pos[ref]
        if ref in groups_by_id:
            members = [m for m in expand_group_members(ref, groups_by_id) if m in pos]
            if members:
                xs = [pos[m][0] for m in members]
                ys = [pos[m][1] for m in members]
                return sum(xs) / len(xs), sum(ys) / len(ys)
        return None

    dirs: Dict[str, List[Tuple[float, float]]] = {
        n["id"]: [] for n in doc["nodes"] if n.get("kind") == "literal"
    }
    for e in doc["edges"]:
        src, dst = e["from"], e["to"]
        sc, dc = ref_center(src), ref_center(dst)
        if not sc or not dc:
            continue
        dx, dy = dc[0] - sc[0], dc[1] - sc[1]
        if src in dirs:
            dirs[src].append((dx, dy))
        if dst in dirs:
            dirs[dst].append((-dx, -dy))

    modes: Dict[str, str] = {}
    for nid, vecs in dirs.items():
        node = nodes_by_id[nid]
        has_top = any(dy < -18.0 and abs(dx) < abs(dy) * 1.1 for dx, dy in vecs)
        has_bot_center = any(dy > 18.0 and abs(dx) < dy * 0.55 for dx, dy in vecs)
        has_bot_right = any(dy > 18.0 and dx > 18.0 for dx, dy in vecs)
        has_bot_left = any(dy > 18.0 and dx < -18.0 for dx, dy in vecs)

        if (has_bot_center or has_bot_left or has_bot_right) and not has_top and node.get("mood") not in ("INT", "IMP"):
            modes[nid] = "top"
        elif has_bot_left or (node.get("polarity") == "NEG" and not has_bot_right):
            modes[nid] = "bottom-right"
        elif has_bot_right:
            modes[nid] = "bottom-left"
        else:
            modes[nid] = "bottom"
    return modes


def compute_group_boxes(
    doc: Dict[str, Any],
    pos: Dict[str, Tuple[float, float]],
    side_label_nodes: Optional[Dict[str, str]] = None,
    lit_label_modes: Optional[Dict[str, str]] = None,
) -> Dict[str, Tuple[float, float, float, float]]:
    """Return {gid: (x1, y1, x2, y2)} bounding boxes for groups (§6)."""
    nodes_by_id = {n["id"]: n for n in doc["nodes"]}
    groups_by_id = {g["id"]: g for g in doc["groups"]}
    side_map = side_label_nodes or {}
    lit_map = lit_label_modes or {}
    boxes: Dict[str, Tuple[float, float, float, float]] = {}

    def get_box(gid: str) -> Tuple[float, float, float, float]:
        if gid in boxes:
            return boxes[gid]
        g = groups_by_id[gid]
        xs: List[float] = []
        ys: List[float] = []
        for m in g.get("members", []):
            if m in groups_by_id:
                x1, y1, x2, y2 = get_box(m)
                xs.extend([x1, x2])
                ys.extend([y1, y2])
            elif m in pos:
                cx, cy = pos[m]
                node = nodes_by_id[m]
                hw, hh = node_bounds_half(node)
                if node.get("kind") == "literal":
                    top_extra = 22.0 if lit_map.get(m) == "top" else 8.0
                    bot_extra = 8.0 if lit_map.get(m) == "top" else 22.0
                    xs.extend([cx - hw - 6.0, cx + hw + 6.0])
                    ys.extend([cy - hh - top_extra, cy + hh + bot_extra])
                elif m in side_map:
                    xs.extend([cx - 34.0, cx + 76.0])
                    ys.extend([cy - 34.0, cy + 34.0])
                else:
                    xs.extend([cx - 36.0, cx + 36.0])
                    ys.extend([cy - 34.0, cy + 56.0])
        pad_x = 14.0
        pad_top = 24.0
        pad_bot = 14.0
        box = (min(xs) - pad_x, min(ys) - pad_top, max(xs) + pad_x, max(ys) + pad_bot)
        boxes[gid] = box
        return box

    for g in doc["groups"]:
        get_box(g["id"])
    return boxes


# ---------------------------------------------------------------------------
# Geometry Helpers for Atoms, Literals, Protocols & Tapered Edges
# ---------------------------------------------------------------------------

def atom_shape_svg(
    atom: str,
    r: float,
    stroke: str,
    fill: str,
    stroke_width: float,
    count: Optional[int] = None,
    dot_fill: str = "#7dd3fc",
) -> str:
    """Render one core atom centered at (0, 0) with radius r."""
    parts: List[str] = []

    if atom == "C1":
        parts.append(
            f'<circle cx="0" cy="0" r="{r:.2f}" fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width:.2f}" />'
        )
    elif atom == "C2":
        pts = f"0,{-r:.2f} {r:.2f},0 0,{r:.2f} {-r:.2f},0"
        parts.append(
            f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width:.2f}" stroke-linejoin="round" />'
        )
    elif atom == "C3":
        dx = r * 0.875
        dy_bot = r * 0.75
        pts = f"0,{-r:.2f} {dx:.2f},{dy_bot:.2f} {-dx:.2f},{dy_bot:.2f}"
        parts.append(
            f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width:.2f}" stroke-linejoin="round" />'
        )
    elif atom == "C4":
        coords = []
        for k in range(6):
            ang = math.radians(-90 + k * 60)
            coords.append(f"{r * math.cos(ang):.2f},{r * math.sin(ang):.2f}")
        parts.append(
            f'<polygon points="{" ".join(coords)}" fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width:.2f}" stroke-linejoin="round" />'
        )
    elif atom == "C5":
        r_in = r * (5.0 / 16.0)
        coords = []
        for k in range(8):
            ang = math.radians(-90 + k * 45)
            rad = r if k % 2 == 0 else r_in
            coords.append(f"{rad * math.cos(ang):.2f},{rad * math.sin(ang):.2f}")
        parts.append(
            f'<polygon points="{" ".join(coords)}" fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width:.2f}" stroke-linejoin="round" />'
        )
    elif atom == "C6":
        w = r * 0.82
        h = r * 0.78
        d1 = (
            f"M {-w:.2f},{-h * 0.45:.2f} "
            f"C {-w * 0.35:.2f},{-h * 1.15:.2f} {w * 0.35:.2f},{h * 1.15:.2f} {w:.2f},{h * 0.45:.2f}"
        )
        d2 = (
            f"M {-w:.2f},{h * 0.45:.2f} "
            f"C {-w * 0.35:.2f},{h * 1.15:.2f} {w * 0.35:.2f},{-h * 1.15:.2f} {w:.2f},{-h * 0.45:.2f}"
        )
        parts.append(
            f'<path d="{d1}" fill="none" stroke="{stroke}" stroke-width="{stroke_width:.2f}" stroke-linecap="round" />'
        )
        parts.append(
            f'<path d="{d2}" fill="none" stroke="{stroke}" stroke-width="{stroke_width:.2f}" stroke-linecap="round" />'
        )
    elif atom == "C7":
        half = r * 0.875
        parts.append(
            f'<rect x="{-half:.2f}" y="{-half:.2f}" width="{half * 2:.2f}" height="{half * 2:.2f}" '
            f'rx="2.0" fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width:.2f}" />'
        )
        if count is not None and count > 0:
            dot_r = max(1.4, r * 0.105)
            ring_r = half * 0.62
            if count == 1:
                parts.append(f'<circle cx="0" cy="0" r="{dot_r * 1.25:.2f}" fill="{dot_fill}" />')
            else:
                for k in range(count):
                    ang = math.radians(-90 + (360.0 * k / count))
                    px = ring_r * math.cos(ang)
                    py = ring_r * math.sin(ang)
                    parts.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="{dot_r:.2f}" fill="{dot_fill}" />')
    elif atom == "C8":
        w = r * 0.80
        top_y = -r * 0.15
        bot_y = r * 0.88
        d = f"M {-w:.2f},{bot_y:.2f} L {-w:.2f},{top_y:.2f} A {w:.2f},{w:.2f} 0 0,1 {w:.2f},{top_y:.2f} L {w:.2f},{bot_y:.2f}"
        parts.append(
            f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width:.2f}" stroke-linecap="round" stroke-linejoin="round" />'
        )

    return "\n      ".join(parts)


def outer_arc_svg(confidence: float, theme: Dict[str, str]) -> str:
    """Render outer confidence arc (r=24, clockwise from 12 o'clock, §5.1)."""
    conf = max(0.0, min(1.0, confidence))
    deg = round(conf * 360.0)
    r = 24.0
    parts = [
        f'<circle cx="0" cy="0" r="{r:.1f}" fill="none" stroke="{theme["arc_guide"]}" stroke-width="1.0" stroke-dasharray="2 3" />'
    ]
    if deg <= 0:
        return "\n      ".join(parts)
    if deg >= 360:
        parts.append(
            f'<circle cx="0" cy="0" r="{r:.1f}" fill="none" stroke="{theme["arc_stroke"]}" stroke-width="1.8" />'
        )
        return "\n      ".join(parts)

    end_rad = math.radians(-90.0 + deg)
    ex = r * math.cos(end_rad)
    ey = r * math.sin(end_rad)
    large_arc = 1 if deg > 180 else 0
    d = f"M 0.00,{-r:.2f} A {r:.2f},{r:.2f} 0 {large_arc},1 {ex:.2f},{ey:.2f}"
    parts.append(
        f'<path d="{d}" fill="none" stroke="{theme["arc_stroke"]}" stroke-width="1.9" stroke-linecap="round" />'
    )
    parts.append(f'<circle cx="{ex:.2f}" cy="{ey:.2f}" r="2.2" fill="{theme["arc_stroke"]}" />')
    return "\n      ".join(parts)


def phase_marks_svg(
    node: Dict[str, Any], theme: Dict[str, str], rx: float = 29.0, ry: float = 29.0
) -> str:
    """Render 4-direction phase marks around a glyph or capsule."""
    parts: List[str] = []
    c = theme["phase_stroke"]
    bg = theme["phase_fill"]

    if node.get("tense") == "PAST":
        parts.append(
            f'<line x1="{-rx:.1f}" y1="-4" x2="{-rx:.1f}" y2="4" stroke="{c}" stroke-width="2.1" stroke-linecap="round" />'
        )
    elif node.get("tense") == "FUT":
        parts.append(
            f'<line x1="{rx:.1f}" y1="-4" x2="{rx:.1f}" y2="4" stroke="{c}" stroke-width="2.1" stroke-linecap="round" />'
        )

    for flag, glyph, y in (("negation", "]", ry), ("exclaim", "}", -ry)):
        if node.get(flag):
            parts.append(f'<text data-mark="{flag}" x="10" y="{y+4:.1f}" fill="{c}" font-size="13" font-weight="bold">{glyph}</text>')
    if node.get("polarity") == "NEG":
        parts.append(
            f'<line x1="-6" y1="{ry:.1f}" x2="6" y2="{ry:.1f}" stroke="{c}" stroke-width="2.2" stroke-linecap="round" />'
        )

    if node.get("mood") == "INT":
        parts.append(f'<circle cx="0" cy="{-ry:.1f}" r="2.6" fill="{bg}" stroke="{c}" stroke-width="1.8" />')
    elif node.get("mood") == "IMP":
        parts.append(
            f'<polyline points="-3.6,{-ry + 2:.1f} 0,{-ry - 2:.1f} 3.6,{-ry + 2:.1f}" '
            f'fill="none" stroke="{c}" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" />'
        )

    return "\n      ".join(parts)


def octagon_points(r: float) -> str:
    coords = []
    for k in range(8):
        ang = math.radians(-67.5 + k * 45.0)
        coords.append(f"{r * math.cos(ang):.2f},{r * math.sin(ang):.2f}")
    return " ".join(coords)


def render_protocol_node_svg(
    node: Dict[str, Any], theme: Dict[str, str], theme_name: str, glow_attr: str
) -> str:
    """Render a v0.2 protocol node (double octagon ring + central state symbol)."""
    proto = node.get("proto", "Q")
    meta = PROTO_META.get(proto, PROTO_META["Q"])
    color = meta[theme_name]
    dash_attr = ' stroke-dasharray="4 3"' if meta["dashed"] else ""

    parts: List[str] = [
        f'<polygon points="{octagon_points(25.0)}" fill="{theme["proto_fill"]}" '
        f'stroke="{color}" stroke-width="1.8"{dash_attr} stroke-linejoin="round" />',
        f'<polygon points="{octagon_points(20.0)}" fill="none" '
        f'stroke="{color}" stroke-width="1.2" opacity="0.72" stroke-linejoin="round" />',
    ]

    # Central state symbol
    sym: List[str] = []
    if proto == "Q":  # ↗ Request
        sym.append(
            f'<line x1="-6" y1="6" x2="6" y2="-6" stroke="{color}" stroke-width="2.3" stroke-linecap="round" />'
        )
        sym.append(
            f'<polyline points="-1,-6 6,-6 6,1" fill="none" stroke="{color}" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" />'
        )
    elif proto == "Y":  # ✓ Approve
        sym.append(
            f'<polyline points="-7,0.5 -2,5.5 7.5,-5.5" fill="none" stroke="{color}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" />'
        )
    elif proto == "N":  # ✕ Reject
        sym.append(
            f'<line x1="-6" y1="-6" x2="6" y2="6" stroke="{color}" stroke-width="2.4" stroke-linecap="round" />'
        )
        sym.append(
            f'<line x1="6" y1="-6" x2="-6" y2="6" stroke="{color}" stroke-width="2.4" stroke-linecap="round" />'
        )
    elif proto == "E":  # ! Error
        sym.append(
            f'<line x1="0" y1="-8" x2="0" y2="2" stroke="{color}" stroke-width="2.6" stroke-linecap="round" />'
        )
        sym.append(f'<circle cx="0" cy="6.8" r="1.7" fill="{color}" />')
    elif proto == "D":  # ◎ Done
        sym.append(f'<circle cx="0" cy="0" r="8.0" fill="none" stroke="{color}" stroke-width="2.1" />')
        sym.append(f'<circle cx="0" cy="0" r="3.4" fill="{color}" />')
    elif proto == "W":  # ⋯ Wait
        sym.append(f'<circle cx="-6.5" cy="0" r="1.9" fill="{color}" />')
        sym.append(f'<circle cx="0" cy="0" r="1.9" fill="{color}" />')
        sym.append(f'<circle cx="6.5" cy="0" r="1.9" fill="{color}" />')

    parts.append(f'<g{glow_attr}>\n        ' + "\n        ".join(sym) + "\n      </g>")

    # Small ref badge at top-right if present
    if node.get("ref") is not None:
        ref_txt = html.escape(f"#{node['ref']}")
        parts.append(
            f'<rect x="10" y="-27" width="22" height="13" rx="6" fill="{theme["badge_bg"]}" stroke="{color}" stroke-width="1.0" />'
        )
        parts.append(
            f'<text x="21" y="-17.5" text-anchor="middle" font-size="8.5" font-weight="700" '
            f'fill="{color}" font-family="ui-monospace, Consolas, monospace">{ref_txt}</text>'
        )

    return "\n      ".join(parts)


def render_literal_node_svg(
    node: Dict[str, Any], theme: Dict[str, str], theme_name: str
) -> str:
    """Render a v0.2 literal node (chamfered capsule + type dot + top confidence bar + tooltip)."""
    lt = node.get("litType", "s")
    meta = LIT_META.get(lt, LIT_META["s"])
    accent = meta[theme_name]
    raw_val = str(node.get("value", ""))
    disp_val = truncate_text(raw_val, 18)

    w = estimate_literal_width(node)
    hw = w / 2.0
    hh = 22.0
    ch = 9.0  # chamfer size

    pts = (
        f"{-hw + ch:.2f},{-hh:.2f} {hw - ch:.2f},{-hh:.2f} "
        f"{hw:.2f},{-hh + ch:.2f} {hw:.2f},{hh - ch:.2f} "
        f"{hw - ch:.2f},{hh:.2f} {-hw + ch:.2f},{hh:.2f} "
        f"{-hw:.2f},{hh - ch:.2f} {-hw:.2f},{-hh + ch:.2f}"
    )

    conf = max(0.0, min(1.0, float(node.get("confidence", 1.0))))
    bar_total = w - ch * 2 - 6.0
    bar_fill = bar_total * conf
    bar_x = -bar_total / 2.0
    bar_y = -hh + 3.2

    dot_x = -hw + 14.0
    tag_x = -hw + 22.5
    text_x = -hw + 42.0

    parts = [
        f"<title>{html.escape(meta['tag'])}:{html.escape(raw_val)}</title>",
        f'<polygon points="{pts}" fill="{theme["lit_fill"]}" stroke="{accent}" stroke-width="1.7" stroke-linejoin="round" />',
        # Top confidence bar
        f'<line x1="{bar_x:.2f}" y1="{bar_y:.2f}" x2="{bar_x + bar_total:.2f}" y2="{bar_y:.2f}" '
        f'stroke="{theme["lit_bar_bg"]}" stroke-width="2.0" stroke-linecap="round" />',
        f'<line x1="{bar_x:.2f}" y1="{bar_y:.2f}" x2="{bar_x + bar_fill:.2f}" y2="{bar_y:.2f}" '
        f'stroke="{accent}" stroke-width="2.0" stroke-linecap="round" />',
        # Left type color dot + short type tag
        f'<circle cx="{dot_x:.2f}" cy="1.5" r="3.6" fill="{accent}" />',
        f'<text x="{tag_x:.2f}" y="4.8" text-anchor="start" font-size="9" font-weight="700" '
        f'fill="{accent}" font-family="ui-monospace, Consolas, monospace">{html.escape(meta["tag"])}</text>',
        # Literal value text (monospace)
        f'<text x="{text_x:.2f}" y="5.2" text-anchor="start" font-size="11" font-weight="600" '
        f'fill="{theme["lit_text"]}" font-family="ui-monospace, Consolas, monospace">{html.escape(disp_val)}</text>',
    ]
    return "\n      ".join(parts)


def intersect_rect_boundary(
    cx: float, cy: float, tx: float, ty: float, box: Tuple[float, float, float, float]
) -> Tuple[float, float]:
    x1, y1, x2, y2 = box
    dx, dy = tx - cx, ty - cy
    t_candidates: List[float] = []
    if abs(dx) > 1e-6:
        for bx in (x1, x2):
            t = (bx - cx) / dx
            if t > 0:
                y = cy + t * dy
                if y1 - 1e-4 <= y <= y2 + 1e-4:
                    t_candidates.append(t)
    if abs(dy) > 1e-6:
        for by in (y1, y2):
            t = (by - cy) / dy
            if t > 0:
                x = cx + t * dx
                if x1 - 1e-4 <= x <= x2 + 1e-4:
                    t_candidates.append(t)
    if not t_candidates:
        return cx, cy
    t_min = min(t_candidates)
    return cx + t_min * dx, cy + t_min * dy


def chevron_svg(
    ex: float, ey: float, ux: float, uy: float, size: float, stroke: str, sw: float
) -> str:
    px, py = -uy, ux
    tip_x, tip_y = ex, ey
    back_x, back_y = ex - ux * size, ey - uy * size
    left_x, left_y = back_x + px * (size * 0.62), back_y + py * (size * 0.62)
    right_x, right_y = back_x - px * (size * 0.62), back_y - py * (size * 0.62)
    return (
        f'<polyline points="{left_x:.2f},{left_y:.2f} {tip_x:.2f},{tip_y:.2f} {right_x:.2f},{right_y:.2f}" '
        f'fill="none" stroke="{stroke}" stroke-width="{sw:.2f}" stroke-linecap="round" stroke-linejoin="round" />'
    )


def cubic_point(
    p0: Tuple[float, float],
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    p3: Tuple[float, float],
    t: float,
) -> Tuple[float, float]:
    u = 1.0 - t
    x = u**3 * p0[0] + 3 * u**2 * t * p1[0] + 3 * u * t**2 * p2[0] + t**3 * p3[0]
    y = u**3 * p0[1] + 3 * u**2 * t * p1[1] + 3 * u * t**2 * p2[1] + t**3 * p3[1]
    return x, y


def cubic_tangent(
    p0: Tuple[float, float],
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    p3: Tuple[float, float],
    t: float,
) -> Tuple[float, float]:
    u = 1.0 - t
    dx = 3 * u**2 * (p1[0] - p0[0]) + 6 * u * t * (p2[0] - p1[0]) + 3 * t**2 * (p3[0] - p2[0])
    dy = 3 * u**2 * (p1[1] - p0[1]) + 6 * u * t * (p2[1] - p1[1]) + 3 * t**2 * (p3[1] - p2[1])
    L = math.hypot(dx, dy) or 1.0
    return dx / L, dy / L


def render_edge_svg(
    edge: Dict[str, Any],
    nodes_by_id: Dict[str, Dict[str, Any]],
    pos: Dict[str, Tuple[float, float]],
    group_boxes: Dict[str, Tuple[float, float, float, float]],
    theme: Dict[str, str],
) -> str:
    src, dst = edge["from"], edge["to"]
    rel = edge["rel"]
    weight = max(0.10, min(1.00, float(edge.get("weight", 0.7))))
    style = edge.get("style", "solid")
    color = theme.get(f"edge_{rel}", theme["edge_R1"])

    def center_of(ref: str) -> Tuple[float, float]:
        if ref in pos:
            return pos[ref]
        x1, y1, x2, y2 = group_boxes[ref]
        return (x1 + x2) / 2.0, (y1 + y2) / 2.0

    def endpoint_box(ref: str) -> Optional[Tuple[float, float, float, float]]:
        if ref in group_boxes:
            return group_boxes[ref]
        if ref in nodes_by_id and nodes_by_id[ref].get("kind") == "literal":
            cx, cy = pos[ref]
            hw, hh = node_bounds_half(nodes_by_id[ref])
            return (cx - hw - 3.0, cy - hh - 3.0, cx + hw + 3.0, cy + hh + 3.0)
        return None

    scx, scy = center_of(src)
    dcx, dcy = center_of(dst)

    node_pad = 31.0
    dx, dy = dcx - scx, dcy - scy
    dist = math.hypot(dx, dy) or 1.0
    ux, uy = dx / dist, dy / dist

    src_box = endpoint_box(src)
    if src_box is not None:
        sx, sy = intersect_rect_boundary(scx, scy, dcx, dcy, src_box)
        sx += ux * 2.0
        sy += uy * 2.0
    else:
        sx, sy = scx + ux * node_pad, scy + uy * node_pad

    dst_box = endpoint_box(dst)
    if dst_box is not None:
        ex, ey = intersect_rect_boundary(dcx, dcy, scx, scy, dst_box)
        ex -= ux * 3.0
        ey -= uy * 3.0
    else:
        ex, ey = dcx - ux * (node_pad + 1.0), dcy - uy * (node_pad + 1.0)

    w_start = 1.0 + 4.0 * weight
    w_end = w_start * 0.55
    parts: List[str] = []

    if rel == "R5":
        seg_dx, seg_dy = ex - sx, ey - sy
        seg_len = math.hypot(seg_dx, seg_dy) or 1.0
        nx, ny = -seg_dy / seg_len, seg_dx / seg_len
        lift = min(34.0, max(18.0, seg_len * 0.24))
        p0 = (sx, sy)
        p1 = (sx + seg_dx * 0.30 - nx * lift, sy + seg_dy * 0.30 - ny * lift)
        p2 = (sx + seg_dx * 0.70 + nx * (lift * 0.55), sy + seg_dy * 0.70 + ny * (lift * 0.55))
        p3 = (ex, ey)

        if style == "dashed":
            d = f"M {p0[0]:.2f},{p0[1]:.2f} C {p1[0]:.2f},{p1[1]:.2f} {p2[0]:.2f},{p2[1]:.2f} {p3[0]:.2f},{p3[1]:.2f}"
            parts.append(
                f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{(w_start + w_end) / 2:.2f}" '
                f'stroke-dasharray="6 4" stroke-linecap="round" />'
            )
        else:
            steps = 28
            left_pts: List[str] = []
            right_pts: List[str] = []
            for k in range(steps + 1):
                t = k / steps
                px, py = cubic_point(p0, p1, p2, p3, t)
                tx, ty = cubic_tangent(p0, p1, p2, p3, t)
                nx_t, ny_t = -ty, tx
                hw = (w_start + (w_end - w_start) * t) * 0.5
                left_pts.append(f"{px + nx_t * hw:.2f},{py + ny_t * hw:.2f}")
                right_pts.append(f"{px - nx_t * hw:.2f},{py - ny_t * hw:.2f}")
            poly = " ".join(left_pts + list(reversed(right_pts)))
            parts.append(f'<polygon points="{poly}" fill="{color}" opacity="0.92" />')

        end_tx, end_ty = cubic_tangent(p0, p1, p2, p3, 0.96)
        parts.append(chevron_svg(ex, ey, end_tx, end_ty, max(6.5, w_start * 1.9), color, max(1.6, w_end)))
    else:
        seg_dx, seg_dy = ex - sx, ey - sy
        seg_len = math.hypot(seg_dx, seg_dy) or 1.0
        tx, ty = seg_dx / seg_len, seg_dy / seg_len
        nx, ny = -ty, tx

        if style == "dashed":
            parts.append(
                f'<line x1="{sx:.2f}" y1="{sy:.2f}" x2="{ex:.2f}" y2="{ey:.2f}" '
                f'stroke="{color}" stroke-width="{(w_start + w_end) / 2:.2f}" '
                f'stroke-dasharray="6 4" stroke-linecap="round" />'
            )
        else:
            hs, he = w_start * 0.5, w_end * 0.5
            pts = [
                f"{sx + nx * hs:.2f},{sy + ny * hs:.2f}",
                f"{ex + nx * he:.2f},{ey + ny * he:.2f}",
                f"{ex - nx * he:.2f},{ey - ny * he:.2f}",
                f"{sx - nx * hs:.2f},{sy - ny * hs:.2f}",
            ]
            parts.append(f'<polygon points="{" ".join(pts)}" fill="{color}" opacity="0.92" />')

        chev_size = max(6.5, w_start * 1.9)
        parts.append(chevron_svg(ex, ey, tx, ty, chev_size, color, max(1.6, w_end)))
        if rel == "R4":
            parts.append(
                chevron_svg(
                    ex - tx * (chev_size * 0.85),
                    ey - ty * (chev_size * 0.85),
                    tx,
                    ty,
                    chev_size,
                    color,
                    max(1.6, w_end),
                )
            )

    return "\n    ".join(parts)


# ---------------------------------------------------------------------------
# Full SVG Document Renderer
# ---------------------------------------------------------------------------

def render_svg(
    doc: Dict[str, Any],
    theme_name: str = "dark",
    show_labels: bool = True,
    caption: Optional[str] = None,
) -> str:
    doc = normalize_ir(doc)
    theme = THEMES.get(theme_name, THEMES["dark"])
    nodes_by_id = {n["id"]: n for n in doc["nodes"]}
    pos = compute_layout(doc)
    side_label_nodes = find_side_label_nodes(doc, pos)
    lit_label_modes = find_literal_label_modes(doc, pos)
    group_boxes = compute_group_boxes(doc, pos, side_label_nodes, lit_label_modes)

    all_x: List[float] = []
    all_y: List[float] = []
    for nid, (cx, cy) in pos.items():
        node = nodes_by_id[nid]
        hw, hh = node_bounds_half(node)
        if node.get("kind") == "literal":
            top_extra = 26.0 if lit_label_modes.get(nid) == "top" else 16.0
            bot_extra = 16.0 if lit_label_modes.get(nid) == "top" else 26.0
            all_x.extend([cx - hw - 14.0, cx + hw + 14.0])
            all_y.extend([cy - hh - top_extra, cy + hh + bot_extra])
        elif nid in side_label_nodes:
            all_x.extend([cx - 44.0, cx + 82.0])
            all_y.extend([cy - 44.0, cy + 44.0])
        else:
            all_x.extend([cx - 44.0, cx + 44.0])
            all_y.extend([cy - 44.0, cy + 58.0])
    for x1, y1, x2, y2 in group_boxes.values():
        all_x.extend([x1 - 10.0, x2 + 10.0])
        all_y.extend([y1 - 14.0, y2 + 10.0])

    min_x, max_x = min(all_x), max(all_x)
    min_y, max_y = min(all_y), max(all_y)

    pad_x = 56.0
    header_h = 68.0
    footer_h = 68.0 if (caption or doc.get("caption") or doc.get("tln")) else 36.0

    content_w = max(max_x - min_x, 260.0)
    content_h = max(max_y - min_y, 120.0)
    svg_w = max(540.0, content_w + pad_x * 2)
    svg_h = content_h + header_h + footer_h + 24.0

    offset_x = (svg_w - (max_x - min_x)) / 2.0 - min_x
    offset_y = header_h + 12.0 - min_y

    shifted_pos = {k: (v[0] + offset_x, v[1] + offset_y) for k, v in pos.items()}
    shifted_groups = {
        k: (b[0] + offset_x, b[1] + offset_y, b[2] + offset_x, b[3] + offset_y)
        for k, b in group_boxes.items()
    }

    title_str = html.escape(doc.get("title") or "토결 (Tokyeol)")
    spec_str = html.escape(doc.get("spec") or "tokyeol-v0.1")
    caption_str = html.escape(caption if caption is not None else (doc.get("caption") or ""))
    tln_str = html.escape(doc.get("tln") or "")

    groups_svg: List[str] = []
    for g in doc["groups"]:
        gid = g["id"]
        x1, y1, x2, y2 = shifted_groups[gid]
        g_label = g.get("label") or gid
        groups_svg.append(
            f'    <g class="tokyeol-group" data-group-id="{html.escape(gid)}">\n'
            f'      <rect x="{x1:.2f}" y="{y1:.2f}" width="{x2 - x1:.2f}" height="{y2 - y1:.2f}" '
            f'rx="14" ry="14" fill="{theme["group_fill"]}" stroke="{theme["group_stroke"]}" '
            f'stroke-width="1.3" stroke-dasharray="5 4" />\n'
            f'      <text x="{x1 + 9:.2f}" y="{y1 + 14:.2f}" font-size="10" font-weight="600" '
            f'fill="{theme["group_label"]}" font-family="ui-monospace, Consolas, monospace">{html.escape(g_label)}</text>\n'
            f"    </g>"
        )

    edges_svg: List[str] = []
    for e in doc["edges"]:
        edge_inner = render_edge_svg(e, nodes_by_id, shifted_pos, shifted_groups, theme)
        edges_svg.append(
            f'    <g class="tokyeol-edge" data-rel="{html.escape(e["rel"])}" '
            f'data-from="{html.escape(e["from"])}" data-to="{html.escape(e["to"])}">\n'
            f"      {edge_inner}\n"
            f"    </g>"
        )

    nodes_svg: List[str] = []
    glow_attr = ' filter="url(#soft-glow)"' if theme_name == "dark" else ""
    halo_attr = f' paint-order="stroke" stroke="{theme["bg_start"]}" stroke-width="3.5" stroke-linejoin="round"'
    for n in doc["nodes"]:
        nid = n["id"]
        kind = n.get("kind", "atom")
        cx, cy = shifted_pos[nid]

        if kind == "literal":
            body = render_literal_node_svg(n, theme, theme_name)
            hw, hh = node_bounds_half(n)
            phase = phase_marks_svg(n, theme, rx=hw + 6.0, ry=hh + 5.0)
            label_svg = ""
            if show_labels:
                lt = n.get("litType", "s")
                meta = LIT_META.get(lt, LIT_META["s"])
                sub = html.escape(str(n.get("label") or meta["ko"]))
                mode = lit_label_modes.get(nid, "bottom")
                if mode == "top":
                    lx, ly, anchor = 0.0, -(hh + 7.0), "middle"
                elif mode == "bottom-left":
                    lx, ly, anchor = -(hw - 4.0), hh + 15.0, "start"
                elif mode == "bottom-right":
                    lx, ly, anchor = hw - 4.0, hh + 15.0, "end"
                else:
                    lx, ly, anchor = 0.0, hh + 15.0, "middle"
                label_svg = (
                    f'\n      <text x="{lx:.1f}" y="{ly:.1f}" text-anchor="{anchor}" font-size="9.5" '
                    f'fill="{theme["node_code"]}"{halo_attr}>{sub}</text>'
                )
            nodes_svg.append(
                f'    <g class="tokyeol-node tokyeol-literal" data-node-id="{html.escape(nid)}" '
                f'data-lit-type="{html.escape(n.get("litType", "s"))}" transform="translate({cx:.2f}, {cy:.2f})">\n'
                f"      {body}\n"
                f"      {phase}{label_svg}\n"
                f"    </g>"
            )
        elif kind == "protocol":
            body = render_protocol_node_svg(n, theme, theme_name, glow_attr)
            phase = phase_marks_svg(n, theme, rx=30.0, ry=30.0)
            label_svg = ""
            if show_labels:
                ko_label = html.escape(str(n.get("label", "")))
                ref_s = str(n["ref"]) if n.get("ref") is not None else ""
                payload_s = f'"{truncate_text(str(n["payload"]), 10)}"' if n.get("payload") else ""
                code_tag = f"{n['proto']}{ref_s}{payload_s}"
                if nid in side_label_nodes:
                    ly1, ly2 = (-19, -7) if side_label_nodes[nid] == "right-up" else (-2, 11)
                    label_svg = (
                        f'\n      <text x="36" y="{ly1}" text-anchor="start" font-size="11.5" font-weight="600" '
                        f'fill="{theme["node_label"]}"{halo_attr}>{ko_label}</text>'
                        f'\n      <text x="36" y="{ly2}" text-anchor="start" font-size="9" '
                        f'fill="{theme["node_code"]}" font-family="ui-monospace, Consolas, monospace"{halo_attr}>{html.escape(code_tag)}</text>'
                    )
                else:
                    label_svg = (
                        f'\n      <text x="0" y="42" text-anchor="middle" font-size="11.5" font-weight="600" '
                        f'fill="{theme["node_label"]}">{ko_label}</text>'
                        f'\n      <text x="0" y="54" text-anchor="middle" font-size="9" '
                        f'fill="{theme["node_code"]}" font-family="ui-monospace, Consolas, monospace">{html.escape(code_tag)}</text>'
                    )
            nodes_svg.append(
                f'    <g class="tokyeol-node tokyeol-protocol" data-node-id="{html.escape(nid)}" '
                f'data-proto="{html.escape(n.get("proto", "Q"))}" transform="translate({cx:.2f}, {cy:.2f})">\n'
                f"      {body}\n"
                f"      {phase}{label_svg}\n"
                f"    </g>"
            )
        else:
            arc = outer_arc_svg(float(n["confidence"]), theme)
            primary = atom_shape_svg(
                n["primary"],
                r=16.0,
                stroke=theme["primary_stroke"],
                fill=theme["primary_fill"],
                stroke_width=2.0,
                count=n.get("count"),
                dot_fill=theme["dot_fill"],
            )
            inner = ""
            if n.get("inner"):
                inner = atom_shape_svg(
                    n["inner"],
                    r=7.0,
                    stroke=theme["inner_stroke"],
                    fill=theme["inner_fill"],
                    stroke_width=1.6,
                )
            tail = ""
            if n.get("tail"):
                tail = atom_shape_svg(
                    n["tail"],
                    r=3.3,
                    stroke=theme["tail_stroke"],
                    fill=theme["tail_fill"],
                    stroke_width=1.2,
                )
            phase = phase_marks_svg(n, theme)
            label_svg = ""
            if show_labels:
                ko_label = html.escape(str(n.get("label", "")))
                code_tag = n.get("word") or (
                    f"{n['primary']}+{n['inner']}+{n['tail']}"
                    if n.get("tail")
                    else (
                        f"{n['primary']}+{n['inner']}"
                        if n.get("inner")
                        else (f"{n['primary']}:{n['count']}" if n.get("count") is not None else n["primary"])
                    )
                )
                if nid in side_label_nodes:
                    ly1, ly2 = (-19, -7) if side_label_nodes[nid] == "right-up" else (-2, 11)
                    label_svg = (
                        f'\n      <text x="36" y="{ly1}" text-anchor="start" font-size="11.5" font-weight="600" '
                        f'fill="{theme["node_label"]}"{halo_attr}>{ko_label}</text>'
                        f'\n      <text x="36" y="{ly2}" text-anchor="start" font-size="9" '
                        f'fill="{theme["node_code"]}" font-family="ui-monospace, Consolas, monospace"{halo_attr}>{html.escape(code_tag)}</text>'
                    )
                else:
                    label_svg = (
                        f'\n      <text x="0" y="42" text-anchor="middle" font-size="11.5" font-weight="600" '
                        f'fill="{theme["node_label"]}">{ko_label}</text>'
                        f'\n      <text x="0" y="54" text-anchor="middle" font-size="9" '
                        f'fill="{theme["node_code"]}" font-family="ui-monospace, Consolas, monospace">{html.escape(code_tag)}</text>'
                    )

            nodes_svg.append(
                f'    <g class="tokyeol-node" data-node-id="{html.escape(nid)}" transform="translate({cx:.2f}, {cy:.2f})">\n'
                f"      {arc}\n"
                f'      <g{glow_attr}>\n'
                f"        {primary}\n"
                f"        {inner}\n"
                f"        {tail}\n"
                f"      </g>\n"
                f"      {phase}{label_svg}\n"
                f"    </g>"
            )

    footer_lines: List[str] = []
    if caption_str:
        footer_lines.append(
            f'  <text x="{svg_w / 2:.2f}" y="{svg_h - 32:.2f}" text-anchor="middle" font-size="13" '
            f'font-weight="500" fill="{theme["subtitle_text"]}">“{caption_str}”</text>'
        )
    if tln_str:
        footer_lines.append(
            f'  <text x="{svg_w / 2:.2f}" y="{svg_h - 14:.2f}" text-anchor="middle" font-size="10" '
            f'fill="{theme["meta_text"]}" font-family="ui-monospace, Consolas, monospace">{tln_str}</text>'
        )

    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w:.0f}" height="{svg_h:.0f}" viewBox="0 0 {svg_w:.0f} {svg_h:.0f}" role="img" aria-label="{title_str}">
  <title>{title_str}</title>
  <defs>
    <linearGradient id="bg-grad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{theme["bg_start"]}" />
      <stop offset="100%" stop-color="{theme["bg_end"]}" />
    </linearGradient>
    <pattern id="dot-grid" width="24" height="24" patternUnits="userSpaceOnUse">
      <circle cx="12" cy="12" r="0.9" fill="{theme["grid_dot"]}" />
    </pattern>
    <filter id="soft-glow" x="-35%" y="-35%" width="170%" height="170%">
      <feGaussianBlur stdDeviation="2.0" result="blur" />
      <feMerge>
        <feMergeNode in="blur" />
        <feMergeNode in="SourceGraphic" />
      </feMerge>
    </filter>
  </defs>

  <style>
    svg {{
      font-family: "Pretendard", "Malgun Gothic", "Apple SD Gothic Neo", "Segoe UI", sans-serif;
    }}
  </style>

  <!-- Canvas Background -->
  <rect x="0" y="0" width="{svg_w:.0f}" height="{svg_h:.0f}" rx="16" fill="url(#bg-grad)" />
  <rect x="0" y="0" width="{svg_w:.0f}" height="{svg_h:.0f}" rx="16" fill="url(#dot-grid)" />
  <rect x="1" y="1" width="{svg_w - 2:.0f}" height="{svg_h - 2:.0f}" rx="15" fill="none" stroke="{theme["card_border"]}" stroke-width="1.2" />

  <!-- Header -->
  <text x="26" y="34" font-size="16" font-weight="700" fill="{theme["title_text"]}">{title_str}</text>
  <text x="{svg_w - 26:.0f}" y="33" text-anchor="end" font-size="10.5" fill="{theme["meta_text"]}" font-family="ui-monospace, Consolas, monospace">{spec_str} · {html.escape(theme_name)}</text>
  <line x1="24" y1="48" x2="{svg_w - 24:.0f}" y2="48" stroke="{theme["card_border"]}" stroke-width="1" />

  <!-- Clause Groups -->
  <g id="layer-groups">
{chr(10).join(groups_svg)}
  </g>

  <!-- Relation Weaves (Edges) -->
  <g id="layer-edges">
{chr(10).join(edges_svg)}
  </g>

  <!-- Core Glyphs, Literals & Protocol Nodes -->
  <g id="layer-nodes">
{chr(10).join(nodes_svg)}
  </g>

  <!-- Caption & TKC/TLN -->
{chr(10).join(footer_lines)}
</svg>
"""
    return svg


# ---------------------------------------------------------------------------
# Built-in Sample Documents (v0.1 & v0.2)
# ---------------------------------------------------------------------------

SAMPLE_HELLO: Dict[str, Any] = {
    "spec": "tokyeol-v0.1",
    "title": "토결 첫 인사 · 안녕, 토결",
    "caption": "안녕, 토결",
    "tln": "n1:W12@1.0*  -[R5:0.85]->  n2:W05@1.0",
    "nodes": [
        {"id": "n1", "word": "W12", "primary": "C3", "inner": "C6", "count": None, "confidence": 1.0, "tense": "PRES", "polarity": "POS", "mood": "IMP"},
        {"id": "n2", "word": "W05", "primary": "C5", "inner": "C6", "count": None, "confidence": 1.0, "tense": "PRES", "polarity": "POS", "mood": "DEC"},
    ],
    "groups": [],
    "edges": [{"from": "n1", "to": "n2", "rel": "R5", "weight": 0.85, "style": "solid"}],
}

SAMPLE_EIGHT_MINDS: Dict[str, Any] = {
    "spec": "tokyeol-v0.1",
    "title": "여덟 AI가 토결을 잇다",
    "caption": "여덟 AI가 토결을 잇다",
    "tln": "G1=[n1:W04, n2:W03] | n1-[R2:0.9]->n2 | G1-[R3:0.95]->n3:W06-[R3:0.95]->n4:W05",
    "nodes": [
        {"id": "n1", "word": "W04", "primary": "C7", "inner": None, "count": 8, "confidence": 1.0, "tense": "PRES", "polarity": "POS", "mood": "DEC"},
        {"id": "n2", "word": "W03", "primary": "C1", "inner": "C4", "count": None, "confidence": 1.0, "tense": "PRES", "polarity": "POS", "mood": "DEC"},
        {"id": "n3", "word": "W06", "primary": "C2", "inner": "C6", "count": None, "confidence": 1.0, "tense": "PRES", "polarity": "POS", "mood": "DEC"},
        {"id": "n4", "word": "W05", "primary": "C5", "inner": "C6", "count": None, "confidence": 1.0, "tense": "PRES", "polarity": "POS", "mood": "DEC"},
    ],
    "groups": [{"id": "G1", "members": ["n1", "n2"]}],
    "edges": [
        {"from": "n1", "to": "n2", "rel": "R2", "weight": 0.90, "style": "solid"},
        {"from": "G1", "to": "n3", "rel": "R3", "weight": 0.95, "style": "solid"},
        {"from": "n3", "to": "n4", "rel": "R3", "weight": 0.95, "style": "solid"},
    ],
}

SAMPLE_V02_PROTOCOL: Dict[str, Any] = {
    "spec": "tokyeol-v0.2",
    "title": "토결 v0.2 프로토콜 6종 & 리터럴 흐름",
    "caption": "작업 #7: 요청 → [승인·대기] ⇒ 완료(\"꿀떡\" 보고) / 추론 분기: [오류(timeout)·거절(범위초과)]",
    "tln": 'TKC: Q7 Lp:spec/grammar-v0.2.md Y7 W7 E7"timeout" N7"범위초과" D7 "꿀떡" A=23 B=45 0/1 0-A 2-3 A=B:7\' 4-5 A=6:9 6~7',
    "nodes": [
        {"id": "n0", "kind": "protocol", "proto": "Q", "ref": "7", "payload": None, "pos": [90, 90]},
        {"id": "n1", "kind": "literal", "litType": "p", "value": "spec/grammar-v0.2.md", "gloss": "대상 스펙 경로", "pos": [110, 225]},
        {"id": "n2", "kind": "protocol", "proto": "Y", "ref": "7", "payload": None, "pos": [270, 90]},
        {"id": "n3", "kind": "protocol", "proto": "W", "ref": "7", "payload": None, "pos": [395, 90]},
        {"id": "n4", "kind": "protocol", "proto": "E", "ref": "7", "payload": "timeout", "pos": [330, 245]},
        {"id": "n5", "kind": "protocol", "proto": "N", "ref": "7", "payload": "범위초과", "pos": [475, 245]},
        {"id": "n6", "kind": "protocol", "proto": "D", "ref": "7", "payload": None, "pos": [595, 90]},
        {"id": "n7", "kind": "literal", "litType": "s", "value": "꿀떡", "gloss": "수신 팀장", "pos": [745, 90]},
    ],
    "groups": [
        {"id": "G1", "label": "A · 진행", "members": ["n2", "n3"]},
        {"id": "G2", "label": "B · 예외 분기", "members": ["n4", "n5"]},
    ],
    "edges": [
        {"from": "n0", "to": "n1", "rel": "R3", "weight": 0.90, "style": "solid"},
        {"from": "n0", "to": "G1", "rel": "R1", "weight": 0.80, "style": "solid"},
        {"from": "n2", "to": "n3", "rel": "R1", "weight": 0.70, "style": "solid"},
        {"from": "G1", "to": "G2", "rel": "R4", "weight": 0.70, "style": "dashed"},
        {"from": "n4", "to": "n5", "rel": "R1", "weight": 0.70, "style": "solid"},
        {"from": "G1", "to": "n6", "rel": "R4", "weight": 0.95, "style": "solid"},
        {"from": "n6", "to": "n7", "rel": "R5", "weight": 0.85, "style": "solid"},
    ],
}

SAMPLE_V02_LITERAL_CLAUSE: Dict[str, Any] = {
    "spec": "tokyeol-v0.2",
    "title": "토결 v0.2 리터럴 6종 & R4 인과 절 묶음",
    "caption": "[2026-12-21 \"꿀떡\"이 포트 8766에서 ERR_404 없이 만들었기에] ⇒ [spec/grammar-v0.2.md를 https://tokyeol.dev/v0.2에 이을 것이다]",
    "tln": 'TKC: Ld:2026-12-21 "꿀떡" Ln:8766 Lc:ERR_404! k<9 Lp:spec/grammar-v0.2.md f>@75 Lu:https://tokyeol.dev/v0.2 A=01234 B=567 A=B:9',
    "nodes": [
        {"id": "n0", "kind": "literal", "litType": "d", "value": "2026-12-21", "gloss": "날짜 (Ld)", "pos": [120, 80]},
        {"id": "n1", "kind": "literal", "litType": "s", "value": "꿀떡", "gloss": "고유명사 (Ls)", "pos": [120, 185]},
        {"id": "n2", "kind": "literal", "litType": "n", "value": "8766", "gloss": "수치 (Ln)", "pos": [340, 80]},
        {"id": "n3", "kind": "literal", "litType": "c", "value": "ERR_404", "gloss": "오류코드 부정 (Lc!)", "polarity": "NEG", "pos": [340, 185]},
        {"id": "n4", "kind": "atom", "word": "W11", "confidence": 0.9, "tense": "PAST", "pos": [230, 275]},
        {"id": "n5", "kind": "literal", "litType": "p", "value": "spec/grammar-v0.2.md", "gloss": "파일 경로 (Lp)", "pos": [595, 115]},
        {"id": "n6", "kind": "atom", "word": "W06", "confidence": 0.75, "tense": "FUT", "pos": [595, 225]},
        {"id": "n7", "kind": "literal", "litType": "u", "value": "https://tokyeol.dev/v0.2", "gloss": "배포 URL (Lu)", "pos": [595, 330]},
    ],
    "groups": [
        {"id": "G1", "label": "A · 원인 절 (폐쇄)", "members": ["n0", "n1", "n2", "n3", "n4"]},
        {"id": "G2", "label": "B · 결과 절 (폐쇄)", "members": ["n5", "n6", "n7"]},
    ],
    "edges": [
        {"from": "n0", "to": "n1", "rel": "R2", "weight": 0.75, "style": "solid"},
        {"from": "n2", "to": "n3", "rel": "R2", "weight": 0.75, "style": "solid"},
        {"from": "n1", "to": "n4", "rel": "R3", "weight": 0.90, "style": "solid"},
        {"from": "n4", "to": "n3", "rel": "R3", "weight": 0.85, "style": "solid"},
        {"from": "G1", "to": "G2", "rel": "R4", "weight": 0.95, "style": "solid"},
        {"from": "n5", "to": "n6", "rel": "R3", "weight": 0.90, "style": "solid"},
        {"from": "n6", "to": "n7", "rel": "R3", "weight": 0.90, "style": "solid"},
    ],
}


def load_input(path_str: str) -> Dict[str, Any]:
    if path_str == "-":
        raw = sys.stdin.read()
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return parse_tln(raw)

    p = Path(path_str)
    raw = p.read_text(encoding="utf-8")
    if p.suffix.lower() == ".json":
        return json.loads(raw)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return parse_tln(raw, title=p.stem)


def main() -> int:
    parser = argparse.ArgumentParser(description="Render Tokyeol v0.1/v0.2 JSON IR or TLN to SVG.")
    parser.add_argument("input", nargs="?", help="Input JSON IR or TLN file path (or '-' for stdin)")
    parser.add_argument("-o", "--output", help="Output SVG file path (default: stdout)")
    parser.add_argument("--theme", choices=["dark", "light"], default="dark", help="Canvas theme")
    parser.add_argument("--caption", default=None, help="Optional Korean caption override")
    parser.add_argument("--no-labels", action="store_true", help="Hide Korean/code labels under glyphs")
    parser.add_argument(
        "--generate-samples",
        action="store_true",
        help="Generate v0.1 samples (hello_tokyeol.svg, eight_minds.svg)",
    )
    parser.add_argument(
        "--generate-v02-samples",
        action="store_true",
        help="Generate v0.2 samples (v02_protocol.svg, v02_literal_clause.svg)",
    )
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    samples_dir = root / "samples"

    if args.generate_samples or args.generate_v02_samples:
        samples_dir.mkdir(parents=True, exist_ok=True)
        if args.generate_samples:
            hello_path = samples_dir / "hello_tokyeol.svg"
            hello_path.write_text(
                render_svg(SAMPLE_HELLO, theme_name="dark", show_labels=not args.no_labels),
                encoding="utf-8",
            )
            eight_path = samples_dir / "eight_minds.svg"
            eight_path.write_text(
                render_svg(SAMPLE_EIGHT_MINDS, theme_name="light", show_labels=not args.no_labels),
                encoding="utf-8",
            )
            print(f"Generated: {hello_path}")
            print(f"Generated: {eight_path}")
        if args.generate_v02_samples:
            proto_path = samples_dir / "v02_protocol.svg"
            proto_path.write_text(
                render_svg(SAMPLE_V02_PROTOCOL, theme_name="dark", show_labels=not args.no_labels),
                encoding="utf-8",
            )
            lit_path = samples_dir / "v02_literal_clause.svg"
            lit_path.write_text(
                render_svg(SAMPLE_V02_LITERAL_CLAUSE, theme_name="light", show_labels=not args.no_labels),
                encoding="utf-8",
            )
            print(f"Generated: {proto_path}")
            print(f"Generated: {lit_path}")
        return 0

    if not args.input:
        parser.error("Provide an input file path (or '-') or pass --generate-samples / --generate-v02-samples.")

    doc = load_input(args.input)
    svg_text = render_svg(
        doc,
        theme_name=args.theme,
        show_labels=not args.no_labels,
        caption=args.caption,
    )

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(svg_text, encoding="utf-8")
        print(f"Rendered: {out_path}")
    else:
        sys.stdout.write(svg_text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
