# test_spinup_stock.py -- consult 22 Q3b: stock-gated spin-up adds + add_guild energy check.
# Run from proofwork/f5d/:  python -B test_spinup_stock.py   -> last line: SPINUP STOCK OK
# Small world: bd.world_params("B", False, 400000) (N 128, n0 1000), replaced with N 32, n0 4000, seed 3.
# Capacity 400000, not 60000: the sun-limited equilibrium population (~180k) would fill 60000 and
# leave add_guild no free slots.
import contextlib
import dataclasses
import io
import os
import sys
import tempfile
import kin_tmp; kin_tmp.use()

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import globe_gpu as gg
import bp_detect as bd
import bp_ladder as bl
import savegame


def fail(msg):
    print("FAIL " + msg)
    sys.exit(1)


p = dataclasses.replace(bd.world_params("B", False, 400000),
                        mut_sigma=0.0, seed=3, N=32, n0=4000)


# ---------------------------------------------------------------- a. ENERGY
w = gg.GpuGlobe(dataclasses.replace(p))
bd.set_founders(w, [0, 2])
for _ in range(300):
    w.step()
before = w.total()
k = bd.add_guild(w, 1, 0.02, np.random.default_rng(42))
if w.total() - before != k * w.p.e_init_q:
    fail("a add_guild rose by %d, want %d" % (w.total() - before, k * w.p.e_init_q))
print("OK a add_guild rose by exactly k * e_init_q (%d * %d)" % (k, w.p.e_init_q))

orig_total = w.total
calls = [0]


def fake_total():
    calls[0] += 1
    if calls[0] == 1:
        return orig_total()
    return orig_total() + 1


w.total = fake_total
try:
    bd.add_guild(w, 3, 0.02, np.random.default_rng(43))
    fail("a monkeypatched w.total did not raise AssertionError")
except AssertionError:
    print("OK a monkeypatched w.total raises AssertionError")
finally:
    del w.total
del w


# ---------------------------------------------------------------- b. STOP
tmpdir = tempfile.mkdtemp(prefix="spinup_stock_")
w = gg.GpuGlobe(dataclasses.replace(p))
bd.set_founders(w, [0, 2])
savepath = os.path.join(tmpdir, "snap.npz")
savegame.save(w, savepath)
s1 = bl.track(w, "stoptest", 1, tmpdir, stop=lambda r: True)
if len(s1["rows"]) != 2 or s1["rows"][1]["t"] != bd.EVERY:
    fail("b stop run has %d rows, want 2 ending at t %d" % (len(s1["rows"]), bd.EVERY))
with open(os.path.join(tmpdir, "stoptest.csv")) as fh:
    lines = fh.read().splitlines()
if len(lines) != 3:
    fail("b stoptest.csv has %d lines, want 3 (header + 2 data rows)" % len(lines))
del w
w2 = savegame.load(savepath)[0]
s2 = bl.track(w2, "stoptest2", bd.EVERY / bd.DAY, tmpdir)
if len(s2["rows"]) != 2:
    fail("b stop=None run has %d rows, want 2" % len(s2["rows"]))
for r1, r2 in zip(s1["rows"], s2["rows"]):
    for key in ("t", "n_alive", "stock1", "stock3"):
        if r1[key] != r2[key]:
            fail("b row %s differs: stop %r vs stop=None %r" % (key, r1[key], r2[key]))
del w2
print("OK b stop and stop=None give the same 2 rows")


# ---------------------------------------------------------------- c. SPINUP
outdir = tempfile.mkdtemp(prefix="spinup_stock_")
orig_wp = bd.world_params
bd.world_params = lambda *a, **k: dataclasses.replace(p)
try:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        w, s = bl.seeded_spinup(outdir, 400000, add_stock=1, wait_days=1,
                                spin_days=bd.EVERY * 2 / bd.DAY)
finally:
    bd.world_params = orig_wp
adds = [ln for ln in buf.getvalue().splitlines() if ln.startswith("ADD ")]
if len(adds) != 2:
    fail("c expected 2 ADD lines, got %d: %s" % (len(adds), adds))
if int(adds[0].split()[4]) != bd.EVERY:
    fail("c first ADD at t %s, want %d" % (adds[0].split()[4], bd.EVERY))
if int(adds[1].split()[4]) != 2 * bd.EVERY:
    fail("c second ADD at t %s, want %d" % (adds[1].split()[4], 2 * bd.EVERY))
if "(threshold 1)" not in adds[0] or "(threshold 1)" not in adds[1]:
    fail("c ADD lines do not carry (threshold 1): %s" % (adds,))
del w
path = os.path.join(outdir, "spinup.csv")
if not os.path.exists(path):
    fail("c spinup.csv missing")
with open(path) as fh:
    lines = fh.read().splitlines()
if len(lines) != 4:
    fail("c spinup.csv has %d lines, want 4 (header + 3 data rows)" % len(lines))
print("OK c spinup adds at t %d and %d, spinup.csv has 3 data rows" % (bd.EVERY, 2 * bd.EVERY))

print("SPINUP STOCK OK")
