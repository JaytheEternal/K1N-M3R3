# smoke_s1.py - Claude, 12/12: the CODE job's check for spec-S1 v2 (NOT the proof; the proof is test_senses_s1.py,
# written from the spec by a separate job). Run from gpu/:  python -B ../proofwork/s1/smoke_s1.py  -> S1 SMOKE OK
import os
import subprocess
import sys

sys.path.insert(0, os.getcwd())
import numpy as np

import globe_cpu as gc
import globe_gpu


def fail(msg):
    print("FAIL " + msg)
    sys.exit(1)


# 1. the world option
if gc.GlobeParams().brain_senses != 0:
    fail("1 GlobeParams().brain_senses is not 0")
try:
    gc.GlobeParams(brain_senses=2)
    fail("1 brain_senses=2 did not raise AssertionError")
except AssertionError:
    pass
try:
    gc.CpuGlobe(gc.GlobeParams(N=16, n0=50, capacity=2000, brains=1, brain_H=16, brain_senses=1))
    fail("1 CpuGlobe with brain_senses=1 did not raise ValueError")
except ValueError:
    pass
print("OK 1 option + CPU guard")

# 2. the GPU senses, 3 steps, offline formula (spec E2 without the fixtures)
q = gc.GlobeParams(N=32, F=4, n0=400, capacity=3000, seed=3, sun_total=4000.0, brains=1, brain_H=16, brain_senses=1)
g = globe_gpu.GpuGlobe(q)
nbr = g.geom["nbr"].reshape(-1).astype(np.int64)
N = q.N
for step in range(3):
    P = g.get_parts().astype(np.int64)
    g.step()
    f0 = g.get_field()[0].astype(np.int64)
    X = np.frombuffer(g.device.queue.read_buffer(g.brains.X), np.int32).reshape(3000, 64)
    sq = P[gc.ROW_FACE] * N * N + (P[gc.ROW_PU] >> 16) * N + (P[gc.ROW_PV] >> 16)
    al = P[gc.ROW_ALIVE] == 1
    for col, a, b in ((1, 0, 1), (2, 2, 3)):
        d = f0[nbr[sq * 4 + a]] - f0[nbr[sq * 4 + b]]
        want = np.where(al, np.sign(d) * np.minimum(127, np.abs(d) >> 10), 0)
        bad = np.flatnonzero(X[:, col] != want)
        if bad.size:
            k = int(bad[0])
            fail(f"2 step {step} slot {k} column {col}: GPU {int(X[k, col])}, expected {int(want[k])} "
                 f"(alive {bool(al[k])}, d {int(d[k])})")
    if (X[:, 3:] != 0).any():
        fail("2 a column 3..63 is not 0")
print("OK 2 GPU senses match the formula for 3 steps")

# 3. brain_senses 0 on the GPU: columns 1..63 stay 0
q0 = gc.GlobeParams(N=32, F=4, n0=400, capacity=3000, seed=3, sun_total=4000.0, brains=1, brain_H=16)
g0 = globe_gpu.GpuGlobe(q0)
g0.step()
X0 = np.frombuffer(g0.device.queue.read_buffer(g0.brains.X), np.int32).reshape(3000, 64)
if (X0[:, 1:] != 0).any():
    fail("3 brain_senses 0 wrote a sense")
print("OK 3 S0 unchanged")

# 4. flags
for script in ("viewer.py", "baseline_run.py"):
    h = subprocess.run([sys.executable, "-B", script, "--help"], capture_output=True, text=True).stdout
    if "--brain-senses" not in h:
        fail(f"4 {script} --help has no --brain-senses")
src_v = open("viewer.py", encoding="utf-8").read()
if 'brain_senses=getattr(args, "brain_senses", 0)' not in src_v:
    fail('4 viewer.py does not pass brain_senses=getattr(args, "brain_senses", 0)')
src_b = open("baseline_run.py", encoding="utf-8").read()
if "brain_senses=a.brain_senses" not in src_b:
    fail("4 baseline_run.py does not pass brain_senses=a.brain_senses")
print("OK 4 flags")
print("S1 SMOKE OK")
