# bp_smoke.py -- smoke test for job BP-CODE1 (spec BP-1 v1.1 rule B0): the BP-1 world OPTIONS in
# GlobeParams and the SUN SPLIT in the Kinmere GPU sim. With every new option at its default the sim is
# unchanged from the code before this job; with sun_split16 > 0 a share of each square's sunlight goes
# into field channel 2 instead of channel 0, and on forest squares the trees capture light from, and
# drip fruit back into, channels 0 and 2 in the same shares.
# Imports: hashlib, sys, numpy as np, globe_cpu as gc, globe_gpu as gg.
import hashlib
import sys

import numpy as np
import globe_cpu as gc
import world_cpu as wc
import globe_gpu as gg
import bp_world

_MEM = {}   # job BP-CODE2: sums a check leaves for a later check (check 6 -> check 7)

BASE = dict(N=16, F=4, n0=200, capacity=800, seed=3)
FOREST = dict(forests=1, forest_share=0.5, forest_spinup=1.0)


def make_world(**kw):
    return gg.GpuGlobe(gc.GlobeParams(**dict(BASE, **kw)))


def fingerprint(w):
    h = hashlib.md5()
    h.update(np.ascontiguousarray(w.get_field()).tobytes())
    h.update(np.ascontiguousarray(w.get_parts()).tobytes())
    if w.chem_on:
        h.update(np.ascontiguousarray(w.genome()).tobytes())
    return h.hexdigest()


def run(w, n):
    return [w.step() for _ in range(n)]


def check_1():
    """The new options at their defaults leave today's sim bit for bit alone."""
    bad = []
    cases = [
        ("plain", {}, "13dad52322219492c9e0f2dfd0aa0584"),
        ("chem_k=1024", dict(chem_k=1024), "ebcb316daeca9807d79d1088c4ce62df"),
        ("forest", dict(FOREST), "0cb27a72523b28d76f2df0a7dd55a1ab"),
        ("tox", dict(tox_on=1, tox_hz16=2048, tox_mk16=65536, tox_tc16=16384),
         "13b9c9b575e8aeb1dcd56903382da3dd"),
        ("explicit defaults", dict(sun_split16=0, bp_on=0, bp_link=1, bp_hz16=0, bp_noimm=0),
         "13dad52322219492c9e0f2dfd0aa0584"),
    ]
    out = []
    for label, kw, want in cases:
        w = make_world(**kw)
        run(w, 100)
        fp = fingerprint(w)
        out.append(label + " " + fp)
        if fp != want:
            bad.append(label + " fingerprint " + fp + " expected " + want)
    return bad, "; ".join(out)


def check_2():
    """Sun split, no forests: half the sunlight lands on channel 2, the sun itself is untouched."""
    bad = []
    wa = make_world()
    A = run(wa, 100)
    wb = make_world(sun_split16=32768)
    B = run(wb, 100)
    for i, (a, b) in enumerate(zip(A, B)):
        if b["error"] != 0:
            bad.append("step " + str(i) + " sun_split16=32768 error " + str(b["error"]))
        if b["overflow"]:
            bad.append("step " + str(i) + " sun_split16=32768 overflow")
        if a["sun_in"] != b["sun_in"]:
            bad.append("step " + str(i) + " sun_in " + str(a["sun_in"]) + " != " + str(b["sun_in"]))
    fa = np.ascontiguousarray(wa.get_field()).astype(np.uint64)
    fb = np.ascontiguousarray(wb.get_field()).astype(np.uint64)
    ch = [int(f.sum(dtype=np.uint64)) for f in fb]
    cha = [int(f.sum(dtype=np.uint64)) for f in fa]
    if ch[2] <= cha[2]:
        bad.append("B channel 2 total " + str(ch[2]) + " not above A's " + str(cha[2]))
    if ch[0] >= cha[0]:
        bad.append("B channel 0 total " + str(ch[0]) + " not below A's " + str(cha[0]))
    return bad, ("A ch0 " + str(cha[0]) + " A ch2 " + str(cha[2]) +
                 " | B ch0 " + str(ch[0]) + " B ch2 " + str(ch[2]))


def check_3():
    """Sun split with forests: trees take and drip light from channels 0 and 2 in the same shares."""
    bad = []
    r32 = run(make_world(**dict(FOREST, sun_split16=32768)), 300)
    a_bad = 0
    for i, r in enumerate(r32):
        if r["error"] != 0 or r["overflow"]:
            a_bad += 1
            bad.append("ss16=32768 step " + str(i) + " error " + str(r["error"]) +
                       " overflow " + str(r["overflow"]))
    r65 = run(make_world(**dict(FOREST, sun_split16=65536)), 300)
    b_bad = 0
    first_ov = None
    for i, r in enumerate(r65):
        if r["overflow"] and first_ov is None:
            first_ov = i
        if not r["overflow"] and r["error"] != 0:
            b_bad += 1
            bad.append("ss16=65536 step " + str(i) + " error " + str(r["error"]) +
                       " with overflow False")
    wcap = make_world(**dict(FOREST, sun_split16=65536, energy_cap=4))
    c_bad = 0
    for i, r in enumerate(run(wcap, 300)):
        if r["error"] != 0 or r["overflow"]:
            c_bad += 1
            bad.append("ss16=65536 cap4 step " + str(i) + " error " + str(r["error"]) +
                       " overflow " + str(r["overflow"]))
    maxE = int(np.ascontiguousarray(wcap.get_parts())[wc.ROW_E].max())
    if maxE > wcap.ecap_q:
        c_bad += 1
        bad.append("ss16=65536 cap4 maxE " + str(maxE) + " above ecap_q " + str(wcap.ecap_q))
    return bad, ("a bad " + str(a_bad) + " | b bad " + str(b_bad) + " first overflow " +
                 str(first_ov) + " | c bad " + str(c_bad) + " maxE " + str(maxE) +
                 " cap " + str(wcap.ecap_q))


def check_4():
    """Guards: bad option values raise, and the CPU sim refuses the new GPU-only options."""
    bad = []
    params = [("sun_split16=65537", dict(sun_split16=65537)),
              ("F=3 sun_split16=100", dict(F=3, sun_split16=100)),
              ("bp_on=2", dict(bp_on=2)),
              ("bp_link=2", dict(bp_link=2)),
              ("bp_noimm=2", dict(bp_noimm=2)),
              ("bp_hz16=65537", dict(bp_hz16=65537)),
              ("bp_on=1 tox_on=1", dict(bp_on=1, tox_on=1)),
              ("bp_on=1 F=3", dict(bp_on=1, F=3)),
              ("bp_on=1 poison_f16=4096", dict(bp_on=1, poison_f16=4096))]
    for label, kw in params:
        try:
            gc.GlobeParams(**kw)
            bad.append("no raise for " + label)
        except (AssertionError, ValueError):
            pass
    for extra in (dict(sun_split16=100), dict(bp_on=1)):
        try:
            gc.CpuGlobe(gc.GlobeParams(N=16, F=4, n0=10, capacity=40, **extra))
            bad.append("no ValueError for CpuGlobe " + repr(extra))
        except ValueError:
            pass
    return bad, str(len(params) + 2) + " guards raised"


def check_5():
    """Harmless BP link (bhz16 = 0): the ledger still balances, no harm, but the waste KIND changes."""
    bad = []
    w = make_world(bp_on=1, bp_hz16=0)
    r = run(w, 300)
    for i, x in enumerate(r):
        if x["error"] != 0:
            bad.append("step " + str(i) + " error " + str(x["error"]))
        if x["overflow"]:
            bad.append("step " + str(i) + " overflow")
        if x["harm_out"] != 0 or x["toxused_out"] != 0:
            bad.append("step " + str(i) + " harm_out " + str(x["harm_out"]) +
                       " toxused_out " + str(x["toxused_out"]))
    w100 = make_world(bp_on=1, bp_hz16=0)
    run(w100, 100)
    p100 = fingerprint(w100)
    plain = make_world()
    run(plain, 100)
    if p100 == fingerprint(plain):
        bad.append("bp_on fingerprint " + p100 + " equals the plain world's")
    return bad, "fp " + p100


def check_6():
    """Harm: bp_hz16 = 16384, plain and with the sun split; every step error 0, no overflow,
    toxused 0 (v1.5 exposure)."""
    bad = []
    arms = [("as is", {}), ("sun split", dict(sun_split16=32768))]
    sums = []
    for label, extra in arms:
        w = make_world(bp_on=1, bp_hz16=16384, **extra)
        r = run(w, 300)
        sh = 0
        su = 0
        for i, x in enumerate(r):
            if x["error"] != 0:
                bad.append(label + " step " + str(i) + " error " + str(x["error"]))
            if x["overflow"]:
                bad.append(label + " step " + str(i) + " overflow")
            if x["toxused_out"] != 0:
                bad.append(label + " step " + str(i) + " toxused_out " + str(x["toxused_out"]) + " not 0")
            sh += x["harm_out"]
            su += x["toxused_out"]
        sums.append((label, sh, su))
        if sh <= 0:
            bad.append(label + " summed harm_out " + str(sh) + " not above 0")
    _MEM["c6_first_harm"] = sums[0][1]
    return bad, " | ".join(l + " harm " + str(h) + " tox " + str(t) for l, h, t in sums)


def check_7():
    """No immunity (bp_noimm = 1): the harm strength goes up, so more harm_out than with immunity."""
    bad = []
    w = make_world(bp_on=1, bp_hz16=16384, bp_noimm=1)
    r = run(w, 300)
    for i, x in enumerate(r):
        if x["error"] != 0:
            bad.append("step " + str(i) + " error " + str(x["error"]))
    su = sum(x["harm_out"] for x in r)
    want = _MEM.get("c6_first_harm", 0)
    if not su > want:
        bad.append("summed harm_out " + str(su) + " not above check 6's " + str(want))
    return bad, "harm " + str(su) + " vs check 6 " + str(want)


def check_8():
    """Branch: unlink_copy matches the ring source, the dials land, the two arms meet, bad dials raise."""
    bad = []
    X = make_world(bp_on=1, bp_hz16=0)
    Y = make_world(bp_on=1, bp_hz16=0)
    run(X, 100)
    run(Y, 100)
    bp_world.branch(X, bp_link=0, bp_hz16=16384)
    bp_world.branch(Y, bp_link=0, bp_hz16=16384)
    parts = X.get_parts()
    alive = parts[gc.ROW_ALIVE] == 1
    for j in range(4):
        if not np.array_equal(parts[gc.ROW_A + 4 + j, alive], parts[gc.ROW_A + (j + 3) % 4, alive]):
            bad.append("X row " + str(gc.ROW_A + 4 + j) + " is not the ring source " + str((j + 3) % 4))
    if X.p.bp_link != 0:
        bad.append("X bp_link " + str(X.p.bp_link) + " not 0")
    if X.p.bp_hz16 != 16384:
        bad.append("X bp_hz16 " + str(X.p.bp_hz16) + " not 16384")
    rx = run(X, 100)
    ry = run(Y, 100)
    for i, x in enumerate(rx):
        if x["error"] != 0:
            bad.append("X step " + str(i) + " error " + str(x["error"]))
    for i, y in enumerate(ry):
        if y["error"] != 0:
            bad.append("Y step " + str(i) + " error " + str(y["error"]))
    if fingerprint(X) != fingerprint(Y):
        bad.append("X fingerprint " + fingerprint(X) + " != Y " + fingerprint(Y))
    try:
        X.set_bp_dials(bp_on=0)
        bad.append("no ValueError for X.set_bp_dials(bp_on=0)")
    except ValueError:
        pass
    try:
        make_world().set_bp_dials(bp_hz16=1)
        bad.append("no ValueError for a bp_on 0 world's set_bp_dials")
    except ValueError:
        pass
    return bad, "link " + str(X.p.bp_link) + " hz " + str(X.p.bp_hz16) + " X==Y " + str(fingerprint(X) == fingerprint(Y))


def check_9():
    """Spec BP-RUN births log: bp_on worlds without brains get (child, parent) pairs each step, and the log
    does not change the world (switching it off on the GPU keeps the fingerprints equal)."""
    bad = []
    w = make_world(bp_on=1, mut_sigma=0.0)
    total = 0
    for i in range(200):
        r = w.step()
        P = w.get_parts()
        if len(w.last_births) != r["births"]:
            bad.append("step " + str(i) + " last_births " + str(len(w.last_births))
                       + " != births " + str(r["births"]))
        for child, parent in w.last_births:
            c = int(child)
            p = int(parent)
            if P[gc.ROW_ALIVE, c] != 1:
                bad.append("step " + str(i) + " child slot " + str(c) + " not alive")
            if not np.array_equal(P[gc.ROW_A:gc.ROW_A + 4, c], P[gc.ROW_A:gc.ROW_A + 4, p]):
                bad.append("step " + str(i) + " child " + str(c) + " rows 7..10 != parent " + str(p))
        total += r["births"]
    if total <= 0:
        bad.append("summed births " + str(total) + " not above 0")
    X = make_world(bp_on=1)
    Y = make_world(bp_on=1)
    Y.queue.write_buffer(Y.ch_buf, 72, np.array([0], np.uint32))   # blog off on the GPU only
    run(X, 200)
    run(Y, 200)
    fx = fingerprint(X)
    fy = fingerprint(Y)
    if fx != fy:
        bad.append("X fingerprint " + fx + " != Y " + fy)
    w0 = make_world()
    if w0.blog != 0:
        bad.append("bp_on 0 world blog " + str(w0.blog) + " != 0")
    return bad, ("births " + str(total) + " X==Y " + str(fx == fy) + " blog0 " + str(w0.blog))


def check_10():
    """F3-lite (spec BP-1 v1.7): labels on never change the world; food, harm and deaths per label sum to the step
    totals; a child takes its parent's label; a second read is zero; a bp_on 0 world refuses labels."""
    bad = []
    X = make_world(bp_on=1, bp_hz16=16384)
    Y = make_world(bp_on=1, bp_hz16=16384)
    X.set_guild_labels((np.arange(X.p.capacity) % 5).astype(np.uint32))
    sf = 0
    sh = 0
    sd = 0
    kids = 0
    for i in range(200):
        r = X.step()
        sf += r["absorbed"]
        sh += r["harm_out"]
        sd += r["deaths"]
        gl = np.frombuffer(X.device.queue.read_buffer(X.glab_buf), np.uint32)
        for child, parent in X.last_births:
            kids += 1
            if gl[int(child)] != gl[int(parent)]:
                bad.append("step " + str(i) + " child " + str(int(child)) + " label != parent's")
    run(Y, 200)
    food, harm, deaths = X.read_guild_totals()
    if int(food.sum()) != sf:
        bad.append("food per label sums to " + str(int(food.sum())) + " not " + str(sf))
    if int(harm.sum()) != sh:
        bad.append("harm per label sums to " + str(int(harm.sum())) + " not " + str(sh))
    if int(deaths.sum()) != sd:
        bad.append("deaths per label sum to " + str(int(deaths.sum())) + " not " + str(sd))
    if sh <= 0:
        bad.append("summed harm_out " + str(sh) + " not above 0")
    if int((food > 0).sum()) < 2:
        bad.append("food > 0 on fewer than 2 labels")
    if kids <= 0:
        bad.append("no births in 200 steps")
    same = fingerprint(X) == fingerprint(Y)
    if not same:
        bad.append("labels on changed the world: X fingerprint != Y")
    f2, h2, d2 = X.read_guild_totals()
    if f2.any() or h2.any() or d2.any():
        bad.append("second read not zero")
    try:
        make_world().set_guild_labels(np.zeros(800, np.uint32))
        bad.append("no ValueError for a bp_on 0 world's set_guild_labels")
    except ValueError:
        pass
    return bad, ("food " + str(sf) + " harm " + str(sh) + " deaths " + str(sd) + " kids " + str(kids)
                 + " X==Y " + str(same))


def main():
    ok = True
    for name, fn in (("check_1", check_1), ("check_2", check_2), ("check_3", check_3),
                     ("check_4", check_4), ("check_5", check_5), ("check_6", check_6),
                     ("check_7", check_7), ("check_8", check_8), ("check_9", check_9), ("check_10", check_10)):
        bad, note = fn()
        if bad:
            ok = False
            for b in bad[:6]:
                print("FAIL", name, b)
        print(name, ("PASS " if not bad else "FAIL ") + note)
    if ok:
        print(" BP SMOKE OK")
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
