#!/usr/bin/env python3
"""STATUS 12/14 1:08 AM: BLOCKED IN PRACTICE (proof 31/31 + planted bugs 9/9 pass, but the browser stops every council
page from reaching it: ChatGPT CSP blocks connect-src AND frame-src to 127.0.0.1; DeepSeek/Gemini/claude.ai requests
never arrive = Chromium local-network protection; the built-in pane opens popups IN PLACE of the tab). Kept for a
future route (a browser setting that allows local network access). Do not start it for council work until then.

Kinmere council relay (Owner OK 12/14 ~12:55 AM): a localhost-only bridge between the council browser tabs and
reviews/council/, so answers move tab <-> file without passing through Claude's context or the Owner's clipboard.

  python -B tools/council_relay.py                 # serve on 127.0.0.1:8765 until stopped
  python -B tools/council_relay.py --port 8770

SAFETY (every rule is checked in tools/test_council_relay.py):
  - binds 127.0.0.1 only (never the network);
  - only requests whose Origin is one of the four council sites are served (chatgpt.com, chat.deepseek.com,
    gemini.google.com, claude.ai); anything else = 403;
  - every request needs header X-Relay-Token = the random token written at start to the token file (%TEMP%, NOT the
    repo); a custom header also forces the browser's permission check (preflight) before any POST;
  - paths are relative to reviews/council/, must end in .md, may not contain '..', and must resolve inside the folder;
  - PUT never overwrites (409 if the file exists) and is capped at 512 KB;
  - no delete, no listing outside the folder, no other file types.

Council sites block connections to localhost in their page security policy, so a tab talks to the relay through
the BRIDGE: the tab opens  http://127.0.0.1:PORT/bridge#TOKEN  as a popup and sends it postMessage({op, path, text, id});
the bridge accepts messages ONLY from the four council origins and answers with postMessage. (tools/council_js/.)

Endpoints (all answer JSON except GET /get and GET /bridge):
  GET  /bridge              -> the static bridge page (no token needed; it holds no secret)
  GET  /ping                -> {"ok": true, "files": [council .md paths]}
  GET  /get?path=REL        -> the file's text (UTF-8)
  POST /put?path=REL        -> body = UTF-8 text; creates the file -> {"ok": true, "path": REL, "bytes": n}

Notification: a new file in reviews/council/ is the event; watch it with
  python -B tools/watch_file.py "reviews/council/**/*.md" --new-only
"""
import argparse
import json
import os
import secrets
import sys
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ALLOWED_ORIGINS = {
    "https://chatgpt.com",
    "https://chat.deepseek.com",
    "https://gemini.google.com",
    "https://claude.ai",
}
MAX_BYTES = 512 * 1024
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_ROOT = os.path.join(REPO, "reviews", "council")
TOKEN_FILE = os.path.join(tempfile.gettempdir(), "kinmere-council-relay.token")


def safe_path(root, rel):
    """Return the absolute path for rel inside root, or None if rel is not allowed."""
    if not rel or not rel.endswith(".md") or ".." in rel.replace("\\", "/").split("/"):
        return None
    if os.path.isabs(rel) or rel.startswith(("/", "\\")) or ":" in rel:
        return None
    full = os.path.realpath(os.path.join(root, rel))
    inside = os.path.join(os.path.realpath(root), "")  # ends in a separator, so a sibling "council-x" is not inside
    if not full.startswith(inside):
        return None
    return full


BRIDGE_HTML = """<!doctype html><meta charset="utf-8"><title>Kinmere council relay bridge</title>
<body style="font:13px sans-serif;background:#111;color:#ccc">Kinmere council relay bridge: keep this window open.
<pre id="log"></pre><script>
const ALLOWED = %s;
const tok = location.hash.slice(1);
const log = s => { document.getElementById('log').textContent += s + '\n'; };
addEventListener('message', async e => {
  if (!ALLOWED.includes(e.origin)) { log('refused message from ' + e.origin); return; }
  const m = e.data || {}; let res;
  try {
    const h = {'X-Relay-Token': tok};
    if (m.op === 'put') {
      const r = await fetch('/put?path=' + encodeURIComponent(m.path),
        {method: 'POST', headers: Object.assign({'Content-Type': 'text/plain; charset=utf-8'}, h), body: m.text});
      res = Object.assign({status: r.status}, await r.json());
    } else if (m.op === 'get') {
      const r = await fetch('/get?path=' + encodeURIComponent(m.path), {headers: h});
      res = {status: r.status, text: await r.text()};
    } else {
      const r = await fetch('/ping', {headers: h});
      res = Object.assign({status: r.status}, await r.json());
    }
  } catch (err) { res = {ok: false, error: String(err)}; }
  log((m.op || 'ping') + ' ' + (m.path || '') + ' -> ' + res.status);
  e.source.postMessage(Object.assign({relay: 'reply', id: m.id}, res), e.origin);
});
if (window.opener) window.opener.postMessage({relay: 'ready'}, '*');
</script>""" % json.dumps(sorted(ALLOWED_ORIGINS))


def make_handler(root, token):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):  # one short line per request on stderr
            sys.stderr.write("RELAY %s %s\n" % (self.command, self.path.split("?")[0]))

        def _allowed_origin(self):
            """Our own copy of the request's Origin if it is allowed, else None (header text is never echoed back)."""
            o = self.headers.get("Origin", "")
            own = "http://127.0.0.1:%d" % self.server.server_address[1]  # the relay's own bridge page (POST)
            return next((a for a in (*ALLOWED_ORIGINS, own) if a == o), None)

        def _origin_ok(self):
            if self._allowed_origin():
                return True
            o = self.headers.get("Origin", "")
            # the bridge page's own GETs carry no Origin; Sec-Fetch-Site cannot be set by page scripts
            return o == "" and self.headers.get("Sec-Fetch-Site", "") == "same-origin"

        def _cors(self):
            allowed = self._allowed_origin()
            if allowed:
                self.send_header("Access-Control-Allow-Origin", allowed)
                self.send_header("Vary", "Origin")

        def _send(self, code, body, ctype="application/json; charset=utf-8"):
            data = body.encode("utf-8") if isinstance(body, str) else body
            self.send_response(code)
            self._cors()
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _json(self, code, obj):
            self._send(code, json.dumps(obj))

        def _gate(self):
            if not self._origin_ok():
                self._json(403, {"ok": False, "error": "origin not allowed"})
                return False
            if not secrets.compare_digest(self.headers.get("X-Relay-Token", ""), token):
                self._json(403, {"ok": False, "error": "bad token"})
                return False
            return True

        def do_OPTIONS(self):
            if not self._origin_ok():
                self.send_response(403)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            self.send_response(204)
            self._cors()
            self.send_header("Access-Control-Allow-Methods", "GET, POST")
            self.send_header("Access-Control-Allow-Headers", "X-Relay-Token, Content-Type")
            self.send_header("Access-Control-Allow-Private-Network", "true")
            self.send_header("Access-Control-Max-Age", "600")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_GET(self):
            u = urlparse(self.path)
            if u.path == "/bridge":  # static page, no secret inside (token travels in the URL #fragment)
                data = BRIDGE_HTML.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; "
                                 "style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            if not self._gate():
                return
            if u.path == "/ping":
                files = []
                for d, _, fs in os.walk(root):
                    files += [os.path.relpath(os.path.join(d, f), root).replace("\\", "/") for f in fs if f.endswith(".md")]
                return self._json(200, {"ok": True, "files": sorted(files)})
            if u.path == "/get":
                full = safe_path(root, parse_qs(u.query).get("path", [""])[0])
                if full is None:
                    return self._json(400, {"ok": False, "error": "bad path"})
                if not os.path.isfile(full):
                    return self._json(404, {"ok": False, "error": "no such file"})
                with open(full, "rb") as f:
                    return self._send(200, f.read(), "text/markdown; charset=utf-8")
            return self._json(404, {"ok": False, "error": "unknown endpoint"})

        def do_POST(self):
            if not self._gate():
                return
            u = urlparse(self.path)
            if u.path != "/put":
                return self._json(404, {"ok": False, "error": "unknown endpoint"})
            rel = parse_qs(u.query).get("path", [""])[0]
            full = safe_path(root, rel)
            if full is None:
                return self._json(400, {"ok": False, "error": "bad path"})
            n = int(self.headers.get("Content-Length", "0") or 0)
            if n <= 0 or n > MAX_BYTES:
                return self._json(413, {"ok": False, "error": "body empty or over %d bytes" % MAX_BYTES})
            data = self.rfile.read(n)
            try:
                data.decode("utf-8")
            except UnicodeDecodeError:
                return self._json(400, {"ok": False, "error": "body is not UTF-8"})
            os.makedirs(os.path.dirname(full), exist_ok=True)
            try:
                with open(full, "xb") as f:  # 'x' = create only, never overwrite
                    f.write(data)
            except FileExistsError:
                return self._json(409, {"ok": False, "error": "file exists (relay never overwrites)"})
            return self._json(200, {"ok": True, "path": rel, "bytes": n})

    return Handler


def make_server(port, root=DEFAULT_ROOT, token=None):
    token = token or secrets.token_hex(16)
    srv = ThreadingHTTPServer(("127.0.0.1", port), make_handler(root, token))
    return srv, token


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--port", type=int, default=8765)
    a = ap.parse_args()
    os.makedirs(DEFAULT_ROOT, exist_ok=True)
    srv, token = make_server(a.port)
    with open(TOKEN_FILE, "w", encoding="utf-8") as f:
        f.write(token)
    print("COUNCIL RELAY on http://127.0.0.1:%d root %s token-file %s" % (a.port, DEFAULT_ROOT, TOKEN_FILE), flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
