#!/usr/bin/env python3
"""Proof for tools/council_relay.py: every safety rule must be able to FAIL. Prints COUNCIL RELAY OK on success."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gpu"))
import kin_tmp; kin_tmp.use(in_repo=True)
import threading
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import council_relay as cr  # noqa: E402

GOOD = "https://chatgpt.com"
fails = []


def req(port, method, path, origin=GOOD, token=None, body=None, extra=None):
    h = dict(extra or {})
    if origin:
        h["Origin"] = origin
    if token is not None:
        h["X-Relay-Token"] = token
    r = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), data=body, method=method, headers=h)
    try:
        with urllib.request.urlopen(r, timeout=5) as resp:
            return resp.status, resp.read(), dict(resp.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers)


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


def main():
    root = tempfile.mkdtemp(prefix="relaytest-")
    outside = os.path.join(os.path.dirname(root), "relay-outside-secret.md")
    with open(outside, "w", encoding="utf-8") as f:
        f.write("SECRET")
    os.makedirs(os.path.join(root, "01-x"))
    with open(os.path.join(root, "01-x", "a.md"), "w", encoding="utf-8") as f:
        f.write("hello")
    with open(os.path.join(root, "01-x", "notes.txt"), "w", encoding="utf-8") as f:
        f.write("txt")
    srv, tok = cr.make_server(0, root=root, token="t0k")
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        check("R1 bound to 127.0.0.1 only", srv.server_address[0] == "127.0.0.1")
        s, b, _ = req(port, "GET", "/ping", token=tok)
        check("R2 ping ok + lists only .md", s == 200 and b'"01-x/a.md"' in b and b"notes.txt" not in b)
        s, _, _ = req(port, "GET", "/ping", origin="https://evil.example", token=tok)
        check("R3 foreign origin refused (GET)", s == 403)
        s, _, _ = req(port, "GET", "/ping", origin=None, token=tok)
        check("R4 missing origin refused", s == 403)
        s, _, _ = req(port, "GET", "/ping", token="wrong")
        check("R5 bad token refused", s == 403)
        s, _, _ = req(port, "GET", "/ping")
        check("R6 missing token refused", s == 403)
        s, b, _ = req(port, "GET", "/get?path=01-x/a.md", token=tok)
        check("R7 get returns file text", s == 200 and b == b"hello")
        for bad in ["../relay-outside-secret.md", "01-x/../../relay-outside-secret.md", outside,
                    "01-x/notes.txt", "C:/x.md", "/etc/x.md", ""]:
            s, b, _ = req(port, "GET", "/get?path=" + bad, token=tok)
            check("R8 bad path refused: %r" % bad, s == 400 and b"SECRET" not in b)
        text = "# GPT-council \u2014 caf\u00e9 \U0001F33F\nline 2\n".encode("utf-8")
        s, b, _ = req(port, "POST", "/put?path=01-x/new.md", token=tok, body=text)
        check("R9 put creates file", s == 200 and open(os.path.join(root, "01-x", "new.md"), "rb").read() == text)
        s, _, _ = req(port, "POST", "/put?path=01-x/new.md", token=tok, body=b"overwrite")
        check("R10 put never overwrites", s == 409 and open(os.path.join(root, "01-x", "new.md"), "rb").read() == text)
        s, _, _ = req(port, "POST", "/put?path=../escape.md", token=tok, body=b"x")
        check("R11 put outside folder refused", s == 400 and not os.path.exists(os.path.join(os.path.dirname(root), "escape.md")))
        s, _, _ = req(port, "POST", "/put?path=01-x/big.md", token=tok, body=b"x" * (cr.MAX_BYTES + 1))
        check("R12 oversize refused", s == 413 and not os.path.exists(os.path.join(root, "01-x", "big.md")))
        s, _, _ = req(port, "POST", "/put?path=01-x/evil.md", origin="https://evil.example", token=tok, body=b"x")
        check("R13 foreign origin cannot write", s == 403 and not os.path.exists(os.path.join(root, "01-x", "evil.md")))
        s, _, _ = req(port, "POST", "/put?path=01-x/notok.md", token="wrong", body=b"x")
        check("R14 bad token cannot write", s == 403 and not os.path.exists(os.path.join(root, "01-x", "notok.md")))
        s, _, _ = req(port, "POST", "/put?path=01-x/bin.md", token=tok, body=b"\xff\xfe\x00bad")
        check("R15 non-UTF-8 refused", s == 400 and not os.path.exists(os.path.join(root, "01-x", "bin.md")))
        s, _, h = req(port, "OPTIONS", "/put?path=01-x/p.md")
        check("R16 preflight ok for council origin (+ private network)",
              s == 204 and h.get("Access-Control-Allow-Origin") == GOOD
              and h.get("Access-Control-Allow-Private-Network") == "true")
        s, _, h = req(port, "OPTIONS", "/put?path=01-x/p.md", origin="https://evil.example")
        check("R17 preflight refused for foreign origin", s == 403 and "Access-Control-Allow-Origin" not in h)
        s, _, h = req(port, "GET", "/ping", token=tok)
        check("R18 CORS header echoes only the allowed origin", h.get("Access-Control-Allow-Origin") == GOOD)
        s, b, h = req(port, "GET", "/bridge", origin=None)
        m = re.search(rb"const ALLOWED = (\[.*?\]);", b)
        check("R21 bridge page served, holds no token, checks council origins, locked CSP",
              s == 200 and b"t0k" not in b and b"ALLOWED.includes(e.origin)" in b
              and m is not None and json.loads(m.group(1)) == sorted(cr.ALLOWED_ORIGINS)
              and "connect-src 'self'" in h.get("Content-Security-Policy", ""))
        s, _, _ = req(port, "POST", "/put?path=01-x/self.md", origin="http://127.0.0.1:%d" % port, token=tok, body=b"x")
        check("R22 bridge's own origin may write with the token", s == 200)
        s, _, _ = req(port, "POST", "/put?path=01-x/self2.md", origin="http://127.0.0.1:%d" % port, token="no", body=b"x")
        check("R23 bridge's own origin still needs the token", s == 403)
        s, _, _ = req(port, "GET", "/ping", origin="http://127.0.0.1:1", token=tok)
        check("R24 another localhost port refused", s == 403)
        s, _, h = req(port, "GET", "/ping", origin=None, token=tok, extra={"Sec-Fetch-Site": "same-origin"})
        check("R25 bridge's own GET (no Origin) served, without a CORS header",
              s == 200 and "Access-Control-Allow-Origin" not in h)
        s, _, _ = req(port, "GET", "/get?path=01-x/../01-x/a.md", token=tok)
        check("R19 '..' refused even when it stays inside", s == 400)
        outdir = root + "-sibling"  # shares the root's name as a prefix: a bare startswith(root) would let it in
        os.mkdir(outdir)
        with open(os.path.join(outdir, "secret.md"), "w", encoding="utf-8") as f:
            f.write("SECRET")
        link = os.path.join(root, "01-x", "link")
        made = subprocess.run(["cmd", "/c", "mklink", "/J", link, outdir], capture_output=True).returncode == 0 \
            if os.name == "nt" else (os.symlink(outdir, link) or True)
        check("R20a link (junction) created for the escape test", made)
        s, b, _ = req(port, "GET", "/get?path=01-x/link/secret.md", token=tok)
        check("R20 link pointing outside the folder refused", s == 400 and b"SECRET" not in b)
        if os.name == "nt":
            os.rmdir(link)  # removes the junction only, never its target
        shutil.rmtree(outdir, ignore_errors=True)
    finally:
        srv.shutdown()
        shutil.rmtree(root, ignore_errors=True)
        os.remove(outside)
    if fails:
        print("COUNCIL RELAY FAILED: %d" % len(fails))
        sys.exit(1)
    print("COUNCIL RELAY OK")


if __name__ == "__main__":
    main()
