# test_globe.py -- fixed G2 CPU tests T7-T9 (SPEC-G1-globe.md section 8b).
# Plain Python 3.13 + numpy, no pytest. Layout as gpu\test_globe_geom.py.

import math
import sys
import time

import numpy as np

import field_cpu as fc
import world_cpu as wc
import globe_geom as gg
import globe_cpu as gc

FAILS = 0

Q = 2 ** 20
A0 = np.array([65536, 0, 0, 0])  # length F = 4


def check(name, ok, reason=""):
    global FAILS
    if ok:
        print(f"PASS {name}")
    else:
        print(f"FAIL {name}: {reason}")
        FAILS += 1


def small(**kw):
    d = dict(N=16, F=4, n0=2000, capacity=4000, sun_total=30.0, day_steps=40,
             tilt_deg=23.4, year_days=2, seed=1)
    d.update(kw)
    return gc.GlobeParams(**d)


def quiet(**kw):
    d = dict(n0=0, D=0.0, decay=0.0, sun_total=0.0, absorb_r=0.0, write_frac=0.0,
             c_basal=0.0, c_move=0.0, v_damp=1.0, taxis_gain=0.0, noise=0.0)
    d.update(kw)
    return small(**d)


# ---------------------------------------------------------------- parts


def part_T7_diffusion():
    # uniform concentration stays uniform (N=32)
    g = gc.CpuGlobe(quiet(N=32, D=0.1))
    F = g.p.F
    Gm = g.geom
    S = Gm["S"]
    area = Gm["area"]
    Abar = 4 * math.pi / S
    fld = np.zeros((F, S), dtype=np.uint32)
    fld[0] = np.rint(2 ** 28 * area / Abar).astype(np.uint32)
    g.set_field(fld)
    t0 = int(g.total())
    ok_ledger = True
    ok_total = True
    for _ in range(100):
        Lg = g.step()
        if Lg["error"] != 0 or bool(Lg["overflow"]):
            ok_ledger = False
        if int(g.total()) != t0:
            ok_total = False
    check("T7 uniform ledger", ok_ledger, "ledger error or overflow over 100 steps")
    check("T7 uniform total", ok_total, "total changed over 100 steps")
    conc = g.get_field()[0].astype(np.float64) / area
    rel = float(np.max(np.abs(conc / np.mean(conc) - 1.0)))
    check("T7 uniform_stays_uniform", rel < 1e-3, f"max rel deviation {rel:.6f}")
    # blob at a cube corner (N=16)
    p = quiet(N=16, D=0.1)
    N = p.N
    g = gc.CpuGlobe(p)
    F = p.F
    S = g.geom["S"]
    fld = np.zeros((F, S), dtype=np.uint32)
    fld[0, (N - 1) * N + (N - 1)] = 2 ** 30
    g.set_field(fld)
    ok_total = True
    for _ in range(200):
        g.step()
        if int(g.total()) != 2 ** 30:
            ok_total = False
    check("T7 blob total_exact", ok_total, "total drifted from 2**30")
    ch0 = g.get_field()[0].reshape(6, N, N)
    per_face = ch0.sum(axis=(1, 2))
    check("T7 blob_all_faces", bool(np.all(per_face > 0)), f"per-face sums {per_face.tolist()}")


def part_T8_sun():
    p = small(N=32, n0=0)
    g = gc.CpuGlobe(p)
    N = p.N
    Gm = g.geom
    nq = Gm["nq"].astype(np.int64)
    centre = Gm["centre"]
    p0 = small(tilt_deg=0.0)
    sv0 = tuple(gc.sun_vector(p0, 0))
    check("T8 sun_vector_t0", sv0 == (32768, 0, 0), f"got {sv0}")
    sv10 = tuple(gc.sun_vector(p0, 10))
    check("T8 sun_vector_quarter_day", sv10 == (0, -32768, 0), f"got {sv10}")
    p2 = small(tilt_deg=23.4, year_days=2, day_steps=40)
    want_sz = int(round(32768 * math.sin(math.radians(23.4) * math.sin(2 * math.pi * 20 / 80))))
    got_sz = int(gc.sun_vector(p2, 20)[2])
    check("T8 sun_vector_sz_t20", got_sz == want_sz, f"got {got_sz}, want {want_sz}")

    dirs = [(1, 0, 0), (0, 1, 0), (0, 0, 1), (0, 0, -1),
            (1, 1, 1), (-1, 1, -1), (1, 1, 0), (0.8, -0.3, 0.52)]
    tgt = 30 * Q
    for d in dirs:
        tag = "d=" + ",".join(str(v) for v in d)
        dd = np.array(d, dtype=np.float64)
        u = dd / np.linalg.norm(dd)
        sv = tuple(int(v) for v in np.round(32768 * u))
        light = gc.sun_light(p, g.geom, g.K, sv)
        tot = int(light.sum())
        check(f"T8 sum_beam1 {tag}", abs(tot - tgt) <= 0.02 * tgt, f"sum={tot}, want {tgt}")
        dot = (nq * np.array(sv, dtype=np.int64)).sum(axis=1)
        check(f"T8 dark_half {tag}", bool(np.all(light[dot <= 0] == 0)),
              "light > 0 where nq.sv <= 0")
        bi = int(np.argmax(light.astype(np.float64) / Gm["aq"].astype(np.float64)))
        angv = float(np.arctan2(np.linalg.norm(np.cross(centre[bi], u)),
                                float(np.dot(centre[bi], u))))
        lim = 1.5 * (math.pi / 2) / N
        check(f"T8 brightest {tag}", angv <= lim, f"angle {angv:.6f} > {lim:.6f}")

    p8 = small(N=32, n0=0, sun_beam=8)
    g8 = gc.CpuGlobe(p8)
    for d in dirs:
        tag = "d=" + ",".join(str(v) for v in d)
        dd = np.array(d, dtype=np.float64)
        u = dd / np.linalg.norm(dd)
        sv = tuple(int(v) for v in np.round(32768 * u))
        light = gc.sun_light(p8, g8.geom, g8.K, sv)
        tot = int(light.sum())
        check(f"T8 sum_beam8 {tag}", abs(tot - tgt) <= 0.05 * tgt, f"sum={tot}, want {tgt}")


def part_T9a_crossing():
    p = quiet()
    L = p.L
    h = L // 2
    cases = [
        ("case1_f0_plus_u", 0, L - 100, h, 1000, 0, 1, 900, h, 1000, 0),
        ("case2_f0_plus_v", 0, h, L - 50, 0, 200, 4, h, 150, 0, 200),
        ("case3_f4_plus_u", 4, L - 100, h, 1000, 0, 1, h, L - 901, 0, -1000),
    ]
    for name, face, u, v, vu, vv, f2, a2, b2, u2, v2 in cases:
        P = gc.blank_parts(p)
        gc.put_creature(P, p, 0, face, u, v, Q, A0, A0, vu, vv)
        g = gc.CpuGlobe(p)
        g.set_parts(P)
        g.step()
        P2 = g.get_parts()
        got = (int(P2[gc.ROW_FACE][0]), int(P2[gc.ROW_PU][0]), int(P2[gc.ROW_PV][0]),
               int(P2[gc.ROW_VU].view(np.int32)[0]), int(P2[gc.ROW_VV].view(np.int32)[0]))
        want = (f2, a2, b2, u2, v2)
        check(f"T9a {name}", got == want, f"got {got}, want {want}")
    # corner double crossing: face != 0, position in range
    P = gc.blank_parts(p)
    gc.put_creature(P, p, 0, 0, L - 10, L - 10, Q, A0, A0, 100, 100)
    g = gc.CpuGlobe(p)
    g.set_parts(P)
    g.step()
    P2 = g.get_parts()
    f = int(P2[gc.ROW_FACE][0])
    a = int(P2[gc.ROW_PU][0])
    b = int(P2[gc.ROW_PV][0])
    check("T9a case4_corner_double", f != 0 and 0 <= a < L and 0 <= b < L,
          f"face={f}, a={a}, b={b}, L={L}")


def part_T9b_birth():
    p = quiet(split_sigma=0.5)
    L = p.L
    h = L // 2
    P = gc.blank_parts(p)
    gc.put_creature(P, p, 0, 0, L - 1, h, 3 * Q, A0, A0, 0, 0)
    g = gc.CpuGlobe(p)
    g.set_parts(P)
    g.step()
    P2 = g.get_parts()
    alive = np.flatnonzero(P2[gc.ROW_ALIVE] == 1)
    check("T9b two_creatures", alive.size == 2, f"alive slots {alive.tolist()}")
    key = fc.step_key(1, 0)
    so16 = np.int64(p.so16)
    ox = (wc.gauss(np.array([0]), key, 5) * so16) >> 16
    oy = (wc.gauss(np.array([0]), key, 7) * so16) >> 16
    cf, cu, cv, _, _ = gg.cross(g.geom["EM"], np.array([0]),
                                np.array([L - 1 + int(ox[0])]),
                                np.array([h + int(oy[0])]),
                                np.array([0]), np.array([0]), L)
    if alive.size == 2:
        j = int(alive[1])
        check("T9b child_is_slot1", j == 1, f"child slot {j}")
        got = (int(P2[gc.ROW_FACE][j]), int(P2[gc.ROW_PU][j]), int(P2[gc.ROW_PV][j]),
               int(P2[gc.ROW_VU].view(np.int32)[j]), int(P2[gc.ROW_VV].view(np.int32)[j]))
        want = (int(cf[0]), int(cu[0]), int(cv[0]), 0, 0)
        check("T9b child_place", got == want, f"got {got}, want {want}")
        ep = 3 * Q - (3 * Q) // 2
        check("T9b parent_energy", int(P2[gc.ROW_E][0]) == ep,
              f"parent e={int(P2[gc.ROW_E][0])}, want {ep}")
        check("T9b child_energy", int(P2[gc.ROW_E][j]) == (3 * Q) // 2,
              f"child e={int(P2[gc.ROW_E][j])}, want {(3 * Q) // 2}")


def part_T9c_ledger():
    g = gc.CpuGlobe(small())
    births = 0
    deaths = 0
    ok_err = True
    ok_ovf = True
    for _ in range(300):
        Lg = g.step()
        births += int(Lg["births"])
        deaths += int(Lg["deaths"])
        if int(Lg["error"]) != 0:
            ok_err = False
        if bool(Lg["overflow"]):
            ok_ovf = False
    check("T9c ledger_error_zero", ok_err, "some step had error != 0")
    check("T9c no_overflow", ok_ovf, "some step overflowed")
    check("T9c births_positive", births > 0, f"total births {births}")
    check("T9c deaths_positive", deaths > 0, f"total deaths {deaths}")
    n = g.n_alive()
    check("T9c n_alive_positive", n > 0, f"n_alive={n}")
    P = g.get_parts()
    F = g.p.F
    ALIVE = P[gc.ROW_ALIVE]
    FACE = P[gc.ROW_FACE]
    per = [int(np.count_nonzero((ALIVE == 1) & (FACE == f))) for f in range(6)]
    print(f"info T9c final_n_alive={n} births={births} deaths={deaths} per_face={per}")


def part_T9d_determinism():
    g1 = gc.CpuGlobe(small())
    g2 = gc.CpuGlobe(small())
    ok = True
    for _ in range(50):
        L1 = g1.step()
        L2 = g2.step()
        if not (L1 == L2
                and np.array_equal(g1.get_parts(), g2.get_parts())
                and np.array_equal(g1.get_field(), g2.get_field())):
            ok = False
            break
    check("T9d determinism", ok, "the two runs diverged")


def part_T10a_field():
    import globe_gpu as gq
    p = small(n0=0)
    cpu = gc.CpuGlobe(p)
    gpu = gq.GpuGlobe(p, geom=cpu.geom)
    ok = True
    reason = ""
    for t in range(100):
        Lc = cpu.step()
        Lg = gpu.step()
        Lg = {k: v for k, v in Lg.items() if k not in ('n_split', 'n_free', 'forest', 'poison_out', 'births_a', 'births_b', 'harm_out', 'toxused_out', 'made_out', 'tolcost')}   # spec LS1: GPU-only counters; spec FC: forest totals; spec PZ: poison + per-family births (GPU-only); spec SA: toxin totals (GPU-only)
        if Lc != Lg:
            keys = sorted(set(Lc) | set(Lg))
            diff = [k for k in keys if Lc.get(k) != Lg.get(k)]
            ok = False
            reason = f"step {t}: ledger keys differ {diff}"
            break
        Fc = cpu.get_field()
        Fg = gpu.get_field()
        if not np.array_equal(Fc, Fg):
            idx = np.argwhere(Fc != Fg)
            c, sq = int(idx[0][0]), int(idx[0][1])
            ok = False
            reason = f"step {t}: first differing field index (c={c}, sq={sq})"
            break
    check("T10a field", ok, reason)


def part_T10_full():
    import globe_gpu as gq
    for beam in (1, 8):
        p = small(sun_beam=beam)
        cpu = gc.CpuGlobe(p)
        gpu = gq.GpuGlobe(p, geom=cpu.geom)
        ok = True
        reason = ""
        for t in range(200):
            Lc = cpu.step()
            Lg = gpu.step()
            Lg = {k: v for k, v in Lg.items() if k not in ('n_split', 'n_free', 'forest', 'poison_out', 'births_a', 'births_b', 'harm_out', 'toxused_out', 'made_out', 'tolcost')}   # spec LS1: GPU-only counters; spec FC: forest totals; spec PZ: poison + per-family births (GPU-only); spec SA: toxin totals (GPU-only)
            if Lc != Lg:
                keys = sorted(set(Lc) | set(Lg))
                diff = [k for k in keys if Lc.get(k) != Lg.get(k)]
                ok = False
                reason = f"beam {beam}, step {t}: ledger keys differ {diff}"
                break
            if not np.array_equal(cpu.get_parts(), gpu.get_parts()):
                bad = np.argwhere(cpu.get_parts() != gpu.get_parts())
                r, s = int(bad[0][0]), int(bad[0][1])
                ok = False
                reason = f"beam {beam}, step {t}: parts differ, first row {r} slot {s}"
                break
            if not np.array_equal(cpu.get_field(), gpu.get_field()):
                idx = np.argwhere(cpu.get_field() != gpu.get_field())
                c, sq = int(idx[0][0]), int(idx[0][1])
                ok = False
                reason = f"beam {beam}, step {t}: first differing field index (c={c}, sq={sq})"
                break
        check(f"T10 full beam={beam}", ok, reason)


def part_T11_determinism():
    import globe_gpu as gq
    g1 = gq.GpuGlobe(small())
    g2 = gq.GpuGlobe(small(), geom=g1.geom)
    ok = True
    reason = ""
    for t in range(100):
        L1 = g1.step()
        L2 = g2.step()
        if not (L1 == L2
                and np.array_equal(g1.get_parts(), g2.get_parts())
                and np.array_equal(g1.get_field(), g2.get_field())):
            ok = False
            reason = f"the two runs diverged at step {t}"
            break
    check("T11 determinism", ok, reason)


def part_T12_crossing():
    import globe_gpu as gq
    p = small(n0=0, capacity=2000, sun_total=0.0, decay=0.0, absorb_r=0.0,
             write_frac=0.0, c_basal=0.0, c_move=0.0, v_damp=1.0,
             taxis_gain=0.0, noise=1.0, split_at=1000.0)
    P = gc.blank_parts(p)
    L = p.L
    for j in range(2000):
        f = j % 6
        c = (j // 6) % 4
        k = (j % 50) * 1000
        u = L - 1 - k if c in (0, 1) else k
        v = L - 1 - k if c in (0, 2) else k
        vu = 46000 if c in (0, 1) else -46000
        vv = 46000 if c in (0, 2) else -46000
        gc.put_creature(P, p, j, f, u, v, Q, A0, A0, vu, vv)
    cpu = gc.CpuGlobe(p)
    gpu = gq.GpuGlobe(p, geom=cpu.geom)
    cpu.set_parts(P.copy())
    gpu.set_parts(P.copy())
    ok = True
    reason = ""
    for t in range(100):
        cpu.step()
        gpu.step()
        bad = None
        for cls, g in (("cpu", cpu), ("gpu", gpu)):
            P2 = g.get_parts()
            alive = P2[gc.ROW_ALIVE] == 1
            badmask = alive & ((P2[gc.ROW_PU] >= L) | (P2[gc.ROW_PV] >= L)
                               | (P2[gc.ROW_FACE] > 5))
            if np.any(badmask):
                bad = (cls, int(np.flatnonzero(badmask)[0]))
                break
        if bad:
            ok = False
            reason = f"step {t}: {bad[0]} out of range, first bad slot {bad[1]}"
            break
        if not np.array_equal(gpu.get_parts(), cpu.get_parts()):
            idx = np.argwhere(cpu.get_parts() != gpu.get_parts())
            r, s = int(idx[0][0]), int(idx[0][1])
            ok = False
            reason = f"step {t}: parts differ, first row {r} slot {s}"
            break
    check("T12 crossing stress", ok, reason)


PARTS = [
    ("T7_diffusion", part_T7_diffusion),
    ("T8_sun", part_T8_sun),
    ("T9a_crossing", part_T9a_crossing),
    ("T9b_birth", part_T9b_birth),
    ("T9c_ledger", part_T9c_ledger),
    ("T9d_determinism", part_T9d_determinism),
    ("T10a_field", part_T10a_field),
    ("T10_full", part_T10_full),
    ("T11_determinism", part_T11_determinism),
    ("T12_crossing", part_T12_crossing),
]


def main():
    for name, fn in PARTS:
        t0 = time.perf_counter()
        try:
            fn()
        except Exception as e:
            check(name, False, f"{type(e).__name__}: {e}")
        print(f"time {name} {time.perf_counter() - t0:.1f}s")
    print("ALL TESTS PASSED" if FAILS == 0 else f"FAILS: {FAILS}")
    sys.exit(0 if FAILS == 0 else 1)


if __name__ == "__main__":
    main()
