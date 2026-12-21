"""pz_smoke.py -- SMOKE TEST for spec PZ (job PZ-SMOKE)."""
import hashlib
import sys

import numpy as np
import globe_cpu as gc
import globe_gpu as gg

BASE = dict(N=16, F=4, n0=200, capacity=800, seed=3)
STEPS = 100


def fingerprint(w):
    h = hashlib.md5()
    h.update(np.ascontiguousarray(w.get_field()).tobytes())
    h.update(np.ascontiguousarray(w.get_parts()).tobytes())
    if w.chem_on:
        h.update(np.ascontiguousarray(w.genome()).tobytes())
    return h.hexdigest()


def make_world(**kw):
    return gg.GpuGlobe(gc.GlobeParams(**{**BASE, **kw}))


def check(label, actual, expected):
    ok = actual == expected
    tag = "PASS" if ok else "FAIL"
    extra = "" if ok else "  expected " + expected
    print(tag + " " + label + ": " + str(actual) + extra)
    return ok


def guard(fn, exc_type):
    try:
        fn()
        return False
    except exc_type:
        return True
    except Exception:
        return False


ok = True

# ---- 1: fingerprints with poison off ----
w = make_world()
for _ in range(STEPS):
    w.step()
ok &= check("1a plain", fingerprint(w), "13dad52322219492c9e0f2dfd0aa0584")

w = make_world(chem_preset=1, mut_sigma=0.0, chem_k=4096)
for _ in range(STEPS):
    w.step()
ok &= check("1b chem", fingerprint(w), "d3c583ffbf790dfc0b414ba1c539501f")

w = make_world(chem_preset=1, mut_sigma=0.0, chem_k=4096, poison_f16=0)
for _ in range(STEPS):
    w.step()
ok &= check("1c chem+poison0", fingerprint(w), "d3c583ffbf790dfc0b414ba1c539501f")

# ---- 2: poison on accounting ----
w = make_world(chem_preset=1, mut_sigma=0.0, chem_k=0, poison_f16=65536)
ps = 0
bad = 0
for _ in range(STEPS):
    r = w.step()
    if r["error"] != 0 or r["overflow"]:
        bad += 1
    ps += r["poison_out"]
    if r["births_a"] + r["births_b"] != r["births"]:
        bad += 1
ok2 = bad == 0 and ps > 0
tag = "PASS" if ok2 else "FAIL"
print(tag + " 2 poison_on: poison_sum=" + str(ps) + " bad_steps=" + str(bad))
if not ok2:
    ok = False


# ---- 3: guards ----
def _g1():
    gc.GlobeParams(poison_f16=65537)


def _g2():
    gc.GlobeParams(poison_f16=-1)


def _g3():
    gc.CpuGlobe(gc.GlobeParams(N=16, F=4, n0=10, capacity=40, poison_f16=1))


for label, fn, et in [("3a 65537", _g1, AssertionError),
                       ("3b -1", _g2, AssertionError),
                       ("3c cpu+poison1", _g3, ValueError)]:
    g = guard(fn, et)
    print(("PASS" if g else "FAIL") + " " + label)
    if not g:
        ok = False

if ok:
    print("PZ SMOKE OK")
else:
    sys.exit(1)
