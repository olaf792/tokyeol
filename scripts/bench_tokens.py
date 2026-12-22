#!/usr/bin/env python3
"""토결 표기별 토큰·문자 수 비교: 한국어 원문 vs v0.1 TLN vs v0.2 TKC (+ JSON IR 참고).

  python scripts/bench_tokens.py                 # 표를 stdout 으로
  python scripts/bench_tokens.py -o bench.md     # 마크다운 파일로 저장

- 같은 뜻을 보장하려고 TLN·TKC 는 모두 하나의 JSON IR 에서 encode.py 정규 출력(emit_tln / emit_tkc)으로 만들고,
  TKC 는 다시 파싱해 원래 JSON IR 과 구조가 같은지(왕복 일치) 확인한다.
- 토크나이저: tiktoken(cl100k_base, o200k_base) 이 있으면 실측. 없으면 '근사 토큰'(아래 approx_tokens)만 계산하고,
  결과 머리말에 설치 여부를 적는다. 근사값은 BPE 실측이 아니므로 비교 경향을 보는 용도로만 쓴다.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import encode as E  # noqa: E402

CASES = [
    # (이름, 한국어 원문, 입력 형식, 입력)
    ("인사", "안녕, 토결", "ko", "안녕, 토결"),
    ("기본문", "여덟 AI가 토결을 잇다", "ko", "여덟 AI가 토결을 잇다"),
    ("첫 인사(스펙 예제1)", "안녕! 우리 여덟 AI가 함께 토결을 만든다.", "ko", "안녕! 우리 여덟 AI가 함께 토결을 만든다."),
    ("병렬·수단(스펙 예제2)", "생각과 빛을 이어 새로운 말을 만든다.", "ko", "생각과 빛을 이어 새로운 말을 만든다."),
    ("부정·인과(블라인드 C, v0.2 정규)",
     "너의 생각이 말을 만들지 않았기 때문에, 우리는 거의 확실히 새로운 빛을 잇지 않았다.",
     "tkc", "bgk<!9i af<!9jh C=01 A=C23 B=4567 0|1 C/2:9 2/3:9 4/5:9 5/7:9 6|7 A=B:9"),
    ("추론·미래(블라인드 D)",
     "우리의 새로운 생각 때문에, 혹시 미래에 너의 별이 빛을 이을지도 모른다.",
     "tkc", "ajgbmf>@25h A=12 B=0A C=34 F=C56 1|2 0|A 3|4 C/5:9 5/6:9 B=F:25'"),
    ("프로토콜·리터럴(스펙 예제3)",
     "꿀떡에게 7번 작업(spec/grammar-v0.2.md) 완료를 보고합니다. 오류는 없습니다.",
     "tkc", 'D7 Lp:spec/grammar-v0.2.md "꿀떡" 254 E! 0/1 3/0 3~2 0-4'),
]


def load_tokenizers():
    try:
        import tiktoken  # type: ignore
    except ImportError:
        return {}, "tiktoken 미설치 → 실측 불가, 근사 토큰만 표시"
    toks, notes = {}, []
    for name in ("cl100k_base", "o200k_base"):
        try:
            enc = tiktoken.get_encoding(name)
            toks[name] = lambda s, enc=enc: len(enc.encode(s))
        except Exception as e:  # 인코딩 파일 다운로드 실패 등
            notes.append(f"{name} 로드 실패({type(e).__name__})")
    note = "tiktoken 설치됨: " + ", ".join(toks) + (" / " + "; ".join(notes) if notes else "")
    return toks, note


def approx_tokens(s: str) -> int:
    """BPE 근사(휴리스틱): 한글 음절 1개=1토큰, 영문 단어 4자당 1토큰, 숫자 3자리당 1토큰,
    기호 1자=1토큰, 앞 공백은 다음 조각에 붙는다고 본다. 실측치가 아니다."""
    n = 0
    for piece in re.findall(r"[가-힣]+|[A-Za-z]+|\d+|[^\sA-Za-z\d가-힣]|\s+", s):
        if piece.isspace():
            continue
        if re.fullmatch(r"[가-힣]+", piece):
            n += len(piece)
        elif piece.isalpha():
            n += math.ceil(len(piece) / 4)
        elif piece.isdigit():
            n += math.ceil(len(piece) / 3)
        else:
            n += 1
    return n


def build(fmt, text):
    if fmt == "ko":
        return E.parse_korean(text)
    if fmt == "tkc":
        return E.parse_tkc(text)
    return E.parse_tln(text)


def same_meaning(a, b):
    key = lambda d: [(n.get("kind", "atom"), n.get("word"), n.get("value"), n.get("proto"), n.get("ref"),
                      n.get("payload"), n["tense"], n["polarity"], n["mood"], round(n["confidence"], 2))
                     for n in d["nodes"]]
    return key(a) == key(b) and E.canonical(a)[1:] == E.canonical(b)[1:]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-o", "--output", help="마크다운 결과 파일")
    a = ap.parse_args(argv)
    toks, note = load_tokenizers()
    metrics = [("근사토큰", approx_tokens)] + [(k, v) for k, v in toks.items()]

    rows, detail, totals = [], [], {}
    for name, ko, fmt, src in CASES:
        doc = build(fmt, src)
        tkc = E.emit_tkc(doc)
        rt = same_meaning(doc, E.parse_tkc(tkc))
        try:
            tln = " ".join(E.emit_tln(doc).splitlines())   # 한 줄로 이어 붙인 정규 TLN
        except E.EncodeError:
            tln = None
        js = json.dumps({k: doc[k] for k in ("nodes", "groups", "edges")}, ensure_ascii=False, separators=(",", ":"))
        reps = {"한국어": ko, "TLN v0.1": tln, "TKC v0.2": tkc, "JSON IR(min)": js}
        cells = []
        for label, s in reps.items():
            if s is None:
                cells.append("n/a")
                continue
            vals = [m(s) for _, m in metrics]
            for (mn, _), v in zip(metrics, vals):
                totals.setdefault((label, mn), 0)
                totals[(label, mn)] += v
            totals.setdefault((label, "문자"), 0)
            totals[(label, "문자")] += len(s)
            cells.append(f"{len(s)}자 / {len(s.encode('utf-8'))}B / " + " / ".join(str(v) for v in vals))
        rows.append(f"| {name} | " + " | ".join(cells) + f" | {'OK' if rt else 'FAIL'} |")
        detail.append(f"- **{name}**\n  - 한국어: `{ko}`\n  - TLN: `{tln or 'n/a (리터럴·프로토콜은 TLN v0.1 로 표기 불가)'}`\n  - TKC: `{tkc}`")

    mnames = " / ".join(m for m, _ in metrics)
    out = [
        "# 토결 토큰 비교 (bench_tokens.py)", "",
        f"- **토크나이저**: {note}",
        f"- 셀 형식: `문자 수 / UTF-8 바이트 / {mnames}`",
        "- 근사토큰 = 휴리스틱(한글 1음절=1, 영문 4자=1, 숫자 3자리=1, 기호 1자=1). BPE 실측이 아님.",
        "- TLN·TKC 는 같은 JSON IR 의 정규 출력. '왕복' = TKC → JSON IR 재파싱 시 구조 일치 여부.", "",
        "| 문장 | 한국어 | TLN v0.1 | TKC v0.2 | JSON IR(min) | 왕복 |",
        "|---|---|---|---|---|---|", *rows, "",
        "## 합계 (TLN 표기 가능한 문장만 비교하려면 '프로토콜·리터럴' 행 제외 필요)", "",
        "| 표기 | 문자 | " + " | ".join(m for m, _ in metrics) + " |",
        "|---|---|" + "---|" * len(metrics),
    ]
    for label in ("한국어", "TLN v0.1", "TKC v0.2", "JSON IR(min)"):
        out.append(f"| {label} | {totals.get((label, '문자'), 0)} | "
                   + " | ".join(str(totals.get((label, m), 0)) for m, _ in metrics) + " |")
    out += ["", "## 표기 원문", "", *detail, ""]
    text = "\n".join(out)
    if a.output:
        Path(a.output).write_text(text, encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)
    return 0 if all(r.endswith("OK |") for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
