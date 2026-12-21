# ch_wire_smoke.py -- CH1 wiring smoke test: chem_world.py wired into the GPU globe (globe_gpu.py).
# Prints one "CHECK <name> PASS|FAIL" line per check; prints "CH WIRE OK" last only if all pass.
import sys

import numpy as np

import chem_world as cw
import globe_cpu as gc
import globe_gpu as gg


def rep(name, ok, detail=""):
    print("CHECK %s %s" % (name, "PASS" if ok else "FAIL " + detail))
    return bool(ok)


def main():
    res = []

    # 1. chemistry off: 20 steps, error == 0 every step; genes() all zeros; genome() raises ValueError.
    p1 = gc.GlobeParams(N=16, F=4, n0=200, capacity=800, seed=3, sun_total=100.0)
    ok, detail = True, ""
    try:
        w1 = gg.GpuGlobe(p1)
        for _ in range(20):
            L = w1.step()
            if int(L["error"]) != 0:
                ok, detail = False, "step %d error %d" % (L["t"], L["error"])
                break
        if ok and not bool(np.all(w1.genes() == 0)):
            ok, detail = False, "genes not all zero"
        try:
            w1.genome()
            ok, detail = False, "genome() did not raise"
        except ValueError:
            pass
    except Exception as e:
        ok, detail = False, type(e).__name__ + ": " + str(e)
    res.append(rep("chem_off", ok, detail))

    # 2. chemistry on: chem_k=4096, 20 steps with error == 0 and overflow False each step;
    #    genome() shape (800, 3); founder rows 0..199 == cw.founder_genome(p) right after creation.
    p2 = gc.GlobeParams(N=16, F=4, n0=200, capacity=800, seed=3, sun_total=100.0, chem_k=4096)
    ok, detail = True, ""
    try:
        w2 = gg.GpuGlobe(p2)
        if not np.array_equal(w2.genome()[:int(p2.n0)], cw.founder_genome(p2)):
            ok, detail = False, "founder genomes differ right after creation"
        for _ in range(20):
            L = w2.step()
            if int(L["error"]) != 0 or L["overflow"]:
                ok, detail = False, "step %d error %d overflow %s" % (L["t"], L["error"], L["overflow"])
                break
        gm = w2.genome()
        if gm.shape != (800, 3):
            ok, detail = False, "genome shape %s" % (gm.shape,)
    except Exception as e:
        ok, detail = False, type(e).__name__ + ": " + str(e)
    res.append(rep("chem_on", ok, detail))

    # 3. preset 1 (chem_k 0): founder 0 write rows [0, 0, 65536, 0], founder 1 [0, 0, 0, 65536].
    p3 = gc.GlobeParams(N=16, F=4, n0=200, capacity=800, seed=3, sun_total=100.0,
                        chem_preset=1, mut_sigma=0.0)
    ok, detail = True, ""
    try:
        w3 = gg.GpuGlobe(p3)
        P = w3.get_parts()
        rw = 7 + int(p3.F)
        f0 = P[rw:rw + 4, 0].tolist()
        f1 = P[rw:rw + 4, 1].tolist()
        if f0 != [0, 0, 65536, 0] or f1 != [0, 0, 0, 65536]:
            ok, detail = False, "f0 %s f1 %s" % (f0, f1)
    except Exception as e:
        ok, detail = False, type(e).__name__ + ": " + str(e)
    res.append(rep("preset", ok, detail))

    # 4. guards: CpuGlobe with chem_k != 0 raises ValueError.
    ok, detail = True, ""
    try:
        gc.CpuGlobe(gc.GlobeParams(N=16, F=4, n0=10, capacity=40, chem_k=1))
        ok, detail = False, "no ValueError"
    except ValueError:
        pass
    except Exception as e:
        ok, detail = False, type(e).__name__ + ": " + str(e)
    res.append(rep("guards", ok, detail))

    if all(res):
        print("CH WIRE OK")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
