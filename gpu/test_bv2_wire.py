# test_bv2_wire.py -- spec BV2 v2: the v2 brains wired into the GPU world (jobs (a) and (i)).
# Run from gpu/:  python -B test_bv2_wire.py   -> last line: BV2 WIRE OK
import os
import subprocess
import sys
import tempfile
import kin_tmp; kin_tmp.use()

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import brain_v2 as bv2
import field_cpu as fc
import globe_cpu as gc
import globe_gpu

TABLE = "0 noise; 1 slope_u food; 2 slope_v food"
fails = []


def need(cond, msg):
    if not cond:
        fails.append(msg)
        print("FAIL " + msg)


def base_params(**kw):
    """The v2 world the wire tests run on (spec test b), with overrides."""
    base = dict(N=32, F=4, n0=400, capacity=60000, seed=3, sun_total=4000.0,
                brains=1, brain_table=TABLE, brain_v2=1, brain_h0=16, brain_round=1,
                brain_rate16=655, brain_size=4, brain_jump16=655, brain_jump=32)
    base.update(kw)
    return gc.GlobeParams(**base)


# ---------------------------------------------------------------- a. ZERO = IDENTICAL
REF_SCRIPT = r'''
import os, sys
import numpy as np
sys.path.insert(0, os.getcwd())
import globe_cpu as gc
import globe_gpu

def run(**kw):
    p = gc.GlobeParams(**kw)
    w = globe_gpu.GpuGlobe(p)
    logs = [w.step() for _ in range(200)]
    return logs, w.get_parts()

a = run(N=32, F=4, n0=400, capacity=60000, seed=3, sun_total=4000.0, brains=0)
b = run(N=32, F=4, n0=400, capacity=60000, seed=3, sun_total=4000.0, brains=1,
        brain_H=16, brain_table="0 noise; 1 slope_u food; 2 slope_v food")
arr = {}
for i, (logs, parts) in enumerate((a, b)):
    for k in logs[0]:
        if k == "forest":
            continue
        arr["w%d_%s" % (i, k)] = np.array([int(L[k]) for L in logs], np.int64)
    arr["w%d_parts" % i] = parts
np.savez(sys.argv[1], **arr)
print("REF OK")
'''


def compare_npz(path1, path2, tag):
    with np.load(path1) as z1, np.load(path2) as z2:
        if set(z1.files) != set(z2.files):
            need(False, tag + ": npz keys differ")
            return
        for k in sorted(z1.files):
            need(z1[k].dtype == z2[k].dtype and np.array_equal(z1[k], z2[k]),
                 tag + ": " + k + " differs")


ZERO_BASE = "7bbd982"   # last commit before part 2 (brain v2 not wired into the world)


def test_zero(tmp):
    """a. the brains-0 and v0.5-brains worlds of the ORIGINAL code (a subprocess in the gpu folder) vs this one."""
    gpu_dir = os.path.normpath(os.path.join(HERE, "..", "..", "gpu"))
    if os.path.basename(HERE) == "gpu":   # installed: the original code is gpu/ at the part-1 commit
        import io, tarfile
        arc = subprocess.run(["git", "archive", ZERO_BASE, "gpu"], cwd=os.path.dirname(HERE), capture_output=True)
        need(arc.returncode == 0, "git archive " + ZERO_BASE + " failed: " + arc.stderr.decode()[-500:])
        tarfile.open(fileobj=io.BytesIO(arc.stdout)).extractall(os.path.join(tmp, "base"))
        gpu_dir = os.path.join(tmp, "base", "gpu")
    ref, new = os.path.join(tmp, "ref.npz"), os.path.join(tmp, "new.npz")
    for cwd, out in ((gpu_dir, ref), (HERE, new)):
        r = subprocess.run([sys.executable, "-B", "-c", REF_SCRIPT, out],
                           cwd=cwd, capture_output=True, text=True)
        if r.returncode != 0:
            need(False, "reference run failed in " + cwd + ": " + r.stderr[-1500:])
    compare_npz(ref, new, "a. zero: original code vs this one")


# ---------------------------------------------------------------- shared helpers
def read_buf(world, buf, n_words):
    return np.frombuffer(world.device.queue.read_buffer(buf, 0, n_words * 4),
                         np.int32).copy()


def load_key(w, p, W, HS):
    """A SizedBrains (bv2size/bv2_size_ref.py, sys.path as in brain_v2.py's selftest) holding w's state."""
    where = os.path.join(bv2.KINMERE, "bv2size")
    if where not in sys.path:
        sys.path.insert(0, where)
    from bv2_size_ref import SizedBrains
    sb = SizedBrains(W.shape[0], I=bv2.I, HMAX=bv2.HMAX, h0=p.brain_h0, seed=p.seed,
                     rnd=p.brain_round, leak=p.brain_leak, rmul=p.brain_rmul,
                     gain100=p.brain_gain, r0=p.brain_r0, grow16=p.brain_grow16)
    try:
        sb.load(W, HS)
    except Exception:
        d = bv2.unpack(W)
        for a in ("win", "whh", "wout", "wr", "bh", "bo", "h"):
            setattr(sb, a, d[a].copy())
        sb.HS = HS.copy()
    return sb


# ---------------------------------------------------------------- b. V2 RUNS
def test_v2_runs():
    """b. brains 1, brain_v2 1: 300 steps, error 0, alive > 0, births > 0 on some step, OUT (cap, 16)."""
    p = base_params()
    w = globe_gpu.GpuGlobe(p)
    tb = None
    for t in range(300):
        L = w.step()
        need(int(L["error"]) == 0, "b. error %d at step %d" % (int(L["error"]), t))
        need(int(L["n_alive"]) > 0, "b. nobody alive at step %d" % t)
        if tb is None and int(L["births"]) > 0:
            tb = t
    need(tb is not None, "b. no births in 300 steps")
    out = w.last_outputs()
    shape = () if out is None else out.shape
    need(shape == (p.capacity, 16), "b. last_outputs shape %s" % (shape,))
    return p, tb


def test_c(p, t):
    """c. THINK = KEY: at step t the key's think of the world's X gives the world's OUT exactly."""
    w = globe_gpu.GpuGlobe(p)
    for _ in range(t):
        w.step()
    W, HS = w.brains.get_state()   # brains + memories just BEFORE step t (Claude fix: was taken at step 0)
    w.step()   # step t
    X = read_buf(w, w.brains.X, p.capacity * bv2.I).reshape(p.capacity, bv2.I)
    out = w.last_outputs()
    sb = load_key(w, p, W, HS)
    o = sb.think(np.arange(p.capacity), X)
    need(np.array_equal(o, out), "c. key think != world OUT at step %d" % t)


def test_d(p, tb):
    """d. BIRTHS = KEY: at the first birth step the key's copy_mutate gives the children's rows."""
    w = globe_gpu.GpuGlobe(p)
    W, HS = w.brains.get_state()
    for _ in range(tb):
        w.step()
    sb = load_key(w, p, W, HS)
    L = w.step()
    births = int(L["births"])
    need(births > 0, "d. no births at step %d" % tb)
    pairs = np.frombuffer(w.device.queue.read_buffer(w.brains.LIST, 0, 8 * births),
                          np.uint32).reshape(births, 2)
    ch, pa = pairs[:, 0].astype(np.int64), pairs[:, 1].astype(np.int64)
    key = fc.step_key(p.seed, tb)
    sb.copy_mutate(ch, pa, key, 655, 4, 655, 32)
    Wg, Hg = w.brains.get_rows(ch)
    d = bv2.unpack(Wg)
    for a in ("win", "whh", "wout", "wr", "bh", "bo", "h"):
        need(np.array_equal(d[a], getattr(sb, a)[ch]), "d. children " + a + " differ")
    need(not Hg.any(), "d. children memories are not 0")   # Hg is already per child


# ---------------------------------------------------------------- e. UPKEEP ZERO
def test_upkeep_zero(p):
    """e. v2 worlds with brain_bc16 0 vs 819 (grow16 0, every h stays 16): only brainup_out differs."""
    bc_u = (p.cb_q * 819) >> 16
    worlds = [globe_gpu.GpuGlobe(base_params(brain_bc16=bc)) for bc in (0, 819)]
    logs = [[w.step() for _ in range(300)] for w in worlds]
    a, b = logs
    for i in range(300):
        for k in a[i]:
            if k in ("brainup_out", "forest"):
                continue
            need(a[i][k] == b[i][k], "e. step %d %s differs (%r vs %r)" % (i, k, a[i][k], b[i][k]))
    need(np.array_equal(worlds[0].get_parts(), worlds[1].get_parts()), "e. parts differ")
    for i, L in enumerate(b):
        payers = int(L["n_alive"]) + int(L["deaths"]) - int(L["births"])   # newborns did not pay (Claude fix)
        want = payers * bc_u * 4
        need(int(L["brainup_out"]) == want and want > 0,
             "e. brainup_out step %d is %d, want %d" % (i, int(L["brainup_out"]), want))


# ---------------------------------------------------------------- f. UPKEEP COST
def test_upkeep_cost(p):
    """f. brain_h0 32 with brain_bc16 3277 vs 0: step 1 metabolism difference = payers * bc_u * 4."""
    bc_u = (p.cb_q * 3277) >> 16
    ws = [globe_gpu.GpuGlobe(base_params(brain_h0=32, brain_bc16=bc)) for bc in (0, 3277)]
    l0, l1 = ws[0].step(), ws[1].step()
    payers = int(l0["n_alive"]) + int(l0["deaths"]) - int(l0["births"])   # newborns did not pay
    need(payers == int(l1["n_alive"]) + int(l1["deaths"]) - int(l1["births"]), "f. payers differ between the worlds")
    got = int(l1["metabolism_out"]) - int(l0["metabolism_out"])
    need(got == payers * bc_u * 4, "f. metabolism_out difference %d, want %d" % (got, payers * bc_u * 4))
    for w in ws:
        for t in range(49):
            need(int(w.step()["error"]) == 0, "f. ledger break at step %d" % (t + 2))


# ---------------------------------------------------------------- g. SIZE STEP RUNS
def test_size_step(p):
    """g. brain_grow16 8192, 400 steps: error 0 and at least two distinct widths among the alive."""
    w = globe_gpu.GpuGlobe(base_params(brain_grow16=8192))
    for t in range(400):
        need(int(w.step()["error"]) == 0, "g. error at step %d" % t)
    P = w.get_parts()
    alive = np.flatnonzero(P[gc.ROW_ALIVE] == 1)
    h = w.brains.get_sizes(alive)
    need(len(np.unique(h)) >= 2, "g. only one distinct width: %s" % np.unique(h))


def main():
    tmp = tempfile.mkdtemp(prefix="bv2wire_")
    try:
        test_zero(tmp)
        p, tb = test_v2_runs()
        test_c(p, 150)
        test_d(p, tb)
        test_upkeep_zero(p)
        test_upkeep_cost(p)
        test_size_step(p)
    finally:
        pass
    if fails:
        print("BV2 WIRE FAILED (%d)" % len(fails))
        return 1
    print("BV2 WIRE OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
