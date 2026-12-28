"""test_run_log.py - every local-model run leaves one row in the shared run log. No model, no server, no real log."""
import csv, json, os, subprocess, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, "..", "gpu"))
import kin_tmp; kin_tmp.use()

T = tempfile.mkdtemp()
LOG = os.path.join(T, "log")
os.environ.update(REVIEW_LOG_DIR=LOG, GPU_BOOKING_FILE=os.path.join(T, "BOOK.md"), UNSLOTH_API_KEY="test-key-123")
import run_log
import studio_job

fails = []


def check(name, ok, detail=""):
    print(("OK: " if ok else "FAIL: ") + name + ("" if ok else " " + str(detail)))
    if not ok:
        fails.append(name)


def write(name, text):
    path = os.path.join(T, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    return path


def rows(name="runs.csv"):
    path = os.path.join(LOG, name)
    if not os.path.isfile(path):
        return []
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def clear():
    for name in ("runs.csv", "review-runs.csv"):
        if os.path.isfile(os.path.join(LOG, name)):
            os.remove(os.path.join(LOG, name))


# 1. the row itself: columns, quoting, line ends, awkward text, what nobody measured stays empty
run_log.add_row("a-1", "studio", "m:Q", 0, 12.9, 'has "quotes", commas\nand a line', out_tokens=5)
r = rows()
check("one row, values as given", len(r) == 1 and r[0]["label"] == "a-1" and r[0]["secs"] == "12" and r[0]["exit"] == "0"
      and r[0]["out_tokens"] == "5" and r[0]["notes"] == 'has "quotes", commas and a line', r)
check("unmeasured cells are empty", r[0]["turns"] == "" and r[0]["in_new"] == "", r)
raw = open(run_log.runs_path(), "rb").read()
check("mark, quotes and line ends as PowerShell writes them", raw.startswith(b'\xef\xbb\xbf"when_est","label"')
      and raw.count(b"\r\n") == 2 and raw.endswith(b'"\r\n'), raw)
with open(run_log.runs_path(), "wb") as f:
    f.write(raw[:-2])   # a file whose last line was not ended
run_log.add_row("a-2", "studio", "m", 1, 1)
check("an unended last line stays whole", [x["label"] for x in rows()] == ["a-1", "a-2"], rows())
write("log/runs.csv", '"when_est","label","other"\r\n"x","y","z"\r\n')
before = open(run_log.runs_path(), "rb").read()
check("other columns: refused, not raised", run_log.add_row_safe("a-3", "studio", "m", 0, 1) is False)
check("other columns: file untouched", open(run_log.runs_path(), "rb").read() == before)
try:
    run_log.add_row("a-4", "studio", "m", 0, 1, speed=3)
    check("unknown column refused", False)
except ValueError:
    check("unknown column refused", True)
clear()

# 2. several writers at once, one of them the way run-local-agent.ps1 does it
run_log.add_row("first", "studio", "m", 0, 1)
ps = write("w.ps1", """
$mtx = New-Object Threading.Mutex($false, 'Local\\run-local-agent-runs-csv')
foreach ($i in 1..20) {
  $row = [pscustomobject]@{ when_est='t'; label="ps-$i"; role='coder'; model='m'; exit=0; watcher='ok'; secs=1; turns=2; in_new=3
    in_cached=4; out_tokens=5; tool_errors=0; subtype='success'; test_cmd='python -B x.py'; notes='n' }
  try { [void]$mtx.WaitOne(30000); $row | Export-Csv -LiteralPath $env:RUNS -Append -NoTypeInformation -Encoding UTF8 } finally { $mtx.ReleaseMutex() }
}
""")
if os.name == "nt":
    other = subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps],
                             env=dict(os.environ, RUNS=run_log.runs_path()))
    until = time.time() + 30
    while len(rows()) < 2 and other.poll() is None and time.time() < until:
        time.sleep(0.05)
    gang = [threading.Thread(target=lambda k=k: [run_log.add_row("py-%d-%d" % (k, i), "studio", "m", 0, 1) for i in range(10)])
            for k in range(3)]
    for t in gang:
        t.start()
    for t in gang:
        t.join()
    other.wait(60)
    labels = [x["label"] for x in rows()]
    check("no row lost beside a PowerShell writer", len(labels) == 51 and len(set(labels)) == 51, len(labels))
clear()


# 3. the sandbox step logs itself; a stand-in answers instead of the server
def server(fail=False):
    def http(method, path, data, ctype, timeout):
        if path == "/api/settings/sandbox":
            return json.dumps(studio_job._status(True, True)).encode()
        if path == "/api/inference/status":
            return b'{"model_identifier": null}'
        if path == "/v1/chat/completions":
            if fail:
                raise ConnectionError("gone")
            return json.dumps(dict(model="served/x", choices=[dict(message=dict(content="done"))], usage=dict(
                prompt_tokens=100, completion_tokens=40, prompt_tokens_details=dict(cached_tokens=30)))).encode()
        if path.endswith("/out.txt"):
            return b"result"
        raise studio_job.FakeNotFound()
    return http


brief = write("brief.txt", "do it")
argv = ["--model", "m1", "--label", "s-1", "--prompt-file", brief, "--workdir", T, "--outputs", "out.txt"]
check("sandbox job passes", studio_job.main(argv, http=server()) == 0)
r = rows()
check("sandbox job: one row with its numbers", len(r) == 1 and (r[0]["label"], r[0]["role"], r[0]["model"], r[0]["exit"],
      r[0]["in_new"], r[0]["in_cached"], r[0]["out_tokens"], r[0]["subtype"]) ==
      ("s-1", "studio", "m1", "0", "70", "30", "40", "success") and "served=served/x" in r[0]["notes"], r)
check("sandbox job fails", studio_job.main(argv, http=server(True)) == 1)
r = rows()
check("a failed request is logged too", len(r) == 2 and r[1]["exit"] == "1" and "error=ConnectionError" in r[1]["notes"]
      and r[1]["out_tokens"] == "", r)
studio_job.main(argv[:-1] + ["a/b"], http=server())
check("refused before asking: no row", len(rows()) == 2, rows())
del os.environ["REVIEW_LOG_DIR"]
os.environ["KINMERE_WORKSPACE"] = os.path.join(T, "space")
studio_job.main(argv, http=server())
check("a stand-in without a scratch log writes nothing", not os.path.exists(os.path.join(T, "space")))
del os.environ["KINMERE_WORKSPACE"]
os.environ["REVIEW_LOG_DIR"] = LOG
clear()

# 4. the batch launcher notices a tool that forgot
write(".git", "x")
write("work/x.txt", "x")
write("t.txt", "task")
prompt = write("r-prompt.txt", "t.txt task")
write("r.txt", "SPEC OK" + "." * 250)
os.utime(os.path.join(T, "r.txt"), (os.path.getmtime(prompt) + 2,) * 2)
KEYS = "brief brief.txt\ntask t.txt\nreview r.txt\nworkdir work\n"
job = write("job.py", "import os, sys\nn = os.environ.get('CODE', '0')\nl = sys.argv[sys.argv.index('-Label') + 1]\n"
            "if os.environ.get('LOGS'):\n    sys.path.insert(0, %r)\n    import run_log\n"
            "    run_log.add_row(l, 'coder', 'm1', n, 1)\nprint('JOB ' + l + ' DONE exit ' + n)\n" % HERE)
studio = write("studio.py", "import os, sys\nsys.exit(int(os.environ.get('CODE', '0')))\n")
write("job.batch", "model m1\nwindow W\nJOB j-1\n" + KEYS + "test python -B x.py\n")
write("studio.batch", "model m1\nwindow W\nSTUDIO s-1\n" + KEYS + "outputs a.py\n")
write("gate.batch", 'model m1\nwindow W\nGATE 7 | work | python -c "print(7)"\nJOB j-1\n' + KEYS + "test python -B x.py\n")


def batch(name, **env):
    clear()
    write("BOOK.md", "# header\r\n")
    p = subprocess.run([sys.executable, "-B", os.path.join(HERE, "run_batch.py"), os.path.join(T, name), "--runner", job],
                       cwd=T, capture_output=True, text=True, env=dict(os.environ, KINMERE_STUDIO_JOB=studio, **env))
    return rows(), p.stdout + p.stderr


for name, label, role in (("job.batch", "j-1", "job"), ("studio.batch", "s-1", "studio")):
    r, out = batch(name)
    check(name + ": forgotten row written once", len(r) == 1 and r[0]["label"] == label and r[0]["role"] == role
          and r[0]["model"] == "m1" and "the tool left none" in r[0]["notes"], out)
    r, out = batch(name, CODE="1")
    check(name + ": a failed run gets one as well", len(r) == 1 and r[0]["exit"] == "stopped", out)
    r, out = batch(name, CODE="3")
    check(name + ": refused, no run, no row", r == [] and "exit 3" in out, out)
r, out = batch("job.batch", LOGS="1")
check("a tool that logs itself gets no second row", len(r) == 1 and r[0]["role"] == "coder", out)
r, out = batch("gate.batch", LOGS="1")
check("a check step is no model run", len(r) == 1 and r[0]["label"] == "j-1" and "BATCH DONE" in out, out)


# 5. the review's three points (12/28)
import run_batch
prompt_step = dict(kind="REVIEW", prompt="ask.txt", out="answer.txt")
write("ask.txt", "?")
run_batch.ROOT = T
args = type("Args", (), dict(runner=None))()
settings = dict(model="m1", review_tokens=1, review_effort="low", review_timeout=1)


def step(fake_review=None, boom=None):
    clear()
    real = run_batch.do_step
    if fake_review:
        run_batch.REVIEW_CALL = write("review.py", fake_review)
    if boom:
        def broken(*a):
            raise boom
        run_batch.do_step = broken
    state = dict(loaded=False, review_failures=0)
    try:
        run_batch.run_steps(settings, [prompt_step], args, state, 0, None)
    finally:
        run_batch.do_step = real
    return rows()


r = step("import sys\nsys.exit(1)\n")
check("a failed review without a row says it failed", len(r) == 1 and r[0]["exit"] == "stopped"
      and "review_call exit 1" in r[0]["notes"], r)
r = step(boom=OSError("disk"))
check("a step that crashed is logged", len(r) == 1 and "OSError" in r[0]["notes"], r)
del os.environ["REVIEW_LOG_DIR"]
own = run_log.__file__
shared = os.path.join(T, "space", "DSH Outputs", "local-agent")
run_log.__file__ = os.path.join(T, "space", "a", "Repo", ".worktrees", "copy", "tools", "run_log.py")
check("no shared folder: refused", run_log.add_row_safe("w-1", "studio", "m", 0, 1) is False)
os.makedirs(shared)
check("a second work copy finds the shared log", run_log.add_row_safe("w-2", "studio", "m", 0, 1)
      and os.path.isfile(os.path.join(shared, "runs.csv")))
run_log.__file__ = own

print("RUN LOG PROOF OK" if not fails else "FAILED %d" % len(fails))
sys.exit(1 if fails else 0)
