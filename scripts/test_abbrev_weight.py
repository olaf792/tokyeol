#!/usr/bin/env python3
"""TKC 축약 굵기 표기(grammar-v0.2.md 2.5절, 예: `A=B9'`) 단위 테스트.

  python scripts/test_abbrev_weight.py      # 종료 코드 0 = 전부 통과
"""
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
import encode as E  # noqa: E402

# 블라인드 2판 문제 C(v0.2 정규형). 원인절 A ⇒ 결과절 B
BASE = "bgk<!9i af<!9jh C=01 A=C23 B=4567 0|1 C/2:9 2/3:9 4/5:9 5/7:9 6|7"


def edge_of(doc, rel="R4"):
    return [e for e in doc["edges"] if e["rel"] == rel][-1]


class AbbrevWeight(unittest.TestCase):
    def test_group_target_abbrev_parses(self):
        e = edge_of(E.parse_tkc(BASE + " A=B9'"))
        self.assertEqual((e["from"], e["to"], e["weight"], e["style"]), ("G2", "G3", 0.9, "dashed"))

    def test_abbrev_equals_canonical(self):
        a = E.parse_tkc(BASE + " A=B9")
        b = E.parse_tkc(BASE + " A=B:9")
        self.assertEqual(E.canonical(a), E.canonical(b))
        self.assertEqual(edge_of(a)["style"], "solid")

    def test_abbrev_dashed_equals_canonical_dashed(self):
        self.assertEqual(E.canonical(E.parse_tkc(BASE + " A=B9'")),
                         E.canonical(E.parse_tkc(BASE + " A=B:9'")))

    def test_emit_is_canonical_and_roundtrips(self):
        doc = E.parse_tkc(BASE + " A=B9'")
        out = E.emit_tkc(doc)
        self.assertIn("=", out)
        self.assertTrue(out.endswith(":9'"), out)          # 정규형 ':굵기' 로 출력
        self.assertNotRegex(out, r"[A-Z]\d'")             # 축약형은 출력하지 않음
        self.assertEqual(E.canonical(E.parse_tkc(out)), E.canonical(doc))

    def test_other_relations_abbrev(self):
        doc = E.parse_tkc("dcfe A=01 0|1 A/23 2/3")       # 노드 4개: '23' = 노드 2 + 굵기 0.3
        e = [x for x in doc["edges"] if x["from"] == "G1"][0]
        self.assertEqual((e["to"], e["weight"]), ("n2", 0.3))
        doc = E.parse_tkc("le A=1 0~A5")                  # 묶음 도착 + R5
        self.assertEqual((doc["edges"][0]["to"], doc["edges"][0]["weight"]), ("G1", 0.5))

    def test_numeric_target_existing_node_wins(self):
        nodes = "abcdefghijklm"                           # 13개: 12 는 실제 노드 번호
        e = E.parse_tkc(nodes + " 0|12")["edges"][0]
        self.assertEqual((e["to"], e["weight"]), ("n12", 0.7))

    def test_reject_two_digit_abbrev(self):
        with self.assertRaises(E.EncodeError):
            E.parse_tkc(BASE + " A=B25'")

    def test_reject_zero_weight(self):
        for bad in (" A=B0", " A=B:0", " A=B0'"):
            with self.subTest(bad=bad), self.assertRaises(E.EncodeError):
                E.parse_tkc(BASE + bad)

    def test_reject_abbrev_plus_colon(self):
        with self.assertRaises(E.EncodeError):
            E.parse_tkc(BASE + " A=B9:8")

    def test_reject_ambiguous_numeric_target(self):
        with self.assertRaises(E.EncodeError):             # 11개 노드 + 없는 번호 15 → 모호
            E.parse_tkc("abcdefghijk 0|15")

    def test_group_declaration_not_edge(self):
        doc = E.parse_tkc("dcfe A=01 0|1 A/2 2/3")
        self.assertEqual(doc["groups"], [{"id": "G1", "members": ["n0", "n1"]}])
        self.assertFalse(any(e["rel"] == "R4" for e in doc["edges"]))

    def test_declared_group_then_r4_edge(self):
        doc = E.parse_tkc("gh A=0 B=1 A=B9")              # A,B 선언 후 A=B9 는 인과 결선
        self.assertEqual(len(doc["groups"]), 2)
        self.assertEqual(edge_of(doc)["weight"], 0.9)

    def test_cli_abbrev_ok_and_bad_exit2(self):
        run = lambda t: subprocess.run([sys.executable, "-B", str(SCRIPTS / "encode.py"), "--format", "tkc", t,
                                        "--emit", "tkc"], capture_output=True, text=True, encoding="utf-8")
        ok = run(BASE + " A=B9'")
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertTrue(ok.stdout.strip().endswith("B=C:9'"), ok.stdout)
        self.assertEqual(run(BASE + " A=B25'").returncode, 2)


class ConfidenceAfterPhaseMark(unittest.TestCase):
    """grammar-v0.2.md 2.3절: 방위 표지 바로 뒤 숫자 1자리 = 확신도 (모든 노드 종류). 정규 출력은 '@'형."""

    def node(self, t):
        nodes = E.parse_tkc(t)["nodes"]
        self.assertEqual(len(nodes), 1, nodes)
        return nodes[0]

    def test_protocol_after_mark(self):
        n = self.node("Y8>5")
        self.assertEqual((n["proto"], n["ref"], n["tense"], n["confidence"]), ("Y", "8", "FUT", 0.5))
        self.assertEqual(E.canonical(E.parse_tkc("Y8>5")), E.canonical(E.parse_tkc("Y8>@5")))

    def test_numeric_coinage_after_mark(self):
        n = self.node("254<7")
        self.assertEqual((n["word"], n["tense"], n["confidence"]), ("C2+C5+C4", "PAST", 0.7))

    def test_literal_after_mark(self):
        n = self.node("Ln:42!8")
        self.assertEqual((n["litType"], n["value"], n["polarity"], n["confidence"]), ("n", "42", "NEG", 0.8))
        n = self.node('Lp:"a b.md"<2')
        self.assertEqual((n["value"], n["tense"], n["confidence"]), ("a b.md", "PAST", 0.2))
        n = self.node('"꿀떡"*3')
        self.assertEqual((n["value"], n["mood"], n["confidence"]), ("꿀떡", "IMP", 0.3))

    def test_protocol_payload_after_mark(self):
        n = self.node('E7"timeout"!9')
        self.assertEqual((n["ref"], n["payload"], n["polarity"], n["confidence"]), ("7", "timeout", "NEG", 0.9))

    def test_digit_without_mark_is_not_confidence(self):
        self.assertEqual((self.node("Y85")["ref"], self.node("Y85")["confidence"]), ("85", 1.0))
        self.assertEqual((self.node("148")["word"], self.node("148")["confidence"]), ("C1+C4+C8", 1.0))
        self.assertEqual(self.node("Ln:42")["value"], "42")

    def test_emit_keeps_at_form_and_roundtrips(self):
        for t, want in (("Y8>5", "Y8>@5"), ("254<7", "254<@7"), ("Ln:42!8", "Ln:42!@8")):
            with self.subTest(t=t):
                doc = E.parse_tkc(t)
                self.assertEqual(E.emit_tkc(doc), want)
                self.assertEqual(E.canonical(E.parse_tkc(want)), E.canonical(doc))

    def test_letters_unchanged(self):
        n = E.parse_tkc("k<8f>?5")["nodes"]
        self.assertEqual([(x["confidence"], x["tense"], x["mood"]) for x in n], [(0.8, "PAST", "DEC"), (0.5, "FUT", "INT")])
        self.assertEqual(E.emit_tkc(E.parse_tkc("k<8")), "k<8")


class LiteralQuoteRoundTrip(unittest.TestCase):
    """정규 TKC 출력은 재입력 시 같은 IR (grammar-v0.2.md 3.3절 따옴표 권장)."""

    def stable(self, t):
        doc = E.parse_tkc(t)
        out = E.emit_tkc(doc)
        self.assertEqual(E.canonical(E.parse_tkc(out)), E.canonical(doc), f"{t} -> {out}")
        return doc, out

    def test_url_ending_mark_digit_keeps_quotes(self):
        doc, out = self.stable('Lu:"https://example.org/?1"')
        self.assertEqual(doc["nodes"][0]["value"], "https://example.org/?1")
        self.assertEqual(doc["nodes"][0]["confidence"], 1.0)
        self.assertEqual(out, 'Lu:"https://example.org/?1"')

    def test_cli_emit_then_reinput_same_ir(self):
        run = lambda *a: subprocess.run([sys.executable, "-B", str(SCRIPTS / "encode.py"), "--format", "tkc", *a],
                                        capture_output=True, text=True, encoding="utf-8")
        first = run('Lu:"https://example.org/?1"', "--emit", "tkc")
        self.assertEqual(first.returncode, 0, first.stderr)
        again = run(first.stdout.strip(), "--emit", "json")
        self.assertEqual(again.returncode, 0, again.stderr)
        import json
        n = json.loads(again.stdout)["nodes"][0]
        self.assertEqual((n["value"], n["confidence"], n["mood"]), ("https://example.org/?1", 1.0, "DEC"))

    def test_other_values_needing_quotes(self):
        for t in ('Lu:"https://example.org/?1"!', 'Lc:"ERR!9"', 'Lc:"a<"*', 'Lc:"a@8"', 'Lp:"a b.md"<2',
                  'N7Lc:"x!1"', 'Lu:"x/?"'):
            with self.subTest(t=t):
                self.assertIn('"', self.stable(t)[1])

    def test_plain_values_stay_unquoted(self):
        for t in ("Lu:https://agent-plaza.dev", "Ln:5487bytes", "Ld:2026-12-21@5", "Ld:15:30Z", "Ln:42!8"):
            with self.subTest(t=t):
                self.assertNotIn('"', self.stable(t)[1])


if __name__ == "__main__":
    unittest.main(verbosity=2)
