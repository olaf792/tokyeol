#!/usr/bin/env python3
"""Regression tests for Tokyeol v0.3 (Round 4 Turn 4).

Covers:
- Multi-sentence splitting & service.encode / validator.judge
- P0 partial decomposition (no whole-Ls fallback on general Korean sentences)
- P1 implicit edge inference & canonical round-trip stability
- Lv / Lt / Ln literals, validation (strict_source / hallucination rejection)
- Decoder verb conjugation (past/future questions, imperatives, Lt particle '에', R4/R5/R6)
- Zero hardcoded Round 3 content words or templates in runtime code
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "codec")]

import decode as D  # noqa: E402
import encode as E  # noqa: E402
import partial_parser as PP  # noqa: E402
import service  # noqa: E402
import validator as V  # noqa: E402


class TestSpaceNotation(unittest.TestCase):
    def test_typed_spaces(self):
        cases = [
            ('Lv:"다시 읽었"<?', '^다시_읽었<?', '다시 읽었어요?'),
            ('Lt:"오전 두 시" Lv:만날>', '$"오전 두 시" ^만날>', '오전 두 시에 만날 것이다'),
            ('Ln:"세 번" Lv:읽었<', '&세_번 ^읽었<', '세 번 읽었다'),
        ]
        for quoted, short, ko in cases:
            with self.subTest(short=short):
                ir = E.parse_tkc(quoted)
                self.assertEqual(E.emit_tkc(ir), short)
                self.assertEqual(E.canonical(ir), E.canonical(E.parse_tkc(short)))
                checked = V.judge(short, ko, strict_source=True)
                self.assertEqual(checked["status"], "ok")
                self.assertEqual(checked["korean"], ko)
                wrong = ko.replace(" ", "_", 1)
                self.assertEqual(V.judge(short, wrong, strict_source=True)["status"], "fallback")

    def test_literal_underscore(self):
        for code, value in [('Lv:"다시_읽었"<?', '다시_읽었'), ('Lt:"오전_두"', '오전_두'),
                            ('Ln:"세_번"', '세_번'), ('Ln:3_items', '3_items')]:
            checked = V.judge(code, value, strict_source=True)
            self.assertEqual(checked["status"], "ok")
            self.assertIn(value, checked["korean"])
            self.assertEqual(checked["tkc"], code.replace("Lv:", "^").replace("Lt:", "$").replace('Ln:"', '&"'))
            self.assertEqual(V.judge(code, value.replace("_"," "), True)["status"], "fallback")

    def test_cross_sentence_hallucination(self):
        tkc = "Lv:다시_읽었<\nLv:먼저_갔<"
        result = V.judge(tkc, "먼저 갔다. 다시 읽었다.", strict_source=True)
        self.assertEqual(result["status"], "fallback")


class TestRoundFive(unittest.TestCase):
    def test_marks(self):
        import render_svg as svg
        from xml.etree import ElementTree
        doc = E.parse_tkc("a]}")
        tln = E.emit_tln(doc)
        self.assertEqual(E.emit_tkc(E.parse_tln(tln)), "a]}")
        for ir in (svg.parse_tln(tln), E.parse_tkc("^갔<]}")):
            root = ElementTree.fromstring(svg.render_svg(ir))
            self.assertEqual({n.text for n in root.iter() if n.get("data-mark")}, {"]", "}"})

    def test_repair(self):
        self.assertEqual(V.judge("^갔<］｝")["korean"], "못 갔다!")
        self.assertEqual(V.judge('L:"두 값"')["korean"], "두 값")
        self.assertEqual(V.judge("L:값")["korean"], "값")
        self.assertEqual(V.judge('^"값］"')["ir"]["nodes"][0]["value"], "값］")
        self.assertEqual(V.repair("＾갔＜］｝"), "^갔<]}")
        self.assertEqual(V.repair('"］｝"'), '"］｝"')


class TestSentenceSplit(unittest.TestCase):
    def test_split_multi_and_protect_urls_decimals(self):
        text = "회의가 끝났어요. 버전 2.5 문서는 https://example.org/a?b=1 참고하세요! 괜찮나요?"
        parts = PP.split_sentences(text)
        self.assertEqual(
            parts,
            ["회의가 끝났어요.", "버전 2.5 문서는 https://example.org/a?b=1 참고하세요!", "괜찮나요?"],
        )

    def test_service_encode_multiline_and_validator(self):
        turn = "비가 왔어요. 우산을 가져갔나요?"
        res = service.encode(turn)
        self.assertEqual(res["status"], "ok")
        lines = res["tkc"].splitlines()
        self.assertEqual(len(lines), 2)
        v = V.judge(res["tkc"], turn, strict_source=True)
        self.assertEqual((v["status"], v["errors"], v["warnings"]), ("ok", [], []))


class TestPartialParserAndImplicitEdges(unittest.TestCase):
    def test_general_sentences_decompose_and_roundtrip(self):
        samples = [
            "지하철이 늦어서 약속 시간에 못 갔어요.",
            "새 기능을 배포하면 지표를 확인하겠습니다.",
            "창문을 열어 주실래요?",
            "아침에 운동을 했어요.",
            "모니터 두 개를 추가했습니다.",
        ]
        for ko in samples:
            with self.subTest(ko=ko):
                res = service.encode(ko)
                self.assertEqual(res["status"], "ok")
                self.assertNotEqual(res["tkc"], f'Ls:"{ko}"')
                val = V.judge(res["tkc"], ko, strict_source=True)
                self.assertEqual((val["status"], val["errors"], val["warnings"]), ("ok", [], []))
                ir = E.parse_tkc(res["tkc"])
                self.assertEqual(E.canonical(E.parse_tkc(E.emit_tkc(ir))), E.canonical(ir))

    def test_bare_noun_returns_none(self):
        self.assertIsNone(PP.encode_partial("도커 컨테이너"))


class TestLvLtLnDecoderAndValidator(unittest.TestCase):
    def test_past_and_future_questions(self):
        self.assertEqual(D.korean(E.parse_tkc('Lv:챙겼<? "우산"')), "우산을 챙겼어요?")
        self.assertEqual(D.korean(E.parse_tkc('Lv:먹>? "점심"')), "점심을 먹을까요?")
        self.assertEqual(D.korean(E.parse_tkc('Lv:가>? "공원"')), "공원을 갈까요?")
        self.assertEqual(D.korean(E.parse_tkc('Lv:풀릴>?@7')), "풀릴 것 같나요?(확신도 0.7)")

    def test_imperative_batchim(self):
        self.assertEqual(D.korean(E.parse_tkc('Lv:가*')), "가세요")
        self.assertEqual(D.korean(E.parse_tkc('Lv:읽* "책"')), "책을 읽으세요")

    def test_lt_postposition_rule(self):
        # Non-deictic time nouns receive '에'
        self.assertEqual(D.korean(E.parse_tkc('Lt:"그날 오전" "회의" Lv:있')), "회의가 그날 오전에 있다")
        self.assertEqual(D.korean(E.parse_tkc('Lt:밤 "눈" Lv:왔<')), "눈이 밤에 왔다")
        self.assertEqual(D.korean(E.parse_tkc('Lt:"작업 전" Lv:점검하')), "작업 전에 점검하다")
        # Already postpositioned or deictic adverbs stay untouched
        self.assertEqual(D.korean(E.parse_tkc('Lt:방금부터 "오류" Lv:났<')), "오류가 방금부터 났다")
        self.assertEqual(D.korean(E.parse_tkc('Lt:내일 Lv:갈> "부산"')), "내일 부산을 갈 것이다")
        self.assertEqual(D.korean(E.parse_tkc('Lt:"오후 두 시쯤" + Lv:괜찮')), "오후 두 시쯤이면 괜찮다")

    def test_lv_lt_ln_validator_hallucination_rejected(self):
        src = "아침에 알림을 확인했어요."
        # Hallucinated Lv/Lt must fall back under strict_source=True
        for bad in ('Lv:삭제했< "알림"', 'Lt:자정 Lv:확인했< "알림"', 'Ln:"세 번" Lv:확인했< "알림"'):
            with self.subTest(bad=bad):
                res = V.judge(bad, src, strict_source=True)
                self.assertEqual(res["status"], "fallback")
                self.assertTrue(res["tkc"].startswith('Ls:"'))

    def test_r4_no_duplicate_because_and_r5_contrast(self):
        self.assertEqual(D.korean(E.parse_tkc('Lv:늦어져 = Lv:미안합')), "늦어져서 미안합니다")
        self.assertEqual(
            D.korean(E.parse_tkc('"우산"| Lv:챙겼<! ~ Lv:쉬 - Lv:"차 어때"?')),
            "우산 안 챙겼는데 쉬고 차 어때?",
        )


class TestNoRound3Hardcoding(unittest.TestCase):
    def test_runtime_has_no_round3_content_words(self):
        forbidden = [
            "디자인 검토", "병원 예약", "결제 API", "타임아웃",
            "서버 로그", "커넥션 풀", "커넥션 누수", "삼겹살", "우산", "패치",
        ]
        targets = [
            ROOT / "codec" / "partial_parser.py",
            ROOT / "codec" / "rule_codec.py",
            ROOT / "codec" / "backends.py",
            ROOT / "codec" / "service.py",
            ROOT / "codec" / "validator.py",
            ROOT / "scripts" / "encode.py",
            ROOT / "scripts" / "decode.py",
            ROOT / "scripts" / "render_svg.py",
        ]
        for path in targets:
            text = path.read_text(encoding="utf-8")
            for word in forbidden:
                self.assertNotIn(word, text, f"hardcoded word {word!r} found in {path}")
            self.assertIsNone(re.search(r'"%([a-z]+)\s', text.replace('"%s"', "")) if "partial_parser" in path.name else None)


if __name__ == "__main__":
    unittest.main(verbosity=2)
