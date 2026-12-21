# test_bv2_scramble.py -- spec BV2 v2 block V6 [R8], job (f): the control arm's SCRAMBLED SENSES.
# Run from proofwork/bv2w:  python -B test_bv2_scramble.py   -> last line: BV2 SCRAMBLE OK
# World A (make_ref_scr.world_a(), run ONCE already): N 32, brains 1, brain_v2 1, forests 1, the bv2 sense
# table, capacity 60000, seed 5, ref_scr0.npz = 200 steps with brain_scramble 0.
import dataclasses
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import brain
import globe_cpu as gc
import globe_gpu
import make_ref_scr

SCR_SALT = 0x53435200   # spec BV2 v2 V6 donor salt (globe_gpu.py and particles_globe.wgsl)
ROWS = [1, 2] + list(range(4, 20))   # the INFORMATIVE rows (0 noise, 3 const and 20..63 are not)
REST = [r for r in range(64) if r not in set(ROWS)]


def fail(msg):
    print("FAIL " + msg)
    sys.exit(1)


def same(tag, a, b):
    """Byte-identical arrays of the same dtype (used by the ZERO check)."""
    if a.dtype != b.dtype or not np.array_equal(a, b):
        fail("a " + tag + " differs: " + str(a.reshape(-1)[:4].tolist()) + " vs " + str(b.reshape(-1)[:4].tolist()))


# ---------------------------------------------------------------- a. ZERO: brain_scramble 0 IS TODAY
REF = make_ref_scr.REF
if not os.path.exists(REF):
    fail("a " + REF + " is missing (run make_ref_scr.py once)")
with np.load(REF) as z:
    ref = dict((k, z[k]) for k in z.files)
print("OK a ref " + REF + " has " + str(len(ref)) + " keys")

p = make_ref_scr.world_a()
if p.brain_scramble != 0:
    fail("a world A has brain_scramble " + str(p.brain_scramble) + ", want 0")
w = globe_gpu.GpuGlobe(p)
for t in range(200):
    L = w.step()
    if int(L["error"]) != 0:
        fail("a error %d at step %d" % (int(L["error"]), t))
    for k in sorted(L):
        v = L[k]
        tag = "s%d_%s" % (t, k)
        if k == "forest":
            if v is None:
                tag = "s%d_forest" % t
                same(tag, ref[tag], np.array([-1], np.int64))
            else:
                for fk in sorted(v):
                    tag = "s%d_forest_%s" % (t, fk)
                    same(tag, ref[tag], np.array([int(v[fk])], np.int64))
        else:
            same(tag, ref[tag], np.array([int(v)], np.int64))
same("parts", ref["parts"], w.get_parts())
print("OK a ZERO: 200 steps of world A with brain_scramble 0 = ref_scr0.npz (every key + parts)")


# ------------------------------------------ b. RULE: X'[i] = the donor's rows, d = hash3(SALT, t, i) % n_alive
X = w.read_senses(False)   # the UNSCRAMBLED senses of this state
Xs = w.read_senses(True)   # ... and the SAME state read with the control arm (X' of the spec)
LIST, n = w.last_scramble_debug()
if X.shape != (p.capacity, 64) or Xs.shape != X.shape:
    fail("b X or Xs has shape " + str(X.shape) + " / " + str(Xs.shape))
if n <= 0:
    fail("b the scramble pass found no living slot")
P = w.get_parts()
cols = np.flatnonzero(P[gc.ROW_ALIVE] == 1)
if len(cols) != n:
    fail("b n_alive is " + str(n) + " but " + str(len(cols)) + " slots are living")
if not np.array_equal(LIST.astype(np.int64), cols.astype(np.int64)):
    fail("b LIST is not the living slots in ascending order")
if int(np.diff(LIST.astype(np.int64)).min(initial=1)) <= 0:
    fail("b LIST is not strictly ascending")
print("OK b LIST: the living slots, ascending (" + str(n) + " of " + str(p.capacity) + ")")

d = (brain.hash3(SCR_SALT, int(w.t), cols) % np.uint64(n)).astype(np.int64)
don = LIST[d].astype(np.int64)
rs = np.array(ROWS, dtype=np.int64)
got = Xs[cols].astype(np.int64)[:, rs]
want = X[don].astype(np.int64)[:, rs]
bad = np.flatnonzero(np.any(got != want, axis=1))
if len(bad):
    fail("b %d living slots read %r instead of the donor's rows 1,2,4..19 (first slot %d)"
         % (len(bad), cols[bad[0]], int(cols[bad[0]])))
print("OK b RULE: rows 1, 2 and 4..19 of every living slot are the donor's")

rr = np.array(REST, dtype=np.int64)
if np.any(Xs[cols].astype(np.int64)[:, rr] != X[cols].astype(np.int64)[:, rr]):
    fail("b rows 0 (noise), 3 (const) or 20..63 of a living slot are not its own")
dead = np.flatnonzero(P[gc.ROW_ALIVE] != 1)
if np.any(Xs[dead].astype(np.int64) != X[dead].astype(np.int64)):
    fail("b a dead slot changed under the scramble")
print("OK b OWN ROWS: noise, const and 20..63 stay the creature's own; dead slots unchanged")


# ------------------------------------------------- c. SPREAD: the donors are spread over the living slots
if n < 1000:
    fail("c only " + str(n) + " living slots at step 200, want >= 1000")
own = float(np.count_nonzero(d == np.arange(n, dtype=np.int64))) / float(n)
cover = float(len(np.unique(don))) / float(n)
if own >= 0.01:
    fail("c " + str(round(100 * own, 2)) + "% of the living slots read themselves as donor, want < 1%")
if cover <= 0.5:
    fail("c the donors cover only " + str(round(100 * cover, 2)) + "% of LIST, want > 50%")
print("OK c SPREAD: " + str(round(100 * own, 3)) + "% self-donors (< 1%), donors cover "
      + str(round(100 * cover, 2)) + "% of the " + str(n) + " living slots")


# -------------------------------------------------------------- d. RUNS: a brain_scramble 1 world, 100 steps
p1 = dataclasses.replace(p, brain_scramble=1)
w1 = globe_gpu.GpuGlobe(p1)
for t in range(100):
    L = w1.step()
    if int(L["error"]) != 0:
        fail("d error %d at step %d" % (int(L["error"]), t))
    if t == 0:
        lst, n1 = w1.last_scramble_debug()
        if n1 != int(p1.n0) or not np.array_equal(lst, np.arange(int(p1.n0), dtype=np.uint32)):
            fail("d step 0's list has " + str(n1) + " living slots, want " + str(int(p1.n0)) + " in order")
print("OK d RUNS: a brain_scramble 1 world steps 100 times with error 0 every step")

print("BV2 SCRAMBLE OK")
