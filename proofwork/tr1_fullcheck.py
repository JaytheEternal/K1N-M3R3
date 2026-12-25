# tr1_fullcheck.py -- full-size check (N 128, real starts) of the lowlands arms: 500 steps, energy error 0, no overflow, no light on
# lowland, total light close to the same world without terrain, equal waste sent by LOW and SHAM on step 1. Run from gpu/. Writes nothing.
import gc as garbage
import sys
import time

import numpy as np

import bp_detect as bd
import bp_ladder
import bp_terrain
import terrain

ok = True
for start in ("../runs/f5-s1/branch.npz", "../runs/size-s1/fixed-world.npz"):
    first = {}
    plain = None
    for arm in ("none", "sham", "low", "food"):
        w = bd.load(start)
        w.set_bp_dials(bp_hz16=0, mut_sigma=bp_ladder.MUT)
        w.set_brain_size(0, 0)
        if arm != "none":
            regions, sham = bp_terrain.ARMS[arm]
            terr = terrain.build(w.p, w.geom, w.K, regions=regions, sham=sham)
            w.set_terrain(terr, 32768)
        n0, sun, bad, t0 = None, 0, 0, time.time()
        for i in range(500):
            r = w.step()
            bad += int(r["error"] != 0) + int(bool(r["overflow"]))
            sun += r["sun_in"]
            if i == 0:
                n0 = r["n_alive"]
                first[arm] = (r.get("sent1"), r.get("sent3"))
        dt = time.time() - t0
        dark = arm == "none" or not w.light()[terr["kind"] == terrain.LOW].any()
        if arm == "none":
            plain = sun
        ratio = sun / plain
        good = bad == 0 and dark and abs(ratio - 1) < 0.01
        ok = ok and good
        print(start, arm, "bad", bad, "dark", dark, "light ratio %.4f" % ratio, "n", n0, r["n_alive"],
              "pools", w.pool1, w.pool3, "%.1f steps/s" % (500 / dt), "OK" if good else "BAD", flush=True)
        del w
        garbage.collect()
    same = first["low"] == first["sham"] and first["low"][0] > 0 and first["low"][1] > 0
    ok = ok and same
    print(start, "same total sent on step 1", same, first, flush=True)
print("FULL CHECK OK" if ok else "FULL CHECK FAILED")
sys.exit(0 if ok else 1)
