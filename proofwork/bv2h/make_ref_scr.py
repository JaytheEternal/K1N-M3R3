# make_ref_scr.py -- spec BV2 v2 block V6 [R8], job (f) SCRAMBLED SENSES: world A's reference run for the
# ZERO check of test_bv2_scramble.py. Run ONCE, before any edit:  python -B make_ref_scr.py  -> ref_scr0.npz.
# World A: N 32, brains 1, brain_v2 1, forests 1, the bv2 sense table (calib numbers, 19), capacity 60000,
# seed 5, 200 steps. test_bv2_scramble.py re-runs world A with brain_scramble 0 and must match this file.
import os

import numpy as np

import globe_cpu as gc
import globe_gpu
import senses

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = next((d for d in (os.path.dirname(HERE), os.path.dirname(os.path.dirname(HERE))) if os.path.isdir(os.path.join(d, "bv2size"))), os.path.dirname(HERE))
CALIB = os.path.normpath(os.path.join(ROOT, "runs", "bv2-v2", "sense-v9", "calib.npz"))
REF = os.path.join(ROOT, "runs", "bv2-scr", "ref_scr0.npz")


def world_a():
    """World A's params; test_bv2_scramble.py builds the same world (brain_scramble 0 default)."""
    cal = np.load(CALIB)
    text = senses.bv2_table({k: int(cal[k]) for k in cal.files}, 19)
    return gc.GlobeParams(N=32, F=4, n0=5000, capacity=60000, seed=5, sun_total=4000.0,
                          brains=1, brain_v2=1, forests=1, brain_table=text,
                          brain_h0=16, brain_round=1, brain_rate16=655, brain_size=4,
                          brain_jump16=655, brain_jump=32)


def main():
    p = world_a()
    w = globe_gpu.GpuGlobe(p)
    arr = {}
    for t in range(200):
        L = w.step()
        for k in sorted(L):
            v = L[k]
            if k == "forest":
                if v is None:
                    arr["s%d_forest" % t] = np.array([-1], np.int64)
                else:
                    for fk in sorted(v):
                        arr["s%d_forest_%s" % (t, fk)] = np.array([int(v[fk])], np.int64)
            else:
                arr["s%d_%s" % (t, k)] = np.array([int(v)], np.int64)
        if t % 20 == 0 or t == 199:
            print("step %3d  n_alive %6d  births %4d  deaths %4d  err %d"
                  % (t, int(L["n_alive"]), int(L["births"]), int(L["deaths"]), int(L["error"])))
    arr["parts"] = w.get_parts()
    np.savez(REF, **arr)
    print("ref written: " + REF)


if __name__ == "__main__":
    main()
