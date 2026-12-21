# test_world.py -- fixed tests for SPEC-M4-particles-gpu.md (section 7).
# Plain Python 3.13 + numpy, no pytest. field_cpu and world_cpu are imported
# at the top; world_gpu is imported ONLY inside the GPU parts.

import argparse
import math
import sys
import time

import numpy as np

import field_cpu as fc
import world_cpu as wc

FAILS = 0

A0 = [65536, 0, 0, 0]
Q = 2**20


def check(name, ok, reason=""):
    global FAILS
    if ok:
        print(f"PASS {name}")
    else:
        print(f"FAIL {name}: {reason}")
        FAILS += 1


def small(**kw):
    d = dict(G=32, F=4, sun_sigma=3.0, sun_radius=8.0, n0=400, capacity=2048)
    d.update(kw)
    return wc.WorldParams(**d)


def quiet(**kw):
    d = dict(n0=0, D=0.0, decay=0.0, sun_S=0.0, absorb_r=0.0, write_frac=0.0,
             c_basal=0.0, c_move=0.0, noise=0.0, taxis_gain=0.0)
    d.update(kw)
    return small(**d)


def make_unit(cls, params, particles):
    w = cls(params)
    P = wc.blank_parts(params)
    for d in particles:
        wc.put_particle(P, params, d["slot"], d["x"], d["y"], d["e"], d.get("a", A0),
                        d.get("w", A0), d.get("vx", 0), d.get("vy", 0))
    w.set_parts(P)
    return w


def setup_absorb_share(cls):
    return make_unit(cls, quiet(absorb_r=1.0),
                     [{"slot": i, "x": 5 * 65536 + 100, "y": 7 * 65536 + 100, "e": Q}
                      for i in range(100)])


def setup_write(cls):
    return make_unit(cls, quiet(write_frac=0.5),
                     [{"slot": 0, "x": 3 * 65536, "y": 4 * 65536, "e": 1000000,
                       "w": [16384, 16384, 32768, 0]}])


def setup_move(cls):
    return make_unit(cls, quiet(v_damp=1.0),
                     [{"slot": 0, "x": 10, "y": 5 * 65536, "e": Q, "vx": -20, "vy": 3 * 65536},
                      {"slot": 1, "x": 2, "y": 0, "e": Q, "vx": -5, "vy": 0}])


def setup_cost(cls):
    return make_unit(cls, quiet(v_damp=1.0, c_basal=0.01, c_move=0.05),
                     [{"slot": 0, "x": 10 * 65536, "y": 10 * 65536, "e": Q,
                       "vx": 65536, "vy": 0}])


def setup_death(cls):
    return make_unit(cls, quiet(e_death=0.5),
                     [{"slot": 0, "x": 2 * 65536, "y": 3 * 65536, "e": 262144}])


def setup_split(cls):
    return make_unit(cls, quiet(),
                     [{"slot": 0, "x": 10 * 65536, "y": 10 * 65536, "e": 3 * Q}])


def setup_split_order(cls):
    return make_unit(cls, quiet(capacity=16),
                     [{"slot": 0, "x": 10 * 65536, "y": 10 * 65536, "e": Q},
                      {"slot": 2, "x": 10 * 65536, "y": 10 * 65536, "e": 3 * Q},
                      {"slot": 5, "x": 10 * 65536, "y": 10 * 65536, "e": 3 * Q},
                      {"slot": 9, "x": 10 * 65536, "y": 10 * 65536, "e": 3 * Q}])


def setup_full(cls):
    return cls(quiet(n0=50, capacity=50, e_init=3.0))


# ---------------------------------------------------------------- parts 1-16 (CPU)

def part_params():
    p = wc.WorldParams()
    for name, want in [("ar16", 32768), ("wf16", 655), ("tg16", 32768), ("vd16", 58982),
                       ("n16", 6554), ("vmax16", 65536), ("cm16", 3277), ("cb_q", 10486),
                       ("death_q", 1), ("split_q", 2097152), ("e_init_q", 1048576),
                       ("ms16", 3277), ("so16", 32768), ("L", 8388608), ("NROWS", 18)]:
        check(f"params.{name}", getattr(p, name) == want, f"got {getattr(p, name)}")
    fp = p.field_params()
    check("params.field_params_type", isinstance(fp, fc.FieldParams), f"got {type(fp)}")
    check("params.field_params_G", fp.G == 128, f"got {fp.G}")
    check("params.field_params_F", fp.F == 4, f"got {fp.F}")
    check("params.field_params_seed", fp.seed == 1, f"got {fp.seed}")


def part_gauss():
    g = wc.gauss(np.arange(100000), 12345, 1)
    check("gauss.dtype_int64", g.dtype == np.int64, f"got {g.dtype}")
    gf = g.astype(np.float64)
    check("gauss.mean_small", abs(float(gf.mean())) < 0.02 * 65536, f"mean={float(gf.mean())}")
    check("gauss.std_close", abs(float(gf.std()) / 65536 - 1) < 0.02,
          f"std/65536={float(gf.std()) / 65536}")
    check("gauss.min_ge_bound", int(g.min()) >= -227069, f"min={int(g.min())}")
    check("gauss.max_le_bound", int(g.max()) <= 227068, f"max={int(g.max())}")
    g2 = wc.gauss(np.arange(100000), 12345, 1)
    check("gauss.deterministic", np.array_equal(g, g2), "second call differs")


def part_renorm():
    rng = np.random.default_rng(5)
    ok_sum = ok_min = ok_col0 = True
    bad = None
    for F in (2, 4, 32):
        x = rng.integers(0, 100000, (F, 300))
        x[:, 0] = 0
        y = wc.renorm16(x)
        if not np.all(y.sum(axis=0) == 65536):
            ok_sum = False
            bad = (F, "column sums")
        if y.min() < 0:
            ok_min = False
            bad = (F, "negative")
        if not np.all(y[1:, 0] == 65536 // F):
            ok_col0 = False
            bad = (F, "column 0 not uniform")
    check("renorm.columns_sum_65536", ok_sum, f"F={bad[0]}: {bad[1]}" if bad else "")
    check("renorm.no_negatives", ok_min, f"F={bad[0]}: {bad[1]}" if bad else "")
    check("renorm.empty_column_uniform", ok_col0, f"F={bad[0]}: {bad[1]}" if bad else "")


def part_isqrt():
    rng = np.random.default_rng(6)
    v = np.concatenate([
        rng.integers(0, 2**54, 10000).astype(np.int64),
        np.array([k * k for k in range(1000)], dtype=np.int64),
        np.array([k * k - 1 for k in range(1, 1000)], dtype=np.int64),
    ])
    want = np.array([math.isqrt(int(x)) for x in v], dtype=np.int64)
    got = wc.isqrt64(v)
    bad = np.flatnonzero(got != want)
    check("isqrt.matches_math_isqrt", int(bad.size) == 0,
          f"{int(bad.size)} mismatches, first index {int(bad[0]) if bad.size else -1}")


def part_init():
    w = wc.CpuWorld(small())
    p = w.p
    check("init.n_alive_400", w.n_alive() == 400, f"got {w.n_alive()}")
    P = w.get_parts()
    F = p.F
    alive_ok = bool(np.all(P[wc.ROW_ALIVE, :400] == 1) and np.all(P[wc.ROW_ALIVE, 400:] == 0))
    e_ok = bool(np.all(P[wc.ROW_E, :400] == 1048576))
    pos_ok = bool(np.all(P[wc.ROW_PX, :400].astype(np.int64) < p.L)
                  and np.all(P[wc.ROW_PY, :400].astype(np.int64) < p.L))
    v_ok = bool(np.all(P[wc.ROW_VX, :400].view(np.int32) == 0)
                and np.all(P[wc.ROW_VY, :400].view(np.int32) == 0))
    a_ok = bool(np.all(P[wc.ROW_A:wc.ROW_A + F][:, :400].sum(axis=0) == 65536))
    w_ok = bool(np.all(P[wc.row_w(F):wc.row_w(F) + F][:, :400].sum(axis=0) == 65536))
    dead_ok = bool(np.all(P[:, 400:] == 0))
    check("init.alive_flags", alive_ok, "alive rows wrong")
    check("init.e_is_e_init_q", e_ok, "e != 1048576 for alive slots")
    check("init.positions_below_L", pos_ok, "px/py >= L")
    check("init.zero_velocity", v_ok, "vx/vy nonzero")
    check("init.absorb_sums_65536", a_ok, "a column sums != 65536")
    check("init.write_sums_65536", w_ok, "w column sums != 65536")
    check("init.dead_slots_zero", dead_ok, "nonzero rows in dead slots")
    want_total = int(w.get_field().sum(dtype=np.uint64)) + 400 * 1048576
    check("init.total_matches", w.total() == want_total,
          f"total={w.total()}, want {want_total}")


def part_cpu_ledger():
    w = wc.CpuWorld(small())
    bad = None
    births = deaths = 0
    L = None
    for i in range(300):
        L = w.step()
        births += L["births"]
        deaths += L["deaths"]
        if L["error"] != 0 or bool(L["overflow"]):
            bad = i
            break
    check("cpu_ledger.300_steps_clean", bad is None,
          f"step {bad}: {L}" if bad is not None else "")
    print(f"info cpu_ledger: births {births} deaths {deaths}")


def part_absorb_share():
    w = setup_absorb_share(wc.CpuWorld)
    L = w.step()
    P = w.get_parts()
    f = w.get_field()
    e = P[wc.ROW_E]
    F = w.p.F
    gr = P[wc.row_gr(F):wc.row_gr(F) + F]
    check("absorb_share.field_86", int(f[0, 5, 7]) == 86, f"got {int(f[0, 5, 7])}")
    check("absorb_share.e_1048680", bool(np.all(e[:100] == 1048680)), "e != 1048680 somewhere")
    check("absorb_share.gr_104", bool(np.all(gr[0, :100] == 104)), "gr row 0 != 104")
    check("absorb_share.error_zero", L["error"] == 0, f"error={L['error']}")


def part_write():
    w = setup_write(wc.CpuWorld)
    L = w.step()
    f = w.get_field()
    e = w.get_parts()[wc.ROW_E]
    want = [10486 + 125000, 10486 + 125000, 10486 + 250000, 10486]
    got = [int(f[c, 3, 4]) for c in range(4)]
    check("write.field_values", got == want, f"got {got}, want {want}")
    check("write.e_500000", int(e[0]) == 500000, f"got {int(e[0])}")
    check("write.written_500000", L["written"] == 500000, f"got {L['written']}")
    check("write.error_zero", L["error"] == 0, f"error={L['error']}")


def part_move():
    w = setup_move(wc.CpuWorld)
    L = w.step()
    P = w.get_parts()
    vx = P[wc.ROW_VX].view(np.int32)
    vy = P[wc.ROW_VY].view(np.int32)
    check("move.slot0_px_4", int(P[wc.ROW_PX, 0]) == 4, f"got {int(P[wc.ROW_PX, 0])}")
    check("move.slot0_py_393216", int(P[wc.ROW_PY, 0]) == 393216,
          f"got {int(P[wc.ROW_PY, 0])}")
    check("move.slot0_vx_m6", int(vx[0]) == -6, f"got {int(vx[0])}")
    check("move.slot0_vy_65536", int(vy[0]) == 65536, f"got {int(vy[0])}")
    check("move.slot1_px_2097149", int(P[wc.ROW_PX, 1]) == 2097149,
          f"got {int(P[wc.ROW_PX, 1])}")
    check("move.slot1_py_0", int(P[wc.ROW_PY, 1]) == 0, f"got {int(P[wc.ROW_PY, 1])}")
    check("move.slot1_vx_m5", int(vx[1]) == -5, f"got {int(vx[1])}")
    check("move.error_zero", L["error"] == 0, f"error={L['error']}")


def part_cost():
    w = setup_cost(wc.CpuWorld)
    L = w.step()
    e = w.get_parts()[wc.ROW_E]
    check("cost.e_985658", int(e[0]) == 985658, f"got {int(e[0])}")
    check("cost.metabolism_62918", L["metabolism_out"] == 62918,
          f"got {L['metabolism_out']}")
    check("cost.error_zero", L["error"] == 0, f"error={L['error']}")


def part_death():
    w = setup_death(wc.CpuWorld)
    L = w.step()
    P = w.get_parts()
    f = w.get_field()
    check("death.not_alive", int(P[wc.ROW_ALIVE, 0]) == 0, f"got {int(P[wc.ROW_ALIVE, 0])}")
    check("death.e_zero", int(P[wc.ROW_E, 0]) == 0, f"got {int(P[wc.ROW_E, 0])}")
    check("death.detritus_field", int(f[1, 2, 3]) == 10486 + 262144,
          f"got {int(f[1, 2, 3])}")
    check("death.deaths_1", L["deaths"] == 1, f"got {L['deaths']}")
    check("death.detritus_262144", L["detritus"] == 262144, f"got {L['detritus']}")
    check("death.error_zero", L["error"] == 0, f"error={L['error']}")


def part_split():
    w = setup_split(wc.CpuWorld)
    L = w.step()
    P = w.get_parts()
    e = P[wc.ROW_E]
    F = w.p.F
    check("split.n_alive_2", w.n_alive() == 2, f"got {w.n_alive()}")
    check("split.e_halves_1572864", int(e[0]) == 1572864 and int(e[1]) == 1572864,
          f"got {int(e[0])}, {int(e[1])}")
    check("split.child_zero_velocity",
          int(P[wc.ROW_VX, 1].view(np.int32)) == 0
          and int(P[wc.ROW_VY, 1].view(np.int32)) == 0, "child vx/vy nonzero")
    check("split.child_a_sums",
          bool(np.all(P[wc.ROW_A:wc.ROW_A + F][:, 1].sum(axis=0) == 65536)),
          "child a sums != 65536")
    check("split.child_w_sums",
          bool(np.all(P[wc.row_w(F):wc.row_w(F) + F][:, 1].sum(axis=0) == 65536)),
          "child w sums != 65536")
    check("split.births_1", L["births"] == 1, f"got {L['births']}")
    check("split.error_zero", L["error"] == 0, f"error={L['error']}")


def part_split_order():
    w = setup_split_order(wc.CpuWorld)
    L = w.step()
    P = w.get_parts()
    e = P[wc.ROW_E]
    alive = np.flatnonzero(P[wc.ROW_ALIVE] == 1).tolist()
    check("split_order.alive_slots", alive == [0, 1, 2, 3, 4, 5, 9], f"got {alive}")
    check("split_order.child_e_1572864",
          int(e[1]) == 1572864 and int(e[3]) == 1572864 and int(e[4]) == 1572864,
          f"got {int(e[1])}, {int(e[3])}, {int(e[4])}")
    check("split_order.births_3", L["births"] == 3, f"got {L['births']}")


def part_full():
    w = setup_full(wc.CpuWorld)
    L = w.step()
    e = w.get_parts()[wc.ROW_E]
    check("full.n_alive_50", w.n_alive() == 50, f"got {w.n_alive()}")
    check("full.births_0", L["births"] == 0, f"got {L['births']}")
    check("full.all_e_3Q", bool(np.all(e == 3 * Q)), "some e != 3*Q")


def part_cpu_determinism():
    w1 = wc.CpuWorld(small())
    w2 = wc.CpuWorld(small())
    bad = None
    for i in range(50):
        L1 = w1.step()
        L2 = w2.step()
        if (L1 != L2 or not np.array_equal(w1.get_parts(), w2.get_parts())
                or not np.array_equal(w1.get_field(), w2.get_field())):
            bad = i
            break
    check("cpu_determinism.50_steps_identical", bad is None,
          f"first differing step: {bad}" if bad is not None else "")


def part_wrap():
    w = wc.CpuWorld(small())
    p = w.p
    bad = None
    for i in range(200):
        w.step()
        P = w.get_parts()
        alive = P[wc.ROW_ALIVE] == 1
        if not (np.all(P[wc.ROW_PX][alive].astype(np.int64) < p.L)
                and np.all(P[wc.ROW_PY][alive].astype(np.int64) < p.L)):
            bad = i
            break
    check("wrap.positions_below_L", bad is None,
          f"out of range at step {bad}" if bad is not None else "")


# ---------------------------------------------------------------- parts 17-24 (GPU)

def part_gpu_math():
    from world_gpu import GpuWorld
    g = GpuWorld(small())
    (gg, r, q) = g.math_check(987654321)
    cap = 2048
    i = np.arange(cap, dtype=np.uint64)
    g_ref = wc.gauss(np.arange(cap), 987654321, 1)
    n = (fc.pcg(i) << np.uint64(22)) | i
    r_ref = np.array([math.isqrt(int(x)) for x in n], dtype=np.int64)
    d = fc.pcg(i ^ np.uint64(0x5bd1e995)) | np.uint64(1)
    q_ref = (n // d) & np.uint64(fc.M)
    check("gpu_math.gauss_equal", np.array_equal(np.asarray(gg).astype(np.int64), g_ref),
          "gg differs from reference")
    check("gpu_math.isqrt_equal", np.array_equal(np.asarray(r).astype(np.int64), r_ref),
          "r differs from reference")
    check("gpu_math.q_equal", np.array_equal(np.asarray(q).astype(np.uint64), q_ref),
          "q differs from reference")
    print(f"gpu_math device: {g.device_name}")


def part_gpu_equals_cpu():
    from world_gpu import GpuWorld
    p = small()
    c = wc.CpuWorld(p)
    g = GpuWorld(p)
    bad = None
    for i in range(200):
        Lc = c.step()
        Lg = g.step()
        if Lc != Lg:
            bad = (i, "ledger")
            break
        Pc, Pg = c.get_parts(), g.get_parts()
        if not np.array_equal(Pc, Pg):
            rows = np.flatnonzero((Pc != Pg).any(axis=1))
            bad = (i, f"parts row {int(rows[0]) if rows.size else -1}")
            break
        if not np.array_equal(c.get_field(), g.get_field()):
            bad = (i, "field")
            break
    check("gpu_equals_cpu.200_steps", bad is None,
          f"first mismatch at step {bad[0]}: {bad[1]}" if bad is not None else "")


def part_gpu_ledger():
    from world_gpu import GpuWorld
    g = GpuWorld(small())
    bad = None
    for i in range(300):
        L = g.step()
        if L["error"] != 0 or bool(L["overflow"]):
            bad = i
            break
    check("gpu_ledger.300_steps_clean", bad is None, f"step {bad}" if bad is not None else "")


def part_gpu_unit_cases():
    from world_gpu import GpuWorld
    import world_gpu as wg  # noqa: F401 (alias used below for clarity)
    setups = [("absorb_share", setup_absorb_share), ("write", setup_write),
              ("move", setup_move), ("cost", setup_cost), ("death", setup_death),
              ("split", setup_split), ("split_order", setup_split_order),
              ("full", setup_full)]
    for name, setup in setups:
        w_cpu = setup(wc.CpuWorld)
        Lc = w_cpu.step()
        w_gpu = setup(wg.GpuWorld)
        Lg = w_gpu.step()
        check(f"gpu_unit_cases.{name}.ledgers_equal", Lc == Lg, f"cpu={Lc} gpu={Lg}")
        check(f"gpu_unit_cases.{name}.parts_equal",
              np.array_equal(w_cpu.get_parts(), w_gpu.get_parts()), "get_parts differ")
        check(f"gpu_unit_cases.{name}.field_equal",
              np.array_equal(w_cpu.get_field(), w_gpu.get_field()), "get_field differ")


def part_gpu_determinism():
    from world_gpu import GpuWorld
    g1 = GpuWorld(small())
    g2 = GpuWorld(small())
    L1s, L2s = [], []
    for i in range(100):
        L1s.append(g1.step())
        L2s.append(g2.step())
    check("gpu_determinism.ledgers_identical", L1s == L2s, "ledger lists differ")
    check("gpu_determinism.parts_identical", np.array_equal(g1.get_parts(), g2.get_parts()),
          "final parts differ")
    check("gpu_determinism.fields_identical", np.array_equal(g1.get_field(), g2.get_field()),
          "final fields differ")


def part_gpu_roundtrip():
    from world_gpu import GpuWorld
    p = small()
    rng = np.random.default_rng(7)
    g = GpuWorld(p)
    P = rng.integers(0, 2**32, size=(p.NROWS, p.capacity), dtype=np.uint64).astype(np.uint32)
    P[wc.ROW_ALIVE] = rng.integers(0, 2, p.capacity)
    P[wc.ROW_E][P[wc.ROW_ALIVE] == 0] = 0
    field = rng.integers(0, 2**20, size=(p.F, p.G, p.G)).astype(np.uint32)
    g.set_parts(P)
    g.set_field(field)
    check("gpu_roundtrip.parts_roundtrip", np.array_equal(g.get_parts(), P),
          "get_parts differs after set_parts")
    check("gpu_roundtrip.field_roundtrip", np.array_equal(g.get_field(), field),
          "get_field differs after set_field")
    want = (int(field.sum(dtype=np.uint64))
            + int(P[wc.ROW_E][P[wc.ROW_ALIVE] == 1].sum(dtype=np.uint64)))
    check("gpu_roundtrip.total_matches", g.total() == want,
          f"total={g.total()}, want {want}")


def part_gpu_scan_big():
    from world_gpu import GpuWorld
    p = wc.WorldParams(G=64, F=4, sun_sigma=3.0, sun_radius=8.0, n0=60000,
                      capacity=70000, e_init=3.0)
    c = wc.CpuWorld(p)
    g = GpuWorld(p)
    bad = None
    first = None
    for i in range(3):
        Lc = c.step()
        Lg = g.step()
        if i == 0:
            first = Lc
        if (Lc != Lg or not np.array_equal(c.get_parts(), g.get_parts())
                or not np.array_equal(c.get_field(), g.get_field())):
            bad = i
            break
    check("gpu_scan_big.3_steps_equal", bad is None,
          f"first mismatch at step {bad}" if bad is not None else "")
    check("gpu_scan_big.first_step_births_10000", first is not None and first["births"] == 10000,
          f"got {first['births'] if first else None}")


def part_gpu_overflow():
    import world_gpu as wg
    w_cpu = make_unit(wc.CpuWorld, quiet(absorb_r=1.0),
                      [{"slot": 0, "x": 3 * 65536, "y": 3 * 65536, "e": 2**32 - 100}])
    f = w_cpu.get_field()
    f[0, 3, 3] = 1000
    w_cpu.set_field(f)
    Lc = w_cpu.step()
    w_gpu = make_unit(wg.GpuWorld, quiet(absorb_r=1.0),
                      [{"slot": 0, "x": 3 * 65536, "y": 3 * 65536, "e": 2**32 - 100}])
    f = w_gpu.get_field()
    f[0, 3, 3] = 1000
    w_gpu.set_field(f)
    Lg = w_gpu.step()
    check("gpu_overflow.ledgers_equal", Lc == Lg, f"cpu={Lc} gpu={Lg}")
    check("gpu_overflow.overflow_true", Lg["overflow"] is True, f"got {Lg['overflow']!r}")


def part_perf():
    from world_gpu import GpuWorld
    p = wc.WorldParams(G=1024, F=32, n0=262144, capacity=524288)
    g = GpuWorld(p)
    for i in range(5):
        g.step()
    t0 = time.perf_counter()
    n = 100
    errs_ok = True
    n_alive = 0
    for i in range(n):
        L = g.step()
        if L["error"] != 0:
            errs_ok = False
        n_alive = L["n_alive"]
    dt = time.perf_counter() - t0
    steps_per_s = (n / dt) if dt > 0 else 0.0
    print(f"perf: {steps_per_s:.1f} steps/s, {n_alive} alive, {p.F * p.G * p.G} cells, "
          f"device {g.device_name}")
    check("perf.ledger_errors_zero", errs_ok, "some ledger error != 0")


PARTS = [
    ("1 params", part_params),
    ("2 gauss", part_gauss),
    ("3 renorm", part_renorm),
    ("4 isqrt", part_isqrt),
    ("5 init", part_init),
    ("6 cpu_ledger", part_cpu_ledger),
    ("7 absorb_share", part_absorb_share),
    ("8 write", part_write),
    ("9 move", part_move),
    ("10 cost", part_cost),
    ("11 death", part_death),
    ("12 split", part_split),
    ("13 split_order", part_split_order),
    ("14 full", part_full),
    ("15 cpu_determinism", part_cpu_determinism),
    ("16 wrap", part_wrap),
    ("17 gpu_math", part_gpu_math),
    ("18 gpu_equals_cpu", part_gpu_equals_cpu),
    ("19 gpu_ledger", part_gpu_ledger),
    ("20 gpu_unit_cases", part_gpu_unit_cases),
    ("21 gpu_determinism", part_gpu_determinism),
    ("22 gpu_roundtrip", part_gpu_roundtrip),
    ("23 gpu_scan_big", part_gpu_scan_big),
    ("24 gpu_overflow", part_gpu_overflow),
]


def main():
    ap = argparse.ArgumentParser(description="Fixed M4 particle tests")
    ap.add_argument("--cpu", action="store_true", help="run only parts 1-16 (no GPU import)")
    ap.add_argument("--perf", action="store_true", help="also run the perf part")
    args = ap.parse_args()

    parts = PARTS[:16] if args.cpu else PARTS
    for name, fn in parts:
        try:
            fn()
        except Exception as e:
            check(name, False, f"{type(e).__name__}: {e}")
    if args.perf:
        try:
            part_perf()
        except Exception as e:
            check("perf", False, f"{type(e).__name__}: {e}")

    print("ALL TESTS PASSED" if FAILS == 0 else f"FAILS: {FAILS}")
    sys.exit(0 if FAILS == 0 else 1)


if __name__ == "__main__":
    main()
