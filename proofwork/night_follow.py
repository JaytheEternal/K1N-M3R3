# night_follow.py -- follows every sun eater of a saved bonded world for one day: do tied ones last longer in the dark than single ones? It only reads the world.
# Usage: python -B proofwork/night_follow.py selftest | run OUTFOLDER DAYS RUN [RUN ...] | read OUTFOLDER   (RUN without -world.npz)
import gc as garbage
import glob
import os
import sys
import time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gpu"))
import numpy as np

LOOK = 20               # steps between looks: 215 a day
NONE = 0xFFFFFFFF
FOOD = ("grass", "plains")
LIGHT, EVENING, UNKNOWN = 0, 1, 12   # phases; 2 to 11 = in the dark for so many 1/20 days (215 steps each); 12 = dark since before the start
SIZES = (1, 2, 9)       # alone, 2 to 8, 9 or more
STAY = (1 / 3, 2 / 3)
ENERGY = (0.25, 0.5, 1.0, 1.5)
SHAPE = (2, 13, 3, 3, 5)   # food, phase, size, stay, energy
WHAT = ("n", "died", "births", "moved")   # moved: light to dark or dark to light


def matched(n1, k1, n0, k0):
    """Mantel-Haenszel ratio of two rates over matched cells: 1 = the same, below 1 = the first group's is lower"""
    t = np.maximum(n1 + n0, 1)
    down = (k0 * n1 / t).sum()
    return (k1 * n0 / t).sum() / down if down > 0 else np.nan


def lasting(looks, died):
    """share still alive after 0, 1, 2 ... looks in the dark; a creature that comes back to the light counts until then"""
    s, out = 1.0, [1.0]
    for k in range(1, int(looks.max()) + 1 if looks.size else 1):
        risk = np.count_nonzero(looks >= k)
        s *= 1 - np.count_nonzero(died & (looks == k)) / max(risk, 1)
        out.append(s)
    return np.array(out)


def follow(run, out, days):
    import bp_detect as bd
    import bp_ladder
    import bp_terrain
    import body_stats
    import globe_cpu as gc
    import savegame
    w = savegame.load(run + "-world.npz")[0]
    N, Q = int(w.p.N), float(w.p.Q)
    face = np.asarray(w.geom["nq"], float) / 32768.0
    cap = w.p.capacity
    since, first, reborn = np.full(cap, -1, np.int64), np.zeros((cap, 3)), np.zeros(cap, bool)   # look of sunset (-1 light, -2 unknown)
    total, ends = np.zeros((len(WHAT),) + SHAPE), []
    was, looks = None, int(round(days * bd.DAY / LOOK))
    births = np.zeros(cap, np.int64)

    def sun(t):
        return face @ (np.array(gc.sun_vector(w.p, int(t)), float) / 32768.0)
    for k in range(looks + 1):
        P = w.get_parts()
        alive = P[gc.ROW_ALIVE] == 1
        sq = np.zeros(cap, np.int64)
        sq[alive] = (P[gc.ROW_FACE][alive].astype(np.int64) * N + (P[gc.ROW_PU][alive] >> 16)) * N + (P[gc.ROW_PV][alive] >> 16)
        up, later = sun(w.t), sun(w.t + LOOK)
        dark = up[sq] < 0
        if was is not None:
            s, cell, lay, began = was   # began: since[s] as it was at that look; a newborn in a dead one's slot has its own
            gone = ~alive[s] | reborn[s]
            for what, v in (("n", np.ones(s.size)), ("died", gone), ("births", births[s]), ("moved", ~gone & (dark[s] != lay))):
                total[WHAT.index(what)] += np.bincount(cell, v, int(np.prod(SHAPE))).reshape(SHAPE)
            out_of = (began >= 0) & lay & (gone | ~dark[s])   # its night ends here: dead, or in the light again
            q = s[out_of]
            ends.append(np.column_stack([k - began[out_of], gone[out_of], was_way[q], first[q]]))
            since[s[gone & ~reborn[s]]] = -1
        if k == looks:
            q = np.flatnonzero(alive & (since >= 0) & ~reborn)
            ends.append(np.column_stack([k - since[q], np.zeros(q.size), was_way[q], first[q]]))
            break
        way = np.full(cap, -1)
        way[alive] = bp_terrain.ways(P[gc.ROW_A:gc.ROW_A + 4][:, alive])
        body, size = body_stats.bodies(w.bonds(), alive.astype(np.uint32))
        size_class = np.digitize(size, SIZES) - 1
        stay = w.bgenes()[:, 0] / 65536.0
        energy = P[gc.ROW_E] / Q
        s = np.flatnonzero(alive & ((way == 1) | (way == 2)))
        fresh = np.zeros(cap, bool)
        if k == 0:
            since[alive & dark] = -2
        else:
            fresh = alive & dark & (since == -1) & ~reborn
            since[fresh] = k
        since[alive & ~dark] = -1
        first[fresh] = np.stack([size_class[fresh], stay[fresh], energy[fresh]], 1)
        first[reborn & alive, 0] = -1   # born in the dark: not in the list of sunsets, but in the counts
        was_way = way
        spent = np.where(since >= 0, k - since, 0)
        phase = np.where(~dark, np.where((up[sq] < 0.35) & (later[sq] < up[sq]), EVENING, LIGHT), np.where(since == -2, UNKNOWN, 2 + np.minimum(spent * LOOK // 215, 9)))
        cell = np.ravel_multi_index((way[s] - 1, phase[s], size_class[s], np.digitize(stay[s], STAY), np.digitize(energy[s], ENERGY)), SHAPE)
        was = (s, cell, dark[s], since[s].copy())
        reborn[:] = False
        births[:] = 0
        for _ in range(LOOK):
            r = w.step()
            if r["error"] != 0 or r["overflow"]:
                raise RuntimeError("invalid world")
            pair = np.asarray(bp_ladder.birth_pairs(w, r["births"]), np.int64).reshape(-1, 2)
            if len(pair):
                child, parent = pair[:, 0], pair[:, 1]
                np.add.at(births, parent, 1)
                since[child] = since[parent]
                reborn[child] = True
    E = np.concatenate(ends)
    np.savez_compressed(os.path.join(out, os.path.basename(run) + "-night.npz"), total=total, ends=E[E[:, 3] >= 0], days=days)
    del w
    garbage.collect()


def read(path):
    with np.load(path) as z:
        T, E, name = z["total"], z["ends"], os.path.basename(path)[:-10]
    print("==", name)
    for f in (0, 1):
        for label, ph in (("dark", slice(2, 13)), ("light", slice(0, 2))):
            n, died, births, moved = (T[i][f, ph] for i in range(4))
            one, tied = (lambda x: x[:, 0]), (lambda x: x[:, 1:].sum(1))
            rate = lambda k, g: 100 * g(k).sum() / max(g(n).sum(), 1)
            print("  %-6s %-5s looks: single %8d tied %8d | die per look %%: %.2f %.2f, matched x%.2f | births per look %%: %.2f %.2f, matched x%.2f | %s"
                  % (FOOD[f], label, one(n).sum(), tied(n).sum(), rate(died, one), rate(died, tied), matched(tied(n), tied(died), one(n), one(died)),
                     rate(births, one), rate(births, tied), matched(tied(n), tied(births), one(n), one(births)),
                     "back to the light %%: %.2f %.2f, matched x%.2f" % (rate(moved, one), rate(moved, tied), matched(tied(n), tied(moved), one(n), one(moved)))
                     if label == "dark" else "fall into the dark, evening edge %%: %.2f %.2f, matched x%.2f"
                     % tuple([100 * g(moved)[1].sum() / max(g(n)[1].sum(), 1) for g in (one, tied)] + [matched(tied(n)[1], tied(moved)[1], one(n)[1], one(moved)[1])])))
        for who, m in (("single", E[:, 3] == 0), ("tied", E[:, 3] > 0)):
            m = m & (E[:, 2] == f + 1)
            S = lasting(E[m, 0], E[m, 1] > 0)
            half = int(np.argmax(S <= 0.5)) if (S <= 0.5).any() else -1
            print("  %-6s %-6s at sunset: %7d, mean stay %.2f, energy %.2f; half are dead after %s looks (215 = a day); alive after 2, 5, 10, 20, 50 looks in the dark: %s; came back to the light %.0f %%"
                  % (FOOD[f], who, m.sum(), E[m, 4].mean(), E[m, 5].mean(), half, " ".join("%.0f %%" % (100 * S[min(i, len(S) - 1)]) for i in (2, 5, 10, 20, 50)), 100 * (E[m, 1] == 0).mean()))


def selftest():
    rng = np.random.default_rng(1)
    n1, n0 = np.array([9000., 1000.]), np.array([1000., 9000.])
    assert abs(matched(n1, n1 * [.1, .4], n0, n0 * [.1, .4]) - 1) < 1e-9      # same risk in every cell, very different mixes
    assert abs(matched(n1, n1 * [.05, .2], n0, n0 * [.1, .4]) - 0.5) < 1e-9
    life, back = rng.geometric(0.1, 50000), rng.geometric(0.05, 50000)
    S = lasting(np.minimum(life, back), life <= back)
    assert abs(S[5] - 0.9 ** 5) < 0.01 and abs(S[15] - 0.9 ** 15) < 0.01, S[:16]
    print("NIGHT FOLLOW SELFTEST OK")


if __name__ == "__main__":
    if sys.argv[1] == "selftest":
        selftest()
    elif sys.argv[1] == "read":
        for p in sorted(glob.glob(os.path.join(sys.argv[2], "*-night.npz"))):
            read(p)
    else:
        for run in sys.argv[4:]:
            t0 = time.time()
            follow(run, sys.argv[2], float(sys.argv[3]))
            print(os.path.basename(run), "done", round(time.time() - t0), "s", flush=True)
