import json
from pathlib import Path
import subprocess
import sys
import unittest

if __package__:
    from . import service
    from .backends import MockBackend, LocalLLMBackend
else:
    import service
    from backends import MockBackend, LocalLLMBackend

ROOT = Path(__file__).resolve().parent


class ServiceTests(unittest.TestCase):
    def test_roundtrip(self):
        for text in ("안녕, 토결", "여덟 AI가 토결을 잇다"):
            result = service.encode(text)
            self.assertTrue(result["ok"])
            self.assertEqual(service.decode(result["tkc"])["korean"], text)

    def test_unknown(self):
        for text in ("김치찌개", "도커 컨테이너", "오늘", "OAuth2 콜백"):
            result = service.encode(text)
            self.assertEqual(result["status"], "ok")
            self.assertEqual(result["preserved_literals"][0]["value"], text)
            self.assertEqual(service.decode(result["tkc"])["korean"], text)

    def test_partial(self):
        result = service.encode("안녕, 김치찌개")
        self.assertEqual(result["preserved_literals"][0]["value"], "김치찌개")
        self.assertEqual(result["korean"], "안녕, 김치찌개")

    def test_types(self):
        for value, tag in [("https://example.org/?1","u"), ("spec/a.md","p"),
                           ("5487bytes","n"), ("2027-01-01","d")]:
            item = service.encode(value)["preserved_literals"][0]
            self.assertEqual((item["litType"],item["value"]), (tag,value))

    def test_protocol(self):
        self.assertEqual(service.encode("작업 7번 완료")["tkc"], "D7")

    def test_repair(self):
        self.assertEqual(service.decode("TKC: l*e 0~1")["status"], "repaired")

    def test_reject(self):
        for raw in ("", "ab 0|99", "a\nb"):
            self.assertEqual(service.decode(raw)["status"], "reject")

    def test_fallback(self):
        raw = '원문 "그대로"'
        for result in [service.encode(raw), service.decode("@@", source=raw)]:
            self.assertEqual((result["status"],result["raw"]), ("fallback",raw))
            self.assertTrue(service.decode(result["tkc"])["ok"])

    def test_hallucination(self):
        for text, candidate in [("오늘","Ld:2027-01-01"),("응답 코드 429","Lc:HTTP_429")]:
            result = service.encode(text, MockBackend(candidate))
            self.assertEqual((result["status"],result["raw"]),("fallback",text))

    def test_task_number(self):
        for text, code in [("7번 요청","Q99"), ("17번 요청","Q7")]:
            result = service.encode(text, MockBackend(code))
            self.assertEqual((result["status"], result["raw"]), ("fallback", text))
        self.assertTrue(service.encode("17번 요청", MockBackend("Q17"))["ok"])

    def test_backends(self):
        for backend in [MockBackend("@@"), LocalLLMBackend()]:
            self.assertEqual(service.encode("테스트", backend)["status"], "fallback")

    def test_template(self):
        for text in ("81번 요청: demo.py 파일을 42ms 안에 검증",
                     "하늘이가 광장에서 팀에 정보를 전송한다",
                     "혼잡 문제로 열차가 지연됐다"):
            r = service.encode(text)
            self.assertTrue(r["ok"])
            self.assertTrue(r["ir"]["edges"])
            self.assertTrue(all(p["value"] in text for p in r["preserved_literals"]))

    def test_marked(self):
        text = "보고하다 (과거, 확신 0.7)"
        self.assertEqual(service.decode(service.encode(text)["tkc"])["korean"], text)

    def test_cli(self):
        for args, code in [(("health",),0), (("encode","안녕, 토결"),0),
                           (("decode","l*e 0~1"),0), (("decode","@@"),2),
                           (("decode","@@","--source","원문"),3)]:
            run = subprocess.run([sys.executable,"-B",str(ROOT/"cli.py"),*args],capture_output=True)
            self.assertEqual(run.returncode,code,run.stderr)
            self.assertEqual(json.loads(run.stdout)["ok"],code == 0)


if __name__ == "__main__":
    unittest.main()

