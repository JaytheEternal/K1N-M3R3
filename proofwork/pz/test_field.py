# test_field.py -- fixed tests for SPEC-M3-field-gpu.md (section 7).
# Plain Python 3.13 + numpy, no pytest. field_cpu is imported at the top;
# field_gpu is imported ONLY inside the GPU parts.

import argparse
import sys
import time

import numpy as np

import field_cpu as fc

FAILS = 0


def check(name, ok, reason=""):
    global FAILS
    if ok:
        print(f"PASS {name}")
    else:
        print(f"FAIL {name}: {reason}")
        FAILS += 1


def small(**kw):
    return fc.FieldParams(G=32, F=4, sun_sigma=3.0, sun_radius=8.0, **kw)


# ---------------------------------------------------------------- parts 1-8 (CPU)

def part_stamps():
    p = small()
    st = fc.make_stamps(p)
    check("stamps.shape", st.shape == (64, 19, 19), f"got {st.shape}")
    check("stamps.dtype", st.dtype == np.uint32, f"got {st.dtype}")
    sums = st.astype(np.int64).sum(axis=(1, 2))
    check("stamps.sum_equals_Sq", all(int(s) == int(p.S_q) for s in sums),
          f"got sums {sums.tolist()[:4]}... want {int(p.S_q)}")
    bad = None
    for phx in range(p.P):
        for phy in range(p.P):
            i, j = np.unravel_index(int(st[phx * p.P + phy].argmax()), (p.W, p.W))
            if not (i == p.R and j == p.R):
                bad = (phx, phy, int(i), int(j))
                break
        if bad:
            break
    check("stamps.argmax_at_center", bad is None,
          f"phase ({bad[0]},{bad[1]}) argmax at ({bad[2]},{bad[3]})" if bad else "")


def part_pcg():
    h = fc.pcg(np.arange(1000))
    check("pcg.all_below_2p32", bool(np.all(h < np.uint64(2**32))), "values >= 2**32")
    uniq = len(set(h.tolist()))
    check("pcg.all_unique", uniq == 1000, f"got {uniq} unique of 1000")
    check("pcg.deterministic", np.array_equal(h, fc.pcg(np.arange(1000))),
          "second call differs")


def part_sun_key():
    p = small()
    bad = None
    for t in range(700):
        ix0, iy0, phase = fc.sun_cell(p, t)
        if not (0 <= ix0 < p.G and 0 <= iy0 < p.G and 0 <= phase < p.P * p.P):
            bad = (t, int(ix0), int(iy0), int(phase))
            break
    check("sun_key.cells_in_range", bad is None,
          f"t={bad[0]} -> ix0={bad[1]}, iy0={bad[2]}, phase={bad[3]}" if bad else "")
    keys = [fc.step_key(1, t) for t in range(700)]
    check("sun_key.keys_unique", len(set(keys)) == 700,
          f"got {len(set(keys))} unique of 700")


def part_cpu_reset():
    c = fc.CpuField(small())
    check("cpu_reset.total", c.total() == 4 * 32 * 32 * c.p.init_q,
          f"got {c.total()}, want {4 * 32 * 32 * c.p.init_q}")
    f = c.get_field()
    check("cpu_reset.field_dtype_shape",
          f.dtype == np.uint32 and f.shape == (4, 32, 32),
          f"got dtype={f.dtype} shape={f.shape}")


def part_cpu_ledger():
    c = fc.CpuField(small())
    p = c.p
    bad = None
    for i in range(300):
        L = c.step()
        if (L["error"] != 0 or L["overflow"] is True
                or L["sun_in"] != p.S_q or L["t"] != i):
            bad = (i, dict(L))
            break
    check("cpu_ledger.300_steps_clean", bad is None,
          f"step {bad[0]}: {bad[1]}" if bad else "")


def part_cpu_diffuse():
    p = small(sun_S=0.0, decay=0.0, field_init=0.0)
    c = fc.CpuField(p)
    a = np.zeros((4, 32, 32), dtype=np.uint32)
    a[2, 5, 7] = 1000000
    c.set_field(a)
    c.step()
    f = c.get_field()
    check("cpu_diffuse.center_599976", int(f[2, 5, 7]) == 599976,
          f"got {int(f[2, 5, 7])}")
    nbr_ok = (int(f[2, 4, 7]) == 100006 and int(f[2, 6, 7]) == 100006
              and int(f[2, 5, 6]) == 100006 and int(f[2, 5, 8]) == 100006)
    check("cpu_diffuse.neighbors_100006", nbr_ok,
          f"got {int(f[2,4,7])},{int(f[2,6,7])},{int(f[2,5,6])},{int(f[2,5,8])}")
    ch_ok = (not np.any(f[0] != 0) and not np.any(f[1] != 0) and not np.any(f[3] != 0))
    check("cpu_diffuse.channels_0_1_3_zero", ch_ok, "nonzero cell in another channel")
    total_ok = True
    for i in range(50):
        c.step()
        if c.total() != 1000000:
            total_ok = False
            break
    check("cpu_diffuse.total_1000000_x50", total_ok,
          f"total after step {i + 1}: {c.total()}")


def part_cpu_decay():
    p = fc.FieldParams(G=64, F=4, D=0.0, sun_S=0.0, sun_sigma=3.0, sun_radius=8.0)
    c = fc.CpuField(p)
    check("cpu_decay.init_q_10486", p.init_q == 10486, f"init_q={p.init_q}")
    L = c.step()
    f = c.get_field()
    fi = f.astype(np.int64)
    ok = np.all((fi == p.init_q - 10) | (fi == p.init_q - 11))
    check("cpu_decay.cells_init_q_minus_10_or_11", bool(ok), "cells outside {init_q-10, init_q-11}")
    diff = abs(L["decay_out"] - L["total_before"] * p.dk / 2**32)
    check("cpu_decay.decay_out_close", diff < 2000, f"diff={diff}")
    check("cpu_decay.error_zero", L["error"] == 0, f"error={L['error']}")


def part_cpu_overflow():
    p = small()
    c = fc.CpuField(p)
    ix0, iy0, _ = fc.sun_cell(p, 0)
    a = c.get_field()
    a[0, ix0, iy0] = 2**32 - 10
    c.set_field(a)
    L = c.step()
    check("cpu_overflow.flag_true", L["overflow"] is True, f"overflow={L['overflow']!r}")


# ---------------------------------------------------------------- parts 9-15 (GPU)

def part_gpu_hash():
    from field_gpu import GpuField
    g = GpuField(small())
    h = g.hash_check(123456789)
    want = fc.pcg(np.arange(4 * 32 * 32, dtype=np.uint64) ^ np.uint64(123456789))
    check("gpu_hash.matches_pcg", np.array_equal(h.astype(np.uint64), want),
          f"len={len(h)}")
    print(f"gpu_hash device: {g.device_name}")


def part_gpu_equals_cpu():
    from field_gpu import GpuField
    p = small()
    c = fc.CpuField(p)
    g = GpuField(p)
    bad = None
    for i in range(200):
        Lc = c.step()
        Lg = g.step()
        if Lc != Lg or not np.array_equal(g.get_field(), c.get_field()):
            bad = i
            break
    check("gpu_equals_cpu.200_steps", bad is None,
          f"first differing step: {bad}" if bad is not None else "")


def part_gpu_ledger():
    from field_gpu import GpuField
    g = GpuField(small())
    p = g.p
    bad = None
    for i in range(200):
        L = g.step()
        if L["error"] != 0 or L["overflow"] is True or L["sun_in"] != p.S_q:
            bad = i
            break
    check("gpu_ledger.200_steps_clean", bad is None,
          f"step {bad}" if bad is not None else "")


def part_gpu_determinism():
    from field_gpu import GpuField
    g1 = GpuField(small())
    g2 = GpuField(small())
    ledgers1, ledgers2 = [], []
    for i in range(100):
        ledgers1.append(g1.step())
        ledgers2.append(g2.step())
    check("gpu_determinism.ledgers_identical", ledgers1 == ledgers2,
          "ledger lists differ")
    check("gpu_determinism.fields_identical",
          np.array_equal(g1.get_field(), g2.get_field()), "final fields differ")


def part_gpu_roundtrip():
    from field_gpu import GpuField
    g = GpuField(small())
    a = np.random.default_rng(3).integers(0, 2**20, (4, 32, 32)).astype(np.uint32)
    g.set_field(a)
    check("gpu_roundtrip.get_field_matches", np.array_equal(g.get_field(), a),
          "get_field differs after set_field")
    check("gpu_roundtrip.total_matches", g.total() == int(a.sum(dtype=np.uint64)),
          f"total={g.total()}, want {int(a.sum(dtype=np.uint64))}")


def part_gpu_big_2d():
    from field_gpu import GpuField
    p = fc.FieldParams(G=2048, F=4)
    a = np.random.default_rng(4).integers(0, 2**24, (4, 2048, 2048)).astype(np.uint32)
    c = fc.CpuField(p)
    g = GpuField(p)
    c.set_field(a)
    g.set_field(a)
    Lc = Lg = None
    for i in range(2):
        Lc = c.step()
        Lg = g.step()
    check("gpu_big_2d.ledgers_equal", Lc == Lg, "ledgers differ after 2 steps")
    check("gpu_big_2d.fields_equal", np.array_equal(g.get_field(), c.get_field()),
          "fields differ after 2 steps")


def part_gpu_overflow():
    from field_gpu import GpuField
    p = small()
    g = GpuField(p)
    ix0, iy0, _ = fc.sun_cell(p, 0)
    a = g.get_field()
    a[0, ix0, iy0] = 2**32 - 10
    g.set_field(a)
    L = g.step()
    check("gpu_overflow.flag_true", L["overflow"] is True, f"overflow={L['overflow']!r}")


def part_perf():
    from field_gpu import GpuField
    p = fc.FieldParams(G=1024, F=32)
    g = GpuField(p)
    for i in range(5):
        g.step()
    t0 = time.perf_counter()
    n = 200
    errs_ok = True
    for i in range(n):
        L = g.step()
        if L["error"] != 0:
            errs_ok = False
    dt = time.perf_counter() - t0
    steps_per_s = (n / dt) if dt > 0 else 0.0
    print(f"perf: {steps_per_s:.1f} steps/s, {p.F * p.G * p.G} cells, device {g.device_name}")
    check("perf.ledger_errors_zero", errs_ok, "some ledger error != 0")


PARTS = [
    ("1 stamps", part_stamps),
    ("2 pcg", part_pcg),
    ("3 sun_key", part_sun_key),
    ("4 cpu_reset", part_cpu_reset),
    ("5 cpu_ledger", part_cpu_ledger),
    ("6 cpu_diffuse", part_cpu_diffuse),
    ("7 cpu_decay", part_cpu_decay),
    ("8 cpu_overflow", part_cpu_overflow),
    ("9 gpu_hash", part_gpu_hash),
    ("10 gpu_equals_cpu", part_gpu_equals_cpu),
    ("11 gpu_ledger", part_gpu_ledger),
    ("12 gpu_determinism", part_gpu_determinism),
    ("13 gpu_roundtrip", part_gpu_roundtrip),
    ("14 gpu_big_2d", part_gpu_big_2d),
    ("15 gpu_overflow", part_gpu_overflow),
]


def main():
    ap = argparse.ArgumentParser(description="Fixed M3 field tests")
    ap.add_argument("--cpu", action="store_true", help="run only parts 1-8 (no GPU import)")
    ap.add_argument("--perf", action="store_true", help="also run the perf part")
    args = ap.parse_args()

    parts = PARTS[:8] if args.cpu else PARTS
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
