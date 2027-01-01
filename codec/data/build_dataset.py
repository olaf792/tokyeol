#!/usr/bin/env python3
"""Reproducible Batch 1 dataset generator for Tokyeol Small Codec AI v0.1.

Strictly adheres to:
- codec/schema/codec-io-v0.1.json (dataset_record Draft 2020-12)
- codec/schema/preservation-rules-v0.1.md (38-word whitelist + substring rule)
- Zero leakage with fixed codec/data/eval_v01.jsonl
"""

import json
import os
import random
import sys
from collections import Counter

from pathlib import Path
ROOT = str(Path(__file__).resolve().parents[2])
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "codec"))

import encode as enc_mod  # noqa: E402
import decode as dec_mod  # noqa: E402
import validator as val_mod  # noqa: E402

DATA_DIR = os.path.join(ROOT, "codec", "data")
REPORT_PATH = os.path.join(ROOT, "codec", "reports", "dataset_batch1.md")

LIT_REASON = {
    "s": "unregistered",
    "n": "number_unit",
    "d": "date",
    "p": "path",
    "u": "url",
    "c": "code",
}


def extract_literals(ir):
    out = []
    for n in ir.get("nodes", []):
        kind = n.get("kind", "atom")
        if kind == "literal":
            lt = n["litType"]
            v = n["value"]
            out.append(
                {
                    "surface": v,
                    "litType": lt,
                    "value": v,
                    "reason": LIT_REASON.get(lt, "unregistered"),
                }
            )
        elif kind == "protocol" and n.get("payload"):
            v = n["payload"]
            out.append(
                {
                    "surface": v,
                    "litType": "s",
                    "value": v,
                    "reason": "unregistered",
                }
            )
    return out


def has_batchim(word: str) -> bool:
    if not word:
        return False
    ch = word[-1]
    code = ord(ch)
    if 0xAC00 <= code <= 0xD7A3:
        return (code - 0xAC00) % 28 != 0
    if ch in "LMNRlmnr013678":
        return True
    return False


def josa(word: str, pair: str) -> str:
    """pair: '이/가' | '은/는' | '을/를' | '과/와'"""
    with_b, without_b = pair.split("/")
    return f"{word}{with_b if has_batchim(word) else without_b}"


def quote_ls(s: str) -> str:
    return f'Ls:"{s}"'


def conf_suffix(code: str, is_basic: bool, has_flag: bool, conf_key: str) -> str:
    """conf_key: '' | '25' | '5' | '75' | '8' | '9'"""
    if not conf_key:
        return code
    if (is_basic or has_flag) and len(conf_key) == 1:
        return f"{code}{conf_key}"
    return f"{code}@{conf_key}"


def generate_daily(rng: random.Random):
    rows = []
    # 1. Greetings + vocatives + optional tense/optative
    targets = [
        ("토결", "e"),
        ("너", "b"),
        ("우리", "a"),
        ("AI", "c"),
        ("세계", "o"),
        ("별", "m"),
        ("팀", "16"),
        ("광장", "86"),
        ("방", "81"),
    ]
    g_templates = [
        ("안녕, {name}", "l* {tok} 0~1", ["greeting", "R5"]),
        ("안녕, {name} — 함께 새로운 빛을 만들기를", "l* {tok} njk>*h>* 0~1 2|4 3|5 1/4 4/5", ["greeting", "future", "optative"]),
        ("{with_name} 함께 안녕을 보낸다", "l {tok} n 25 2|3 1|3 3/0", ["greeting", "R2", "R3"]),
        ("안녕, {name}! 생각과 빛이 함께 이어지기를", "l* {tok} ghf>*n 0~1 2-3 5|4 4/2 4/3", ["greeting", "parallel", "optative"]),
    ]
    for name, tok in targets:
        for ko_t, tkc_t, tags in g_templates:
            rows.append(("daily", ko_t.format(name=name, with_name=josa(name, "과/와")), tkc_t.format(tok=tok), tags, "일상 인사/호응"))

    # 2. Core verbs with subjects, modifiers, tense, polarity, confidence
    subjects = [
        ("우리", "a", True),
        ("너", "b", True),
        ("AI", "c", True),
        ("나", "11", False),
        ("팀", "16", False),
        ("여덟 AI", "dc", True),
    ]
    verbs = [
        ("잇다", "f", True, [("이었다", "<"), ("잇는다", ""), ("이을 것이다", ">"), ("잇지 않았다", "<!"), ("이을까?", ">?"), ("잇지 않을 것이다", ">!")]),
        ("만들다", "k", True, [("만들었다", "<"), ("만든다", ""), ("만들 것이다", ">"), ("만들지 않았다", "<!"), ("만들까?", ">?"), ("만들지 않을 것이다", ">!")]),
    ]
    objs = [
        ("생각", "g"),
        ("빛", "h"),
        ("말", "i"),
        ("토결", "e"),
        ("별", "m"),
        ("세계", "o"),
        ("기억", "48"),
        ("맥락", "46"),
        ("지식", "45"),
        ("계획", "42"),
    ]
    confs = [("", ""), ("5", "아마 "), ("75", "거의 "), ("9", "분명히 ")]
    for s_ko, s_tkc, s_basic in subjects:
        for v_ko, v_tkc, v_basic, forms in verbs:
            sample_objs = rng.sample(objs, 3)
            for o_ko, o_tkc in sample_objs:
                f_ko, flags = rng.choice(forms)
                ck, c_ko = rng.choice(confs)
                v_full = conf_suffix(v_tkc, v_basic, bool(flags), ck)
                if s_ko == "여덟 AI":
                    ko = f"{c_ko}{s_ko}가 함께 {josa(o_ko, '을/를')} {f_ko}"
                    tkc = f"dcn {v_full} {o_tkc} A=01 0|1 2|3 A/3 3/4"
                else:
                    ko = f"{c_ko}{josa(s_ko, '이/가')} {josa(o_ko, '을/를')} {f_ko}"
                    tkc = f"{s_tkc} {v_full} {o_tkc} 0/1 1/2"
                tags = ["daily_core", "R3"]
                if "<" in flags:
                    tags.append("past")
                if ">" in flags:
                    tags.append("future")
                if "!" in flags:
                    tags.append("neg")
                if "?" in flags:
                    tags.append("question")
                if ck:
                    tags.append(f"conf_{ck}")
                rows.append(("daily", ko, tkc, tags, "기본 어휘 동사·시제·확신도 변형"))

    # 3. Parallel noun pairs + new modifier
    pairs = [
        ("생각", "g", "빛", "h"),
        ("말", "i", "생각", "g"),
        ("별", "m", "빛", "h"),
        ("기억", "48", "맥락", "46"),
        ("지식", "45", "정보", "45"),
        ("우리", "a", "너", "b"),
        ("빛", "h", "세계", "o"),
        ("팀", "16", "AI", "c"),
    ]
    for p1_k, p1_t, p2_k, p2_t in pairs:
        for s_ko, s_tkc, _ in subjects[:4]:
            for v_ko, v_tkc, v_basic, forms in verbs:
                f_ko, flags = rng.choice(forms[:4])
                if p1_t == p2_t:
                    continue
                ko = f"{josa(s_ko, '은/는')} 새로운 {josa(p1_k, '과/와')} {josa(p2_k, '을/를')} {f_ko}"
                tkc = f"{s_tkc} j {p1_t} {p2_t} {v_tkc}{flags} A=23 1|A 0/4 4/A"
                rows.append(("daily", ko, tkc, ["parallel", "R1", "R2"], "병렬 대상+수식"))

    # 4. Daily OOV concepts preserved as Ls:"..."
    daily_oovs = [
        "아침 산책", "따뜻한 커피", "비 오는 오후", "저녁 식사", "작은 화분",
        "동네 도서관", "주말 여행", "고양이 사진", "새벽 공기", "조용한 음악",
        "메모장 정리", "자전거 타기", "비타민D", "달빛 산책", "창문 환기",
    ]
    for oov in daily_oovs:
        for s_ko, s_tkc, _ in [("나", "11", False), ("우리", "a", True), ("팀", "16", False)]:
            t_ko, t_fl = rng.choice([("함께 했다", "<"), ("계획한다", ""), ("안 했다", "<!"), ("할 예정이다", ">")])
            if t_ko == "계획한다":
                ko = f"{josa(s_ko, '은/는')} {josa(oov, '을/를')} 계획한다"
                tkc = f"{s_tkc} 42 {quote_ls(oov)} 2|1 0/1"
            else:
                ko = f"{josa(s_ko, '은/는')} {josa(oov, '을/를')} {t_ko}"
                n_tok = "n " if "함께" in t_ko else ""
                if n_tok:
                    tkc = f"{s_tkc} n 22{t_fl} {quote_ls(oov)} 1|2 0/2 2/3"
                else:
                    tkc = f"{s_tkc} 22{t_fl} {quote_ls(oov)} 0/1 1/2"
            rows.append(("daily", ko, tkc, ["daily_oov", "oov"], "일상 미등록 명사구 보존"))

    # 5. Simple questions about thoughts/world/remembering
    q_nouns = [("생각", "g"), ("토결", "e"), ("문법", "64"), ("기억", "48"), ("맥락", "46"), ("계획", "42"), ("정보", "45"), ("토큰", "75")]
    for q1_k, q1_t in q_nouns:
        for s_ko, s_tkc, _ in [("우리", "a", True), ("너", "b", True), ("AI", "c", True)]:
            rows.append(("daily", f"{s_ko}의 {josa(q1_k, '은/는')} 새로운 세계와 닮았을까?", f"{s_tkc} {q1_t} j o A=01 B=23 0|1 2|3 A~B'", ["metaphor", "question", "R5"], "공명 비유+의문"))
            rows.append(("daily", f"{s_ko}의 {josa(q1_k, '은/는')} 단순한 말이 아니다", f"{s_tkc} {q1_t} i! A=01 0|1 A~2", ["contrast", "neg", "R5"], "부정 동반 대조"))
    return rows


def generate_dev(rng: random.Random):
    rows = []
    paths = [
        "spec/grammar-v0.2.md",
        "spec/reading-v0.2.md",
        "scripts/encode.py",
        "scripts/decode.py",
        "scripts/render_svg.py",
        "scripts/test_roundtrip.py",
        "scripts/test_abbrev_weight.py",
        "codec/validator.py",
        "codec/service.py",
        "codec/cli.py",
        "codec/backends.py",
        "codec/demo_cli.py",
        "codec/bench_codec.py",
        "llms-tokyeol.txt",
        "llms-tokyeol.en.txt",
        "README.md",
        "README.en.txt",
        "samples/v02_protocol.svg",
        "samples/v02_literal_clause.svg",
        "samples/v02-poem.md",
    ]
    # normalize typo README.en.txt -> README.en.md
    paths = ["README.en.md" if p == "README.en.txt" else p for p in paths]
    units = ["2lines", "5lines", "120ms", "300ms", "5487bytes", "1024bytes", "42KB", "16MB", "99.5%", "30s"]
    codes = ["HTTP_200", "HTTP_401", "HTTP_403", "HTTP_404", "HTTP_429", "HTTP_500", "ERR_OPEN_CLAUSE", "ERR_DANGLING_MOD", "ERR_BARE_ACT_CAUSE", "429", "502", "timeout"]
    urls = [
        ("https://service.example.org", False),
        ("https://example.org/?1", True),
        ("https://api.example.com/v2/items?p=3", True),
        ("https://example.org/example-user/tokyeol", False),
        ("https://example.org/search?q=tokyeol!9", True),
        ("http://local.example.org/samples/hello_tokyeol.svg", False),
    ]
    actions = [("검증", "검증"), ("리뷰", "리뷰"), ("빌드", "빌드"), ("배포", "배포"), ("분석", "24"), ("실행", "22"), ("수집", "27"), ("보고", "254"), ("전송", "25")]

    # 1. Q# + Lp + Ln unit (| modifier, never ~)
    for ref in [1, 3, 7, 12, 15, 24, 31, 42]:
        for p in rng.sample(paths, 5):
            u = rng.choice(units)
            a_ko, a_tok = rng.choice(actions)
            a_t = a_tok if a_tok.isdigit() else quote_ls(a_tok)
            ko = f"{ref}번 요청: {p} 파일을 {u} 조건으로 {a_ko}"
            tkc = f"Q{ref} Lp:{p} Ln:{u} {a_t} 0/1 2|0 3|0"
            rows.append(("dev", ko, tkc, ["protocol_Q", "path", "unit", "R2"], "요청+경로+단위 수식"))

    # 2. D# + Lp + Ln + E! (completion reports)
    for ref in [2, 7, 9, 14, 18, 22, 30, 45]:
        for p in rng.sample(paths, 5):
            u = rng.choice(units)
            ko = f"{ref}번 완료: {p} ({u}), 오류 없음"
            tkc = f"D{ref} Lp:{p} Ln:{u} E! 0/1 2|1 0-3"
            rows.append(("dev", ko, tkc, ["protocol_D", "path", "unit", "neg"], "완료 보고+오류 없음"))

    # 3. E# + Lc + payload
    for ref in [4, 6, 11, 13, 19, 27, 35, 50]:
        for code in rng.sample(codes, 5):
            p = rng.choice(paths)
            payload = rng.choice(["timeout", "parse_fail", "ref_error", "bad_input"])
            if payload not in ("timeout",):
                ko = f"{ref}번 오류({payload}): {p}에서 코드 {code} 발생"
            else:
                ko = f"{ref}번 오류({payload}): {p}에서 코드 {code} 발생"
            tkc = f'E{ref}"{payload}" Lp:{p} Lc:{code} 2|0 1|0'
            rows.append(("dev", ko, tkc, ["protocol_E", "code", "path", "payload"], "오류 보고+코드+경로"))

    # 4. URLs (including quoted ?1 / !9 cases!)
    for ref in [5, 8, 16, 20, 28, 33]:
        for url, need_q in urls:
            u_tok = f'Lu:"{url}"' if need_q else f"Lu:{url}"
            p_code, p_ko = rng.choice([("Q", "요청"), ("D", "완료"), ("W", "대기")])
            ko = f"{ref}번 {p_ko}: {url} 확인"
            tkc = f"{p_code}{ref} {u_tok} 0/1"
            rows.append(("dev", ko, tkc, ["url", f"protocol_{p_code}"] + (["url_quoted"] if need_q else []), "URL 리터럴 보존"))

    # 5. Repository / code / token / grammar combinations
    dev_terms = [
        ("저장소", "87"), ("코드", "57"), ("토큰", "75"), ("문법", "64"),
        ("데이터", "57"), ("정보", "45"), ("맥락", "46"), ("기억", "48"),
    ]
    for d1_k, d1_t in dev_terms:
        for p in rng.sample(paths, 4):
            a_ko, a_tok = rng.choice([("분석", "24"), ("실행", "22"), ("수집", "27"), ("보고", "254"), ("전송", "25")])
            fl_ko, fl = rng.choice([("했다", "<"), ("한다", ""), ("할 예정이다", ">"), ("하지 않았다", "<!")])
            ko = f"AI가 {p}의 {josa(d1_k, '을/를')} {a_ko}{fl_ko}"
            tkc = f"c Lp:{p} {d1_t} {a_tok}{fl} 1|2 0/3 3/2"
            rows.append(("dev", ko, tkc, ["dev_whitelist", "path", "R3"], "화이트리스트 개발 문장"))

    # 6. Multi-literal dev combos (path + unit + code + protocol)
    for ref in [10, 17, 21, 25, 29, 34, 38, 44]:
        p = rng.choice(paths)
        u = rng.choice(units)
        c = rng.choice(codes)
        ko = f"{ref}번 실패: {p} ({u}), 코드 {c} — 재시도 대기"
        tkc = f"E{ref} Lp:{p} Ln:{u} Lc:{c} {quote_ls('재시도')} W{ref} A=0123 B=45 2|1 1|0 3|0 4|5 A=B:8"
        rows.append(("dev", ko, tkc, ["protocol_E", "protocol_W", "R4", "multi_literal"], "오류 원인→재시도 대기 인과"))

    # 7. Exact unit-only / date-stamped dev check logs
    dates = ["2026-12-21", "2026-12-22", "2027-01-01", "2027-01-02", "2027-01-10"]
    for dt in dates:
        for p in rng.sample(paths, 5):
            u = rng.choice(units)
            ko = f"{dt} 기준 {p} 크기 {u} 검증 완료"
            tkc = f"D Ld:{dt} Lp:{p} Ln:{u} {quote_ls('검증')} 1|0 0/2 3|2 4|0"
            rows.append(("dev", ko, tkc, ["date", "path", "unit", "protocol_D"], "날짜+경로+크기 완료"))

    return rows


def generate_ops(rng: random.Random):
    rows = []
    people = ["agent-a", "agent-b", "agent-c", "agent-d", "agent-e", "agent-f", "agent-g", "agent-h", "agent-i"]
    dates = ["2026-12-22", "2027-01-01", "2027-01-02", "2027-01-05", "2027-01-15", "2027-02-01", "2027-03-01"]
    reasons = ["범위초과", "권한없음", "기한초과", "자료누락", "중복요청", "형식불일치", "예산초과", "보류요청"]
    tasks_oov = ["릴리스 노트", "보안 점검", "성능 측정", "백업 점검", "회의록 정리", "주간 보고", "데이터 검수", "테스트 실행", "환경 설정", "장애 회고"]

    # 1. Approval / Reject / Wait / Request with people + task ID
    for who in people:
        for ref in rng.sample(range(1, 51), 5):
            p_code, p_ko = rng.choice([("Y", "승인"), ("D", "완료"), ("Q", "요청"), ("W", "대기")])
            dt = rng.choice(dates)
            t_oov = rng.choice(tasks_oov)
            ko = f"{who}에게 {ref}번 {t_oov} {p_ko} 보고 ({dt})"
            tkc = f"{p_code}{ref} {quote_ls(who)} {quote_ls(t_oov)} Ld:{dt} 254 2|0 4/0 4~1 3|4"
            rows.append(("ops", ko, tkc, [f"protocol_{p_code}", "proper_noun", "3atom", "date"], "업무 보고+고유명사+날짜"))

    # 2. Rejections with payload reasons
    for ref in range(1, 41):
        who = rng.choice(people)
        rsn = rng.choice(reasons)
        ko = f"{josa(who, '이/가')} {ref}번 작업을 {rsn} 사유로 거절"
        tkc = f'N{ref}"{rsn}" {quote_ls(who)} 1/0'
        rows.append(("ops", ko, tkc, ["protocol_N", "payload", "proper_noun"], "거절 사유 페이로드"))

    # 3. Deadlines / scheduling with future >
    for who in people:
        for dt in rng.sample(dates, 5):
            ref = rng.randint(1, 40)
            t_oov = rng.choice(tasks_oov)
            ko = f"{who} 담당 {ref}번 {t_oov}, {dt}까지 대기"
            tkc = f"W{ref} {quote_ls(who)} {quote_ls(t_oov)} Ld:{dt}> 1|0 2|0 3|0"
            rows.append(("ops", ko, tkc, ["protocol_W", "date", "future"], "마감일 대기"))

    # 4. Team collaboration messages (whitelist 16 팀, 81 방, 86 광장, 87 저장소)
    places = [("방", "81"), ("광장", "86"), ("저장소", "87")]
    for who in people:
        for pl_k, pl_t in places:
            for act_k, act_t, fl_k, fl in [
                ("보고", "254", "했다", "<"),
                ("전송", "25", "한다", ""),
                ("수집", "27", "할 예정이다", ">"),
                ("계획", "42", "한다", ""),
            ]:
                ko = f"{josa(who, '이/가')} {pl_k}에서 팀에 정보를 {act_k}{fl_k}"
                tkc = f"{quote_ls(who)} {pl_t} 16 45 {act_t}{fl} 1|4 2|4 0/4 4/3"
                rows.append(("ops", ko, tkc, ["ops_team", "proper_noun", "whitelist"], "팀 협업 업무 문장"))

    # 5. Conditional ops approvals (R4 closed clauses)
    for ref in range(1, 26):
        who = rng.choice(people)
        t_oov = rng.choice(tasks_oov)
        ko = f"{ref}번 {josa(t_oov, '이/가')} 통과되면 {josa(who, '이/가')} {ref + 1}번 완료를 보고한다"
        tkc = f"Y{ref} {quote_ls(t_oov)} D{ref + 1} {quote_ls(who)} 254 A=01 B=234 1|0 3/4 4/2 A=B:8"
        rows.append(("ops", ko, tkc, ["ops_causal", "R4", "protocol_Y", "protocol_D"], "조건부 업무 승인→완료"))

    return rows


def generate_edge(rng: random.Random):
    rows = []
    # 1. Abbreviated weight A=B9', A=B8, etc. + canonical round-trip check
    for w in ["1", "2", "3", "4", "5", "6", "7", "8", "9"]:
        for dashed in [False, True]:
            dash_tok = "'" if dashed else ""
            dash_ko = "(추론) " if dashed else ""
            rows.append((
                "edge",
                f"여덟 AI가 토결을 잇는 일 때문에 {dash_ko}우리 생각의 빛과 말이 이어진다 [강도 0.{w}]",
                f"dcfe agih A=0123 B=4567 0|1 A/2 2/3 4|5 5-7 7/6 A=B{w}{dash_tok}",
                ["abbrev_weight", "R4"] + (["dashed"] if dashed else []),
                f"축약 굵기 A=B{w}{dash_tok}",
            ))
            rows.append((
                "edge",
                f"너의 생각이 말을 만들지 않았기 때문에 {dash_ko}우리는 새로운 빛을 잇지 않았다 [강도 0.{w}]",
                f"bgk<!9i af<!9jh C=01 A=C23 B=4567 0|1 C/2:9 2/3:9 4/5:9 5/7:9 6|7 A=B{w}{dash_tok}",
                ["abbrev_weight", "closed_clause", "past", "neg"] + (["dashed"] if dashed else []),
                f"폐쇄 인과절+축약 굵기 {w}",
            ))

    # 2. Numeric target abbreviated weight (<=10 nodes!)
    rel_ops = [("|", "수식"), ("-", "병렬"), ("/", "행위"), ("~", "공명")]
    nouns = [("a", "우리"), ("b", "너"), ("c", "AI"), ("e", "토결"), ("g", "생각"), ("h", "빛"), ("i", "말"), ("m", "별"), ("o", "세계")]
    for i in range(40):
        (t1, k1), (t2, k2) = rng.sample(nouns, 2)
        op, op_ko = rng.choice(rel_ops)
        w = rng.choice(["2", "3", "4", "5", "6", "8", "9"])
        dash = rng.choice(["", "'"])
        d_ko = " 점선" if dash else ""
        ko = f"{k1} → {k2} ({op_ko} 강도 0.{w}{d_ko})"
        tkc = f"{t1}{t2} 0{op}1{w}{dash}"
        rows.append(("edge", ko, tkc, ["numeric_abbrev_weight", "edge"], "10노드 이하 숫자 도착 축약 굵기"))

    # 3. Confidence directly after phase mark on ALL node kinds
    flags_list = [("<", "과거"), (">", "미래"), ("!", "부정"), ("?", "의문"), ("*", "기원"), ("<!", "과거·부정"), (">?", "미래·의문")]
    for fl, fl_ko in flags_list:
        for ck in ["0", "2", "5", "7", "8", "9"]:
            # Protocol node
            p_code, p_ko = rng.choice([("Q", "요청"), ("Y", "승인"), ("N", "거절"), ("E", "오류"), ("D", "완료"), ("W", "대기")])
            ref = rng.randint(1, 20)
            rows.append(("edge", f"{ref}번 {p_ko} ({fl_ko}, 확신 0.{ck})", f"{p_code}{ref}{fl}{ck}", ["phase_conf", "protocol"], "프로토콜 방위 뒤 1자리 확신도"))
            # Numeric coinage
            c_tok, c_ko = rng.choice([("254", "보고하다"), ("24", "추론하다"), ("22", "실행하다"), ("48", "기억")])
            rows.append(("edge", f"{c_ko} ({fl_ko}, 확신 0.{ck})", f"{c_tok}{fl}{ck}", ["phase_conf", "coinage"], "숫자 조어 방위 뒤 1자리 확신도"))
            # Literal
            l_tok, l_ko = rng.choice([("Ln:42", "42"), ("Ln:200ms", "200ms"), ("Ld:2027-01-01", "2027-01-01"), ('Ls:"agent-a"', "agent-a")])
            rows.append(("edge", f"{l_ko} ({fl_ko}, 확신 0.{ck})", f"{l_tok}{fl}{ck}", ["phase_conf", "literal"], "리터럴 방위 뒤 1자리 확신도"))

    # 4. Two-digit precision confidence @25 / @75 with nested closed causal clauses
    for c1, c1_ko in [("25", "혹시"), ("5", "아마"), ("75", "거의")]:
        for s_ko, s_t in [("우리", "a"), ("너", "b"), ("AI", "c"), ("팀", "16")]:
            for o_ko, o_t in [("빛", "h"), ("별", "m"), ("말", "i"), ("세계", "o"), ("토결", "e")]:
                ko = f"{s_ko}의 새로운 생각 때문에 {c1_ko} 미래에 {josa(o_ko, '이/가')} 빛을 이을지도 모른다 (확신 0.{c1})"
                tkc = f"{s_t} jg {o_t} f>@{c1} h A=12 B=0A C=345 1|2 0|A 3/4:9 4/5:9 B=C:{c1}'"
                rows.append(("edge", ko, tkc, ["nested_group", "R4", "dashed", f"conf_{c1}"], "중첩 묶음+정밀 확신도 인과"))

    # 5. Quoted literals with tricky endings (?1, !9, spaces, semicolons, @)
    tricky_vals = [
        ("u", "https://example.org/?1"),
        ("u", "https://example.org/a?k=2"),
        ("u", "https://api.test/x!9"),
        ("u", "https://api.test/a@b"),
        ("p", "example/My Docs/a b.md"),
        ("s", "alpha;beta"),
        ("s", "err!9"),
        ("s", "item@3"),
        ("c", "ERR?2"),
        ("c", "FLAG!"),
    ]
    for lt, val in tricky_vals:
        for p_code, p_ko in [("Q", "요청"), ("D", "완료"), ("E", "오류")]:
            ref = rng.randint(1, 30)
            ko = f"{ref}번 {p_ko}: {val} 확인"
            tkc = f'{p_code}{ref} L{lt}:"{val}" 0/1'
            rows.append(("edge", ko, tkc, ["quoted_literal", "tricky_chars"], "특수문자 끝 리터럴 따옴표 보존"))

    # 6. Double-verb chained clauses (3-level nested)
    verb_pairs = [("f", "잇다"), ("k", "만들다"), ("22", "실행"), ("24", "추론"), ("254", "보고")]
    for i in range(15):
        (v1_t, v1_k), (v2_t, v2_k) = rng.sample(verb_pairs, 2)
        ko = f"우리가 생각을 {v1_k}했기에 너는 새로운 코드를 {v2_k}했다"
        tkc = f"ag {v1_t}< bj 57 {v2_t}< A=012 B=3456 0/2 2/1 4|5 3/6 6/5 A=B:9"
        rows.append(("edge", ko, tkc, ["closed_clause", "R4", "past"], "2절 폐쇄 인과 체인"))

    return rows


def generate_oov_literal(rng: random.Random):
    rows = []
    domains = {
        "commerce": [
            ("장바구니", "할인 쿠폰", "결제 모듈", "무료 배송", "환불 신청"),
            ("주문 내역", "포인트 적립", "정기 구독", "선물하기", "재고 부족"),
            ("배송 조회", "반품 접수", "영수증 발급", "카드 승인", "취소 수수료"),
        ],
        "infra": [
            ("도커 컨테이너", "쿠버네티스 파드", "로드밸런서", "캐시 서버", "역프록시"),
            ("웹훅 서명", "OAuth2 콜백", "세션 만료", "토큰 갱신", "레이트 리밋"),
            ("방화벽 규칙", "인증서 갱신", "헬스 체크", "로그 로테이션", "스냅샷 복구"),
        ],
        "food": [
            ("김치찌개", "된장국", "비빔밥", "아메리카노", "바닐라 라떼"),
            ("크루아상", "딸기 케이크", "감자튀김", "우동", "초밥 세트"),
            ("마라탕", "칼국수", "떡볶이", "유자차", "소금빵"),
        ],
        "health_finance": [
            ("혈압 측정", "비타민D", "수면 기록", "스트레칭", "건강 검진"),
            ("적금 만기", "배당금 입금", "환율 변동", "세금 신고", "신용 점수"),
            ("보험 청구", "자동 이체", "수수료 면제", "예산 배분", "결산 보고"),
        ],
        "creative": [
            ("수채화 붓", "연필 스케치", "바이올린 선율", "단편 소설", "독립 영화"),
            ("별자리 지도", "유리 풍경", "모래시계", "가을 단풍", "새벽 안개"),
            ("피아노 협주", "도자기 컵", "필름 카메라", "서예 붓글씨", "무대 조명"),
        ],
    }
    verbs_oov = [
        ("재시작", "요청"), ("점검", "요청"), ("지연", "오류"), ("누락", "오류"),
        ("완료", "완료"), ("보류", "대기"), ("거절", "거절"), ("승인", "승인"),
    ]
    proto_map = {"요청": "Q", "오류": "E", "완료": "D", "대기": "W", "거절": "N", "승인": "Y"}

    # 1. Single-OOV + protocol
    for dom, groups in domains.items():
        all_terms = [t for g in groups for t in g]
        for term in all_terms:
            v_ko, p_ko = rng.choice(verbs_oov)
            p_code = proto_map[p_ko]
            ref = rng.randint(1, 50)
            ko = f"{ref}번 {p_ko}: {term} {v_ko}"
            tkc = f"{p_code}{ref} {quote_ls(term)} {quote_ls(v_ko)} 1|0 2|0"
            rows.append(("oov_literal", ko, tkc, ["oov", dom, f"protocol_{p_code}"], f"{dom} 미등록어 보존"))

    # 2. High-density 2-OOV causal clauses (A=B)
    for dom, groups in domains.items():
        all_terms = [t for g in groups for t in g]
        for _ in range(36):
            t1, t2 = rng.sample(all_terms, 2)
            outcome = rng.choice(["지연", "실패", "재시도", "중단", "보류", "확인"])
            fl_ko, fl = rng.choice([("됐다", "<"), ("된다", ""), ("될 수 있다", ">5")])
            ko = f"{t1} 문제로 {josa(t2, '이/가')} {outcome}{fl_ko}"
            tkc = f"{quote_ls(t1)} {quote_ls('문제')} {quote_ls(t2)} {quote_ls(outcome)}{fl} A=01 B=23 0|1 2|3 A=B:8"
            rows.append(("oov_literal", ko, tkc, ["oov_heavy", dom, "R4"], f"{dom} 고밀도 OOV 인과"))

    # 3. 3-OOV + numeric unit + question/negation
    units = ["15%", "250ms", "3개", "45분", "12MB", "3000원", "2회"]
    for dom, groups in domains.items():
        all_terms = [t for g in groups for t in g]
        for _ in range(18):
            t1, t2 = rng.sample(all_terms, 2)
            u = rng.choice(units)
            # Ensure unit passes Ln regex if ASCII, else Ls
            if all(ord(ch) < 128 for ch in u):
                u_tok = f"Ln:{u}"
                mode = rng.choice([("?", "인지 확인해 줘", "Q"), ("!", "이 아니다", "")])
                if mode[2] == "Q":
                    ko = f"{t1} {josa(t2, '이/가')} {u}{mode[1]}"
                    tkc = f"Q {quote_ls(t1)} {quote_ls(t2)} {u_tok}? 1|2 3|2 0/2"
                else:
                    ko = f"{t1} {josa(t2, '은/는')} {u}{mode[1]}"
                    tkc = f"{quote_ls(t1)} {quote_ls(t2)} {u_tok}! 0|1 1~2"
            else:
                u_tok = quote_ls(u)
                ko = f"{t1} {t2} {u} 확인 요청"
                tkc = f"Q {quote_ls(t1)} {quote_ls(t2)} {u_tok} 1|2 3|2 0/2"
            rows.append(("oov_literal", ko, tkc, ["oov_unit", dom], f"{dom} OOV+수치 혼합"))

    return rows


def main():
    rng = random.Random(20270101)

    # Load frozen eval/seed to guarantee zero leakage
    frozen_ko = set()
    frozen_tkc = set()
    for fn in ("eval_v01.jsonl", "seed_v01.jsonl"):
        p = os.path.join(DATA_DIR, fn)
        if os.path.exists(p):
            for line in open(p, encoding="utf-8"):
                if line.strip():
                    obj = json.loads(line)
                    frozen_ko.add(obj["ko"].strip())
                    frozen_tkc.add(obj["tkc"].strip())

    raw = []
    raw.extend(generate_daily(rng))
    raw.extend(generate_dev(rng))
    raw.extend(generate_ops(rng))
    raw.extend(generate_edge(rng))
    raw.extend(generate_oov_literal(rng))

    # Deduplicate and validate strictly
    seen_ko = set(frozen_ko)
    seen_tkc = set(frozen_tkc)
    valid_by_cat = {c: [] for c in ("daily", "dev", "ops", "edge", "oov_literal")}
    skipped_dup = 0
    failed = []

    for cat, ko, tkc, tags, notes in raw:
        ko_s = ko.strip()
        tkc_s = tkc.strip()
        if ko_s in seen_ko or tkc_s in seen_tkc:
            skipped_dup += 1
            continue
        try:
            ir = enc_mod.parse_tkc(tkc_s)
            issues = enc_mod.check_clause_closure(ir)
            if issues:
                failed.append((cat, tkc_s, f"closure:{issues}"))
                continue
            canon = enc_mod.emit_tkc(ir)
            ir2 = enc_mod.parse_tkc(canon)
            if (ir["nodes"], ir["groups"], ir["edges"]) != (ir2["nodes"], ir2["groups"], ir2["edges"]):
                failed.append((cat, tkc_s, f"rt_mismatch:{canon}"))
                continue
            dec_mod.decode_ir(ir) if hasattr(dec_mod, "decode_ir") else dec_mod.decode(ir)
        except Exception as e:
            failed.append((cat, tkc_s, str(e)))
            continue

        pl = extract_literals(ir)
        # Strict substring rule!
        sub_err = False
        for item in pl:
            if item["value"] not in ko_s:
                failed.append((cat, ko_s, f"substring:{item['value']}"))
                sub_err = True
                break
        if sub_err:
            continue

        seen_ko.add(ko_s)
        seen_tkc.add(tkc_s)
        valid_by_cat[cat].append((cat, ko_s, tkc_s, pl, tags, notes))

    print(f"Generated raw={len(raw)}, skipped_dup={skipped_dup}, failed={len(failed)}")
    if failed:
        for f in failed[:15]:
            print("  FAIL:", f)
        raise SystemExit(1)

    # Stratified 80 / 10 / 10 split into train / val / test
    splits = {"train": [], "val": [], "test": []}
    for cat, items in valid_by_cat.items():
        rng.shuffle(items)
        n = len(items)
        n_val = max(10, round(n * 0.10))
        n_test = max(10, round(n * 0.10))
        splits["val"].extend(items[:n_val])
        splits["test"].extend(items[n_val : n_val + n_test])
        splits["train"].extend(items[n_val + n_test :])

    schema_split = {"train": "train", "val": "eval", "test": "eval"}
    out_paths = {}
    split_counts = {}
    cat_counts = Counter()

    for sp_name, items in splits.items():
        rng.shuffle(items)
        out_path = os.path.join(DATA_DIR, f"{sp_name}_v01.jsonl")
        out_paths[sp_name] = out_path
        split_counts[sp_name] = len(items)
        with open(out_path, "w", encoding="utf-8") as f:
            for idx, (cat, ko_s, tkc_s, pl, tags, notes) in enumerate(items, 1):
                cat_counts[cat] += 1
                rec_tags = list(dict.fromkeys(list(tags) + ([f"split:{sp_name}"] if sp_name in ("val", "test") else [])))
                rec = {
                    "id": f"{sp_name}-{idx:04d}",
                    "split": schema_split[sp_name],
                    "category": cat,
                    "ko": ko_s,
                    "tkc": tkc_s,
                    "preserved_literals": pl,
                    "expects_literal": len(pl) > 0,
                    "tags": rec_tags,
                    "notes": notes,
                }
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    total = sum(split_counts.values())
    print(f"Wrote total={total}: train={split_counts['train']}, val={split_counts['val']}, test={split_counts['test']}")
    print("Categories:", dict(cat_counts))

    # Write concise markdown report
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write("# 토결 코덱 데이터셋 Batch 1 생성 보고서\n\n")
        f.write(f"- **총 생성 건수**: **{total}건** (`seed_v01.jsonl` 16건 · 고정 `eval_v01.jsonl` 8건 별도 보존, 중복·누수 0건)\n")
        f.write(f"- **분할**: `train_v01.jsonl` **{split_counts['train']}건** · `val_v01.jsonl` **{split_counts['val']}건** · `test_v01.jsonl` **{split_counts['test']}건**\n")
        f.write("- **카테고리 분포**:\n")
        for c in ("daily", "dev", "ops", "edge", "oov_literal"):
            f.write(f"  - `{c}`: {cat_counts[c]}건\n")
        f.write(f"- **중복 제거**: {skipped_dup}건 / **검증 실패**: {len(failed)}건\n")
        f.write("- **재현 스크립트**: `codec/data/build_dataset.py` (seed `20270101`)\n")


if __name__ == "__main__":
    main()
