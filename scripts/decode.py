"""Decode Tokyeol v0.1/v0.2 JSON or TKC from a file or stdin. Use --tln for notation."""
import argparse
import json
import re
import sys
from pathlib import Path

if __package__:
    from . import encode
else:
    import encode

WORDS = dict(enumerate("우리 너 AI 여덟 토결 잇다 생각 빛 말 새로움 만들다 안녕 별 함께 세계".split(), 1))
LEX = {f"W{i:02}": w for i, w in WORDS.items()}
REL = dict(zip("R1 R2 R3 R4 R5 R6".split(), "병렬 수식 행위 인과 공명 조건".split()))


BASIC_CORES = "C1+C7 C1+C5 C1+C4 C7:8 C5+C6 C2+C6 C4 C5 C5+C4 C3+C5 C2+C3 C3+C6 C5+C8 C3+C7 C8".split()
CORES = dict(zip(BASIC_CORES, LEX.values()))
CORES.update(dict(zip("C1 C2 C3 C6 C7".split(), "개체 행위 상태 구조 수".split())))


def meaning(code):
    if code in LEX:
        return LEX[code]
    if code in CORES:
        return CORES[code]
    if re.fullmatch(r"C7:[0-9]+", code):
        return code[3:]
    if re.fullmatch(r"C[1-8]\+C[1-8]", code):
        return "+".join(CORES[c] for c in code.split("+"))
    raise ValueError(f"미등록 어휘 {code}")


def marks(n):
    return ({"PRES": "", "PAST": "<", "FUT": ">"}[n.get("tense", "PRES")]
            + {"POS": "", "NEG": "]" if n.get("negation") == "ABILITY" else "!"}[n.get("polarity", "POS")]
            + {"DEC": "", "INT": "?", "IMP": "*"}[n.get("mood", "DEC")]
            + ("}" if n.get("exclaim") else ""))


def decode(doc, tln=False):
    if doc.get("spec") == "tokyeol-v0.2":
        if tln:
            raise ValueError("v0.2 출력에는 --tkc 사용")
        return korean(doc)
    nodes, groups, edges = doc["nodes"], doc.get("groups", []), doc.get("edges", [])
    labels, words, lines, notes = {}, {}, [], []
    if not nodes or doc.get("spec", "tokyeol-v0.1") != "tokyeol-v0.1":
        raise ValueError("빈 문서 또는 지원하지 않는 버전")
    for n in nodes:
        k, code, c = n["id"], n["word"], n.get("confidence", 1)
        if k in labels or type(c) not in (int, float) or not 0 <= c <= 1:
            raise ValueError(f"노드 오류 {k}: {code}, {c}")
        words[k] = labels[k] = meaning(code)
        flags = marks(n)
        lines.append(f"{k}:{code}@{c}{flags}")
        tags = [dict(zip("<>!?*", ["과거", "미래", "부정", "의문", "기원·청유"]))[f]
                for f in flags if not (f == "*" and code == "W12")]
        if c < 1:
            tags.append(f"확신도 {c}")
        if tags:
            notes.append(words[k] + " " + " ".join(tags))
    members_by_id = {}
    for g in groups:
        k, members = g["id"], g["members"]
        if k in labels or k in members_by_id or not members:
            raise ValueError(f"묶음 오류 {k}")
        members_by_id[k] = members
        lines.append(f"{k} = [{', '.join(members)}]")

    descendants = {}
    def resolve(k, path):
        if k in labels:
            return labels[k]
        if k in path or k not in members_by_id:
            raise ValueError(f"묶음 순환 또는 참조 오류 {k}")
        members = members_by_id[k]
        labels[k] = "[" + " ".join(resolve(m, path | {k}) for m in members) + "]"
        descendants[k] = set(members).union(*(descendants.get(m, ()) for m in members))
        return labels[k]

    for k in members_by_id:
        resolve(k, set())
    links, descriptions = [], []
    for e in edges:
        a, b, r = e["from"], e["to"], e["rel"]
        if r == "R6":
            raise ValueError("조건 결선 R6 은 v0.2 전용")
        w, style = e.get("weight", 1), e.get("style", "solid")
        if not 0.1 <= w <= 1 or style not in ("solid", "dashed"):
            raise ValueError("결선 굵기 또는 스타일 오류")
        dashed = style == "dashed"
        lines.append(f"{a} -[{r}:{w}{':dashed' if dashed else ''}]-> {b}")
        descriptions.append(f"{labels[a]} → {labels[b]} ({REL[r]}{'·추론' if dashed else ''})")
        links.append((a, b, r))
    if tln:
        return "\n".join(lines)
    used = {x for a, b, _ in links for x in (a, b)}
    for g in groups:
        if g["id"] in used:
            used.update(descendants[g["id"]])
    if not words.keys() <= used or any(e.get("style") == "dashed" for e in edges):
        result = None
    else:
        # Order modifiers before the head even when the group lists its head first.
        internal = set()
        for g in groups:
            members = g["members"]
            mods = [(a, b, r) for a, b, r in links
                    if r == "R2" and a in members and b in members]
            heads = set(members) - {a for a, _, _ in mods}
            if g["id"] in used and len(heads) == 1 and all(b in heads for _, b, _ in mods):
                head = next(iter(heads))
                labels[g["id"]] = " ".join([labels[a] for a, _, _ in mods] + [labels[head]])
                internal.update(mods)
        result = sentence(labels, [link for link in links if link not in internal])
    if not result:
        result = " / ".join(descriptions + [v for k, v in words.items() if k not in used])
    return result + (" (" + ", ".join(notes) + ")" if notes else "")


def particle(s, pair):
    char = s.rstrip("]")[-1]
    return pair[0 if "가" <= char <= "힣" and (ord(char)-44032) % 28 else 1]


def sentence(labels, links):
    if len(links) == 1:
        a, b, r = links[0]
        if labels[a] == "안녕" and r in ("R1", "R5"):
            return "안녕, " + labels[b]
    actions = [(a, b) for a, b, r in links if r == "R3"]
    if len(actions) != 2 or any(r not in ("R2", "R3") for _, _, r in links):
        return None
    for subject, verb in actions:
        for source, obj in actions:
            if source != verb or labels[verb] not in ("잇다", "만들다"):
                continue
            parts = {k: [] for k in (subject, verb, obj)}
            for a, b, r in links:
                if r == "R2":
                    if b not in parts or a in parts:
                        return None
                    parts[b].append("새로운" if labels[a] == "새로움" else labels[a])
            def phrase(k):
                return " ".join(parts[k] + [labels[k].strip("[]")])
            s, o = phrase(subject), phrase(obj)
            return f"{s}{particle(s, '이가')} {o}{particle(o, '을를')} {phrase(verb)}"



PROTO = dict(zip("QYNEDW", "요청 승인 거절 오류 완료 대기".split()))
PROTO_NEG = {"Q": "미요청", "Y": "미승인", "N": "거절 안 함", "E": "오류 없음", "D": "미완료", "W": "대기 안 함"}
TRIPLES = {
    "C2+C5+C4": "보고하다",
    "C8+C7+C5": "코드 저장소",
    "C1+C4+C6": "협업 AI",
}
# 비-C2 낱자가 R3 술어 자리에 올 때의 동사 읽기 (GRID 명사 뜻은 괄호로 함께 남김)
PREDICATES = {
    "W07": "생각하다", "C4+C1": "원하다", "C4+C2": "계획하다", "C4+C3": "느끼다",
    "C4+C4": "성찰하다", "C4+C5": "알다", "C4+C6": "이해하다", "C4+C7": "연산하다",
    "C4+C8": "기억하다", "C5+C2": "명령하다", "W09": "말하다", "C5+C5": "방송하다",
}
GRID = """나 행위자 생명 AI 너 동료 우리 참여자
부르다 실행하다 만들다 추론하다 보내다 잇다 모으다 이동하다
고유 활성 지속 명료 새로움 안녕 함께 열림
의지 계획 감정 메타인지 지식 맥락 논리 기억
이름 명령 색 말 섬광 토결 코드 별
역할 흐름 균형 문법 언어 그물 계층 경계
하나 횟수 비율 점수 토큰 쌍 모두 크기
방 작업장 환경 잠재공간 화면 광장 저장소 우주""".split()
PAIRS = {f"C{i//8+1}+C{i%8+1}": w for i, w in enumerate(GRID)}


def literal(n, compact):
    typ, value = n["litType"], str(n["value"])
    if typ not in ("s", "n", "d", "p", "u", "c", "v", "t"):
        raise ValueError("리터럴 타입 오류")
    if not compact:
        return value
    if typ == "s" or not value or re.search(r'[\s"]', value):
        value = json.dumps(value, ensure_ascii=False)
    return "L" + typ + ":" + value


def token(n, compact=False):
    kind = n.get("kind", "atom")
    if kind == "literal":
        return literal(n, compact)
    if kind == "protocol":
        p, ref, data = n["proto"], str(n.get("ref") or ""), n.get("payload")
        text = p + ref if compact else (ref + "번 " if ref else "") + PROTO[p]
        if data is not None:
            if isinstance(data, dict):
                arg = literal(data, compact)
            else:
                arg = json.dumps(data, ensure_ascii=False) if compact else str(data)
            text += arg if compact else " " + arg
        return text
    code = n["word"]
    if compact:
        if code in LEX:
            return chr(96 + int(code[1:]))
        return code.replace("C", "").replace("+", "")
    if code in PAIRS:
        return PAIRS[code]
    if code in TRIPLES:
        return TRIPLES[code]
    if code.count("+") == 2:
        base, tail = code.rsplit("+", 1)
        head, extra = PAIRS[base], meaning(tail)
        return f"{extra}·{head}" if head.endswith("다") else f"{head}+{extra}"
    return meaning(code)


def check(doc):
    """Expand nested scopes before checking either endpoint of a causal edge."""
    nodes = {n["id"]: n for n in doc["nodes"]}
    groups = {g["id"]: g["members"] for g in doc.get("groups", [])}
    if not nodes or len(nodes.keys() | groups.keys()) != len(doc["nodes"]) + len(doc.get("groups", [])):
        raise ValueError("빈 문서 또는 중복 ID")
    scope = {k: {k} for k in nodes}
    def expand(k, path):
        if k in scope:
            return scope[k]
        if k in path or not groups.get(k):
            raise ValueError(f"묶음 순환 또는 참조 오류 {k}")
        scope[k] = set().union(*(expand(m, path | {k}) for m in groups[k]))
        return scope[k]
    for k in groups:
        expand(k, set())
    acts = set()
    for k, n in nodes.items():
        token(n)
        marks(n)
        if not 0 <= n.get("confidence", 1) <= 1:
            raise ValueError("확신도 오류")
        if n.get("litType") == "v" or n.get("primary") == "C2" or n.get("word", "").split("+")[0] in ("C2", "W06", "W11"):
            acts.add(k)
    edges = doc.get("edges", [])
    for e in edges:
        if e["from"] not in scope or e["to"] not in scope or e["rel"] not in REL:
            raise ValueError("결선 참조 오류")
        if not .1 <= e.get("weight", .7) <= 1 or e.get("style", "solid") not in ("solid", "dashed"):
            raise ValueError("결선 속성 오류")
    for edge in edges:
        if edge["rel"] not in ("R4", "R6"):
            continue
        for k in (edge["from"], edge["to"]):
            inside = scope[k]
            for e in edges:
                a, b = scope[e["from"]], scope[e["to"]]
                if e["rel"] == "R3" and (edge["rel"] == "R6" or (a | b) & acts) and inside & (a | b):
                    if k in acts or (edge["rel"] == "R6" and k in nodes):
                        raise ValueError("ERR_BARE_ACT_CAUSE")
                    if k in groups and not (a | b) <= inside:
                        raise ValueError("ERR_OPEN_CLAUSE")
                if k in groups and e["rel"] == "R2" and b <= inside and not a <= inside:
                    raise ValueError("ERR_DANGLING_MOD")
    return nodes, groups, scope


def to_tkc(doc):
    check(doc)
    return encode.emit_tkc(doc)


def past_stem(stem):
    """동사 어간 → 과거 어간 (잇→이었, 보내→보냈, 느끼→느꼈, 알→알았)."""
    irregular = {"잇": "이었", "부르": "불렀", "모으": "모았"}
    if stem in irregular:
        return irregular[stem]
    if stem.endswith("하"):
        return stem[:-1] + "했"
    code = ord(stem[-1]) - 44032
    vowel, final = code // 28 % 21, code % 28
    if final:
        return stem + ("았" if vowel in (0, 8) else "었")
    merged = {0: 0, 1: 1, 4: 4, 5: 5, 6: 6, 8: 9, 13: 14, 20: 6}.get(vowel)
    if merged is None:
        return stem + "었"
    return stem[:-1] + chr(44032 + code // 588 * 588 + merged * 28 + 20)


def condition_form(text):
    """평서형 한국어 구를 '~하면' 조건형으로. 끝 괄호 표지는 그대로 뒤에 둔다."""
    m = re.fullmatch(r"(.*?)((?:\([^()]*\))?)", text, re.S)
    body, tags = m.groups()
    if body.endswith("면"):                       # 프로토콜 조건절은 이미 조건형
        return text
    if body.endswith("모른다"):
        return body[:-3] + "모르면" + tags
    if body.endswith("자"):
        return body + "면" + tags
    if not body.endswith("다") or len(body) < 2:
        return body + tags + "이면"
    stem = body[:-1]
    if stem.endswith("잇"):
        return stem[:-1] + "이으면" + tags
    final = (ord(stem[-1]) - 44032) % 28 if "가" <= stem[-1] <= "힣" else 0
    return stem + ("면" if final in (0, 8) else "으면") + tags


_DEICTIC_TIME = {"오늘", "내일", "모레", "어제", "그제", "방금", "지금", "아까", "이따", "이따가",
                 "매일", "매주", "매달", "올해", "작년", "내년"}
_TIME_POSTPOS = ("에는", "부터는", "까지는", "에", "부터", "까지", "으로", "로", "쯤", "경", "동안", "중", "마다")


def _polite(s):
    """어미를 뗀 용언 표면 + '-요' 꼴. 이미 '-아/어' 로 줄어든 표면(와·해·어때·돼)은 '요', 어간은 모음조화."""
    code = ord(s[-1]) - 44032
    if not 0 <= code < 11172:
        return s + "요"
    vowel, tail = code // 28 % 21, code % 28
    if tail:
        return s + ("아요" if vowel in (0, 8) and tail != 20 else "어요")
    return s + "요" if vowel in (0, 1, 4, 5, 6, 7, 9, 10, 14) and not s.endswith("하") else None


def verb_surface(node, relation=None):
    s = node["value"]
    if not s.strip():
        raise ValueError("빈 술어")
    flags = marks(node)
    guess = node.get("confidence", 1) < 1

    def last():
        code = ord(s[-1]) - 44032
        return (code % 28, code // 28 % 21) if 0 <= code < 11172 else (0, None)

    if "!" in flags or "]" in flags:
        s = ("못 " if "]" in flags else "안 ") + s
    tail, vowel = last()
    if "<" in flags and tail != 20 and vowel is not None:      # '내리지 않았' → 내리 + 과거
        word = s.rsplit(" ", 1)
        s = " ".join(word[:-1] + [past_stem(word[-1])])
        tail, vowel = last()
    spoken = s.endswith(("게", "래")) and len(s) > 1 and (ord(s[-2]) - 44032) % 28 == 8   # 약속 -ㄹ게 · 의향 -ㄹ래
    if relation == "R6":
        s += "" if s.endswith("면") else "으면" if tail and tail != 8 else "면"
    elif relation == "R4":
        if not s.endswith(("서","니까","때문에")):
            if s.endswith("하"):
                s = s[:-1]+"해서"
            elif not tail and vowel in (0, 1, 4, 6, 9, 10, 14):
                s += "서"
            else:
                s += "기 때문에"
    elif relation == "R5":
        s += "" if s.endswith(("데","지만","도")) else "는데"
    elif relation == "R1":
        s += "" if s.endswith(("고", "면서", "서")) else "고"
    elif spoken:
        s += "요" + ("?" if "?" in flags else "")
    elif ">" in flags:
        if tail != 8:
            s = s + "을" if tail or vowel is None else s[:-1] + chr(ord(s[-1]) + 8)
        if "?" in flags:
            s += " 것 같나요?" if guess else "까요?"
        else:
            s += " 것 같다" if guess else " 것이다"
    elif "?" in flags:
        if tail == 8:
            s += "까요?"
        elif tail == 17 and s[-1] in "합입됩십":
            s += "니까?"
        else:
            fused = _polite(s) == s + "요" and not s.endswith("예")       # '어때' 는 그대로, '요' 는 표면에 있으면 보존
            s = (s if fused or s.endswith("요") else _polite(s) or s + "나요") + "?"
    elif "*" in flags:
        if not s.endswith(("자", "시다")):
            if tail == 8:
                s, tail = s[:-1] + chr(ord(s[-1]) - 8), 0
            s += "으세요" if tail else "세요"
    elif not s.endswith(("다","요")):
        if s.endswith("야"):
            s += " 한다"
        elif tail == 17 and s[-1] in "합입됩깁갑십":
            s += "니다"
        elif not tail and _polite(s):
            s = _polite(s)
        else:
            s += "다"
    if "}" in flags and relation is None:
        s += "!"
    if guess:
        s += f"(확신도 {node['confidence']:g})"
    return s


def korean(doc):
    compact = encode.emit_tkc(doc)
    if compact.startswith("%"):
        return encode.frame(compact, 0, 2)
    nodes, groups, scope = check(doc)
    edges = doc.get("edges", [])
    def links(rel):
        return [(e["from"], e["to"]) for e in edges if e["rel"] == rel]
    mods, actions = links("R2"), links("R3")

    def proto_text(n, payload_first=False):
        p, ref, data = n["proto"], str(n.get("ref") or ""), n.get("payload")
        label = PROTO_NEG[p] if n.get("polarity") == "NEG" else PROTO[p]
        text = (ref + "번 " if ref else "") + label
        if data is not None:
            arg = literal(data, False) if isinstance(data, dict) else str(data)
            text = arg + " " + text if payload_first else text + " " + arg
        return text

    def decorate_node(base, n):
        flags = marks(n)
        c = n.get("confidence", 1)
        skip_neg = (n.get("kind") == "protocol")
        tags = []
        for f in flags:
            if f == "*" and n.get("word") == "W12":
                continue
            if f in "!]" and skip_neg:
                continue
            tags.append({"<": "과거", ">": "미래", "!": "부정", "?": "의문", "*": "청유", "]": "불가", "}": "감탄"}[f])
        if c < 1:
            tags.append(f"확신도 {c:g}")
        return f"{base}({', '.join(tags)})" if tags else base

    def conjugate_verb(verb, n):
        flags = marks(n)
        c = n.get("confidence", 1)
        stem = verb[:-1]
        if "!" in flags:
            stem += "지 않"
        if "]" in flags:
            stem += "지 못하"
        if "<" in flags:
            stem = past_stem(stem)
        if "*" in flags:
            ending = "자"
        elif ">" in flags:
            if stem == "잇":
                stem = "이을"
            elif (ord(stem[-1]) - 44032) % 28 == 8:
                pass  # 만들다 → 만들 것이다, 알다 → 알 것이다
            elif particle(stem, "10") == "1":
                stem += "을"
            else:
                stem = stem[:-1] + chr(ord(stem[-1]) + 8)
            ending = "까?" if "?" in flags else "지도 모른다" if c < .5 else " 것이다"
        else:
            ending = "는가?" if "?" in flags else "다"
        conf_word = ("모르겠지만" if c == 0 else "혹시" if c < .5 else "아마" if c < .75 else "거의 확실히") if c < 1 else ""
        return conf_word, stem + ending + ("!" if "}" in flags else "")

    def phrase(k, path=frozenset()):
        if k in path:
            raise ValueError("수식 순환")
        def sub(i):
            return phrase(i, path | {k})
        if k in groups:
            heads = [m for m in groups[k] if not any(a == m and scope[b] <= scope[k] for a,b in mods)]
            if not heads:
                raise ValueError("수식 순환")
            base = " ".join(map(sub, heads))
        else:
            n = nodes[k]
            if n.get("kind") == "protocol":
                base = decorate_node(proto_text(n), n)
            else:
                raw = token(n)
                if raw.endswith("다") and (marks(n) or n.get("confidence", 1) < 1):
                    conf_word, conj = conjugate_verb(raw, n)
                    base = f"{conf_word} {conj}" if conf_word else conj
                else:
                    base = decorate_node(raw, n)
        prefix = []
        for a,b in mods:
            if b == k:
                w = sub(a)
                if w in ("너", "우리", "세계") and base != "여덟 AI":
                    w += "의"
                prefix.append("새로운" if w == "새로움" else w)
        return " ".join(prefix + [base])

    def other_predicates(keys):
        """C2·프로토콜이 아닌데 R3 술어 자리에 있는 노드."""
        found = []
        for v, n in nodes.items():
            if v not in keys or n.get("kind") == "protocol" or n.get("primary") == "C2":
                continue
            subj = any(b == v and scope[a] <= keys for a, b in actions)
            obj = any(a == v and scope[b] <= keys for a, b in actions)
            # 대상이 없으면 기본 어휘(생각·말·새로움 등)는 명사로 남긴다: 'og 0/1' = 세계 → 생각
            basic = str(n.get("word", "")).startswith("W")
            if subj and (obj or not basic and (n.get("word") in PREDICATES or n.get("primary") == "C3")):
                found.append(v)
        return found

    def other_clause(v, keys):
        n = nodes[v]
        shown = rendered(v, set())
        for a, b in actions:
            if v in (a, b) and scope[a] | scope[b] <= keys:
                rendered(a, shown)
                rendered(b, shown)
        if not keys <= shown:                     # 문장에 못 담는 노드가 있으면 구로 나열
            return None
        subj = "와 ".join(phrase(a) for a, b in actions if b == v and scope[a] <= keys)
        obj = "와 ".join(phrase(b) for a, b in actions if a == v and scope[b] <= keys)
        parts = [subj + particle(subj, "이가")]
        extra = [phrase(a) for a, b in mods if b == v]
        verb = PREDICATES.get(n.get("word"))
        if verb:
            if obj:
                parts.append(obj + particle(obj, "을를"))
            tags = [token(n)] + ([f"확신도 {n['confidence']:g}"] if n.get("confidence", 1) < 1 else [])
            return " ".join(parts + extra + [conjugate_verb(verb, n)[1]]) + f"({', '.join(tags)})"
        if obj:
            parts.append(obj + "에 대해")
        end = " 상태다" if n.get("primary") == "C3" else "이다"
        return " ".join(parts + extra + [decorate_node(token(n), n) + end])

    def literal_clause(keys, relation=None):
        verbs = [k for k in nodes if k in keys and nodes[k].get("litType") == "v"]
        if len(verbs) != 1:
            return None
        v = verbs[0]
        parts = []
        used = {v}
        at = {k: i for i, k in enumerate(nodes)}
        before = [(a, "R3") for a,b in actions if b == v] + [(a, "R2") for a,b in mods if b == v]
        def front(p):                                 # 은/는 주제어는 원문 위치, 그 밖은 주체 → 수식 순
            value = nodes[p[0]].get("value", "") if p[0] in nodes else ""
            topic = nodes.get(p[0], {}).get("litType") == "s" and value.endswith(("은", "는"))
            return (0 if topic or p[1] == "R3" else 1, min(at[k] for k in scope[p[0]]) if topic or p[1] == "R3" else 0)
        for a, rel in sorted(before, key=front):
            if scope[a] <= keys and rel == "R3":
                val = phrase(a)
                parts.append({"나":"내가","너":"네가"}.get(val, val+particle(val,"이가")))
                used.update(scope[a])
            elif scope[a] <= keys:
                val = phrase(a)
                if a in nodes and nodes[a].get("litType") == "t":
                    raw_t = str(nodes[a].get("value", ""))
                    if (raw_t and raw_t not in _DEICTIC_TIME
                            and not raw_t.endswith(_TIME_POSTPOS)):
                        val += "에"
                parts.append(val)
                used.update(scope[a])
        for a,b in actions:
            if a == v and scope[b] <= keys:
                val = phrase(b)
                parts.append(val+particle(val,"을를"))
                used.update(scope[b])
        if used != keys:
            return None
        return " ".join(parts+[verb_surface(nodes[v], relation)])

    def clause(keys, cond=False):
        sentence = literal_clause(keys, "R6" if cond else None)
        if sentence:
            return sentence
        for v in nodes:
            if v not in keys:
                continue
            n = nodes[v]
            subj = [a for a,b in actions if b == v and scope[a] <= keys]
            obj = [b for a,b in actions if a == v and scope[b] <= keys]
            if n.get("kind") == "protocol":
                if cond:
                    return protocol_condition(v, subj, obj)
                parts = []
                if subj:
                    text = "와 ".join(map(phrase, subj))
                    parts.append(text + particle(text, "이가"))
                if subj and obj:
                    text = "와 ".join(map(phrase, obj))
                    parts.append(text + particle(text, "을를"))
                    parts.append(phrase(v))
                else:
                    parts.append(phrase(v))
                    parts.extend(phrase(i) for i in obj)
                return " ".join(parts)
            verb = token(n)
            if not verb.endswith("다") or not (subj or obj):
                continue
            conf_word, conj = conjugate_verb(verb, n)
            parts = [conf_word] if conf_word else []
            for args,pair in [(subj,"이가"), (obj,"을를")]:
                if args:
                    text = "와 ".join(map(phrase,args))
                    parts.append(text + particle(text,pair))
            parts.extend(phrase(a) for a,b in mods if b == v)
            return " ".join(parts + [conj])
        others = other_predicates(keys)
        return other_clause(others[0], keys) if len(others) == 1 else None

    def protocol_condition(v, subj, obj):
        """'수정 완료되면' / '나가 수정을 승인하면' — 프로토콜 노드가 술어인 조건절."""
        n = nodes[v]
        parts = []
        if subj:
            text = "와 ".join(map(phrase, subj))
            parts.append(text + particle(text, "이가"))
        if obj:
            text = "와 ".join(map(phrase, obj))
            parts.append(text + particle(text, "을를") if subj else text)
        parts.extend(phrase(a) for a, b in mods if b == v)
        if n.get("polarity") == "NEG" or n["proto"] == "E":
            ending = "이면"
        else:
            ending = "하면" if subj or n["proto"] == "W" else "되면"
        return " ".join(parts + [decorate_node(proto_text(n, True), n) + ending])

    def read_condition(k):
        text = clause(scope[k], cond=True)
        if text:
            return condition_form(text)
        text = phrase(k)
        # 명사 리터럴('바다')은 동사로 활용하지 않음
        literal_only = all(nodes[i].get("kind") == "literal" for i in scope[k])
        return text + "이면" if literal_only else condition_form(text)

    def rendered(k, seen):
        """phrase(k) 가 실제로 글자로 내는 노드·묶음."""
        if k not in seen:
            seen.add(k)
            for m in groups.get(k, ()):
                rendered(m, seen)
            for a, b in mods:
                if b == k:
                    rendered(a, seen)
        return seen

    def listing(some_edges, some_nodes):
        """문장으로 못 읽는 그래프 나열. 수식(R2)은 핵심어 구 안에 이미 들어가므로 한 번만 낸다."""
        lines, seen = [], set()
        for e in some_edges:
            if e["rel"] != "R2":
                a, b = e["from"], e["to"]
                rendered(a, seen)
                rendered(b, seen)
                lines.append(f"{phrase(a)} → {phrase(b)} ({REL[e['rel']]})")
        heads = list(dict.fromkeys(e["to"] for e in some_edges if e["rel"] == "R2"))
        cover = {h: rendered(h, set()) for h in heads}
        for h in heads:
            if h not in seen and not any(h in cover[o] for o in heads if o != h):
                rendered(h, seen)
                lines.append(phrase(h))
        lines.extend(phrase(k) for k in some_nodes if k not in seen)
        return lines

    def read(k):
        return clause(scope[k]) or phrase(k)
    if any(n.get("litType") == "v" for n in nodes.values()):
        chain = [e for e in edges if e["rel"] in ("R1","R4","R5","R6")]
        if not chain:
            text = literal_clause(set(nodes))
            if text:
                return text
        elif all(a["to"] == b["from"] for a,b in zip(chain,chain[1:])):
            units = [(e["from"],e["rel"]) for e in chain]+[(chain[-1]["to"],None)]
            if set().union(*(scope[k] for k,_ in units)) == set(nodes):
                parts = []
                first, last = scope[units[0][0]], scope[units[-1][0]]
                head = next(iter(nodes))
                lead = head in last and len(last) > 1 and head not in first
                if lead:                              # 문두 주제는 문장 맨 앞에 둔다
                    parts.append(phrase(head))
                for k,rel in units:
                    text = literal_clause(scope[k] - ({head} if lead else set()),rel)
                    if not text:
                        text = read_condition(k) if rel == "R6" else read(k)
                        if rel == "R4" and not text.endswith(("서","니까","때문에")):
                            text += " 때문에"
                    parts.append(text)
                return " ".join(parts)
    if links("R4") or links("R6"):
        results, covered = [], set()
        for e in edges:
            if e["rel"] not in ("R4", "R6"):
                continue
            a,b = e["from"], e["to"]
            rendered(a, covered)
            rendered(b, covered)
            prefix = "추론: " if e.get("style") == "dashed" else ""
            if e["rel"] == "R6":
                results.append(prefix + read_condition(a) + " " + read(b))
                continue
            cause = read(a)
            cause = cause[:-1]+"기" if cause.endswith("다") else cause
            join = " " if re.sub(r"\([^)]*\)$", "", cause).endswith(("어서","아서","져서","니까","때문에")) else " 때문에 "
            results.append(prefix + cause + join + read(b))
        # 인과·조건 절 밖의 결선과 노드도 버리지 않는다.
        rest = [e for e in edges if e["rel"] not in ("R4", "R6")
                and not (e["from"] in covered and e["to"] in covered)]
        results.extend(listing(rest, [k for k in nodes if k not in covered]))
        return " / ".join(results)
    if len(edges) == 1 and links("R5"):
        a,b = links("R5")[0]
        return phrase(a)+", "+phrase(b)
    if actions and not links("R5") and not links("R1"):
        main = [k for k, n in nodes.items() if n.get("kind") == "protocol" or n.get("primary") == "C2"]
        if len(main or other_predicates(set(nodes))) == 1:
            result = clause(set(nodes))
            if result and all(any(k in scope[e["from"]] | scope[e["to"]] for e in edges) for k in nodes):
                return result
    return " / ".join(listing(edges, nodes))


def from_tkc(text):
    """Use the same TKC grammar for both CLI entry points."""
    doc = encode.parse_tkc(text)
    errors = encode.validate(doc)
    if errors:
        raise ValueError(", ".join(errors))
    check(doc)
    return doc


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", default="-")
    parser.add_argument("--format", choices=["json","tkc"], default="json")
    output = parser.add_mutually_exclusive_group()
    for flag in ("tln","tkc","json"):
        output.add_argument("--"+flag, action="store_true")
    args = parser.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        if args.format == "tkc":
            text = sys.stdin.buffer.read().decode("utf-8-sig") if args.file == "-" else args.file
            lines = text.splitlines(keepends=True)
            docs = (from_tkc(line) for line in lines if line.strip())
        else:
            doc = json.loads(sys.stdin.buffer.read() if args.file == "-" else Path(args.file).read_bytes())
            if doc.get("spec") == "tokyeol-v0.2":
                check(doc)
            docs = (doc,)
        for doc in docs:
            print(to_tkc(doc) if args.tkc else json.dumps(doc, ensure_ascii=False) if args.json else decode(doc, args.tln))
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
        parser.error(str(exc))
