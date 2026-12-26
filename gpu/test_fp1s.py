# test_fp1s.py -- proof for spec FP1 part S (sense table + sunlight layer + weather hook). Run from gpu/:
#     python -B test_fp1s.py        -> last line: FP1S OK n/n
# TEST LIST: proofwork/spec-FP1.txt 'PART S INTERFACE'. Reference fingerprints: proofwork/fp1s_reference.py run on a
# pre-FP1 copy of gpu/ (12/13 10:58 AM, repeat-run identical).
import json
import os
import sys
import tempfile
import kin_tmp; kin_tmp.use()

import numpy as np
import globe_cpu as gc
import globe_gpu as gq
import field_cpu as fc
import world_cpu as wc
import savegame
import senses

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "proofwork"))
import fp1s_reference as ref   # noqa: E402

PRE_FP1 = {
    "plain": {"abs_error": 0, "family": "5e07bbe07b5906475c7757368c876f1cac9aba2bc12b850869b2f0258ecc21c4",
              "field": "5617928a6c531f2c1f73156a585835c139a64d407933d656c4f82c85e9978805",
              "parts": "71a68ec462bc1bc8ca2c9892d9a3d3a4fd515c8dca6d583e6e8c931565be446c", "sun_in": 1887064864518},
    "s1": {"abs_error": 0, "bx": "0a566b38a8c85003370841008f5c678ac3d02a69ec9ebe2ae5781121c509c1b4",
           "family": "563cdb856023b1ee6ce7657117db4e613e2963cdf7bedb0697515e41670dd691",
           "field": "a735f44b51467f181ac47c1f8966dd77c06b9261da40e1752f09867d515095a8",
           "out": "fd92d485779bf0229bc36004825cd71975f1a35dcdcbfc548109fcc8591984fc",
           "parts": "d618c65bd47b8053b9d3231c1930235bdcaee6af3b830f5f92c0b6e93cc330c0", "sun_in": 1887064864518},
    "s2knobs": {"abs_error": 0, "bx": "58b3c896fdac2b8c93d3bc8bee2ba18a0a49f0b1c61f4159bf25a12d94c35e8b",
                "family": "bb7db74bf3bc3cdaa5f4fa6a8003adb3421acca6e7287c8d21ecfb67cab115a8",
                "field": "86b14fa8dbf3b71e27983a95d748c41a69da0a9623f9633c0f4d852fd0e1459d",
                "out": "bb16d4cac46a663214b48c5aacc38f3e0d4e46f1b2eec35a55288fc017effa08",
                "parts": "380b644c1f9aa58a4d9fbc36af54c5293e0457a70321fef2c417489e958d99e4", "sun_in": 1887064864518},
}

ALL_KINDS = ("0 noise size=127; 5 noise size=60 salt=77; 3 const value=-90; 1 slope_u food shift=10; "
             "2 slope_v food shift=10 scramble=1; 8 rel_u food scale=64 floor=4096; "
             "9 rel_v detritus scale=64 floor=1000 scramble=1 salt=555; 10 level food shift=14; "
             "11 level light shift=10; 12 energy at_split=4; 13 slope_u light shift=6; 14 level ch2 shift=13; "
             "63 rel_u light scale=40 floor=1")
RESULTS = []


def fail(msg):
    print("FAIL " + msg)
    sys.exit(1)


def ok(name, msg):
    RESULTS.append(name)
    print(f"OK {name} {msg}")


def world(**kw):
    base = dict(N=32, F=4, n0=3000, capacity=20000, seed=7, sun_total=6000.0, brains=1, brain_H=16)
    base.update(kw)
    return gq.GpuGlobe(gc.GlobeParams(**base))


def half_step(w):
    """Field step + the particle passes up to and including b_senses: the exact state the senses read."""
    t = w.t
    w.fld.step(t, w.K)
    key = fc.step_key(w.p.seed, t)
    w._write_pstep(key, t)
    enc = w.device.create_command_encoder()
    enc.clear_buffer(w.ptot_buf)
    bg = w.bg[w.fld.cur]
    cp = enc.begin_compute_pass()
    for name in ("p_demand", "p_grant", "p_apply", "p_write", "b_senses"):
        cp.set_pipeline(w.pipe[name])
        cp.set_bind_group(0, bg)
        cp.dispatch_workgroups(w.pgx, w.pgy, 1)
    cp.end()
    w.device.queue.submit([enc.finish()])
    X = np.frombuffer(w.queue.read_buffer(w.brains.X), np.int32).reshape(w.p.capacity, 64).copy()
    return key, w.get_parts(), w.get_field(), w.light(), X


def h3(cap, key, salt):
    return wc.hash3(np.arange(cap), key, salt).astype(np.int64)


def expected(w, key, P, F, light):
    """numpy reference of every table row (spec FP1 PART S INTERFACE 'maths')."""
    cap, N = w.p.capacity, w.p.N
    nbr = w.geom["nbr"].reshape(-1).astype(np.int64)
    X = np.zeros((cap, 64), np.int64)
    alive = P[gc.ROW_ALIVE] == 1
    sq = (P[gc.ROW_FACE].astype(np.int64) * N * N + (P[gc.ROW_PU].astype(np.int64) >> 16) * N
          + (P[gc.ROW_PV].astype(np.int64) >> 16))
    sq = np.where(alive, sq, 0)

    def layer(code):
        return light.astype(np.int64) if code == senses.LIGHT else F[code].astype(np.int64)

    for slot, code, lay, flags, a, b, wl in senses.parse(w.p.brain_table or senses.default_text(w.p), w.p.F):
        if code == 1:
            v = ((h3(cap, key, b) % 255) - 127) * a
            v = np.sign(v) * (np.abs(v) // 127)          # i32 / cuts toward zero
        elif code == 2:
            v = np.full(cap, a - (1 << 32) if a >= 1 << 31 else a, np.int64)
        else:
            L = layer(lay)
            if code in (3, 4):
                d0 = (flags & 1) * 2
                d = L[nbr[sq * 4 + d0]] - L[nbr[sq * 4 + d0 + 1]]
                if code == 3:
                    v = np.sign(d) * np.minimum(np.abs(d) >> a, 127)
                    salt = b
                else:
                    num, den = d * a, L[sq] + b
                    v = np.clip(np.sign(num) * (np.abs(num) // den), -127, 127)
                    salt = wl
                if flags & 2:
                    v = np.where(h3(cap, key, salt) & 1 == 1, -np.abs(v), np.abs(v))
            elif code == 5:
                v = np.minimum(L[sq] >> a, 127)
            else:
                v = np.minimum(P[gc.ROW_E].astype(np.int64) * a // w.p.split_q, 127)
            v = np.where(alive, v, 0)
        X[:, slot] = v
    return X


def t1_t2():
    got = ref.fingerprints()
    for name in PRE_FP1:
        if got[name] != PRE_FP1[name]:
            fail(f"T1 world '{name}': default sense table differs from pre-FP1: {json.dumps(got[name])}")
    ok("T1", "default table == pre-FP1 fingerprints (3 worlds: parts, field, family, senses, outputs, sun, ledger)")
    old = dict(ref.WORLDS)
    try:
        for name, kw in old.items():
            p = gc.GlobeParams(**kw)
            spelled = dict(kw, brain_senses=0, brain_noise=127, brain_const=0, sense_shift=10,
                           brain_table=senses.default_text(p))
            ref.WORLDS = {name: spelled}
            if ref.fingerprints()[name] != PRE_FP1[name]:
                fail(f"T2 world '{name}': today's rows written out as a table differ from pre-FP1")
    finally:
        ref.WORLDS = old
    ok("T2", "today's rows WRITTEN OUT as brain_table == the same fingerprints (3 worlds)")


def t3():
    checked = 0
    dead = 0
    for steps, seed in ((20, 7), (2400, 9)):   # step 20: slots still free (brain worlds fill fast)
        w = world(seed=seed, capacity=150000, brain_table=ALL_KINDS)
        for _ in range(steps):
            w.step()
        key, P, F, light, X = half_step(w)
        E = expected(w, key, P, F, light)
        bad = np.argwhere(X != E)
        if bad.size:
            k, s = bad[0]
            fail(f"T3 step {steps} slot {k} input {s}: GPU {X[k, s]} reference {E[k, s]} ({len(bad)} differ)")
        alive = P[gc.ROW_ALIVE] == 1
        # the check can fail only if the senses are not all 0 / all 127 (state 1; at step 2400 today's absolute
        # food slope is 99% saturated = the S1b finding the relative slope answers, so state 2 is equality only)
        for slot in ((1, 2, 8, 9, 10, 12, 14) if steps == 20 else (8, 9)):   # energy > 32x split, ch2 piles up by then (E1)
            col = np.abs(X[alive, slot])
            if not (col > 0).mean() > 0.05 or (col == 127).mean() > 0.95:
                fail(f"T3 step {steps}: input {slot} is degenerate (nonzero {(col > 0).mean():.2f}, "
                     f"saturated {(col == 127).mean():.2f}): the reference check would be weak")
        if steps == 20 and not (np.abs(X[alive, 11]) > 0).mean() > 0.05:
            fail("T3: light level never nonzero at step 20 (day side expected)")
        if np.any(X[~alive][:, [1, 2, 8, 9, 10, 11, 12, 13, 14, 63]] != 0):
            fail("T3: a dead slot has a nonzero sensing input")
        checked += int(alive.sum())
        dead += int((~alive).sum())
    if dead < 1000:
        fail(f"T3 only {dead} dead slots seen: the dead-slot check would be weak")
    ok("T3", f"13 rows of 6 kinds == numpy reference, every slot (2 states, {checked} living creatures; dead slots 0, {dead} checked)")


def t4():
    w = world(brains=0, seed=1)
    for _ in range(150):
        L = w.step()
    sv = gc.sun_vector(w.p, w.t - 1)
    want = gc.sun_light(w.p, w.geom, w.K, sv)
    lt = w.light()
    if not np.array_equal(lt.astype(np.uint64), want):
        fail(f"T4 light buffer != CPU sun_light ({int((lt != want).sum())} squares differ)")
    if int(lt.astype(np.uint64).sum()) != int(L["sun_in"]) or not (0.3 < (lt == 0).mean() < 0.7):
        fail("T4 light sum != ledger sun_in, or the dark side is not ~half the planet")
    m = np.where(np.arange(w.p.S) % 2 == 0, 0, 32768).astype(np.uint32)
    w.set_light_mult(m)
    L = w.step()
    want = (gc.sun_light(w.p, w.geom, w.K, gc.sun_vector(w.p, w.t - 1)) * m.astype(np.uint64)) >> np.uint64(16)
    lt = w.light()
    if not np.array_equal(lt.astype(np.uint64), want) or int(want.sum()) != int(L["sun_in"]) or L["error"] != 0:
        fail("T4 with the multiplier (0 / half): light, sun_in or ledger wrong")
    if not np.array_equal(w.light_mult(), m):
        fail("T4 light_mult() does not read back what was set")
    ref_w = gq.GpuGlobe(gc.GlobeParams(**ref.WORLDS["plain"]))
    ref_w.set_light_mult(np.full(ref_w.p.S, 65536, np.uint32))
    for _ in range(300):
        ref_w.step()
    if ref.sha(ref_w.get_parts()) != PRE_FP1["plain"]["parts"]:
        fail("T4 an explicit all-1.0 multiplier changed the world")
    for bad in (np.full(w.p.S, 16 * 65536 + 1, np.uint32), np.zeros(w.p.S - 1, np.uint32)):
        try:
            w.set_light_mult(bad)
            fail("T4 set_light_mult accepted a bad array")
        except AssertionError:
            pass
    ok("T4", "light layer == CPU sun per square (sum == sun_in, dark half 0); multiplier 0 / 0.5 exact + ledger 0; "
             "explicit 1.0 == pre-FP1; bad multipliers refused")


def t5():
    p = gc.GlobeParams(N=16, F=4, n0=10, capacity=100)
    bad = ["0 noise; 0 const value=1", "64 noise", "x noise", "1 smell food", "1 slope_u", "1 slope_u sky",
           "1 slope_u food bogus=2", "1 rel_u food scale=10 floor=0", "1 rel_u food floor=5", "1 level trees",
           "1 level crowd", "1 slope_u ch4", "1 const", "1 const value=200", "1 noise size=1.5",
           "; ".join(f"{k} noise" for k in range(33))]
    for text in bad:
        try:
            senses.parse(text, 4)
            fail(f"T5 parser accepted '{text[:60]}'")
        except ValueError:
            pass
    good = senses.parse("  4 SLOPE_U Food shift=3 ;; 5 level LIGHT ;7 energy ", 4)
    if [r[:4] for r in good] != [(4, 3, 0, 0), (5, 5, senses.LIGHT, 0), (7, 6, 0, 0)]:
        fail(f"T5 spacing / case variants parsed wrong: {good}")
    for kw in (dict(brain_senses=1), dict(brain_noise=3), dict(brain_const=1), dict(sense_shift=9)):
        try:
            senses.rows(gc.GlobeParams(N=16, F=4, n0=10, capacity=100, brain_table="0 noise", **kw))
            fail(f"T5 a table together with {kw} was accepted")
        except ValueError:
            pass
    arr, n = senses.rows(p)
    if n != 2 or arr.shape != (32, 4):
        fail("T5 default rows of a brainless world wrong")
    ok("T5", f"parser refuses {len(bad)} bad tables + 4 table/old-knob mixes; documented variants accepted")


def t6():
    try:
        gc.CpuGlobe(gc.GlobeParams(N=16, F=4, n0=10, capacity=100, brain_table="0 noise"))
        fail("T6 the CPU world accepted a sense table")
    except ValueError:
        pass
    ok("T6", "CpuGlobe refuses a sense table (GPU-only)")


def t7():
    tmp = tempfile.mkdtemp()
    w = world(n0=500, capacity=4000, N=16, brain_table=ALL_KINDS)
    for _ in range(20):
        w.step()
    path = os.path.join(tmp, "t.kin")
    savegame.save(w, path)
    w2, _ = savegame.load(path, "gpu")
    if w2.p.brain_table != ALL_KINDS:
        fail("T7 brain_table lost in a save")
    w.step()
    w2.step()
    if not (np.array_equal(w.get_parts(), w2.get_parts()) and np.array_equal(w.last_outputs(), w2.last_outputs())):
        fail("T7 a loaded table world steps differently")
    v = world(n0=500, capacity=4000, N=16, brain_senses=1)
    for _ in range(20):
        v.step()
    savegame.save(v, path)
    with np.load(path) as z:
        d = {k: z[k] for k in z.files}
    st = json.loads(str(d["settings"]))
    del st["brain_table"]
    d["settings"] = np.array(json.dumps(st))
    old = os.path.join(tmp, "old.kin")
    with open(old, "wb") as fh:
        np.savez_compressed(fh, **d)
    v2, _ = savegame.load(old, "gpu")
    v.step()
    v2.step()
    if v2.p.brain_table != "" or not np.array_equal(v.get_parts(), v2.get_parts()):
        fail("T7 a pre-FP1 save (no brain_table key) did not load as today")
    ok("T7", "save/load keeps the table and steps identically; a pre-FP1 save loads with '' and steps identically")


if __name__ == "__main__":
    t5()
    t6()
    t1_t2()
    t3()
    t4()
    t7()
    print(f"FP1S OK {len(RESULTS)}/7")
