# test_genes.py -- the ten genes and the second ancestor label (PROJECTS/bonding/spec-GENES.md G1-G7). Written from the rules,
# not from the code. Prints GENES OK only if every part passes.
import json
import os
import sys
import tempfile
import kin_tmp; kin_tmp.use()

import numpy as np

import field_cpu as fc
import globe_cpu as gc
import globe_gpu
import make_ref_genes as ref
import savegame
import tr1_world

SEED, MS16, TEST16 = 77, 3277, 6554
U = np.uint32
BAD = []


def check(ok, name):
    print("OK  " if ok else "FAIL", name, flush=True)
    if not ok:
        BAD.append(name)


def pcg(v):
    v = np.asarray(v, U)
    s = v * U(747796405) + U(2891336453)
    x = ((s >> ((s >> U(28)) + U(4))) ^ s) * U(277803737)
    return (x >> U(22)) ^ x


def h3(slot, key, stream):
    return pcg(np.asarray(slot, U) ^ pcg(U(key) ^ U(stream)))


def gauss(slot, key, stream):
    a, b = (h3(slot, key, stream + k).astype(np.int64) for k in (0, 1))
    return ((((a & 65535) + (a >> 16) + (b & 65535) + (b >> 16)) - 131070) * 1774) >> 10


def living(w):
    return np.flatnonzero(w.get_parts()[gc.ROW_ALIVE] == 1)


def same(a, b):
    return a.dtype == b.dtype and np.array_equal(a, b)


np.seterr(over="ignore")
with open("ref_genes.json") as fh:
    want = json.load(fh)

# 1. genes off, 2. genes on with the test gene off: the world made by the code before the genes, byte for byte
w = ref.world()
steps, dig = ref.drive(w)
check(steps == want["steps"] and dig == want["digest"], "1 genes off = the old code, 120 steps")
off_path = os.path.join(tempfile.gettempdir(), "genes_off.npz")
savegame.save(w, off_path)
with np.load(off_path) as z:
    check(not set(z.files) & set(("bgen", "bline", "bseed", "bdial")), "1 a save without genes has no gene keys")
w = ref.world()
w.set_bgenes(SEED)
cap = w.p.capacity
key = fc.step_key(SEED, 0)
first = np.stack([h3(np.arange(cap), key, 6100 + g) & U(65535) for g in range(10)], axis=1)
alive = living(w)
check(same(w.bgenes()[alive], first[alive]), "2 start values come from the gene seed alone")
check(np.array_equal(w.line(), np.arange(cap)), "2 every label starts as its own slot")
steps, dig = ref.drive(w)
check(steps == want["steps"] and dig == want["digest"], "2 genes on, test gene off = the old code, 120 steps")

# 3. births: genes and labels against a recomputation from the parent, over 60 more steps
w.reset_line()
G, L, fam = w.bgenes().copy(), w.line().copy(), w.family()
born, good_g, good_l, hit = 0, True, True, 0
for _ in range(60):
    k = fc.step_key(w.p.seed, w.t)
    n = w.step()["births"]
    if n:
        raw = np.frombuffer(w.device.queue.read_buffer(w.bbufs[2], 0, 8 * n), U).reshape(n, 2).astype(np.int64)
        ch, pa = raw[:, 0], raw[:, 1]
        kids = np.stack([np.clip(G[pa, g].astype(np.int64) + ((gauss(pa, k, 6000 + 2 * g) * MS16) >> 16), 0, 65536)
                         for g in range(10)], axis=1).astype(U)
        hit += int(((kids == 0) | (kids == 65536)).sum())
        G[ch], L[ch] = kids, L[pa]
        born += n
a = living(w)
check(born > 50 and same(w.bgenes()[a], G[a]), "3 genes of %d children, %d values at the edge" % (born, hit))
check(same(w.line()[a], L[a]) and not np.array_equal(L[a], a), "3 labels of the children")
steps_g = [np.corrcoef(first[alive, 0].astype(float), first[alive, g].astype(float))[0, 1] for g in range(1, 10)]
check(max(abs(x) for x in steps_g) < 0.1, "3 start genes are not copies of each other")

# 4. save, load and go on = never stopping
path = os.path.join(tempfile.gettempdir(), "genes_on.npz")
savegame.save(w, path)
with np.load(path) as z:
    n = a.size
    check(z["bgen"].shape == (n, 10) and z["bgen"].dtype == U and z["bline"].shape == (n,) and int(z["bseed"]) == SEED
          and z["bdial"].tolist() == [MS16, 0], "4 the four save keys")
    part = dict((k, z[k]) for k in z.files if k != "bline")
bad_path = path + ".bad.npz"
np.savez(bad_path, **part)
try:
    savegame.load(bad_path)
    check(False, "4 a save with one gene key missing is refused")
except ValueError:
    check(True, "4 a save with one gene key missing is refused")
v = savegame.load(path)[0]
for _ in range(60):
    w.step()
    v.step()
sw, sv, a = tr1_world.snapshot(w), tr1_world.snapshot(v), living(w)
check(all(np.array_equal(sw[k][a] if k == "fam" else sw[k], sv[k][a] if k == "fam" else sv[k]) for k in sw), "4 the world goes on the same")
check(same(w.bgenes()[a], v.bgenes()[a]) and same(w.line()[a], v.line()[a]) and v.bgene_seed == SEED, "4 genes and labels go on the same")
P = v.get_parts()
P[:, ::7] = 0   # gaps between the living, so a row of the save is not simply its slot number
G, L = v.bgenes(), v.line()
v.set_parts(P)
v.set_bgenes(SEED, G, L)
savegame.save(v, path + ".gaps.npz")
u, a = savegame.load(path + ".gaps.npz")[0], living(v)
check(0 < a.size < cap * 6 // 7 + 1 and same(u.bgenes()[a], G[a]) and same(u.line()[a], L[a]), "4 a world with empty slots keeps every creature's own genes")
del u
v = savegame.load(off_path)[0]
check(v.bgene_seed is None, "4 a save without genes loads without genes")

# 5. the test gene: one step on and one step off differ only in energy, by the cut of G5
savegame.save(w, path)
on, off = savegame.load(path)[0], savegame.load(path)[0]
on.set_test_gene(TEST16)
g0 = on.bgenes()[:, 0].astype(np.uint64)
r1, r0 = on.step(), off.step()
P, Q = on.get_parts(), off.get_parts()
kids = np.zeros(cap, bool)
par = np.zeros(cap, bool)
for x, r in ((on, r1), (off, r0)):
    if not r["births"]:
        continue
    raw = np.frombuffer(x.device.queue.read_buffer(x.bbufs[2], 0, 8 * r["births"]), U).reshape(-1, 2).astype(np.int64)
    kids[raw[:, 0]] = True
    par[raw[:, 1]] = True
m = (P[gc.ROW_ALIVE] == 1) & (Q[gc.ROW_ALIVE] == 1) & ~kids & ~par
p = on.p
v2 = P[gc.ROW_VU].view(np.int32).astype(np.int64) ** 2 + P[gc.ROW_VV].view(np.int32).astype(np.int64) ** 2
cost = np.uint64(p.cb_q) + ((v2.astype(np.uint64) * np.uint64(p.cm16)) >> np.uint64(28))
cut = (cost * ((g0 * np.uint64(TEST16)) >> np.uint64(16))) >> np.uint64(16)
gain = P[gc.ROW_E].astype(np.int64) - Q[gc.ROW_E].astype(np.int64)
rows = [i for i in range(P.shape[0]) if i != gc.ROW_E]
check(m.sum() > 500 and int(cut[m].max()) > 0 and np.array_equal(gain[m], cut[m].astype(np.int64)),
      "5 %d creatures keep exactly the cut (up to %d quanta)" % (m.sum(), cut[m].max()))
check(np.array_equal(P[rows][:, m], Q[rows][:, m]), "5 nothing but energy changes in that step")
check(r1["metabolism_out"] < r0["metabolism_out"], "5 less is paid")
clean = all(r["error"] == 0 and not r["overflow"] for r in [r1] + [on.step() for _ in range(200)])
check(clean, "5 the energy books are exact for 200 more steps")

# 6. wrong calls are refused, and a new world starts without genes
for name, f in (("a test gene without genes", lambda: ref.world().set_test_gene(TEST16)),
                ("a test gene above 100 %", lambda: on.set_test_gene(65537))):
    try:
        f()
        check(False, "6 refused: " + name)
    except ValueError:
        check(True, "6 refused: " + name)
on.reset()
check(on.bgene_seed is None, "6 reset switches the genes off")
print("GENES OK" if not BAD else "GENES FAILED %s" % BAD)
sys.exit(1 if BAD else 0)
