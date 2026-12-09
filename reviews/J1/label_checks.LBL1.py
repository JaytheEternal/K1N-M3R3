# label_checks.py -- J1 claim labels (small test script). Run only via: python -B label_checks.py
# Runs the reviewers' exact inputs through the GPU shader (test_field_globe.FieldRig) and says
# whether the GPU equals numpy (the globe_cpu sun formula). Nothing in gpu is modified.

import os, sys
import numpy as np

GPU = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "gpu"))
sys.path.insert(0, GPU)
import globe_cpu as gc
import test_field_globe as T
import field_cpu as fc

M = 0xFFFFFFFF


# ---------------------------------------------------------------- helpers
def aa(obj, name, *alts):
    """Attribute lookup with fallback names; raises a clear error if every name misses."""
    for n in (name,) + alts:
        if hasattr(obj, n):
            return getattr(obj, n)
    raise AttributeError("object has none of %r" % ((name,) + alts,))


def flat(x):
    """Flatten a field to (n_vals,) however it was stored."""
    x = np.asarray(x)
    return x if x.ndim == 1 else x.reshape(-1)


def ch0(x, S):
    """Channel 0 row, shape (S,), from a (F,S) array or a flat F*S array."""
    x = np.asarray(x)
    if x.ndim == 2:
        return x[0]
    return flat(x)[:S]


def tget(x, key, *alts):
    """One total from whatever a step returned (dict or object), or None."""
    if x is None:
        return None
    if isinstance(x, dict):
        for n in (key,) + alts:
            if n in x:
                return x[n]
        return None
    for n in (key,) + alts:
        if hasattr(x, n):
            return getattr(x, n)
    return None


def first_diff(got, want):
    """First index where two arrays differ, with both values; None when equal."""
    got = np.asarray(got).ravel()
    want = np.asarray(want).ravel()
    if got.shape != want.shape:
        n = min(got.size, want.size)
        return (int(n), int(got[n - 1]) if got.size else -1, int(want[n - 1]) if want.size else -1)
    bad = np.nonzero(got.astype(object) != want.astype(object))[0]
    if bad.size == 0:
        return None
    i = int(bad[0])
    return (i, int(got[i]), int(want[i]))


# ------------------------------------------------------- numpy reference (recipe)
def expected(f0row, nq, aq, sv, K, beam):
    """The numpy sun formula of gc.sun_light WITHOUT its assert."""
    with np.errstate(all="ignore"):
        dot = (nq.astype(np.int64) * np.array(sv, dtype=np.int64)).sum(axis=1)
        c = np.where(dot > 0, dot >> 15, 0)
        cb = c.copy()
        for _ in range(int(beam) - 1):
            cb = (cb * c) >> 15
        light = (np.uint64(K) * cb.astype(np.uint64) * aq.astype(np.uint64)) >> np.uint64(27)
        return (f0row.astype(np.uint64) + light) & np.uint64(M), int(light.astype(object).sum())


# ------------------------------------------------------- one labelled case
def run_case(tag, claim, beam, K, nq0=None):
    p = T.params(N=2, F=2, D=0.0, decay=0.0, sun_beam=beam)  # D=0 and decay=0: the step is the sun only
    cpu = gc.CpuGlobe(p)
    geom = dict(cpu.geom)
    geom["nq"] = cpu.geom["nq"].copy()
    if nq0 is not None:
        geom["nq"][0] = nq0
    rig = T.FieldRig(p, geom)
    f0 = cpu.get_field()
    rig.set_field(f0)
    G = rig.step(0, K)
    S = int(p.S)
    got = ch0(rig.get_field(), S)
    want, sun_sum = expected(ch0(f0, S), geom["nq"], geom["aq"], gc.sun_vector(p, 0), K, beam)
    got = got.astype(np.uint64)
    same = np.array_equal(got, want.astype(np.uint64)) and int(G["sunin"]) == sun_sum
    print("LABEL %s (%s): GPU %s numpy -> claim %s" % (tag, claim, "==" if same else "!=", "FALSE" if same else "TRUE"))
    if not same:
        d = first_diff(got, want)
        if d is None:
            print("   field equal but sunin differs: gpu=%d numpy=%d" % (int(G["sunin"]), sun_sum))
        else:
            print("   first differing square %d: gpu=%d numpy=%d" % d)
        print("   sunin: gpu=%s numpy=%d" % (G["sunin"], sun_sum))
    return same


# ------------------------------------------------------- L4 fallback totals
def numpy_step(p, geom, field, t, K):
    """Mirror of globe_cpu.CpuGlobe.step (steps 1-3), used only if cpu.step gives no totals."""
    with np.errstate(all="ignore"):
        S, F = int(p.S), int(p.F)
        sv = gc.sun_vector(p, t)
        light = expected(np.zeros(S, dtype=np.uint64), geom["nq"], geom["aq"], sv, K, int(p.sun_beam))[0]
        light = expected(np.zeros(S, dtype=np.uint64), geom["nq"], geom["aq"], sv, K, int(p.sun_beam))[0]
        _, sunin = expected(np.zeros(S, dtype=np.uint64), geom["nq"], geom["aq"], sv, K, int(p.sun_beam))
        ff = flat(field).astype(np.uint64)
        ch = ff[:S]
        ch = (ch + light) & np.uint64(M)
        overflow = bool(int(np.max((ch + light).astype(object))) > M)
        nbr = np.asarray(geom["nbr"], dtype=np.int64).ravel()
        wself = np.asarray(geom["wself"], dtype=np.uint64)
        win = np.asarray(geom["win"], dtype=np.uint64)
        g = np.concatenate([ff[:S].reshape(1, S), ff[S:].reshape(F - 1, S)]).astype(np.uint64)
        out = ((g[:, :, None] * wself[None, :, :]) >> np.uint64(16)).sum(axis=2)
        inn = ((g[:, nbr].reshape(F, S, 4) * win[None, :, :]) >> np.uint64(16)).sum(axis=2)
        new = (g - out + inn) & np.uint64(M)
        if int(np.max(new.astype(object))) > M:
            overflow = True
        i = np.arange(F * S, dtype=np.uint64).reshape(F, S)
        r = fc.pcg(i ^ np.uint64(fc.step_key(p.seed, t)))
        o = (new * np.uint64(int(p.dk)) + r.astype(np.uint64)) >> np.uint64(32)
        keep = (new - o)
        return keep.ravel(), {"sunin": sunin, "total": int(keep.astype(object).sum()),
                              "decay": int(o.astype(object).sum()), "overflow": overflow}


def cpu_totals(p, geom, cpu, L):
    """(totals dict, next_field) from cpu.step's return, falling back to numpy_step."""
    keys = ["sunin", "decay", "total", "overflow"]
    tot = {}
    for k, *alts in [("sunin", "sun_in", "sunlight"), ("decay", "decay_out", "decayout"),
                     ("total", "total_out", "totalout"), ("overflow", "overflow_flag")]:
        v = tget(L, k, *alts)
        if v is not None:
            tot[k] = v
    nf = flat(cpu.get_field())
    if len(tot) == 4 and nf.size == int(p.S) * int(p.F):
        return tot, nf
    nf2, tot2 = numpy_step(p, geom, nf, None, int(cpu.K))
    if not tot:
        tot = tot2
    else:
        for k in keys:
            tot.setdefault(k, tot2[k])
    return tot, nf2
