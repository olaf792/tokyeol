#!/usr/bin/env python3
"""토결(Tokyeol) 인코더 v0.2 — 한국어 문장 / TLN(v0.1) / TKC(v0.2) → JSON IR.

스키마: spec/format-v0.1.json (ko·tln 입력, spec=tokyeol-v0.1) · spec/format-v0.2.json (tkc 입력, spec=tokyeol-v0.2)

v0.2 사용 예:
  python scripts/encode.py --format tkc "dcfe A=01 0|1 A/2 2/3"
  python scripts/encode.py --format tkc --file in.tkc --emit json
  python scripts/encode.py "여덟 AI가 토결을 잇다" --emit tkc     # 한국어 → TKC 정규형
  python scripts/encode.py --tln ex.tln --emit tkc                # TLN → TKC
  절 완결성(grammar-v0.2.md 4절): TKC 입력은 위반 시 오류(exit 2), ko/tln 은 경고. --strict / --lenient 로 변경.

v0.1 사용 예:
  python scripts/encode.py "여덟 AI가 토결을 잇다"
  python scripts/encode.py "안녕, 토결" -o out.json
  python scripts/encode.py --tln samples/example.tln      # TLN 파일
  python scripts/encode.py --tln - < example.tln           # TLN 표준입력

한국어 입력은 v0.1 어휘(W01~W15)만 쓰는 단문용 규칙 파서다.
  - 조사: 이/가/은/는=주어, 을/를=대상, 의=관형(R2), 과/와/하고=나열(R1)
  - 체언 앞에 조사 없이 붙은 낱말 = 수식어(R2 → 머리말)
  - 연결형 동사(이어/잇고/만들어…) 절은 묶음 G# 으로 감싸 다음 동사에 R4(수단·원인)
  - 안녕 = 인사(mood IMP), 호격 상대 또는 주어에 R5
  - 시제: ~었/았다=PAST, ~ㄹ 것이다/거야=FUT, 않/아니=NEG, 끝 '?'=INT
  - 낱말 뒤 '@0.75' 로 확신도 지정 가능 (예: "토결@0.75은 별이다")
복잡한 문장은 TLN 으로 직접 적어 --tln 으로 넣는다.
"""
from __future__ import annotations

import argparse
import json
import re
import sys

SPEC = "tokyeol-v0.1"

# grammar-v0.1.md 3.2절 어휘표: id -> (gloss, primary, inner, count, pos)
LEXICON = {
    "W01": ("우리", "C1", "C7", None, "N"),
    "W02": ("너", "C1", "C5", None, "N"),
    "W03": ("AI", "C1", "C4", None, "N"),
    "W04": ("여덟", "C7", None, 8, "NUM"),
    "W05": ("토결", "C5", "C6", None, "N"),
    "W06": ("잇다", "C2", "C6", None, "V"),
    "W07": ("생각", "C4", None, None, "N"),
    "W08": ("빛", "C5", None, None, "N"),
    "W09": ("말", "C5", "C4", None, "N"),
    "W10": ("새로움", "C3", "C5", None, "N"),
    "W11": ("만들다", "C2", "C3", None, "V"),
    "W12": ("안녕", "C3", "C6", None, "INTJ"),
    "W13": ("별", "C5", "C8", None, "N"),
    "W14": ("함께", "C3", "C7", None, "ADV"),
    "W15": ("세계", "C8", None, None, "N"),
}

# 표면형 -> (어휘 ID, 품사 덮어쓰기, 동사 활용: final|conn|None, 시제)
SURFACE = {
    "우리": ("W01",), "너": ("W02",), "그대": ("W02",),
    "ai": ("W03",), "에이아이": ("W03",),
    "여덟": ("W04",), "8": ("W04",),
    "토결": ("W05",), "생각": ("W07",), "빛": ("W08",), "말": ("W09",),
    "새로움": ("W10",), "새로운": ("W10", "MOD"), "새": ("W10", "MOD"),
    "안녕": ("W12",), "별": ("W13",), "함께": ("W14",),
    "세계": ("W15",), "누리": ("W15",),
}
VERB_FORMS = {
    "W06": {"final": ["잇다", "잇는다", "잇습니다", "잇자", "이어요", "잇네"],
            "conn": ["이어", "이어서", "잇고", "잇기에", "잇기", "잇는", "이으며", "잇기때문에"],
            "past": ["이었다", "이었습니다", "이었어"]},
    "W11": {"final": ["만들다", "만든다", "만듭니다", "만들자", "만들어요", "만드네"],
            "conn": ["만들어", "만들어서", "만들고", "만들며", "만드는"],
            "past": ["만들었다", "만들었습니다", "만들었어"]},
}
for wid, forms in VERB_FORMS.items():
    for kind, lst in forms.items():
        for f in lst:
            SURFACE[f] = (wid, "V", "conn" if kind == "conn" else "final", "PAST" if kind == "past" else None)

PARTICLES = {  # 길이 긴 것부터 매칭
    "하고": "coord", "에서": "loc", "에게": "loc", "이": "subj", "가": "subj", "은": "subj", "는": "subj",
    "을": "obj", "를": "obj", "의": "gen", "과": "coord", "와": "coord", "도": "subj", "에": "loc",
}
FUT_WORDS = {"것이다", "거야", "것입니다", "것이야", "거다"}
NEG_WORDS = {"않는다", "않다", "않아", "아니다", "않습니다", "못한다"}
SKIP_WORDS = {"될", "된다", "되다", "이다", "입니다", "할", "하다", "한다"}

DEFAULT_W = {"R1": 0.8, "R2": 0.8, "R3": 0.9, "R4": 0.8, "R5": 0.7, "R6": 0.8}

TLN_NODE = re.compile(r"^([A-Za-z]\w*):(W\d{2}|C[1-8](?:\+C[1-8]|:\d+)?)"
                      r"(?:@(0(?:\.\d+)?|1(?:\.0+)?))?([<>])?([!\]])?([?*])?(})?$")
TLN_GROUP = re.compile(r"^(G\d+)\s*=\s*\[([^\]]*)\]$")
TLN_EDGE = re.compile(r"^([A-Za-z]\w*)\s*-\[(R[1-5])(?::([0-9.]+))?(?::(solid|dashed))?\]->\s*([A-Za-z]\w*)$")


class EncodeError(ValueError):
    pass


def make_node(nid, code, conf=1.0, tense="PRES", polarity="POS", mood="DEC"):
    if code in LEXICON:
        gloss, primary, inner, count, _ = LEXICON[code]
    else:
        m = re.fullmatch(r"(C[1-8])(?:\+(C[1-8])|:(\d+))?", code)
        if not m:
            raise EncodeError(f"알 수 없는 낱자 코드: {code}")
        primary, inner = m.group(1), m.group(2)
        count = int(m.group(3)) if m.group(3) else None
        gloss = None
    node = {"id": nid, "word": code, "primary": primary, "inner": inner, "count": count,
            "confidence": float(conf), "tense": tense, "polarity": polarity, "mood": mood}
    if gloss:
        node["gloss"] = gloss
    return node


# ---------------------------------------------------------------- TLN
def parse_tln(text: str, title: str | None = None) -> dict:
    doc = {"spec": SPEC, "title": title or "", "source": {"kind": "tln", "text": text.strip()},
           "nodes": [], "groups": [], "edges": []}
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if m := TLN_NODE.match(line):
            nid, code, conf, tense, neg, mood, exclaim = m.groups()
            doc["nodes"].append(make_node(
                nid, code, conf if conf is not None else 1.0,
                {"<": "PAST", ">": "FUT"}.get(tense, "PRES"), "NEG" if neg else "POS",
                {"?": "INT", "*": "IMP"}.get(mood, "DEC")))
            if neg == "]":
                doc["nodes"][-1]["negation"] = "ABILITY"
            if exclaim:
                doc["nodes"][-1]["exclaim"] = True
        elif m := TLN_GROUP.match(line):
            members = [s.strip() for s in m.group(2).split(",") if s.strip()]
            doc["groups"].append({"id": m.group(1), "members": members})
        elif m := TLN_EDGE.match(line):
            frm, rel, w, style, to = m.groups()
            doc["edges"].append({"from": frm, "to": to, "rel": rel,
                                 "weight": float(w) if w else 0.7, "style": style or "solid"})
        else:
            raise EncodeError(f"TLN {lineno}행 구문 오류: {raw.strip()}")
    return doc


# ---------------------------------------------------------------- 한국어 규칙 파서
def lex_token(tok: str):
    """토큰 -> dict(word, pos, vform, tense, particle, conf) 또는 기능어 표시."""
    conf = None
    if "@" in tok:
        tok, c = tok.split("@", 1)
        m = re.match(r"(0(?:\.\d+)?|1(?:\.0+)?)(.*)", c)
        if not m:
            raise EncodeError(f"확신도 표기 오류: {c}")
        conf, rest = float(m.group(1)), m.group(2)
        tok = tok + rest  # "토결@0.75은" -> "토결은"
    key = tok.lower()
    candidates = [(key, None)]
    for p in sorted(PARTICLES, key=len, reverse=True):
        if key.endswith(p) and len(key) > len(p):
            candidates.append((key[: -len(p)], PARTICLES[p]))
    for stem, particle in candidates:
        if stem in SURFACE:
            entry = SURFACE[stem]
            wid = entry[0]
            pos = entry[1] if len(entry) > 1 else LEXICON[wid][4]
            return {"word": wid, "pos": pos, "vform": entry[2] if len(entry) > 2 else None,
                    "tense": entry[3] if len(entry) > 3 else None, "particle": particle, "conf": conf}
    if key in FUT_WORDS:
        return {"func": "FUT"}
    if key in NEG_WORDS:
        return {"func": "NEG"}
    if key in SKIP_WORDS:
        return {"func": "SKIP"}
    raise EncodeError(f"v0.1 어휘에 없는 낱말: '{tok}' (TLN 으로 직접 적어 주세요)")


def parse_korean(text: str) -> dict:
    src = text.strip()
    compact = frame(src, 2, 0)
    if compact:
        return parse_tkc(compact)
    mood_final = "INT" if src.endswith("?") else None
    toks = re.findall(r"[^\s,.!?]+|[,]", src)
    items = []
    for t in toks:
        if t == ",":
            items.append({"func": "COMMA"})
        else:
            items.append(lex_token(t))

    nodes, groups, edges = [], [], []
    counter = {"n": 0, "g": 0}

    def new_node(it):
        counter["n"] += 1
        n = make_node(f"n{counter['n']}", it["word"], it["conf"] if it["conf"] is not None else 1.0,
                      it.get("tense") or "PRES")
        nodes.append(n)
        return n

    def new_group(members):
        counter["g"] += 1
        g = {"id": f"G{counter['g']}", "members": members}
        groups.append(g)
        return g["id"]

    def edge(frm, to, rel, style="solid"):
        edges.append({"from": frm, "to": to, "rel": rel, "weight": DEFAULT_W[rel], "style": style})

    greeting = None          # 안녕 노드
    pending_mods = []        # 조사 없는 수식어 노드 id
    pending_coord = []       # 과/와 로 나열 중인 머리말 id
    pending_gen = []         # 의 로 걸린 관형 id
    clause_subj, clause_objs, clause_advs, clause_nodes = [], [], [], []
    sentence_subj = None
    vocatives = []
    verbs = []               # (verb node, clause unit id)
    prev_clause_unit = None
    last_pred = None

    def close_phrase(head_id, members):
        """수식어·나열·관형을 머리말에 묶고, 의미 단위 id(노드 또는 묶음) 반환."""
        nonlocal pending_mods, pending_gen
        for m in pending_mods:
            edge(m, head_id, "R2")
        for g in pending_gen:
            edge(g, head_id, "R2")
        unit_members = list(dict.fromkeys(pending_mods + members))
        pending_mods, pending_gen = [], []
        return unit_members

    for it in items:
        f = it.get("func")
        if f == "COMMA":
            continue
        if f == "FUT" and last_pred:
            last_pred["tense"] = "FUT"
            continue
        if f == "NEG" and last_pred:
            last_pred["polarity"] = "NEG"
            continue
        if f:
            continue
        pos = it["pos"]
        if pos == "INTJ":
            greeting = new_node(it)
            greeting["mood"] = "IMP"
            continue
        node = new_node(it)
        clause_nodes.append(node["id"])
        if pos == "ADV":
            clause_advs.append(node["id"])
            continue
        if pos == "V":
            last_pred = node
            for a in clause_advs:
                edge(a, node["id"], "R2")
            for s in clause_subj:
                edge(s, node["id"], "R3")
            for o in clause_objs:
                edge(node["id"], o, "R3")
            if prev_clause_unit:
                edge(prev_clause_unit, node["id"], "R4")
                prev_clause_unit = None
            if it["vform"] == "conn":
                members = [m for m in clause_nodes]
                prev_clause_unit = new_group(members) if len(members) > 1 else node["id"]
            if clause_subj and sentence_subj is None:
                sentence_subj = clause_subj[0]
            verbs.append(node)
            clause_subj, clause_objs, clause_advs, clause_nodes = [], [], [], []
            continue
        # 체언·수사·관형
        particle = it["particle"]
        if pos in ("MOD", "NUM") or (particle is None and pos == "N"):
            pending_mods.append(node["id"])
            continue
        # 조사 달린 체언 = 구의 머리말
        head = node["id"]
        if particle == "coord":
            members = close_phrase(head, [head])
            pending_coord.append((head, members))
            continue
        if particle == "gen":
            close_phrase(head, [head])
            pending_gen.append(head)
            continue
        members = close_phrase(head, [head])
        if pending_coord:
            chain = [h for h, _ in pending_coord] + [head]
            for a, b in zip(chain, chain[1:]):
                edge(a, b, "R1")
            members = [m for _, ms in pending_coord for m in ms] + members
            pending_coord = []
        # 나열 구(과/와)는 늘 묶음. 수식어 딸린 주어구도 묶음(spec 예제 1), 대상은 머리말에 직접(spec 예제 2)
        coord = len(members) > 1 and any(e["rel"] == "R1" and e["to"] == head for e in edges)
        grouped = len(members) > 1 and (coord or particle == "subj")
        unit = new_group(members) if grouped else head
        if particle == "subj":
            clause_subj.append(unit)
        elif particle == "obj":
            clause_objs.append(unit)
        else:  # loc 등: v0.1 에 처소 관계가 없으므로 수식(R2)으로 근사
            clause_advs.append(unit)

    # 끝까지 조사 없이 남은 체언 = 호격(안녕, 토결) 또는 동사 없는 명사문
    if pending_mods:
        leftovers = pending_mods
        if len(leftovers) > 1:
            head = leftovers[-1]
            for m in leftovers[:-1]:
                edge(m, head, "R2")
            vocatives.append(new_group(leftovers))
        else:
            vocatives.append(leftovers[0])
        pending_mods = []
    if clause_subj and sentence_subj is None:
        sentence_subj = clause_subj[0]

    if greeting:
        target = (vocatives[0] if vocatives else sentence_subj)
        if target:
            edge(greeting["id"], target, "R5")
    if mood_final:
        tgt = last_pred or (nodes[-1] if nodes else None)
        if tgt:
            tgt["mood"] = "INT"

    return {"spec": SPEC, "title": src, "source": {"kind": "ko", "text": src},
            "nodes": nodes, "groups": groups, "edges": edges}



# ================================================================ v0.2: TKC (Tokyeol Compact)
SPEC_V2 = "tokyeol-v0.2"
TKC_LETTERS = "abcdefghijklmno"                      # a..o = W01..W15
LETTER2W = {ch: f"W{i + 1:02d}" for i, ch in enumerate(TKC_LETTERS)}
W2LETTER = {w: ch for ch, w in LETTER2W.items()}
GROUP_NAMES = "ABCFGHIJKLMOPRSTUVXZ"                 # Q Y N E D W 는 프로토콜 예약
PROTO_IDS = {"Q": "REQ", "Y": "ACK", "N": "REJ", "E": "ERR", "D": "DONE", "W": "WAIT"}
LIT_TYPES = {"s": "string", "n": "number", "d": "date", "p": "path", "u": "url", "c": "code",
             "v": "verb", "t": "time"}                        # v0.3
SIGIL2LIT = {"^": "v", "$": "t", "&": "n"}                    # v0.3.5 1글자 리터럴 접두어
LIT2SIGIL = {v: k for k, v in SIGIL2LIT.items()}
REL2SYM = {"R1": "-", "R2": "|", "R3": "/", "R4": "=", "R5": "~", "R6": "+"}
SYM2REL = {v: k for k, v in REL2SYM.items()}
TKC_DEFAULT_WEIGHT = 0.7

# grammar-v0.2.md 3.1절 8×8 의미 격자 (gloss 용)
GRID = {
    "11": "나", "12": "행위자", "13": "생명", "14": "AI", "15": "너", "16": "동료", "17": "우리", "18": "참여자",
    "21": "부르다", "22": "실행", "23": "만들다", "24": "추론하다", "25": "보내다", "26": "잇다", "27": "모으다", "28": "이동",
    "31": "고유", "32": "활성", "33": "지속", "34": "명료", "35": "새로움", "36": "안녕", "37": "함께", "38": "열림",
    "41": "의지", "42": "계획", "43": "감정", "44": "성찰", "45": "지식", "46": "맥락", "47": "논리", "48": "기억",
    "51": "이름", "52": "명령", "53": "색", "54": "말", "55": "방송", "56": "토결", "57": "코드", "58": "별",
    "61": "역할", "62": "흐름", "63": "균형", "64": "문법", "65": "언어", "66": "그물", "67": "계층", "68": "경계",
    "71": "하나", "72": "횟수", "73": "비율", "74": "점수", "75": "토큰", "76": "쌍", "77": "모두", "78": "크기",
    "81": "방", "82": "작업장", "83": "환경", "84": "잠재공간", "85": "화면", "86": "광장", "87": "저장소", "88": "우주",
}
# 조합 코드("C1+C4", "C4", "C7:8") -> 기본 어휘 ID
ATOM2W = {}
for _w, (_g, _p, _i, _c, _pos) in LEXICON.items():
    ATOM2W[f"{_p}:{_c}" if _c else (f"{_p}+{_i}" if _i else _p)] = _w

MODS_V02 = r"[<>!?*]*"
MODS = r"[<>!?*\]}]*"                                    # v0.3.5: ']' 못(능력 부정) · '}' 감탄
RE_TOKEN = re.compile(r'(?:"[^"]*"|[^\s;"])+')
RE_PACKED = re.compile(r"^(?:[a-o]" + MODS + r"(?:@\d+|\d)?)+$")
RE_PACKED_ITEM = re.compile(r"([a-o])(" + MODS + r")(@\d+|\d)?")
# 확신도: '@<숫자>' 정밀형, 또는 방위 표지(< > ! ? *) 바로 뒤의 숫자 1자리 (grammar-v0.2.md 2.3절, 모든 노드 종류)
CONF_V02 = r"(@\d+|(?<=[<>!?*])\d)?"
CONF = r"(@\d+|(?<=[<>!?*\]}])\d)?"
RE_NUMATOM = re.compile(r"^(7:\d+|[1-8]{1,3})(" + MODS + r")" + CONF + "$")
RE_LIT_Q = re.compile(r'^L([spnducvt]):"([^"]*)"(' + MODS + r")" + CONF + "$")
# 따옴표 없는 L*: 값은 v0.2 에서 ']'·'}' 로 끝날 수 있었으므로(URL 등) 새 표지를 읽지 않는다. 새 표지가 붙으면 따옴표로 출력한다.
RE_LIT = re.compile(r"^L([spnducvt]):(.+?)(" + MODS_V02 + r")" + CONF_V02 + "$")
RE_SIGIL_Q = re.compile(r'^([\^$&])"([^"]*)"(' + MODS + r")" + CONF + "$")
RE_SIGIL = re.compile(r"^([\^$&])(.+?)(" + MODS + r")" + CONF + "$")
RE_STR = re.compile(r'^"([^"]*)"(' + MODS + r")" + CONF + "$")
RE_BARE_STR = re.compile(r"^([가-힣][가-힣0-9_]*)(" + MODS + r")" + CONF + "$")
RE_PROTO = re.compile(r'^([QYNEDW])(\d*)(' + MODS + r')' + CONF + r'(?:"([^"]*)"|L([spnduc]):("[^"]*"|[^\s<>!?*@]+))?('
                      + MODS + r")" + CONF + "$")
RE_GROUP = re.compile(r"^([A-Z])=([0-9A-Z,]+)$")
# 결선: <출발><기호><도착>[축약굵기][:굵기]['] — 축약굵기(grammar-v0.2.md 2.5절 `A=B9'`)는 도착 바로 뒤 숫자 1자리
RE_EDGE = re.compile(r"^(\d+|[A-Z])([-|/=~+])(\d+|[A-Z])(\d*)(?::(\d+))?(')?$")


def _conf(s):
    """확신도 표기: '8' -> 0.8, '@25' / '25' -> 0.25 (정밀형은 소수점 아래 자리)."""
    if s is None or s == "":
        return 1.0
    s = s.lstrip("@")
    return float(s) / 10 if len(s) == 1 else float("0." + s)


def _weight(s):
    if not s:
        return TKC_DEFAULT_WEIGHT
    if s == "10":
        return 1.0
    return float(s) / 10 if len(s) == 1 else float("0." + s)


def _apply_mods(node, mods):
    for ch in mods or "":
        if ch == "<":
            node["tense"] = "PAST"
        elif ch == ">":
            node["tense"] = "FUT"
        elif ch == "!":
            node["polarity"] = "NEG"
        elif ch == "]":                                   # polarity 는 NEG 로 두어 v0.2 판독기도 부정으로 읽는다
            node["polarity"], node["negation"] = "NEG", "ABILITY"
        elif ch == "}":
            node["exclaim"] = True
        elif ch == "?":
            node["mood"] = "INT"
        elif ch == "*":
            node["mood"] = "IMP"
    return node


def _base(nid, kind):
    return {"id": nid, "kind": kind, "confidence": 1.0, "tense": "PRES", "polarity": "POS", "mood": "DEC"}


def atom_node(nid, code):
    """code: 'W05' | 'C2+C5+C4' | 'C4' | 'C7:12' 또는 TKC 숫자형 '254' / '7:12'."""
    if re.fullmatch(r"[1-8]{1,3}", code):
        code = "+".join("C" + d for d in code)
    elif re.fullmatch(r"7:\d+", code):
        code = "C" + code
    if code in ATOM2W:                                    # 기본 어휘 위치면 W 코드로 정규화
        code = ATOM2W[code]
    n = _base(nid, "atom")
    if code in LEXICON:
        gloss, primary, inner, count, _ = LEXICON[code]
        tail = None
    else:
        m = re.fullmatch(r"(C[1-8])(?:\+(C[1-8])(?:\+(C[1-8]))?|:(\d+))?", code)
        if not m:
            raise EncodeError(f"알 수 없는 낱자 코드: {code}")
        primary, inner, tail = m.group(1), m.group(2), m.group(3)
        count = int(m.group(4)) if m.group(4) else None
        key = primary[1] + (inner[1] if inner else "")
        gloss = GRID.get(key) if inner and not tail else None
        if tail and GRID.get(key):
            gloss = f"{GRID[key]}·{tail}"
        if count is not None:
            gloss = f"수{count}"
    n.update({"word": code, "primary": primary, "inner": inner, "count": count})
    if tail:
        n["tail"] = tail
    if gloss:
        n["gloss"] = gloss
    return n


# ---------------------------------------------------------------- v0.3: 암묵 결선
# 절 = [수식·주체...] Lv [대상...], 절 사이는 단독 기호(+ = ~ -). 둘 다 v0.2 에서는 구문 오류였으므로 기존 TKC 와 겹치지 않는다.
# 부사격 조사나 주제 은/는이 남은 Ls 는 주체일 수 없으므로 '|' 없이도 수식이다('경로'·'온도'처럼 겹치는 한 글자 로/도/만은 제외)
RE_ADVERBIAL = re.compile(r".(?:에|에서|에게|한테|부터|까지|으로|처럼|만큼)(?:는|도|만)?$")


def _topic(v):
    final = (ord(v[-2]) - 0xAC00) % 28 if len(v) > 1 and "가" <= v[-2] <= "힣" else -1
    return (v[-1:] == "은" and final > 0) or (v[-1:] == "는" and final == 0)


def _default_mod(n):
    """Lv 앞 노드의 기본 관계: 시각·수치·상태 낱자와 조사가 드러난 부사어·주제는 수식(R2), 나머지는 주체(R3)."""
    if n.get("litType") == "s" and (RE_ADVERBIAL.search(n["value"]) or _topic(n["value"])):
        return True
    return (n.get("litType") in ("t", "n", "d") if n.get("kind") == "literal"
            else n.get("kind") == "atom" and n.get("primary") == "C3")


def _fronted(clause, forced=()):
    first = clause[0] if clause else {}
    return (first.get("litType") == "s" and _topic(first["value"]) and first["id"] not in forced
            and any(n.get("litType") == "v" for n in clause)
            and any(n["id"] not in forced and not _default_mod(n)
                    for n in clause[1:[m.get("litType") for m in clause].index("v")]))


def _infer_edges(nodes, breaks, forced):
    def edge(a, b, rel):
        return {"from": a, "to": b, "rel": rel, "weight": TKC_DEFAULT_WEIGHT, "style": "solid"}

    bounds = [0] + [at for at, _ in breaks] + [len(nodes)]
    groups, edges, units = [], [], []
    # 문두 주제: 첫 절에 주체가 따로 있으면 맨 앞의 은/는 주제는 마지막 절의 것이다('원인은 [풀이 차서] 생긴 문제예요')
    head = nodes[:1] if breaks and _fronted(nodes[:breaks[0][0]], forced) else []
    for lo, hi in zip(bounds, bounds[1:]):
        clause = nodes[lo:hi]
        if head and lo == 0:
            clause = clause[1:]
        elif head and hi == len(nodes):
            clause = head + clause
        verbs = [n for n in clause if n.get("litType") == "v"]
        if not clause or len(verbs) > 1 or (len(clause) > 1 and not verbs):
            raise EncodeError("암묵 결선: 각 절은 노드 1개이거나 Lv 술어가 정확히 1개여야 함")
        before = True
        for n in clause:
            if verbs and n is verbs[0]:
                before = False
            elif verbs:
                v = verbs[0]["id"]
                if n["id"] in forced or (before and _default_mod(n)):
                    edges.append(edge(n["id"], v, "R2"))
                else:
                    edges.append(edge(n["id"], v, "R3") if before else edge(v, n["id"], "R3"))
        if breaks and len(clause) > 1:
            groups.append({"id": f"G{len(groups) + 1}", "members": [n["id"] for n in clause]})
            units.append(groups[-1]["id"])
        else:
            units.append(clause[0]["id"])
    for (_, sym), a, b in zip(breaks, units, units[1:]):
        edges.append(edge(a, b, SYM2REL[sym]))
    return groups, edges


def _implicit_form(doc):
    """암묵 결선으로 줄여 쓸 수 있으면 그 TKC, 아니면 None. 다시 파싱해 같은 IR 인지 확인한다."""
    nodes, edges = doc["nodes"], doc["edges"]
    if not edges or not any(n.get("litType") == "v" for n in nodes):
        return None
    pos = {n["id"]: i for i, n in enumerate(nodes)}
    members = {g["id"]: g["members"] for g in doc.get("groups", [])}
    links = {(e["from"], e["to"]): REL2SYM[e["rel"]] for e in edges if e["rel"] not in ("R2", "R3")}
    if any(m not in pos for ms in members.values() for m in ms):
        return None
    units = {u: sorted(pos[m] for m in members.get(u, [u])) for pair in links for u in pair}
    if not units:
        units = {"": list(range(len(nodes)))}
    last = max(units, key=lambda u: units[u][-1])
    front = len(units) > 1 and len(units[last]) > 1 and units[last][0] == 0 and units[last][1] != 1
    if front:
        units[last] = units[last][1:]
    order = sorted(units, key=lambda u: units[u])
    if front:
        units[order[0]] = [0] + units[order[0]]
    mods = {e["from"] for e in edges if e["rel"] == "R2"}
    out = []
    for prev, u in zip([None] + order, order):
        if prev is not None:
            if (prev, u) not in links:
                return None
            out.append(links[prev, u])
        seen_verb = False
        for i in units[u]:
            n = nodes[i]
            seen_verb |= n.get("litType") == "v"
            mark = n["id"] in mods and (seen_verb or not _default_mod(n))
            out.append(_emit_implicit_node(n) + ("|" if mark else ""))
    text = " ".join(out)
    try:
        return text if canonical(parse_tkc(text)) == canonical(doc) else None
    except EncodeError:
        return None


# Compact frame, expanded TKC, Korean surface. Slots are reversible.
# Use only whole-line matches so quoted strings remain opaque.
FRAMES = [
    ("%meet {day} {hour} {topic} *", "{day} Ln:{hour} {topic} 22>* 0|1 1|3 3/2", "{day} 오후 {hour}시에 {topic} 하자."),
    ("%free 865 866 ?", "865 866 38>? 0/2 2/1", "다들 시간 돼?"),
    ("%yes {day} {hour}", "Y {day} Ln:{hour} 1|2 0/2", "네, {day} 오후 {hour}시 좋습니다."),
    ("%join {topic} >", "11 867> {topic} 0/1 1/2", "저는 {topic}에 참석하겠습니다."),
    ("%fix {token} 868 871 ?", "{token} 868 871 872 873<? 0|1 1|2 2|3 4/3", "{token}이 만료돼도 자동 갱신이 안 되는 버그 고쳤어?"),
    ("%yet 872 !", "874 11 873<! 872 0|2 1/2 2/3", "아직 버그 수정을 못 했습니다."),
    ("%err {token} 868 871", "E {token} 868 871 1|2 2|3 3|0", "{token} 만료·자동 갱신 실패 오류입니다."),
    ("%done {work}+862", "D {work} 11 25> 862 A=01 B=234 0/1 2/3 3/4 A+B", "{work} 완료되면 보고를 보내겠습니다."),
    ("%if {work}+862", "{work} 11 25> 862 A=0 B=123 1/2 2/3 A+B", "{work}하면 보고를 보내겠습니다."),
    ("%eat {mealtime} {wh} ?", "a {mealtime} {wh} 885>? 1|3 0/3 3/2", "{mealtime} {wh} 먹을까?"),
    ("%want {food}", "11 41@75 {food} 0/1 1/2", "나는 {food}가 땡기는데."),
    ("%like {food} !", "851 852 {food} 0/1 1/2", "나도 {food} 좋아!"),
    ("%go {goact} *", "an 28>* {goact} 0/2 1|2 2/3", "같이 {goact} 가자."),
]
SLOTS = {
    "day": {"863":"내일","875":"오늘"},
    "topic": {"864":"배포 리뷰 회의","876":"회의"},
    "token": {"75":"토큰","877":"로그인 토큰"},
    "work": {"861":"수정","878":"배포"},
    "hour": {str(i):str(i) for i in range(1,13)},
    "mealtime": {"881":"오늘 저녁","882":"오늘 점심","883":"내일 점심"},
    "wh": {"884":"뭐"},
    "food": {"886":"김치찌개","887":"된장찌개","888":"파스타"},
    "goact": {"854":"먹으러","855":"마시러"},
}

def frame(text, source, target):
    for row in FRAMES:
        template = row[source]
        parts = re.split(r"({[a-z]+})", template)
        pattern = []
        maps = {}
        for part in parts:
            if not part.startswith("{"):
                pattern.append(re.escape(part))
                continue
            key = part[1:-1]
            values = SLOTS[key]
            maps[key] = {v:k for k,v in values.items()} if source == 2 else values
            pattern.append(f"(?P<{key}>" + "|".join(map(re.escape,maps[key])) + ")")
        match = re.fullmatch("".join(pattern), text)
        if match:
            args = match.groupdict()
            if (source == 2) != (target == 2):
                args = {k:maps[k][v] for k,v in args.items()}
            return row[target].format(**args)
    return None

def parse_tkc(text: str, title: str | None = None) -> dict:
    nodes, groups, edges = [], [], []
    breaks, forced, marked = [], set(), None              # v0.3 암묵 결선: 절 경계 · 수식 표지 '|'
    gmap = {}                                             # TKC 대문자 -> JSON 묶음 id

    def nid():
        return f"n{len(nodes)}"

    def ref(tok):
        if tok.isdigit():
            return f"n{int(tok)}"
        if tok not in gmap:
            raise EncodeError(f"선언되지 않은 묶음 참조: {tok}")
        return gmap[tok]

    body = "\n".join(l for l in text.splitlines() if not l.lstrip().startswith("#"))
    if body.strip().startswith("%"):
        body = frame(body.strip(), 0, 1) or body
    for tok in RE_TOKEN.findall(body):
        if marked is not None and len(nodes) != marked + 1:
            raise EncodeError("수식 표지 '|' 는 노드 하나에만 붙일 수 있음")
        marked = None
        if tok in ("+", "=", "~", "-"):
            breaks.append((len(nodes), tok))
            continue
        if len(tok) > 1 and tok.endswith("|"):
            tok, marked = tok[:-1], len(nodes)
            forced.add(f"n{marked}")
        if tok.startswith("L:"):
            tok = "Ls:" + tok[2:]
        if m := RE_LIT_Q.match(tok) or RE_LIT.match(tok):
            t, val, mods, c = m.groups()
            if m.re is RE_LIT and _underscored(t, val):
                val = val.replace("_", " ")
            n = _base(nid(), "literal")
            n.update({"litType": t, "value": val})
            n["confidence"] = _conf(c)
            nodes.append(_apply_mods(n, mods))
        elif m := RE_SIGIL_Q.match(tok) or RE_SIGIL.match(tok):
            sig, val, mods, c = m.groups()
            if m.re is RE_SIGIL and val.endswith(("］", "｝")):
                raise EncodeError("전각 방위 표지는 반각으로 변환하거나 값을 인용하세요")
            t = SIGIL2LIT[sig]
            if m.re is RE_SIGIL and _underscored(t, val):
                val = val.replace("_", " ")
            n = _base(nid(), "literal")
            n.update({"litType": t, "value": val})
            n["confidence"] = _conf(c)
            nodes.append(_apply_mods(n, mods))
        elif m := RE_STR.match(tok):
            val, mods, c = m.groups()
            n = _base(nid(), "literal")
            n.update({"litType": "s", "value": val})
            n["confidence"] = _conf(c)
            nodes.append(_apply_mods(n, mods))
        elif m := RE_BARE_STR.match(tok):
            val, mods, c = m.groups()
            val = val.replace("_", " ")
            n = _base(nid(), "literal")
            n.update({"litType": "s", "value": val})
            n["confidence"] = _conf(c)
            nodes.append(_apply_mods(n, mods))
        elif (m := RE_GROUP.match(tok)) and m.group(1) not in gmap and m.group(1) not in PROTO_IDS:
            name, rhs = m.groups()
            parts = rhs.split(",") if "," in rhs else list(rhs)
            gid = f"G{len(groups) + 1}"
            gmap[name] = gid
            groups.append({"id": gid, "members": [ref(p) for p in parts]})
        elif m := RE_EDGE.match(tok):
            frm, sym, to, abbrev, w, dashed = m.groups()
            if abbrev and w:
                raise EncodeError(f"축약 굵기와 ':굵기'를 함께 쓸 수 없음: {tok}")
            if abbrev and len(abbrev) != 1:
                raise EncodeError(f"축약 굵기는 숫자 1자리(1~9)만 허용, 두 자리 이상은 ':굵기' 사용: {tok}")
            edges.append({"from": ref(frm), "to": to if to.isdigit() else ref(to), "rel": SYM2REL[sym],
                          "weight": abbrev or w, "style": "dashed" if dashed else "solid", "_tok": tok,
                          "_abbrev": bool(abbrev)})
        elif m := RE_PROTO.match(tok):
            p, r, mods1, c1, s, lt, lv, mods2, c2 = m.groups()
            n = _base(nid(), "protocol")
            n.update({"proto": p, "ref": r or None, "payload": None})
            if s is not None:
                n["payload"], n["payloadType"] = s, "s"
            elif lt:
                n["payload"], n["payloadType"] = lv.strip('"'), lt
            n["confidence"] = _conf(c1 or c2)
            nodes.append(_apply_mods(n, (mods1 or "") + (mods2 or "")))
        elif m := RE_NUMATOM.match(tok):
            code, mods, c = m.groups()
            n = atom_node(nid(), code)
            n["confidence"] = _conf(c)
            nodes.append(_apply_mods(n, mods))
        elif RE_PACKED.match(tok):
            for lm in RE_PACKED_ITEM.finditer(tok):
                ch, mods, c = lm.groups()
                n = atom_node(nid(), LETTER2W[ch])
                n["confidence"] = _conf(c)
                nodes.append(_apply_mods(n, mods))
        else:
            raise EncodeError(f"TKC 구문 오류: {tok}")

    if marked is not None and len(nodes) != marked + 1:
        raise EncodeError("수식 표지 '|' 는 노드 하나에만 붙일 수 있음")
    verbs = sum(n.get("litType") == "v" for n in nodes)
    if breaks or forced:
        if edges or groups:
            raise EncodeError("암묵 결선(단독 결선 기호·'|' 표지)과 명시 결선·묶음은 한 줄에 섞을 수 없음")
        groups, edges = _infer_edges(nodes, breaks, forced)
        inferred = True
    elif verbs == 1 and not edges and not groups:
        groups, edges = _infer_edges(nodes, [], set())
        inferred = True
    else:
        inferred = False

    # 도착이 숫자인 결선: 노드 수가 10개 이하(번호가 모두 1자리)일 때만 '0|19' = 노드 1 + 축약 굵기 9 로 해석
    for e in ([] if inferred else edges):
        tok, w = e.pop("_tok"), e["weight"]
        if not e.pop("_abbrev") and isinstance(e["to"], str) and e["to"].isdigit():
            to = e["to"]
            if int(to) < len(nodes) or len(to) == 1:
                e["to"] = f"n{int(to)}"
            elif len(nodes) <= 10 and len(to) == 2 and int(to[0]) < len(nodes):
                if w:
                    raise EncodeError(f"축약 굵기와 ':굵기'를 함께 쓸 수 없음: {tok}")
                e["to"], w = f"n{to[0]}", to[1]
            else:
                raise EncodeError(f"결선 도착 번호 {to} 가 없는 노드이거나 축약 굵기로 모호함: {tok}")
        elif isinstance(e["to"], str) and e["to"].isdigit():
            e["to"] = f"n{int(e['to'])}"
        if w == "0" or (w and w.startswith("0") and len(w) == 1):
            raise EncodeError(f"굵기 0 은 허용 범위(0.1~1.0) 밖: {tok}")
        e["weight"] = _weight(w)
        if not 0.1 <= e["weight"] <= 1.0:
            raise EncodeError(f"굵기 범위(0.1~1.0) 밖: {tok}")
    return {"spec": SPEC_V2, "title": title or "", "source": {"kind": "tkc", "text": text.strip()},
            "nodes": nodes, "groups": groups, "edges": edges}


# ---------------------------------------------------------------- JSON IR -> TKC / TLN (정규 출력)
def _fmt_conf_digits(c):
    """0.8 -> '8', 0.25 -> '25', 0.0 -> '0' (1.0 미만 값 전용)."""
    return f"{c:.2f}"[2:].rstrip("0") or "0"


def _mods_of(n):
    s = {"PAST": "<", "FUT": ">"}.get(n.get("tense"), "")
    if n.get("polarity") == "NEG":
        s += "]" if n.get("negation") == "ABILITY" else "!"
    s += {"INT": "?", "IMP": "*"}.get(n.get("mood"), "")
    s += "}" if n.get("exclaim") else ""
    return s


def _underscored(t, v):
    """따옴표 없는 값의 '_' 를 공백으로 읽는 타입. Ln 은 v0.2 단위('3_items')와 구별하려고 한글 값만."""
    return t in ("v", "t") or (t == "n" and re.search(r"[가-힣]", v) is not None)


def _sigil_quote_needed(v, sig, tail=""):
    if v == "" or re.search(r'[\s;"@]', v):
        return True
    for suffix in ("", tail):
        m = RE_SIGIL.match(f"{sig}{v}{suffix}")
        if not m or m.group(2) != v:
            return True
    return False


def _emit_implicit_node(n):
    """암묵 결선 절 안의 노드 정규 출력: 한글 Ls(공백 0~1개)는 무따옴표 축약."""
    if n.get("kind") == "literal" and n.get("litType") == "s":
        v = str(n["value"])
        c = n.get("confidence", 1.0)
        mods = _mods_of(n)
        tail = mods + (f"@{_fmt_conf_digits(c)}" if c < 1.0 else "")
        if re.fullmatch(r"[가-힣][가-힣0-9 ]*", v) and v.count(" ") <= 1:
            body = v.replace(" ", "_")
            m = RE_BARE_STR.match(f"{body}{tail}")
            if m and m.group(1) == body:
                return f"{body}{tail}"
    return emit_tkc({"nodes": [n], "edges": []})


def _typed_literal(t, v, tail):
    """Ls 를 뺀 리터럴의 정규 표기. v0.3.5: Lv(^)·Lt($)·한글 Ln(&)은 1글자 접두어 + 스마트 '_' / 따옴표."""
    if t in LIT2SIGIL and (t != "n" or re.search(r"[가-힣]", v)):
        sig = LIT2SIGIL[t]
        if "_" not in v and v.count(" ") <= 1:
            body = v.replace(" ", "_")
            if not body.endswith(("］", "｝")) and not _sigil_quote_needed(body, sig, tail):
                return f"{sig}{body}"
        return f'{sig}"{v}"'
    quoted = _quote_needed(v, t, tail) or ("_" in v and _underscored(t, v))
    return f"L{t}:" + (f'"{v}"' if quoted else v)


def _quote_needed(v, t=None, tail=""):
    """따옴표 없이 쓰면 재입력 때 값이 달라지는지 검사(왕복 안정).
    t 가 주어지면 리터럴 토큰 `L<t>:<v><tail>` 을 실제로 다시 파싱해 값이 그대로인지 확인한다
    (예: 'https://example.org/?1' 은 '?1' 이 방위+확신도로 읽히므로 따옴표 필요)."""
    if v == "" or re.search(r'[\s;"]', v):
        return True
    if t is None:                                   # 프로토콜 페이로드: 비따옴표 형식 [^\s<>!?*@]+
        return bool(re.search(r"[<>!?*@]", v))
    if "@" in v:
        return True
    for suffix in ("", tail):                       # 값 단독으로도, 수식자를 붙여도 그대로여야 함
        m = RE_LIT.match(f"L{t}:{v}{suffix}")
        if not m or m.group(2) != v:
            return True
    return False


def emit_tkc(doc: dict) -> str:
    nodes = doc["nodes"]
    idx = {n["id"]: str(i) for i, n in enumerate(nodes)}
    out, packed = [], ""
    for n in nodes:
        kind = n.get("kind", "atom")
        c = n.get("confidence", 1.0)
        mods = _mods_of(n)
        if kind == "atom" and n["word"] in W2LETTER:
            tok = W2LETTER[n["word"]] + mods
            if c != 1.0:
                d = _fmt_conf_digits(c)
                tok += d if len(d) == 1 else "@" + d
            packed += tok
            continue
        if packed:
            out.append(packed)
            packed = ""
        conf = "" if c == 1.0 else "@" + _fmt_conf_digits(c)
        if kind == "atom":
            w = n["word"]
            if w in LEXICON:
                g, p, i, cnt, _ = LEXICON[w]
                w = f"{p}:{cnt}" if cnt else (f"{p}+{i}" if i else p)
            body = w.replace("C", "").replace("+", "")
            out.append(body + mods + conf)
        elif kind == "literal":
            v, t = n["value"], n["litType"]
            if '"' in v:
                raise EncodeError(f"리터럴 값에 큰따옴표 사용 불가: {v}")
            if t == "s":
                out.append(f'"{v}"' + mods + conf)
            else:
                out.append(_typed_literal(t, v, mods + conf) + mods + conf)
        elif kind == "protocol":
            tok = n["proto"] + (n.get("ref") or "")
            pl, pt = n.get("payload"), n.get("payloadType", "s")
            if pl is not None:
                quoted = _quote_needed(pl) or "]" in mods or "}" in mods
                tok += f'"{pl}"' if pt == "s" else f"L{pt}:" + (f'"{pl}"' if quoted else pl)
            out.append(tok + mods + conf)
        else:
            raise EncodeError(f"알 수 없는 node.kind: {kind}")
    if packed:
        out.append(packed)

    # 묶음: 중첩 묶음이 먼저 선언되도록 위상 정렬
    gdict = {g["id"]: g for g in doc.get("groups", [])}
    order, seen = [], set()

    def visit(gid, stack=()):
        if gid in seen:
            return
        if gid in stack:
            raise EncodeError(f"순환 묶음: {gid}")
        for m in gdict[gid]["members"]:
            if m in gdict:
                visit(m, stack + (gid,))
        seen.add(gid)
        order.append(gid)

    for g in doc.get("groups", []):
        visit(g["id"])
    if len(order) > len(GROUP_NAMES):
        raise EncodeError(f"TKC 묶음은 최대 {len(GROUP_NAMES)}개")
    for gid, name in zip(order, GROUP_NAMES):
        idx[gid] = name
    for gid in order:
        mem = [idx[m] for m in gdict[gid]["members"]]
        out.append(f"{idx[gid]}=" + ("," if any(len(x) > 1 for x in mem) else "").join(mem))
    for e in doc["edges"]:
        w = e.get("weight", 0.7)
        if abs(w - TKC_DEFAULT_WEIGHT) < 1e-9:
            ws = ""
        elif abs(w - 1.0) < 1e-9:
            ws = ":10"
        else:
            ws = ":" + _fmt_conf_digits(w)
        out.append(idx[e["from"]] + REL2SYM[e["rel"]] + idx[e["to"]] + ws
                   + ("'" if e.get("style") == "dashed" else ""))
    short = _implicit_form(doc)
    if short:
        return short
    full = " ".join(out)
    return frame(full, 1, 0) or full


def emit_tln(doc: dict) -> str:
    lines = []
    for n in doc["nodes"]:
        if n.get("kind", "atom") != "atom" or n.get("tail"):
            raise EncodeError(f"{n['id']}: TLN v0.1 은 리터럴·프로토콜·3원자 체인을 표기하지 못함")
        c = n.get("confidence", 1.0)
        lines.append(f"{n['id']}:{n['word']}" + ("" if c == 1.0 else f"@{c:g}") + _mods_of(n))
    for g in doc.get("groups", []):
        lines.append(f"{g['id']} = [{', '.join(g['members'])}]")
    for e in doc["edges"]:
        if e["rel"] == "R6":
            raise EncodeError("TLN v0.1 은 조건 결선 R6 을 표기하지 못함")
        extra = ("" if e["weight"] == 0.7 else f":{e['weight']:g}") + (":dashed" if e["style"] == "dashed" else "")
        lines.append(f"{e['from']} -[{e['rel']}{extra}]-> {e['to']}")
    return "\n".join(lines)


def canonical(doc: dict):
    """id 이름과 묶음 선언 순서를 무시한 구조 비교용 정규형."""
    pos = {n["id"]: i for i, n in enumerate(doc["nodes"])}
    gdict = {g["id"]: g for g in doc.get("groups", [])}
    sig = {}

    def s(x):
        if x in pos:
            return ("n", pos[x])
        if x not in sig:
            sig[x] = ("g", frozenset(s(m) for m in gdict[x]["members"]))
        return sig[x]

    keep = ("kind", "word", "litType", "value", "proto", "ref", "payload", "payloadType",
            "tense", "polarity", "mood", "negation", "exclaim")
    nodes = tuple(tuple((k, n.get(k)) for k in keep if n.get(k) is not None) + (("c", round(n.get("confidence", 1.0), 2)),)
                  for n in doc["nodes"])
    groups = frozenset(s(g) for g in gdict)
    edges = frozenset((s(e["from"]), e["rel"], s(e["to"]), round(e["weight"], 2), e["style"]) for e in doc["edges"])
    return nodes, groups, edges


# ---------------------------------------------------------------- 검증
def validate(doc: dict) -> list[str]:
    errs = []
    ids = [n["id"] for n in doc["nodes"]]
    gids = [g["id"] for g in doc.get("groups", [])]
    allids = ids + gids
    if len(set(allids)) != len(allids):
        errs.append("중복 id 존재")
    known = set(allids)
    for n in doc["nodes"]:
        if n.get("litType") in ("v", "t") and not (n.get("value") or "").strip():
            errs.append(f"{n['id']}: 빈 술어 또는 시각")
        if not 0.0 <= n["confidence"] <= 1.0:
            errs.append(f"{n['id']}: confidence 범위(0~1) 밖")
    for g in doc.get("groups", []):
        for m in g["members"]:
            if m not in known:
                errs.append(f"{g['id']}: 미정의 멤버 {m}")
    for e in doc["edges"]:
        for k in ("from", "to"):
            if e[k] not in known:
                errs.append(f"결선 {e['from']}->{e['to']}: 미정의 id {e[k]}")
        if not 0.1 <= e["weight"] <= 1.0:
            errs.append(f"결선 {e['from']}->{e['to']}: weight 범위(0.1~1.0) 밖")
    return errs


def check_clause_closure(doc: dict) -> list[str]:
    """grammar-v0.2.md 4절 절 완결성 규칙. 오류 문자열(코드 접두) 목록 반환."""
    nodes = {n["id"]: n for n in doc["nodes"]}
    gdict = {g["id"]: g for g in doc.get("groups", [])}
    edges = doc["edges"]
    def is_act(x):
        node = nodes.get(x, {})
        return node.get("litType") == "v" or node.get("primary") == "C2"
    r3 = lambda x: [e["to"] if e["from"] == x else e["from"] for e in edges
                    if e["rel"] == "R3" and x in (e["from"], e["to"])]
    r2_into = lambda x: [e["from"] for e in edges if e["rel"] == "R2" and e["to"] == x]

    def closure(gid, acc=None):
        acc = set() if acc is None else acc
        for m in gdict[gid]["members"]:
            if m not in acc:
                acc.add(m)
                if m in gdict:
                    closure(m, acc)
        return acc

    errs = []
    for e in edges:
        if e["rel"] not in ("R4", "R6"):
            continue
        rel = e["rel"]
        # R6(조건)은 프로토콜·비-C2 술어의 R3 성분까지 모두 닫혀야 한다. R4 는 기존 판정(C2 만) 유지.
        in_clause = is_act if rel == "R4" else (lambda x: bool(r3(x)))
        for end in (e["from"], e["to"]):
            if nodes.get(end, {}).get("litType") == "v" and r2_into(end):
                errs.append(f"ERR_OPEN_CLAUSE: {end} 수식어를 절에 포함하세요")
            if in_clause(end) and r3(end):
                errs.append(f"ERR_BARE_ACT_CAUSE: 행위 {end} 가 묶음 없이 {rel}({e['from']}->{e['to']}) 끝점에 직접 연결됨")
            if end not in gdict:
                continue
            S = closure(end) | {end}
            acts = {x for x in S if in_clause(x)}
            for x in S:
                acts.update(y for y in r3(x) if in_clause(y))
            for a in sorted(acts):
                need = {a, *r3(a)}
                need |= {m for y in list(need) for m in r2_into(y)}
                missing = sorted(need - S)
                if missing:
                    errs.append(f"ERR_OPEN_CLAUSE: {rel} 끝점 {end} 에 행위 {a} 의 절 성분 {missing} 이 빠짐")
            for x in sorted(S - {end}):
                out = sorted(set(r2_into(x)) - S)
                if out:
                    errs.append(f"ERR_DANGLING_MOD: {end} 내부 {x} 의 수식어 {out} 가 묶음 밖에 있음")
    return list(dict.fromkeys(errs))


def main(argv=None):
    ap = argparse.ArgumentParser(description="토결 인코더 v0.2 (한국어 / TLN / TKC → JSON IR, TKC·TLN 정규 출력)")
    ap.add_argument("text", nargs="?", help="입력 문장 (--format 에 따라 한국어·TLN·TKC)")
    ap.add_argument("--format", choices=["ko", "tln", "tkc"], default="ko", help="입력 형식 (기본 ko)")
    ap.add_argument("--file", metavar="FILE", help="입력 파일 ('-' = 표준입력), 형식은 --format")
    ap.add_argument("--tln", metavar="FILE", help="v0.1 호환: --format tln --file FILE 과 같음")
    ap.add_argument("--emit", choices=["json", "tkc", "tln"], default="json", help="출력 형식 (기본 json)")
    ap.add_argument("--title", help="제목")
    strict = ap.add_mutually_exclusive_group()
    strict.add_argument("--strict", action="store_true", help="절 완결성 위반을 오류로 처리 (TKC 입력은 기본)")
    strict.add_argument("--lenient", action="store_true", help="절 완결성 위반을 경고로만 출력")
    ap.add_argument("-o", "--output", help="출력 파일(생략 시 stdout)")
    a = ap.parse_args(argv)
    fmt, path = a.format, a.file
    if a.tln:
        fmt, path = "tln", a.tln
    try:
        if path:
            text = sys.stdin.read() if path == "-" else open(path, encoding="utf-8").read()
        elif a.text:
            text = a.text
        else:
            ap.error("문장 또는 --file/--tln 이 필요합니다")
        if fmt == "tln":
            doc = parse_tln(text, a.title)
        elif fmt == "tkc":
            doc = parse_tkc(text, a.title)
        else:
            doc = parse_korean(text)
            if a.title:
                doc["title"] = a.title
        errs = validate(doc)
        if errs:
            raise EncodeError("; ".join(errs))
        closure_errs = check_clause_closure(doc)
        if closure_errs:
            if a.strict or (fmt == "tkc" and not a.lenient):
                raise EncodeError("; ".join(closure_errs))
            for w in closure_errs:
                print(f"encode warning: {w}", file=sys.stderr)
        if a.emit == "tkc":
            out = emit_tkc(doc)
        elif a.emit == "tln":
            out = emit_tln(doc)
        else:
            out = json.dumps(doc, ensure_ascii=False, indent=2)
    except EncodeError as e:
        print(f"encode error: {e}", file=sys.stderr)
        return 2
    except OSError as e:
        print(f"encode error: {e}", file=sys.stderr)
        return 2
    if a.output:
        with open(a.output, "w", encoding="utf-8") as fh:
            fh.write(out + "\n")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
