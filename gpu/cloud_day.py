# cloud_day.py -- one more day of a finished run, followed: what creatures die of, and how fast they move in shade and sun (spec CLOUDS B4, C).
# Only reads: the world steps as it would without it. Run: python -B cloud_day.py FOLDER/RUN OUT [--sky-seed 1]  -> OUT/RUN-cday.json
import argparse
import json
import os

import numpy as np

import bp_ladder
import bp_terrain
import cloud_count as cc
import clouds
import globe_cpu as gc
import lean_load
import savegame


def _step(w):
    r = w.step()
    if r["error"] != 0 or r["overflow"]:
        raise RuntimeError("step %d: the energy books are off" % r["t"])
    return r


def follow(w, sky_seed, looks=215, every=20):
    """looks * every steps; the last step of every look is read just before and just after. sky_seed: the sky laid over a world
    without clouds, in the counting only."""
    p = w.p
    if p.brain_bc16 or p.bp_hz16 or p.tox_on or w.bgene_test16:
        raise ValueError("spec CLOUDS C: resting costs more than cb_q in this world, the kinds of death would be wrong")
    mode, seed = (p.clouds, p.cloud_seed) if p.clouds else (clouds.DRIFT, int(sky_seed))
    N, F, t0, light = int(p.N), int(p.F), int(w.t), w.light_mult()
    dead, speed = np.zeros((5, 5, 5), np.int64), np.zeros((2, 2))
    for _ in range(looks):
        for _ in range(every - 1):
            _step(w)
        t, A = int(w.t), w.get_parts()
        shade = clouds.shade(w.geom["nq"], *clouds.words(seed, mode, t, p.day_steps))
        spot = cc.places(light, gc.sun_light(p, w.geom, w.K, gc.sun_vector(p, t)), shade)
        r = _step(w)
        B = w.get_parts()
        children = np.asarray(bp_ladder.birth_pairs(w, r["births"]), np.int64).reshape(-1, 2)[:, 0]
        alive = A[gc.ROW_ALIVE] == 1
        way, place = np.zeros(A.shape[1], np.int64), np.zeros(A.shape[1], np.int64)
        way[alive] = bp_terrain.ways(A[gc.ROW_A:gc.ROW_A + 4][:, alive])
        face, a, b = A[gc.ROW_FACE][alive].astype(np.int64), A[gc.ROW_PU][alive] >> 16, A[gc.ROW_PV][alive] >> 16
        place[alive] = spot[(face * N + a) * N + b]
        more = cc.count_deaths(A, B, children, way, place, p.cb_q, p.cm16, F)
        if int(more.sum()) != r["deaths"]:
            raise RuntimeError("step %d: %d deaths counted, the world says %d" % (t, more.sum(), r["deaths"]))
        dead += more
        speed += cc.speed_sums(A, B, children, way, place)
    ratio = float(speed[0, 1] / speed[0, 0] / (speed[1, 1] / speed[1, 0])) if speed[0, 0] and speed[1].all() else None
    return dict(t0=t0, looks=looks, every=every, clouds=int(p.clouds), sky_seed=int(seed), luck=int(p.luck), deaths=int(dead.sum()), dead=dead.tolist(),
                ways=list(bp_terrain.WAYS), places=cc.PLACES, kinds=cc.KINDS, speed=speed.tolist(), shade_over_sun=ratio)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run", help="FOLDER/RUN of a finished run")
    ap.add_argument("out")
    ap.add_argument("--sky-seed", type=int, default=1)
    ap.add_argument("--looks", type=int, default=215, help="215 looks of 20 steps are one day")
    a = ap.parse_args()
    lean_load.lean_loading()   # a study world needs 5 GB of memory without it
    doc = dict(run=os.path.basename(a.run), **follow(savegame.load(a.run + "-world.npz")[0], a.sky_seed, a.looks))
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, doc["run"] + "-cday.json"), "w") as fh:
        json.dump(doc, fh, indent=1)
    dead = np.array(doc["dead"])
    for names, n in ((cc.KINDS, dead.sum(axis=(0, 1))), (cc.PLACES, dead.sum(axis=(0, 2)))):
        print(doc["run"], ", ".join("%s %.1f %%" % (k, 100 * v / max(dead.sum(), 1)) for k, v in zip(names, n)))
    print(doc["run"], "deaths", doc["deaths"], "| speed in shade / in sun:", doc["shade_over_sun"])


if __name__ == "__main__":
    main()
