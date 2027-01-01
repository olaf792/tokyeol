#!/usr/bin/env python3
"""
Tokyeol Codec AI v0.1 — Local Web Playground (127.0.0.1 only)
-------------------------------------------------------------
Single-file standard-library web UI for testing Korean ↔ TKC encoding,
validation/fallback badges, preserved literals, and live SVG rendering.

Usage:
  python -B codec/playground.py                    # Open http://127.0.0.1:8780
  python -B codec/playground.py --port 8781
  python -B codec/playground.py --smoke            # Run automated local API smoke test & exit
"""

from __future__ import annotations

import argparse
import json
import sys
import threading
import urllib.request
import xml.etree.ElementTree as ET
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Tuple

ROOT = Path(__file__).resolve().parent.parent
CODEC_DIR = Path(__file__).resolve().parent
for p in (str(CODEC_DIR), str(ROOT / "scripts")):
    if p not in sys.path:
        sys.path.insert(0, p)

import demo_cli as DC  # noqa: E402
import render_svg as RSVG  # noqa: E402

HTML_PAGE = """<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>토결 (Tokyeol) 코덱 v0.1 플레이그라운드</title>
<style>
  :root { --bg:#0b1020; --panel:#131b33; --border:#243252; --text:#e2e8f0; --muted:#94a3b8; --accent:#38bdf8; --ok:#34d399; --warn:#fbbf24; --err:#f87171; }
  * { box-sizing:border-box; }
  body { margin:0; font-family:"Pretendard","Malgun Gothic",system-ui,sans-serif; background:var(--bg); color:var(--text); }
  header { padding:16px 24px; border-bottom:1px solid var(--border); display:flex; justify-content:space-between; align-items:center; }
  header h1 { margin:0; font-size:18px; }
  header span { font-size:12px; color:var(--muted); font-family:ui-monospace,Consolas,monospace; }
  main { max-width:1100px; margin:20px auto; padding:0 20px; display:grid; grid-template-columns:1fr 1fr; gap:18px; }
  .card { background:var(--panel); border:1px solid var(--border); border-radius:12px; padding:16px; }
  .card h2 { margin:0 0 10px; font-size:14px; color:var(--accent); }
  textarea, input { width:100%; background:#090e1c; color:var(--text); border:1px solid var(--border); border-radius:8px; padding:10px; font-size:14px; font-family:inherit; }
  textarea { min-height:76px; resize:vertical; }
  .row { display:flex; gap:8px; margin-top:10px; flex-wrap:wrap; }
  button { background:#1e293b; color:var(--text); border:1px solid var(--border); border-radius:8px; padding:8px 12px; cursor:pointer; font-size:13px; }
  button.primary { background:#0284c7; border-color:#38bdf8; color:#fff; font-weight:600; }
  button:hover { filter:brightness(1.12); }
  .badge { display:inline-block; padding:3px 8px; border-radius:999px; font-size:11px; font-weight:700; font-family:ui-monospace,Consolas,monospace; margin-right:6px; }
  .b-ok { background:rgba(52,211,153,.18); color:var(--ok); border:1px solid var(--ok); }
  .b-repaired { background:rgba(251,191,36,.18); color:var(--warn); border:1px solid var(--warn); }
  .b-fallback, .b-reject { background:rgba(248,113,113,.18); color:var(--err); border:1px solid var(--err); }
  .b-lit { background:rgba(56,189,248,.16); color:var(--accent); border:1px solid var(--accent); }
  pre { background:#090e1c; border:1px solid var(--border); border-radius:8px; padding:10px; overflow:auto; font-size:12px; color:#cbd5e1; }
  #svg-box { background:#090e1c; border:1px solid var(--border); border-radius:8px; padding:8px; min-height:180px; display:flex; align-items:center; justify-content:center; overflow:auto; }
  #svg-box svg { max-width:100%; height:auto; }
  @media (max-width:860px) { main { grid-template-columns:1fr; } }
</style>
</head>
<body>
<header>
  <h1>토결 (Tokyeol) 코덱 AI v0.1 플레이그라운드</h1>
  <span>127.0.0.1 local · codec_response v0.1</span>
</header>
<main>
  <section class="card">
    <h2>1. 입력 (한국어 또는 TKC)</h2>
    <textarea id="inp">여덟 AI가 토결을 잇다</textarea>
    <div class="row">
      <button class="primary" onclick="runApi('/api/encode', {text: val()})">한국어 → TKC</button>
      <button onclick="runApi('/api/decode', {tkc: val()})">TKC → 한국어</button>
      <button onclick="runApi('/api/validate', {tkc: val(), source: '여덟 AI가 토결을 잇다'})">검증 / 폴백 시험</button>
    </div>
    <h2 style="margin-top:16px">원클릭 예제</h2>
    <div class="row">
      <button onclick="preset('여덟 AI가 토결을 잇다','encode')">정상: 여덟 AI가 토결을 잇다</button>
      <button onclick="preset('우리 AI가 김치찌개를 만들다','encode')">미등록어 Ls 보존</button>
      <button onclick="preset('dcfe 0|9','validate')">깨진 TKC 폴백</button>
      <button onclick="preset('Q7 Lp:spec/grammar-v0.2.md Ln:2lines 0/1 2|0','decode')">역디코딩 (프로토콜)</button>
    </div>
  </section>
  <section class="card">
    <h2>2. 코덱 응답 &amp; 상태 배지</h2>
    <div id="badges" style="margin-bottom:10px"></div>
    <pre id="out">버튼을 눌러 실행해 보세요.</pre>
  </section>
  <section class="card" style="grid-column:1 / -1">
    <h2>3. 실시간 토결 SVG 미리보기</h2>
    <div id="svg-box"><span style="color:#64748b">변환된 TKC가 여기에 렌더링됩니다.</span></div>
  </section>
</main>
<script>
const val = () => document.getElementById('inp').value.trim();
async function preset(text, mode) {
  document.getElementById('inp').value = text;
  if (mode === 'encode') await runApi('/api/encode', {text});
  else if (mode === 'decode') await runApi('/api/decode', {tkc: text});
  else await runApi('/api/validate', {tkc: text, source: '여덟 AI가 토결을 잇다'});
}
async function runApi(path, body) {
  const res = await fetch(path, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)});
  const data = await res.json();
  const badges = document.getElementById('badges');
  let html = `<span class="badge b-${data.status}">${String(data.status).toUpperCase()}</span>`;
  if (data.ok && data.preserved_literals && data.preserved_literals.length > 0) {
    html += `<span class="badge b-lit">LITERAL_PRESERVED (${data.preserved_literals.length})</span>`;
  }
  badges.innerHTML = html;
  document.getElementById('out').textContent = JSON.stringify(data, null, 2);
  if (data.tkc) {
    const sr = await fetch('/api/svg', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({tkc: data.tkc, theme: 'dark'})});
    document.getElementById('svg-box').innerHTML = sr.ok ? await sr.text() : '<span style="color:#f87171">SVG 렌더링 실패</span>';
  }
}
</script>
</body>
</html>
"""


class PlaygroundHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        return  # keep CLI output clean

    def _send(self, status: int, content_type: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> Dict[str, Any]:
        n = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(n).decode("utf-8") if n > 0 else "{}"
        return json.loads(raw)

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            self._send(200, "text/html; charset=utf-8", HTML_PAGE.encode("utf-8"))
        elif self.path == "/api/health":
            payload = json.dumps(DC.codec_health(), ensure_ascii=False).encode("utf-8")
            self._send(200, "application/json; charset=utf-8", payload)
        elif self.path == "/api/presets":
            eval_path = CODEC_DIR / "data" / "eval_v01.jsonl"
            items = []
            if eval_path.exists():
                for line in eval_path.read_text(encoding="utf-8").splitlines():
                    if line.strip():
                        rec = json.loads(line)
                        items.append({"id": rec.get("id"), "category": rec.get("category"), "ko": rec.get("ko"), "tkc": rec.get("tkc")})
            self._send(200, "application/json; charset=utf-8", json.dumps({"count": len(items), "items": items}, ensure_ascii=False).encode("utf-8"))
        else:
            self._send(404, "application/json; charset=utf-8", b'{"error":"not_found"}')

    def do_POST(self) -> None:
        try:
            body = self._read_json()
        except Exception as e:
            self._send(400, "application/json; charset=utf-8", json.dumps({"error": str(e)}).encode("utf-8"))
            return

        if self.path == "/api/encode":
            res = DC.codec_encode(str(body.get("text", "")), include_ir=bool(body.get("ir", False)))
            self._send(200, "application/json; charset=utf-8", json.dumps(res, ensure_ascii=False).encode("utf-8"))
        elif self.path == "/api/decode":
            res = DC.codec_decode(
                str(body.get("tkc", "")),
                source=body.get("source"),
                include_ir=bool(body.get("ir", False)),
            )
            self._send(200, "application/json; charset=utf-8", json.dumps(res, ensure_ascii=False).encode("utf-8"))
        elif self.path == "/api/validate":
            res = DC.codec_validate(
                str(body.get("tkc", "")),
                source=body.get("source"),
                include_ir=bool(body.get("ir", False)),
            )
            self._send(200, "application/json; charset=utf-8", json.dumps(res, ensure_ascii=False).encode("utf-8"))
        elif self.path == "/api/svg":
            tkc = str(body.get("tkc", ""))
            theme = str(body.get("theme", "dark"))
            res = DC.codec_validate(tkc, include_ir=True)
            if not res.get("ir"):
                self._send(400, "application/json; charset=utf-8", json.dumps(res, ensure_ascii=False).encode("utf-8"))
                return
            svg = RSVG.render_svg(res["ir"], theme_name=theme)
            self._send(200, "image/svg+xml; charset=utf-8", svg.encode("utf-8"))
        else:
            self._send(404, "application/json; charset=utf-8", b'{"error":"not_found"}')


def _http_call(url: str, payload: Dict[str, Any] | None = None) -> Tuple[int, bytes]:
    if payload is None:
        req = urllib.request.Request(url, method="GET")
    else:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=5) as resp:
        return resp.status, resp.read()


def run_smoke() -> int:
    """Start ephemeral 127.0.0.1 server, test all endpoints, verify JSON & SVG XML, then shut down."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), PlaygroundHandler)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    base = f"http://127.0.0.1:{port}"
    passed = 0
    total = 7
    try:
        st, body = _http_call(f"{base}/api/health")
        h = json.loads(body)
        assert st == 200 and h["ok"] is True
        passed += 1

        st, body = _http_call(f"{base}/api/presets")
        pr = json.loads(body)
        assert st == 200 and pr["count"] >= 1
        passed += 1

        st, body = _http_call(f"{base}/")
        assert st == 200 and b"Tokyeol" in body
        passed += 1

        st, body = _http_call(f"{base}/api/encode", {"text": "우리 AI가 김치찌개를 만들다"})
        d_enc = json.loads(body)
        assert st == 200 and d_enc["ok"] is True
        assert any("김치찌개" in x["value"] for x in d_enc["preserved_literals"])
        passed += 1

        st, body = _http_call(f"{base}/api/validate", {"tkc": "dcfe 0|9", "source": "여덟 AI가 토결을 잇다"})
        d_val = json.loads(body)
        assert st == 200 and d_val["status"] == "fallback" and d_val["raw"] == "여덟 AI가 토결을 잇다"
        passed += 1

        st, body = _http_call(f"{base}/api/decode", {"tkc": "dcfe A=01 0|1 A/2 2/3"})
        d_dec = json.loads(body)
        assert st == 200 and d_dec["ok"] is True and d_dec["direction"] == "decode" and d_dec["korean"]
        passed += 1

        st, body = _http_call(f"{base}/api/svg", {"tkc": d_enc["tkc"], "theme": "dark"})
        root = ET.fromstring(body.decode("utf-8"))
        assert st == 200 and root.tag.endswith("svg") and "viewBox" in root.attrib
        passed += 1

        print(f"PLAYGROUND SMOKE PASS: {passed}/{total} (127.0.0.1:{port}, service={h.get('service')}, presets={pr['count']}, svg={root.attrib['viewBox']})")
        return 0
    finally:
        server.shutdown()
        server.server_close()


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    ap = argparse.ArgumentParser(description="Tokyeol Codec v0.1 Local Web Playground (127.0.0.1)")
    ap.add_argument("--port", type=int, default=8780, help="Local port on 127.0.0.1 (default: 8780)")
    ap.add_argument("--smoke", action="store_true", help="Run automated local API smoke test and exit")
    args = ap.parse_args()

    if args.smoke:
        return run_smoke()

    server = ThreadingHTTPServer(("127.0.0.1", args.port), PlaygroundHandler)
    print(f"Tokyeol Playground listening on http://127.0.0.1:{args.port} (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
