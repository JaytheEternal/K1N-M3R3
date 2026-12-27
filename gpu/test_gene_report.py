# test_gene_report.py -- the reading of a gene (PROJECTS/bonding/spec-GENES.md "The reading") on made-up data, and the daily files.
# Written from the rules, not from the code. Prints GENE REPORT OK only if every part passes.
import gc as garbage
import os
import subprocess
import sys
import tempfile
import kin_tmp; kin_tmp.use()

import numpy as np

import gene_report as gr

BAD = []
ROOT = tempfile.mkdtemp(prefix="genes_")


def check(ok, name):
    print("OK  " if ok else "FAIL", name, flush=True)
    if not ok:
        BAD.append(name)


def slow_sums(A, B):
    """The reading written as plain loops."""
    num, den = np.zeros((5, 10)), np.zeros((5, 10))
    kids = {}
    for x in B["line"].tolist():
        kids[x] = kids.get(x, 0) + 1
    groups = {}
    for i in range(A["slot"].size):
        groups.setdefault((int(A["line"][i]), int(A["way"][i])), []).append(i)
    for (_, way), idx in groups.items():
        y = np.array([kids.get(int(A["slot"][i]), 0) for i in idx], float)
        for g in range(10):
            x = A["genes"][idx, g] / 65536.0
            num[way, g] += float(((x - x.mean()) * (y - y.mean())).sum())
            den[way, g] += float(((x - x.mean()) ** 2).sum())
    return num, den


def fake(name, seed, adv, days, n=60000, luck=0.1):
    """A made-up world: nine births a day, families with luck of their own, gene 0 worth adv per birth. Creatures compete
    within their way of life, so every way keeps its size."""
    r = np.random.default_rng(seed)
    G = r.random((n, 10)).astype(np.float32)
    way = np.sort(r.choice(5, n, p=(.10, .20, .22, .08, .40)))
    pools = [np.flatnonzero(way == q) for q in range(5)]
    fit = (luck * r.standard_normal(n)).astype(np.float32)
    slot = r.permutation(2 * n)[:n]
    line = slot.copy()
    for d in range(days + 1):
        if d:
            for _ in range(9):
                f = fit + adv * G[:, 0]
                i = np.empty(n, np.int64)
                for q in pools:
                    cum = np.cumsum(np.exp(f[q], dtype=np.float64))
                    i[q] = q[np.searchsorted(cum, r.random(q.size) * cum[-1]).clip(0, q.size - 1)]
                G = np.clip(G[i] + 0.05 * r.standard_normal((n, 10), dtype=np.float32), 0, 1)
                line = line[i]
                fit = fit[i] + 0.03 * r.standard_normal(n, dtype=np.float32)
            slot = r.permutation(2 * n)[:n]
        o = np.argsort(slot)
        np.savez(os.path.join(ROOT, "%s-genes-d%02d.npz" % (name, d)), slot=slot[o].astype(np.int32), line=line[o].astype(np.uint32),
                 genes=np.round(G[o] * 65536).astype(np.uint32), way=way[o].astype(np.uint8), low=np.zeros(n, np.uint8), day=d, t=d * 4300)
        line = slot.copy()


# 1. the sums against plain loops, with a creature without descendants and groups of one
r = np.random.default_rng(5)
A = dict(slot=np.sort(r.permutation(900)[:400]), line=r.integers(0, 60, 400), way=r.integers(0, 5, 400), genes=r.integers(0, 65537, (400, 10)))
B = dict(line=r.choice(A["slot"][:300], 700))
got, want = gr.day_sums(A, B), slow_sums(A, B)
check(all(np.allclose(a, b, rtol=1e-9, atol=1e-9) for a, b in zip(got, want)), "1 sums equal a plain loop")

# 2. the verdict words by hand: two idle genes, sd known
def hand(gap, plain, k, n=5000):
    e, q = np.zeros((5, 10)), np.zeros((5, 10))
    e[:, 1], e[:, 2], e[:, 0], q[:, 0] = -1.0, 1.0, gap, plain
    return gr.verdict([dict(effect=e, plain=q, n=np.full(5, n))] * k, 0, [1, 2])


bar4 = 3.5 * np.sqrt(2.0) * np.sqrt(1.5 / 4)
v = hand(bar4 * 1.001, 0.1, 4)[0]
check(abs(v["bar"] - bar4) < 1e-12 and abs(v["se"] - 3.5035) < 1e-9, "2 the bar is 3.5 x sd x sqrt((1 + 1/idle) / worlds)")
words = [hand(bar4 * f, p, 4)[0]["word"] for f, p in ((1.001, .1), (.999, .1), (-1.001, -.1), (1.001, -.1), (-1.001, .1))]
check(words == ["chosen", "not shown", "rejected", "not settled", "not settled"], "2 words with four worlds: %s" % words)
words = [hand(9 * f, .1 * f, 2)[0]["word"] for f in (1, -1)] + [hand(9, .1, 4, 3999)[0]["word"], hand(9, .1, 4, 4000)[0]["word"]]
check(words == ["sign for", "sign against", "no test", "chosen"], "2 words with two worlds and few creatures: %s" % words)

# 3. a planted advantage is found, both ways, and idle data gives nothing
DAYS = 8
for name, adv in (("up", .10), ("down", -.10), ("idle", 0.0)):
    for s in (0, 1):
        fake("%s%d" % (name, s), 100 * s + 7, adv, DAYS)


def read(name):
    return [gr.world_read(ROOT, "%s%d" % (name, s), 2, DAYS) for s in (0, 1)]


for name, word in (("up", "sign for"), ("down", "sign against")):
    rows = gr.verdict(read(name), 0, list(range(1, 10)))
    check(all(q["word"] == word for q in rows if q["way"] in ("sun0", "sun2", "broad"))
          and not any(q["word"] in ("no test", "sign for" if word == "sign against" else "sign against") for q in rows), "3 planted %s: %s" % (
        name, [(q["way"], round(q["se"], 1), q["word"]) for q in rows]))
idle = read("idle")
hits, tested = 0, 0
for g in range(10):   # every gene of the idle worlds takes its turn as the tested one: 50 readings
    rows = gr.verdict(idle, g, [x for x in range(10) if x != g])
    hits += sum(q["word"] != "not shown" for q in rows)
    tested += sum(q["word"] != "no test" for q in rows)
check(hits <= 1 and tested == 50, "3 idle data: %d of %d readings are more than luck" % (hits, tested))
slow = [slow_sums(gr.load_day(ROOT, "up0", d - 1), gr.load_day(ROOT, "up0", d)) for d in (2, 3)]
e = sum(x[0] for x in slow) / sum(x[1] for x in slow)
check(np.allclose(gr.world_read(ROOT, "up0", 2, 3)["effect"], e), "3 days 2 and 3 of a world equal the plain loop")

# 4. the command line
out = subprocess.run([sys.executable, "-B", "gene_report.py", os.path.join(ROOT, "up0"), os.path.join(ROOT, "up1"), "--gene", "0", "--idle", "1-9",
                      "--last", str(DAYS), "--csv", os.path.join(ROOT, "t.csv")], capture_output=True, text=True)
check(out.returncode == 0 and "sign for" in out.stdout and os.path.exists(os.path.join(ROOT, "t.csv")), "4 command line " + out.stderr[-300:])

for bad in (["--idle", "1"], ["--gene", "10"], ["--idle", "0-9"]):
    out = subprocess.run([sys.executable, "-B", "gene_report.py", os.path.join(ROOT, "up0")] + bad, capture_output=True, text=True)
    check(out.returncode == 2, "4 refused: " + " ".join(bad))
out = subprocess.run([sys.executable, "-B", "bp_terrain.py", "--start", "x.npz", "--arm", "nat", "--days", "1", "--genes", "-1", "--out", ROOT, "--name", "x"], capture_output=True, text=True)
check(out.returncode == 2 and "--genes must be" in out.stderr, "4 refused: a gene seed below 0")

# 5. a real run writes the files: labels lead to the day before, and the world is the one without genes
import bp_detect as bd
import bp_terrain
import globe_cpu as gc
import globe_gpu
import savegame
import tr1_world
bd.DAY = 2 * bd.EVERY
start = os.path.join(ROOT, "start.npz")
w = globe_gpu.GpuGlobe(tr1_world.params())
for _ in range(20):
    w.step()
savegame.save(w, start)
del w
garbage.collect()
bp_terrain.run(start, "nat", 2, ROOT, "plain", films=False)
check(not [f for f in os.listdir(ROOT) if f.startswith("plain-genes")], "5 no gene files without genes")
bp_terrain.run(start, "nat", 2, ROOT, "g", films=False, genes=5)
bp_terrain.extend(ROOT, "g", 1, films=False)
D = [gr.load_day(ROOT, "g", d) for d in range(3)] + [gr.load_day(ROOT, "g", 3)]
check([int(x["day"]) for x in D] == [0, 1, 2, 3] and np.array_equal(D[0]["line"], D[0]["slot"]), "5 one file a day, also after going on")
check(all(np.isin(b["line"], a["slot"]).all() and not np.array_equal(b["line"], b["slot"]) for a, b in zip(D, D[1:])),
      "5 every label is a creature of the evening before")
with np.load(os.path.join(ROOT, "plain-world.npz")) as a, np.load(os.path.join(ROOT, "g-world.npz")) as b:
    check(set(b.files) - set(a.files) == set(("bgen", "bline", "bseed", "bdial")) and all(np.array_equal(a[k], b[k]) for k in a.files),
          "5 the saved world is the one without genes")
    check(np.array_equal(b["bline"], np.flatnonzero(b["parts"][gc.ROW_ALIVE] == 1)), "5 the labels start again after every day end")
print("GENE REPORT OK" if not BAD else "GENE REPORT FAILED %s" % BAD)
sys.exit(1 if BAD else 0)
