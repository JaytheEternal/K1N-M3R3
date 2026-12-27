# herd_probe.py -- test 1 of PROJECTS/bonding/herding.md: what each direction sense does to the movement, measured by taking it away for one step.
# Usage: python -B proofwork/herd_probe.py selftest | probe TMPFILE.npz C1-world.npz OUT.csv
import csv
import gc as garbage
import json
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "gpu"))
import numpy as np
import bp_detect as bd
import bp_ladder
import bp_terrain
import globe_cpu as gc
import savegame
import terrain

START = os.path.join(HERE, "..", "runs", "natural", "nat-mixed-s1-world.npz")
MOMENTS = [int((k + 0.5) * bd.DAY / 8) for k in range(8)]
# name: (the two sense rows, layer: crowd or a field channel)
SENSES = {"others": ((9, 10), "crowd"), "sun food 1": ((1, 2), 0), "sun food 2": ((11, 12), 2), "waste 1": ((13, 14), 1), "waste 3": ((15, 16), 3)}
WAY = ("waste", "grass", "plains", "own waste", "everything")
STEADY = 10.0   # 1 / (1 - damping 0.9)


def without(table, slots):
    """the sense table text without some rows: they then read 0, 'no slope here'"""
    keep = [r for r in table.split(";") if int(r.split()[0]) not in slots]
    if len(keep) != len(table.split(";")) - len(slots):
        raise ValueError("sense rows %s are not all in the table" % (slots,))
    return ";".join(keep)


def pull(dv, slope, speed):
    """mean of (change of speed along the slope's direction) * STEADY / usual speed; creatures without a slope count as 0"""
    size = np.hypot(slope[:, 0], slope[:, 1])
    along = (dv * slope).sum(1) / np.maximum(size, 1e-12)
    return float(np.where(size > 0, along, 0.0).mean() * STEADY / speed)


def setup():
    """the clean day's world at its start, as bp_terrain.run makes it"""
    w = bd.load(START)
    w.set_bp_dials(bp_hz16=0, mut_sigma=bp_ladder.MUT)
    w.set_brain_size(0, 0)
    regions, sham = bp_terrain.ARMS["nat"]
    w.set_terrain(terrain.build(w.p, w.geom, w.K, regions=regions, sham=sham, natural=True), 32768)
    alive = np.flatnonzero(w.get_parts()[gc.ROW_ALIVE] == 1)
    fam = np.full(w.p.capacity, 0xFFFFFFFF, np.uint32)
    fam[alive] = alive
    w.set_family(fam)
    w.set_bgenes(11)
    return w


def save(w, path):
    """not compressed: 1.6 GB, but much faster"""
    packed, np.savez_compressed = np.savez_compressed, np.savez
    try:
        savegame.save(w, path)
    finally:
        np.savez_compressed = packed


def one_step(path, table=None):
    """(state before, state after one step, nbr) with another sense table when given"""
    real = gc.GlobeParams

    def params(**settings):
        if table is not None:
            settings["brain_table"] = without(settings["brain_table"], table)
        return real(**settings)
    gc.GlobeParams = params   # only while the world is loaded
    try:
        w = savegame.load(path)[0]
    finally:
        gc.GlobeParams = real
    if table is not None and len(w.p.brain_table.split(";")) != 18:
        raise RuntimeError("the sense was not taken away")
    P0 = w.get_parts()
    field = np.asarray(w.get_field()).astype(np.int64)
    nbr = np.asarray(w.geom["nbr"]).reshape(-1, 4)
    w.step()
    P1 = w.get_parts()
    del w
    garbage.collect()
    return P0, P1, nbr, field


def velocity(P, m):
    return np.stack([P[r, m].view(np.int32) for r in (gc.ROW_VU, gc.ROW_VV)], 1).astype(np.float64) / 65536


def probe(path, c1, out):
    rng = np.random.default_rng(1)
    rows = []
    w = setup()
    for c in range(1, bd.DAY + 1):
        w.step()
        if c not in MOMENTS:
            continue
        save(w, path)   # one world in memory at a time: this one goes, and comes back from the file
        del w
        garbage.collect()
        P0, Pn, nbr, field = one_step(path)
        N = int(round((nbr.shape[0] / 6) ** 0.5))
        live = P0[gc.ROW_ALIVE] == 1
        sq = ((P0[gc.ROW_FACE].astype(np.int64) * N + (P0[gc.ROW_PU] >> 16)) * N + (P0[gc.ROW_PV] >> 16))
        crowd = np.bincount(sq[live], minlength=nbr.shape[0])
        same = one_step(path)[1]
        for name, (slots, layer) in SENSES.items():
            Pb = one_step(path, slots)[1]
            m = live & (Pn[gc.ROW_ALIVE] == 1) & (Pb[gc.ROW_ALIVE] == 1) & (Pn[gc.ROW_FACE] == P0[gc.ROW_FACE]) & (Pb[gc.ROW_FACE] == P0[gc.ROW_FACE])
            dv = velocity(Pn, m) - velocity(Pb, m)
            zero = float(np.abs(velocity(Pn, m) - velocity(same, m)).max())
            v = np.hypot(*velocity(P0, m).T)
            L = crowd if layer == "crowd" else field[layer]
            s = sq[m]
            slope = np.stack([L[nbr[s, 0]] - L[nbr[s, 1]], L[nbr[s, 2]] - L[nbr[s, 3]]], 1).astype(np.float64)
            way = bp_terrain.ways(P0[gc.ROW_A:gc.ROW_A + 4][:, m])
            for k in range(5):
                q = way == k
                rows.append(dict(step=c, sense=name, way=WAY[k], n=int(q.sum()), pull=pull(dv[q], slope[q], v[q].mean()),
                                 stranger=pull(dv[q], slope[q][rng.permutation(int(q.sum()))], v[q].mean()),
                                 size=float(np.hypot(*dv[q].T).mean() * STEADY / v[q].mean()), same_twice=zero))
        print("moment", c, "done", flush=True)
        w = savegame.load(path)[0]
    a, b = w.get_parts(), np.load(c1)["parts"]
    m = a[gc.ROW_ALIVE] == 1
    print("same world as the clean day:", bool(np.array_equal(m, b[gc.ROW_ALIVE] == 1) and np.array_equal(a[:, m], b[:, m])), int(m.sum()), "creatures")
    os.remove(path)
    with open(out, "w", newline="") as fh:
        o = csv.DictWriter(fh, list(rows[0]))
        o.writeheader()
        o.writerows(rows)
    report(rows)


def report(rows):
    print("same senses twice, biggest change:", max(r["same_twice"] for r in rows))
    for name in SENSES:
        for k in WAY:
            g = [r for r in rows if r["sense"] == name and r["way"] == k]
            p = np.array([r["pull"] for r in g])
            word = "SEEKS" if p.mean() >= 0.05 and (p > 0).all() else "AVOIDS" if p.mean() <= -0.05 and (p < 0).all() else "no clear pull"
            print("%-11s %-11s pull %+6.1f %% (from %+6.1f to %+6.1f)  random direction %+5.2f %%  any effect %5.1f %%  %s"
                  % (name, k, 100 * p.mean(), 100 * p.min(), 100 * p.max(), 100 * np.mean([r["stranger"] for r in g]), 100 * np.mean([r["size"] for r in g]), word))


def selftest():
    rng = np.random.default_rng(2)
    slope = rng.integers(-3, 4, (200000, 2)).astype(float)
    size = np.hypot(*slope.T)
    unit = slope / np.maximum(size, 1)[:, None] * (size > 0)[:, None] / np.where(size > 0, size / np.maximum(size, 1), 1)[:, None]
    noise = rng.normal(0, 0.01, slope.shape)
    want = 0.002 * (size > 0).mean() * STEADY / 0.3
    got = [pull(noise + s * 0.002 * unit, slope, 0.3) for s in (1, -1, 0)]
    turned = pull(noise + 0.002 * unit[:, ::-1] * [1, -1], slope, 0.3)   # sideways: no pull
    ok = abs(got[0] - want) < 0.003 and abs(got[1] + want) < 0.003 and abs(got[2]) < 0.003 and abs(turned) < 0.003
    t = "0 noise size=127; 9 rel_u crowd scale=1 floor=1; 10 rel_v crowd scale=1 floor=1; 11 x"
    ok = ok and [r.split()[0] for r in without(t, (9, 10)).split(";")] == ["0", "11"]
    try:
        without(t, (5, 6))
        ok = False
    except ValueError:
        pass
    print("made-up seekers, avoiders, neither, sideways:", [round(x, 4) for x in got], round(turned, 4), "expected", round(want, 4))
    print("HERD PROBE SELFTEST", "OK" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    if sys.argv[1] == "selftest":
        sys.exit(selftest())
    probe(*sys.argv[2:])
