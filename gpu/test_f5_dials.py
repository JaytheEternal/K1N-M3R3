# test_f5_dials.py -- consult 22 Q2, the F5 attribution diagnostic dials.
# Run from proofwork/f5d/:  python -B test_f5_dials.py   -> last line: F5 DIALS OK
# World A (make_ref_scr.world_a(), imported, never run): N 32, brains 1, brain_v2 1,
# forests 1, capacity 60000, seed 5. ref_f5d0.npz = 200 steps, dials 0, pre-edit code.
import dataclasses
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import globe_cpu as gc
import globe_gpu
import make_ref_scr


def fail(msg):
    print("FAIL " + msg)
    sys.exit(1)


def same(tag, a, b):
    if a.dtype != b.dtype or not np.array_equal(a, b):
        fail("a " + tag + " differs")


def run_steps(w, steps):
    births = 0
    for t in range(steps):
        L = w.step()
        if int(L["error"]) != 0:
            fail("error %d at step %d" % (int(L["error"]), t))
        births += int(L["births"])
    return births


# ---------------------------------------------------------------- a. ZERO
REF = os.path.join(os.path.dirname(HERE), "runs", "f5d", "ref_f5d0.npz")   # made from the pre-edit code (12/19)
if not os.path.exists(REF):
    fail("a " + REF + " is missing")
with np.load(REF) as z:
    ref = dict((k, z[k]) for k in z.files)
print("OK a ref has " + str(len(ref)) + " keys")

p = make_ref_scr.world_a()
if p.brain_pull != 0 or p.brain_nogate != 0:
    fail("a world A has dials on by default")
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
                same(tag, ref[tag], np.array([-1], np.int64))
            else:
                for fk in sorted(v):
                    same("s%d_forest_%s" % (t, fk),
                         ref["s%d_forest_%s" % (t, fk)],
                         np.array([int(v[fk])], np.int64))
        else:
            same(tag, ref[tag], np.array([int(v)], np.int64))
same("parts", ref["parts"], w.get_parts())
del w
print("OK a ZERO: 200 steps, dials 0, every key + parts byte-identical")


# ---------------------------------------------- b. SET AFTER LOAD (words 33, 34)
# PParams order counted from particles_globe.wgsl: 0 g, 1 f, 2 cap, 3 gg,
# 4 n_blocks, 5 pgx, 6 n_cells, 7 cgx, 8 l, 9 ar16, 10 wf16, 11 tg16,
# 12 vd16, 13 n16, 14 vmax16, 15 cm16, 16 cb_q, 17 death_q, 18 split_q,
# 19 ms16, 20 so16, 21 brains, 22 push_q, 23 senses, 24 noise, 25 konst,
# 26 shift, 27 follow, 28 n_rows, 29 ecap_q, 30 bo_n, 31 bc_u, 32 scr,
# 33 bpull, 34 bngate, 35 pad2. So bpull is word 33 and bngate word 34.
w = globe_gpu.GpuGlobe(make_ref_scr.world_a())
w.set_brain_dials(1, 1)
if w.p.brain_pull != 1 or w.p.brain_nogate != 1:
    fail("b params not set after set_brain_dials(1, 1)")
words = np.frombuffer(w.device.queue.read_buffer(w.pparams_buf, 0, 36 * 4),
                      dtype=np.uint32).copy()
if int(words[33]) != 1 or int(words[34]) != 1:
    fail("b words 33/34 are %d/%d, want 1/1" % (int(words[33]), int(words[34])))
w.set_brain_dials(0, 0)
if w.p.brain_pull != 0 or w.p.brain_nogate != 0:
    fail("b params not cleared after set_brain_dials(0, 0)")
words = np.frombuffer(w.device.queue.read_buffer(w.pparams_buf, 0, 36 * 4),
                      dtype=np.uint32).copy()
if int(words[33]) != 0 or int(words[34]) != 0:
    fail("b words 33/34 are %d/%d, want 0/0" % (int(words[33]), int(words[34])))
del w
print("OK b set after load: words 33 and 34 switch 0 -> 1 -> 0")


# ---------------------------------------------------------------- c. RUNS
w = globe_gpu.GpuGlobe(make_ref_scr.world_a())
run_steps(w, 100)
base_parts = w.get_parts()
del w
for pull, nogate in ((1, 0), (0, 1), (1, 1)):
    w = globe_gpu.GpuGlobe(make_ref_scr.world_a())
    w.set_brain_dials(pull, nogate)
    run_steps(w, 100)
    if np.array_equal(w.get_parts(), base_parts):
        fail("c dials (%d, %d) parts equal dials-0 parts" % (pull, nogate))
    del w
    print("OK c dials (%d, %d): 100 steps, error 0, parts differ" % (pull, nogate))


# ---------------------------------------------------------------- d. NOGATE
totals = []
for nogate in (0, 1):
    w = globe_gpu.GpuGlobe(dataclasses.replace(make_ref_scr.world_a(),
                                               capacity=400000))
    w.set_brain_dials(0, nogate)
    totals.append(run_steps(w, 100))
    del w
if not totals[1] > totals[0]:
    fail("d nogate births %d not > gated births %d" % (totals[1], totals[0]))
print("OK d nogate: births %d > gated %d (capacity 400000, 100 steps)"
      % (totals[1], totals[0]))


# ---------------------------------------------------------------- e. GUARD
b0 = dataclasses.replace(make_ref_scr.world_a(), brains=0, brain_v2=0,
                         brain_table="")
try:
    dataclasses.replace(b0, brain_pull=1)
    fail("e GlobeParams(brain_pull=1) on a brains-0 world did not raise")
except (AssertionError, ValueError):
    print("OK e GlobeParams(brain_pull=1) on brains-0 raises")
w = globe_gpu.GpuGlobe(b0)
try:
    w.set_brain_dials(1, 0)
    fail("e set_brain_dials(1, 0) on a brains-0 world did not raise")
except ValueError:
    print("OK e set_brain_dials(1, 0) on brains-0 raises ValueError")
del w

print("F5 DIALS OK")
