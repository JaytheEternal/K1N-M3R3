#!/usr/bin/env python3
"""Proof of edge_check.py, processor only. Toy walkers with one steady push each walk over the real globe map. With the push kept
in the face's own directions (the flaw of 1/1/2027) the check must flag the turned edges; with the push turned at the edge, or
with no push at all, it must not. Then: a toy save on disk reads back the same and is not changed by the check."""
import hashlib
import json
import os
import sys
import tempfile

import numpy as np

import kin_tmp
kin_tmp.use()
import edge_check as ec
import globe_cpu as gc
import globe_geom as gg
import run_check

N, L, WALKERS, STEPS = 64, 64 << 16, 120000, 260
G = gg.build_geom(N)
AREA = (G["area"] / G["area"].mean()).reshape(6, N, N)
FLAT = np.zeros((6, N, N), np.int64)


def walk(push_kept, size, seed):
    """Where the toy walkers end up: face, u, v."""
    rng = np.random.default_rng(seed)
    f, a, b = rng.integers(0, 6, WALKERS), rng.integers(0, L, WALKERS), rng.integers(0, L, WALKERS)
    fams = rng.uniform(0, 2 * np.pi, 40)   # forty families, each with its own heading
    way = fams[rng.integers(0, 40, WALKERS)]
    pu, pv = np.rint(size * np.cos(way)).astype(np.int64), np.rint(size * np.sin(way)).astype(np.int64)
    for _ in range(STEPS):
        du, dv = (q + rng.normal(0, 6554, WALKERS).astype(np.int64) for q in (pu, pv))
        nf, na, nb, qu, qv = gg.cross(G["EM"], f, a + du, b + dv, pu, pv, L)
        if not push_kept:
            pu, pv = qu, qv
        f, a, b = nf, na, nb
    return f, a, b


def count(f, a, b):
    return np.bincount((f * N + (a >> 16)) * N + (b >> 16), minlength=6 * N * N).reshape(6, N, N) / AREA


def main():
    bad = 0

    def say(ok, what):
        nonlocal bad
        bad += not ok
        print("PASS" if ok else "FAIL", what, flush=True)

    verdicts = lambda r: [g["verdict"] for g in r.values()]
    for seed in (1, 2):
        kept = walk(True, 9000, seed)
        r = ec.measure(count(*kept), FLAT, G["EM"])
        say(r["quarter turn"]["verdict"] == r["half turn"]["verdict"] == "PILED UP" and r["no turn"]["verdict"] == "ok",
            "seed %d, push not turned: both turned groups flagged, the others not (%s)" % (seed, {k: round(g["ratio"], 2) for k, g in r.items()}))
        for name, args in (("push turned at the edge", (False, 9000)), ("no push", (True, 0))):
            r = ec.measure(count(*walk(*args, seed)), FLAT, G["EM"])
            say(verdicts(r) == ["ok"] * 3, "seed %d, %s: ok (%s)" % (seed, name, {k: round(g["ratio"], 2) for k, g in r.items()}))
    r = ec.measure(np.zeros((6, N, N)), FLAT, G["EM"])
    say(verdicts(r) == ["too few"] * 3, "an empty world is 'too few', never 'ok'")
    rng = np.random.default_rng(3)   # a coast along every edge: fuller ground there must not look like a crowd
    near = np.minimum(np.arange(N), np.arange(N)[::-1]) < 3
    coast = np.broadcast_to(near[:, None] | near[None, :], (6, N, N))
    r = ec.measure(rng.poisson(np.where(coast, 20, 4)) / AREA, coast.astype(np.int64), G["EM"])
    say(verdicts(r) == ["too few"] * 3, "other ground along the edges is not compared")

    rim = np.zeros((6, N, N))
    rim[:, :10], rim[:, -10:], rim[:, :, :10], rim[:, :, -10:] = 9, 9, 9, 9
    say(verdicts(ec.measure(rim, FLAT, G["EM"])) == ["too few"] * 3, "nobody inside the faces: 'too few', no crash")
    half = np.broadcast_to(np.arange(N) < N // 2, (6, N, N)).astype(np.int64)   # day and night, one four times as full
    r = ec.measure(rng.poisson(8 - 6 * half) / AREA, half, G["EM"])
    say(verdicts(r) == ["ok"] * 3, "a border of light across the edges is no crowd (%s)" % {k: round(float(g["ratio"]), 2) for k, g in r.items()})

    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "toy-world.npz")
        f, a, b = kept
        P = np.zeros((gc.ROW_ALIVE + 30, WALKERS + 5), np.uint32)
        P[gc.ROW_FACE, :WALKERS], P[gc.ROW_PU, :WALKERS], P[gc.ROW_PV, :WALKERS] = f, a, b
        P[gc.ROW_ALIVE, :WALKERS] = 1
        np.savez(path, settings=json.dumps(dict(N=N)), t=np.int64(7), parts=P)
        sha = lambda: hashlib.sha256(open(path, "rb").read()).hexdigest()
        before = sha()
        t, n, alive, c, ground, _ = ec.read(path)
        say((t, n, alive) == (7, N, WALKERS) and np.allclose(c, count(f, a, b)), "a save reads back: step, size, creatures, places")
        line = run_check.edges(tmp, "toy")
        say("PILED UP" in line and not any(ch.isdigit() for ch in line), "the line after a run warns and gives no numbers: %s" % line)
        say(sha() == before, "the save is the same, byte for byte")
        P[gc.ROW_ALIVE] = 0
        np.savez(os.path.join(tmp, "dead-world.npz"), settings=json.dumps(dict(N=N)), t=np.int64(7), parts=P)
        say("can't tell" in run_check.edges(tmp, "dead"), "a dead world can't be judged")
        say(run_check.edges(tmp, "nothing").startswith("CUBE EDGES: not checked"), "a missing world is said, and stops nothing")
    print("FAILED %d" % bad if bad else "ALL PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
