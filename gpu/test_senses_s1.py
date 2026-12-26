# test_senses_s1.py -- proof job S1-PROOF-A for spec v0.6 C1 (checks 1, 2+fixtures, 2b, 3).
# Run from gpu/:  python -B test_senses_s1.py   -> last line: SENSES S1 PART A OK
import sys
import numpy as np
import globe_cpu as gc
import globe_gpu
import brain
import savegame
import viewer
import world_cpu as wc
import field_cpu as fc

def fail(msg):
    print("FAIL " + msg)
    sys.exit(1)

def sense(d):
    d = np.asarray(d, dtype=np.int64)
    return np.sign(d) * np.minimum(127, np.abs(d) >> 10)

def sq_index(P, N):
    face = P[gc.ROW_FACE].astype(np.int64)
    pu = P[gc.ROW_PU].astype(np.int64)
    pv = P[gc.ROW_PV].astype(np.int64)
    return face * N * N + ((pu >> 16) * N) + (pv >> 16)

def expected_X(g, P, F, t, seed, cap, N):
    nbr = g.geom["nbr"].reshape(-1)
    X = np.zeros((cap, 64), dtype=np.int32)
    tt = np.int64(t)
    X[:, 0] = ((wc.hash3(np.arange(cap), fc.step_key(seed, tt), 9) % 255) - 127).astype(np.int32)
    sq = sq_index(P, N)
    alive = P[gc.ROW_ALIVE] != 0
    idx = np.nonzero(alive)[0]
    for k in idx:
        s = int(sq[k])
        du = int(F[0, nbr[s * 4 + 0]]) - int(F[0, nbr[s * 4 + 1]])
        dv = int(F[0, nbr[s * 4 + 2]]) - int(F[0, nbr[s * 4 + 3]])
        X[k, 1] = int(sense(np.int64(du)))
        X[k, 2] = int(sense(np.int64(dv)))
    return X

# Part 2 continues in part 3.

TABLE = [(0, 0), (1023, 0), (1024, 1), (-1, 0), (-1023, 0), (-1024, -1), (-2047, -1),
         (50000, 48), (-50000, -48), (130048, 127), (131072, 127), (200000, 127),
         (-200000, -127), (4294967295, 127), (-4294967295, -127)]

for d, want in TABLE:
    got = int(sense(np.int64(d)))
    if got != want:
        fail("1 sense(" + str(d) + ") = " + str(got) + " want " + str(want))
    if int(sense(np.int64(-d))) != -want:
        fail("1 sense(-" + str(d) + ") = " + str(-int(sense(np.int64(-d)))) + " want " + str(-want))
print("OK 1 example table (literal pairs + symmetry)")

def edge_mask(P, N):
    pu = P[gc.ROW_PU].astype(np.int64)
    pv = P[gc.ROW_PV].astype(np.int64)
    u = (pu >> 16) % N
    v = (pv >> 16) % N
    return (u == 0) | (u == N - 1) | (v == 0) | (v == N - 1)

def step_and_read(g, q):
    P = g.get_parts()
    t = g.t
    g.step()
    F = g.get_field()
    X = np.frombuffer(g.device.queue.read_buffer(g.brains.X), np.int32).reshape(3000, 64)
    return P, t, F, X

N = 32
q = gc.GlobeParams(N=N, F=4, n0=400, capacity=3000, seed=3, sun_total=4000.0, brains=1,
                   brain_H=16, brain_senses=1)
g = globe_gpu.GpuGlobe(q)
nbr = g.geom["nbr"].reshape(-1)
fa = 0
fb = 0
fc_ = 0
fd = 0
fe = 0
a1p = a1n = a2p = a2n = 0
for _step in range(25):
    P, t, F, X = step_and_read(g, q)
    Exp = expected_X(g, P, F, t, 3, 3000, N)
    if not np.array_equal(X, Exp):
        fail("2 X mismatch at step " + str(t))
    alive = P[gc.ROW_ALIVE] != 0
    sq = sq_index(P, N)
    idx = np.nonzero(alive)[0]
    s = sq[idx]
    du = F[0, nbr[s * 4 + 0]].astype(np.int64) - F[0, nbr[s * 4 + 1]].astype(np.int64)
    dv = F[0, nbr[s * 4 + 2]].astype(np.int64) - F[0, nbr[s * 4 + 3]].astype(np.int64)
    a1p += int(np.count_nonzero(sense(du) > 0))
    a1n += int(np.count_nonzero(sense(du) < 0))
    a2p += int(np.count_nonzero(sense(dv) > 0))
    a2n += int(np.count_nonzero(sense(dv) < 0))
    e_mask = edge_mask(P, N)
    fb += int(np.count_nonzero(e_mask[idx]))
    for d in (du, dv):
        fc_ += int(np.count_nonzero((d >= -1023) & (d <= -1)))
        fd += int(np.count_nonzero((np.abs(d) >= 512) & (np.abs(d) <= 65023)))
    dead = np.nonzero(~alive)[0]
    for k in dead:
        kk = int(k)
        ss = int(sq[kk])
        du2 = int(F[0, nbr[ss * 4 + 0]]) - int(F[0, nbr[ss * 4 + 1]])
        dv2 = int(F[0, nbr[ss * 4 + 2]]) - int(F[0, nbr[ss * 4 + 3]])
        if int(sense(np.int64(du2))) != 0 or int(sense(np.int64(dv2))) != 0:
            fe += 1
if not (a1p >= 100 and a1n >= 100 and a2p >= 100 and a2n >= 100):
    fail("fixture a")
if fb < 50:
    fail("fixture b")
if fc_ < 10:
    fail("fixture c")
if fd < 10:
    fail("fixture d")
if fe < 1:
    fail("fixture e")
print("OK 2 brute force X == expected, all 3000 rows, 25 steps, fixtures a-e")

# 2b STEEP: lowest alive slot after the 25 steps.
P = g.get_parts()
alive = P[gc.ROW_ALIVE] != 0
k = int(np.nonzero(alive)[0][0])
F = g.get_field()
nbr2 = g.geom["nbr"].reshape(-1)
sqk = int(sq_index(P, N)[k])
F[0, nbr2[sqk * 4 + 0]] = 4000000000
F[0, nbr2[sqk * 4 + 3]] = 4000000000
g.set_field(F)
t0 = g.t
P = g.get_parts()
g.step()
F = g.get_field()
X = np.frombuffer(g.device.queue.read_buffer(g.brains.X), np.int32).reshape(3000, 64)
Exp = expected_X(g, P, F, t0, 3, 3000, N)
if not np.array_equal(X, Exp):
    fail("2b brute force mismatch")
if k not in np.nonzero(P[gc.ROW_ALIVE])[0]:
    k = int(np.nonzero(P[gc.ROW_ALIVE])[0][0])
    F = g.get_field()
    sqk = int(sq_index(P, N)[k])
    F[0, nbr2[sqk * 4 + 0]] = 4000000000
    F[0, nbr2[sqk * 4 + 3]] = 4000000000
    g.set_field(F)
    t1 = g.t
    P = g.get_parts()
    g.step()
    F = g.get_field()
    X = np.frombuffer(g.device.queue.read_buffer(g.brains.X), np.int32).reshape(3000, 64)
    Exp = expected_X(g, P, F, t1, 3, 3000, N)
    if not np.array_equal(X, Exp):
        fail("2b brute force mismatch (redo)")
# Claude 12/12 (planted bug "i32 difference" missed: my spec gap): one field step pulls 3e9 down to ~1.87e9, under 2^31,
# so 4e9 is planted and the steep squares must still be above 2^31 when the senses read them.
if int(F[0, nbr2[sqk * 4 + 0]]) <= 2 ** 31 or int(F[0, nbr2[sqk * 4 + 3]]) <= 2 ** 31:
    fail("2b fixture: a steep square fell to 2^31 or below, an i32 difference would not overflow")
if int(X[k, 1]) != 127 or int(X[k, 2]) != -127:
    fail("2b steep senses")
print("OK 2b steep")

# 3. THE BRAIN GETS IT: fresh world, 10 steps, then step 11 compared against CpuBrains.
g3 = globe_gpu.GpuGlobe(q)
for _ in range(10):
    g3.step()
W0, HS0 = g3.brains.get_state()
P3 = g3.get_parts()
t3 = g3.t
g3.step()
F3 = g3.get_field()
X3 = np.frombuffer(g3.device.queue.read_buffer(g3.brains.X), np.int32).reshape(3000, 64)
OUT = np.frombuffer(g3.device.queue.read_buffer(g3.brains.OUT), np.int32).reshape(3000, 8)
Xexp3 = expected_X(g3, P3, F3, t3, 3, 3000, N)
if not np.array_equal(X3, Xexp3):
    fail("3 X mismatch on W3 step 11")
cb = brain.CpuBrains(16, 3000, 3)
cb.set_state(W0, HS0)
out_cpu = cb.think(np.arange(3000), Xexp3)
if not np.array_equal(np.asarray(out_cpu, dtype=np.int32).reshape(3000, 8), OUT):
    fail("3 out_cpu != OUT")
cb2 = brain.CpuBrains(16, 3000, 3)
cb2.set_state(W0, HS0)
Xz = Xexp3.copy()
Xz[:, 1] = 0
Xz[:, 2] = 0
out2 = cb2.think(np.arange(3000), Xz)
alive3 = P3[gc.ROW_ALIVE] != 0
diff = np.any(np.asarray(out2, dtype=np.int32).reshape(3000, 8) != OUT, axis=1) & alive3
if int(np.count_nonzero(diff)) < 20:
    fail("3 differential (" + str(int(np.count_nonzero(diff))) + " alive slots differ)")
print("OK 3 brain receives senses")
import argparse
import dataclasses
import glob
import os
import shutil
import subprocess
import tempfile
import kin_tmp; kin_tmp.use()

def eq(a, b):
    if isinstance(a, dict) or isinstance(b, dict):
        if not (isinstance(a, dict) and isinstance(b, dict)):
            return False
        if set(a.keys()) != set(b.keys()):
            return False
        for k in a:
            if not eq(a[k], b[k]):
                return False
        return True
    if isinstance(a, (list, tuple)) or isinstance(b, (list, tuple)):
        if not (isinstance(a, (list, tuple)) and isinstance(b, (list, tuple))):
            return False
        if len(a) != len(b):
            return False
        for x, y in zip(a, b):
            if not eq(x, y):
                return False
        return True
    a = np.asarray(a)
    b = np.asarray(b)
    return a.shape == b.shape and np.array_equal(a, b)

def same3(x, y):
    return eq(x.get_parts(), y.get_parts()) and eq(x.get_field(), y.get_field()) and eq(x.brains.get_state(), y.brains.get_state())

def get_pw(res):
    items = list(res) if isinstance(res, (tuple, list)) else [res]
    w = None
    p = None
    for it in items:
        if w is None and hasattr(it, 'get_parts'):
            w = it
        if p is None and hasattr(it, 'brain_senses'):
            p = it
    if p is None and w is not None:
        p = getattr(w, 'p', None)
    return p, w

def check4():
    base = dict(N=32, F=4, n0=400, capacity=3000, seed=3, sun_total=4000.0, brains=1, brain_H=16)
    for kw in [dict(base, brain_senses=0), base]:
        q = gc.GlobeParams(**kw)
        g = globe_gpu.GpuGlobe(q)
        c = gc.CpuGlobe(q)
        for i in range(20):
            g.step()
            c.step()
            if (i + 1) in (10, 20) and not same3(g, c):
                fail('4 GPU and CPU differ for brain_senses 0/default at step ' + str(i + 1))
    print('OK 4 OFF UNCHANGED: GPU equals CPU at steps 10 and 20 for brain_senses 0 and default')

def check5():
    q = gc.GlobeParams(N=32, F=4, n0=400, capacity=3000, seed=3, sun_total=4000.0, brains=1, brain_H=16, brain_senses=1)
    g = globe_gpu.GpuGlobe(q)
    for i in range(12):
        g.step()
    path = os.path.join(tempfile.gettempdir(), 'test_senses_s1_s5.kin')
    try:
        savegame.save(g, path)
        p, w = get_pw(savegame.load(path, 'gpu'))
        if p is None or int(p.brain_senses) != 1:
            fail('5 loaded settings do not have brain_senses == 1')
        for i in range(5):
            g.step()
            w.step()
            if not same3(g, w):
                fail('5 loaded world diverged from the original at step ' + str(i + 1))
        d = dataclasses.asdict(q)
        d.pop('brain_senses')
        if int(gc.GlobeParams(**d).brain_senses) != 0:
            fail('5 GlobeParams without brain_senses does not default to 0')
        try:
            gc.GlobeParams(N=32, F=4, n0=400, capacity=3000, seed=3, sun_total=4000.0, brains=1, brain_H=16, brain_senses=3)
            fail('5 brain_senses=3 did not raise')   # spec LS1: 2 (scramble) is valid now; 3 is the first bad value
        except AssertionError:
            pass
        try:
            gc.CpuGlobe(q)
            fail('5 CpuGlobe with brain_senses=1 did not raise')
        except ValueError:
            pass
        try:
            savegame.load(path, 'cpu')
            fail('5 loading the S1 save into a CPU world did not raise')
        except ValueError:
            pass
    finally:
        if os.path.exists(path):
            os.remove(path)
    print('OK 5 SAVES: S1 save round-trips and keeps running, key defaults to 0, S1 refused on CPU')

def check6():
    q = gc.GlobeParams(N=32, F=4, n0=400, capacity=3000, seed=3, sun_total=4000.0, brains=1, brain_H=16, brain_senses=1)
    a = globe_gpu.GpuGlobe(q)
    b = globe_gpu.GpuGlobe(q)
    for i in range(30):
        a.step()
        b.step()
        if not same3(a, b):
            fail('6 two fresh S1 worlds diverged at step ' + str(i + 1))
    print('OK 6 REPEATABLE: two fresh S1 worlds identical for 30 steps')

def check7():
    gpu_dir = os.path.dirname(os.path.abspath(__file__))
    repo = os.path.dirname(gpu_dir)
    for script in ('viewer.py', 'baseline_run.py'):
        r = subprocess.run([sys.executable, '-B', os.path.join(gpu_dir, script), '--help'], capture_output=True, text=True, cwd=gpu_dir, timeout=180)
        if r.returncode != 0 or '--brain-senses' not in (r.stdout + r.stderr):
            fail('7 ' + script + ' help does not mention --brain-senses')
    base = dict(world='gpu', painter=None, N=16, F=4, n0=50, cap=2000, sun=6000.0, seed=1, pct=99.9, px=0, headless=True, menutest=False, frames=1, out='', brains=1, brain_H=16, brain_gain=0, brain_senses=1)
    v = viewer.Viewer(argparse.Namespace(**base), root=None)
    if int(v.params.brain_senses) != 1 or int(v.world.p.brain_senses) != 1:
        fail('7 viewer did not carry brain_senses == 1')
    bad = dict(base)
    bad['world'] = 'cpu'
    try:
        viewer.Viewer(argparse.Namespace(**bad), root=None)
        fail('7 CPU viewer with brain_senses=1 did not raise')
    except ValueError:
        pass
    name = 'zz_s1_flagcheck'
    cmd = [sys.executable, '-B', os.path.join(gpu_dir, 'baseline_run.py'), '--N', '16', '--n0', '50', '--cap', '2000', '--brains', '1', '--brain-H', '16', '--brain-senses', '1', '--steps', '2', '--log-every', '1', '--save-every', '1', '--name', name]
    try:
        r = subprocess.run(cmd, cwd=gpu_dir, capture_output=True, text=True, timeout=600)
        if r.returncode != 0:
            fail('7 baseline_run failed with exit code ' + str(r.returncode))
        kin = glob.glob(os.path.join(repo, 'saves', name, '*.kin'))
        if not kin:
            fail('7 baseline_run produced no save')
        newest = max(kin, key=os.path.getmtime)
        p = get_pw(savegame.load(newest, 'gpu'))[0]
        if p is None or int(p.brain_senses) != 1:
            fail('7 the run save does not have brain_senses == 1')
    finally:
        shutil.rmtree(os.path.join(repo, 'runs', name), ignore_errors=True)
        shutil.rmtree(os.path.join(repo, 'saves', name), ignore_errors=True)
    print('OK 7 FLAGS: help texts carry the flag, Viewer keeps it, CPU viewer refuses, run save loads S1')

check4()
check5()
check6()
check7()
print('SENSES S1 OK')
