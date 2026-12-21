"""Full-start gate founder quiz (runs/brain_gate_full/GATE.md). CPU, AFTER the GPU runs. One core is enough.
Quizzes only the founders that matter: every family alive at any sample time (t > 0) in either arm, plus a fixed random
sample of 20,000 founders (for mean_f, sd_f and the loudness fit). Same founder -> same r_f in both arms.
  python -B proofwork/bgf_founders.py [--seeds 1-8]      (BGF_DIR env var overrides the folder)
Writes founders_s<seed>.npz: ids (sorted), r, loud, sample (ids of the random sample), settings tag.
"""
import argparse
import os
import time

import numpy as np

import bg_common as bc

D = os.environ.get("BGF_DIR") or os.path.normpath(os.path.join(bc.HERE, "..", "runs", "brain_gate_full"))
NOISE, CONST, SHIFT, RND, H = 0, 64, 10, 1, 64
CHUNK, NSAMPLE = 5000, 20000


def quiz(seed, dsamp, n0):
    rows = []
    for arm in ("s1", "scr"):
        f = os.path.join(D, "%s_s%d" % (arm, seed), "counts.npz")
        if os.path.exists(f):
            c = np.load(f)["counts"]
            assert c.shape[1] == n0 and int(c[0].sum()) == n0, f
            rows.append(c[1:])
    if not rows:
        return None
    alive = np.flatnonzero(np.vstack(rows).max(axis=0) > 0)
    sample = np.sort(np.random.default_rng(20000 + seed).choice(n0, min(NSAMPLE, n0), replace=False))
    ids = np.union1d(alive, sample)
    rng = np.random.default_rng(1000 + seed)
    r, loud = np.zeros(ids.size), np.zeros(ids.size)
    t0 = time.time()
    for a in range(0, ids.size, CHUNK):
        part = ids[a:a + CHUNK]
        B = bc.twin_table(bc.founder_rows(part, seed, H), H, seed, RND)
        if a == 0:
            assert bc.floor_check(B, part.size, dsamp, NOISE, CONST, SHIFT, rng), "twin floor check failed"
            B.HS[:] = 0
        r[a:a + CHUNK], loud[a:a + CHUNK] = bc.responses(B, part.size, dsamp, NOISE, CONST, SHIFT, rng)
    print("seed %d: quizzed %d founders (%d alive families + %d sample) in %.0f s; sample mean r %+.3f sd %.3f" % (
        seed, ids.size, alive.size, sample.size, time.time() - t0, r[np.isin(ids, sample)].mean(),
        r[np.isin(ids, sample)].std()), flush=True)
    return ids, r, loud, sample


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="1-8")
    ap.add_argument("--n0", type=int, default=300000)
    a = ap.parse_args()
    lo, hi = (int(v) for v in a.seeds.split("-"))
    dsamp = bc.felt_slopes()
    tag = "noise %d const %d shift %d round %d n0 %d" % (NOISE, CONST, SHIFT, RND, a.n0)
    for seed in range(lo, hi + 1):
        out = quiz(seed, dsamp, a.n0)
        if out is None:
            print("seed %d: no runs yet" % seed)
            continue
        ids, r, loud, sample = out
        np.savez(os.path.join(D, "founders_s%d.npz" % seed), ids=ids, r=r, loud=loud, sample=sample, settings=tag)


if __name__ == "__main__":
    main()
