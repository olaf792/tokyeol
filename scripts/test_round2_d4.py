#!/usr/bin/env python3
"""Round 2 decoder structure tests (D4).

  python -B scripts/test_round2_d4.py
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "codec")]
import decode  # noqa: E402
import encode  # noqa: E402
import render_svg  # noqa: E402
import validator  # noqa: E402

COND = 'D "수정" 11 25> "보고" A=01 B=234 0/1 2/3 3/4 A+B'


def dec(tkc):
    return decode.decode(decode.from_tkc(tkc))


class NonActPredicate(unittest.TestCase):
    def test_sentences(self):
        for tkc, expected in [
            ('11 41@75 "김치찌개" 0/1 1/2', "나가 김치찌개를 원하다(의지, 확신도 0.75)"),
            ('11 43< "맛" 0/1 1/2', "나가 맛을 느꼈다(감정)"),
            ('11 45! "답" 0/1 1/2', "나가 답을 알지 않다(지식)"),
            ('"창" 38> 0/1', "창이 열림(미래) 상태다"),
        ]:
            with self.subTest(tkc=tkc):
                self.assertEqual(dec(tkc), expected)

    def test_plain_nouns_stay_listed(self):
        self.assertEqual(dec("11 87 0/1"), "나 → 저장소 (행위)")
        self.assertEqual(dec("og 0/13"), "세계 → 생각 (행위)")

    def test_no_node_dropped_from_group(self):
        out = dec("dcfe agih A=0123 B=4567 0|1 A/2 2/3 4|5 5-7 7/6 A=B3'")
        for word in ("생각", "말", "빛"):
            self.assertIn(word, out)


class Condition(unittest.TestCase):
    def test_condition_versus_cause(self):
        self.assertEqual(dec(COND), "수정 완료되면 나가 보고를 보낼 것이다")
        self.assertIn("때문에", dec(COND.replace("A+B", "A=B")))

    def test_forms(self):
        for tkc, expected in [
            ('11 22 "검사" Y A=012 0/1 1/2 A+3', "나가 검사를 실행하면 승인"),
            ('11 22<! "검사" N A=012 0/1 1/2 A+3', "나가 검사를 실행하지 않았으면 거절"),
            ("abfY", None),
            ('D7! N 0+1', "7번 미완료이면 거절"),
            ('"바다" Y 0+1', "바다이면 승인"),
            ("ab 0+1:25'", "추론: 우리이면 너"),
        ]:
            with self.subTest(tkc=tkc):
                if expected is None:
                    self.assertRaises(ValueError, dec, tkc)
                else:
                    self.assertEqual(dec(tkc), expected)

    def test_roundtrip_and_validator(self):
        for tkc in (COND, COND + ":9'", "ab 0+1:9"):
            with self.subTest(tkc=tkc):
                doc = decode.from_tkc(tkc)
                self.assertEqual(doc["edges"][-1]["rel"], "R6")
                self.assertEqual(decode.to_tkc(doc), tkc)
                self.assertEqual(validator.judge(tkc)["status"], "ok")
        self.assertEqual(decode.to_tkc(decode.from_tkc("ab 0+19")), "ab 0+1:9")
        self.assertEqual(validator.judge("ab 0＋1")["tkc"], "ab 0+1")

    def test_closure(self):
        for tkc, code in [
            ("afeh 0/1 1/2 1+3", "ERR_BARE_ACT_CAUSE"),
            ('D "수정" Y 0/1 0+2', "ERR_BARE_ACT_CAUSE"),
            ('D "수정" Y A=0 0/1 A+2', "ERR_OPEN_CLAUSE"),
            ("jgh A=1 0|1 A+2", "ERR_DANGLING_MOD"),
        ]:
            with self.subTest(tkc=tkc):
                self.assertRaisesRegex(ValueError, code, decode.from_tkc, tkc)
                self.assertIn(code, " ".join(encode.check_clause_closure(encode.parse_tkc(tkc))))

    def test_schema_svg_and_tln(self):
        doc = decode.from_tkc(COND)
        schema = json.loads((ROOT / "spec/format-v0.2.json").read_text(encoding="utf-8"))
        self.assertIn("R6", schema["$defs"]["edge"]["properties"]["rel"]["enum"])
        self.assertIn('data-rel="R6"', render_svg.render_svg(doc))
        self.assertRaises(encode.EncodeError, encode.emit_tln, decode.from_tkc("ab 0+1"))

    def test_nodes_outside_clauses_kept(self):
        self.assertIn("참고", dec('ab "참고" 0+1'))


class ModifierListing(unittest.TestCase):
    def test_modifiers_once(self):
        self.assertEqual(dec('E 75 "만료" "자동 갱신 실패" 1|0 2|0 3|0'), "토큰 만료 자동 갱신 실패 오류")

    def test_mixed_relations(self):
        out = dec('77 16 "시간" 38>? A=01 0|1 A|2 2|3')
        self.assertEqual(out, "모두 동료 시간 열림(미래, 의문)")
        self.assertEqual(dec("a 75 i! A=01 0|1 A~2"), "우리의 토큰 → 말(부정) (공명)")


if __name__ == "__main__":
    unittest.main(verbosity=2)
