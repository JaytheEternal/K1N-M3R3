# test_brain_settings.py -- proof for spec LS1 parts P1, B1-B5 (brain settings).
# Written from proofwork/spec-LS1.txt only. Run from gpu/:  python -B test_brain_settings.py   -> last line: BRAIN SETTINGS OK
import argparse
import dataclasses
import glob
import os
import shutil
import subprocess
import sys
import tempfile
import kin_tmp; kin_tmp.use()
import time
import traceback

import numpy as np

import globe_cpu as gc
import globe_gpu
import brain
import savegame
import viewer
import baseline_run
import world_cpu as wc
import field_cpu as fc

SEED = 3
N = 32
CAP = 3000


class Fail(Exception):
    pass


def need(cond, msg):
    if not cond:
        raise Fail(msg)


def sp(**kw):
    base = dict(N=N, F=4, n0=400, capacity=CAP, seed=SEED, sun_total=4000.0, brains=1, brain_H=16)
    base.update(kw)
    return gc.GlobeParams(**base)


def sq_index(P):
    face = P[gc.ROW_FACE].astype(np.int64)
    pu = P[gc.ROW_PU].astype(np.int64)
    pv = P[gc.ROW_PV].astype(np.int64)
    return face * N * N + ((pu >> 16) * N) + (pv >> 16)


def sense(d, s):
    d = np.asarray(d, dtype=np.int64)
    return np.sign(d) * np.minimum(127, np.abs(d) >> s)


def deltas(g, P, F):
    """du, dv (int64) for every slot (garbage-but-defined for dead ones), from channel 0."""
    nbr = g.geom["nbr"].reshape(-1)
    s = sq_index(P)
    du = F[0, nbr[s * 4 + 0]].astype(np.int64) - F[0, nbr[s * 4 + 1]].astype(np.int64)
    dv = F[0, nbr[s * 4 + 2]].astype(np.int64) - F[0, nbr[s * 4 + 3]].astype(np.int64)
    return du, dv


def expected_X(g, P, F, t, senses=0, noise=127, const=0, shift=10):
    key = fc.step_key(SEED, int(t))
    r = (wc.hash3(np.arange(CAP), key, 9).astype(np.int64) % 255) - 127
    X = np.zeros((CAP, 64), dtype=np.int64)
    X[:, 0] = np.sign(r) * ((np.abs(r) * noise) // 127)
    X[:, 3] = const
    if senses >= 1:
        du, dv = deltas(g, P, F)
        alive = P[gc.ROW_ALIVE] != 0
        idx = np.flatnonzero(alive)
        su = sense(du[idx], shift)
        sv = sense(dv[idx], shift)
        if senses == 1:
            X[idx, 1] = su
            X[idx, 2] = sv
        else:
            fu = (wc.hash3(idx, key, 300).astype(np.int64) & 1) == 1
            fv = (wc.hash3(idx, key, 301).astype(np.int64) & 1) == 1
            X[idx, 1] = np.where(fu, -np.abs(su), np.abs(su))
            X[idx, 2] = np.where(fv, -np.abs(sv), np.abs(sv))
    return X.astype(np.int32)


def step_read(g):
    P = g.get_parts()
    t = g.t
    g.step()
    F = g.get_field()
    X = np.frombuffer(g.device.queue.read_buffer(g.brains.X), np.int32).reshape(CAP, 64).copy()
    return P, t, F, X


def compare_X(g, steps, label, **kw):
    """Step g and compare X to expected every step. Returns the list of (P, t, F, X)."""
    out = []
    for _ in range(steps):
        P, t, F, X = step_read(g)
        E = expected_X(g, P, F, t, **kw)
        if not np.array_equal(X, E):
            bad = np.argwhere(X != E)
            r, c = bad[0]
            raise Fail(f"{label}: X != expected at t={t}: {len(bad)} entries differ, first row {r} slot {c} got {X[r, c]} want {E[r, c]}")
        out.append((P, t, F, X))
    return out


# ------------------------------------------------------------------ B2
def test_b2_noise():
    for n in (127, 64, 1, 0):
        g = globe_gpu.GpuGlobe(sp(brain_noise=n))
        recs = compare_X(g, 5, f"noise {n}", noise=n)
        if n == 64:
            cnt = 0
            for P, t, F, X in recs:
                r = (wc.hash3(np.arange(CAP), fc.step_key(SEED, int(t)), 9).astype(np.int64) % 255) - 127
                cnt += int(np.count_nonzero((r * 64) % 127 != 0))
            need(cnt >= 100, f"fixture: only {cnt} rows with r*64 not a multiple of 127")
        if n == 127:
            P, t, F, X = recs[0]
            r = (wc.hash3(np.arange(CAP), fc.step_key(SEED, int(t)), 9).astype(np.int64) % 255) - 127
            need(np.array_equal(X[:, 0], r), "noise 127 slot 0 != plain r")
            need(int(np.abs(X[:, 0]).max()) >= 120, "noise 127: slot 0 never large")
        if n == 0:
            need(not np.any(recs[0][3][:, 0]), "noise 0: slot 0 not all zero")
        if n == 1:
            need(int(np.abs(recs[0][3][:, 0]).max()) <= 1, "noise 1: |slot 0| > 1")


# ------------------------------------------------------------------ B1
def test_b1_scramble():
    g = globe_gpu.GpuGlobe(sp(brain_senses=2))
    nz = 0
    neg = 0
    pairs = 0
    pair_diff = 0
    prev = None
    sc_pairs = 0
    sc_change = 0
    recs = compare_X(g, 25, "scramble", senses=2)
    for P, t, F, X in recs:
        alive = P[gc.ROW_ALIVE] != 0
        x1 = X[alive, 1]
        x2 = X[alive, 2]
        nz += int(np.count_nonzero(x1))
        neg += int(np.count_nonzero(x1 < 0))
        both = (x1 != 0) & (x2 != 0)
        pairs += int(both.sum())
        pair_diff += int(np.count_nonzero(np.sign(x1[both]) != np.sign(x2[both])))
        cur = np.where(alive, np.sign(X[:, 1]), 0)
        if prev is not None:
            both_t = (cur != 0) & (prev != 0)
            sc_pairs += int(both_t.sum())
            sc_change += int(np.count_nonzero(cur[both_t] != prev[both_t]))
        prev = cur
    need(nz >= 200, f"creature-steps with |X1| > 0: {nz} want >= 200")
    share = neg / max(1, nz)
    need(0.40 <= share <= 0.60, f"flipped share {share:.3f} want 0.40..0.60 (n={nz})")
    need(pairs >= 100, f"fixture: only {pairs} creature-steps with both X1, X2 nonzero")
    need(pair_diff / pairs >= 0.30, f"u/v flips differ in {pair_diff / pairs:.3f} of {pairs} (want >= 0.30)")
    need(sc_pairs >= 100 and sc_change / sc_pairs >= 0.20,
         f"sign changes between steps {sc_change} of {sc_pairs} (want >= 20 %)")
    # senses 2 gives the same magnitudes as senses 1 in the same world (only the sign is scrambled)
    ga = globe_gpu.GpuGlobe(sp(brain_senses=1))
    gb = globe_gpu.GpuGlobe(sp(brain_senses=2))
    Pa, ta, Fa, Xa = step_read(ga)
    Pb, tb, Fb, Xb = step_read(gb)
    need(np.array_equal(Pa, Pb), "fixture: step 0 positions differ between senses 1 and 2")
    need(np.array_equal(np.abs(Xa[:, 1:3]), np.abs(Xb[:, 1:3])), "senses 2 magnitudes != senses 1 magnitudes at step 1")


# ------------------------------------------------------------------ B5
def test_b5_shift():
    base = {}
    gw = {}
    for s in (10, 8, 12):
        gw[s] = globe_gpu.GpuGlobe(sp(brain_senses=1, sense_shift=s))
        base[s] = compare_X(gw[s], 10, f"shift {s}", senses=1, shift=s)
    for s in (0, 30):
        g = globe_gpu.GpuGlobe(sp(brain_senses=1, sense_shift=s))
        compare_X(g, 3, f"shift {s}", senses=1, shift=s)
    # shift 8 is more sensitive than 10, 12 less: observed |X1| of the shifted world vs the shift-10 reading of ITS OWN field
    more = tot = 0
    less = tot2 = 0
    for P, t, F, X in base[8]:
        du, dv = deltas(gw[8], P, F)
        m = (P[gc.ROW_ALIVE] != 0) & (np.abs(du) >= 4096) & (np.abs(du) < 130048)   # spec says >= 4096 only, but above 130048 both shifts saturate at 127 (see report)
        tot += int(m.sum())
        more += int(np.count_nonzero(np.abs(X[m, 1]) > np.abs(sense(du[m], 10))))
    for P, t, F, X in base[12]:
        du, dv = deltas(gw[12], P, F)
        m = (P[gc.ROW_ALIVE] != 0) & (np.abs(du) >= 1024) & (np.abs(du) < 130048)
        tot2 += int(m.sum())
        less += int(np.count_nonzero(np.abs(X[m, 1]) < np.abs(sense(du[m], 10))))
    need(tot >= 20 and more / tot >= 0.5, f"shift 8 > shift 10 in {more} of {tot} creatures with 4096 <= |du| < 130048 (want >= 50 %)")
    need(tot2 >= 20 and less / tot2 >= 0.5, f"shift 12 < shift 10 in {less} of {tot2} (want >= 50 %)")


# ------------------------------------------------------------------ B4
def test_b4_const():
    for c in (50, 127, 0):
        g = globe_gpu.GpuGlobe(sp(brain_const=c))
        recs = compare_X(g, 3, f"const {c}", const=c)
        for P, t, F, X in recs:
            need(bool(np.all(X[:, 3] == c)), f"const {c}: X[:,3] not all {c} at t={t}")
    g = globe_gpu.GpuGlobe(sp(brain_const=50, brain_senses=1))
    P, t, F, X = compare_X(g, 4, "const 50 + senses 1", const=50, senses=1)[-1]
    dead = P[gc.ROW_ALIVE] == 0
    need(int(dead.sum()) > 0 and bool(np.all(X[dead, 3] == 50)), "const 50 missing in dead slots")


# ------------------------------------------------------------------ B3
ACT1 = {-257: -1, -256: 0, -255: 0, -1: 0, 0: 0, 255: 0, 256: 1, 767: 1, 768: 2}
ACT0 = dict(zip(ACT1.keys(), (-1, -1, -1, -1, 0, 0, 0, 1, 1)))


def act_table_W(H):
    """Rows 0..8: output bias = a (all weights 0). Rows 9..17: hidden bias = a for 8 hidden neurons, out0 sums them
    with weight 64 each (8 * 64 * hn = 512 * hn, which both rounding modes pass through unchanged)."""
    L = brain.layout(H)
    keys = list(ACT1.keys())
    W = np.zeros((18, L["BW"]), np.uint32)
    for i, a in enumerate(keys):
        W[i, L["OFF_BO"]:L["BW"]] = np.int32(a).view(np.uint32)
        W[9 + i, L["OFF_BH"]:L["OFF_BH"] + 8] = np.int32(a).view(np.uint32)
        wout = np.zeros((H // 4) * 8 * 4, np.int8)
        for k in range(8):
            wout[((k // 4) * 8 + 0) * 4 + (k % 4)] = 64
        W[9 + i, L["OFF_WOUT"]:L["OFF_BH"]] = wout.view(np.uint32)
    return keys, W


def test_b3_round():
    H = 16
    keys, W = act_table_W(H)
    HS0 = np.zeros((18, H), np.int32)
    X0 = np.zeros((18, 64), np.int32)
    for rnd, table in ((1, ACT1), (0, ACT0)):
        want = [table[a] for a in keys]
        cb = brain.CpuBrains(H, 18, 5, rnd=rnd)
        cb.set_state(W, HS0)
        oc = cb.think(np.arange(18), X0)
        gb = brain.GpuBrains(H, 18, 5, rnd=rnd)
        gb.set_state(W, HS0)
        og = gb.think(np.arange(18), X0)
        for name, o in (("cpu", oc), ("gpu", og)):
            o = np.asarray(o).reshape(18, 8)
            need(o[:9].tolist() == [[v] * 8 for v in want], f"{name} rnd={rnd} output-layer act table {o[:9, 0].tolist()} want {want}")
            need(o[9:, 0].tolist() == want, f"{name} rnd={rnd} hidden-layer act table {o[9:, 0].tolist()} want {want}")
    # GPU == CPU on random brains, 3 sizes, 3 thinks in a row (memories feed back), rnd 1
    rng = np.random.default_rng(12345)
    for H in (16, 32, 64):
        cap = 400
        cb = brain.CpuBrains(H, cap, 9, rnd=1)
        gb = brain.GpuBrains(H, cap, 9, rnd=1)
        c0 = brain.CpuBrains(H, cap, 9, rnd=0)
        cb.randomize(np.arange(cap), 77)
        gb.randomize(np.arange(cap), 77)
        c0.randomize(np.arange(cap), 77)
        need(np.array_equal(cb.get_state()[0], gb.get_state()[0]), f"H={H} randomized brains differ CPU/GPU")
        c0.set_state(*cb.get_state())
        diff01 = 0
        for step in range(3):
            X = rng.integers(-127, 128, size=(cap, 64)).astype(np.int32)
            oc = np.asarray(cb.think(np.arange(cap), X)).reshape(cap, 8)
            og = np.asarray(gb.think(np.arange(cap), X)).reshape(cap, 8)
            o0 = np.asarray(c0.think(np.arange(cap), X)).reshape(cap, 8)
            need(np.array_equal(oc, og), f"H={H} step {step}: GpuBrains(rnd=1) != CpuBrains(rnd=1) in {int(np.count_nonzero(oc != og))} outputs")
            need(np.array_equal(cb.get_state()[1], gb.get_state()[1]), f"H={H} step {step}: memories differ CPU/GPU")
            diff01 += int(np.count_nonzero(oc != o0))
        need(diff01 > 0, f"H={H}: rnd=1 gives the same outputs as rnd=0 (fixture blind)")
    # world wiring: OUT of a brain_round=1 world == CpuBrains(rnd=1) on the same brains and inputs
    for rnd in (1, 0):
        g = globe_gpu.GpuGlobe(sp(brain_senses=1, brain_round=rnd))
        for _ in range(5):
            g.step()
        W0, HS0 = g.brains.get_state()
        g.step()
        Xw = np.frombuffer(g.device.queue.read_buffer(g.brains.X), np.int32).reshape(CAP, 64)
        OUT = np.frombuffer(g.device.queue.read_buffer(g.brains.OUT), np.int32).reshape(CAP, 8)
        ck = brain.CpuBrains(16, CAP, SEED, rnd=rnd)
        ck.set_state(W0, HS0)
        oc = np.asarray(ck.think(np.arange(CAP), Xw)).reshape(CAP, 8)
        need(np.array_equal(oc, OUT), f"world brain_round={rnd}: OUT != CpuBrains(rnd={rnd}) in {int(np.count_nonzero(oc != OUT))} entries")
        if rnd == 1:
            ck0 = brain.CpuBrains(16, CAP, SEED, rnd=0)
            ck0.set_state(W0, HS0)
            o0 = np.asarray(ck0.think(np.arange(CAP), Xw)).reshape(CAP, 8)
            need(int(np.count_nonzero(o0 != OUT)) > 0, "world brain_round=1: OUT equals the rnd=0 outputs (not wired)")
    # the two worlds diverge within 30 steps
    a = globe_gpu.GpuGlobe(sp(brain_senses=1, brain_round=0))
    b = globe_gpu.GpuGlobe(sp(brain_senses=1, brain_round=1))
    div = None
    for i in range(30):
        a.step()
        b.step()
        if not np.array_equal(a.get_parts(), b.get_parts()):
            div = i + 1
            break
    need(div is not None, "brain_round 1 world never diverged from brain_round 0 within 30 steps")


# ------------------------------------------------------------------ P1
NEW = dict(brain_noise=127, brain_round=0, brain_const=0, sense_shift=10)


def same(x, y):
    return (np.array_equal(x.get_parts(), y.get_parts()) and np.array_equal(x.get_field(), y.get_field())
            and all(np.array_equal(u, v) for u, v in zip(x.brains.get_state(), y.brains.get_state())))


def test_p_defaults():
    flds = [f.name for f in dataclasses.fields(gc.GlobeParams)]
    i = flds.index("brain_senses")
    need(flds[i + 1:i + 5] == ["brain_noise", "brain_round", "brain_const", "sense_shift"], f"field order after brain_senses: {flds[i + 1:i + 5]}")
    dflt = {f.name: f.default for f in dataclasses.fields(gc.GlobeParams)}
    for k, v in NEW.items():
        need(dflt[k] == v, f"default of {k} is {dflt[k]} want {v}")
    need(dflt["brain_senses"] == 0, "default brain_senses != 0")
    p0 = sp()
    p1 = sp(**NEW, brain_senses=0)
    need(dataclasses.asdict(p0) == dataclasses.asdict(p1), "explicit defaults give different params")
    a = globe_gpu.GpuGlobe(p0)
    b = globe_gpu.GpuGlobe(p1)
    c = gc.CpuGlobe(p0)   # the frozen answer key: S0 senses, no noise/rounding/constant, shift 10
    for i in range(30):
        a.step()
        b.step()
        c.step()
        need(same(a, b), f"explicit-defaults world differs at step {i + 1}")
        if (i + 1) in (10, 30):
            need(same(a, c), f"GPU world with defaults != CPU answer key at step {i + 1} (today's behaviour changed)")


def test_p_params():
    base = dict(N=N, F=4, n0=400, capacity=CAP, seed=SEED, sun_total=4000.0, brains=1, brain_H=16)
    bads = [("brain_senses", 3), ("brain_senses", -1), ("brain_noise", 128), ("brain_noise", -1), ("brain_round", 2),
            ("brain_round", -1), ("brain_const", 128), ("brain_const", -1), ("sense_shift", 31), ("sense_shift", -1)]
    for k, v in bads:
        try:
            gc.GlobeParams(**dict(base, **{k: v}))
        except AssertionError:
            continue
        raise Fail(f"{k}={v} did not raise AssertionError")
    goods = [("brain_senses", 0), ("brain_senses", 1), ("brain_senses", 2), ("brain_noise", 0), ("brain_noise", 127),
             ("brain_round", 0), ("brain_round", 1), ("brain_const", 0), ("brain_const", 127), ("sense_shift", 0),
             ("sense_shift", 30)]
    for k, v in goods:
        p = gc.GlobeParams(**dict(base, **{k: v}))
        need(getattr(p, k) == v, f"{k}={v} not kept")
    small = dict(N=8, F=4, n0=10, capacity=100, seed=1, sun_total=300.0)
    for extra in ({"brains": 1, "brain_H": 16}, {}):
        for k, v in [("brain_senses", 1), ("brain_senses", 2), ("brain_noise", 100), ("brain_noise", 0), ("brain_round", 1),
                     ("brain_const", 5), ("sense_shift", 8), ("sense_shift", 11)]:
            p = gc.GlobeParams(**dict(small, **extra, **{k: v}))
            try:
                gc.CpuGlobe(p)
            except ValueError as e:
                need("GPU-only" in str(e), f"CpuGlobe {k}={v} ValueError text {e!r}")
                continue
            raise Fail(f"CpuGlobe with {k}={v} (extra {extra}) did not raise ValueError")
        gc.CpuGlobe(gc.GlobeParams(**dict(small, **extra)))   # defaults are fine
    # saves keep the settings
    d = tempfile.mkdtemp(prefix="kin_p_")
    try:
        g = globe_gpu.GpuGlobe(sp(brain_senses=2, brain_noise=60, brain_round=1, brain_const=9, sense_shift=7))
        g.step()
        path = os.path.join(d, "a.kin")
        savegame.save(g, path)
        w, _h = savegame.load(path, "gpu")
        got = {k: getattr(w.p, k) for k in ("brain_senses", "brain_noise", "brain_round", "brain_const", "sense_shift")}
        need(got == dict(brain_senses=2, brain_noise=60, brain_round=1, brain_const=9, sense_shift=7), f"loaded settings {got}")
        for _ in range(3):
            g.step()
            w.step()
        need(same(g, w), "a loaded world with the new settings diverged from the original")
        try:
            savegame.load(path, "cpu")
        except ValueError:
            pass
        else:
            raise Fail("loading a save with new settings into a CPU world did not raise ValueError")
        # an old save (settings without the new keys) loads with the defaults
        with np.load(path, allow_pickle=False) as z:
            data = {k: z[k] for k in z.files}
        import json
        st = json.loads(str(data["settings"]))
        for k in NEW:
            st.pop(k)
        st["brain_senses"] = 0
        data["settings"] = np.array(json.dumps(st))
        old = os.path.join(d, "old.kin")
        with open(old, "wb") as fh:
            np.savez_compressed(fh, **data)
        try:
            w2, _h = savegame.load(old, "gpu")
        except Exception as e:
            raise Fail(f"old settings (no new keys) did not load: {e}")
        need({k: getattr(w2.p, k) for k in NEW} == NEW, "old save settings do not default to the new fields' defaults")
    finally:
        shutil.rmtree(d, ignore_errors=True)


class _Stop(Exception):
    pass


FLAGS = ["--brain-senses", "--brain-noise", "--brain-round", "--brain-const", "--sense-shift"]


def test_p_flags():
    gpu_dir = os.path.dirname(os.path.abspath(__file__))
    repo = os.path.dirname(gpu_dir)
    for script in ("viewer.py", "baseline_run.py"):
        r = subprocess.run([sys.executable, "-B", os.path.join(gpu_dir, script), "--help"], capture_output=True, text=True,
                           cwd=gpu_dir, timeout=180)
        txt = r.stdout + r.stderr
        need(r.returncode == 0, f"{script} --help exit {r.returncode}")
        for f in FLAGS:
            need(f in txt, f"{script} help does not mention {f}")
    # parsers: bad choices are refused (argparse exit 2)
    for script, bad in (("baseline_run.py", ["--brain-senses", "3"]), ("baseline_run.py", ["--brain-round", "2"]),
                        ("viewer.py", ["--brain-senses", "3"]), ("viewer.py", ["--brain-round", "2"])):
        r = subprocess.run([sys.executable, "-B", os.path.join(gpu_dir, script)] + bad, capture_output=True, text=True,
                           cwd=gpu_dir, timeout=180)
        need(r.returncode == 2, f"{script} {' '.join(bad)} exit {r.returncode} want 2 (argparse refusal)")
    want = dict(brain_senses=2, brain_noise=60, brain_round=1, brain_const=9, sense_shift=7)
    argv_new = ["--brain-senses", "2", "--brain-noise", "60", "--brain-round", "1", "--brain-const", "9", "--sense-shift", "7"]
    # baseline_run.main(): patch savegame.make to capture p
    name = "zz_ls1_flagcheck"
    saved_argv = sys.argv
    orig_make = savegame.make
    cap = {}

    def fake_make(kind, p):
        cap["p"] = p
        raise _Stop()

    try:
        for argv, exp in ((argv_new, want), ([], dict(brain_senses=0, **NEW))):
            cap.clear()
            sys.argv = ["baseline_run.py", "--N", "16", "--n0", "50", "--cap", "2000", "--brains", "1", "--brain-H", "16",
                        "--steps", "2", "--name", name] + argv
            savegame.make = fake_make
            try:
                baseline_run.main()
            except _Stop:
                pass
            finally:
                savegame.make = orig_make
            need("p" in cap, "baseline_run.main never reached savegame.make")
            got = {k: getattr(cap["p"], k) for k in exp}
            need(got == exp, f"baseline_run.main params {got} want {exp}")
    finally:
        sys.argv = saved_argv
        savegame.make = orig_make
        shutil.rmtree(os.path.join(repo, "runs", name), ignore_errors=True)
        shutil.rmtree(os.path.join(repo, "saves", name), ignore_errors=True)
    # viewer.main(): patch viewer.Viewer to capture the parsed namespace
    orig_v = viewer.Viewer

    class FakeViewer:
        def __init__(self, args, root=None):
            cap["args"] = args
            raise _Stop()

    try:
        for argv, exp in ((argv_new, want), ([], dict(brain_senses=0, **NEW))):
            cap.clear()
            sys.argv = ["viewer.py", "--headless"] + argv
            viewer.Viewer = FakeViewer
            try:
                viewer.main()
            except _Stop:
                pass
            finally:
                viewer.Viewer = orig_v
            need("args" in cap, "viewer.main never built a Viewer")
            got = {k: getattr(cap["args"], k, "MISSING") for k in exp}
            need(got == exp, f"viewer.main args {got} want {exp}")
    finally:
        sys.argv = saved_argv
        viewer.Viewer = orig_v
    # Viewer carries the values into params and the world; CPU viewer refuses non-default
    base = dict(world="gpu", painter=None, N=16, F=4, n0=50, cap=2000, sun=6000.0, seed=1, pct=99.9, px=0, headless=True,
                menutest=False, frames=1, out="", brains=1, brain_H=16, brain_gain=0)
    v = viewer.Viewer(argparse.Namespace(**base, **want), root=None)
    got = {k: getattr(v.params, k) for k in want}
    need(got == want, f"Viewer.params {got} want {want}")
    got = {k: getattr(v.world.p, k) for k in want}
    need(got == want, f"Viewer.world.p {got} want {want}")
    for k, val in (("brain_noise", 60), ("brain_round", 1), ("brain_const", 9), ("sense_shift", 7)):
        bad = dict(base, world="cpu", **{k: val})
        try:
            viewer.Viewer(argparse.Namespace(**bad), root=None)
        except ValueError:
            continue
        raise Fail(f"CPU viewer with {k}={val} did not raise ValueError")
    # end to end: a run with the flags makes a save that carries them (and family.csv)
    cmd = [sys.executable, "-B", os.path.join(gpu_dir, "baseline_run.py"), "--N", "16", "--n0", "50", "--cap", "2000", "--brains", "1",
           "--brain-H", "16", "--steps", "2", "--log-every", "1", "--save-every", "1", "--name", name] + argv_new
    try:
        r = subprocess.run(cmd, cwd=gpu_dir, capture_output=True, text=True, timeout=600)
        need(r.returncode == 0, f"baseline_run exit {r.returncode}: {r.stderr[-300:]}")
        kin = glob.glob(os.path.join(repo, "saves", name, "*.kin"))
        need(bool(kin), "baseline_run made no save")
        w, _h = savegame.load(max(kin, key=os.path.getmtime), "gpu")
        got = {k: getattr(w.p, k) for k in want}
        need(got == want, f"run save settings {got} want {want}")
        # resume takes the save's settings (flags ignored / not needed)
        sv = max(kin, key=os.path.getmtime)
        cap.clear()
        orig_run = baseline_run.run

        def fake_run(world, *a, **k):
            cap["w"] = world
            raise _Stop()

        sys.argv = ["baseline_run.py", "--resume", sv, "--steps", "4", "--name", name]
        baseline_run.run = fake_run
        try:
            baseline_run.main()
        except _Stop:
            pass
        finally:
            baseline_run.run = orig_run
            sys.argv = saved_argv
        need("w" in cap, "resume never reached run()")
        got = {k: getattr(cap["w"].p, k) for k in want}
        need(got == want, f"resumed world settings {got} want {want}")
    finally:
        shutil.rmtree(os.path.join(repo, "runs", name), ignore_errors=True)
        shutil.rmtree(os.path.join(repo, "saves", name), ignore_errors=True)


TESTS = [test_b2_noise, test_b1_scramble, test_b5_shift, test_b4_const, test_b3_round, test_p_defaults, test_p_params,
         test_p_flags]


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
    print("BRAIN SETTINGS OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
