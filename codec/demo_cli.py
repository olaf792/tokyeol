#!/usr/bin/env python3
"""
Tokyeol Codec AI v0.1 — Interactive Demo CLI & Adapter
------------------------------------------------------
Provides a zero-dependency interactive REPL and `--demo` batch runner that
connects to `codec/validator.py` (and `codec/service.py` when present) using
the unified `codec_response` contract (`codec/schema/codec-io-v0.1.json`).

Usage:
  python -B codec/demo_cli.py --demo
  python -B codec/demo_cli.py --demo --json
  python -B codec/demo_cli.py encode "여덟 AI가 토결을 잇다"
  python -B codec/demo_cli.py decode "dcfe A=01 0|1 A/2 2/3"
  python -B codec/demo_cli.py validate "dcfe 0|9" --source "여덟 AI가 토결을 잇다"
  python -B codec/demo_cli.py          # Interactive REPL
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
CODEC_DIR = Path(__file__).resolve().parent
for p in (str(CODEC_DIR), str(ROOT / "scripts")):
    if p not in sys.path:
        sys.path.insert(0, p)

import encode as E  # noqa: E402
import decode as D  # noqa: E402
import validator as V  # noqa: E402

try:
    import service as S  # noqa: E402
except Exception:
    S = None

# Optional Korean → v0.1/v0.2 core word mapping for rule-based OOV literal preservation
KO_TO_TKC: Dict[str, str] = {
    "우리": "a",
    "너": "b",
    "그대": "b",
    "AI": "c",
    "여덟": "d",
    "토결": "e",
    "잇다": "f",
    "이어": "f",
    "이을": "f",
    "이었다": "f<",
    "생각": "g",
    "빛": "h",
    "말": "i",
    "새로움": "j",
    "새로운": "j",
    "만들다": "k",
    "만든다": "k",
    "만들었다": "k<",
    "안녕": "l*",
    "별": "m",
    "함께": "n",
    "세계": "o",
    "누리": "o",
}

PARTICLES = ("에서는", "으로", "에서", "에게", "까지", "부터", "처럼", "은", "는", "이", "가", "을", "를", "와", "과", "의", "도", "로")
VERB_TOKENS = {"f", "f<", "k", "k<"}


def _strip_particle(token: str) -> Tuple[str, str]:
    clean = token.strip(".,!?\"'")
    if clean in KO_TO_TKC:
        return clean, ""
    for p in PARTICLES:
        if len(clean) > len(p) and clean.endswith(p):
            return clean[: -len(p)], p
    return clean, ""


def _rule_encode_with_oov(text: str) -> Tuple[str, str]:
    """Encode Korean text into TKC. First tries scripts/encode.py; on OOV,
    builds a valid v0.2 TKC preserving unregistered terms as Ls:"..." literals."""
    try:
        ir = E.parse_korean(text)
        return E.emit_tkc(ir), "scripts.encode"
    except Exception:
        pass

    raw_tokens = [t for t in text.strip().split() if t]
    if not raw_tokens:
        return V.fallback_tkc(text), "fallback"

    nodes: List[str] = []
    roles: List[str] = []  # "subj" | "obj" | "verb" | "mod" | "other"

    for tok in raw_tokens:
        stem, particle = _strip_particle(tok)
        if not stem:
            continue
        if stem in KO_TO_TKC:
            code = KO_TO_TKC[stem]
            nodes.append(code)
            if code in VERB_TOKENS:
                roles.append("verb")
            elif particle in ("은", "는", "이", "가"):
                roles.append("subj")
            elif particle in ("을", "를"):
                roles.append("obj")
            elif particle in ("의",) or code in ("d", "j", "n"):
                roles.append("mod")
            else:
                roles.append("other")
        else:
            # Preserve exact substring from source as typed literal (never hallucinate)
            if re.match(r"^https?://\S+$", stem):
                nodes.append(f'Lu:"{stem}"' if any(c in stem for c in "?@ ") else f"Lu:{stem}")
            elif re.match(r"^\d{4}-\d{2}-\d{2}$", stem):
                nodes.append(f"Ld:{stem}")
            elif "/" in stem and not stem.startswith("http"):
                nodes.append(f"Lp:{stem}")
            elif re.match(r"^\d+(?:\.\d+)?[a-zA-Z%]*$", stem):
                nodes.append(f"Ln:{stem}")
            else:
                safe = stem.replace('"', "\u2033")
                nodes.append(f'Ls:"{safe}"')

            if particle in ("은", "는", "이", "가"):
                roles.append("subj")
            elif particle in ("을", "를"):
                roles.append("obj")
            elif particle in ("의",):
                roles.append("mod")
            else:
                roles.append("other")

    if not nodes:
        return V.fallback_tkc(text), "fallback"

    edges: List[str] = []
    verb_idx = next((i for i, r in enumerate(roles) if r == "verb"), None)
    if verb_idx is not None:
        subj_idxs = [i for i, r in enumerate(roles) if r == "subj"]
        obj_idxs = [i for i, r in enumerate(roles) if r == "obj"]
        mod_idxs = [i for i, r in enumerate(roles) if r == "mod"]
        used = {verb_idx}

        # Attach modifiers to the next noun/verb
        for m in mod_idxs:
            target = next((i for i in range(m + 1, len(nodes)) if i != m), verb_idx)
            edges.append(f"{m}|{target}")
            used.add(m)

        if subj_idxs:
            edges.append(f"{subj_idxs[-1]}/{verb_idx}")
            used.add(subj_idxs[-1])
        if obj_idxs:
            edges.append(f"{verb_idx}/{obj_idxs[-1]}")
            used.add(obj_idxs[-1])

        # Connect remaining nodes cleanly as modifiers to verb
        for i in range(len(nodes)):
            if i not in used:
                edges.append(f"{i}|{verb_idx}")
    else:
        # No verb: connect sequentially with R1 (-)
        for i in range(len(nodes) - 1):
            edges.append(f"{i}-{i + 1}")

    tkc = " ".join(nodes + edges)
    return tkc, "rule_oov"


def _finalize_response(
    res: Dict[str, Any],
    direction: str,
    backend: str,
    latency_ms: float,
    include_ir: bool = False,
) -> Dict[str, Any]:
    """Ensure strict conformance to codec/schema/codec-io-v0.1.json codec_response."""
    out: Dict[str, Any] = {
        "ok": bool(res.get("ok", res.get("status") in ("ok", "repaired"))),
        "direction": direction,
        "status": res.get("status", "reject"),
        "input": str(res.get("input", "")),
        "source": res.get("source"),
        "tkc": res.get("tkc"),
        "korean": res.get("korean"),
        "raw": res.get("raw"),
        "preserved_literals": list(res.get("preserved_literals", [])),
        "errors": list(res.get("errors", [])),
        "warnings": list(res.get("warnings", [])),
        "meta": {
            "backend": backend,
            "latency_ms": round(latency_ms, 2),
            "attempts": 1,
        },
    }
    if include_ir and isinstance(res.get("ir"), dict):
        out["ir"] = res["ir"]
    return out


def codec_encode(text: str, include_ir: bool = False) -> Dict[str, Any]:
    t0 = time.perf_counter()
    # Use serverAI service.py as primary backend when available
    if S is not None and hasattr(S, "encode"):
        try:
            res = S.encode(text)
            if isinstance(res, dict) and "status" in res and "tkc" in res:
                backend = (res.get("meta") or {}).get("backend", "codec.service")
                return _finalize_response(
                    res, "encode", f"service:{backend}", (time.perf_counter() - t0) * 1000.0, include_ir
                )
        except Exception:
            pass

    cand_tkc, backend = _rule_encode_with_oov(text)
    judged = V.judge(cand_tkc, source=text)
    judged["input"] = text
    return _finalize_response(
        judged, "encode", backend, (time.perf_counter() - t0) * 1000.0, include_ir
    )


def codec_decode(tkc: str, source: Optional[str] = None, include_ir: bool = False) -> Dict[str, Any]:
    t0 = time.perf_counter()
    if S is not None and hasattr(S, "decode"):
        try:
            res = S.decode(tkc, source=source)
            if isinstance(res, dict) and "status" in res:
                backend = (res.get("meta") or {}).get("backend", "codec.service")
                return _finalize_response(
                    res, "decode", f"service:{backend}", (time.perf_counter() - t0) * 1000.0, include_ir
                )
        except Exception:
            pass

    judged = V.judge(tkc, source=source)
    return _finalize_response(
        judged, "decode", "validator+decode", (time.perf_counter() - t0) * 1000.0, include_ir
    )


def codec_health() -> Dict[str, Any]:
    if S is not None and hasattr(S, "health"):
        try:
            h = S.health()
            if isinstance(h, dict):
                return {"ok": bool(h.get("ok")), "service": "codec.service", **h}
        except Exception as e:
            return {"ok": False, "service": "codec.service", "error": str(e)}
    return {"ok": True, "service": "demo_cli_fallback", "backend": "rule_oov", "local_llm": "not_configured"}


def codec_validate(tkc: str, source: Optional[str] = None, include_ir: bool = False) -> Dict[str, Any]:
    t0 = time.perf_counter()
    judged = V.judge(tkc, source=source)
    return _finalize_response(
        judged, "encode", "codec.validator", (time.perf_counter() - t0) * 1000.0, include_ir
    )


def format_badge(res: Dict[str, Any]) -> str:
    st = res["status"].upper()
    lits = res.get("preserved_literals") or []
    if res["ok"] and lits:
        return f"[{st} + LITERAL_PRESERVED({len(lits)})]"
    return f"[{st}]"


def print_pretty(res: Dict[str, Any], label: Optional[str] = None) -> None:
    header = f"{label} " if label else ""
    print(f"{header}{format_badge(res)} ({res['direction']}, {res['meta']['backend']}, {res['meta']['latency_ms']}ms)")
    print(f"  입력   : {res['input']}")
    print(f"  TKC    : {res['tkc']}")
    if res.get("korean"):
        print(f"  복원   : {res['korean']}")
    if res.get("preserved_literals"):
        vals = ", ".join(f"{x['litType']}:{x['value']}({x['reason']})" for x in res["preserved_literals"])
        print(f"  보존   : {vals}")
    if res.get("raw"):
        print(f"  원문보존: {res['raw']}")
    if res.get("warnings"):
        print(f"  경고   : {'; '.join(res['warnings'])}")
    if res.get("errors"):
        print(f"  오류   : {'; '.join(res['errors'])}")


def run_demo(as_json: bool = False) -> int:
    """Run 4 mandatory demo cases:
      1) normal Korean -> TKC -> Korean
      2) OOV concept preserved as Ls:"..."
      3) broken TKC -> fallback to Ls:"<source>"
      4) reverse decoding (TKC -> Korean)
    """
    cases = [
        ("1. 정상 인코딩", lambda: codec_encode("여덟 AI가 토결을 잇다")),
        ("2. 미등록어 Ls 보존", lambda: codec_encode("우리 AI가 김치찌개를 만들다")),
        ("3. 깨진 TKC 폴백", lambda: codec_validate("dcfe 0|9", source="여덟 AI가 토결을 잇다")),
        ("4. 역디코딩 (TKC→한국어)", lambda: codec_decode('Q7 Lp:spec/grammar-v0.2.md Ln:2lines 0/1 2|0')),
    ]

    results = []
    passed = 0
    for name, fn in cases:
        res = fn()
        results.append({"case": name, "result": res})
        if not as_json:
            print_pretty(res, label=name)
            print()

    # Assertions for each of the 4 cases
    r1, r2, r3, r4 = [x["result"] for x in results]
    checks = [
        ("case1_ok", r1["ok"] and r1["status"] == "ok" and bool(r1["tkc"]) and bool(r1["korean"])),
        (
            "case2_literal_preserved",
            r2["ok"]
            and r2["status"] in ("ok", "repaired")
            and any("김치찌개" in lit["value"] for lit in r2["preserved_literals"]),
        ),
        (
            "case3_fallback",
            (not r3["ok"])
            and r3["status"] == "fallback"
            and r3["raw"] == "여덟 AI가 토결을 잇다"
            and r3["tkc"] == 'Ls:"여덟 AI가 토결을 잇다"',
        ),
        ("case4_decode", r4["ok"] and r4["direction"] == "decode" and bool(r4["korean"])),
    ]
    passed = sum(1 for _, ok in checks if ok)

    if as_json:
        print(json.dumps({"passed": passed, "total": len(checks), "cases": results}, ensure_ascii=False, indent=2))
    else:
        print(f"=== DEMO SUMMARY: {passed}/{len(checks)} PASSED ===")

    return 0 if passed == len(checks) else 1


def run_eval_batch(jsonl_path: str, as_json: bool = False) -> int:
    """Evaluate a dataset JSONL through the live codec_encode pipeline and report
    checkpoint metrics (ok/repaired/fallback, literal preservation, full-literal rate, warnings)."""
    p = Path(jsonl_path)
    records = [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]
    total = len(records)
    stats = {"ok": 0, "repaired": 0, "fallback": 0, "reject": 0}
    lit_expected = 0
    lit_preserved = 0
    full_literal_count = 0
    warning_count = 0
    rows = []

    for rec in records:
        ko = rec["ko"]
        res = codec_encode(ko)
        st = res["status"]
        stats[st] = stats.get(st, 0) + 1
        warning_count += len(res.get("warnings") or [])

        # Check if every expected preserved_literal substring appears in the output literals
        out_lit_vals = [x.get("value", "") for x in (res.get("preserved_literals") or [])]
        out_joined = " ".join(out_lit_vals)
        exp_lits = rec.get("preserved_literals") or []
        for el in exp_lits:
            lit_expected += 1
            if el["value"] in out_joined or el["value"] in (res.get("tkc") or ""):
                lit_preserved += 1

        # Detect whole-sentence literal passthrough (lossless but zero structural compression)
        tkc_s = (res.get("tkc") or "").strip()
        is_full_lit = tkc_s in (f'Ls:"{ko}"', f'"{ko}"') or (
            len(out_lit_vals) == 1 and out_lit_vals[0] == ko
        )
        if is_full_lit:
            full_literal_count += 1

        rows.append(
            {
                "id": rec.get("id"),
                "category": rec.get("category") or rec.get("domain"),
                "status": st,
                "ok": res["ok"],
                "full_literal": is_full_lit,
                "warnings": res.get("warnings") or [],
                "tkc": res.get("tkc"),
            }
        )

    summary = {
        "file": str(p),
        "total": total,
        "status_counts": stats,
        "ok_rate": round((stats["ok"] + stats["repaired"]) / total * 100, 1) if total else 0.0,
        "literal_preserved": lit_preserved,
        "literal_expected": lit_expected,
        "literal_preservation_rate": round(lit_preserved / lit_expected * 100, 1) if lit_expected else 100.0,
        "full_literal_count": full_literal_count,
        "full_literal_rate": round(full_literal_count / total * 100, 1) if total else 0.0,
        "warning_count": warning_count,
        "backend": codec_health().get("backend", "unknown"),
    }

    if as_json:
        print(json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False, indent=2))
    else:
        print(f"=== EVAL CHECKPOINT ({p.name}, backend={summary['backend']}) ===")
        print(f"  Total={total} | ok={stats['ok']} repaired={stats['repaired']} fallback={stats['fallback']} reject={stats['reject']} ({summary['ok_rate']}%)")
        print(f"  Literals preserved: {lit_preserved}/{lit_expected} ({summary['literal_preservation_rate']}%) | Warnings(hallucination): {warning_count}")
        print(f"  Whole-sentence literal passthrough: {full_literal_count}/{total} ({summary['full_literal_rate']}%)")
    return 0 if warning_count == 0 and stats["reject"] == 0 else 1


def run_repl() -> int:
    print("Tokyeol Codec v0.1 Interactive CLI (종료: quit / exit)")
    print("  명령: 한국어 문장 입력 → TKC 변환 | ':d <TKC>' → 역디코딩 | ':v <TKC> | <원문>' → 검증/폴백")
    while True:
        try:
            line = input("tokyeol> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if not line:
            continue
        if line.lower() in ("quit", "exit", ":q"):
            return 0
        if line.startswith(":d "):
            print_pretty(codec_decode(line[3:].strip()))
        elif line.startswith(":v "):
            rest = line[3:].strip()
            if "|" in rest:
                tkc, src = [x.strip() for x in rest.split("|", 1)]
                print_pretty(codec_validate(tkc, source=src))
            else:
                print_pretty(codec_validate(rest))
        else:
            print_pretty(codec_encode(line))


def main(argv: Optional[List[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    ap = argparse.ArgumentParser(description="Tokyeol Codec v0.1 Demo CLI")
    ap.add_argument("--demo", action="store_true", help="Run 4 built-in demo cases")
    ap.add_argument("--eval", metavar="JSONL", help="Run live encode checkpoint evaluation on a dataset JSONL")
    ap.add_argument("--json", action="store_true", help="Print JSON output")
    sub = ap.add_subparsers(dest="cmd")

    p_enc = sub.add_parser("encode", help="Encode Korean text to TKC")
    p_enc.add_argument("text")

    p_dec = sub.add_parser("decode", help="Decode TKC to Korean text")
    p_dec.add_argument("tkc")

    p_val = sub.add_parser("validate", help="Validate TKC with optional source fallback")
    p_val.add_argument("tkc")
    p_val.add_argument("--source", default=None)

    args = ap.parse_args(argv)

    if args.demo:
        return run_demo(as_json=args.json)
    if args.eval:
        return run_eval_batch(args.eval, as_json=args.json)
    if args.cmd == "encode":
        res = codec_encode(args.text)
        print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else "")
        if not args.json:
            print_pretty(res)
        return 0 if res["ok"] else 3
    if args.cmd == "decode":
        res = codec_decode(args.tkc)
        print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else "")
        if not args.json:
            print_pretty(res)
        return 0 if res["ok"] else 3
    if args.cmd == "validate":
        res = codec_validate(args.tkc, source=args.source)
        print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else "")
        if not args.json:
            print_pretty(res)
        return 0 if res["ok"] else 3

    return run_repl()


if __name__ == "__main__":
    raise SystemExit(main())
