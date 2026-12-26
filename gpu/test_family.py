# test_family.py -- proof for spec LS1 parts F1-F4 (family IDs, saves, rewind, family.csv + blocked births).
# Written from proofwork/spec-LS1.txt only. Run from gpu/:  python -B test_family.py   -> last line: FAMILY OK
import csv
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
import rewind
import baseline_run as br

NO_FAM = 0xFFFFFFFF


class Fail(Exception):
    pass


def need(cond, msg):
    if not cond:
        raise Fail(msg)


def wparams(brains=1, cap=20000, n0=50):
    return gc.GlobeParams(N=16, F=4, n0=n0, capacity=cap, seed=7, sun_total=300.0, brains=brains,
                          brain_H=16, brain_rate16=0)


def alive_of(P):
    return P[gc.ROW_ALIVE] == 1


def read_csv(path):
    with open(path, "r", newline="") as fh:
        return list(csv.reader(fh))


def hand_row(g, blocked):
    """One family.csv row computed by hand from the F4 formulas (strings, like csv.reader gives)."""
    P = g.get_parts()
    alive = alive_of(P)
    n = int(alive.sum())
    if n == 0:
        return [str(g.t), "0", "0", "-1", "0.000000", "0.000", str(blocked)], 1
    f = np.asarray(g.family())[alive].astype(np.int64)
    c = np.bincount(f)
    tied = int(np.count_nonzero(c == c.max()))
    row = [str(g.t), str(n), str(int(np.count_nonzero(c > 0))), str(int(np.argmax(c))),
           f"{c.max() / n:.6f}", f"{1.0 / ((c[c > 0] / n) ** 2).sum():.3f}", str(blocked)]
    return row, tied


def hand_rows(g, steps_to, every):
    """Step g by hand; rows at every log row; also returns per-step (n_split, n_free, births) and max tie size."""
    rows = []
    blocked = 0
    per_step = []
    max_tie = 1
    while g.t < steps_to:
        L = g.step()
        ns, nf, bi = int(L["n_split"]), int(L["n_free"]), int(L["births"])
        per_step.append((ns, nf, bi))
        blocked += max(0, ns - nf)
        if g.t % every == 0:
            row, tied = hand_row(g, blocked)
            max_tie = max(max_tie, tied)
            rows.append(row)
            blocked = 0
    return rows, per_step, max_tie


# ------------------------------------------------------------------ shared 200-step run of world W
_CACHE = {}


def run200():
    if "r" in _CACHE:
        return _CACHE["r"]
    g = globe_gpu.GpuGlobe(wparams())
    B0 = g.brains.get_rows(np.arange(50))[0]
    res = {"B0_distinct": len(np.unique(B0, axis=0)), "births": 0, "reuse": 0, "oracle": [], "range_bad": 0}
    last = np.full(g.p.capacity, NO_FAM, dtype=np.int64)
    seen = np.zeros(g.p.capacity, dtype=bool)
    for _ in range(200):
        L = g.step()
        res["births"] += int(L["births"])
        P = g.get_parts()
        alive = alive_of(P)
        fam = np.asarray(g.family()).astype(np.int64)
        both = alive & seen
        res["reuse"] += int(np.count_nonzero(both & (last != fam)))
        last = np.where(alive, fam, last)
        seen |= alive
        if g.t % 20 == 0:
            idx = np.flatnonzero(alive)
            f = fam[idx]
            bad_range = int(np.count_nonzero(f >= 50))
            res["range_bad"] += bad_range
            ok = f < 50
            Wr = g.brains.get_rows(idx)[0]
            mism = int(np.count_nonzero(~ok))
            if ok.any():
                mism += int(np.count_nonzero(np.any(Wr[ok] != B0[f[ok]], axis=1)))
            res["oracle"].append((g.t, int(idx.size), mism))
        res["fam_alive_final"] = int(np.unique(fam[alive]).size)
    _CACHE["r"] = res
    return res


# ------------------------------------------------------------------ F1
def test_f1_reset():
    for brains in (1, 0):
        g = globe_gpu.GpuGlobe(wparams(brains=brains))
        fam = g.family()
        need(isinstance(fam, np.ndarray) and fam.dtype == np.uint32 and fam.shape == (20000,),
             f"brains={brains} family() dtype/shape {getattr(fam, 'dtype', None)} {getattr(fam, 'shape', None)}")
        need(np.array_equal(fam[:50], np.arange(50)), f"brains={brains} family()[:50] != arange(50)")
        need(bool(np.all(fam[50:] == NO_FAM)), f"brains={brains} slots >= 50 not NO_FAMILY")
        need(globe_gpu.NO_FAMILY == NO_FAM, f"NO_FAMILY {globe_gpu.NO_FAMILY:#x} want 0xFFFFFFFF")
        fam[:] = 5   # a copy: changing it must not change the world
        need(np.array_equal(g.family()[:50], np.arange(50)), "family() is a view, not a copy")
        for _ in range(30):
            g.step()
        need(not np.array_equal(g.family(), np.concatenate([np.arange(50), np.full(19950, NO_FAM)]).astype(np.uint32)),
             f"brains={brains} 30 steps changed no family ID at all (fixture blind)")
        g.reset()
        fam = g.family()
        need(np.array_equal(fam[:50], np.arange(50)) and bool(np.all(fam[50:] == NO_FAM)),
             f"brains={brains} reset() after steps did not restore the IDs")
        # set_family round trip + wrong shape
        arr = np.full(20000, NO_FAM, dtype=np.uint32)
        arr[:50] = np.arange(50)[::-1]
        g.set_family(arr)
        need(np.array_equal(g.family(), arr), "set_family/family round trip")
        for bad in (np.zeros(19999, np.uint32), np.zeros((2, 10000), np.uint32), np.zeros(0, np.uint32)):
            try:
                g.set_family(bad)
            except ValueError:
                continue
            raise Fail(f"set_family with shape {bad.shape} did not raise ValueError")


def test_f1_oracle():
    r = run200()
    need(r["B0_distinct"] == 50, f"founder brains distinct {r['B0_distinct']} want 50 (oracle blind)")
    need(len(r["oracle"]) == 10, f"oracle checks {len(r['oracle'])} want 10")
    need(r["range_bad"] == 0, f"{r['range_bad']} alive creature-checks with family >= 50")
    for t, n, mism in r["oracle"]:
        need(mism == 0, f"t={t}: {mism} of {n} alive slots have a brain != founder brain of their family ID")
    need(r["oracle"][-1][1] > 1000, f"too few alive at t=200: {r['oracle'][-1][1]}")


def test_f1_fixture():
    r = run200()
    need(r["births"] >= 250, f"births {r['births']} want >= 250")
    need(r["reuse"] >= 1, f"slots re-used by a different family {r['reuse']} want >= 1")
    need(r["fam_alive_final"] >= 5, f"families alive at 200: {r['fam_alive_final']} want >= 5")


def test_f1_brainless():
    g = globe_gpu.GpuGlobe(wparams(brains=0))
    extinct = np.zeros(50, dtype=bool)
    prev = set(range(50))
    max_seen = 0
    for _ in range(100):
        g.step()
        alive = alive_of(g.get_parts())
        f = np.asarray(g.family())[alive].astype(np.int64)
        need(f.size > 0, f"world died out at t={g.t}")
        need(int(f.max()) < 50, f"t={g.t} an alive creature has family {int(f.max())} (>= 50, e.g. its slot number or NO_FAMILY)")
        pres = np.zeros(50, dtype=bool)
        pres[np.unique(f)] = True
        need(not np.any(pres & extinct), f"t={g.t} families {np.flatnonzero(pres & extinct).tolist()} came back after dying out")
        extinct |= ~pres
        max_seen = max(max_seen, int(extinct.sum()))
    need(int(np.unique(f).size) >= 2, "only one family left at t=100 (fixture blind)")
    need(max_seen >= 1, "no family went extinct in 100 steps (extinct-never-returns check blind)")


def test_f1_same_sim():
    pA, pB = wparams(), wparams()
    A = globe_gpu.GpuGlobe(pA)
    B = globe_gpu.GpuGlobe(pB)
    for i in range(120):
        La = A.step()
        Lb = B.step()
        if (i + 1) % 30 == 0:
            A.family()     # A is asked, B never is
        ns, nf = int(La["n_split"]), int(La["n_free"])
        need(int(La["births"]) == min(ns, nf), f"t={A.t} births {La['births']} != min(n_split {ns}, n_free {nf})")
        need(int(Lb["births"]) == min(int(Lb["n_split"]), int(Lb["n_free"])), f"B t={B.t} births != min(split, free)")
        need(int(La["births"]) == int(Lb["births"]) and int(La["deaths"]) == int(Lb["deaths"]),
             f"t={A.t} births/deaths differ between A and B")
    need(np.array_equal(A.get_parts(), B.get_parts()), "parts differ after 120 steps")
    need(np.array_equal(A.get_field(), B.get_field()), "field differs after 120 steps")
    Wa, Ha = A.brains.get_state()
    Wb, Hb = B.brains.get_state()
    need(np.array_equal(Wa, Wb) and np.array_equal(Ha, Hb), "brain state differs after 120 steps")
    # full world: births == min(n_split, n_free) while blocked
    Z = globe_gpu.GpuGlobe(wparams(cap=2000))
    blocked = 0
    for _ in range(60):
        L = Z.step()
        ns, nf = int(L["n_split"]), int(L["n_free"])
        need(int(L["births"]) == min(ns, nf), f"Z t={Z.t} births {L['births']} != min({ns}, {nf})")
        blocked += max(0, ns - nf)
    need(blocked > 0, "Z never blocked a birth in 60 steps (fixture blind)")


# ------------------------------------------------------------------ F2
def test_f2_save_load():
    d = tempfile.mkdtemp(prefix="kin_f2_")
    try:
        g = globe_gpu.GpuGlobe(wparams())
        for _ in range(80):
            g.step()
        alive = alive_of(g.get_parts())
        fam = np.asarray(g.family())
        need(int(np.unique(fam[alive]).size) >= 5 and int(fam[alive].max()) < 50, "fixture: at t=80 fewer than 5 families")
        need(not np.array_equal(fam[alive], np.flatnonzero(alive)), "fixture: family IDs equal slot numbers")
        path = os.path.join(d, "a.kin")
        savegame.save(g, path)
        with np.load(path, allow_pickle=False) as z:
            need("fam" in z.files, f"save has no 'fam' key (keys {z.files})")
            need(z["fam"].dtype == np.uint32, f"fam dtype {z['fam'].dtype} want uint32")
            need(np.array_equal(z["fam"], fam[alive]), "saved fam != family()[alive slots ascending]")
        w, _h = savegame.load(path, "gpu")
        f2 = np.asarray(w.family())
        need(np.array_equal(f2[alive], fam[alive]), "loaded family() differs from the original on alive slots")
        need(bool(np.all(f2[~alive] == NO_FAM)), "loaded family() of non-alive slots is not NO_FAMILY")
        for k in range(40):
            g.step()
            w.step()
        al = alive_of(g.get_parts())
        need(np.array_equal(g.get_parts(), w.get_parts()), "parts differ 40 steps after the load")
        need(np.array_equal(np.asarray(g.family())[al], np.asarray(w.family())[al]),
             "family() differs on alive slots 40 steps after the load")
        need(np.array_equal(g.get_field(), w.get_field()), "field differs 40 steps after the load")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def _rewrite(src, dst, mutate):
    with np.load(src, allow_pickle=False) as z:
        data = {k: z[k] for k in z.files}
    mutate(data)
    with open(dst, "wb") as fh:
        np.savez_compressed(fh, **data)


def test_f2_bad_and_old():
    d = tempfile.mkdtemp(prefix="kin_f2b_")
    try:
        g = globe_gpu.GpuGlobe(wparams())
        for _ in range(60):
            g.step()
        src = os.path.join(d, "a.kin")
        savegame.save(g, src)
        alive = alive_of(g.get_parts())
        n = int(alive.sum())
        muts = {
            "one short": lambda x: x.__setitem__("fam", x["fam"][:-1]),
            "one long": lambda x: x.__setitem__("fam", np.append(x["fam"], np.uint32(3))),
            "empty": lambda x: x.__setitem__("fam", x["fam"][:0]),
        }
        for name, m in muts.items():
            bad = os.path.join(d, "bad.kin")
            _rewrite(src, bad, m)
            try:
                savegame.load(bad, "gpu")
            except ValueError as e:
                need("family IDs do not match" in str(e), f"{name}: ValueError text {e!r}")
                continue
            raise Fail(f"{name}: wrong-length fam did not raise ValueError")
        # old save: no 'fam'
        old = os.path.join(d, "old.kin")
        _rewrite(src, old, lambda x: x.pop("fam"))
        w, _h = savegame.load(old, "gpu")
        f = np.asarray(w.family())
        need(np.array_equal(f[alive], np.flatnonzero(alive)), "old save: family()[alive] != alive slot numbers")
        for _ in range(5):
            w.step()   # keeps running
        # CPU side: no key written by a CPU world; key ignored when loading into a CPU world
        cp = gc.GlobeParams(N=8, F=4, n0=20, capacity=200, seed=2, sun_total=300.0)
        cw = gc.CpuGlobe(cp)
        cpath = os.path.join(d, "c.kin")
        savegame.save(cw, cpath)
        with np.load(cpath, allow_pickle=False) as z:
            need("fam" not in z.files, "a CPU world's save carries a 'fam' key")
        g0 = globe_gpu.GpuGlobe(wparams(brains=0, cap=2000))
        for _ in range(5):
            g0.step()
        p0 = os.path.join(d, "g0.kin")
        savegame.save(g0, p0)
        with np.load(p0, allow_pickle=False) as z:
            need("fam" in z.files, "brains=0 GPU save has no 'fam' key")
        wc_, _h = savegame.load(p0, "cpu")
        need(wc_.t == 5, "loading a GPU save with 'fam' into a CPU world failed")
        need(n > 0, "no alive creatures")
    finally:
        shutil.rmtree(d, ignore_errors=True)


# ------------------------------------------------------------------ F3
def test_f3_rewind():
    for brains in (1, 0):
        g = globe_gpu.GpuGlobe(wparams(brains=brains))
        s = rewind.Snaps()
        for _ in range(50):
            g.step()
        s.take(g)
        f50 = g.family().copy()
        p50 = g.get_parts()
        item = s.items[-1]
        need(len(item) == 6, f"brains={brains} snapshot tuple has {len(item)} items, want 6")
        need(item[0] == 50, "snapshot t != 50")
        need(item[5] is not None and np.array_equal(item[5], f50), "snapshot item 6 != family() at take")
        for _ in range(40):
            g.step()
        f90 = g.family().copy()
        p90 = g.get_parts()
        need(item[5] is not None and np.array_equal(item[5], f50), "snapshot family changed after stepping (a view?)")
        need(not np.array_equal(f50, f90), "fixture: family() at 50 == at 90")
        # nbytes includes the family array
        exp = 0
        for t_, parts, field, mem, undo, fam in s.items:
            exp += parts.nbytes + field.nbytes + fam.nbytes
            if mem is not None:
                exp += mem.nbytes
            if undo is not None:
                for ut, slots, W in undo:
                    exp += slots.nbytes + W.nbytes
        need(s.nbytes() == exp, f"brains={brains} nbytes {s.nbytes()} want {exp} (with fam.nbytes {f50.nbytes})")
        got = s.rewind(g)
        need(got == 50 and g.t == 50, f"rewind returned {got}, world t {g.t}")
        need(np.array_equal(g.family(), f50), f"brains={brains} family() after rewind != family() at 50")
        need(np.array_equal(g.get_parts(), p50), "parts after rewind != parts at 50")
        for _ in range(40):
            g.step()
        need(np.array_equal(g.family(), f90), f"brains={brains} family() at 90 the second time != first run")
        need(np.array_equal(g.get_parts(), p90), "parts at 90 the second time != first run")
    # a world without family(): item 6 is None
    cw = gc.CpuGlobe(gc.GlobeParams(N=8, F=4, n0=20, capacity=200, seed=2, sun_total=300.0))
    s = rewind.Snaps()
    s.take(cw)
    need(len(s.items[0]) == 6 and s.items[0][5] is None, "CPU world snapshot item 6 is not None")
    need(s.nbytes() > 0, "nbytes of a CPU snapshot")


# ------------------------------------------------------------------ F4
def _run_family(g, steps_to, d, every, save_every=1000):
    br.run(g, steps_to, os.path.join(d, "log.csv"), os.path.join(d, "saves"), every, save_every, quiet=True)


def test_f4_rows():
    d = tempfile.mkdtemp(prefix="kin_f4_")
    try:
        need(list(br.FAMILY_COLUMNS) == ["t", "n_alive", "lineages", "top_fid", "top_share", "eff_lineages", "blocked"],
             f"FAMILY_COLUMNS {br.FAMILY_COLUMNS}")
        g = globe_gpu.GpuGlobe(wparams())
        _run_family(g, 100, d, 25)
        rows = read_csv(os.path.join(d, "family.csv"))
        need(rows[0] == br.FAMILY_COLUMNS == ["t", "n_alive", "lineages", "top_fid", "top_share", "eff_lineages", "blocked"],
             f"header {rows[0]}")
        want, _ps, _tie = hand_rows(globe_gpu.GpuGlobe(wparams()), 100, 25)
        need(len(rows) - 1 == 4, f"{len(rows) - 1} rows, want 4")
        for got, w in zip(rows[1:], want):
            need(got == w, f"row t={w[0]}: got {got} want {w}")
        # with the log.csv: same t and n_alive
        lg = read_csv(os.path.join(d, "log.csv"))
        need([r[0] for r in lg[1:]] == [r[0] for r in rows[1:]] and [r[2] for r in lg[1:]] == [r[1] for r in rows[1:]],
             "family.csv t/n_alive do not line up with log.csv")
        # ties: two families of equal biggest size, smallest ID must win; log row every step
        d2 = os.path.join(d, "tie")
        os.makedirs(d2)
        arr = np.full(20000, NO_FAM, dtype=np.uint32)
        arr[:20] = 41
        arr[20:40] = 17
        arr[40:50] = 3
        g1 = globe_gpu.GpuGlobe(wparams())
        g1.set_family(arr)
        _run_family(g1, 3, d2, 1)
        g2 = globe_gpu.GpuGlobe(wparams())
        g2.set_family(arr)
        want2, _ps, max_tie = hand_rows(g2, 3, 1)
        rows2 = read_csv(os.path.join(d2, "family.csv"))
        need(max_tie >= 2, "fixture: no tie for the biggest family in the tie run")
        need(len(rows2) - 1 == 3, f"tie run rows {len(rows2) - 1}")
        for got, w in zip(rows2[1:], want2):
            need(got == w, f"tie run row t={w[0]}: got {got} want {w}")
        need(rows2[1][3] == "17", f"tie run t=1 top_fid {rows2[1][3]} want 17 (ties -> smallest ID)")
        # empty world
        d3 = os.path.join(d, "empty")
        os.makedirs(d3)
        e = globe_gpu.GpuGlobe(gc.GlobeParams(N=16, F=4, n0=0, capacity=100, seed=7, sun_total=300.0, brains=0))
        _run_family(e, 2, d3, 1)
        rows3 = read_csv(os.path.join(d3, "family.csv"))
        need(rows3[1:] == [["1", "0", "0", "-1", "0.000000", "0.000", "0"], ["2", "0", "0", "-1", "0.000000", "0.000", "0"]],
             f"empty world rows {rows3[1:]}")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_f4_blocked():
    d = tempfile.mkdtemp(prefix="kin_f4b_")
    try:
        g = globe_gpu.GpuGlobe(wparams(cap=2000))
        _run_family(g, 100, d, 25)
        rows = read_csv(os.path.join(d, "family.csv"))
        want, per_step, _tie = hand_rows(globe_gpu.GpuGlobe(wparams(cap=2000)), 100, 25)
        for ns, nf, bi in per_step:
            need(bi == min(ns, nf), f"births {bi} != min({ns}, {nf})")
            need(max(0, ns - nf) == ns - bi, f"blocked {max(0, ns - nf)} != n_split - births {ns - bi}")
        need(len(rows) - 1 == 4, f"{len(rows) - 1} rows, want 4")
        for got, w in zip(rows[1:], want):
            need(got == w, f"row t={w[0]}: got {got} want {w}")
        sums = [sum(max(0, ns - nf) for ns, nf, _ in per_step[i * 25:(i + 1) * 25]) for i in range(4)]
        need([int(r[6]) for r in rows[1:]] == sums, f"blocked column {[r[6] for r in rows[1:]]} want {sums}")
        need(any(s > 0 for s in sums), "no blocked births at all (fixture never full)")
        need(sums[0] < sums[1] or sums[1] > 0, "fixture: the window after fill shows nothing")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_f4_resume():
    d = tempfile.mkdtemp(prefix="kin_f4r_")
    try:
        da = os.path.join(d, "A")
        db = os.path.join(d, "B")
        g = globe_gpu.GpuGlobe(wparams())
        _run_family(g, 100, da, 25, save_every=40)
        save40 = os.path.join(da, "saves", "baseline_step000040.kin")
        need(os.path.exists(save40), "run A made no step-40 save")
        ra = read_csv(os.path.join(da, "family.csv"))
        need([r[0] for r in ra[1:]] == ["25", "50", "75", "100"], f"A rows {[r[0] for r in ra]}")
        w, _h = savegame.load(save40, "gpu")
        _run_family(w, 100, db, 25, save_every=40)
        rb = read_csv(os.path.join(db, "family.csv"))
        need(rb[0] == ra[0], f"B header {rb[0]}")
        need([r[0] for r in rb[1:]] == ["50", "75", "100"], f"B rows {[r[0] for r in rb[1:]]}")
        need(rb[1:] == ra[2:], f"resumed rows differ: B {rb[1:]} A {ra[2:]}")
        need(sum(1 for r in rb if r and r[0] == "t") == 1, "B has more than one header line")
        # continue INTO an existing family.csv: no second header
        dc = os.path.join(d, "C")
        w1, _h = savegame.load(save40, "gpu")
        _run_family(w1, 75, dc, 25, save_every=40)
        last = os.path.join(dc, "saves", "baseline_step000075.kin")
        need(os.path.exists(last), "run C made no final save at 75")
        w2, _h = savegame.load(last, "gpu")
        _run_family(w2, 100, dc, 25, save_every=40)
        rc = read_csv(os.path.join(dc, "family.csv"))
        need(sum(1 for r in rc if r and r[0] == "t") == 1, f"C has {sum(1 for r in rc if r and r[0] == 't')} header lines")
        need([r[0] for r in rc[1:]] == ["50", "75", "100"], f"C rows {[r[0] for r in rc[1:]]}")
        need(rc[1:] == ra[2:], "rows of the twice-resumed run differ from run A")
    finally:
        shutil.rmtree(d, ignore_errors=True)


TESTS = [test_f1_reset, test_f1_oracle, test_f1_fixture, test_f1_brainless, test_f1_same_sim, test_f2_save_load,
         test_f2_bad_and_old, test_f3_rewind, test_f4_rows, test_f4_blocked, test_f4_resume]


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
    print("FAMILY OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
