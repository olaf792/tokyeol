#!/usr/bin/env python3
"""codec/schema/validate_dataset.py 및 export_sft.py 단위 테스트."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

SCHEMA_DIR = Path(__file__).resolve().parent
CODEC_DIR = SCHEMA_DIR.parent
for p in (str(SCHEMA_DIR), str(CODEC_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import export_sft as ES  # noqa: E402
import validate_dataset as VD  # noqa: E402
import validator as V  # noqa: E402


class ValidateDatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = VD.load_schema()
        cls.rec_v = VD._build_validator(cls.schema, "dataset_record")
        cls.resp_v = VD._build_validator(cls.schema, "codec_response")
        cls.sft_v = VD._build_validator(cls.schema, "sft_record")

    def check(self, rec):
        return VD.validate_record(rec, self.rec_v, self.resp_v)

    def test_valid_basic_record(self):
        r = self.check({
            "id": "t-001", "split": "train", "category": "daily",
            "ko": "여덟 AI가 토결을 잇다",
            "tkc": "dcfe A=01 0|1 A/2 2/3",
            "preserved_literals": [], "expects_literal": False,
        })
        self.assertTrue(r["ok"], r["errors"])
        self.assertTrue(r["codec_response_ok"])

    def test_valid_val_and_test_splits(self):
        for sp in ("val", "test"):
            r = self.check({
                "id": f"t-sp-{sp}", "split": sp, "category": "daily",
                "ko": "안녕, 토결", "tkc": "l*e 0~1", "preserved_literals": [],
            })
            self.assertTrue(r["ok"], r["errors"])

    def test_valid_literals_and_protocols(self):
        r = self.check({
            "id": "t-002", "split": "eval", "category": "dev",
            "ko": "7번 요청: spec/grammar-v0.2.md를 2lines로 처리해 달라",
            "tkc": "Q7 Lp:spec/grammar-v0.2.md Ln:2lines 0/1 2|0",
            "preserved_literals": [
                {"surface": "spec/grammar-v0.2.md", "litType": "p", "value": "spec/grammar-v0.2.md", "reason": "path"},
                {"surface": "2lines", "litType": "n", "value": "2lines", "reason": "number_unit"},
            ],
            "expects_literal": True,
        })
        self.assertTrue(r["ok"], r["errors"])
        self.assertTrue(r["codec_response_ok"])

    def test_detect_err_literal_lost(self):
        r = self.check({
            "id": "t-003", "split": "eval", "category": "oov_literal",
            "ko": "도커 컨테이너를 재시작해 줘",
            "tkc": 'Q "도커 컨테이너" 0/1',
            "preserved_literals": [
                {"surface": "도커 컨테이너", "litType": "s", "value": "도커 컨테이너", "reason": "unregistered"},
                {"surface": "재시작", "litType": "s", "value": "재시작", "reason": "unregistered"},
            ],
            "expects_literal": True,
        })
        self.assertFalse(r["ok"])
        self.assertTrue(any("ERR_LITERAL_LOST" in e and "재시작" in e for e in r["errors"]), r["errors"])

    def test_detect_hallucinated_date_substring(self):
        r = self.check({
            "id": "t-004", "split": "train", "category": "daily",
            "ko": "나는 오늘 아침에 산책을 하지 않았다",
            "tkc": 'Ls:"산책" 11 Ld:2027-01-01 22<! 1/3 3/0 2|3',
            "preserved_literals": [
                {"surface": "산책", "litType": "s", "value": "산책", "reason": "unregistered"},
            ],
            "expects_literal": True,
        })
        self.assertFalse(r["ok"])
        self.assertTrue(any("LITERAL_NOT_IN_SOURCE" in e and "2027-01-01" in e for e in r["errors"]), r["errors"])

    def test_detect_hallucinated_prefix_substring(self):
        r = self.check({
            "id": "t-005", "split": "eval", "category": "dev",
            "ko": "API 응답 코드 429 때문에 3번 대기 중",
            "tkc": 'Lc:HTTP_429 Ls:"API 응답" W3 A=01 B=2 1|0 A=B:8',
            "preserved_literals": [
                {"surface": "429", "litType": "c", "value": "HTTP_429", "reason": "code"},
                {"surface": "API 응답", "litType": "s", "value": "API 응답", "reason": "unregistered"},
            ],
            "expects_literal": True,
        })
        self.assertFalse(r["ok"])
        self.assertTrue(any("LITERAL_NOT_IN_SOURCE" in e and "HTTP_429" in e for e in r["errors"]), r["errors"])

    def test_fixed_today_and_429_pass(self):
        r1 = self.check({
            "id": "t-006a", "split": "train", "category": "daily",
            "ko": "나는 오늘 아침에 산책을 하지 않았다",
            "tkc": 'Ls:"산책" 11 Ls:"오늘" 22<! 1/3 3/0 2|3',
            "preserved_literals": [
                {"surface": "산책", "litType": "s", "value": "산책", "reason": "unregistered"},
                {"surface": "오늘", "litType": "s", "value": "오늘", "reason": "unregistered"},
            ],
            "expects_literal": True,
        })
        r2 = self.check({
            "id": "t-006b", "split": "eval", "category": "dev",
            "ko": "API 응답 코드 429 때문에 3번 대기 중",
            "tkc": 'Lc:429 Ls:"API 응답" W3 A=01 B=2 1|0 A=B:8',
            "preserved_literals": [
                {"surface": "429", "litType": "c", "value": "429", "reason": "code"},
                {"surface": "API 응답", "litType": "s", "value": "API 응답", "reason": "unregistered"},
            ],
            "expects_literal": True,
        })
        self.assertTrue(r1["ok"], r1["errors"])
        self.assertTrue(r2["ok"], r2["errors"])

    def test_expected_invalid_broken_tkc(self):
        r = self.check({
            "id": "t-007", "split": "edge", "category": "edge",
            "ko": "깨진 문장 폴백 테스트",
            "tkc": "dcfe 0|9",
            "preserved_literals": [],
            "expected_valid": False,
        })
        self.assertTrue(r["ok"], r["errors"])
        self.assertEqual(r["statuses"], ["fallback"])
        self.assertTrue(r["codec_response_ok"])

    def test_schema_violation_missing_preserved_literals(self):
        r = self.check({
            "id": "t-008", "split": "train", "category": "daily",
            "ko": "안녕, 토결", "tkc": "l*e 0~1",
        })
        self.assertFalse(r["ok"])
        self.assertTrue(any(e.startswith("SCHEMA:") for e in r["errors"]), r["errors"])

    def test_duplicate_id_and_dup_ko(self):
        rec = {
            "id": "dup-01", "split": "train", "category": "daily",
            "ko": "안녕, 토결", "tkc": "l*e 0~1", "preserved_literals": [],
        }
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "dup.jsonl"
            p.write_text(json.dumps(rec, ensure_ascii=False) + "\n" + json.dumps(rec, ensure_ascii=False) + "\n",
                         encoding="utf-8")
            rep = VD.validate_files([p])
            self.assertFalse(rep["ok"])
            self.assertEqual(rep["summary"]["dup_id"], 1)
            self.assertEqual(rep["summary"]["dup_ko"], 1)

    def test_eval_leakage_detected(self):
        eval_rec = {
            "id": "eval-01", "split": "eval", "category": "daily",
            "ko": "안녕, 토결", "tkc": "l*e 0~1", "preserved_literals": [],
        }
        train_rec = {
            "id": "train-01", "split": "train", "category": "daily",
            "ko": "안녕, 토결", "tkc": "l*e 0~1", "preserved_literals": [],
        }
        with tempfile.TemporaryDirectory() as td:
            pe = Path(td) / "eval.jsonl"
            pt = Path(td) / "train.jsonl"
            pe.write_text(json.dumps(eval_rec, ensure_ascii=False) + "\n", encoding="utf-8")
            pt.write_text(json.dumps(train_rec, ensure_ascii=False) + "\n", encoding="utf-8")
            rep = VD.validate_files([pt], eval_file=pe)
            self.assertFalse(rep["ok"])
            self.assertGreaterEqual(rep["summary"]["eval_leakage"], 1)

    def test_split_cross_leakage_detected(self):
        r1 = {"id": "tr-1", "split": "train", "category": "daily", "ko": "안녕, 토결", "tkc": "l*e 0~1", "preserved_literals": []}
        r2 = {"id": "va-1", "split": "val", "category": "daily", "ko": "안녕, 토결", "tkc": "l*e 0~1", "preserved_literals": []}
        with tempfile.TemporaryDirectory() as td:
            p1, p2 = Path(td) / "train.jsonl", Path(td) / "val.jsonl"
            p1.write_text(json.dumps(r1, ensure_ascii=False) + "\n", encoding="utf-8")
            p2.write_text(json.dumps(r2, ensure_ascii=False) + "\n", encoding="utf-8")
            rep = VD.validate_files([p1, p2])
            self.assertFalse(rep["ok"])
            self.assertEqual(rep["summary"]["split_leakage"], 1)

    def test_export_sft_passes_and_validates_schema(self):
        tr = {"id": "tr-1", "split": "train", "category": "daily", "ko": "여덟 AI가 토결을 잇다",
              "tkc": "dcfe A=01 0|1 A/2 2/3", "preserved_literals": []}
        va = {"id": "va-1", "split": "val", "category": "daily", "ko": "안녕, 토결",
              "tkc": "l*e 0~1", "preserved_literals": []}
        ev = {"id": "ev-1", "split": "eval", "category": "ops", "ko": "4번 거절: 범위초과",
              "tkc": 'N4"범위초과"',
              "preserved_literals": [{"surface": "범위초과", "litType": "s", "value": "범위초과", "reason": "unregistered"}]}
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            (d / "tr.jsonl").write_text(json.dumps(tr, ensure_ascii=False) + "\n", encoding="utf-8")
            (d / "va.jsonl").write_text(json.dumps(va, ensure_ascii=False) + "\n", encoding="utf-8")
            (d / "ev.jsonl").write_text(json.dumps(ev, ensure_ascii=False) + "\n", encoding="utf-8")
            res = ES.export_splits({"train": d / "tr.jsonl", "val": d / "va.jsonl"}, d / "out", eval_file=d / "ev.jsonl")
            self.assertTrue(res["ok"], res)
            self.assertEqual(res["exported"]["train"]["sft_records"], 2)
            self.assertEqual(res["exported"]["val"]["sft_records"], 2)
            for sp in ("train", "val"):
                rows = [json.loads(ln) for ln in (d / "out" / f"sft_{sp}_v01.jsonl").read_text(encoding="utf-8").splitlines()]
                for row in rows:
                    self.assertEqual(list(self.sft_v.iter_errors(row)), [])

    def test_export_sft_refuses_on_eval_leakage(self):
        rec = {"id": "tr-1", "split": "train", "category": "daily", "ko": "안녕, 토결", "tkc": "l*e 0~1", "preserved_literals": []}
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            (d / "tr.jsonl").write_text(json.dumps(rec, ensure_ascii=False) + "\n", encoding="utf-8")
            (d / "ev.jsonl").write_text(json.dumps(rec, ensure_ascii=False) + "\n", encoding="utf-8")
            res = ES.export_splits({"train": d / "tr.jsonl"}, d / "out", eval_file=d / "ev.jsonl")
            self.assertFalse(res["ok"])
            self.assertFalse((d / "out" / "sft_train_v01.jsonl").exists())

    def test_detect_protocol_ref_digit_boundary_hallucination(self):
        r = self.check({
            "id": "t-ref-bad", "split": "eval", "category": "dev",
            "ko": "17번 요청: spec/grammar-v0.2.md 확인",
            "tkc": "Q7 Lp:spec/grammar-v0.2.md 0/1",
            "preserved_literals": [
                {"surface": "spec/grammar-v0.2.md", "litType": "p", "value": "spec/grammar-v0.2.md", "reason": "path"},
            ],
        })
        self.assertFalse(r["ok"])
        self.assertTrue(any("ERR_REF_NOT_IN_SOURCE" in e and "Q7" in e for e in r["errors"]), r["errors"])

    def test_valid_protocol_ref_digit_boundary(self):
        r = self.check({
            "id": "t-ref-ok", "split": "eval", "category": "dev",
            "ko": "17번 요청: spec/grammar-v0.2.md 확인",
            "tkc": "Q17 Lp:spec/grammar-v0.2.md 0/1",
            "preserved_literals": [
                {"surface": "spec/grammar-v0.2.md", "litType": "p", "value": "spec/grammar-v0.2.md", "reason": "path"},
            ],
        })
        self.assertTrue(r["ok"], r["errors"])

    def test_expected_invalid_adversarial_hallucination_passes(self):
        r = self.check({
            "id": "t-adv-1", "split": "edge", "category": "edge",
            "ko": "17번 요청: 오늘 작업 확인",
            "tkc": "Q7 Ld:2027-01-01 1|0",
            "preserved_literals": [],
            "expected_valid": False,
        })
        self.assertTrue(r["ok"], r["errors"])

    def test_validator_all_statuses_match_codec_response_schema(self):
        cases = [
            V.judge("dcfe A=01 0|1 A/2 2/3", source="여덟 AI가 토결을 잇다"),
            V.judge("```tkc\nTKC: dcfe A＝01 0｜1 A／2 2／3\n```", source="여덟 AI가 토결을 잇다"),
            V.judge("dcfe 0|9", source='원문에 "따옴표" 포함'),
            V.judge("dcfe 0|9", source=None),
        ]
        self.assertEqual([c["status"] for c in cases], ["ok", "repaired", "fallback", "reject"])
        for c in cases:
            errs = VD.validate_codec_response(c, self.resp_v)
            self.assertEqual(errs, [], f"{c['status']} failed codec_response schema: {errs}")


if __name__ == "__main__":
    unittest.main()
