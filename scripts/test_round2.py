#!/usr/bin/env python3
"""Round 2 decoder regression tests (D1-D3).

  python -B scripts/test_round2.py
"""
import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
import decode  # noqa: E402


def dec(tkc: str) -> str:
    return decode.decode(decode.from_tkc(tkc))


class TestD1ProtocolMarks(unittest.TestCase):
    def test_done_negated_not_inverted(self):
        out = dec('D! "수정" 0/1')
        self.assertIn("미완료", out)
        self.assertIn("수정", out)
        self.assertNotEqual(out, "완료 수정")

    def test_error_negated(self):
        self.assertEqual(dec("E!"), "오류 없음")

    def test_protocol_ref_tense_confidence(self):
        self.assertEqual(dec("D7!>"), "7번 미완료(미래)")
        out = dec("Y8>@5")
        self.assertIn("8번 승인", out)
        self.assertIn("미래", out)
        self.assertIn("0.5", out)

    def test_protocol_unmarked_compatible(self):
        self.assertEqual(dec("D7 Lp:spec/grammar-v0.2.md 0/1"), "7번 완료 spec/grammar-v0.2.md")
        self.assertEqual(dec("Y99"), "99번 승인")


class TestD2MarksAndConfidence(unittest.TestCase):
    def test_future_cohortative_verb(self):
        out = dec('a n 22>* "식사" 0/2 1|2 2/3')
        self.assertEqual(out, "우리가 식사를 함께 실행하자")

    def test_turn1_meeting_cohortative(self):
        out = dec('a 22>* Ls:"배포 리뷰 회의" "내일" Ld:15:00 0/1 1/2 3|4 4|1')
        self.assertIn("실행하자", out)
        self.assertNotIn("실행할 것이다", out)

    def test_non_c2_confidence_preserved(self):
        out = dec('11 41@75 "김치찌개" 0/1 1/2')
        self.assertIn("0.75", out)
        self.assertIn("의지", out)

    def test_non_c2_future_interrogative_preserved(self):
        out = dec('77 16 "시간" 38>? A=01 0|1 A|2 2|3')
        self.assertIn("열림", out)
        self.assertIn("미래", out)
        self.assertIn("의문", out)

    def test_greeting_star_stays_clean(self):
        self.assertEqual(dec("l*e 0~1"), "안녕, 토결")


class TestD3ProtocolSubjectAndThreeAtomVerbs(unittest.TestCase):
    def test_protocol_subject_preserved(self):
        self.assertEqual(dec('11 Y "김치찌개" 0/1 1/2'), "나가 김치찌개를 승인")
        self.assertEqual(dec('11 D! "수정" 0/1 1/2'), "나가 수정을 미완료")

    def test_three_atom_verb_254_standalone_and_clause(self):
        self.assertEqual(dec("254>"), "보고할 것이다")
        self.assertEqual(dec('11 254> "수정" 0/1 1/2'), "나가 수정을 보고할 것이다")
        self.assertEqual(dec("254<7"), "아마 보고했다")

    def test_three_atom_unregistered_c2_verb_conjugates(self):
        out = dec('11 245> "코드" 0/1 1/2')
        self.assertIn("추론할 것이다", out)
        self.assertNotIn("추론하다+", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
