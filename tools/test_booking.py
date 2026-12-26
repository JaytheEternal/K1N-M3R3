"""test_booking.py - one booking per batch, shared foreign-line rule, run-review wait/book/release.
Never touches the real booking file: GPU_BOOKING_FILE points at a temp file before anything is imported."""
import os, subprocess, sys, tempfile
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gpu"))
import kin_tmp; kin_tmp.use()

HERE = os.path.dirname(os.path.abspath(__file__))
T = tempfile.mkdtemp()
BF = os.path.join(T, "GPU-BOOKING.md")
os.environ["GPU_BOOKING_FILE"] = BF
sys.path.insert(0, HERE)
import book, run_batch  # noqa: E402

failures = []


def check(name, ok, detail=""):
    print(("OK: " if ok else "FAIL: ") + name + ("" if ok else " " + str(detail)))
    if not ok:
        failures.append(name)


def reset(*lines):
    with open(BF, "wb") as f:
        f.write(("\ufeff" + "\r\n".join(("# header | x",) + lines) + "\r\n").encode("utf-8"))


def raw():
    return open(BF, "rb").read()


# --- foreign-line rule ---
W = "KINMERE"
check("foreign: other window", book.is_foreign("FINETUNE | qwen | 12/15 | ~+40 min | x", W))
check("foreign: own window", not book.is_foreign("KINMERE | m | s | e | l", W))
check("foreign: comment", not book.is_foreign("# FINETUNE | x", W))
check("foreign: no separator", not book.is_foreign("just text", W))
check("foreign: IDLE since", not book.is_foreign("FINETUNE | IDLE since 11 PM | a", W))
check("foreign: idle until", not book.is_foreign("FINETUNE | Idle Until 3 AM | a", W))
check("foreign: similar prefix is foreign", book.is_foreign("KINMERE2 | m | s | e | l", W))
reset("FINETUNE | q | 1 | 2 | a", "KINMERE | m | s | e | l")
check("foreign_lines", book.foreign_lines(W) == ["FINETUNE | q | 1 | 2 | a"], book.foreign_lines(W))

# --- file format kept (BOM + CRLF) ---
book.add("X | a | b | c | d")
r = raw()
check("BOM kept", r.startswith(b"\xef\xbb\xbf"))
check("CRLF only", b"\r\n" in r and r.replace(b"\r\n", b"").count(b"\n") == 0)

# --- wait_foreign: polls, prints one line per poll, gives up ---
reset("FINETUNE | q | 1 | 2 | a")
release_after = 2
out, sleeps = [], []
clock = [0.0]
def fake_sleep(s):
    sleeps.append(s)
    clock[0] += s
    if release_after and len(sleeps) == release_after:
        reset()  # the other window releases
ok = book.wait_foreign(W, 120, 30, out=out.append, sleep=fake_sleep, now=lambda: clock[0])
check("wait: freed", ok is True)
check("wait: 2 polls", sleeps == [30, 30], sleeps)
check("wait: one line per poll", out == ["WAIT GPU booked by: FINETUNE | q | 1 | 2 | a"] * 2, out)
release_after = 0
reset("FINETUNE | q | 1 | 2 | a")
clock[0] = 0.0
sleeps.clear()
ok = book.wait_foreign(W, 1, 30, out=lambda m: None, sleep=fake_sleep, now=lambda: clock[0])
check("wait: gives up", ok is False and sleeps == [30, 30], (ok, sleeps))

# --- CLI: wait gives up with exit 3 and adds nothing; free -> exit 0 ---
env = dict(os.environ)
reset("FINETUNE | q | 1 | 2 | a")
p = subprocess.run([sys.executable, "-B", os.path.join(HERE, "book.py"), "wait", W, "--max-min", "0.01", "--poll", "0.1"],
                   capture_output=True, text=True, env=env)
check("cli wait timeout exit 3", p.returncode == 3, p.returncode)
check("cli wait prints WAIT GPU booked by", "WAIT GPU booked by: FINETUNE | q | 1 | 2 | a" in p.stdout, p.stdout)
check("cli wait adds no line", b"KINMERE" not in raw())
reset("KINMERE | other-own | s | e | l")
p = subprocess.run([sys.executable, "-B", os.path.join(HERE, "book.py"), "wait", W], capture_output=True, text=True, env=env)
check("cli wait free exit 0", p.returncode == 0, p.stdout)

# --- the run-review.ps1 sequence, through the same CLI: wait, add, (review), del; del also after failure ---
def cli(*a):
    return subprocess.run([sys.executable, "-B", os.path.join(HERE, "book.py")] + list(a),
                          capture_output=True, text=True, env=env)
reset()
st = cli("stamp").stdout.strip()
check("stamp shape", bool(__import__("re").match(r"^\d+/\d+ \d+:\d\d (AM|PM)$", st)), st)
line = "KINMERE | qwen4-128k | %s | ~+40 min | kinmere-review-x" % st
cli("add", line)
check("review line booked", line.encode() in raw())
cli("del", line)
check("review line released", b"kinmere-review-x" not in raw() and raw().startswith(b"\xef\xbb\xbf"))
ps1 = open(os.path.join(HERE, "run-review.ps1"), encoding="utf-8").read()
check("ps1 uses finally + wait + WaitMax", "finally" in ps1 and "book.py" in ps1 and "$WaitMax" in ps1 and " wait " in ps1)
check("ps1 default WaitMax 120", "[int]$WaitMax = 120" in ps1)

# --- run_batch: ONE line across a multi-step batch, released once ---
settings = dict(model="m1", window=W, review_tokens=1, review_effort="low", review_timeout=600, unload=False, check=None)
steps = [dict(kind="JOB", label="a", keys=dict(minutes="10")), dict(kind="REVIEW", prompt="p", out="o"),
         dict(kind="JOB", label="b", keys={}), dict(kind="REVIEW", prompt="p2", out="o2")]
class A:  # args
    after_keep_loaded = False
    keep_loaded_at_end = False
    runner = None

def drive(fail_at=None, raise_at=None):
    reset()
    os.environ["UNSLOTH_API_KEY"] = "x"
    seen = []
    orig_do, orig_unload, orig_stamp = run_batch.do_step, run_batch.unload_model, run_batch.batch_stamp
    def fake_do(step, settings, i, jn, njobs, args, state):
        seen.append([l for l in book.read_lines() if l.startswith(W + " |")])
        if i == 2 or i == 4:
            # the job wrapper wipes every line of our window when it books/releases (sim)
            pass
        if i == 1:
            book.delete(W + " |")  # simulate wrapper release clobbering our line after job a
        if raise_at == i:
            raise RuntimeError("boom")
        if fail_at == i:
            return "exit 1"
        return None
    run_batch.do_step = fake_do
    run_batch.unload_model = lambda m: (True, m)
    run_batch.batch_stamp = lambda: "12/15 1:00 AM"
    run_batch.GPU_POLL_S = 0
    outbuf = []
    import io, contextlib
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            code = run_batch.run(settings, steps, A)
    finally:
        run_batch.do_step, run_batch.unload_model, run_batch.batch_stamp = orig_do, orig_unload, orig_stamp
    return code, seen, buf.getvalue()

code, seen, log = drive()
check("batch ok exit", code == 0, code)
check("batch: our line present before every step", all(len(s) == 1 for s in seen), seen)
check("batch: same single line each step", len({s[0] for s in seen if s}) == 1, seen)
check("batch: line is KINMERE-batch with ~+ minutes", seen and "~+" in seen[0][0] and "KINMERE-batch" in seen[0][0], seen[:1])
check("batch: BOOK once", log.count("BOOK KINMERE |") == 1, log)
check("batch: RELEASE once + GPU released", log.count("RELEASE KINMERE |") == 1 and log.count("GPU released") == 1, log)
check("batch: file clean after", not any(l.startswith(W + " |") for l in book.read_lines()))
code, seen, log = drive(fail_at=3)
check("batch failing step: BATCH STOP exit 3", code == 3 and "BATCH STOP at step 3" in log, (code, log))
check("batch failing step: line held until then", len(seen) == 3 and all(len(s) == 1 for s in seen), seen)
check("batch failing step: released once", log.count("RELEASE KINMERE |") == 1 and not any(l.startswith(W + " |") for l in book.read_lines()))
code, seen, log = drive(raise_at=2)
check("batch exception step: stop + released", code == 3 and log.count("RELEASE KINMERE |") == 1 and not any(l.startswith(W + " |") for l in book.read_lines()), log)

# exception outside do_step (inside run_steps) still releases
reset()
orig = run_batch.run_steps
def bad(*a, **k):
    raise KeyboardInterrupt()
run_batch.run_steps = bad
run_batch.batch_stamp = lambda: "12/15 1:00 AM"
os.environ["UNSLOTH_API_KEY"] = "x"
try:
    run_batch.run(settings, steps, A)
except KeyboardInterrupt:
    pass
finally:
    run_batch.run_steps = orig
check("batch: released on KeyboardInterrupt", not any(l.startswith(W + " |") for l in book.read_lines()))

# batch waits for a foreign line before booking, and gives up without booking
reset("FINETUNE | q | 1 | 2 | a")
run_batch.GPU_WAIT_MAX_MIN = 0
run_batch.GPU_POLL_S = 0
os.environ["UNSLOTH_API_KEY"] = "x"
import io, contextlib
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    code = run_batch.run(settings, steps, A)
check("batch: foreign booking -> waits, gives up, books nothing", code == 3 and "WAIT GPU booked by: FINETUNE" in buf.getvalue()
      and not any(l.startswith(W + " |") for l in book.read_lines()), buf.getvalue())

# --- GAP 3: [review, job] - the job must be told the loaded model is the batch's own ---
st = dict(loaded=False, review_failures=0)
jobstep = dict(kind="JOB", label="j", keys=dict(brief="b", workdir="w", test="t"))
run_batch.ROOT = T
pairs = run_batch.build_job_args(jobstep, settings, 1, 1, A, loaded=False)
check("job first, nothing loaded: no -AfterKeepLoaded", ("-AfterKeepLoaded", None) not in pairs)
pairs = run_batch.build_job_args(jobstep, settings, 1, 1, A, loaded=True)
check("job after review (loaded): -AfterKeepLoaded", ("-AfterKeepLoaded", None) in pairs)
captured = []
class FakeProc:
    def __init__(self, cmd, **k):
        captured.append(cmd)
        self.stdout = iter(["JOB j DONE exit 0" + chr(10)])
    def wait(self): pass
orig_popen = run_batch.subprocess.Popen
run_batch.subprocess.Popen = FakeProc
try:
    st2 = dict(loaded=True, review_failures=0)  # a REVIEW step just set this
    r = run_batch.do_step(jobstep, settings, 2, 1, 1, A, st2)
finally:
    run_batch.subprocess.Popen = orig_popen
check("batch [review, job]: job command carries -AfterKeepLoaded", r is None and "-AfterKeepLoaded" in captured[0], (r, captured))
# dry-run plan of [review, job] shows the flag too
plan = run_batch.plan_lines(settings, [dict(kind="REVIEW", prompt="p", out="o"), jobstep], A)
check("plan [review, job]: job line has -AfterKeepLoaded", any("-AfterKeepLoaded" in l for l in plan), plan)

# the real file was never used
check("real booking file not referenced", book.booking_file() == BF)

print("BOOKING TESTS " + ("OK" if not failures else "FAILED %s" % failures))
sys.exit(1 if failures else 0)
