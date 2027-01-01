#!/usr/bin/env python3
"""4라운드 2턴: 절·복합문 분해와 암묵 결선 방출 회귀 테스트.

  python -B scripts/test_v03_clauses.py
예문은 3라운드 14문장과 겹치지 않는 일반 문장이다.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "codec")]
import encode as E  # noqa: E402
import service  # noqa: E402


def explicit(tkc):
    """암묵 표기가 펼쳐진 결선을 TKC 기호로."""
    doc = E.parse_tkc(tkc)
    return [e["from"].lstrip("n") + E.REL2SYM[e["rel"]] + e["to"].lstrip("n") for e in doc["edges"]]


class ImplicitEdges(unittest.TestCase):
    def test_inference(self):
        for case, (tkc, edges) in enumerate([
            ('11 Lt:내일 Lv:보낼> "자료"', ["0/2", "1|2", "2/3"]),
            ('"학교"| Lv:갔<', ["0|1"]),
            ('"비" Lv:오 + Lv:취소할> "경기"', ["0/1", "2/3", "G1+G2"]),
            ("Lv:늦 = Lv:뛰었<", ["0=1"]),
            ("Lv:가 - Lv:먹 ~ Lv:자", ["0-1", "1~2"]),
        ]):
            with self.subTest(tkc=tkc):
                self.assertEqual(explicit(tkc), edges)
                doc = E.parse_tkc(tkc)
                self.assertEqual(E.emit_tkc(doc), ["11 $내일 ^보낼> 자료", "학교| ^갔<", "비 ^오 + ^취소할> 경기", "^늦 = ^뛰었<", "^가 - ^먹 ~ ^자"][case])
                self.assertEqual(E.canonical(E.parse_tkc(E.emit_tkc(doc))), E.canonical(doc))

    def test_explicit_equals_implicit(self):
        full = E.parse_tkc('"비" Lv:오 Lv:취소할> "경기" A=01 B=23 0/1 2/3 A+B')
        self.assertEqual(E.emit_tkc(full), '비 ^오 + ^취소할> 경기')

    def test_non_default_edges_stay_explicit(self):
        tkc = '11 Lv:보낼> "자료" 0/1:9 1/2'
        self.assertEqual(E.emit_tkc(E.parse_tkc(tkc)), tkc.replace("Lv:", "^"))

    def test_v02_lists_unchanged(self):
        for tkc in ("Ln:2lines Ln:5487bytes", 'Q1 Y2 N3 E4"timeout" D5 W6', "14 254"):
            self.assertEqual(E.parse_tkc(tkc)["edges"], [])

    def test_rejects(self):
        for tkc in ('"가" Lv:오 + Lv:가 0/1', "Lv:가 Lv:오 + Lv:자", "+ Lv:가", "Lv:가 +", 'ab| Lv:가', '"가" "나" + Lv:가'):
            with self.subTest(tkc=tkc):
                self.assertRaises(E.EncodeError, E.parse_tkc, tkc)


class UnderscoreValues(unittest.TestCase):
    def test_space_form(self):
        for quoted, short, value in [
            ('Lv:"옮겨도 될"?', "Lv:옮겨도_될?", "옮겨도 될"),
            ('Lt:"월요일 오전 9시까지"', "Lt:월요일_오전_9시까지", "월요일 오전 9시까지"),
            ('Ln:"세 번 연속"', "Ln:세_번_연속", "세 번 연속"),
            ('Lv:"풀릴 듯">@7', "Lv:풀릴_듯>@7", "풀릴 듯"),
        ]:
            with self.subTest(short=short):
                a, b = E.parse_tkc(quoted), E.parse_tkc(short)
                self.assertEqual(b["nodes"][0]["value"], value)
                self.assertEqual(E.canonical(a), E.canonical(b))
                expected = {'Lv:옮겨도_될?': '^옮겨도_될?', 'Lt:월요일_오전_9시까지': '$"월요일 오전 9시까지"', 'Ln:세_번_연속': '&"세 번 연속"', 'Lv:풀릴_듯>@7': '^풀릴_듯>@7'}[short]
                self.assertEqual((E.emit_tkc(a), E.emit_tkc(b)), (expected, expected))

    def test_real_underscore_and_symbols_stay_quoted(self):
        for tkc, value in [('Lv:"a_b 실행"', "a_b 실행"), ('Lv:"a_b"', "a_b"), ('Lt:"9시 (월)"', "9시 (월)"),
                           ('Lv:"정말? 가"', "정말? 가")]:
            with self.subTest(tkc=tkc):
                doc = E.parse_tkc(tkc)
                self.assertEqual(doc["nodes"][0]["value"], value)
                self.assertEqual(E.canonical(E.parse_tkc(E.emit_tkc(doc))), E.canonical(doc))

    def test_v02_underscores_untouched(self):
        for tkc in ("Ln:3_items", "Lp:a_b/c_d.py", "Lc:ERR_OPEN_CLAUSE", "Lu:https://x.y/a_b"):
            doc = E.parse_tkc(tkc)
            self.assertIn("_", doc["nodes"][0]["value"])
            self.assertEqual(E.emit_tkc(doc), tkc)
        self.assertEqual(E.emit_tkc(E.parse_tkc('Ln:"2 lines"')), 'Ln:"2 lines"')


class DefaultModifier(unittest.TestCase):
    def test_visible_particle_needs_no_mark(self):
        for tkc in ('"학교에" Lv:갔<', '"서버부터" Lv:켜', '"도서관은" Lt:9시부터 Lv:열', '"친구에게도" Lv:말했<'):
            with self.subTest(tkc=tkc):
                self.assertNotIn("0/", " ".join(explicit(tkc)))
                self.assertEqual(E.emit_tkc(E.parse_tkc(tkc)), tkc.replace(chr(34), "").replace("Lv:", "^").replace("Lt:", "$"))
        self.assertEqual(E.emit_tkc(E.parse_tkc('"학교에"| Lv:갔<')), '학교에 ^갔<')

    def test_ambiguous_keeps_mark(self):
        for noun in ("경로", "온도", "아직"):
            self.assertEqual(explicit(f'"{noun}" Lv:바뀌었<'), ["0/1"])
            self.assertEqual(E.emit_tkc(E.parse_tkc(f'"{noun}"| Lv:바뀌었<')), f'{noun}| ^바뀌었<')

    def test_subject_that_looks_adverbial_stays_explicit(self):
        tkc = '"학교에" Lv:있 0/1'
        self.assertEqual(E.emit_tkc(E.parse_tkc(tkc)), tkc.replace("Lv:", "^"))


class Clauses(unittest.TestCase):
    CASES = [
        ("비가 오면 경기를 취소할게요.", '비 ^오 + ^취소할게> 경기'),
        ("길이 막혀서 버스가 30분 뒤에 도착할 것 같아요.", '길 ^막혀 = 버스 $30분_뒤 ^도착할>@7'),
        ("메모리가 부족하니까 캐시를 지워야 합니다.", '메모리 ^부족하 = ^지워야 캐시'),
        ("비밀번호를 바꾸지 않으면 계정이 잠깁니다.", '^바꾸! 비밀번호 + 계정 ^잠깁'),
        ("약을 먹어도 열이 내리지 않았어요.", '^먹어도 약 ~ 열 ^내리<!'),
        ("눈이 왔지만 학교에 갔다.", '눈 ^왔지만 ~ 학교에 ^갔<'),
        ("커피를 마시고 산책하면 잠이 안 와요.", '^마시 커피 - ^산책하 + 잠 ^와!'),
        ("정전 때문에 주문이 멈췄습니다.", '정전 = 주문 ^멈췄<'),
        ("회의를 시작하기 전에 자료를 읽었나요?", '$"회의를 시작하기 전" ^읽었<? 자료'),
        ("배포 후에 오류율이 두 배 이상 늘었어요.", '$배포_후 오류율 &"두 배 이상" ^늘었<'),
        ("관리자가 요청을 거절했습니다.", '관리자 ^거절했< 요청'),
        ("우리는 아침 산책을 좋아한다.", 'a ^좋아한다 아침_산책'),
    ]

    def test_clauses(self):
        for ko, tkc in self.CASES:
            with self.subTest(ko=ko):
                got = service.encode(ko)
                self.assertEqual((got["status"], got["tkc"], got["warnings"]), ("ok", tkc, []))

    def test_not_a_boundary(self):
        for ko in ("테스트를 실행하고 있어요.", "창고 열쇠를 찾았어요.", "화면 밝기를 낮췄어요.", "안내서 초안을 썼어요.",
                   "창문을 열어도 될까요?"):
            with self.subTest(ko=ko):
                self.assertEqual(E.parse_tkc(service.encode(ko)["tkc"])["groups"], [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
