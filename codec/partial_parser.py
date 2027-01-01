"""P0 Hybrid Partial Parser for Tokyeol v0.3.

General Korean grammar-based partial decomposition (no content-word dictionary,
no hardcoded test templates). Extracts grammatical pronouns, negation, tense/mood
markers, and simple clause connectors while keeping unregistered content spans
as exact-substring local literals.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field


# Sentence split: split on whitespace following . ? ! (protecting decimals/URLs/paths)
_SENT_SPLIT_RE = re.compile(r"(?<=[.?!])\s+")

# General Korean pronouns -> v0.2 atoms
_PRONOUNS = {
    "제가": "11", "내가": "11", "나는": "11", "저는": "11", "나도": "11", "저도": "11",
    "우리가": "a", "우리는": "a", "저희가": "a", "저희는": "a", "우리도": "a",
    "너는": "b", "너가": "b", "네가": "b", "당신은": "b", "당신이": "b",
}

# Basic v0.2 adverbs/function words already in W01-W15
_FUNC_ATOMS = {
    "함께": "n",
    "같이": "n",
}

# Negation standalone adverbs
_NEG_WORDS = {"못", "안"}

# Discourse filler words that can be dropped cleanly when other structure exists
_FILLERS = {"그럼", "그러면", "일단", "좀"}

# General Korean particles (longest first) for surface-preserving stem stripping
_PARTICLES = (
    "에서는", "으로는", "부터는", "까지는", "에게는", "한테는",
    "에서", "으로", "부터", "까지", "에게", "한테", "처럼", "만큼", "보다", "이랑",
    "은", "는", "이", "가", "을", "를", "에", "로", "도", "만", "의", "와", "과", "랑",
)

# Clause-level connective cues (1st-pass P0; expanded in Turn 2)
_COND_RE = re.compile(r"^(.+?)(?:이?면)$")
_CAUSE_RE = re.compile(r"^(.+?)(?:때문에|니까|어서|아서|여서|져서|차서)$")

# Predicate ending cues
_PAST_RE = re.compile(r"[았었였됐졌겼났쳤봤갔왔]")
_FUTURE_RE = re.compile(r"(?:ㄹ게요|을게요|게요|겠|을\s*것|ㄹ\s*것|예정)")
_QUEST_RE = re.compile(r"(?:\?$|까요|나요|래요|어때요|인가요|을까요|ㄹ까요)")
_IMP_RE = re.compile(r"(?:주실래요|주세요|세요|십시다|읍시다|ㅂ시다|하자)$")
_NEG_END_RE = re.compile(r"(?:않|없|못)")
_GUESS_RE = re.compile(r"(?:같아요|같습니다|것\s*같|듯)")

# Typed literal patterns (exact surface preservation for test_v01 compatibility)
_URL_RE = re.compile(r"^https?://[^\s\"]+$")
_DATE_RE = re.compile(r"^\d{4}-\d\d-\d\d$")
_NUM_RE = re.compile(r"^\d+(?:\.\d+)?[A-Za-z%]+$|^\d+(?:\.\d+)?$")
_PATH_RE = re.compile(r"^(?:[A-Za-z]:[\\/]|/|\.{1,2}/|[\w.-]+/)\S+$")


@dataclass
class ClauseInfo:
    subject: str | None = None
    modifiers: list[str] = field(default_factory=list)  # list of TKC node strings
    predicate: str | None = None                        # TKC node string (without marks)
    tense: str = ""                                     # "<", ">", ""
    neg: bool = False
    mood: str = ""                                      # "?", "*", ""
    conf: str = ""                                      # e.g. "@7"


def split_sentences(text: str) -> list[str]:
    """Split multi-sentence Korean text into trimmed single sentences."""
    s = (text or "").strip()
    if not s:
        return []
    raw_parts = _SENT_SPLIT_RE.split(s)
    merged: list[str] = []
    for part in raw_parts:
        part = part.strip()
        if not part:
            continue
        # Guard against splitting inside URLs or decimal/abbreviation tokens
        if merged and re.search(r"(?:https?://\S+|\d)$", merged[-1]):
            merged[-1] = merged[-1] + " " + part
        else:
            merged.append(part)
    return merged


def _strip_punct(tok: str) -> str:
    return tok.strip(".,?!~…\"'()[]{}")


def _has_batchim(ch: str) -> bool | None:
    if "가" <= ch <= "힣":
        return (ord(ch) - 0xAC00) % 28 != 0
    return None


def _strip_particle(word: str, next_word: str = "") -> str:
    """Strip one general Korean particle using phonology (batchim) and context."""
    clean = _strip_punct(word)
    if len(clean) < 2:
        return clean
    for p in _PARTICLES:
        if clean.endswith(p):
            stem = clean[:-len(p)]
            if len(p) == 1 and len(stem) < 2:
                continue
            if len(stem) < 1:
                continue
            b = _has_batchim(stem[-1])
            if p in ("이", "을", "은") and b is False:
                continue
            if p in ("가", "를", "는") and b is True:
                continue
            # Avoid splitting noun+이 modifying a following case-marked noun (e.g. '고양이 사진을')
            if p == "이" and next_word and any(_strip_punct(next_word).endswith(np) for np in ("을", "를", "에", "에서", "으로", "로")):
                continue
            return stem
    return clean


def _to_literal_node(span: str) -> str:
    """Convert an exact source span into a typed v0.2 literal token."""
    if _URL_RE.fullmatch(span):
        return f'Lu:"{span}"'
    if _DATE_RE.fullmatch(span):
        return f"Ld:{span}"
    if _NUM_RE.fullmatch(span):
        return f"Ln:{span}"
    if _PATH_RE.fullmatch(span):
        return f'Lp:"{span}"'
    return json.dumps(span, ensure_ascii=False)


def _extract_predicate_marks(pred_raw: str, full_text: str) -> tuple[str, bool, str, str]:
    """Extract (tense, neg, mood, conf) from predicate surface and sentence ending."""
    tense = ""
    neg = False
    mood = ""
    conf = ""

    clean = pred_raw.rstrip(".?!~")
    if _QUEST_RE.search(pred_raw) or full_text.rstrip().endswith("?"):
        mood = "?"
    if _IMP_RE.search(clean) and not mood:
        mood = "*"
    if _FUTURE_RE.search(clean) or _FUTURE_RE.search(full_text):
        tense = ">"
    elif _PAST_RE.search(clean):
        tense = "<"
    if _NEG_END_RE.search(clean):
        neg = True
    if _GUESS_RE.search(full_text):
        conf = "@7"
        if not tense:
            tense = ">"
    return tense, neg, mood, conf


def _attach_marks(node: str, tense: str, neg: bool, mood: str, conf: str) -> str:
    flags = tense + ("!" if neg else "") + mood
    if flags and conf:
        return f"{node}{flags}{conf}"
    if flags:
        return f"{node}{flags}"
    if conf:
        return f"{node}{conf}"
    return node


def _build_clause_nodes(tokens: list[str], full_text: str, clause_text: str | None = None) -> tuple[ClauseInfo, bool]:
    """Analyze a clause's whitespace tokens into (ClauseInfo, has_grammatical_cue)."""
    info = ClauseInfo()
    grammatical = False
    if not tokens:
        return info, False
    ctext = clause_text if clause_text is not None else full_text

    # Handle multi-word future/guess endings like "풀릴 것 같습니다" or "봐 주실래요"
    end_idx = len(tokens) - 1
    pred_span = _strip_punct(tokens[end_idx])
    if tokens[end_idx] != pred_span and tokens[end_idx][-1] in ".?!":
        grammatical = True
    if end_idx >= 1 and re.fullmatch(r"(?:될까요|주실래요|주세요|같습니다|같아요|있어요|없어요|해요|입니다)", pred_span):
        prev_clean = _strip_punct(tokens[end_idx - 1])
        combined = f"{prev_clean} {pred_span}"
        if combined in full_text:
            pred_span = combined
            end_idx -= 1
            grammatical = True
    if end_idx >= 1 and _strip_punct(tokens[end_idx]) == "것" and end_idx + 1 < len(tokens):
        prev_clean = _strip_punct(tokens[end_idx - 1])
        combined = f"{prev_clean} {pred_span}"
        if combined in full_text:
            pred_span = combined
            end_idx -= 1
            grammatical = True

    # Extract marks from the clause-local predicate phrase
    pred_probe = tokens[-1] if pred_span == _strip_punct(tokens[-1]) else pred_span + ("?" if ctext.rstrip().endswith("?") else "")
    tense, neg, mood, conf = _extract_predicate_marks(pred_probe, ctext)
    info.tense, info.neg, info.mood, info.conf = tense, neg, mood, conf
    if tense or neg or mood or conf:
        grammatical = True

    # Process preceding tokens
    content_buf: list[str] = []

    def flush_buf():
        if not content_buf:
            return
        merged = " ".join(content_buf)
        if merged in full_text:
            info.modifiers.append(_to_literal_node(merged))
        else:
            for item in content_buf:
                info.modifiers.append(_to_literal_node(item))
        content_buf.clear()

    for idx_t, tok in enumerate(tokens[:end_idx]):
        clean = _strip_punct(tok)
        if not clean:
            continue
        if clean in _PRONOUNS and info.subject is None:
            flush_buf()
            info.subject = _PRONOUNS[clean]
            grammatical = True
            continue
        if clean in _NEG_WORDS:
            flush_buf()
            info.neg = True
            grammatical = True
            continue
        if clean in _FUNC_ATOMS:
            flush_buf()
            info.modifiers.append(_FUNC_ATOMS[clean])
            grammatical = True
            continue
        if clean in _FILLERS:
            flush_buf()
            grammatical = True
            continue

        nxt = tokens[idx_t + 1] if idx_t + 1 < end_idx else ""
        stem = _strip_particle(clean, nxt)
        if stem != clean:
            grammatical = True
            if content_buf:
                candidate = " ".join(content_buf + [stem])
                if candidate in full_text:
                    info.modifiers.append(_to_literal_node(candidate))
                    content_buf.clear()
                    continue
                flush_buf()
            info.modifiers.append(_to_literal_node(stem))
        else:
            if _URL_RE.fullmatch(clean) or _DATE_RE.fullmatch(clean) or _PATH_RE.fullmatch(clean) or _NUM_RE.fullmatch(clean):
                flush_buf()
                info.modifiers.append(_to_literal_node(clean))
            else:
                content_buf.append(clean)

    flush_buf()
    if pred_span:
        info.predicate = _to_literal_node(pred_span)
    return info, grammatical


def _find_clause_split(tokens: list[str]) -> tuple[int, str] | None:
    """Find first simple conditional (+) or causal (=) connective boundary inside a sentence."""
    if len(tokens) < 2:
        return None
    for i in range(len(tokens) - 1):
        clean = _strip_punct(tokens[i])
        if len(clean) < 2:
            continue
        if _COND_RE.fullmatch(clean) and not clean.endswith("다면") and clean not in ("화면", "표면", "측면", "이면"):
            return i, "+"
        if _CAUSE_RE.fullmatch(clean) and clean not in ("문서", "순서", "부서", "비서"):
            return i, "="
    return None


def _emit_single_clause(info: ClauseInfo) -> str | None:
    """Emit valid v0.2 TKC for a single partially-decomposed clause."""
    nodes: list[str] = []
    edges: list[str] = []

    pred_node = info.predicate
    if not pred_node:
        return None
    pred_node = _attach_marks(pred_node, info.tense, info.neg, info.mood, info.conf)

    # Need at least one grammatical element (subject, modifier, or mark) to beat whole-Ls
    has_structure = bool(info.subject or info.modifiers or info.tense or info.neg or info.mood or info.conf)
    if not has_structure:
        return None

    if info.subject:
        nodes.append(info.subject)
    for m in info.modifiers:
        nodes.append(m)
    pred_idx = len(nodes)
    nodes.append(pred_node)

    # Connect modifiers and subject to predicate with R2 (|)
    # (Using R2 avoids R3 arrow-list fallback on Ls predicates until Turn 3 adds Lv)
    for idx in range(pred_idx):
        edges.append(f"{idx}|{pred_idx}")

    if not edges and len(nodes) == 1:
        # Single node with marks only — valid v0.2 TKC!
        return nodes[0]
    return " ".join(nodes + edges)


def _encode_v02_skeleton(text: str) -> str | None:
    """Attempt P0 partial grammatical decomposition on a single Korean sentence.

    Returns a valid v0.2 TKC string (not whole-Ls fallback), or None if no
    safe grammatical decomposition is possible.
    """
    s = (text or "").strip()
    if not s or any(c in s for c in '"\r\n'):
        return None
    tokens = s.split()
    if len(tokens) < 2:
        info, gram = _build_clause_nodes(tokens, s)
        if not (info.tense or info.neg or info.mood or info.conf):
            return None
        tkc = _emit_single_clause(info)
        return tkc if tkc and tkc != f'Ls:"{s}"' else None

    split = _find_clause_split(tokens)
    if split is not None:
        idx, rel = split
        left_tokens = tokens[:idx + 1]
        right_tokens = tokens[idx + 1:]
        left_info, _ = _build_clause_nodes(left_tokens, s, " ".join(left_tokens))
        right_info, _ = _build_clause_nodes(right_tokens, s, " ".join(right_tokens))
        if left_info.predicate and right_info.predicate:
            nodes: list[str] = []
            edges: list[str] = []

            def add_clause(ci: ClauseInfo) -> list[int]:
                idxs: list[int] = []
                if ci.subject:
                    idxs.append(len(nodes))
                    nodes.append(ci.subject)
                for m in ci.modifiers:
                    idxs.append(len(nodes))
                    nodes.append(m)
                p_idx = len(nodes)
                idxs.append(p_idx)
                nodes.append(_attach_marks(ci.predicate, ci.tense, ci.neg, ci.mood, ci.conf))
                for k in idxs[:-1]:
                    edges.append(f"{k}|{p_idx}")
                return idxs

            a_idxs = add_clause(left_info)
            b_idxs = add_clause(right_info)

            def fmt_group(name: str, idxs: list[int]) -> str:
                if len(nodes) >= 10 or any(i >= 10 for i in idxs):
                    return f"{name}=" + ",".join(str(i) for i in idxs)
                return f"{name}=" + "".join(str(i) for i in idxs)

            groups = [fmt_group("A", a_idxs), fmt_group("B", b_idxs)]
            edges.append(f"A{rel}B")
            return " ".join(nodes + groups + edges)

    info, gram = _build_clause_nodes(tokens, s)
    if not gram:
        return None
    tkc = _emit_single_clause(info)
    if not tkc or tkc.strip() == f'Ls:"{s}"':
        return None
    return tkc


# ======================================================================================
# v0.3 P0 절·복합문 분해 + P1 암묵 결선 방출
#   절   = [주체·수식...] Lv [대상...]      절 사이 = 단독 기호 + (조건) = (인과) ~ (대조·배경·양보) - (나열·순차)
# 아래 목록은 모두 닫힌 문법 부류(조사·어미·보조용언·시간 명사·단위)와, 그 어미와 글자가 겹치는 명사 예외다.
# ======================================================================================
_DISCOURSE = {"그럼", "그러면", "좀", "음", "아", "네"}                     # 뜻 손실이 작은 담화 표지: 생략
_NOT_CONNECTIVE = {"그래서", "따라서", "그러니까", "그런데", "하지만", "그렇지만", "그리고", "그래도", "한데"}
_MYEON_NOUN = ("화면", "표면", "측면", "장면", "국면", "정면", "단면", "도면", "냉면", "평면", "전면", "반면")
_SEO_NOUN = ("에서", "안내서", "소개서")
_GO_NOUN = ("보고", "광고", "재고", "경고", "신고", "창고", "사고", "참고", "최고", "원고", "금고", "냉장고",
            "예고", "권고", "중고", "피고", "다고", "라고", "자고", "냐고")
_EO_NOUN = ("언어", "국어", "영어", "단어", "한국어", "용어", "검색어")
_DO_LO_NOUN = ("온도", "속도", "강도", "정도", "지도", "제도", "용도", "빈도", "각도", "경로", "도로", "통로", "회로", "진로")
_AEO = set("해아어여와워져려겨켜쳐펴셔돼봐줘꿔춰둬써꺼떠")                   # '-아/어' 가 드러나는 끝 음절
_ADNOMINAL = re.compile(r"(?:던|(?:하|되|있|없|않|오|가)는|한|된)$")
_NOT_ADNOMINAL = ("또한", "제한", "권한", "기한", "무한", "최대한")
_TIME = re.compile(
    r"(?:오늘|내일|모레|어제|그제|그날|방금|지금|아까|이따가?|나중|오전|오후|새벽|아침|점심|저녁|밤|낮|정오|자정|주말|평일"
    r"|[월화수목금토일]요일|매일|매주|매달|올해|작년|내년|\d+(?:시|분|일|월|년|시간|주|초)(?:\s?반)?)"
    r"(?:쯤|경)?(에|에는|부터|까지|로|으로|은|는)?")
_DAYPART = {"새벽", "아침", "점심", "저녁", "밤", "낮", "주말", "평일"}
_TIME_LEAD = {"다음", "이번", "지난"}
_TIME_UNIT = re.compile(r"(?:주|달|해|번|분기|[월화수목금토일]요일)(에|에는|부터|까지|로|는)?")
_NUMERAL = re.compile(r"(?:한|두|세|네|다섯|여섯|일곱|여덟|아홉|열|열한|열두|몇|\d+)")
_CLOCK = re.compile(r"(?:시|분|시간|일|주|달|초)(?:쯤|경|정도)?(?:\s?반)?(에|에는|부터|까지|로|으로|은|는)?")
_COUNT = re.compile(r"(?:번|회|차례|개|명|건|배|가지|군데)(?:쯤|정도|째|이상|이하)?(으로|로|은|는|이|가|을|를|에|만)?")
_COUNT_TAIL = re.compile(r"(?:연속|이상|이하|정도)(으로|로|은|는|이|가|을|를|에)?")
_WHEN_NOUN = re.compile(r"(?:전|후|뒤|직전|직후|이전|이후|동안|중)(에|에는|까지|부터)?")
_DROP = ("에는", "에", "은", "는", "이", "가", "을", "를")                     # 결선·어순이 나타내므로 뗀다
_KEEP = ("에서는", "에게는", "한테는", "부터는", "까지는", "으로는", "에서", "에게", "한테", "부터", "까지", "으로", "로",
         "처럼", "만큼", "보다", "도", "만")                                  # 뜻이 달라지므로 리터럴에 남긴다


def _jong(ch: str) -> int:
    if not ch:
        return -1
    return (ord(ch) - 0xAC00) % 28 if "가" <= ch <= "힣" else -1


def _fused_aeo(s: str) -> bool:
    """끝 음절이 받침 없는 ㅏㅐㅓㅕㅘㅝ 인가 ('차서'의 '차', '늦어져서'의 '져')."""
    return bool(s) and _jong(s[-1]) == 0 and (ord(s[-1]) - 0xAC00) // 28 % 21 in (0, 1, 4, 6, 9, 14)


def _trim_eu(s: str) -> str:
    return s[:-1] if len(s) > 1 and s[-1] == "으" and _jong(s[-2]) > 0 else s


def _connective(tok: str, nxt: str) -> tuple[str, str] | None:
    """어절이 연결어미로 끝나면 (절 기호, 어미를 정리한 표면)."""
    t = _strip_punct(tok)
    if len(t) < 2 or t in _NOT_CONNECTIVE or t in _DISCOURSE:
        return None
    if t.endswith("면") and t != "라면" and not t.endswith(_MYEON_NOUN):
        return "+", _trim_eu(t[:-1])
    if t.endswith("니까") and len(t) > 2:
        return "=", _trim_eu(t[:-2])
    if t == "가서" or t.endswith("면서"):
        return "-", t
    if t.endswith("기에") and len(t) > 2 and _jong(t[-3]) == 20:
        return "=", t[:-2]
    if t.endswith("서") and not t.endswith(_SEO_NOUN) and _fused_aeo(t[:-1]):
        return "=", t[:-1]
    if t.endswith("는데") and len(t) > 2:
        return "~", t[:-2]
    if (t.endswith("데") and len(t) > 2 and _jong(t[-2]) == 4) or (t.endswith("지만") and len(t) > 2):
        return "~", t
    if t.endswith("도") and len(t) > 2 and t[-2] in _AEO and not t.endswith(tuple(n + "도" for n in _EO_NOUN)) \
            and not re.match(r"[되될돼됩된]|괜찮", nxt):
        return "~", t
    if t.endswith("고") and not t.endswith(_GO_NOUN) and not re.match(r"있|싶|계|말|나서", nxt):
        return "-", t[:-1]
    return None


def _joins(prev: str, cur: str) -> bool:
    """본용언 + 보조용언('옮겨도 될까요', '막아야 해요', '풀릴 것 같습니다')이면 한 술어로 묶는다."""
    if re.fullmatch(r"것.*|거(?:예요|에요|야|다|죠)?|겁니다|수[는가도]?", cur) and _jong(prev[-1]) in (4, 8):
        return True
    if prev in ("것", "거", "수"):
        return bool(re.match(r"[있없같]", cur))
    if prev.endswith("야"):
        return bool(re.match(r"[하해했합할돼되될됩됐]", cur))
    if prev.endswith("도") and len(prev) > 1 and _fused_aeo(prev[:-1]) and not prev.endswith("에서도"):
        return bool(re.match(r"[되될돼됩됐]|괜찮", cur))
    if prev.endswith("지") and len(prev) > 1:
        return bool(re.match(r"[않못말마]", cur))
    if prev.endswith("고"):
        return bool(re.match(r"[있싶계]", cur)) and not prev.endswith(_GO_NOUN)
    return (prev[-1] in _AEO and not prev.endswith(_EO_NOUN)
            and bool(re.match(r"[주줘줄줬드보봐볼봤버놓두둬]", cur)))


def _cut_ending(text: str, question: bool) -> tuple[str, str, str, str, bool]:
    """종결형 술어 → (표면, 시제, 서법, 확신도, 용언 여부). 표면은 항상 원문의 앞부분이다."""
    mood = "?" if question else ""
    m = re.fullmatch(r"(.+) (?:것|거) 같.*", text)
    if m and _jong(m[1][-1]) in (4, 8):
        return m[1], ">" if _jong(m[1][-1]) == 8 else "", mood, "@7", True
    m = re.fullmatch(r"(.+) (?:것|거|겁)(?:이|입|예|야|니).*", text)
    if m and _jong(m[1][-1]) == 8:
        return m[1], ">", mood, "", True
    m = re.fullmatch(r"(.+야) (?:해요?|합니다|한다|돼요?|됩니다|된다)", text)   # 의무는 '~야' 로 충분
    if m:
        return m[1], "", mood, "", True
    start = text.rfind(" ") + 1
    for i in range(len(text) - 1, start - 1, -1):
        if text[i] == "겠" and i > 0:
            return text[:i].rstrip(), ">", mood, "", True
        if _jong(text[i]) == 20 and text[i] not in "있겠":
            return text[:i + 1], "<", mood, "", True
    m = re.fullmatch(r"(.+?)(?:세요|십시오|시죠)", text)
    if m:
        return _trim_eu(m[1]), "", mood or "*", "", True
    if text.endswith("시다") and len(text) > 2 and _jong(text[-3]) == 17:
        return text, "", "*", "", True                        # 기본 '*' 는 '-세요'. 함께 하자는 꼴은 표면에 남긴다
    if re.search(r"[하가보두]자$", text):
        return text, "", "*", "", True
    m = re.fullmatch(r"(.+)(게|까|래)요?", text)
    if m and _jong(m[1][-1]) == 8:
        if m[2] == "까":
            return m[1], "", "?", "", True
        # 약속(-ㄹ게)·의향/요청(-ㄹ래)은 단순 미래·-ㄹ까와 뜻이 달라 표면에 남긴다
        return m[1] + m[2], "" if question else ">", mood, "", True
    for ending in ("습니다", "습니까"):
        if text.endswith(ending) and len(text) > 3:
            return text[:-3], "", "?" if ending == "습니까" else mood, "", True
    if re.search(r"니[다까]$", text) and len(text) > 2 and _jong(text[-3]) == 17:
        return text[:-2], "", "?" if text.endswith("까") else mood, "", True
    m = re.fullmatch(r"(.+?)(?:거든요|네요|군요|지요|나요|죠)", text)
    if m:
        return m[1], "", mood, "", True
    if re.search(r"[아어]요$", text) and len(text) > 2 and _jong(text[-3]) > 0:
        if question and _jong(text[-3]) == 8:                 # '열?' 은 '열까요?' 로 읽히므로 어미를 남긴다
            return text, "", mood, "", True
        return text[:-2], "", mood, "", True
    if text.endswith("요") and len(text) > 1:
        # 줄어든 꼴의 물음('어때요?')은 '요' 를 떼면 반말이 된다. '-예요?' 와 평서는 복원기가 '요' 를 채운다
        return text if question and not text.endswith("예요") else text[:-1], "", mood, "", True
    return text, "", mood, "", text.endswith("다") and len(text) > 1 and not text.endswith("바다")


def _predicate(words: list[str], value: str, final: bool, question: bool):
    """절 끝 용언구 → (시작 어절, 표면, 방위+확신도, 용언 여부)."""
    p = len(words) - 1
    while p > 0 and _joins(words[p - 1], words[p]):
        p -= 1
    text = " ".join(words[p:-1] + [value])
    neg = ""
    m = re.fullmatch(r"(.+)지(?:는|도)? ((?:않|못[하했할합한]).*)", text)
    body = m[2] if m else text
    if final:
        cut, tense, mood, conf, verbal = _cut_ending(body, question)
    else:
        past = _jong(body[-1]) == 20 and body[-1] not in "있겠"
        cut, tense, mood, conf, verbal = body, "<" if past else "", "", "", True
    if m:
        cut, neg, verbal = m[1], "]" if m[2][0] == "못" else "!", True
    return p, cut, (tense, neg, mood, conf), verbal


def _arguments(words: list[str]) -> tuple[list[tuple[str, str]], list[str]]:
    """용언 앞 어절 → [(역할, 표면)], 용언에 바로 이어진 조사 없는 어절."""
    chunks: list[tuple[str, str]] = []
    spans: list[int] = []                                  # chunk 별 시작 어절
    buf: list[str] = []
    start = 0

    def add(role, surface, at):
        chunks.append((role, surface))
        spans.append(at)

    def flush(role="mod"):
        nonlocal buf
        if buf:
            add(role, " ".join(buf), start)
            buf = []

    def extend_back(i):
        """관형절: 대명사 뒤의 앞 성분은 뒤 명사를 꾸미므로 한 덩어리로 되돌린다."""
        nonlocal buf, start
        at = start if buf else i
        while chunks and chunks[-1][0] not in ("atom", "topic"):
            chunks.pop()
            at = spans.pop()
        start, buf = at, words[at:i + 1]

    i, n = 0, len(words)
    while i < n:
        w = words[i]
        nxt = words[i + 1] if i + 1 < n else ""
        if w in _DISCOURSE:
            flush()
            i += 1
            continue
        if w in _PRONOUNS and not w.endswith("도"):
            flush()
            add("atom", _PRONOUNS[w], i)
            i += 1
            continue
        if w in _FUNC_ATOMS:
            flush()
            add("atom", _FUNC_ATOMS[w], i)
            i += 1
            continue
        # 시각·횟수: 이어지는 시간 어절을 한 덩어리로
        j, last, kind = i, None, None
        while j < n:
            a, b = words[j], words[j + 1] if j + 1 < n else ""
            if m := _TIME.fullmatch(a):
                step, kind = 1, "time"
            elif a in _TIME_LEAD and (m := _TIME_UNIT.fullmatch(b)):
                step, kind = 2, "time"
            elif _NUMERAL.fullmatch(a) and (m := _CLOCK.fullmatch(b)):
                step, kind = 2, "time"
            elif kind is None and _NUMERAL.fullmatch(a) and (m := _COUNT.fullmatch(b)):
                step, kind = 2, "num"
            elif kind is None and re.match(r"\d", a) and (m := re.fullmatch(r"\d+" + _COUNT.pattern, a)):
                step, kind = 1, "num"
            elif kind == "num" and not last[1] and (m := _COUNT_TAIL.fullmatch(a)):
                step = 1
            else:
                break
            j += step
            last = (j, m.groups()[-1])
            if last[1]:
                break
        if last and j == i + 1 and j < n and w in _DAYPART:   # '아침 산책' — 조사 없는 시간대는 뒤 명사를 꾸민다
            last = None
        if last and not (j < n and not last[1] and _WHEN_NOUN.fullmatch(words[j])):
            flush()
            surface = " ".join(words[i:j])
            part = last[1] or ""
            if part in ("에", "에는", "은", "는", "이", "가", "을", "를") or (kind == "num" and part in ("으로", "로")):
                surface = surface[:-len(part)]
            add(kind, surface, i)
            i = j
            continue
        if last:                                              # '30분 뒤에'
            flush()
            start, buf, i = i, words[i:j], j
            continue
        m = _WHEN_NOUN.fullmatch(w)
        if m and buf:
            if re.search(r"(?:기|[은한된])$", buf[-1]):
                extend_back(i)
            else:
                buf.append(w)
            surface = " ".join(buf)
            if m[1] in ("에", "에는"):
                surface = surface[:-len(m[1])]
            add("time", surface, start)
            buf = []
            i += 1
            continue
        if _ADNOMINAL.search(w) and not w.endswith(_NOT_ADNOMINAL) and nxt:
            extend_back(i)
            i += 1
            continue
        if _to_literal_node(w)[0] == "L" and not re.search(r"[가-힣]$", w):                     # URL·경로·날짜·수치는 타입을 살려 따로 둔다
            flush()
            add("mod", w, i)
            i += 1
            continue
        if not buf:
            start = i
        role = stem = None
        for p in _KEEP:
            if w.endswith(p) and len(w) > len(p) + (len(p) == 1) and not w.endswith(_DO_LO_NOUN):
                role, stem = "mod", w
                break
        if role is None:
            for p in _DROP:
                if not w.endswith(p) or len(w) == len(p):
                    continue
                s = w[:-len(p)]
                jong = _jong(s[-1])
                if (p in ("이", "을", "은") and jong == 0) or (p in ("가", "를", "는") and jong > 0):
                    break
                if len(s) == 1 and p in ("이", "가", "은", "는", "에") and nxt and not (buf and p == "이"):
                    break                                     # '휴가 신청' — 한 글자 어근은 용언 바로 앞에서만
                if w in ("마을", "가을", "노을", "많이", "같이", "높이", "깊이"):
                    break
                if p == "이" and re.search(r"[을를]$", nxt):
                    break                                     # '고양이 사진을'
                role = {"이": "subj", "가": "subj", "을": "obj", "를": "obj", "은": "topic", "는": "topic"}.get(p, "mod")
                stem = w if role in ("topic", "mod") else s    # 은/는·에 는 남겨 수식임을 드러낸다
                break
        if role:
            buf.append(stem)
            flush(role)
        else:
            buf.append(w)
        i += 1
    return chunks, buf


# 조사가 표면에 남아 있어 '|' 없이도 수식으로 읽히는 부사어 (encode.RE_ADVERBIAL 과 같은 규칙)
_ADVERBIAL = re.compile(r".(?:에|에서|에게|한테|부터|까지|으로|처럼|만큼)(?:는|도|만)?$")


_KIND_SIGIL = {"Lv": "^", "Lt": "$", "Ln": "&"}


def _typed(kind: str, surface: str) -> str:
    """v0.3.5: Lv(^)·Lt($)·한글 Ln(&)은 1글자 접두어. 공백 0~1개는 '_', 2개 이상·기호는 따옴표."""
    sig = _KIND_SIGIL.get(kind)
    use_sigil = sig is not None and (kind != "Ln" or re.search(r"[가-힣]", surface))
    pfx = sig if use_sigil else f"{kind}:"
    plain = re.fullmatch(r"[가-힣A-Za-z0-9 ]+", surface) and surface.count(" ") <= 1 and (kind != "Ln" or re.search(r"[가-힣]", surface))
    return pfx + (surface.replace(" ", "_") if plain else f'"{surface}"')


def _node(role: str, surface: str) -> str:
    if role == "atom":
        return surface
    lit = _to_literal_node(surface)
    if role in ("time", "num") and lit.startswith('"'):
        return _typed("Lt" if role == "time" else "Ln", surface)
    if lit.startswith('"') and re.fullmatch(r"[가-힣][가-힣0-9 ]*", surface) and surface.count(" ") <= 1:
        lit = surface.replace(" ", "_")
    mark = role == "mod" and not lit.startswith(("Ln:", "Ld:", "&")) and not ((lit[0] == '"' or "가" <= lit[0] <= "힣") and _ADVERBIAL.search(surface))
    return lit + ("|" if mark else "")


def encode_partial(text: str) -> str | None:
    """한 문장 → v0.3 암묵 결선 TKC. 용언을 못 찾으면 v0.2 골격, 그것도 안 되면 None."""
    return _encode_clauses((text or "").strip()) or _encode_v02_skeleton(text)


def _encode_clauses(s: str) -> str | None:
    if not s or any(c in s for c in '"\r\n'):
        return None
    words = [_strip_punct(w) for w in s.split()]
    if not all(words):
        return None
    question = s.endswith("?")
    segments, begin = [], 0                                   # (어절들, 어미 정리한 끝 표면, 뒤 기호)
    for i, w in enumerate(words[:-1]):
        if w == "때문에" and i > begin:
            prev = words[i - 1]
            reason = prev.endswith("기") and (_jong(prev[-2:-1]) == 20 or prev.endswith(("하기", "되기", "있기", "없기", "이기")))
            segments.append((words[begin:i], prev[:-1], "=") if reason else (words[begin:i], None, "="))
            begin = i + 1
            continue
        found = _connective(w, words[i + 1])
        if found:
            segments.append((words[begin:i + 1], found[1], found[0]))
            begin = i + 1
    segments.append((words[begin:], words[-1], ""))

    clauses, carried = [], []
    for k, (part, value, sym) in enumerate(segments):
        final = not sym
        if value is None:                                     # '서버 장애 때문에' — 명사구 원인
            clauses.append(([("noun", " ".join(part))], None, sym))
            continue
        whole = " ".join(part[:-1] + [value])
        # 명사·시각만 있는 조건/원인: '두 시쯤이면', '장애 때문에'
        noun = re.sub(r"이$", "", whole) if sym == "+" else whole
        chunks, rest = _arguments(noun.split())
        if sym and len(chunks) == 1 and not rest and chunks[0][0] in ("time", "num"):
            clauses.append(([chunks[0]], None, sym))
            continue
        p, surface, (tense, neg, mood, conf), verbal = _predicate(part, value, final, question and final)
        if not verbal:
            return None
        head = part[:p]
        if head and head[-1] in _NEG_WORDS:
            neg = "]" if head[-1] == "못" else "!"
            head = head[:-1]
        apart = bool(neg)                                     # 복원 때 안/못 이 용언 바로 앞에 오도록 부사를 떼어 둔다
        chunks, rest = _arguments(head)
        if rest:
            bare = " ".join(rest)
            if apart:
                chunks.append(("mod", bare))
            else:
                surface = f"{bare} {surface}"
        if not final and any(r == "subj" for r, _ in chunks):
            # '원인은 [풀이 차서] …' 주제는 주절 것. 첫 절이면 맨 앞에 두는 것만으로 그렇게 읽힌다(encode._fronted)
            topics = [c for c in chunks if c[0] == "topic"]
            chunks = [c for c in chunks if c[0] != "topic"]
            if k == 0 and len(topics) == 1:
                chunks = topics + chunks
            else:
                carried += topics
        if final:
            chunks = carried + chunks
        flags = tense + neg + mood + ("}" if final and s.endswith("!") else "") + conf
        clauses.append((chunks, _typed("Lv", surface) + flags, sym))

    if len(clauses) == 1 and not clauses[0][0] and re.fullmatch(r"(?:Lv:|\^)[^<>!?*@\]}]+", clauses[0][1]) \
            and len(words) == 1 and not s.endswith((".", "!")):
        return None
    out = []
    for chunks, verb, sym in clauses:
        if verb is None:
            out.append(_node(*chunks[0]))
        else:
            if any(r == "subj" and _ADVERBIAL.search(t) for r, t in chunks):
                return None                                   # 주어가 부사어로 읽힐 표면이면 v0.2 명시 골격으로
            out += [_node(r, t) for r, t in chunks if r != "obj"] + [verb]
            out += [_node(r, t) for r, t in chunks if r == "obj"]
        if sym:
            out.append(sym)
    if any(t and t not in s for chunks, _, _ in clauses for r, t in chunks if r != "atom"):
        return None                                           # 연속 공백 등으로 원문 부분문자열이 깨진 경우
    return " ".join(out)
