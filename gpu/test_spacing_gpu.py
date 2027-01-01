# test_spacing_gpu.py -- spec SPACING B5: bodies that take up room, on the graphics card.
# Prints SPACING GPU OK only if every check that can run here passes. Check 3 needs scipy for the
# slow answer key (spacing.py pairs); without it that check is skipped with a clear message.
import sys
import time

import kin_tmp; kin_tmp.use()

import numpy as np

import globe_cpu as gc
import globe_geom as gg
import globe_gpu
import spacing as sp
import tr1_world

BAD = []
U = np.uint32


def check(ok, name):
    print("OK  " if ok else "FAIL", name, flush=True)
    if not ok:
        BAD.append(name)


def tied_world():
    """Brains (v2), forests and ties, on 32-square faces: the small copy of a real world."""
    w = globe_gpu.GpuGlobe(tr1_world.params())
    w.set_bgenes(5)
    w.set_bonds()
    return w


def everything(w):
    """Every table that must match byte for byte, ties and genes included."""
    snap = tr1_world.snapshot(w)
    snap["bonds"] = w.bonds()
    snap["bgenes"] = w.bgenes()
    snap["line"] = w.line()
    return snap


# 1. Off is today: 300 steps of a world with brains, forests and ties, byte for byte. One world never
# hears of spacing; the other switches it on and off again before the first step, so its buffers exist
# and its dials were written, and still nothing may differ.
wa, wb = tied_world(), tied_world()
wb.set_spacing(8)
wb.set_spacing(0)
same = True
for _ in range(300):
    ra, rb = wa.step(), wb.step()
    same &= (ra["error"], ra["n_alive"], ra["births"], ra["deaths"]) == \
            (rb["error"], rb["n_alive"], rb["births"], rb["deaths"])
sa, sb = everything(wa), everything(wb)
same &= all(np.array_equal(sa[k], sb[k]) for k in sa)
check(same and not wb.touch().any(), "1 off is today: 300 steps, brains, forests and ties, byte for byte")
del wa, wb

# 2. Every case in ref_spacing.npz, number for number, all eight outputs. The parts hold the wanted
# speeds in the speed rows, as p_move_death leaves them, and the spacing passes run alone.
Z = np.load("ref_spacing.npz")
for name in [k[:-3] for k in Z.files if k.endswith("_in")]:
    n_, small, t = (int(z) for z in Z[name + "_set"])
    rows, want = Z[name + "_in"], Z[name + "_out"]
    cap = int(rows[:, 0].max()) + 2
    cap += cap % 2
    w = globe_gpu.GpuGlobe(gc.GlobeParams(N=n_, n0=2, capacity=cap, seed=3))
    P = np.zeros_like(w.get_parts())
    slot = rows[:, 0].astype(np.int64)
    for row, col in ((gc.ROW_FACE, 1), (gc.ROW_PU, 2), (gc.ROW_PV, 3), (gc.ROW_VU, 4), (gc.ROW_VV, 5),
                     (gc.ROW_E, 6)):
        P[row, slot] = rows[:, col].astype(np.int64).astype(U)
    P[gc.ROW_ALIVE, slot] = 1
    w.set_parts(P)
    w.set_spacing(small)
    w._spacing.run(t, small, sp.R16)
    P, touch = w.get_parts(), w.touch()
    got = np.stack([P[gc.ROW_FACE, slot], P[gc.ROW_PU, slot], P[gc.ROW_PV, slot],
                    P[gc.ROW_VU, slot].view(np.int32), P[gc.ROW_VV, slot].view(np.int32),
                    touch[slot, 0], touch[slot, 1], touch[slot, 2]], 1).astype(np.int64)
    dead = np.ones(cap, bool)
    dead[slot] = False
    check(np.array_equal(got, want) and not touch[dead].any(),
          "2 ref case %s: %d creatures, number for number" % (name, len(rows)))
    del w

# The two guards the ready answers cannot hold, alone: the 2^30 step of the limit, press at 2^31 - 1.
w = globe_gpu.GpuGlobe(gc.GlobeParams(N=16, n0=2, capacity=1024, seed=3))
w.set_spacing(8)
g = w._spacing.guard_check
check(g(3110000000, 0, 16384, sp.TOP - 10, 100) == (16384, 0, sp.TOP)
      and g(-2 ** 45, 2 ** 45, 16384, 0, 2 ** 31) == (-11585, 11585, sp.TOP)
      and g(2 ** 30, 0, 16384, 5, 7) == (16384, 0, 12)
      and g(30000, 40000, 16384, 0, 0) == (9830, 13107, 0),
      "2 the two guards alone: sums past 2^30 scaled down first, press held at 2^31 - 1")
# Two small bodies that reach the very same spot only in the second of two small moves (k = 1), by hand:
# slots 0 + 1 + t 0 + k 1 is even, so they part along the first axis. r = 337, gap 673, half of it each way halved.
P = np.zeros_like(w.get_parts())
M = 8 * 65536
for row, z in ((gc.ROW_PU, (M - 8000, M + 8000)), (gc.ROW_PV, (M, M)), (gc.ROW_VU, (8000, -8000)),
               (gc.ROW_E, (1000, 1000)), (gc.ROW_ALIVE, (1, 1))):
    P[row, :2] = np.array(z, np.int64).astype(U)
w.set_parts(P)
w.set_spacing(2)
w._spacing.run(0, 2, sp.R16)
P, touch = w.get_parts(), w.touch()
check(touch[:2].tolist() == [[-168, 0, 168], [168, 0, 168]] and P[gc.ROW_PU, :2].tolist() == [M - 168, M + 168]
      and P[gc.ROW_PV, :2].tolist() == [M, M], "2 the very same spot, reached in the second small move: first axis")
# The switch itself: bad numbers and the blind walk are refused, reset switches it off as ties are.
refused = 0
for bad in ((-1, 10923), (17, 10923), (8, -1), (8, 10924)):
    try:
        w.set_spacing(*bad)
    except ValueError:
        refused += 1
walk = globe_gpu.GpuGlobe(gc.GlobeParams(N=16, n0=2, capacity=1024, seed=3, brains=1, bp_on=1,
                                         brain_walk=1, brain_walk_q=1000))
try:
    walk.set_spacing(8)
except ValueError:
    refused += 1
del walk
w.set_spacing(4, 5000)
w.reset()
check(refused == 5 and w.spacing == 0 and not w.touch().any(),
      "2 the switch: bad numbers and the blind walk refused, reset switches spacing off")
del w

# 3. 200 steps of a brainless world with r16 raised from 0 to 10923 over the first 100, card against
# the processor world with the same body_r16: every table and the field equal after every step, and
# touch too; the same with 4 small moves. Needs scipy for the answer key.
try:
    import scipy.spatial  # noqa: F401
    have_scipy = True
except ImportError:
    have_scipy = False
if not have_scipy:
    print("SKIP 3 card against processor world: scipy is missing, so spacing.py cannot find pairs here",
          flush=True)
else:
    for small in (8, 4):
        p = gc.GlobeParams(N=16, sun_total=6000 * (16 / 128) ** 2, n0=2 * 16 * 16,
                           capacity=40 * 16 * 16, taxis_gain=0.0, seed=3)
        cpu, gpu = gc.CpuGlobe(p), globe_gpu.GpuGlobe(p)
        cpu.spacing = small
        same, err = True, 0
        for step in range(200):
            r16 = sp.R16 * min(step, 100) // 100
            cpu.body_r16 = r16
            gpu.set_spacing(small, r16)
            rc, rg = cpu.step(), gpu.step()
            err += abs(rc["error"]) + abs(rg["error"])
            same &= np.array_equal(cpu.get_parts(), gpu.get_parts()) \
                and np.array_equal(cpu.get_field(), gpu.get_field()) \
                and np.array_equal(cpu.touch, gpu.touch())
            if not same:
                print("    first difference at step", step, flush=True)
                break
        check(same and err == 0,
              "3 %d small moves, r16 raised over 100 steps: card and processor equal every step" % small)
        del cpu, gpu

if have_scipy:   # a face of 64 squares: the prefix sum over the bins then takes more than one block per thread
    N, n, t = 64, 60000, 7
    rng = np.random.default_rng(11)
    w = globe_gpu.GpuGlobe(gc.GlobeParams(N=N, n0=2, capacity=n + 2, seed=3))
    P = np.zeros_like(w.get_parts())
    z = [rng.integers(0, 6, n), *rng.integers(0, N * 65536, (2, n)), *rng.integers(-40000, 40001, (2, n)),
         rng.integers(1, 4 << 20, n)]
    for row, v in zip((gc.ROW_FACE, gc.ROW_PU, gc.ROW_PV, gc.ROW_VU, gc.ROW_VV, gc.ROW_E), z):
        P[row, :n] = v.astype(np.int64).astype(U)
    P[gc.ROW_ALIVE, :n] = 1
    w.set_parts(P)
    w.set_spacing(8)
    w._spacing.run(t, 8, sp.R16)
    P, touch = w.get_parts(), w.touch()
    want = np.stack(sp.step(gg.build_edge_map(), gg.cross, np.arange(n), *z, N * 65536, w.p.vmax16, t), 1)
    got = np.column_stack([P[gc.ROW_FACE, :n], P[gc.ROW_PU, :n], P[gc.ROW_PV, :n],
                           P[gc.ROW_VU, :n].view(np.int32), P[gc.ROW_VV, :n].view(np.int32), touch[:n]])
    check(np.array_equal(got.astype(np.int64), want), "3 N 64, 60,000 creatures: equal to the key")
    w.set_parts(np.zeros_like(P))
    check(not w.touch().any(), "3 new creatures put in: nobody's old touch is left")
    del w

# 4. 5,000 creatures on one square, and none at all: no crash, equal to the key. All on one face, so
# the key's sums are worked out here in chunks of rows (whole numbers, the same formulas as
# spacing.py) and no scipy is needed; the ready answers already hold the corners.
rng = np.random.default_rng(3)
n, N, L = 5000, 16, 16 * 65536
a = rng.integers(8 * 65536 + 16384, 9 * 65536 - 16384, n).astype(np.int64)
b = rng.integers(8 * 65536 + 16384, 9 * 65536 - 16384, n).astype(np.int64)
wx, wy = rng.integers(-8000, 8001, (2, n)).astype(np.int64)
e = rng.integers(1 << 18, 8 << 20, n).astype(np.int64)
w = globe_gpu.GpuGlobe(gc.GlobeParams(N=N, n0=2, capacity=8192, seed=3))
P = np.zeros_like(w.get_parts())
for row, z in ((gc.ROW_PU, a), (gc.ROW_PV, b), (gc.ROW_VU, wx), (gc.ROW_VV, wy), (gc.ROW_E, e)):
    P[row, :n] = z.astype(np.int64).astype(U)
P[gc.ROW_ALIVE, :n] = 1
w.set_parts(P)
w.set_spacing(8)
w._spacing.run(0, 8, sp.R16)
P, touch = w.get_parts(), w.touch()
r = sp.radius(e)
ax = ay = tu = tv = press = np.zeros(n, np.int64)
for k in range(8):
    mx = sp.cut(wx * (k + 1), 8) - sp.cut(wx * k, 8)
    my = sp.cut(wy * (k + 1), 8) - sp.cut(wy * k, 8)
    a, b, ax, ay = a + mx, b + my, ax + mx, ay + my
    S = np.zeros((n, 3), np.int64)
    for lo in range(0, n, 250):
        hi = min(lo + 250, n)
        dx = a[None, :] - a[lo:hi, None]
        dy = b[None, :] - b[lo:hi, None]
        d2 = dx * dx + dy * dy
        rr = r[lo:hi, None] + r[None, :]
        hit = (d2 < rr * rr) & (np.arange(n)[None, :] != np.arange(lo, hi)[:, None])
        d = np.maximum(sp.isqrt(np.where(hit, d2, 1)), 1)
        same_spot = hit & (d2 == 0)
        if same_spot.any():   # the very same spot, as spacing.py shoves() has it (t + k here)
            ii, jj = np.nonzero(same_spot)
            ii = ii + lo
            sign = np.where(ii < jj, 1, -1)
            on_v = ((ii + jj + k) & 1) == 1
            dx[ii - lo, jj] = np.where(on_v, 0, sign)
            dy[ii - lo, jj] = np.where(on_v, sign, 0)
        gap = np.where(hit, np.maximum(rr - d, 0), 0)
        give = gap * ((e[None, :] << 16) // (e[lo:hi, None] + e[None, :]))
        S[lo:hi, 0] = sp.cut(-dx * give, d * 131072).sum(1)
        S[lo:hi, 1] = sp.cut(-dy * give, d * 131072).sum(1)
        S[lo:hi, 2] = (give // 131072).sum(1)
    sx, sy = sp.limit(S[:, 0], S[:, 1], sp.SMAX)
    tu, tv = tu + sx, tv + sy
    press = np.minimum(press + S[:, 2], sp.TOP)
    a, b, ax, ay = a + sx, b + sy, ax + sx, ay + sy
vx, vy = sp.limit(ax, ay, 65536)
got = np.stack([P[gc.ROW_FACE, :n], P[gc.ROW_PU, :n], P[gc.ROW_PV, :n],
                P[gc.ROW_VU, :n].view(np.int32), P[gc.ROW_VV, :n].view(np.int32),
                touch[:n, 0], touch[:n, 1], touch[:n, 2]], 1).astype(np.int64)
want = np.stack([np.zeros(n, np.int64), a, b, vx, vy, tu, tv, press], 1)
check(np.array_equal(got, want), "4 5,000 creatures on one square: equal to the key, nobody left out")
w.set_parts(np.zeros_like(P))
w._spacing.run(1, 8, sp.R16)
check(not w.touch().any() and not w.get_parts().any(), "4 nobody at all: no crash, touch all 0")
del w

# 5. error 0 on every step of half a day with brains and ties.
w = tied_world()
w.set_spacing(8)
err, alive = 0, 0
for _ in range(w.p.day_steps // 2):
    r = w.step()
    err += abs(r["error"])
    alive = r["n_alive"]
check(err == 0 and alive > 0 and (w.touch()[:, 2] > 0).any(),
      "5 half a day with brains and ties: error 0 every step (%d alive, touch felt)" % alive)
del w

# 6. The time per step off, with 4 and with 8, at N 64 and N 200, creatures near those of real
# worlds (100,000 and 975,000). Printed, not judged: the Owner decides 8 or 4 from these numbers.
for N, n0 in ((64, 100000), (200, 975000)):
    cap = n0 + n0 // 10
    cap += cap % 2
    w = globe_gpu.GpuGlobe(gc.GlobeParams(N=N, n0=n0, capacity=cap, seed=3,
                                          sun_total=4000.0 * (N / 32) ** 2))
    w.step()
    for small in (0, 4, 8):
        w.set_spacing(small)
        for _ in range(3):
            w.step()
        t0 = time.perf_counter()
        steps = 20
        for _ in range(steps):
            r = w.step()
        ms = (time.perf_counter() - t0) * 1000 / steps
        print("    6 N %d, %d alive: spacing %d, %.2f ms a step" % (N, r["n_alive"], small, ms),
              flush=True)
    del w

print("SPACING GPU " + ("OK" if not BAD else "FAILED: %d" % len(BAD)))
sys.exit(1 if BAD else 0)
