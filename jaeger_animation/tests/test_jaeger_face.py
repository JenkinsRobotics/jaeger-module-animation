"""The pack's curves morph continuously; no mouth/eye bitmap is swapped."""

import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading

import pytest

from jaeger_animation.avatar import WEB


def test_vector_expression_and_phoneme_contours():
    sync_api = pytest.importorskip("playwright.sync_api")
    asset = Path.home() / "GITHUB/JaegerAvatar/avatars/jaeger/rigs/mascot.json"
    if not asset.exists():
        pytest.skip("Jaeger pack catalog unavailable")
    rig = json.loads(asset.read_text())

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(WEB), **kwargs)

        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.path != "/":
                return super().do_GET()
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(
                b'<script type="importmap">{"imports":{"three":"/vendor/three/build/three.module.js"}}</script>'
            )

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_api.sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                page = browser.new_page()
                page.goto(f"http://127.0.0.1:{server.server_port}")
                results = page.evaluate(
                    """async rig => {
                  const {eyeContour,mouthContour}=await import('/render-jaeger-head.js');
                  const {Rig,EMOTIONS}=await import('/rig.js');
                  let finite=true,largestStep=0;const signatures=new Set();
                  const r=new Rig();r.nextBlink=r.nextFix=999;r.blinkAt=-999;r.blink=()=>{};
                  for(const name of Object.keys(EMOTIONS)){
                    r.setEmotion(name);let last=null;
                    for(let i=0;i<120;i++){
                      r.tick(1/60);const eye=eyeContour(r.out,rig.eyes,0),mouth=mouthContour(r.out,rig.mouth);
                      finite&&=[...eye,...mouth].every(Number.isFinite)&&eye.length===26&&mouth.length===26;
                      if(last)largestStep=Math.max(largestStep,...eye.map((x,i)=>Math.abs(x-last[i])));
                      last=eye;
                    }
                    signatures.add(JSON.stringify(last.map(x=>Math.round(x))));
                  }
                  const before=mouthContour({speech:1,jaw:.5,round:.449},rig.mouth),after=mouthContour({speech:1,jaw:.5,round:.451},rig.mouth);
                  return {finite,largestStep,distinct:signatures.size,
                    thresholdDelta:Math.max(...before.map((x,i)=>Math.abs(x-after[i]))),
                    closed:mouthContour({speech:1,jaw:1,shut:1},rig.mouth),
                    love:eyeContour({heart:1,lidL:1,smile:.7},rig.eyes,0)};
                }""",
                    rig,
                )
                assert results["finite"] and results["distinct"] >= 10
                assert results["largestStep"] < 18
                assert results["thresholdDelta"] < 0.1
                assert results["closed"] == pytest.approx(
                    rig["mouth"]["poses"]["closed"]
                )
                assert results["love"] == pytest.approx(rig["eyes"]["poses"]["love"])
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
