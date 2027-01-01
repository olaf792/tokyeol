#!/usr/bin/env python3
"""토결 소형 코덱 AI v0.1 데이터셋·응답 계약·누수 차단 배치 검증 게이트.

검증 항목:
  1. JSONL 레코드 스키마 검증 (codec/schema/codec-io-v0.1.json #/$defs/dataset_record)
  2. TKC 문법·절 완결성·왕복 검증 (codec/validator.py:judge)
  3. validator.judge() 출력이 #/$defs/codec_response 계약과 일치하는지 검증
  4. preserved_literals 누락 검사 (ERR_LITERAL_LOST)
  5. 리터럴 부분 문자열 규칙 위반 검사 (LITERAL_NOT_IN_SOURCE — 원문 환각 차단)
  6. 중복 ID(DUP_ID) · 동일 파일 내 중복 ko(ERR_DUP_KO) 검사
  7. 고정 eval 셋 누수 검사 (ERR_EVAL_LEAKAGE) 및 파일 간 split 교차 누수 검사 (ERR_SPLIT_LEAKAGE)
  8. 5축 카테고리 · 문법 특성(부정/시제/인과/확신도/프로토콜/리터럴) 커버리지 리포트 출력

사용 예:
  python -B codec/schema/validate_dataset.py codec/data/train_v01.jsonl codec/data/val_v01.jsonl codec/data/test_v01.jsonl --eval-file codec/data/eval_v01.jsonl --report-md codec/reports/dataset_gate_batch1.md
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

SCHEMA_DIR = Path(__file__).resolve().parent
CODEC_DIR = SCHEMA_DIR.parent
SCHEMA_PATH = SCHEMA_DIR / "codec-io-v0.1.json"

if str(CODEC_DIR) not in sys.path:
    sys.path.insert(0, str(CODEC_DIR))
import validator as V  # noqa: E402

try:
    import jsonschema  # type: ignore
except ImportError:  # pragma: no cover
    jsonschema = None


def load_schema() -> dict[str, Any]:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def _build_validator(schema: dict[str, Any], def_name: str):
    if jsonschema is None:
        return None
    sub = {
        "$schema": schema["$schema"],
        "$defs": schema["$defs"],
        "$ref": f"#/$defs/{def_name}",
    }
    return jsonschema.Draft202012Validator(sub)


def _fallback_check_record(rec: dict[str, Any]) -> list[str]:
    errs = []
    for k in ("id", "split", "category", "ko", "tkc", "preserved_literals"):
        if k not in rec:
            errs.append(f"SCHEMA: missing required field '{k}'")
    if "split" in rec and rec["split"] not in ("train", "val", "test", "eval", "edge"):
        errs.append(f"SCHEMA: invalid split '{rec['split']}'")
    if "category" in rec and rec["category"] not in ("daily", "dev", "ops", "edge", "oov_literal"):
        errs.append(f"SCHEMA: invalid category '{rec['category']}'")
    if "preserved_literals" in rec and not isinstance(rec["preserved_literals"], list):
        errs.append("SCHEMA: preserved_literals must be an array")
    return errs


def validate_codec_response(resp: dict[str, Any], resp_validator=None) -> list[str]:
    """validator.judge() 출력이 codec-io-v0.1.json #/$defs/codec_response 와 일치하는지 검사."""
    if resp_validator is not None:
        return [
            f"CODEC_RESPONSE_SCHEMA: {'.'.join(str(p) for p in e.path) or '<root>'}: {e.message}"
            for e in resp_validator.iter_errors(resp)
        ]
    errs = []
    for k in ("ok", "status", "input", "tkc", "preserved_literals", "errors", "warnings"):
        if k not in resp:
            errs.append(f"CODEC_RESPONSE_SCHEMA: missing '{k}'")
    if resp.get("status") not in ("ok", "repaired", "fallback", "reject"):
        errs.append(f"CODEC_RESPONSE_SCHEMA: invalid status '{resp.get('status')}'")
    return errs


def _judge_lines(tkc: str, ko: str) -> list[dict[str, Any]]:
    lines = [ln for ln in tkc.splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    if not lines:
        return [V.judge(tkc, source=ko)]
    return [V.judge(ln, source=ko) for ln in lines]


def _norm_ko(text: str) -> str:
    return " ".join(text.strip().split())


def _extract_features(tkc: str, responses: list[dict[str, Any]]) -> dict[str, bool]:
    ability = exclaim = False
    has_neg = has_past = has_fut = has_int = has_imp = has_conf = False
    has_r4 = has_dashed = has_proto = has_lit = has_ls = False
    for r in responses:
        ir = r.get("ir") or {}
        for n in ir.get("nodes", []):
            ability |= n.get("negation") == "ABILITY"
            exclaim |= bool(n.get("exclaim"))
            if n.get("polarity") == "NEG":
                has_neg = True
            if n.get("tense") == "PAST":
                has_past = True
            if n.get("tense") == "FUT":
                has_fut = True
            if n.get("mood") == "INT":
                has_int = True
            if n.get("mood") == "IMP":
                has_imp = True
            if n.get("confidence", 1.0) < 1.0:
                has_conf = True
            if n.get("kind") == "protocol":
                has_proto = True
            if n.get("kind") == "literal":
                has_lit = True
                if n.get("litType") == "s":
                    has_ls = True
        for e in ir.get("edges", []):
            if e.get("rel") == "R4":
                has_r4 = True
            if e.get("style") == "dashed":
                has_dashed = True
    return {
        "neg": has_neg, "ability": ability, "exclaim": exclaim,
        "past": has_past,
        "fut": has_fut,
        "int": has_int,
        "imp": has_imp,
        "conf_lt1": has_conf,
        "r4_causal": has_r4,
        "dashed": has_dashed,
        "protocol": has_proto,
        "literal": has_lit,
        "ls_literal": has_ls,
        "abbrev_weight": bool(re.search(r"[-|/=~+][A-Z][1-9]'?(?:\s|$)", tkc)),
        "multiline": len([ln for ln in tkc.splitlines() if ln.strip() and not ln.lstrip().startswith("#")]) > 1,
    }


def validate_record(
    rec: dict[str, Any],
    rec_validator=None,
    resp_validator=None,
) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    if rec_validator is not None:
        for e in rec_validator.iter_errors(rec):
            loc = ".".join(str(p) for p in e.path) or "<root>"
            errors.append(f"SCHEMA: {loc}: {e.message}")
    else:
        errors.extend(_fallback_check_record(rec))

    ko = rec.get("ko") if isinstance(rec.get("ko"), str) else ""
    tkc = rec.get("tkc") if isinstance(rec.get("tkc"), str) else ""
    expected_valid = rec.get("expected_valid", True)
    declared = rec.get("preserved_literals") if isinstance(rec.get("preserved_literals"), list) else []

    if "expects_literal" in rec and isinstance(rec["expects_literal"], bool):
        if rec["expects_literal"] != (len(declared) > 0):
            warnings.append(
                f"WARN_EXPECTS_LITERAL_MISMATCH: expects_literal={rec['expects_literal']} "
                f"but len(preserved_literals)={len(declared)}"
            )

    responses = _judge_lines(tkc, ko) if tkc else []
    resp_schema_ok = True
    actual_lits: list[tuple[str, str]] = []
    statuses: list[str] = []
    canon_lines: list[str] = []

    for r in responses:
        r_errs = validate_codec_response(r, resp_validator)
        if r_errs:
            resp_schema_ok = False
            errors.extend(r_errs)
        statuses.append(r.get("status", ""))
        if r.get("tkc"):
            canon_lines.append(r["tkc"])
        for item in r.get("preserved_literals") or []:
            actual_lits.append((item.get("litType", ""), str(item.get("value", ""))))
        for w in r.get("warnings") or []:
            if w.startswith("LITERAL_NOT_IN_SOURCE"):
                errors.append(w)
            else:
                warnings.append(w)

    all_ok = bool(responses) and all(s in ("ok", "repaired") for s in statuses)
    ref_hallucinations: list[str] = []
    if ko:
        for r in responses:
            ir = r.get("ir") or {}
            for n in ir.get("nodes", []):
                if n.get("kind") == "protocol" and n.get("ref") is not None:
                    ref_s = str(n["ref"])
                    if ref_s and not re.search(rf"(?<!\d){re.escape(ref_s)}(?!\d)", ko):
                        ref_hallucinations.append(f"ERR_REF_NOT_IN_SOURCE: {n.get('id')} {n.get('proto')}{ref_s} not in ko")

    lit_hallucinations = [e for e in errors if e.startswith("LITERAL_NOT_IN_SOURCE")]
    if expected_valid:
        errors.extend(ref_hallucinations)
        if not all_ok:
            detail = "; ".join(e for r in responses for e in (r.get("errors") or []))
            errors.append(f"TKC_INVALID: statuses={statuses} ({detail})")
    else:
        # expected_valid=False (적대적 음수 테스트): 문법 실패/폴백 또는 환각 검출 중 하나가 반드시 발생해야 통과
        if all_ok and not lit_hallucinations and not ref_hallucinations:
            errors.append(f"EXPECTED_INVALID_PASSED: statuses={statuses}")
        else:
            # 의도된 환각 검출로 음수 테스트를 통과한 경우, 환각 경고는 오류로 집계하지 않음
            errors = [e for e in errors if not e.startswith("LITERAL_NOT_IN_SOURCE")]

    if expected_valid and all_ok:
        actual_set = set(actual_lits)
        for item in declared:
            if not isinstance(item, dict):
                continue
            lt = str(item.get("litType", ""))
            val = str(item.get("value", ""))
            if (lt, val) not in actual_set:
                errors.append(f"ERR_LITERAL_LOST: L{lt}:{val!r} not found in TKC literals {sorted(actual_set)}")
            if ko and val and val not in ko and item.get("reason") != "fallback":
                errors.append(f"LITERAL_NOT_IN_SOURCE: declared L{lt}:{val!r} not a substring of ko")

        for lt, val in actual_lits:
            if ko and val and val not in ko:
                msg = f"LITERAL_NOT_IN_SOURCE: actual L{lt}:{val!r} not a substring of ko"
                if not any(val in e and e.startswith("LITERAL_NOT_IN_SOURCE") for e in errors):
                    errors.append(msg)

    return {
        "id": rec.get("id", "<missing-id>"),
        "ok": len(errors) == 0,
        "statuses": statuses,
        "canonical_tkc": "\n".join(canon_lines),
        "codec_response_ok": resp_schema_ok,
        "features": _extract_features(tkc, responses),
        "errors": errors,
        "warnings": warnings,
    }


def _load_eval_index(eval_path: Path) -> tuple[set[str], set[str]]:
    eval_ko: set[str] = set()
    eval_tkc: set[str] = set()
    for raw in eval_path.read_text(encoding="utf-8").splitlines():
        if not raw.strip():
            continue
        rec = json.loads(raw)
        if isinstance(rec.get("ko"), str):
            eval_ko.add(_norm_ko(rec["ko"]))
        if isinstance(rec.get("tkc"), str):
            eval_tkc.add(rec["tkc"].strip())
            r = V.judge(rec["tkc"], source=rec.get("ko"))
            if r.get("tkc"):
                eval_tkc.add(r["tkc"].strip())
    return eval_ko, eval_tkc


def validate_files(
    paths: list[Path],
    eval_file: Path | None = None,
    check_dup_ko: bool = True,
) -> dict[str, Any]:
    schema = load_schema()
    rec_validator = _build_validator(schema, "dataset_record")
    resp_validator = _build_validator(schema, "codec_response")

    eval_resolved = eval_file.resolve() if eval_file else None
    eval_ko, eval_tkc = _load_eval_index(eval_file) if eval_file else (set(), set())

    results: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    seen_ko_by_file: dict[str, dict[str, str]] = {}
    global_ko_origin: dict[str, tuple[str, str]] = {}

    per_file: dict[str, dict[str, int]] = {}
    category_counts: Counter[str] = Counter()
    split_counts: Counter[str] = Counter()
    feature_counts: Counter[str] = Counter()

    counts = {
        "total": 0,
        "passed": 0,
        "failed": 0,
        "schema_errors": 0,
        "tkc_errors": 0,
        "literal_lost": 0,
        "substring_violations": 0,
        "ref_hallucinations": 0,
        "eval_leakage": 0,
        "split_leakage": 0,
        "dup_ko": 0,
        "dup_id": 0,
        "codec_response_ok": 0,
        "warnings": 0,
    }

    for path in paths:
        fkey = str(path.resolve())
        fname = path.name
        is_eval_self = eval_resolved is not None and path.resolve() == eval_resolved
        seen_ko_by_file[fkey] = {}
        fstat = {"total": 0, "passed": 0, "failed": 0}
        per_file[fname] = fstat

        for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not raw.strip():
                continue
            counts["total"] += 1
            fstat["total"] += 1
            try:
                rec = json.loads(raw)
            except json.JSONDecodeError as exc:
                res = {
                    "file": str(path),
                    "line": lineno,
                    "id": f"<json-error:{lineno}>",
                    "ok": False,
                    "statuses": [],
                    "codec_response_ok": False,
                    "errors": [f"JSON_PARSE: {exc}"],
                    "warnings": [],
                }
                results.append(res)
                counts["failed"] += 1
                fstat["failed"] += 1
                counts["schema_errors"] += 1
                continue

            res = validate_record(rec, rec_validator, resp_validator)
            res["file"] = str(path)
            res["line"] = lineno

            rid = rec.get("id")
            if isinstance(rid, str):
                if rid in seen_ids:
                    res["errors"].append(f"DUP_ID: duplicate id '{rid}'")
                    res["ok"] = False
                seen_ids.add(rid)

            ko_raw = rec.get("ko") if isinstance(rec.get("ko"), str) else ""
            tkc_raw = rec.get("tkc") if isinstance(rec.get("tkc"), str) else ""
            ko_norm = _norm_ko(ko_raw)

            # 고정 eval 셋 누수 검사 (eval 파일 자신은 제외)
            if eval_file and not is_eval_self:
                if ko_norm and ko_norm in eval_ko:
                    res["errors"].append(f"ERR_EVAL_LEAKAGE: ko overlaps fixed eval ({eval_file.name})")
                    res["ok"] = False
                canon_t = res.get("canonical_tkc", "").strip()
                if (tkc_raw.strip() in eval_tkc) or (canon_t and canon_t in eval_tkc):
                    res["errors"].append(f"ERR_EVAL_LEAKAGE: tkc overlaps fixed eval ({eval_file.name})")
                    res["ok"] = False

            # 동일 파일 내 중복 ko 및 타 파일(split) 간 교차 누수 검사
            if check_dup_ko and ko_norm:
                if ko_norm in seen_ko_by_file[fkey]:
                    prev_id = seen_ko_by_file[fkey][ko_norm]
                    res["errors"].append(f"ERR_DUP_KO: duplicate ko in {fname} (prev={prev_id})")
                    res["ok"] = False
                else:
                    seen_ko_by_file[fkey][ko_norm] = str(rid)
                if ko_norm in global_ko_origin and global_ko_origin[ko_norm][0] != fkey:
                    other_file, other_id = global_ko_origin[ko_norm]
                    res["errors"].append(
                        f"ERR_SPLIT_LEAKAGE: ko also present in {Path(other_file).name}:{other_id}"
                    )
                    res["ok"] = False
                elif ko_norm not in global_ko_origin:
                    global_ko_origin[ko_norm] = (fkey, str(rid))

            if isinstance(rec.get("category"), str):
                category_counts[rec["category"]] += 1
            if isinstance(rec.get("split"), str):
                split_counts[rec["split"]] += 1
            for fk, fv in (res.get("features") or {}).items():
                if fv:
                    feature_counts[fk] += 1

            if res["ok"]:
                counts["passed"] += 1
                fstat["passed"] += 1
            else:
                counts["failed"] += 1
                fstat["failed"] += 1
            if res["codec_response_ok"]:
                counts["codec_response_ok"] += 1
            for e in res["errors"]:
                if e.startswith("SCHEMA:") or e.startswith("JSON_PARSE:"):
                    counts["schema_errors"] += 1
                elif e.startswith("ERR_LITERAL_LOST:"):
                    counts["literal_lost"] += 1
                elif e.startswith("LITERAL_NOT_IN_SOURCE"):
                    counts["substring_violations"] += 1
                elif e.startswith("ERR_REF_NOT_IN_SOURCE:"):
                    counts["ref_hallucinations"] += 1
                elif e.startswith("ERR_EVAL_LEAKAGE:"):
                    counts["eval_leakage"] += 1
                elif e.startswith("ERR_SPLIT_LEAKAGE:"):
                    counts["split_leakage"] += 1
                elif e.startswith("ERR_DUP_KO:"):
                    counts["dup_ko"] += 1
                elif e.startswith("DUP_ID:"):
                    counts["dup_id"] += 1
                elif e.startswith("TKC_INVALID:") or e.startswith("EXPECTED_INVALID_PASSED:"):
                    counts["tkc_errors"] += 1
            counts["warnings"] += len(res["warnings"])
            results.append(res)

    return {
        "ok": counts["failed"] == 0 and counts["total"] > 0,
        "schema_engine": "jsonschema-draft202012" if jsonschema is not None else "builtin-fallback",
        "eval_guard": str(eval_file) if eval_file else None,
        "summary": counts,
        "per_file": per_file,
        "categories": dict(category_counts),
        "splits": dict(split_counts),
        "features": dict(feature_counts),
        "failures": [r for r in results if not r["ok"] or r["warnings"]],
        "results": results,
    }


def render_markdown_report(report: dict[str, Any]) -> str:
    s = report["summary"]
    total = s["total"] or 1
    lines = [
        "# 토결 코덱 데이터셋 품질 게이트 리포트",
        "",
        f"- **최종 판정**: **{'PASS' if report['ok'] else 'FAIL'}** (`{report['schema_engine']}`)",
        f"- **총 레코드**: **{s['total']}건** (`passed={s['passed']}`, `failed={s['failed']}`, 통과율 `{s['passed']/total*100:.1f}%`)",
        f"- **`codec_response` 계약 일치**: **{s['codec_response_ok']}/{s['total']}**",
        f"- **게이트 오류 상세**: 스키마 `{s['schema_errors']}` · TKC `{s['tkc_errors']}` · 리터럴 누락(`ERR_LITERAL_LOST`) `{s['literal_lost']}` · 부분 문자열 위반 `{s['substring_violations']}` · 작업번호 환각(`ERR_REF_NOT_IN_SOURCE`) `{s['ref_hallucinations']}` · 고정 eval 누수 `{s['eval_leakage']}` · split 교차 누수 `{s['split_leakage']}` · 중복 ko `{s['dup_ko']}` · 중복 ID `{s['dup_id']}` · 경고 `{s['warnings']}`",
    ]
    if report["eval_guard"]:
        lines.append(f"- **고정 eval 누수 가드**: `{Path(report['eval_guard']).name}`")
    lines += [
        "",
        "## 파일별 통과 현황",
        "| 파일 | 총건수 | 통과 | 실패 |",
        "|---|---:|---:|---:|",
    ]
    for fn, st in report["per_file"].items():
        lines.append(f"| `{fn}` | {st['total']} | {st['passed']} | {st['failed']} |")
    lines += [
        "",
        "## 5축 카테고리 분포",
        "| 카테고리 | 건수 | 비율 |",
        "|---|---:|---:|",
    ]
    for cat in ("daily", "dev", "ops", "edge", "oov_literal"):
        c = report["categories"].get(cat, 0)
        lines.append(f"| `{cat}` | {c} | {c/total*100:.1f}% |")
    lines += [
        "",
        "## 문법 · 리터럴 커버리지",
        "| 특성 | 포함 건수 | 비율 |",
        "|---|---:|---:|",
    ]
    for fk in ("literal", "ls_literal", "protocol", "r4_causal", "neg", "past", "fut", "int", "imp", "conf_lt1", "dashed", "abbrev_weight", "multiline"):
        c = report["features"].get(fk, 0)
        lines.append(f"| `{fk}` | {c} | {c/total*100:.1f}% |")
    if report["failures"]:
        lines += ["", "## 실패 / 경고 목록 (상위 20건)"]
        for r in report["failures"][:20]:
            lines.append(f"- `{r['id']}` ({Path(r['file']).name}:{r['line']}): " + "; ".join(r["errors"] + r["warnings"]))
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="토결 코덱 JSONL 데이터셋·응답 계약·누수 차단 검증 게이트")
    ap.add_argument("files", nargs="+", help="검증할 JSONL 파일 경로")
    ap.add_argument("--eval-file", help="고정 eval JSONL 경로 (누수 차단 가드)")
    ap.add_argument("--allow-dup-ko", action="store_true", help="중복 ko 및 파일 간 교차 ko 허용")
    ap.add_argument("--json", action="store_true", help="JSON 요약 stdout 출력")
    ap.add_argument("--report-json", help="상세 JSON 리포트 저장 경로")
    ap.add_argument("--report-md", help="마크다운 리포트 저장 경로")
    args = ap.parse_args(argv)

    paths = [Path(p) for p in args.files]
    missing = [str(p) for p in paths if not p.is_file()]
    eval_path = Path(args.eval_file) if args.eval_file else None
    if eval_path and not eval_path.is_file():
        missing.append(str(eval_path))
    if missing:
        print(f"error: 파일을 찾을 수 없음: {', '.join(missing)}", file=sys.stderr)
        return 2

    report = validate_files(paths, eval_file=eval_path, check_dup_ko=not args.allow_dup_ko)
    if args.report_json:
        p = Path(args.report_json)
        p.parent.mkdir(parents=True, exist_ok=True)
        slim = {k: v for k, v in report.items() if k != "results"}
        p.write_text(json.dumps(slim, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.report_md:
        p = Path(args.report_md)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(render_markdown_report(report), encoding="utf-8")

    sys.stdout.reconfigure(encoding="utf-8")
    if args.json:
        slim = {k: v for k, v in report.items() if k != "results"}
        print(json.dumps(slim, ensure_ascii=False, indent=2))
    else:
        s = report["summary"]
        print(
            f"[validate_dataset] engine={report['schema_engine']} "
            f"total={s['total']} passed={s['passed']} failed={s['failed']} "
            f"codec_response_ok={s['codec_response_ok']}/{s['total']} "
            f"schema_err={s['schema_errors']} literal_lost={s['literal_lost']} "
            f"substring_err={s['substring_violations']} ref_err={s['ref_hallucinations']} eval_leak={s['eval_leakage']} "
            f"split_leak={s['split_leakage']} dup_ko={s['dup_ko']} warnings={s['warnings']}"
        )
        for r in report["failures"][:20]:
            print(f"  - {r['id']} ({Path(r['file']).name}:{r['line']}): ok={r['ok']}")
            for e in r["errors"]:
                print(f"      ERROR: {e}")
            for w in r["warnings"]:
                print(f"      WARN:  {w}")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
