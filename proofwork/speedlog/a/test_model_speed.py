"""test_model_speed.py - frozen test of model_speed.py against spec-MODELSPEED.md. Prints MODEL SPEED OK or FAIL lines."""

import contextlib
import io
import json
import os
import shutil
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import model_speed as ms

BAD = []
KEYS = ("start end file context kv spec slots free_mib gpu_mib host_mib left_mib samples tokens avg first last "
        "step_first_ms step_last_ms").split()


def eq(rule, got, want):
    if got != want or type(got) is not type(want):
        BAD.append("FAIL %s: got %r, want %r" % (rule, got, want))


def ev(t, event, **more):
    return json.dumps(dict(timestamp=t, level="info", event=event, **more))


def size(t, free, selected):
    return ev(t, "GGUF size: 12.7 GB, est. KV cache: 1.6 GB, context: 9, GPUs free: %s, selected: %s, --fit: off" % (
        free, selected))


def check(t, gpu, host=0):
    return ev(t, "Windows GPU commit pre-check: about %d MiB on the GPU, %d MiB private host, 5 MiB commit headroom" % (
        gpu, host))


def start(t, path, rest):
    return ev(t, "Starting llama-server: C:\\x\\llama-server.exe -m %s --port 6 %s" % (path, rest))


def stat(t, gen, calls):
    return ev(t, "engine_stats", gen_tok_s=gen, prompt_tok_s=1.0, running=1, waiting=0, decode_calls_s=calls)


def one():
    L = ["not json", "[1, 2]", json.dumps({"timestamp": "x"}), json.dumps({"timestamp": "x", "event": 7}), "",
         stat("t00", 99.0, 9.0),
         size("t01", "[(0, 500), (1, 16222)]", "[1]"), check("t02", 15007, 12),
         ev("t02b", "GGUF size: 3 GB, no card in this line"),
         start("t03", "D:\\my models\\hub\\Big-Q3-00001-of-00002.gguf",
               "--parallel 4 -c 73472 --cache-type-k q8_0 --cache-type-v f16 --spec-type ngram-mod")]
    for i in range(10):
        L.append(stat("s%d" % i, 60.0 - 4 * i, 50.0 - 4 * i))
    L += [stat("z0", 0.0, 0.0), stat("z1", None, 5.0), stat("z2", True, 5.0), ev("z3", "engine_stats"),
          ev("t20", "Unloaded GGUF model: D:\\my models"), stat("t21", 77.0, 7.0)]
    return L


def two():
    return [check("t30", 9000), start("t31", "/data/small.gguf", ""), stat("u0", 10.0, 0.0), stat("u1", 20.05, 0.0),
            size("t40", "[(0, 1000), (1, 2000), (2, 4000)]", "[0, 2]"),
            start("t41", "D:/m/None-Left-00002-of-00010.gguf", "-c 100 --parallel 1"),
            start("t51", "D:\\m\\part-00001.gguf", "-c 5"), stat("v0", 8, 4), stat("v1", 8, 0), stat("v2", 8, False)]


def test_loads():
    rows = ms.read_loads(line for line in one() + two())
    eq("S1 number of loads", len(rows), 4)
    if len(rows) != 4:
        return
    a, b, c, d = rows
    for r in rows:
        eq("S2 keys", sorted(r), sorted(KEYS))
    want = dict(start="t03", end="s9", file="Big-Q3", context=73472, kv="q8_0", spec="ngram-mod", slots=4, free_mib=16222,
                gpu_mib=15007, host_mib=12, left_mib=1215, samples=10, tokens=4200, avg=42.0, first=50.0, last=34.0,
                step_first_ms=25.0, step_last_ms=41.7)
    for k in KEYS:
        eq("first load %s" % k, a.get(k), want[k])
    want = dict(start="t31", end="u1", file="small", context=None, kv=None, spec=None, slots=None, free_mib=None,
                gpu_mib=9000, host_mib=0, left_mib=None, samples=2, tokens=300, avg=15.0, first=15.0, last=15.0,
                step_first_ms=None, step_last_ms=None)
    for k in KEYS:
        eq("second load %s" % k, b.get(k), want[k])
    want = dict(start="t41", end=None, file="None-Left", context=100, kv=None, spec=None, slots=1, free_mib=5000,
                gpu_mib=None, host_mib=None, left_mib=None, samples=0, tokens=0, avg=None, first=None, last=None,
                step_first_ms=None, step_last_ms=None)
    for k in KEYS:
        eq("third load %s" % k, c.get(k), want[k])
    eq("S2 file with a lone number", d["file"], "part-00001")
    eq("S1 free is used once", d["free_mib"], None)
    eq("S3 whole numbers count", (d["samples"], d["tokens"], d["avg"]), (3, 240, 8.0))
    eq("S3 steps leave out 0 and false", d["step_first_ms"], 250.0)
    eq("S1 nothing to read", ms.read_loads([]), [])


def test_table():
    rows = ms.read_loads(one() + two())
    text = ms.table(rows)
    lines = text.split("\n")
    eq("S4 table lines", len(lines), 5)
    eq("S4 table heading", lines[0].split(), KEYS)
    for n, line in enumerate(lines[1:]):
        cells = line.split()
        eq("S4 table cells", len(cells), len(KEYS))
        eq("S4 table values", cells, ["-" if rows[n][k] is None else str(rows[n][k]) for k in KEYS])
    if len(lines) == 5 and all(len(x.split()) == len(KEYS) for x in lines):
        for k in ("file", "samples"):          # lined up: left edges or right edges of a column agree
            i = KEYS.index(k)
            spans = []
            for x in lines:
                at, pos = [], 0
                for word in x.split():
                    pos = x.index(word, pos)
                    at.append((pos, pos + len(word)))
                    pos += len(word)
                spans.append(at[i])
            if len({s for s, e in spans}) > 1 and len({e for s, e in spans}) > 1:
                BAD.append("FAIL S4 table column %s is not lined up" % k)


def run_main(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = ms.main(list(argv))
    return code, out.getvalue().rstrip("\n").split("\n")


def test_main():
    box = os.path.join(HERE, "tmp-test")
    shutil.rmtree(box, ignore_errors=True)
    os.makedirs(os.path.join(box, "server-9-sub.log"))
    try:
        p1, p2 = os.path.join(box, "server-1.log"), os.path.join(box, "server-2.log")
        with open(p1, "wb") as f:
            f.write(("\n".join(one()[:-2]) + "\n").encode() + b"\xff\xfe bad bytes\n")
        with open(p2, "w", encoding="utf-8") as f:
            f.write("\n".join([stat("w0", 500.0, 5.0)] + two()) + "\n")
        with open(os.path.join(box, "other.log"), "w", encoding="utf-8") as f:
            f.write("\n".join(one()))
        before = sorted((n, os.path.getsize(os.path.join(box, n))) for n in os.listdir(box))
        eq("S4 files of a folder", ms.log_files(box), [p1, p2])
        eq("S4 files of a file", ms.log_files(p2), [p2])
        code, lines = run_main(box)
        eq("S4 main folder", (code, len(lines)), (0, 5))
        eq("S1 no load crosses files", lines[1].split()[KEYS.index("samples")] if len(lines) > 1 else None, "10")
        code, lines = run_main(box, "--model", "BIG-q3")
        eq("S4 --model", (code, len(lines), lines[-1].split()[2]), (0, 2, "Big-Q3"))
        code, lines = run_main(box, "--last", "2")
        eq("S4 --last", (code, [x.split()[0] for x in lines[1:]]), (0, ["t41", "t51"]))
        code, lines = run_main(p1, "--last", "7")
        eq("S4 --last larger than the list", (code, len(lines)), (0, 2))
        eq("S4 no loads", run_main(box, "--model", "nothing"), (1, ["NO LOADS"]))
        gone = os.path.join(box, "gone")
        eq("S4 no such path", run_main(gone), (2, ["NO SUCH PATH " + gone]))
        eq("only reads", sorted((n, os.path.getsize(os.path.join(box, n))) for n in os.listdir(box)), before)
    finally:
        shutil.rmtree(box, ignore_errors=True)


for t in (test_loads, test_table, test_main):
    try:
        t()
    except Exception as err:
        BAD.append("FAIL %s stopped: %s: %s" % (t.__name__, type(err).__name__, err))
print("\n".join(BAD) if BAD else "MODEL SPEED OK")
sys.exit(1 if BAD else 0)
