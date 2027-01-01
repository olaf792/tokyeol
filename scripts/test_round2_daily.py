"""Regression tests for Round 2 Turn 4 daily/colloquial compact frames."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from codec import service, validator  # noqa: E402
from scripts import encode as E  # noqa: E402
from scripts.bench_tokens import approx_tokens as cost  # noqa: E402


def test_all_round1_sentences():
    rows = [
        json.loads(line)
        for line in (ROOT / "codec/eval_live/live_round1.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
        if line.strip()
    ]
    assert len(rows) == 6
    sent_ok = 0
    sent_total = 0
    turn_ok = 0
    for row in rows:
        ko = row["ko_intended"]
        lines = re.split(r"(?<=[.!?])\s+", ko)
        all_ok = True
        for line in lines:
            sent_total += 1
            enc = service.encode(line)
            assert enc["status"] == "ok", enc
            code = enc["tkc"]
            assert code.startswith("%"), f"not compact: {line} -> {code}"
            dec = service.decode(code)
            assert dec["korean"] == line, f"{code}: {dec['korean']} != {line}"
            full = E.frame(code, 0, 1)
            assert full is not None
            ir_full = E.parse_tkc(full)
            ir_compact = E.parse_tkc(code)
            assert E.canonical(ir_full) == E.canonical(ir_compact)
            assert E.emit_tkc(ir_full) == code
            val = validator.judge(code, line)
            assert val["status"] == "ok" and not val["errors"] and not val["warnings"], val
            sent_ok += 1
            all_ok = all_ok and code.startswith("%")
        if all_ok:
            turn_ok += 1
    assert sent_total == 12 and sent_ok == 12 and turn_ok == 6


def test_daily_variants_and_unfold():
    variants = [
        ("오늘 점심 뭐 먹을까?", "%eat 882 884 ?"),
        ("내일 점심 뭐 먹을까?", "%eat 883 884 ?"),
        ("나는 된장찌개가 땡기는데.", "%want 887"),
        ("나도 파스타 좋아!", "%like 888 !"),
        ("같이 마시러 가자.", "%go 855 *"),
    ]
    for ko, expected in variants:
        enc = service.encode(ko)
        assert enc["tkc"] == expected, (ko, enc)
        assert service.decode(enc["tkc"])["korean"] == ko
        assert E.emit_tkc(E.parse_tkc(E.frame(expected, 0, 1))) == expected

    # Weight change must unfold cleanly to standard TKC without losing marks/confidence.
    unfolded = E.emit_tkc(E.parse_tkc("11 41@75 886 0/1:9 1/2"))
    assert not unfolded.startswith("%")
    assert "41@75" in unfolded

    # Ensure daily tokens are strictly shorter than Korean source.
    assert cost("%eat 881 884 ?") < cost("오늘 저녁 뭐 먹을까?")
    assert cost("%want 886") < cost("나는 김치찌개가 땡기는데.")
    assert cost("%like 886 !") < cost("나도 김치찌개 좋아!")
    assert cost("%go 854 *") < cost("같이 먹으러 가자.")


if __name__ == "__main__":
    test_all_round1_sentences()
    test_daily_variants_and_unfold()
    print("test_round2_daily: 2/2 passed (12/12 sentences, 6/6 turns)")
