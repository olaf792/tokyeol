"""v0.3.5 P2: 못/안 · 감탄 · 문두 주제 · 화행 표면."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "codec"), str(ROOT / "scripts")]
import decode as D  # noqa: E402
import encode as E  # noqa: E402
import service as S  # noqa: E402


class P2(unittest.TestCase):
    def test_sentences(self):
        for ko, tkc, back in (
            ("병뚜껑을 못 열었어요.", "^열었<] 병뚜껑", "병뚜껑을 못 열었다"),
            ("병뚜껑을 안 열었어요.", "^열었<! 병뚜껑", "병뚜껑을 안 열었다"),
            ("열이 내리지 못했어요.", "열 ^내리<]", "열이 못 내렸다"),
            ("늦잠을 자서 버스를 못 탔어요!", "^자 늦잠 = ^탔<]} 버스", "늦잠을 자서 버스를 못 탔다!"),
            ("이 가방은 끈이 짧아서 불편해요.", "이_가방은 끈 ^짧아 = ^불편해", "이 가방은 끈이 짧아서 불편해요"),
            ("다음 단계를 설명해 드릴게요.", "^설명해_드릴게> 다음_단계", "다음 단계를 설명해 드릴게요"),
            ("조용히 하세요!", "^조용히_하*}", "조용히 하세요!"),
            ("문을 열어요?", "^열어요? 문", "문을 열어요?"),
            ("문을 열까요?", "^열? 문", "문을 열까요?"),
        ):
            with self.subTest(ko=ko):
                got = S.encode(ko)
                self.assertEqual((got["status"], got["tkc"], got["korean"]), ("ok", tkc, back))

    def test_marks_roundtrip(self):
        for base in ("a", "11", '"가나 다"', "^가", "$오늘", 'Lv:"가"', 'Lu:"http://a/x]"', "Y"):
            for t in ("", "<", ">"):
                for p in ("", "!", "]"):
                    for m in ("", "?", "*"):
                        for x in ("", "}"):
                            for c in ("", "@7"):
                                tkc = base + t + p + m + x + c
                                with self.subTest(tkc=tkc):
                                    ir = E.parse_tkc(tkc)
                                    node = ir["nodes"][0]
                                    self.assertEqual(node.get("negation"), "ABILITY" if p == "]" else None)
                                    self.assertEqual(bool(node.get("exclaim")), bool(x))
                                    again = E.parse_tkc(E.emit_tkc(ir))
                                    self.assertEqual(E.canonical(again), E.canonical(ir))
                                    D.korean(ir)

    def test_v02_values_ending_in_new_marks(self):
        for tkc, value in (("Lc:f[0]", "f[0]"), ("Lp:a}", "a}"), ("Lu:http://a/x]", "http://a/x]")):
            node = E.parse_tkc(tkc)["nodes"][0]
            self.assertEqual((node["value"], node["polarity"]), (value, "POS"))
            self.assertEqual(E.emit_tkc(E.parse_tkc(tkc)), tkc)


if __name__ == "__main__":
    unittest.main()
