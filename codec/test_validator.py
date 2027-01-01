#!/usr/bin/env python3
"""codec/validator.py 단위 테스트:  python -B codec/test_validator.py"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validator as V  # noqa: E402

SRC = "여덟 AI가 토결을 잇다"


class Judge(unittest.TestCase):
    def test_ok(self):
        r = V.judge("dcfe A=01 0|1 A/2 2/3", SRC)
        self.assertEqual((r["status"], r["tkc"]), ("ok", "dcfe A=01 0|1 A/2 2/3"))

    def test_canonicalizes(self):
        r = V.judge("Y8>5")
        self.assertEqual((r["status"], r["tkc"]), ("ok", "Y8>@5"))

    def test_repair_fence_and_fullwidth(self):
        r = V.judge("```tkc\ndcfe A=01 0｜1 A/2 2/3\n```", SRC)
        self.assertEqual((r["status"], r["tkc"]), ("repaired", "dcfe A=01 0|1 A/2 2/3"))

    def test_broken_falls_back_to_literal(self):
        r = V.judge("dcfe 0|9", SRC)
        self.assertEqual(r["status"], "fallback")
        self.assertEqual(r["tkc"], 'Ls:"여덟 AI가 토결을 잇다"')
        self.assertEqual(V.judge(r["tkc"])["status"], "ok")           # 폴백 결과도 유효한 TKC

    def test_open_clause_rejected_then_fallback(self):
        bad = "bgk<!9i af<!9jh A=01 B=4567 0|1 A/2:9 2/3:9 4/5:9 5/7:9 6|7 A=B:9"
        self.assertEqual(V.judge(bad, "원문")["status"], "fallback")
        self.assertTrue(any("ERR_OPEN_CLAUSE" in e for e in V.judge(bad, "원문")["errors"]))

    def test_no_source_reject(self):
        self.assertEqual(V.judge("zz!!")["status"], "reject")

    def test_fallback_quote_in_source(self):
        r = V.judge("??", 'He said "hi"')
        self.assertEqual(r["status"], "fallback")
        self.assertEqual(V.judge(r["tkc"])["status"], "ok")
        self.assertEqual(r["raw"], 'He said "hi"')

    def test_hallucinated_literal_warning(self):
        r = V.judge('D7 "agent-a" 0~1', "7번 작업 완료를 agent-i에게 알림")
        self.assertEqual(r["status"], "ok")
        self.assertTrue(any("LITERAL_NOT_IN_SOURCE" in w for w in r["warnings"]))


class RepairV2(unittest.TestCase):
    """반복 개선 1배치: LLM 출력에서 흔한 포장·잡음 정리, 여러 줄 = 여러 문장, 작업 번호 환각 검사."""

    GOOD = "dcfe A=01 0|1 A/2 2/3"

    def test_fence_with_prose_around(self):
        r = V.judge(f"다음은 TKC 입니다:\n```tkc\n{self.GOOD}\n```\n도움이 되었길 바랍니다.", SRC)
        self.assertEqual((r["status"], r["tkc"]), ("repaired", self.GOOD))

    def test_trailing_period_and_prefix(self):
        for t in (self.GOOD + ".", "TKC: " + self.GOOD, "`" + self.GOOD + "`", self.GOOD + "。"):
            with self.subTest(t=t):
                self.assertEqual((V.judge(t, SRC)["status"], V.judge(t, SRC)["tkc"]), ("repaired", self.GOOD))

    def test_period_inside_quotes_kept(self):
        r = V.judge('"끝."', "끝.")
        self.assertEqual((r["status"], r["tkc"]), ("ok", '"끝."'))

    def test_multiline_is_multiple_sentences(self):
        r = V.judge("l*e 0~1\n" + self.GOOD, "안녕, 토결. 여덟 AI가 토결을 잇다")
        self.assertEqual(r["status"], "ok")
        self.assertEqual(r["tkc"].splitlines(), ["l*e 0~1", self.GOOD])
        self.assertNotIn("ir", r)
        self.assertEqual(len(r["korean"].splitlines()), 2)

    def test_multiline_one_bad_line_falls_back(self):
        r = V.judge("l*e 0~1\ndcfe 0|9", "원문")
        self.assertEqual(r["status"], "fallback")
        self.assertTrue(any(e.startswith("[ok] L2") for e in r["errors"]), r["errors"])

    def test_fullwidth_inside_literal_preserved(self):
        # 굽은 따옴표·전각 '！' 는 구조 기호라 ASCII 로, 따옴표 안 '，' '｜' 는 리터럴 값이라 그대로
        r = V.judge("Ls:“안녕，세계｜끝”！", "안녕，세계｜끝")
        self.assertEqual(r["status"], "repaired")
        self.assertEqual(r["preserved_literals"][0]["value"], "안녕，세계｜끝")

    def test_inline_comment_removed_but_url_hash_kept(self):
        r = V.judge("Lu:https://x.org/#top  # 설명", "https://x.org/#top")
        self.assertEqual((r["status"], r["preserved_literals"][0]["value"]), ("repaired", "https://x.org/#top"))

    def test_unemittable_literal_does_not_crash(self):
        # 굽은 따옴표가 한쪽만 바뀌어 리터럴 값 안에 '"' 가 남는 경우: 예외 대신 폴백
        r = V.judge('Lc:"agent-a"<8.', "agent-a")
        self.assertIn(r["status"], ("repaired", "fallback"))
        r = V.judge('Lc:a"b', "a b")
        self.assertEqual(r["status"], "fallback")

    def test_protocol_ref_hallucination(self):
        r = V.judge("D8", "7번 작업 완료")
        self.assertTrue(any("REF_NOT_IN_SOURCE" in w for w in r["warnings"]))
        self.assertEqual(V.judge("D7", "7번 작업 완료")["warnings"], [])
        # 숫자 경계: '17번' 에서 Q7 은 환각, Q17 은 정상
        self.assertTrue(any("REF_NOT_IN_SOURCE" in w for w in V.judge("Q7", "17번 요청")["warnings"]))
        self.assertEqual(V.judge("Q17", "17번 요청")["warnings"], [])
        self.assertEqual(V.judge("D7", "작업 #7 완료")["warnings"], [])


class StrictSource(unittest.TestCase):
    def test_strict_blocks_ref_hallucination(self):
        self.assertEqual(V.judge("Q99", "7번 요청")["status"], "ok")                   # 기본: 경고만
        r = V.judge("Q99", "7번 요청", strict_source=True)
        self.assertEqual((r["status"], r["tkc"]), ("fallback", 'Ls:"7번 요청"'))
        self.assertTrue(any("HALLUCINATION" in e for e in r["errors"]))

    def test_strict_blocks_literal_hallucination(self):
        r = V.judge('D7 "agent-a" 0~1', "7번 작업 완료", strict_source=True)
        self.assertEqual(r["status"], "fallback")

    def test_strict_passes_clean(self):
        r = V.judge("Q7", "7번 요청", strict_source=True)
        self.assertEqual((r["status"], r["warnings"]), ("ok", []))


if __name__ == "__main__":
    unittest.main(verbosity=1)
