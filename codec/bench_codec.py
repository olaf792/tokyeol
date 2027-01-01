#!/usr/bin/env python3
"""토결 코덱 벤치마크 v0.1 — 평가셋 JSONL 로 코덱(또는 정답 데이터 자체)을 채점한다.

  python -B codec/bench_codec.py                                 # 정답 TKC 자체 점검 (데이터 품질)
  python -B codec/bench_codec.py --pred preds.jsonl              # 모델 출력 {"id","tkc"} 채점
  python -B codec/bench_codec.py --service                       # codec/service.py 로 직접 인코딩해 채점
  python -B codec/bench_codec.py --data codec/data/seed_v01.jsonl --json report.json

지표
  - 판정 비율: validator.judge 의 ok / repaired / fallback / reject
  - 리터럴 위반: 리터럴 값이 원문(ko)의 부분 문자열이 아닌 건수 (LITERAL_NOT_IN_SOURCE)
  - 정답 IR 일치: 예측 TKC 의 IR 이 정답 TKC 의 IR 과 구조적으로 같은 비율 (--gold 모드는 자기 자신이라 항상 100%)
  - 왕복 안정: 예측 TKC → IR → 정규 TKC → IR 이 같은 비율
  - 한국어 복원: decode.korean 이 오류 없이 문장을 낸 비율 (의미 일치는 IR 일치로 판단)
  - 토큰 절감률: 1 - 토큰(TKC 정규형) / 토큰(원문). tiktoken 이 있으면 실측, 없으면 bench_tokens.approx_tokens 근사
종료 코드: 0 = 실행 완료(지표는 리포트로 판단), 2 = 입력 오류
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "scripts"))
import validator as V  # noqa: E402
import encode as E  # noqa: E402
import bench_tokens as BT  # noqa: E402

DEFAULT_DATA = HERE / "data" / "eval_v01.jsonl"


def load_jsonl(path):
    out = []
    for i, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise SystemExit(f"bench error: {path}:{i} JSON 오류 {e}")
    return out


def service_encoder():
    """agent-d codec/service.py 어댑터. encode(text) 또는 CodecService().encode(text) 가 tkc 를 담은 dict/str 반환 가정."""
    try:
        import service  # type: ignore
    except ImportError as e:
        raise SystemExit(f"bench error: codec/service.py 를 불러올 수 없음 ({e})")
    fn = getattr(service, "encode", None)
    if fn is None and hasattr(service, "CodecService"):
        fn = service.CodecService().encode
    if fn is None:
        raise SystemExit("bench error: service.encode 또는 CodecService.encode 가 없음")

    def run(text):
        r = fn(text)
        return r.get("tkc") if isinstance(r, dict) else r
    return run


def is_whole_literal(ir, source):
    """노드가 리터럴 하나뿐이고 그 값이 원문 전체(″ 치환 포함)면 구조 분해를 포기한 출력."""
    if not ir or len(ir["nodes"]) != 1 or ir["nodes"][0].get("kind") != "literal":
        return False
    v = ir["nodes"][0]["value"].strip()
    return v in (source.strip(), source.strip().replace('"', "\u2033"))


def ir_or_none(tkc):
    try:
        ir = E.parse_tkc(tkc)
        return ir if not E.validate(ir) else None
    except E.EncodeError:
        return None


def main(argv=None):
    ap = argparse.ArgumentParser(description="토결 코덱 벤치마크")
    ap.add_argument("--data", default=str(DEFAULT_DATA), help="평가셋 JSONL (기본 codec/data/eval_v01.jsonl)")
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--pred", metavar="FILE", help='예측 JSONL {"id","tkc"}')
    src.add_argument("--service", action="store_true", help="codec/service.py 로 인코딩")
    src.add_argument("--perturb", action="store_true",
                     help="정답 TKC 에 LLM 흔한 잡음(펜스·설명문·전각·마침표·머리말·깨짐)을 넣어 검증기 보정/폴백 채점")
    ap.add_argument("--json", metavar="FILE", help="상세 리포트 JSON 저장")
    ap.add_argument("--report", nargs="?", const=str(HERE / "reports"), metavar="DIR",
                    help="codec/reports/ 에 md+json 저장하고 같은 모드·데이터의 직전 리포트와 비교")
    ap.add_argument("--label", default="", help="리포트 이름 꼬리표")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")

    data = load_jsonl(a.data)
    mode = "gold"
    preds = {r["id"]: r["tkc"] for r in data}
    if a.pred:
        mode, preds = "pred", {r["id"]: r.get("tkc") or "" for r in load_jsonl(a.pred)}
    elif a.service:
        mode, enc = "service", service_encoder()
        preds = {r["id"]: enc(r["ko"]) or "" for r in data}
    elif a.perturb:
        mode, data, preds = "perturb", *perturb(data)

    toks, tok_note = BT.load_tokenizers()
    counters = [("approx", BT.approx_tokens)] + list(toks.items())
    status = {"ok": 0, "repaired": 0, "fallback": 0, "reject": 0}
    lit_viol = ref_viol = ir_match = stable = decoded = missing = 0
    lit_gold = lit_kept = lit_lossless = 0                                # 리터럴 보존율 = 정답 리터럴 값이 출력에 남은 비율
    expect_ok = 0                                          # perturb 모드: 기대 판정과 일치
    full_lit = 0                                           # 구조 분해 없이 원문 전체를 Ls 하나로 넘긴 건수
    tok_sum = {name: [0, 0] for name, _ in counters}      # [원문, TKC]
    rows = []
    for r in data:
        pred = preds.get(r["id"])
        if pred is None:
            missing += 1
            pred = ""
        j = V.judge(pred, r["ko"])
        status[j["status"]] += 1
        viol = [w for w in j["warnings"] if w.startswith(("LITERAL_NOT_IN_SOURCE", "REF_NOT_IN_SOURCE"))]
        lit_viol += sum(w.startswith("LITERAL") for w in viol)
        ref_viol += sum(w.startswith("REF") for w in viol)
        gold_vals = [x["value"] for x in r.get("preserved_literals") or []] or \
            [x["value"] for x in V.preserved(ir_or_none(r["tkc"]) or {"nodes": []})]
        out_vals = {x["value"] for x in j["preserved_literals"]}
        if j["status"] == "fallback":                      # 원문 통째 보존 → 리터럴은 손실 없음
            out_vals = set(gold_vals)
        lit_gold += len(gold_vals)
        lit_kept += sum(v in out_vals for v in gold_vals)
        lit_lossless += sum(any(v in o for o in out_vals) for v in gold_vals)   # 더 큰 리터럴 안에라도 그대로 있음
        if "expect" in r:
            expect_ok += j["status"] == r["expect"]
        whole = is_whole_literal(ir_or_none(j["tkc"]) if j["tkc"] else None, r["ko"]) or j["status"] == "fallback"
        full_lit += whole
        gold_ir, pred_ir = ir_or_none(r["tkc"]), ir_or_none(j["tkc"]) if j["tkc"] else None
        same = bool(gold_ir and pred_ir and E.canonical(gold_ir) == E.canonical(pred_ir))
        ir_match += same
        st = bool(pred_ir and E.canonical(E.parse_tkc(E.emit_tkc(pred_ir))) == E.canonical(pred_ir))
        stable += st
        decoded += bool(j.get("korean"))
        out_tkc = j["tkc"] or ""
        for name, fn in counters:
            tok_sum[name][0] += fn(r["ko"])
            tok_sum[name][1] += fn(out_tkc) if out_tkc else 0
        rows.append({"id": r["id"], "category": r.get("category"), "status": j["status"], "ir_match": same,
                     "expect": r.get("expect"), "whole_literal": whole,
                     "stable": st, "literal_violations": viol, "errors": j["errors"][:3],
                     "ko": r["ko"], "tkc": out_tkc, "korean": j.get("korean")})

    n = len(data)
    pct = lambda x: f"{(100 * x / n):.1f}%" if n else "-"
    saving = {name: (1 - t / o if o else 0.0) for name, (o, t) in tok_sum.items()}
    lines = [
        f"# 토결 코덱 벤치 ({mode}) — {Path(a.data).name}, {n}건",
        f"- 토크나이저: {tok_note}",
        "- 판정: " + " · ".join(f"{k} {v} ({pct(v)})" for k, v in status.items()),
        f"- 환각: 리터럴 부분 문자열 위반 {lit_viol}건 · 작업번호 위반 {ref_viol}건",
        f"- 리터럴 보존율(정답과 같은 단위): {lit_kept}/{lit_gold}" + (f" ({100 * lit_kept / lit_gold:.1f}%)" if lit_gold else "")
        + f" · 무손실 포함: {lit_lossless}/{lit_gold}" + (f" ({100 * lit_lossless / lit_gold:.1f}%)" if lit_gold else ""),
        f"- 정답 IR 일치: {ir_match}/{n} ({pct(ir_match)})" + (" ※ gold 모드는 자기 대조" if mode == "gold" else ""),
        f"- 왕복 안정(TKC→IR→TKC): {stable}/{n} ({pct(stable)})",
        f"- 한국어 복원 성공: {decoded}/{n} ({pct(decoded)})",
        f"- 구조 분해 실패(원문 전체 리터럴·폴백): {full_lit}/{n} ({pct(full_lit)})",
        "- 토큰(원문 → TKC, 절감률): " + " · ".join(
            f"{name} {o}→{t} ({saving[name] * 100:+.1f}%)".replace("+", "") for name, (o, t) in tok_sum.items()),
    ]
    if mode == "perturb":
        lines.append(f"- 기대 판정 일치(잡음→repaired, 깨짐→fallback): {expect_ok}/{n} ({pct(expect_ok)})")
    if missing:
        lines.append(f"- 예측 누락: {missing}건 (빈 출력으로 채점)")
    if mode == "perturb":
        bad = [x for x in rows if x["status"] != x["expect"] or (x["expect"] == "repaired" and not x["ir_match"])]
    else:
        bad = [x for x in rows if x["status"] not in ("ok", "repaired") or x["literal_violations"] or not x["ir_match"]]
    if bad:
        lines.append("- 문제 항목:")
        lines += [f"  - {x['id']} [{x['status']}] IR일치={x['ir_match']} 위반={x['literal_violations']} "
                  f"오류={x['errors'][:1]}" for x in bad]
    summary = {"mode": mode, "data": Path(a.data).name, "n": n, "status": status,
               "literal_violations": lit_viol, "ref_violations": ref_viol,
               "literal_recall": [lit_kept, lit_gold], "literal_lossless": [lit_lossless, lit_gold], "ir_match": ir_match, "stable": stable,
               "decoded": decoded, "whole_literal": full_lit, "expect_ok": expect_ok if mode == "perturb" else None,
               "tokens": tok_sum, "token_saving": saving, "tokenizer": tok_note}
    if a.report:
        lines += compare_previous(Path(a.report), summary)
    print("\n".join(lines))
    full = dict(summary, rows=rows)
    if a.json:
        Path(a.json).write_text(json.dumps(full, ensure_ascii=False, indent=2), encoding="utf-8")
    if a.report:
        save_report(Path(a.report), summary, full, lines, a.label)
    return 0


KEYS = [("ok", lambda s: s["status"]["ok"]), ("repaired", lambda s: s["status"]["repaired"]),
        ("fallback", lambda s: s["status"]["fallback"]), ("reject", lambda s: s["status"]["reject"]),
        ("환각(리터럴)", lambda s: s["literal_violations"]), ("환각(작업번호)", lambda s: s.get("ref_violations", 0)),
        ("리터럴보존", lambda s: s["literal_recall"][0]), ("IR일치", lambda s: s["ir_match"]),
        ("왕복안정", lambda s: s["stable"]), ("원문통리터럴", lambda s: s.get("whole_literal", 0)), ("기대판정", lambda s: s.get("expect_ok") or 0)]


def compare_previous(rdir, cur):
    prev = sorted(rdir.glob(f"bench_{cur['mode']}_{Path(cur['data']).stem}_*.json"))
    if not prev:
        return ["- 직전 리포트: 없음 (첫 기록)"]
    old = json.loads(prev[-1].read_text(encoding="utf-8"))
    diffs = [f"{k} {f(old)}→{f(cur)}" for k, f in KEYS if f(old) != f(cur)]
    return [f"- 직전 리포트({prev[-1].name}) 대비: " + (", ".join(diffs) if diffs else "변화 없음")]


def save_report(rdir, summary, full, lines, label):
    import datetime
    rdir.mkdir(parents=True, exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    stem = f"bench_{summary['mode']}_{Path(summary['data']).stem}_{ts}" + (f"_{label}" if label else "")
    (rdir / f"{stem}.json").write_text(json.dumps(full, ensure_ascii=False, indent=2), encoding="utf-8")
    (rdir / f"{stem}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def fullwidth(t):
    """따옴표 밖 첫 구조 기호 1개를 전각으로 바꾼다 (모델이 전각 기호를 섞어 내는 경우)."""
    table = {"|": "｜", "/": "／", "=": "＝", "~": "～", "-": "－", "@": "＠", ":": "：",
             "<": "＜", ">": "＞", "!": "！", "?": "？", "*": "＊"}
    q = False
    for i, ch in enumerate(t):
        q ^= ch == '"'
        if not q and ch in table:
            return t[:i] + table[ch] + t[i + 1:]
    return t.replace('"', "“", 1) if '"' in t else t + "　"


def perturb(data):
    """정답 TKC 마다 8종 잡음 변형. 기대: 기계적 잡음 6종 repaired(정답 IR 그대로), 깨짐·문장 섞임 2종 fallback(추측 보정 금지)."""
    noises = [
        ("fence", lambda t: f"다음은 변환 결과입니다:\n```tkc\n{t}\n```\n참고하세요."),
        ("fullwidth", fullwidth),
        ("period", lambda t: t + "."),
        ("prefix", lambda t: "TKC: " + t),
        ("backtick", lambda t: f"`{t}`"),
        ("comment", lambda t: t + "  # 모델이 붙인 설명 주석"),
        ("broken", lambda t: t + " 0|99"),
        ("prose_inline", lambda t: t + " (이 문장은 위 뜻입니다)"),
    ]
    out, preds = [], {}
    for r in data:
        for name, f in noises:
            rid = f"{r['id']}~{name}"
            out.append(dict(r, id=rid, category=f"{r.get('category')}/{name}",
                            expect="fallback" if name in ("broken", "prose_inline") else "repaired"))
            preds[rid] = f(r["tkc"])
    return out, preds


if __name__ == "__main__":
    sys.exit(main())
