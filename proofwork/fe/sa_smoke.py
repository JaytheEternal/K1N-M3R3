# sa_smoke.py -- SA spec v2 smoke test: fingerprints of today's sim, toxin ledger, harmless toxin,
# chemistry mutation at birth, and the tox guards. One line per check; SA SMOKE OK only if all pass.
import hashlib
import sys

import numpy as np
import globe_cpu as gc
import chem_world
import globe_gpu as gg


BASE = dict(N=16, F=4, n0=200, capacity=800, seed=3)   # every world is built on these


def make_world(**kw):
    """A fresh GpuGlobe on the base params plus the given settings and nothing else."""
    return gg.GpuGlobe(gc.GlobeParams(**dict(BASE, **kw)))


def fingerprint(w):
    """md5 of field bytes + parts bytes, plus genome bytes when chemistry is on."""
    h = hashlib.md5()
    h.update(np.ascontiguousarray(w.get_field()).tobytes())
    h.update(np.ascontiguousarray(w.get_parts()).tobytes())
    if w.chem_on:
        h.update(np.ascontiguousarray(w.genome()).tobytes())
    return h.hexdigest()


def gain_rows(w):
    """Gains rows of every alive slot: chem_world.unpack of genome word 0, int32 (n, F)."""
    alive = w.get_parts()[gc.ROW_ALIVE] == 1
    return chem_world.unpack(w.genome()[alive, 0:1], 4)


def as_set(g):
    """Rows of an int array as a set of plain tuples, so row equality works across dtypes."""
    return set(tuple(int(x) for x in row) for row in g)


def check_fp():
    """Check 1: 100-step fingerprints of the four settings rows (fingerprints of the code before this job)."""
    rows = [
        ("plain", {}, "13dad52322219492c9e0f2dfd0aa0584"),
        ("chem_preset=1, mut_sigma=0.0, chem_k=4096",
         dict(chem_preset=1, mut_sigma=0.0, chem_k=4096), "d3c583ffbf790dfc0b414ba1c539501f"),
        ("chem_k=1024", dict(chem_k=1024), "ebcb316daeca9807d79d1088c4ce62df"),
        ("chem_k=1024, tox knobs given explicitly",
         dict(chem_k=1024, tox_on=0, tox_hz16=0, tox_mk16=0, tox_tc16=0, chem_mut16=0,
              chem_size=0, chem_jump16=0), "ebcb316daeca9807d79d1088c4ce62df"),
    ]
    ok = True
    for name, kw, want in rows:
        w = make_world(**kw)
        for _ in range(100):
            w.step()
        got = fingerprint(w)
        good = got == want
        print("CHECK fp %-46s %s got %s want %s" % (name, "PASS" if good else "FAIL", got, want))
        ok = ok and good
    return ok


def check_toxin():
    """Check 2: toxin on, 300 steps: error 0 and no overflow every step; summed harm/toxused/made/tolcost > 0."""
    w = make_world(tox_on=1, chem_k=0, tox_hz16=2048, tox_mk16=65536, tox_tc16=16384,
                   chem_mut16=6554, chem_size=8, chem_jump16=66)
    bad = 0
    harm = toxused = made = tolcost = births = 0
    for _ in range(300):
        r = w.step()
        if r["error"] != 0 or r["overflow"]:
            bad += 1
        harm += r["harm_out"]
        toxused += r["toxused_out"]
        made += r["made_out"]
        tolcost += r["tolcost"]
        births += r["births"]
    ok = bad == 0 and harm > 0 and toxused > 0 and made > 0 and tolcost > 0
    print("CHECK toxin bad steps %d/300 harm %d toxused %d made %d tolcost %d births %d %s"
          % (bad, harm, toxused, made, tolcost, births, "PASS" if ok else "FAIL"))
    return ok


def check_harmless():
    """Check 3: the same world with tox_hz16=0: error 0 and no harm/toxused every step; made/tolcost > 0."""
    w = make_world(tox_on=1, chem_k=0, tox_hz16=0, tox_mk16=65536, tox_tc16=16384,
                   chem_mut16=6554, chem_size=8, chem_jump16=66)
    bad = 0
    made = tolcost = births = 0
    for _ in range(300):
        r = w.step()
        if r["error"] != 0 or r["overflow"] or r["harm_out"] != 0 or r["toxused_out"] != 0:
            bad += 1
        made += r["made_out"]
        tolcost += r["tolcost"]
        births += r["births"]
    ok = bad == 0 and made > 0 and tolcost > 0
    print("CHECK harmless bad steps %d/300 made %d tolcost %d births %d %s"
          % (bad, made, tolcost, births, "PASS" if ok else "FAIL"))
    return ok


def check_mutation():
    """Check 4: mutation on produces novel gain rows; with mutation off genes are copied whole."""
    w = make_world(tox_on=1, tox_hz16=0, chem_mut16=65536, chem_size=4, chem_jump16=0)
    fset = as_set(gain_rows(w))
    births = 0
    for _ in range(300):
        births += w.step()["births"]
    novel = sorted(as_set(gain_rows(w)) - fset)
    w2 = make_world(tox_on=1, tox_hz16=0, chem_mut16=0, chem_size=4, chem_jump16=0)
    f2 = as_set(gain_rows(w2))
    for _ in range(300):
        w2.step()
    stray = sorted(as_set(gain_rows(w2)) - f2)
    ok = births > 0 and len(novel) > 0 and not stray
    print("CHECK mutation births %d novel %d; no-mutation stray %d %s"
          % (births, len(novel), len(stray), "PASS" if ok else "FAIL"))
    return ok


def guard(desc, fn, want=None):
    """Run fn; PASS when it raises (ValueError when want is set)."""
    try:
        fn()
    except Exception as e:
        good = want is None or isinstance(e, want)
        print("CHECK guard %-58s %s (%s)" % (desc, "PASS" if good else "FAIL", type(e).__name__))
        return good
    print("CHECK guard %-58s FAIL (no raise)" % desc)
    return False


def check_guards():
    """Check 5: bad tox settings are refused; the CPU globe refuses a tox world."""
    ok = True
    ok &= guard("GlobeParams(tox_on=2)",
                lambda: gc.GlobeParams(N=16, F=4, n0=200, capacity=800, seed=3, tox_on=2))
    ok &= guard("GlobeParams(tox_on=1, poison_f16=4096)",
                lambda: gc.GlobeParams(N=16, F=4, n0=200, capacity=800, seed=3,
                                       tox_on=1, poison_f16=4096))
    ok &= guard("GlobeParams(tox_mk16=262145)",
                lambda: gc.GlobeParams(N=16, F=4, n0=200, capacity=800, seed=3, tox_mk16=262145))
    ok &= guard("CpuGlobe(GlobeParams(tox_on=1))",
                lambda: gc.CpuGlobe(gc.GlobeParams(N=16, F=4, n0=10, capacity=40, tox_on=1)),
                want=ValueError)
    return ok


def main():
    ok = True
    for name, fn in [("fp", check_fp), ("toxin", check_toxin), ("harmless", check_harmless),
                     ("mutation", check_mutation), ("guards", check_guards)]:
        try:
            good = fn()
        except Exception as e:
            print("CHECK %-8s FAIL %s: %s" % (name, type(e).__name__, e))
            good = False
        ok = ok and good
    if ok:
        print("SA SMOKE OK")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
