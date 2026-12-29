"""test_gemini_review.py - the reviewer moves on to the next model when one is overloaded or used up, and says so.
A pretend Gemini on this PC answers; no real call, no real key, no waiting. Windows only (PowerShell)."""
import http.server
import json
import os
import subprocess
import sys
import tempfile
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPT = os.path.join(ROOT, "PROJECTS", "gemini-review.ps1")
sys.path.insert(0, os.path.join(ROOT, "gpu"))
try:
    import kin_tmp; kin_tmp.use(in_repo=True)  # noqa: E402
except ImportError:
    pass

A, B, C = "gemini-4-hydrogen", "gemini-3.8-flash", "gemini-helium"   # the script's own order
failures = []
plan, asked = {}, []   # model -> list of what it does on each call (the last one repeats)


def limit(kind, delay):
    return 429, {"error": {"code": 429, "message": "quota", "details": [
        {"violations": [{"quotaId": "GenerateRequests%sPerProjectPerModel-FreeTier" % kind}]}, {"retryDelay": "%ds" % delay}]}}


class Pretend(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        model = self.path.split("/models/")[1].split(":")[0]
        n = asked.count(model)
        asked.append(model)
        todo = plan.get(model, ["ok"])
        what = todo[min(n, len(todo) - 1)]
        if what == "hangup":
            self.close_connection = True
            return
        code, body = {"ok": (200, {"modelVersion": model, "usageMetadata": {}, "candidates": [
            {"finishReason": "STOP", "content": {"parts": [{"text": "REVIEW BY " + model}]}}]}),
            "busy": (503, {"error": {"code": 503}}), "gone": (404, {"error": {"code": 404}}),
            "bad": (400, {"error": {"code": 400}}), "day": limit("PerDay", 30), "minute": limit("PerMinute", 37),
            "long": limit("PerMinute", 9999999999)}[what]
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


def check(name, ok, detail=""):
    print(("OK: " if ok else "FAIL: ") + name + ("" if ok else " " + repr(detail)))
    if not ok:
        failures.append(name)


def review(port, extra="", **does):
    """One run of the script against the pretend server -> (exit code, calls in order, waits, saved text, output)."""
    plan.clear()
    plan.update({dict(a=A, b=B, c=C)[k]: v for k, v in does.items()})
    asked.clear()
    with tempfile.TemporaryDirectory() as out:
        shell = """
$ErrorActionPreference = 'Stop'
function global:Invoke-RestMethod { param($Method, $Uri, $Headers, $Body, $ContentType, $TimeoutSec)
  $PSBoundParameters.Uri = $Uri -replace '^https://[^/]+', 'http://127.0.0.1:%d'
  Microsoft.PowerShell.Utility\\Invoke-RestMethod @PSBoundParameters }
function global:Start-Sleep { param($Seconds) Write-Host "WAITED $Seconds" }
& '%s' -Range HEAD -OutDir '%s' %s
""" % (port, SCRIPT, out, extra)
        env = dict(os.environ, GEMINI_API_KEY="pretend", GEMINI_REVIEW_MODEL="")
        r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", shell],
                           capture_output=True, text=True, env=env, cwd=ROOT, timeout=120)
        files = os.listdir(out)
        text = open(os.path.join(out, files[0]), encoding="utf-8").read() if files else ""
    waits = [int(x.split()[1]) for x in r.stdout.splitlines() if x.startswith("WAITED")]
    return r.returncode, list(asked), waits, text, r.stdout + r.stderr


def main():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Pretend)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_address[1]

    code, calls, waits, text, log = review(port)
    check("a healthy first model answers alone", (code, calls, waits) == (0, [A], []), log)
    check("its review has no line about others", "Model: " + A in text and "Did not answer" not in text, text)

    code, calls, waits, text, log = review(port, a=["busy", "ok"])
    check("one busy moment: the same model again", (code, calls, waits) == (0, [A, A], [15]), log)

    code, calls, waits, text, log = review(port, a=["busy"])
    check("overloaded: three spaced tries, then the next", (code, calls, waits) == (0, [A] * 3 + [B], [15, 45]), log)
    check("the review names who answered and who did not",
          "- Model: " + B in text and "- Did not answer: %s (HTTP 503, tries: 3)" % A in text and "REVIEW BY " + B in text, text)

    code, calls, waits, text, log = review(port, a=["day"], b=["day"])
    check("used up for the day: on at once, twice", (code, calls, waits) == (0, [A, B, C], []), log)
    check("and it says so", A + " (used up for today, tries: 1); " + B + " (used up" in text, text)

    code, calls, waits, text, log = review(port, a=["minute", "ok"])
    check("the minute limit: waits as long as Gemini asks", (code, calls, waits) == (0, [A, A], [38]), log)

    code, calls, waits, text, log = review(port, a=["minute"], b=["long", "day"])
    check("the minute limit again and again: the next; never over 90 s", (code, calls, waits) == (0, [A] * 3 + [B] * 2 + [C], [38, 45, 90]), log)

    code, calls, waits, text, log = review(port, a=["gone"], b=["hangup"])
    check("a removed model and a dropped line: one try each", (code, calls, waits) == (0, [A, B, C], []), (calls, log))

    code, calls, waits, text, log = review(port, a=["bad"])
    check("a faulty request stops: no other model is asked", code != 0 and calls == [A] and not text, log)

    code, calls, waits, text, log = review(port, a=["day"], b=["day"], c=["day"])
    check("nobody left: an error that lists all three", code != 0 and not text and calls == [A, B, C]
          and all(m + " (used up" in " ".join(log.split("No Gemini model answered:")[1].split()) for m in (A, B, C)), log)

    code, calls, waits, text, log = review(port, extra="-Fallback @()", a=["day"])
    check("-Fallback @() asks only the one model", code != 0 and calls == [A], log)

    code, calls, waits, text, log = review(port, extra="-Model " + B, b=["day"])
    check("a chosen model goes first and is not asked twice", (code, calls) == (0, [B, C]), log)

    server.shutdown()
    print("ALL OK" if not failures else "FAILED: %d" % len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
