"""Run with python3 -B test_e2e.py."""
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rule_codec
import service
import validator


class Smoke(unittest.TestCase):
    def roundtrip(self, source):
        result = service.encode(source)
        self.assertTrue(result["ok"], result)
        checked = validator.judge(result["tkc"], source)
        self.assertTrue(checked["ok"])
        self.assertEqual(checked["warnings"], [])
        self.assertEqual(checked["preserved_literals"], result["preserved_literals"])
        self.assertEqual(service.decode(checked["tkc"])["korean"], source)
        return result

    def test_known(self):
        self.assertEqual(self.roundtrip("여덟 AI가 토결을 잇다")["preserved_literals"], [])

    def test_unknown(self):
        self.assertIsNone(rule_codec.encode("달무리봇"))
        self.assertEqual(self.roundtrip("달무리봇")["tkc"], 'Ls:"달무리봇"')

    def test_protocol(self):
        source = "API 응답 코드 503 때문에 12번 대기 중"
        candidate = rule_codec.encode(source)
        self.assertIn("Lc:503", candidate)
        checked = validator.judge(candidate, source)
        self.assertEqual(checked["warnings"], [])
        self.assertEqual(service.encode(source)["tkc"], checked["tkc"])
        self.assertTrue(service.decode(checked["tkc"])["ok"])

    def test_broken(self):
        source = '봇이 "안녕"이라고 말했다'
        result = service.decode("dcfe 0|9", source=source)
        self.assertEqual(result["status"], "fallback")
        self.assertEqual(result["raw"], source)
        self.assertEqual(result["tkc"], 'Ls:"봇이 ″안녕″이라고 말했다"')
        self.assertTrue(validator.judge(result["tkc"])["ok"])


if __name__ == "__main__":
    success = unittest.main(exit=False).result.wasSuccessful()
    for path in ("scripts/test_roundtrip.py", "scripts/test_abbrev_weight.py",
                 "codec/test_validator.py", "codec/test_service.py"):
        run = subprocess.run([sys.executable, "-B", path], cwd=HERE.parent)
        success &= run.returncode == 0
    sys.exit(0 if success else 1)
