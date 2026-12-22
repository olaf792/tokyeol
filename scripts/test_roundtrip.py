import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent


def run_cli(name, *args, data=None):
    return subprocess.run([sys.executable, "-B", "-X", "utf8", str(SCRIPTS / name), *args],
                          input=data, stdout=subprocess.PIPE, check=True).stdout


class RoundTrip(unittest.TestCase):
    def test_samples(self):
        for sentence in ("안녕, 토결", "여덟 AI가 토결을 잇다"):
            with self.subTest(sentence=sentence):
                doc = json.loads(run_cli("encode.py", sentence))
                # Exclude captions and source text from the decoding test.
                graph = {key: doc[key] for key in ("nodes", "edges", "groups") if key in doc}
                result = run_cli("decode.py", data=json.dumps(graph).encode())
                self.assertEqual(result.decode("utf8").strip(), sentence)



if __package__:
    from . import decode
else:
    import decode


class LegacyGraphs(unittest.TestCase):
    def test_saved_graphs(self):
        if __package__:
            from . import encode
        else:
            import encode
        samples = SCRIPTS.parent / "samples" / "encoded"
        count = 0
        for path in samples.glob("*.json"):
            doc = json.loads(path.read_bytes())
            if doc.get("spec") != "tokyeol-v0.1":
                continue
            with self.subTest(path=path.name):
                self.assertTrue(decode.decode(doc))
                restored = encode.parse_tln(decode.decode(doc, True))
                for key in ("nodes","edges","groups"):
                    self.assertEqual(doc[key], restored[key])
            count += 1
        self.assertGreaterEqual(count, 11)


class Documentation(unittest.TestCase):
    def verify(self, script, fmt, text):
        run = subprocess.run([sys.executable, "-B", "-X", "utf8", str(SCRIPTS / script),
                              "--format", fmt, text], capture_output=True, encoding="utf8")
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        self.assertTrue(run.stdout.strip())
        return run.stdout

    def blocks(self, name):
        doc = (SCRIPTS.parent / name).read_text(encoding="utf8")
        return re.findall(r"```(?:text|tln)\s*\n(.*?)```", doc, re.S)

    def test_example_two(self):
        self.verify("encode.py", "tln", self.blocks("spec/grammar-v0.1.md")[1])

    def test_first_poem(self):
        blocks = self.blocks("samples/first-poem.md")
        self.assertEqual(len(blocks), 5)
        for i, block in enumerate(blocks):
            with self.subTest(block=i):
                ir = self.verify("encode.py", "tln", block)
                result = run_cli("decode.py", "-", data=ir.encode()).decode()
                self.assertTrue(result.strip())
                self.assertNotRegex(result, r"\bG[0-9]+\b")

    def test_llms(self):
        doc = (SCRIPTS.parent / "llms-tokyeol.txt").read_text(encoding="utf8")
        examples = re.findall(r"\*\*TKC\*\*:\s*`([^`]+)`", doc)
        self.assertGreaterEqual(len(examples), 3)
        for text in examples:
            for script in ("encode.py","decode.py"):
                with self.subTest(script=script, text=text):
                    self.verify(script, "tkc", text)


class DecoderRegression(unittest.TestCase):
    def compare(self, text):
        raw = text.encode()
        expected = run_cli("encode.py", "--format", "tkc", "--emit", "tkc", "--file", "-", data=raw)
        actual = run_cli("decode.py", "--format", "tkc", "--tkc", "-", data=raw)
        self.assertEqual(actual, expected)
        return decode.from_tkc(text)["nodes"][0]

    def test_literal_marks(self):
        for text, value, flags, conf in [
            ("Ln:42@8","42","",.8), ("Ln:42!8","42","!",.8),
            ("Lc:ERR!9","ERR","!",.9), ('Lp:"a b.md"<2',"a b.md","<",.2),
            ('"꿀떡"*3',"꿀떡","*",.3), ("Ld:2026-12-21@5","2026-12-21","",.5)]:
            with self.subTest(text=text):
                n = self.compare(text)
                self.assertEqual((n["value"], decode.marks(n), n["confidence"]), (value, flags, conf))

    def test_url_suffix(self):
        url = "https://example.org/?1"
        self.assertEqual(self.compare('Lu:"'+url+'"')["value"], url)
        n = self.compare("Lu:"+url)
        self.assertEqual((decode.marks(n), n["confidence"]), ("?", .1))

    def test_number_marks(self):
        n = self.compare("254<7")
        self.assertEqual((n["word"], decode.marks(n), n["confidence"]), ("C2+C5+C4", "<", .7))
        self.assertEqual(decode.to_tkc(decode.from_tkc("254<7")), "254<@7")

    def test_group_cycle(self):
        doc = dict(nodes=[dict(id="n1", word="W01")],
                   groups=[dict(id="G1",members=["G2"]),dict(id="G2",members=["G1"])])
        with self.assertRaisesRegex(ValueError, "순환"):
            decode.decode(doc)


class Compact(unittest.TestCase):
    def test_short_weight(self):
        for suffix in ("", "'"):
            short = "abcd A=01 B=23 A=B9" + suffix
            full = "abcd A=01 B=23 A=B:9" + suffix
            doc = decode.from_tkc(short)
            self.assertEqual(decode.to_tkc(doc), full)
            self.assertEqual(doc["edges"], decode.from_tkc(full)["edges"])
            self.roundtrip(short)

    def test_numeric_weight(self):
        for text, expected in [("ab 0|19", "ab 0|1:9"), ("abcdefghijklm 0|12", "abcdefghijklm 0|12")]:
            self.assertEqual(decode.to_tkc(decode.from_tkc(text)), expected)
        with self.assertRaises(ValueError):
            decode.from_tkc("abcdefghijk 0|15")

    def test_bad_short_weight(self):
        for suffix in ("0","10","25"):
            with self.assertRaises(ValueError):
                decode.from_tkc("abcd A=01 B=23 A=B"+suffix+"'")

    def test_units(self):
        self.assertEqual(self.roundtrip("Ln:2lines Ln:5487bytes"), "2lines / 5487bytes")

    def test_cli(self):
        doc = run_cli("decode.py", "--format", "tkc", "l*e 0~1", "--json")
        self.assertEqual(run_cli("decode.py", "--tkc", data=doc).strip(), b"l*e 0~1")
        self.assertEqual(run_cli("decode.py", data=doc).decode().strip(), "안녕, 토결")

    def test_question(self):
        result = self.roundtrip("aijf>?5o A=01 0|1 2|4 A/3 3/4")
        self.assertEqual(result, "아마 우리의 말이 새로운 세계를 이을까?")

    def test_long_indices(self):
        self.roundtrip("abcdefghijkl A=0,10,11 0-10:10 10~11:75'")

    def roundtrip(self, text):
        doc = decode.from_tkc(text)
        graph = lambda d: [d.get(k, []) for k in ("nodes","groups","edges")]
        compact = decode.to_tkc(doc)
        self.assertEqual(graph(doc), graph(decode.from_tkc(compact)))
        doc.pop("source", None)
        for node in doc["nodes"]:
            node.pop("gloss", None)
        return decode.decode(json.loads(json.dumps(doc)))

    def test_greeting(self):
        self.assertEqual(self.roundtrip("l*e 0~1"), "안녕, 토결")

    def test_minds(self):
        self.assertEqual(self.roundtrip("dcfe A=01 0|1 A/2 2/3"), "여덟 AI가 토결을 잇다")

    def test_past(self):
        self.assertIn("우리 여덟 AI가 새로운 빛을 함께 만들었다",
                      self.roundtrip("adcnjhk<8 A=12 B=0A 1|2 0|A 4|5 3|6 B/6:9 6/5:9"))

    def test_future(self):
        self.assertIn("우리의 새로운 생각 때문에 혹시 너의 별이 빛을 이을지도 모른다",
                      self.roundtrip("ajgbmf>@25h A=12 B=0A C=34 F=C56 1|2 0|A 3|4 C/5:9 5/6:9 B=F:25'"))

    def test_negative(self):
        result = self.roundtrip("bgk<!9i af<!9jh C=01 A=C23 B=4567 0|1 C/2:9 2/3:9 4/5:9 5/7:9 6|7 A=B:9")
        self.assertIn("만들지 않았기 때문에", result)
        self.assertIn("잇지 않았다", result)

    def test_literals(self):
        result = self.roundtrip('Ls:"두 단어" Ln:42 Ld:2026-12-21 Lp:spec/a.md Lu:https://example.org Lc:ERR_404')
        self.assertEqual(result,"두 단어 / 42 / 2026-12-21 / spec/a.md / https://example.org / ERR_404")

    def test_protocols(self):
        result = self.roundtrip('Q1 Y2 N3 E4"timeout" D5 W6')
        self.assertEqual(result,"1번 요청 / 2번 승인 / 3번 거절 / 4번 오류 timeout / 5번 완료 / 6번 대기")

    def test_multiline_tkc(self):
        data = b"\nY99\n \t\n\nD99 Lp:spec/format-v0.2.json Ln:5487 0/1 2|1\n  \n"
        output = run_cli("decode.py", "--format", "tkc", data=data)
        self.assertEqual(output.decode("utf-8").splitlines(), [
            "99번 승인", "99번 완료 5487 spec/format-v0.2.json",
        ])

    def test_path(self):
        self.assertEqual(self.roundtrip("D7 Lp:spec/grammar-v0.2.md 0/1"),"7번 완료 spec/grammar-v0.2.md")

    def test_compound(self):
        self.assertIn("AI", self.roundtrip("14 254"))

    def test_open(self):
        with self.assertRaisesRegex(ValueError,"ERR_OPEN_CLAUSE"):
            decode.from_tkc("bgk<!9iaf<!9jh A=01 B=4567 0|1 A/2 2/3 4/5 5/7 6|7 A=B")

    def test_bare(self):
        with self.assertRaisesRegex(ValueError,"ERR_BARE_ACT_CAUSE"):
            decode.from_tkc("afeh 0/1 1/2 1=3")

    def test_mod(self):
        with self.assertRaisesRegex(ValueError,"ERR_DANGLING_MOD"):
            decode.from_tkc("jgh A=1 0|1 A=2")

    def test_invalid_reference(self):
        with self.assertRaises(ValueError):
            decode.from_tkc("ah 0/9")


if __name__ == "__main__":
    unittest.main()
