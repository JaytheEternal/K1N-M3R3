# test_brains_globe.py -- spec v0.5 V5C proofs: brains in the world.
#  1. brains OFF at the Owner world == the recorded v0.4 baseline year (runs/baseline_y1/log.csv, rows 100..300)
#  2. brains ON (stage S0): GPU == CPU bit for bit (creatures, ground, brains + memories), ledger error 0,
#     births happen, and the brains really steer (the world differs from the same world with brains off).
import csv
import gc as pygc
import os

import numpy as np

import baseline_run
import globe_cpu as gc
import globe_gpu

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    fails = []
    # ---- 1. brains off == the recorded baseline
    with open(os.path.join(HERE, "..", "runs", "baseline_y1", "log.csv")) as fh:
        rows = list(csv.reader(fh))
    p = gc.GlobeParams(N=128, F=4, n0=5, capacity=450000, seed=1, sun_total=6000.0)
    w = globe_gpu.GpuGlobe(p)
    acc = dict(births=0, deaths=0, err=0, sun=0)
    for r in (1, 2, 3):
        while w.t < 100 * r:
            L = w.step()
            acc["births"] += int(L["births"])
            acc["deaths"] += int(L["deaths"])
            acc["err"] = max(acc["err"], abs(int(L["error"])))
            acc["sun"] += int(L["sun_in"])
        row = [str(x) for x in baseline_run.snapshot_row(w, acc)]
        acc = dict(births=0, deaths=0, err=0, sun=0)
        if row != rows[r]:
            fails.append(f"brains off != baseline at step {100 * r}")
    del w
    pygc.collect()
    # ---- 2. brains on: GPU == CPU
    for H, cap, n0, steps in ((16, 12000, 1500, 150), (64, 3000, 400, 40)):
        q = gc.GlobeParams(N=32, F=4, n0=n0, capacity=cap, seed=3, sun_total=4000.0, brains=1, brain_H=H)
        c = gc.CpuGlobe(q)
        g = globe_gpu.GpuGlobe(q)
        births = 0
        for s in range(steps):
            Lc = c.step()
            Lg = g.step()
            births += int(Lc["births"])
            if int(Lc["error"]) != 0 or int(Lg["error"]) != 0:
                fails.append(f"H={H} energy error at step {s}")
                break
            if s % 10 == 9 or s == steps - 1:
                if not (np.array_equal(c.get_parts(), g.get_parts())
                        and np.array_equal(c.get_field(), g.get_field())):
                    fails.append(f"H={H} GPU != CPU at step {s + 1}")
                    break
        Wc, Hc = c.brains.get_state()
        Wg, Hg = g.brains.get_state()
        if not (np.array_equal(Wc, Wg) and np.array_equal(Hc, Hg)):
            fails.append(f"H={H} brains GPU != CPU")
        if births == 0:
            fails.append(f"H={H} no births")
        off = gc.CpuGlobe(gc.GlobeParams(N=32, F=4, n0=n0, capacity=cap, seed=3, sun_total=4000.0))
        for s in range(steps):
            off.step()
        if np.array_equal(off.get_parts(), c.get_parts()):
            fails.append(f"H={H} brains changed nothing")
        print(f"H={H} steps={steps} births={births} alive cpu={int((c.get_parts()[gc.ROW_ALIVE] == 1).sum())}")
        del c, g, off
        pygc.collect()
    print("BRAINS GLOBE OK" if not fails else f"BRAINS GLOBE FAIL {fails}")
    return 0 if not fails else 1


if __name__ == "__main__":
    raise SystemExit(main())
