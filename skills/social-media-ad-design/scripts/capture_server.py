#!/usr/bin/env python3
"""Local capture receiver: lets a page in the browser pane save large JSON captures straight to disk.

Runs on 127.0.0.1 only. Pages POST JSON to http://127.0.0.1:<port>/save?name=<file>.json and it is
written to --out. Handles CORS and Chrome's Private Network Access preflight. Nothing is sent anywhere else.

  py capture_server.py --out research/pinterest --port 8765
Stop with Ctrl+C (or stop the background task).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import cli  # noqa: E402

# Pinterest's own country sites, written out: "pinterest." followed by anything would also trust pinterest.com.someone-else.example
PINTEREST = r"pinterest\.(?:com|com\.au|com\.mx|com\.br|co\.uk|co\.kr|co\.in|at|ca|ch|cl|de|dk|es|fi|fr|ie|in|info|it|jp|nl|no|nz|ph|pt|ru|se)"
SITES = rf"^https://(?:[a-z0-9-]+\.)*(?:{PINTEREST}|behance\.net|dribbble\.com|are\.na|savee\.it)$"
ALLOWED_ORIGINS = re.compile(SITES)
MAX_BODY = 100_000_000


def free_name(p: Path) -> Path:
    """Never overwrite an earlier capture: board.json, board-2.json, ..."""
    q, n = p, 1
    while q.exists():
        n += 1
        q = p.with_name(f"{p.stem}-{n}{p.suffix}")
    return q


LOCK = threading.Lock()


class H(BaseHTTPRequestHandler):
    out: Path = Path(".")

    def _cors(self):
        origin = self.headers.get("Origin", "")
        if ALLOWED_ORIGINS.match(origin):
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Access-Control-Allow-Private-Network", "true")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        # Receiver page: a capture tab opens this with window.open() and hands data over via postMessage.
        # This sidesteps sites whose Content-Security-Policy blocks fetch() to localhost.
        page = b"""<!doctype html><meta charset=utf-8><title>capture receiver</title>
<body style="font:14px system-ui;padding:20px">waiting for capture...<pre id=log></pre><script>
const log = m => document.getElementById('log').textContent += m + '\\n';
window.addEventListener('message', async (e) => {
  if (!new RegExp(__SITES__).test(e.origin)) return;
  const {name, payload} = e.data || {};
  if (!name) return;
  const r = await fetch('/save?name=' + encodeURIComponent(name), {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(payload)}).then(r=>r.json()).catch(err=>({error:String(err)}));
  log(name + ' -> ' + JSON.stringify(r));
  e.source && e.source.postMessage({ack: name, result: r}, e.origin);
});
if (window.opener) window.opener.postMessage({ready: true}, '*');
// Fragment hand-off: the capture tab navigates to /recv#<encodeURIComponent(JSON {name, payload})>.
// The fragment never leaves the browser except via this same-origin POST to 127.0.0.1.
(async () => {
  if (location.hash.length < 2) return;
  try {
    const {name, payload} = JSON.parse(decodeURIComponent(location.hash.slice(1)));
    const r = await fetch('/save?name=' + encodeURIComponent(name), {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(payload)}).then(r=>r.json());
    document.title = 'saved ' + name;
    log('saved ' + name + ' -> ' + JSON.stringify(r));
    window.__saved = r;
    history.replaceState(null, '', '/recv');
  } catch (err) { log('error ' + err); window.__saved = {error: String(err)}; }
})();
</script>""".replace(b"__SITES__", json.dumps(SITES).encode())
        self.send_response(200)
        self.send_header("X-Frame-Options", "DENY")  # no hidden frames: a hand-off has to happen in a tab you can see
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(page)

    def _trusted(self) -> bool:
        """Browsers always send Origin on a POST: accept this server's own page and the listed design sites only.
        The Host check stops a site that points its own domain at 127.0.0.1."""
        port = self.server.server_address[1]
        own = {f"127.0.0.1:{port}", f"localhost:{port}"}
        origin = self.headers.get("Origin")
        return self.headers.get("Host", "") in own and (origin is None or origin in {f"http://{h}" for h in own} or bool(ALLOWED_ORIGINS.match(origin)))

    def do_POST(self):
        if not self._trusted():
            self.send_response(403)
            self.end_headers()
            return
        q = parse_qs(urlparse(self.path).query)
        name = re.sub(r"[^A-Za-z0-9._-]", "_", (q.get("name") or [""])[0]).removesuffix(".json")[:110].strip(".") or "capture"
        try:
            n = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(n)) if 0 < n <= MAX_BODY else None
            if not isinstance(data, (dict, list)):
                raise ValueError
        except ValueError:
            self.send_response(400)
            self._cors()
            self.end_headers()
            return
        with LOCK:
            p = free_name(self.out / f"{name}.json")  # "." would be the folder itself, and the ingest scripts read *.json
            p.write_text(json.dumps(data, ensure_ascii=True, indent=1), encoding="utf-8")
        found = data if isinstance(data, list) else data.get("items") or data.get("rows")
        cnt = len(found) if isinstance(found, list) else 0
        print(f"saved {p} ({cnt} items)", flush=True)
        self.send_response(200)
        self._cors()
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"saved": str(p), "items": cnt}).encode())

    def log_message(self, *a):
        pass


class Server(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"  # Windows would let a second server share the port and lose captures between the two


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--port", type=int, default=8765)
    a = ap.parse_args()
    H.out = Path(a.out)
    H.out.mkdir(parents=True, exist_ok=True)
    try:
        server = Server(("127.0.0.1", a.port), H)
    except OSError:
        raise ValueError(f"port {a.port} is taken, probably by a capture server that is still running: stop it, or use --port") from None
    print(f"capture server on http://127.0.0.1:{a.port} -> {H.out.resolve()}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    cli(main)
