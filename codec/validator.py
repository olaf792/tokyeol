#!/usr/bin/env python3
"""토결 코덱 검증기 v0.1 — 소형 모델이 낸 TKC 를 받아 '통과 / 보정 / 원문 폴백' 중 하나로 판정한다.

  python codec/validator.py "dcfe A=01 0|1 A/2 2/3"
  python codec/validator.py "dcfe 0|9" --source "여덟 AI가 토결을 잇다"     # 깨짐 → 원문 폴백
  echo '{"source": "...", "tkc": "..."}' | python codec/validator.py --jsonl -   # 한 줄 하나씩

판정 절차 (기준 구현 = scripts/encode.py, 기존 스크립트는 수정하지 않고 import 만 한다)
  1. 문법: parse_tkc → validate(참조·범위) → check_clause_closure(절 완결성, 엄격)
  2. 안정성: 정규 TKC 로 출력 → 다시 파싱 → 같은 IR 인지 (왕복 안정)
  3. 리터럴 보존: source 가 있으면 Ls/Lp/Lu… 값이 원문에 실제로 있는지 (모델이 지어낸 리터럴 감지 → 경고)
  4. 실패 시 기계적 보정(코드펜스·전각 기호·굽은 따옴표 정리)을 1회 시도
  5. 그래도 실패하면 원문 전체를 Ls:"..." 하나로 감싸 손실 없이 넘긴다 (status=fallback)
종료 코드: 0 = ok/repaired, 3 = fallback, 2 = 입력 오류
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import encode as E  # noqa: E402

try:
    import decode as D  # noqa: E402  (agent-d 디코더: TKC → 한국어)
except Exception:  # 디코더가 없어도 검증기는 동작
    D = None

FULLWIDTH = str.maketrans({"］": "]", "｝": "}", "＾": "^", "＄": "$", "＆": "&", "“": '"', "”": '"', "＂": '"', "｜": "|", "／": "/", "＝": "=", "＋": "+", "～": "~",
                           "－": "-", "：": ":", "＠": "@", "　": " ", "‘": "'", "’": "'", "，": ",",
                           "＜": "<", "＞": ">", "！": "!", "？": "?", "＊": "*"})


def _check_line(tkc: str):
    """한 줄(=한 문장) 검사 → (ir, canonical_tkc, errors)"""
    # scripts/encode.py 토크나이저는 짝 없는 '"' 같은 글자를 조용히 건너뛴다 → 글자 누락을 여기서 거부
    body = "".join(l for l in tkc.splitlines() if not l.lstrip().startswith("#"))
    if re.sub(r"[\s;]", "", "".join(E.RE_TOKEN.findall(body))) != re.sub(r"[\s;]", "", body):
        return None, None, ["TOKENIZE: 토큰화되지 않고 버려지는 글자 있음(짝 없는 따옴표 등)"]
    try:
        ir = E.parse_tkc(tkc)
    except E.EncodeError as e:
        return None, None, [f"PARSE: {e}"]
    errs = [f"REF: {x}" for x in E.validate(ir)] + E.check_clause_closure(ir)
    if errs:
        return ir, None, errs
    try:
        canon = E.emit_tkc(ir)
        stable = E.canonical(E.parse_tkc(canon)) == E.canonical(ir)
    except E.EncodeError as e:                     # 예: 리터럴 값 안에 큰따옴표가 섞여 정규 출력 불가
        return ir, None, [f"EMIT: {e}"]
    if not stable:
        return ir, canon, ["UNSTABLE: 정규 출력 재입력 시 IR 불일치"]
    return ir, canon, []


def _check(tkc: str):
    """여러 줄이면 줄마다 한 문장으로 검사(llms-tokyeol: 한 줄 = 한 문장). → (irs, canonical, errors)"""
    lines = [l.strip() for l in tkc.splitlines() if l.strip()]
    if not lines:
        return [], None, ["EMPTY: 빈 입력"]
    irs, canons, errs = [], [], []
    for i, line in enumerate(lines, 1):
        ir, canon, e = _check_line(line)
        irs.append(ir)
        canons.append(canon)
        errs += [f"L{i} {x}" if len(lines) > 1 else x for x in e]
    return irs, (None if errs else "\n".join(canons)), errs


def _ascii_outside_quotes(s: str) -> str:
    """굽은/전각 따옴표는 구분자로 보고 '"' 로 바꾸되, 따옴표 안 리터럴 값의 글자는 그대로 둔다(무손실)."""
    s = s.replace("“", '"').replace("”", '"').replace("＂", '"')
    out, q = [], False
    for ch in s:
        if ch == '"':
            q = not q
            out.append(ch)
        else:
            out.append(ch if q else ch.translate(FULLWIDTH))
    return "".join(out)


def _strip_comment(line: str) -> str:
    """따옴표 밖에서 공백 뒤에 오는 '#' 부터 줄 끝까지를 주석으로 보고 제거 (URL 의 '/#' 등은 보존)."""
    q = False
    for i, ch in enumerate(line):
        q ^= ch == '"'
        if not q and ch == "#" and (i == 0 or line[i - 1].isspace()):
            return line[:i]
    return line


RE_FENCE = re.compile(r"```[a-zA-Z]*[ \t]*\n?(.*?)```", re.S)


def repair(tkc: str) -> str:
    """의미를 바꾸지 않는 기계적 정리만 한다 (토큰을 지우거나 추측해서 고치지 않음).
    - 코드펜스가 있으면 펜스 안만 취함(앞뒤 설명문 제거) · 바깥 백틱 제거
    - 전각 기호·굽은 따옴표 → ASCII
    - 줄 머리말 'TKC:' 제거 · 줄 끝 마침표(. 。) 제거 · 공백 뒤 '#' 주석 제거 (따옴표 안은 건드리지 않음)
    - 줄 구분은 유지(여러 줄 = 여러 문장)"""
    s = tkc.strip()
    m = RE_FENCE.search(s)
    if m:
        s = m.group(1)
    s = _ascii_outside_quotes(s.strip().strip("`"))
    out = []
    for line in s.splitlines():
        line = re.sub(r"^\s*(?:TKC|tkc)\s*:\s*", "", line)
        line = _strip_comment(line)
        line = " ".join(line.split())
        if line.count('"') % 2 == 0:
            line = re.sub(r"\s*[.。]+$", "", line)
        if line:
            out.append(line)
    return "\n".join(out)


def fallback_tkc(source: str) -> str:
    # v0.2 리터럴은 큰따옴표를 담지 못함 → ″(U+2033)로 치환하고 raw 에 원문 그대로 보존
    if len(source.splitlines()) > 1:
        return "\n".join(fallback_tkc(line) for line in source.splitlines() if line.strip())
    return 'Ls:"' + source.replace('"', "\u2033") + '"'


def literal_warnings(irs, source):
    """환각 검사: 리터럴·페이로드 값과 프로토콜 작업 번호가 원문의 부분 문자열인지."""
    if not source:
        return []
    out = []
    if len(irs) > 1:
        lines = [s for s in source.splitlines() if s.strip()]
        if len(lines) == 1:
            if __package__:
                from .partial_parser import split_sentences
            else:
                from partial_parser import split_sentences
            lines = split_sentences(source)
        if len(lines) == len(irs):
            return [w for ir, line in zip(irs, lines) for w in literal_warnings([ir], line)]
    for ir in irs:
        for n in ir["nodes"]:
            v = n.get("value") if n.get("kind") == "literal" else n.get("payload")
            if v and v not in source:
                out.append(f"LITERAL_NOT_IN_SOURCE: {n['id']} '{v}'")
            # 작업 번호는 숫자 경계로 대조: '17번' 안의 '7' 은 7번이 아님
            if n.get("kind") == "protocol" and n.get("ref") and \
                    not re.search(rf"(?<!\d){re.escape(n['ref'])}(?!\d)", source):
                out.append(f"REF_NOT_IN_SOURCE: {n['id']} {n['proto']}{n['ref']}")
    return out


REASON = {"s": "unregistered", "n": "number_unit", "d": "date", "p": "path", "u": "url", "c": "code",
          "v": "unregistered", "t": "date"}


def preserved(irs):
    """codec-io-v0.1.json preserved_literal 목록 (리터럴 노드 + 리터럴 페이로드)."""
    if isinstance(irs, dict):
        irs = [irs]
    out = []
    for n in (n for ir in irs for n in ir["nodes"]):
        if n.get("kind") == "literal":
            t, v = n["litType"], n["value"]
        elif n.get("kind") == "protocol" and n.get("payload") is not None:
            t, v = n.get("payloadType", "s"), n["payload"]
        else:
            continue
        out.append({"surface": v, "litType": t, "value": v, "reason": REASON[t]})
    return out


HALLUCINATION = ("LITERAL_NOT_IN_SOURCE", "REF_NOT_IN_SOURCE")


def judge(tkc: str, source: str | None = None, strict_source: bool = False) -> dict:
    """codec/schema/codec-io-v0.1.json 의 codec_response 형식으로 반환.
    strict_source=True 면 환각 경고(리터럴·작업번호가 원문에 없음)를 오류로 보고 원문 폴백한다."""
    res = _judge(tkc, source, strict_source)
    res["ok"] = res["status"] in ("ok", "repaired")
    res.setdefault("errors", [])
    res.setdefault("warnings", [])
    if res["status"] == "fallback":
        res["preserved_literals"] = [{"surface": source, "litType": "s", "value": source.replace('"', "\u2033"),
                                      "reason": "fallback"}]
    else:
        res["preserved_literals"] = preserved(res.pop("_irs")) if res.get("_irs") else []
    res.pop("_irs", None)
    return res


def _judge(tkc: str, source: str | None = None, strict_source: bool = False) -> dict:
    res = {"direction": "encode", "input": tkc, "source": source}
    passed = []                                            # (status, irs, canon, warnings)
    for status, cand in (("ok", tkc), ("repaired", repair(tkc))):
        if status == "repaired" and cand == tkc:
            continue
        irs, canon, errs = _check(cand)
        if errs:
            res.setdefault("errors", []).extend(f"[{status}] {x}" for x in errs)
            continue
        warns = literal_warnings(irs, source)
        if strict_source and any(w.startswith(HALLUCINATION) for w in warns):
            res.setdefault("errors", []).extend(f"[{status}] HALLUCINATION: {w}" for w in warns)
            continue
        passed.append((status, irs, canon, warns))
        if not passed[-1][3]:                              # 경고 없는 첫 통과안 채택
            break
    if passed:
        # 원문 그대로도 통과하지만 환각 경고가 있고, 보정안이 경고가 더 적으면 보정안 채택
        # (예: 굽은 따옴표 “…” 가 리터럴 값에 섞여 들어간 경우)
        status, irs, canon, warns = min(passed, key=lambda p: len(p[3]))
        res.update(status=status, tkc=canon, errors=[], warnings=list(warns))
        if D is not None and hasattr(D, "korean"):
            try:
                res["korean"] = "\n".join(D.korean(ir) for ir in irs)
            except Exception as e:  # 디코더 실패는 검증 실패가 아님
                res["warnings"].append(f"DECODE: {type(e).__name__}: {e}")
        if len(irs) == 1:                                  # 여러 문장이면 ir 생략(계약상 ir 은 단일 객체)
            res["ir"] = irs[0]
        res["_irs"] = irs
        return res
    if source is None:
        res.update(status="reject", tkc=None)
        return res
    res.update(status="fallback", tkc=fallback_tkc(source), raw=source)
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description="토결 코덱 TKC 검증기")
    ap.add_argument("tkc", nargs="?")
    ap.add_argument("--source", help="원문(폴백·리터럴 대조용)")
    ap.add_argument("--jsonl", metavar="FILE", help='{"source","tkc"} JSONL 일괄 검증 ("-" = stdin)')
    ap.add_argument("--ir", action="store_true", help="결과에 JSON IR 포함")
    ap.add_argument("--strict-source", action="store_true", help="환각(원문에 없는 리터럴·작업번호)을 오류로 → 폴백")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    if a.jsonl:
        fh = sys.stdin if a.jsonl == "-" else open(a.jsonl, encoding="utf-8")
        stats = {}
        for line in fh:
            if not line.strip():
                continue
            rec = json.loads(line)
            r = judge(rec.get("tkc", ""), rec.get("source"), a.strict_source)
            r.pop("ir", None) if not a.ir else None
            stats[r["status"]] = stats.get(r["status"], 0) + 1
            print(json.dumps(r, ensure_ascii=False))
        print(json.dumps({"summary": stats}, ensure_ascii=False), file=sys.stderr)
        return 0
    if a.tkc is None:
        ap.error("TKC 또는 --jsonl 필요")
    r = judge(a.tkc, a.source, a.strict_source)
    if not a.ir:
        r.pop("ir", None)
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return {"ok": 0, "repaired": 0, "fallback": 3}.get(r["status"], 2)


if __name__ == "__main__":
    sys.exit(main())
