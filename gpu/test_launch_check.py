# test_launch_check.py - speed_log.py and launch_check.py with fake probes, clock and files. No GPU.
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kin_tmp  # noqa: E402

kin_tmp.use()
import launch_check as lc  # noqa: E402
import speed_log as sl  # noqa: E402

T = tempfile.mkdtemp()


def said(fn, *args, **kw):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        value = fn(*args, **kw)
    return value, buf.getvalue()


# --- Clock ---
t = [0.0]
c = sl.Clock(timer=lambda: t[0])
assert c.done(2) == dict(steps=0, ms_step=None, ms_all=None)
for d in (0.001, 0.003, 0.004, 0.004, 0.100, 0.100, 0.5):   # three days of two steps and one step over
    c.start()
    t[0] += d
    c.stop()
    t[0] += 0.001
r = c.done(2)
assert r["steps"] == 7 and abs(r["ms_step"] - 4.0) < 1e-6, r
assert abs(r["ms_all"] - (0.712 + 0.006) * 1000 / 7) < 1e-3, r
assert abs(c.done(100)["ms_step"] - 4.0) < 1e-6   # shorter than a day: median of steps

def broken():
    raise OverflowError


c = sl.Clock(broken)   # a side job that fails must not stop a world
c.day()
c.day()
assert c.days == 2

# --- code_version ---
repo = os.path.join(T, "repo")
os.makedirs(os.path.join(repo, "gpu"))


def git(*a):
    subprocess.run(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
                   + list(a), check=True, capture_output=True)


def put(path, text):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


# git refuses a folder on a drive that keeps no owners (exFAT); this test and the git it starts may read it
os.environ.update(GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="safe.directory", GIT_CONFIG_VALUE_0="*")
git("init", "-q")
assert sl.code_version(repo) == "unknown"   # no commit yet
for n in ("a.py", "test_a.py"):
    put(os.path.join(repo, "gpu", n), "1\n")
git("add", "-A")
git("commit", "-qm", "x")
v = sl.code_version(repo)
assert len(v) >= 7 and "+" not in v, v
put(os.path.join(repo, "gpu", "test_a.py"), "2\n")
assert sl.code_version(repo) == v
put(os.path.join(repo, "gpu", "a.py"), "2\n")
assert sl.code_version(repo) == v + "+changes"
assert sl.code_version(os.path.join(T, "nowhere")) == "unknown"
path_was = os.environ["PATH"]
os.environ["PATH"] = ""
if os.name != "nt":
    assert sl.code_version(repo) == "unknown"   # no git
os.environ["PATH"] = path_was

# --- verdicts ---
log = os.path.join(T, "speed", "speed.csv")


def row(ms, run="n", version="v1", **kw):
    base = dict(date=sl.now(), version=version, run=run, arm="nat", brains=1, genes=0, bonds="off", films=1,
                together=0, days=16, steps=100, ms_step=ms, ms_all=ms, card="c")
    base.update(kw)
    return base


assert sl.verdict(log, row(6.0)) == "SPEED n: 6.0 ms a step, first run with these switches"
assert sl.verdict(log, row(None)) == "SPEED n: no step was timed"
sl.log(log, row(50.0))   # older than the last five
for ms in (6.0, 6.0, 6.1, 5.9, 6.0):
    sl.log(log, row(ms))
sl.log(log, row(1.0, card="other"))
with open(log, "a", encoding="utf-8") as fh:
    fh.write("junk\n,,,,,,,,,,,nan,,c\nx,v,n,nat,1,0,off,1,0,16,100,abc,1,c\n")
assert sl.verdict(log, row(6.1)) == "SPEED n: 6.1 ms a step, as usual (6.0)"
assert sl.verdict(log, row(7.4, version="v2")) == \
    "SPEED n: SLOWER, 7.4 ms a step against 6.0 usually (+23 %); version v2, usually v1"
assert sl.verdict(log, row(4.0)).startswith("SPEED n: faster, 4.0 ms a step against 6.0 usually (-33 %)")
assert sl.verdict(log, row(6.54, bonds="free")) == \
    "SPEED n: 6.5 ms a step, first run with these switches; bonds free instead of off: +9 %"
assert sl.verdict(log, row(6.5, bonds="free", genes=4)) == "SPEED n: 6.5 ms a step, first run with these switches"
_, out = said(sl.finish, log, row(6.0))
assert "as usual" in out
_, out = said(sl.finish, T, row(6.0))   # a folder cannot be written
assert out.startswith("SPEED LOG FAILED"), out

# --- header mismatch ---
old = os.path.join(T, "old.csv")
put(old, "date,ms\n1,2\n")
(written, out) = said(sl.log, old, row(6.0))
assert written == os.path.join(T, "old.new.csv") and "other columns" in out
said(sl.log, old, row(6.0))
with open(old, encoding="utf-8") as fh:
    assert fh.read() == "date,ms\n1,2\n"
with open(written, encoding="utf-8") as fh:
    assert fh.read().count("\n") == 3
assert "as usual" in sl.verdict(old, row(6.0))

# --- real probes: a value or None, never an error ---
ram = lc.free_ram_gb()
assert ram is None or ram > 0
if os.name != "nt":
    assert lc.graphics_used_gb() is None and lc.system_drive_problems("a", "b", "c") is None
assert lc.disk_free_gb(os.path.join(T, "not", "made")) > 0

# --- server and runner ---
real_url = lc.STATUS_URL
lc.STATUS_URL = "http://127.0.0.1:9/x"
assert lc._server_model() is False   # not answering
lc.STATUS_URL = real_url
real_runner, real_model = lc._runner_running, lc._server_model
for runner, model, want in ((True, False, "a batch runner is running"), (False, "m1", "the local server has m1 loaded"),
                            (False, False, False), (None, False, None), (False, None, None)):
    lc._runner_running, lc._server_model = (lambda: runner), (lambda: model)
    assert lc.local_model() == want, (runner, model)
lc._runner_running, lc._server_model = real_runner, real_model
assert real_runner() in (True, False, None)

# --- drives ---
assert lc.drive_problems("D:\\r\\runs", "D:\\t", "D:\\r", "C:") is None
assert lc.drive_problems("C:\\o", "c:\\t", "c:\\r", "C:") is None   # everything on one drive
assert "out folder is" in lc.drive_problems("C:\\o", "D:\\t", "D:\\r", "C:")
assert "temp folder is" in lc.drive_problems("D:\\o", "c:\\t", "D:\\r", "C:\\")
assert "are" in lc.drive_problems("C:\\o", "C:\\t", "D:\\r", "C:")

# --- live markers ---
root = os.path.join(T, "root")
folder = lc.live_dir(root)
done = subprocess.Popen([sys.executable, "-c", "pass"])
done.wait()
other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
assert lc.live_runs(root) == []
os.makedirs(folder)
put(os.path.join(folder, "%d.json" % done.pid), "{}")
put(os.path.join(folder, "%d.json" % other.pid), json.dumps(dict(name="o", pid=other.pid, bonds="free")))
with lc.Live(folder, "me", None) as me:
    mine = os.path.join(folder, "%d.json" % os.getpid())
    assert os.path.exists(mine)
    assert [m["name"] for m in me.others()] == ["o"] and me.max_others == 1
    assert not os.path.exists(os.path.join(folder, "%d.json" % done.pid))
    other.kill()
    other.wait()
    assert me.others() == [] and me.poll() == 1
assert not os.path.exists(mine) and os.listdir(folder) == []

# --- check and gate ---
fake_page = types.ModuleType("study_page")
fake_page.problems_before = lambda p: [] if p == "good.md" else ["no Jay bet in " + p]
fake_run = types.ModuleType("run_check")
fake_run.unfiled = lambda r, skip=None: []
sys.modules.update(study_page=fake_page, run_check=fake_run)
os.environ.pop("KINMERE_CARD_GB", None)
fine = dict(free_ram_gb=lambda: 20.0, graphics_used_gb=lambda: 1.0, local_model=lambda: False,
            live_runs=lambda r: [], disk_free_gb=lambda p: 100.0, system_drive_problems=lambda *a: None)


def run(study="good.md", no_bets=None, bonds=None, **probes):
    for k, v in dict(fine, **probes).items():
        setattr(lc, k, v)
    return lc.check(os.path.join(root, "runs", "x"), "x", study, no_bets, bonds, root)


def refused(text, **kw):
    r, _ = run(**kw)
    assert len(r) == 1 and text in r[0], (text, r)


assert run() == ([], [])
assert run(study=None, no_bets="a smoke test") == ([], [])
refused("add --study PAGE", study=None)
refused("no Jay bet", study="bad.md")
refused("GB of memory free", free_ram_gb=lambda: 3.4)
refused("graphics memory", graphics_used_gb=lambda: 8.1)
assert run(graphics_used_gb=lambda: 8.0) == ([], [])
os.environ["KINMERE_CARD_GB"] = "24"
assert run(graphics_used_gb=lambda: 16.0) == ([], [])
refused("card of 24 GB", graphics_used_gb=lambda: 16.1)
os.environ["KINMERE_CARD_GB"] = "big"
assert "not a number" in run()[1][0]
del os.environ["KINMERE_CARD_GB"]
refused("local model", local_model=lambda: "a batch runner is running")
one, two = [dict(name="a", bonds=None)], [dict(name="a"), dict(name="b")]
assert run(live_runs=lambda r: one) == ([], [])
refused("one at a time", live_runs=lambda r: one, bonds="shut")
refused("one at a time", live_runs=lambda r: [dict(name="a", bonds="free")])
refused("2 runs", live_runs=lambda r: two)
refused("system drive", system_drive_problems=lambda *a: "out is on the system drive")
refused("out drive", disk_free_gb=lambda p: 2.9)

none = lambda *a: None  # noqa: E731
r, notes = run(free_ram_gb=none, graphics_used_gb=none, local_model=none, live_runs=none, disk_free_gb=none)
assert r == [] and len(notes) == 5 and all(n.startswith("not checked: ") for n in notes), notes


def boom(*a):
    raise RuntimeError


r, notes = run(free_ram_gb=boom, system_drive_problems=boom)
assert r == [] and len(notes) == 2, notes
fake_run.unfiled = lambda r, skip=None: ["a: no result in p.md yet"]
assert run() == ([], ["a: no result in p.md yet"])
sys.modules["run_check"] = None   # cannot be imported
assert run()[1][0].startswith("not checked: results")
sys.modules["run_check"] = fake_run

run()
_, out = said(lc.gate, root, "x", "good.md", None, None, root)
assert out.startswith("LAUNCH CHECK x: OK\n")
try:
    said(lc.gate, root, "x", None, None, None, root)
    raise AssertionError("not stopped")
except SystemExit as e:
    assert e.code == 4
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    try:
        lc.gate(root, "x", None, None, None, root)
    except SystemExit:
        pass
assert "LAUNCH CHECK x: NOT STARTED" in buf.getvalue() and "--study" in buf.getvalue()
_, out = said(lc.gate, root, "x", None, None, None, root, force="trying")
assert "forced (trying)" in out and "--study" in out

print("LAUNCH CHECK OK")
