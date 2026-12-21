import hashlib
import sys

import numpy as np
import globe_cpu as gc
import globe_gpu as gg

ok = True


def check(name, cond):
    global ok
    print(("PASS " if cond else "FAIL ") + name)
    ok = ok and cond


def fp(w):
    f = np.ascontiguousarray(w.get_field()).tobytes()
    p = np.ascontiguousarray(w.get_parts()).tobytes()
    return hashlib.md5(f + p).hexdigest()


# --- 1. off: today's sim, unchanged fingerprint
w = gg.GpuGlobe(gc.GlobeParams(N=16, F=4, n0=200, capacity=800, seed=3))
for _ in range(100):
    w.step()
check("off baseline fingerprint", fp(w) == "13dad52322219492c9e0f2dfd0aa0584")

w0 = gg.GpuGlobe(gc.GlobeParams(N=16, F=4, n0=200, capacity=800, seed=3, chem_scramble=0))
for _ in range(100):
    w0.step()
check("off explicit chem_scramble=0 fingerprint", fp(w0) == "13dad52322219492c9e0f2dfd0aa0584")

# --- 2. on: scrambled chemistry runs clean and changes velocities
p_on = gc.GlobeParams(N=16, F=4, n0=200, capacity=800, seed=3, chem_preset=1,
                      mut_sigma=0.0, chem_k=4096, chem_scramble=1)
w_on = gg.GpuGlobe(p_on)
clean = True
for _ in range(100):
    r = w_on.step()
    if r["error"] != 0 or r["overflow"]:
        clean = False
check("on: 100 steps error 0, no overflow", clean)

p_off = gc.GlobeParams(N=16, F=4, n0=200, capacity=800, seed=3, chem_preset=1,
                       mut_sigma=0.0, chem_k=4096, chem_scramble=0)
w_off = gg.GpuGlobe(p_off)
for _ in range(100):
    w_off.step()

v_on = w_on.get_parts()[2:4]
v_off = w_off.get_parts()[2:4]
check("on: velocities differ from off", bool(np.any(v_on != v_off)))

# --- 3. guards
try:
    gc.GlobeParams(chem_scramble=2)
    bad = False
except (AssertionError, ValueError):
    bad = True
check("guard: GlobeParams(chem_scramble=2) raises", bad)

try:
    gc.CpuGlobe(gc.GlobeParams(N=16, F=4, n0=10, capacity=40, chem_scramble=1))
    bad = False
except ValueError:
    bad = True
check("guard: CpuGlobe with chem_scramble=1 raises ValueError", bad)

if not ok:
    sys.exit(1)
print("CH1B SMOKE OK")
