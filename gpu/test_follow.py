# test_follow.py -- proof for spec CT1 (set_follow: followers vs wanderers by family % 10).
# Written from proofwork/spec-CT1.txt only. Run from gpu/:  python -B test_follow.py   -> last line: FOLLOW OK
import os
import shutil
import sys
import tempfile
import kin_tmp; kin_tmp.use()
import time
import traceback

import numpy as np

import globe_cpu as gc
import globe_gpu
import savegame
import world_cpu as wc

NO_FAM = 0xFFFFFFFF


class Fail(Exception):
    pass


def need(cond, msg):
    if not cond:
        raise Fail(msg)


def wparams(taxis_gain=None):
    kw = dict(N=32, F=4, n0=400, capacity=6000, seed=4, sun_total=4000.0, brains=0)
    if taxis_gain is not None:
        kw["taxis_gain"] = taxis_gain
    return gc.GlobeParams(**kw)


def alive_of(P):
    return P[gc.ROW_ALIVE] == 1


def vel(P):
    return P[wc.ROW_VX].view(np.int32).copy(), P[wc.ROW_VY].view(np.int32).copy()


def t_default():
    g0 = globe_gpu.GpuGlobe(wparams())            # never given set_follow
    g1 = globe_gpu.GpuGlobe(wparams())
    g1.set_follow(0)
    g2 = globe_gpu.GpuGlobe(wparams())
    g2.set_follow(10)
    need(g0.follow == 0 and g1.follow == 0 and g2.follow == 10, f"follow attrs {g0.follow} {g1.follow} {g2.follow}")
    for i in range(60):
        for g in (g0, g1, g2):
            g.step()
        if (i + 1) % 10 == 0:
            P0, F0 = g0.get_parts(), g0.get_field()
            need(np.array_equal(P0, g1.get_parts()) and np.array_equal(F0, g1.get_field()),
                 f"t={g0.t}: set_follow(0) differs from never-set")
            need(np.array_equal(P0, g2.get_parts()) and np.array_equal(F0, g2.get_field()),
                 f"t={g0.t}: set_follow(10) differs from never-set")
    need(int(alive_of(g0.get_parts()).sum()) > 400, "fixture: population did not grow in 60 steps")


def _restored(params, P, F, fam, follow=None):
    w = globe_gpu.GpuGlobe(params)
    w.set_field(F)
    w.set_parts(P)
    w.set_family(fam)
    w.t = 20
    if follow is not None:
        w.set_follow(follow)
    return w


def t_split():
    base = globe_gpu.GpuGlobe(wparams())
    for _ in range(20):
        base.step()
    P, F, fam = base.get_parts(), base.get_field(), base.family()
    A = _restored(wparams(), P, F, fam)
    B = _restored(wparams(taxis_gain=0.0), P, F, fam)
    C = _restored(wparams(), P, F, fam, follow=5)
    need(C.follow == 5, f"C.follow {C.follow}")
    alive0 = alive_of(P)
    for w in (A, B, C):
        w.step()
    PA, PB, PC = A.get_parts(), B.get_parts(), C.get_parts()
    alive = alive0 & alive_of(PA) & alive_of(PB) & alive_of(PC)
    fm = fam.astype(np.int64) % 10
    foll = alive & (fm < 5)
    wand = alive & (fm >= 5)
    nf, nw = int(foll.sum()), int(wand.sum())
    need(nf >= 100 and nw >= 100, f"fixture: followers compared {nf}, wanderers {nw}, want >= 100 each")
    ax, ay = vel(PA)
    bx, by = vel(PB)
    cx, cy = vel(PC)
    badf = int(np.count_nonzero(foll & ((cx != ax) | (cy != ay))))
    badw = int(np.count_nonzero(wand & ((cx != bx) | (cy != by))))
    need(badf == 0, f"{badf} of {nf} followers: C velocity != A (all-follow) velocity")
    need(badw == 0, f"{badw} of {nw} wanderers: C velocity != B (taxis_gain 0) velocity")
    differ = int(np.count_nonzero(foll & ((ax != bx) | (ay != by))))
    need(differ >= 0.5 * nf, f"fixture blind: only {differ} of {nf} followers have A velocity != B velocity")
    # wanderers should also show the pull in A vs B (so the wanderer check can fail)
    differw = int(np.count_nonzero(wand & ((ax != bx) | (ay != by))))
    need(differw >= 0.5 * nw, f"fixture blind: only {differw} of {nw} wanderers have A velocity != B velocity")


def t_inherit():
    base = globe_gpu.GpuGlobe(wparams())
    for _ in range(20):
        base.step()
    C = _restored(wparams(), base.get_parts(), base.get_field(), base.family(), follow=5)
    for _ in range(80):
        C.step()
    alive = alive_of(C.get_parts())
    f = C.family()[alive].astype(np.int64)
    need(f.size > 0, "world died out")
    need(int(f.max()) < 400, f"an alive creature has family {int(f.max())} (>= 400 / NO_FAMILY)")
    nf = int(np.count_nonzero(f % 10 < 5))
    nw = int(np.count_nonzero(f % 10 >= 5))
    need(nf > 0 and nw > 0, f"alive followers {nf}, wanderers {nw}: want both > 0")


def t_param():
    g = globe_gpu.GpuGlobe(wparams())
    for bad in (11, -1, 2.5):
        try:
            g.set_follow(bad)
        except AssertionError:
            continue
        raise Fail(f"set_follow({bad!r}) did not raise AssertionError")
    need(g.follow == 0, f"follow changed to {g.follow} by rejected calls")
    d = tempfile.mkdtemp(prefix="kin_ct1_")
    try:
        g.set_follow(5)
        for _ in range(10):
            g.step()
        need(g.follow == 5, "fixture: follow not 5 before save")
        path = os.path.join(d, "c.kin")
        savegame.save(g, path)
        w, _h = savegame.load(path, "gpu")
        need(w.follow == 0, f"loaded world follow {w.follow} want 0")
    finally:
        shutil.rmtree(d, ignore_errors=True)


TESTS = [t_default, t_split, t_inherit, t_param]


def main():
    bad = 0
    t0 = time.time()
    for fn in TESTS:
        t1 = time.time()
        try:
            fn()
            print(f"OK {fn.__name__} ({time.time() - t1:.1f} s)", flush=True)
        except Fail as e:
            bad += 1
            print(f"FAIL: {fn.__name__} {e}", flush=True)
        except Exception as e:
            bad += 1
            tb = traceback.format_exc().strip().splitlines()
            print(f"FAIL: {fn.__name__} exception {type(e).__name__}: {e} | {' / '.join(x.strip() for x in tb[-4:])}", flush=True)
    print(f"total {time.time() - t0:.1f} s")
    if bad:
        print(f"{bad} test(s) FAILED")
        return 1
    print("FOLLOW OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
