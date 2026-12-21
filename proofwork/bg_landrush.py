"""Land-rush trait check (runs/brain_gate/LANDRUSH.md). CPU only.
  python -B proofwork/bg_landrush.py            -> runs/brain_gate/landrush.csv + appends results to LANDRUSH.md
  python -B proofwork/bg_landrush.py --selftest -> a planted trait must be found (the check that can fail)
"""
import argparse
import csv
import math
import os

import numpy as np

import bg_common as bc
gc, brain, globe_geom = bc.gc, bc.brain, bc.globe_geom

GATE = os.path.normpath(os.path.join(bc.HERE, "..", "runs", "brain_gate"))
NOISE, CONST, SHIFT, RND, N0 = 0, 64, 10, 1, 10000
TRAITS = ["light0", "light_q", "sun_angle", "a0", "w0", "loud", "split", "r_f"]
SEEDS = range(1, 9)


def ranks(x):
    """Average ranks (ties share the mean rank), like scipy.stats.rankdata."""
    x = np.asarray(x, np.float64)
    o = np.argsort(x, kind="mergesort")
    xs = x[o]
    r = np.empty(x.size)
    i = 0
    while i < x.size:
        j = i
        while j + 1 < x.size and xs[j + 1] == xs[i]:
            j += 1
        r[o[i:j + 1]] = (i + j) / 2.0
        i = j + 1
    return r


def spearman(x, y):
    rx, ry = ranks(x), ranks(y)
    if rx.std() == 0 or ry.std() == 0:
        return 0.0
    return float(np.corrcoef(rx, ry)[0, 1])


def traits(seed, geom, dsamp):
    p = gc.GlobeParams(N=128, F=4, n0=N0, capacity=N0, seed=seed, sun_total=6000.0)
    P = gc.make_initial_parts(p)
    N = p.N
    sq = (P[gc.ROW_FACE, :N0].astype(np.int64) * N * N + (P[gc.ROW_PU, :N0].astype(np.int64) >> 16) * N
          + (P[gc.ROW_PV, :N0].astype(np.int64) >> 16))
    K = gc.sun_K(p, geom)
    light0 = gc.sun_light(p, geom, K, gc.sun_vector(p, 0)).astype(np.float64)[sq]
    Q = p.day_steps // 4
    light_q = np.mean([gc.sun_light(p, geom, K, gc.sun_vector(p, t)).astype(np.float64)[sq]
                       for t in np.linspace(0, Q, 22).astype(int)], axis=0)
    nq = geom["nq"].astype(np.float64)[sq]
    sv = np.array(gc.sun_vector(p, 0), np.float64)
    cosang = (nq @ sv) / (np.linalg.norm(nq, axis=1) * np.linalg.norm(sv))
    sun_angle = np.degrees(np.arccos(np.clip(cosang, -1, 1)))
    a0 = P[gc.ROW_A, :N0].astype(np.float64) / 65536.0
    rw = gc.row_w(p.F)
    w0 = P[rw, :N0].astype(np.float64) / 65536.0
    # brains: same founders as the GPU run (asserted in run_bg.py), Step-A settings
    W = bc.founder_weights(N0, seed)
    B = bc.twin_table(W, 64, seed, RND)
    rng = np.random.default_rng(77 + seed)
    _, loud = bc.responses(B, N0, dsamp, NOISE, CONST, SHIFT, rng, warm=16, trials=2)
    # split share: out[2] > 0 over 32 think steps with typical inputs, fresh memories
    B.HS[:] = 0
    A_ = np.arange(N0)
    yes = np.zeros(N0)
    for _ in range(32):
        X = np.zeros((N0, brain.I), np.int64)
        X[:, 3] = CONST
        for c in (1, 2):
            X[:, c] = rng.choice([-1, 1], N0) * bc.sense(rng.choice(dsamp, N0), SHIFT)
        yes += B.think(A_, X)[:, 2] > 0
    split = yes / 32.0
    r_f = np.load(os.path.join(GATE, "founders_s%d.npy" % seed))
    assert r_f.size == N0
    return dict(light0=light0, light_q=light_q, sun_angle=sun_angle, a0=a0, w0=w0, loud=loud, split=split, r_f=r_f)


def selftest():
    """A planted trait must give rho near 1; a shuffled one near 0; ties must not break ranks."""
    rng = np.random.default_rng(0)
    x = rng.random(5000)
    y = np.log(np.floor(np.exp(4 * x)) + 1)            # monotone with many ties
    assert spearman(x, y) > 0.95, spearman(x, y)
    assert abs(spearman(rng.permutation(x), y)) < 0.05
    assert np.allclose(ranks([3, 1, 1, 2]), [3, 0.5, 0.5, 2])
    print("SELFTEST OK")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--seeds", default="1-8")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    lo, hi = (int(v) for v in a.seeds.split("-"))
    geom = globe_geom.build_geom(128)
    dsamp = bc.felt_slopes()
    rows = []
    hitch = []
    top10 = {t: [] for t in TRAITS}
    allm = {t: [] for t in TRAITS}
    for seed in range(lo, hi + 1):
        T = traits(seed, geom, dsamp)
        hitch.append((spearman(T["r_f"], T["loud"]), spearman(T["r_f"], T["split"])))
        for arm in ("s1", "scr"):
            c = np.load(os.path.join(GATE, "%s_s%d" % (arm, seed), "counts.npz"))["counts"]
            assert c.shape[1] == N0 and int(c[0].sum()) == N0
            for day, k in ((0.25, 1), (1.0, 4)):
                y = np.log(c[k] + 1.0)
                for t in TRAITS:
                    rows.append([seed, arm, day, t, spearman(T[t], y)])
            best = np.argsort(c[4])[::-1][:10]
            for t in TRAITS:
                top10[t].append(float(T[t][best].mean()))
                allm[t].append(float(T[t].mean()))
        print("seed %d done" % seed, flush=True)
    with open(os.path.join(GATE, "landrush.csv"), "w", newline="") as fh:
        cw = csv.writer(fh)
        cw.writerow(["seed", "arm", "day", "trait", "spearman"])
        cw.writerows(rows)
    out = ["", "## Results (bg_landrush.py, %d seeds)" % (hi - lo + 1), "",
           "| trait | day | S1 mean rho | S1 same sign | SCR mean rho | SCR same sign | matters (rule) |",
           "|---|---|---|---|---|---|---|"]
    verdict = {}
    for t in TRAITS:
        for day in (0.25, 1.0):
            cells, ok = [], True
            for arm in ("s1", "scr"):
                v = np.array([r[4] for r in rows if r[1] == arm and r[2] == day and r[3] == t])
                m = float(v.mean())
                same = int((np.sign(v) == np.sign(m)).sum())
                cells += ["%+.3f" % m, "%d/%d" % (same, v.size)]
                ok = ok and abs(m) >= 0.10 and same >= math.ceil(7 * v.size / 8)
            if day == 0.25:
                verdict[t] = ok
            out.append("| %s | %.2f | %s | %s |" % (t, day, " | ".join(cells), "YES" if ok else "no"))
    out += ["", "Top-10 founders by day-1 count (both arms pooled) vs all founders:", "",
            "| trait | top-10 mean | all mean |", "|---|---|---|"]
    for t in TRAITS:
        out.append("| %s | %.4g | %.4g |" % (t, np.mean(top10[t]), np.mean(allm[t])))
    h = np.array(hitch)
    out += ["", "Hitchhiking: Spearman over all founders, mean of seeds: r_f vs loud %+.3f, r_f vs split %+.3f"
            % (h[:, 0].mean(), h[:, 1].mean())]
    d25 = {}
    for t in TRAITS:
        d25[t] = abs(np.mean([r[4] for r in rows if r[2] == 0.25 and r[3] == t]))
    lead = max(d25, key=d25.get)
    out += ["", "Largest |rho| at day 0.25 (arms pooled): %s (%.3f). Traits that matter by the rule: %s"
            % (lead, d25[lead], ", ".join(t for t in TRAITS if verdict[t]) or "none")]
    text = "\n".join(out) + "\n"
    print(text)
    with open(os.path.join(GATE, "LANDRUSH.md"), "a", encoding="utf-8") as fh:
        fh.write(text)


if __name__ == "__main__":
    main()
