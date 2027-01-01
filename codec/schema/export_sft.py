#!/usr/bin/env python3
"""게이트 검증 통과 데이터셋을 소형 모델 LoRA SFT용 양방향 채팅 JSONL로 변환한다.

원칙:
  1. 변환 전 반드시 validate_dataset 게이트(스키마·TKC 문법·리터럴 보존·부분 문자열·고정 eval 누수)를 실행한다.
  2. 오류가 1건이라도 있으면 SFT 파일 출력을 거부하고 종료코드 1을 반환한다.
  3. 고정 eval_v01.jsonl 은 학습용 SFT에 절대 섞지 않는다.
  4. 각 레코드마다 ko→tkc (ko2tkc) + tkc→ko (tkc2ko) 양방향 2건의 sft_record 를 생성해
     codec-io-v0.1.json #/$defs/sft_record 스키마로 검증한 뒤 저장한다.

사용 예:
  python -B codec/schema/export_sft.py --train codec/data/train_v01.jsonl --val codec/data/val_v01.jsonl --test codec/data/test_v01.jsonl --eval-file codec/data/eval_v01.jsonl --out-dir codec/data/sft
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCHEMA_DIR = Path(__file__).resolve().parent
if str(SCHEMA_DIR) not in sys.path:
    sys.path.insert(0, str(SCHEMA_DIR))
import validate_dataset as VD  # noqa: E402

SYSTEM_KO2TKC = (
    "너는 한국어를 토결(Tokyeol) v0.2 압축 표기(TKC)로 변환하는 전용 코덱 AI다. "
    "순수 ASCII TKC 한 줄만 출력한다. 화이트리스트 외 미등록 개념·고유명사·전문용어는 "
    "절대 추측 조어하지 말고 원문 부분 문자열 그대로 Ls:\"...\" 리터럴로 보존한다. "
    "R4(=) 인과 결선의 양 끝은 반드시 절 전체를 묶음(A=...)으로 닫는다."
)

SYSTEM_TKC2KO = (
    "너는 토결(Tokyeol) v0.2 압축 표기(TKC)를 자연스러운 한국어로 복원하는 전용 코덱 AI다. "
    "모든 리터럴(Ls/Ln/Ld/Lp/Lu/Lc)과 프로토콜(Q/Y/N/E/D/W), 시제(< >), 부정(!), 의문(?), "
    "확신도(@) 정보를 빠뜨리지 말고 정확히 한국어 한 문장으로 복원한다."
)


def build_sft_records(records: list[dict], split_name: str, sft_validator=None) -> list[dict]:
    out: list[dict] = []
    for rec in records:
        rid = rec["id"]
        cat = rec["category"]
        ko = rec["ko"]
        tkc = rec["tkc"]
        pairs = [
            (f"{rid}-ko2tkc", "ko2tkc", SYSTEM_KO2TKC, f"[KO→TKC]\n{ko}", tkc),
            (f"{rid}-tkc2ko", "tkc2ko", SYSTEM_TKC2KO, f"[TKC→KO]\n{tkc}", ko),
        ]
        for sid, direction, sys_msg, user_msg, asst_msg in pairs:
            item = {
                "id": sid,
                "source_id": rid,
                "split": split_name,
                "direction": direction,
                "category": cat,
                "messages": [
                    {"role": "system", "content": sys_msg},
                    {"role": "user", "content": user_msg},
                    {"role": "assistant", "content": asst_msg},
                ],
            }
            if sft_validator is not None:
                errs = [e.message for e in sft_validator.iter_errors(item)]
                if errs:
                    raise ValueError(f"SFT schema error on {sid}: {errs}")
            out.append(item)
    return out


def export_splits(
    split_files: dict[str, Path],
    out_dir: Path,
    eval_file: Path | None = None,
) -> dict:
    ordered_paths = [split_files[k] for k in ("train", "val", "test") if k in split_files]
    gate = VD.validate_files(ordered_paths, eval_file=eval_file, check_dup_ko=True)
    if not gate["ok"]:
        return {"ok": False, "gate": gate["summary"], "exported": {}}

    schema = VD.load_schema()
    sft_validator = VD._build_validator(schema, "sft_record")
    out_dir.mkdir(parents=True, exist_ok=True)
    exported = {}

    for sp_name in ("train", "val", "test"):
        if sp_name not in split_files:
            continue
        raw_recs = [
            json.loads(line)
            for line in split_files[sp_name].read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        sft_rows = build_sft_records(raw_recs, sp_name, sft_validator)
        out_path = out_dir / f"sft_{sp_name}_v01.jsonl"
        out_path.write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in sft_rows) + "\n",
            encoding="utf-8",
        )
        exported[sp_name] = {"file": str(out_path), "source_records": len(raw_recs), "sft_records": len(sft_rows)}

    return {"ok": True, "gate": gate["summary"], "exported": exported}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="게이트 통과 데이터셋 → 양방향 LoRA SFT JSONL 변환기")
    ap.add_argument("--train", required=True, help="train JSONL 경로")
    ap.add_argument("--val", help="val JSONL 경로")
    ap.add_argument("--test", help="test JSONL 경로")
    ap.add_argument("--eval-file", help="고정 eval JSONL 경로 (누수 가드)")
    ap.add_argument("--out-dir", required=True, help="SFT JSONL 출력 폴더")
    args = ap.parse_args(argv)

    split_files = {"train": Path(args.train)}
    if args.val:
        split_files["val"] = Path(args.val)
    if args.test:
        split_files["test"] = Path(args.test)
    eval_path = Path(args.eval_file) if args.eval_file else None

    res = export_splits(split_files, Path(args.out_dir), eval_file=eval_path)
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
