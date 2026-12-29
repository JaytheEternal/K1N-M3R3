# sun_run.py -- how long do creatures of a saved world stay in the light? Carries the world on and only reads it (spec-SUNTIME.md does the counting).
# Usage: python -B proofwork/suntime/sun_run.py run OUTFOLDER DAYS WORLD [WORLD ...]  |  read OUTFOLDER      (WORLD without -world.npz)
import gc as garbage
import glob
import os
import sys
import time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "gpu")]
import numpy as np
import sun_time as st

LOOK = 20       # steps between looks: 215 a day
A_DAY = 215.0
WAYS = ("waste", "grass", "plains", "own waste", "everything")
C = {k: i for i, k in enumerate(st.COLS)}


class NoCopy(np.ndarray):
    """astype to the type it already has gives the array itself, not a second 1.5 GB"""
    def astype(self, dtype, *a, **k):
        return self if self.dtype == dtype else super().astype(dtype, *a, **k)


def lean_loading():
    """The same bytes go to the card, but each piece of the brains is sent off before the next is made: otherwise all of them wait in memory at once."""
    import brain_v2
    todo = brain_v2.GpuBrainsV2._pieces
    if getattr(todo, "lean", False):
        return

    def pieces(self):
        for x in todo(self):
            yield x
            self.device.queue.submit([])
            self.device.queue.read_buffer(self.HSb, 0, 4)      # waits until the piece has arrived
    pieces.lean = True
    brain_v2.GpuBrainsV2._pieces = pieces
    box = np.lib.npyio.NpzFile
    take = box.__getitem__
    box.__getitem__ = lambda self, key: take(self, key).view(NoCopy) if key == "bw2" else take(self, key)


def follow(run, out, days):
    import bp_detect as bd
    import bp_ladder
    import bp_terrain
    import globe_cpu as gc
    import savegame
    lean_loading()
    w = savegame.load(run + "-world.npz")[0]
    garbage.collect()
    N, cap = int(w.p.N), w.p.capacity
    assert bd.DAY == LOOK * A_DAY == w.p.day_steps
    t, home, new = st.SunTime(cap), np.zeros(cap, np.int64), np.ones(cap, bool)
    looks = int(round(days * A_DAY))
    low, face = w.light_mult() == 0, np.asarray(w.geom["nq"], float) / 32768.0      # lowlands get no light, but have day and night all the same
    land = np.zeros((4, 5, 2, 2), np.int64)      # LAND: creatures seen, newborns, crossings, summed age; by way, lowland, daytime
    east = np.arctan2(face[:, 1], face[:, 0])
    clock = np.zeros((5, 12))                    # LOWLANDS by local time (0 = midnight, 6 = noon): waste, squares, waste eaters, their newborns, all others
    born_at, was_low, was_there = np.zeros(cap, np.int64), np.zeros(cap, bool), np.zeros(cap, bool)
    where, fresh, lines = np.zeros((looks, 5, 2), np.int64), np.zeros((5, 2), np.int64), []      # where: living creatures by way, dark or light, at each look
    for k in range(looks):
        for _ in range(LOOK):
            r = w.step()
            if r["error"] != 0 or r["overflow"]:
                raise RuntimeError("invalid world")
            pair = np.asarray(bp_ladder.birth_pairs(w, r["births"]), np.int64).reshape(-1, 2)
            if k and len(pair):            # before the first look nobody is followed yet
                t.births(pair)
                new[pair[:, 0]] = True
        P = w.get_parts()
        alive = P[gc.ROW_ALIVE] == 1
        sq, way = np.zeros(cap, np.int64), np.zeros(cap, np.int64)
        sq[alive] = (P[gc.ROW_FACE][alive].astype(np.int64) * N + (P[gc.ROW_PU][alive] >> 16)) * N + (P[gc.ROW_PV][alive] >> 16)
        way[alive] = bp_terrain.ways(P[gc.ROW_A:gc.ROW_A + 4][:, alive])
        lit, trees = w.light() > 0, w.forest.cover_soil()[0] == 255   # 255 = trees (forest.wgsl)
        start = alive & new
        home[start] = sq[start]            # the stay-at-home twin's square
        day = (face @ np.array(gc.sun_vector(w.p, int(w.t)), float)) > 0
        born_at[start] = k
        cell = way * 4 + low[sq] * 2 + day[sq]
        moved = alive & was_there & ~new & (low[sq] != was_low)
        if k >= A_DAY:                     # day 2, a full turn of the sun
            sx, sy, _ = gc.sun_vector(w.p, int(w.t))
            hour = np.floor(((east - np.arctan2(sy, sx)) / (2 * np.pi) + 0.5) % 1 * 12).astype(np.int64) % 12
            F = np.asarray(w.get_field()).reshape(4, -1)
            eats, here = way == 0, low[sq]
            for i, (q, v) in enumerate(((np.flatnonzero(low), (F[1].astype(float) + F[3])[low]), (np.flatnonzero(low), None), (sq[alive & here & eats], None),
                                        (sq[start & here & eats], None), (sq[alive & here & ~eats], None))):
                clock[i] += np.bincount(hour[q], v, minlength=12)
            for i, (m, v) in enumerate(((alive, None), (start, None), (moved, None), (alive, k - born_at[alive]))):
                land[i] += np.bincount(cell[m], v, minlength=20).reshape(5, 2, 2).astype(np.int64)
        was_low, was_there = low[sq], alive
        if k:
            fresh += np.bincount(way[start] * 2 + lit[sq[start]], minlength=10).reshape(5, 2)   # newborns: in the light at their first look?
        new[:] = False
        t.look(alive, way, lit[sq] & alive, trees[sq] & alive, lit[home] & alive)
        where[k] = np.bincount(way[alive] * 2 + lit[sq[alive]], minlength=10).reshape(5, 2)
        if k >= A_DAY and k % 21 == 0:     # day 2 on: the family lines have had a whole day to build up
            lines.append(np.column_stack([way[alive], t.streak[alive], t.line[alive], lit[sq[alive]]]))
    np.savez_compressed(os.path.join(out, os.path.basename(run) + "-sun.npz"), rows=t.finish(), where=where, fresh=fresh, land4=land, clock=clock, lines=np.concatenate(lines), days=days,
                        land=(w.light_mult() > 0).mean(), trees=trees.mean())
    del w
    garbage.collect()


def read(path):
    with np.load(path) as z:
        R, W, F, L, D, K, land = z["rows"], z["where"], z["fresh"], z["lines"], z["land4"], z["clock"], float(z["land"])
    print("==", os.path.basename(path)[:-8], "| rows", len(R), "| squares that ever get light %.0f %%, of all places and times %.0f %%" % (100 * land, 50 * land))
    for g in range(6):
        pick = (lambda x: np.ones(len(x), bool)) if g == 5 else (lambda x: x[:, 0] == g)
        r, l = R[pick(R)], L[pick(L)]
        at = W.sum(1) if g == 5 else W[:, g]
        b = r[(r[:, C["born"]] == 1)]
        early = b[b[:, C["looks"]] > 0]
        dead = early[early[:, C["dead"]] == 1]
        if len(early) < 1000:
            continue
        n, day = early[:, C["looks"]], early[:, C["best"]] / A_DAY
        s = lambda k, x=early: 100 * x[:, C[k]].sum() / x[:, C["looks"]].sum()
        f = F.sum(0) if g == 5 else F[g]
        print("%-10s living now in light %.0f %% | born and seen %d, gone before the first look %d, alive at the end %.0f %%" % (
            "ALL" if g == 5 else WAYS[g], 100 * at[:, 1].sum() / at.sum(), len(early), len(b) - len(early), 100 * (early[:, C["dead"]] == 0).mean()))
        q = lambda v: " ".join("%.3f" % st.top(v, x) for x in (0.5, 0.25, 0.1, 0.01))
        each = 100 * early[:, C["lit"]] / n
        twin = 100 * early[:, C["home"]] / n
        print("   life in days, half / top quarter / tenth / hundredth begin at:", q(n / A_DAY), "(dead ones only:", q(dead[:, C["looks"]] / A_DAY) + ")")
        print("   longest unbroken stretch in light, days:                    ", q(day), "| over half a day: %.2f %%" % (100 * (day > 0.5).mean()))
        print("   time in light %.1f %%, twin that stays at the birthplace %.1f %%, under trees %.1f %% | mean over lives %.1f against %.1f, median %.0f | newborns first seen in the dark %.0f %%" % (
            s("lit"), s("home"), s("shade"), each.mean(), twin.mean(), np.median(each), 100 * f[0] / f.sum()))
        for lo, hi in ((1, 5), (6, 21), (22, 64), (65, 10 ** 6)):
            m = (n >= lo) & (n <= hi)
            if m.sum() > 200:
                print("     lives of %3d to %-7d looks: %5.1f %% of lives, in light %.0f %%, twin %.0f %%" % (lo, hi, 100 * m.mean(), s("lit", early[m]), s("home", early[m])))
        inlit = l[l[:, 3] == 1]
        print("   living on day 2, in the light: own stretch", q(inlit[:, 1] / A_DAY), "| family line", q(inlit[:, 2] / A_DAY), "| line over half a day %.0f %%, over a day %.0f %%" % (
            100 * (inlit[:, 2] > A_DAY / 2).mean(), 100 * (inlit[:, 2] > A_DAY).mean()))


    print("  day 2, creatures at a time by place; newborns and crossings in %% of them per look; mean age in days (those there at the start count from the start)")
    for g in range(5):
        for lo in (0, 1):
            n, new, moved, age = (D[i, g, lo].astype(float) for i in range(4))
            if n.sum() / A_DAY > 200:
                print("   %-10s %-8s day %7.0f night %7.0f | newborns %.2f, %.2f | come in from the other kind of land %.2f, %.2f | age %.2f, %.2f" % (
                    WAYS[g], ("land", "lowland")[lo], *(n[::-1] / A_DAY), *(100 * new[::-1] / n[::-1]), *(100 * moved[::-1] / n[::-1]), *(age[::-1] / n[::-1] / A_DAY)))


    print("  lowlands by local time, 12 steps from midnight round to midnight (step 6 starts at noon); each row against its own mean")
    for name, v in (("waste per square", K[0] / K[1]), ("waste eaters", K[2] / K[1]), ("their newborns", K[3] / K[1]), ("newborns per eater", K[3] / K[2]), ("everyone else", K[4] / K[1])):
        print("   %-20s" % name, " ".join("%.2f" % x for x in v / v.mean()))


if __name__ == "__main__":
    if sys.argv[1] == "read":
        for p in sorted(glob.glob(os.path.join(sys.argv[2], "*-sun.npz"))):
            read(p)
    else:
        if float(sys.argv[3]) < 2:
            raise SystemExit("DAYS must be 2 or more: the first day only lets the family lines build up")
        os.makedirs(sys.argv[2], exist_ok=True)
        for run in sys.argv[4:]:
            t0 = time.time()
            follow(run, sys.argv[2], float(sys.argv[3]))
            print(os.path.basename(run), "done", round(time.time() - t0), "s", flush=True)
