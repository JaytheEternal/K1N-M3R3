# checks-job1.py -- the long checks of spec CLOUDS part A that test_clouds.py is too short for. Needs the graphics card except `mean`.
#   two-days GPU_FOLDER OUT.npz    check 1: a lowlands world with bonds, 2 days, clouds off, saved (once with the old code, once with the new)
#   same A.npz B.npz               check 1: compares the two
#   half-day GPU_FOLDER            check 3: every step of half a day under drifting clouds, light worked out again on the processor
#   mean GPU_FOLDER                check 6: mean light over 64 days, 3 seeds; one frozen day
#   speed GPU_FOLDER SAVE          check 8: time per step on a study world, clouds off, drifting, frozen
import json
import sys
import time

import numpy as np

what, args = sys.argv[1], sys.argv[2:]
if what != "same":
    sys.path.insert(0, args[0])


def world(N=64):
    import recipe
    return recipe.new("lowlands", recipe.lowlands_params(N, seed=7))


if what == "two-days":
    import savegame
    w = world()
    for _ in range(2 * w.p.day_steps):
        r = w.step()
        assert r["error"] == 0 and not r["overflow"], r
    savegame.save(w, args[1])
    print("saved at step %d with %d creatures" % (w.t, r["n_alive"]))
elif what == "same":
    a, b = (np.load(f, allow_pickle=False) for f in args)
    bad = [k for k in set(a.files) | set(b.files) if k not in ("settings", "record") and not (k in a.files and k in b.files and np.array_equal(a[k], b[k]))]
    sa, sb = json.loads(str(a["settings"])), json.loads(str(b["settings"]))
    more = {k: v for k, v in sb.items() if k not in sa}
    ok = not bad and all(sb.get(k) == v for k, v in sa.items()) and more == dict(clouds=0, cloud_seed=0, cloud_strength16=0, luck=0)
    print("CHECK 1", "OK" if ok else "FAILED", "tables compared: %d, different: %s, new settings: %s" % (len(a.files), bad, more))
elif what == "half-day":
    import clouds
    import globe_cpu as gc
    w = world()
    w.set_clouds(1, seed=2)
    m, bad, dark = w.light_mult().astype(np.uint64), 0, 0
    for _ in range(w.p.day_steps // 2):
        t = w.t
        r = w.step()
        x = (gc.sun_light(w.p, w.geom, w.K, gc.sun_vector(w.p, t)) * m) >> np.uint64(16)
        x = (x * clouds.table(w.geom["nq"], 2, 1, t, w.p.day_steps, clouds.STRENGTH16).astype(np.uint64)) >> np.uint64(16)
        light = w.light()
        dark = max(dark, int(light[m == 0].max()))
        bad += not (np.array_equal(light, x) and int(x.sum()) == r["sun_in"] and r["error"] == 0 and not r["overflow"])
    print("CHECK 3", "OK" if bad == 0 and dark == 0 else "FAILED", "%d steps, wrong: %d, most light in the lowlands: %d" % (w.t, bad, dark))
elif what == "mean":
    import clouds
    import globe_cpu as gc
    import globe_geom as gg
    import recipe
    import terrain
    p = recipe.lowlands_params(32)
    geom = gg.build_geom(p.N, d16=p.d16, init_amount=p.field_init * p.Q)
    K = gc.sun_K(p, geom)
    m = terrain.build(p, geom, K, regions=True, sham=False, natural=True)["light"].astype(np.uint32)
    day = [(gc.sun_light(p, geom, K, gc.sun_vector(p, t)) * m.astype(np.uint64)) >> np.uint64(16) for t in range(0, p.day_steps, clouds.TICK)]
    clear = sum(int(x.sum()) for x in day)
    for seed in (1, 2, 7):
        got = sum(int(((x * clouds.table(geom["nq"], seed, 1, d * p.day_steps + i * clouds.TICK, p.day_steps, clouds.STRENGTH16).astype(np.uint64))
                       >> np.uint64(16)).sum()) for d in range(64) for i, x in enumerate(day))
        s = clouds.strength_frozen(p, geom, K, m, seed)
        ct = clouds.table(geom["nq"], seed, 2, 0, p.day_steps, s).astype(np.uint64)
        f = sum(int(((x * ct) >> np.uint64(16)).sum()) for x in day) / clear
        g = got / 64 / clear
        print("CHECK 6", "OK" if abs(g - 1) <= 0.02 and abs(f - 1) <= 0.001 else "FAILED", "seed %d: drifting %.4f, frozen %.5f of today's light (frozen strength %.3f)" % (seed, g, f, s / 65536), flush=True)
elif what == "speed":
    import os
    sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "proofwork", "suntime"))
    import sun_run
    sys.path.insert(0, args[0])       # sun_run puts today's gpu folder first
    sun_run.lean_loading()            # a study save needs 5 GB of memory without it
    import savegame
    w, _ = savegame.load(args[1])
    ms = {}
    for turn in range(4):
        for name, mode in (("off", 0), ("drifting", 1), ("frozen", 2)):
            if hasattr(w, "set_clouds"):
                w.set_clouds(mode, seed=1)
            elif mode:
                continue
            for _ in range(5):
                w.step()
            t0 = time.perf_counter()
            for _ in range(172):   # four updates of the sky
                r = w.step()
            ms.setdefault(name, []).append((time.perf_counter() - t0) / 172 * 1000)
    print("CHECK 8", "%d creatures," % r["n_alive"], ", ".join("%s %.2f ms (%s)" % (k, np.median(v), " ".join("%.2f" % x for x in v)) for k, v in ms.items()))
