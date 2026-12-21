# test_bv2_senseg.py -- spec BV2 v2 block V2 + V9 + V10, job (e): the GPU sense table on the v2 rows.
# Run from gpu/:  python -B test_bv2_senseg.py   -> last line: BV2 SENSEG OK
import dataclasses
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = next((d for d in (os.path.dirname(HERE), os.path.dirname(os.path.dirname(HERE))) if os.path.isdir(os.path.join(d, "bv2size"))), os.path.dirname(HERE))
sys.path.insert(0, HERE)

import bv2_sense
import globe_cpu as gc
import globe_gpu
import savegame
import senses

CALIB = os.path.normpath(os.path.join(ROOT, "runs", "bv2-v2", "sense-v9", "calib.npz"))
SAVE = os.path.normpath(os.path.join(ROOT, "runs", "bp-d4-v14", "branch.npz"))


def fail(msg):
    print("FAIL " + msg)
    sys.exit(1)


# ------------------------------------------------ a. TABLE: bv2_table parses and equals the hand-written text
NUMS = dict(food_cs=77, food_cf=20451, crowd_cs=216, crowd_cf=11, ch2_cs=79, ch2_cf=18532,
            ch1_cs=120, ch1_cf=59236, ch3_cs=117, ch3_cf=66568, cover_med=0, cover_div=69,
            light_med=166068, light_div=53296, energy_med=1158925, energy_div=398254,
            food_here_med=20451, food_here_div=17505, crowd_med=10, crowd_div=4,
            ch1_here_med=59236, ch1_here_div=28556, ch2_here_med=18532, ch2_here_div=15356,
            ch3_here_med=66568, ch3_here_div=31367)
WANT = ("0 noise size=127; 1 rel_u food scale=77 floor=20451; 2 rel_v food scale=77 floor=20451; "
        "3 const value=64; 4 clevel trees med=0 div=69 centre=19; 5 clevel light med=166068 div=53296; "
        "6 clevel energy med=1158925 div=398254; 7 clevel food med=20451 div=17505; "
        "8 clevel crowd others=1 med=10 div=4; 9 rel_u crowd scale=216 floor=11; "
        "10 rel_v crowd scale=216 floor=11; 11 rel_u ch2 scale=79 floor=18532; 12 rel_v ch2 scale=79 floor=18532; "
        "13 rel_u ch1 scale=120 floor=59236; 14 rel_v ch1 scale=120 floor=59236; "
        "15 rel_u ch3 scale=117 floor=66568; 16 rel_v ch3 scale=117 floor=66568; "
        "17 clevel ch1 med=59236 div=28556; 18 clevel ch2 med=18532 div=15356; 19 clevel ch3 med=66568 div=31367")

z = np.load(CALIB)
cal = dict((k, int(z[k])) for k in z.files)
for k, v in NUMS.items():
    if int(cal[k]) != v:
        fail("a calib.npz " + k + " = " + str(int(cal[k])) + " want " + str(v))
text = senses.bv2_table(cal, 19)
if text != WANT:
    fail("a bv2_table text differs:\n got " + text + "\nwant " + WANT)
try:
    parsed = senses.parse(text, 4)
except ValueError as e:
    fail("a the table does not parse: " + str(e))
if len(parsed) != 20:
    fail("a the table parsed into " + str(len(parsed)) + " rows, want 20")
print("OK a TABLE: bv2_table(calib, 19) parses and equals the hand-written text")

# ------------------------------------------------ b. CPU = GPU ON THE SAVE
w1, _hist = savegame.load(SAVE)
d = dataclasses.asdict(w1.p)
d.update(brains=1, brain_v2=0, brain_H=4, brain_table=text,
         brain_senses=0, brain_noise=127, brain_const=0, sense_shift=10)
p2 = gc.GlobeParams(**d)
g2 = globe_gpu.GpuGlobe(p2)
if w1.forest is not None:   # copy the state across as savegame.load does (forest state, field, parts, t)
    cov1, soil1 = w1.forest.cover_soil()
    g2.set_forest_state(cov1, soil1, w1.forest.get_store(), w1.forest.tick_no)
g2.set_field(w1.get_field())
g2.set_parts(w1.get_parts())
g2.t = w1.t

X = g2.read_senses()
if X.shape != (p2.capacity, 64):
    fail("b X has shape " + str(X.shape))

field = g2.get_field()
parts = g2.get_parts()
cover = g2.forest.cover_soil()[0]
light = g2.light()   # read_senses does NOT refresh lt: this IS the buffer b_senses read
nbr = np.asarray(g2.geom["nbr"]).astype(np.int64)
cols = np.flatnonzero(parts[gc.ROW_ALIVE] == 1)
raw = bv2_sense.raw_rows(field, parts, cover, light, nbr, int(p2.N), cols)
cal13 = dict(food=(cal['food_cs'], cal['food_cf']),
             crowd_slope=(cal['crowd_cs'], cal['crowd_cf']),
             ch2=(cal['ch2_cs'], cal['ch2_cf']),
             ch1=(cal['ch1_cs'], cal['ch1_cf']),
             ch3=(cal['ch3_cs'], cal['ch3_cf']),
             cover=(cal['cover_med'], cal['cover_div']),
             light=(cal['light_med'], cal['light_div']),
             energy=(cal['energy_med'], cal['energy_div']),
             food_here=(cal['food_here_med'], cal['food_here_div']),
             crowd=(cal['crowd_med'], cal['crowd_div']),
             ch1_here=(cal['ch1_here_med'], cal['ch1_here_div']),
             ch2_here=(cal['ch2_here_med'], cal['ch2_here_div']),
             ch3_here=(cal['ch3_here_med'], cal['ch3_here_div']))
rows = bv2_sense.sense_rows(raw, cal13).astype(np.int64)
rows[:, 4] = np.clip(rows[:, 4] - 19, -127, 127)   # spec V10: row 4 recentred by 19

Xg = X[cols]
if not np.array_equal(Xg[:, 1:20].astype(np.int64), rows[:, 1:20]):
    bad = np.flatnonzero(np.any(Xg[:, 1:20].astype(np.int64) != rows[:, 1:20], axis=1))
    fail("b rows 1-19 differ at " + str(len(bad)) + " slots, first " + str(cols[bad[:5]].tolist()))
if np.any(Xg[:, 3] != 64):
    fail("b row 3 is not 64 for every living slot")
if np.any(X[:, 0] < -127) or np.any(X[:, 0] > 127):
    fail("b row 0 leaves -127..127")
if np.any(X[:, 20:] != 0):
    fail("b slots 20-63 are not all 0")
print("OK b CPU = GPU ON THE SAVE: " + str(len(cols)) + " living slots checked (capacity "
      + str(p2.capacity) + ")")

# ------------------------------------------------ d. NO FOREST: 'trees' in a world without forests raises
p3 = gc.GlobeParams(N=16, F=4, n0=50, capacity=200, seed=1, brains=0, forests=0,
                   brain_table="4 clevel trees med=0 div=69",
                   brain_senses=0, brain_noise=127, brain_const=0, sense_shift=10)
try:
    senses.rows(p3)
    fail("d a 'trees' table in a world without forests did not raise")
except ValueError:
    pass
print("OK d NO FOREST: 'trees' in a world with forests 0 raises ValueError")

print("BV2 SENSEG OK")
