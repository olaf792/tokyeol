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
REL = dict(zip("R1 R2 R3 R4 R5".split(), "병렬 수식 행위 인과 공명".split()))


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
            + {"POS": "", "NEG": "!"}[n.get("polarity", "POS")]
            + {"DEC": "", "INT": "?", "IMP": "*"}[n.get("mood", "DEC")])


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
    if typ not in ("s", "n", "d", "p", "u", "c"):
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
    if code.count("+") == 2:
        base, tail = code.rsplit("+", 1)
        return PAIRS[base] + "+" + meaning(tail)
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
        if n.get("primary") == "C2" or n.get("word", "").split("+")[0] in ("C2", "W06", "W11"):
            acts.add(k)
    edges = doc.get("edges", [])
    for e in edges:
        if e["from"] not in scope or e["to"] not in scope or e["rel"] not in REL:
            raise ValueError("결선 참조 오류")
        if not .1 <= e.get("weight", .7) <= 1 or e.get("style", "solid") not in ("solid", "dashed"):
            raise ValueError("결선 속성 오류")
    for edge in edges:
        if edge["rel"] != "R4":
            continue
        for k in (edge["from"], edge["to"]):
            inside = scope[k]
            for e in edges:
                a, b = scope[e["from"]], scope[e["to"]]
                if e["rel"] == "R3" and (a | b) & acts and inside & (a | b):
                    if k in acts:
                        raise ValueError("ERR_BARE_ACT_CAUSE")
                    if k in groups and not (a | b) <= inside:
                        raise ValueError("ERR_OPEN_CLAUSE")
                if k in groups and e["rel"] == "R2" and b <= inside and not a <= inside:
                    raise ValueError("ERR_DANGLING_MOD")
    return nodes, groups, scope


def to_tkc(doc):
    check(doc)
    return encode.emit_tkc(doc)


def korean(doc):
    nodes, groups, scope = check(doc)
    edges = doc.get("edges", [])
    def links(rel):
        return [(e["from"], e["to"]) for e in edges if e["rel"] == rel]
    mods, actions = links("R2"), links("R3")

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
            base = token(nodes[k])
        prefix = []
        for a,b in mods:
            if b == k:
                w = sub(a)
                if w in ("너", "우리", "세계") and base != "여덟 AI":
                    w += "의"
                prefix.append("새로운" if w == "새로움" else w)
        return " ".join(prefix + [base])

    def clause(keys):
        for v in nodes:
            if v not in keys:
                continue
            n = nodes[v]
            subj = [a for a,b in actions if b == v and scope[a] <= keys]
            obj = [b for a,b in actions if a == v and scope[b] <= keys]
            if n.get("kind") == "protocol":
                return " ".join([phrase(v)] + [phrase(i) for i in obj])
            verb = token(n)
            if not verb.endswith("다") or not (subj or obj):
                continue
            flags = marks(n)
            stem = verb[:-1]
            if "!" in flags:
                stem += "지 않"
            if "<" in flags:
                stem = {"잇":"이었", "만들":"만들었", "보내":"보냈", "부르":"불렀"}.get(
                    stem, stem[:-1]+"했" if stem.endswith("하") else stem+"았")
            c = n.get("confidence", 1)
            if ">" in flags:
                if stem == "잇":
                    stem = "이을"
                elif stem.endswith("들"):
                    pass  # 만들다 → 만들 것이다
                elif particle(stem, "10") == "1":
                    stem += "을"
                else:
                    stem = stem[:-1] + chr(ord(stem[-1])+8)
                ending = "까?" if "?" in flags else "지도 모른다" if c < .5 else " 것이다"
            else:
                ending = "는가?" if "?" in flags else "자" if "*" in flags else "다"
            parts = []
            if c < 1:
                parts.append("모르겠지만" if c == 0 else "혹시" if c < .5 else "아마" if c < .75 else "거의 확실히")
            for args,pair in [(subj,"이가"), (obj,"을를")]:
                if args:
                    text = "와 ".join(map(phrase,args))
                    parts.append(text + particle(text,pair))
            parts.extend(phrase(a) for a,b in mods if b == v)
            return " ".join(parts + [stem + ending])
        return None

    def read(k):
        return clause(scope[k]) or phrase(k)
    if links("R4"):
        results = []
        for e in edges:
            if e["rel"] != "R4":
                continue
            a,b = e["from"], e["to"]
            cause = read(a)
            cause = cause[:-1]+"기" if cause.endswith("다") else cause
            prefix = "추론: " if e.get("style") == "dashed" else ""
            results.append(prefix + cause+" 때문에 "+read(b))
        return " / ".join(results)
    if len(edges) == 1 and links("R5"):
        a,b = links("R5")[0]
        return phrase(a)+", "+phrase(b)
    if (actions and not links("R5") and not links("R1")
            and sum(n.get("kind") == "protocol" or n.get("primary") == "C2"
                    for n in nodes.values()) == 1):
        result = clause(set(nodes))
        if result and all(any(k in scope[e["from"]] | scope[e["to"]] for e in edges) for k in nodes):
            return result
    used = set()
    out = []
    for e in edges:
        a,b = e["from"], e["to"]
        used.update(scope[a] | scope[b])
        out.append(f"{phrase(a)} → {phrase(b)} ({REL[e['rel']]})")
    out.extend(phrase(k) for k in nodes if k not in used)
    return " / ".join(out)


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
