# swap_run.py -- early against late brains in one world (PROJECTS/brainswap/brainswap.md). The world's rules are untouched; only who holds which brain changes.
# Usage: python -B proofwork/brainswap/swap_run.py unpack TMP | run RUN OUT TMP [DAYS] | read OUT | settle OUT        RUN = mixed-early, mixed-late, spec-early, spec-late, mixed-same; the first four also with -2 (the waste eater follow-up)
import glob
import os
import shutil
import sys
import time
import zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path[:0] = [HERE, os.path.join(ROOT, "gpu"), os.path.join(HERE, "..", "suntime")]
import numpy as np
import swap_count as sc

STAGE = "F:/Kinmere-data/bonding/stage1/"
WORLDS = {"mixed": (os.path.join(ROOT, "runs/natural/nat-mixed-s1-world.npz"), STAGE + "s1-mixed-free-world.npz", 21),
          "spec": (os.path.join(ROOT, "runs/natural/nat-spec-s7-world.npz"), STAGE + "s1-spec-free-world.npz", 27)}
SEEDS = {"mixed-early": 101, "mixed-late": 102, "spec-early": 103, "spec-late": 104, "mixed-same": 105, "mixed-early-2": 106, "mixed-late-2": 107, "spec-early-2": 108, "spec-late-2": 109}
WAYS = ("waste", "grass", "plains", "own waste", "everything")
LOOK, DAY = 20, 4300
HALF = DAY // 2           # the books are kept per half day
BLOCKS = 20               # founders of each half in random blocks, for the noise of the oldest ages
SNAPS = (420, 1080, 2140, 4300, 8600)      # steps at which every line's living members are counted: 0.1, 0.25, 0.5, 1, 2 days


def raw(tmp, path):
    return os.path.join(tmp, os.path.basename(path)[:-4] + "-bw2.npy")


def unpack(tmp):
    os.makedirs(tmp, exist_ok=True)
    for early, late, _ in WORLDS.values():
        for p in (early, late):
            with zipfile.ZipFile(p).open("bw2.npy") as a, open(raw(tmp, p), "wb") as b:
                shutil.copyfileobj(a, b, 1 << 24)


def who(path):
    """Slot, way of life and lowland of every living creature, in the order of the file's brain rows."""
    import bp_terrain
    import globe_cpu as gc
    with np.load(path) as z:
        P, slots, light, N = z["parts"], z["bslots"].astype(np.int64), z["tlight"], 128
    assert np.array_equal(np.sort(slots), np.flatnonzero(P[gc.ROW_ALIVE] == 1)) and len(light) == 6 * N * N
    return slots, bp_terrain.ways(P[gc.ROW_A:gc.ROW_A + 4][:, slots]), light[squares(P[:, slots], N)] == 0


def squares(P, N):
    import globe_cpu as gc
    return (P[gc.ROW_FACE].astype(np.int64) * N + (P[gc.ROW_PU] >> 16)) * N + (P[gc.ROW_PV] >> 16)


def draw(way, low, other_way, own, g):
    """Per creature: half (1 = late brain), donor row, donor from the other file? Halves within diet and place, donors within diet, nobody keeps its own brain."""
    n = len(way)
    half, donor = np.empty(n, np.int64), np.empty(n, np.int64)
    for w in range(5):
        for p in (False, True):
            m = g.permutation(np.flatnonzero((way == w) & (low == p)))
            half[m] = (np.arange(len(m)) + g.integers(2)) % 2
        for h in (0, 1):
            m = np.flatnonzero((way == w) & (half == h))
            pool = np.flatnonzero((way if h == own or own == 2 else other_way) == w)
            assert len(pool) > 1 and way[m].size, "a diet without donors"
            d = g.choice(pool, len(m), replace=len(pool) < len(m))
            if h == own or own == 2:
                same = np.flatnonzero(d == m)
                d[same] = pool[(np.searchsorted(pool, d[same]) + 1) % len(pool)]
            donor[m] = d
    return half, donor, (half != own) if own != 2 else np.zeros(n, bool)


class Mixed:
    """Stands in for the save's brain table: row i is the donor's row, read from disk when the loader asks for it."""

    def __init__(self, mine, other, donor, foreign):
        self.src, self.donor, self.foreign = (mine, other), donor, foreign
        head = [np.load(p, mmap_mode="r") for p in self.src]
        self.rows, self.shape, self.ndim, self.dtype = [len(h) for h in head], (len(donor), head[0].shape[1]), 2, head[0].dtype

    def astype(self, dtype, *a, **k):
        assert dtype == self.dtype
        return self

    def __getitem__(self, i):
        out = np.empty((len(i), self.shape[1]), self.dtype)
        for f in (0, 1):
            at = np.flatnonzero(self.foreign[i] == f)
            at = at[np.argsort(self.donor[i[at]])]          # in file order
            for a in range(0, len(at), 8192):
                out[at[a:a + 8192]] = np.load(self.src[f], mmap_mode="r")[self.donor[i[at[a:a + 8192]]]]     # opened anew: a map that stays open keeps every page it touched in memory
        return out


def load(path, table):
    """The saved world with the given brains and empty memories."""
    import brain_v2
    import savegame
    import sun_run
    sun_run.lean_loading()
    box = np.lib.npyio.NpzFile
    take = box.__getitem__
    box.__getitem__ = lambda self, k: table if k == "bw2" else np.zeros((table.shape[0], brain_v2.HMAX), np.int8) if k == "bmem" else take(self, k)
    try:
        return savegame.load(path)[0]
    finally:
        box.__getitem__ = take


def run(name, out, tmp, days):
    import bp_ladder
    import globe_cpu as gc
    kind, where = name.split("-")[:2]
    early, late, gene_seed = WORLDS[kind]
    own = dict(early=0, late=1, same=2)[where]
    here, away = (late, early) if own == 1 else (early, late)
    assert days >= 1 and DAY % LOOK == 0
    slots, way, low0 = who(here)
    _, way2, low2 = who(away)
    half, donor, foreign = draw(way, low0, way2, own, np.random.default_rng(SEEDS[name]))
    table = Mixed(raw(tmp, here), raw(tmp, away), donor, foreign)
    assert table.rows == [len(way), len(way2)]
    print(name, "| most copies of one donor, by diet:", [int(np.bincount(donor[way == g] + foreign[way == g] * len(way)).max()) for g in range(5)], flush=True)
    w = load(here, table)
    w.set_bp_dials(bp_hz16=0, mut_sigma=bp_ladder.MUT)      # as bp_terrain.run does
    w.set_brain_size(0, 0)
    if own != 1:                                            # the start worlds, as stage 1 began
        w.set_bgenes(gene_seed)
        w.set_bonds(shut=False)
    w.reset_line()
    pick = np.random.default_rng(1).choice(len(slots), 300, replace=False)
    W, H = w.brains.get_rows_fast(slots[pick])
    assert np.array_equal(W, table[pick]) and not H.any() and w.bond_on and not w.bond_shut, "the swap did not arrive"
    cap, N = w.p.capacity, int(w.p.N)
    low = w.light_mult() == 0
    dark0 = np.asarray(w.geom["nq"], float) @ np.array(gc.sun_vector(w.p, int(w.t)), float) <= 0       # w.light() is still empty before the first step
    group = np.zeros(cap, np.int64)
    group[slots] = way * 2 + half + 10 * np.random.default_rng(2).integers(BLOCKS, size=len(slots))

    def see():
        P = w.get_parts()
        alive, place = P[gc.ROW_ALIVE] == 1, np.zeros(cap, bool)
        place[alive] = low[squares(P[:, alive], N)]
        return P, alive, place
    P, alive, place = see()
    assert np.array_equal(place[slots], low0)
    night = dark0[squares(P[:, slots], N)] & ~low0
    L, living = sc.Lines(alive, place, group, 10 * BLOCKS, HALF, 2 * days), []
    births = 0
    for t in range(1, DAY * days + 1):
        r = w.step()
        if r["error"] != 0 or r["overflow"]:
            raise RuntimeError("invalid world")
        births += int(r["births"])
        pairs = np.asarray(bp_ladder.birth_pairs(w, r["births"]), np.int64).reshape(-1, 2)
        if len(pairs):
            L.births(pairs, t)
        if t % LOOK == 0:
            _, alive, place = see()
            L.look(alive, place, t)
            if t in SNAPS:
                living.append(np.bincount(L.root[alive], minlength=cap)[slots])
    end = L.finish(t)
    assert np.array_equal(w.line()[alive], L.root[alive]), "the family lines differ from the world's own"
    assert births == L.births_.sum() == L.deaths.sum() + alive.sum() - len(slots), "births and deaths do not add up"
    blocks = L.ages.reshape(2, BLOCKS, 10, -1)
    np.savez_compressed(os.path.join(out, name + "-swap.npz"), way=way, half=half, low=low0, night=night, donor=donor, donor_low=np.where(foreign, low2[donor % len(low2)], low0[donor % len(low0)]),
                        time=L.time[slots], deaths=L.deaths[slots], births=L.births_[slots], end=end[slots], living=np.array(living, np.int32).T, ages=blocks.sum(1), waste_ages=blocks[:, :, :2], soon=L.soon, splits=L.splits, days=days)
    print(name, "| creatures at the start", len(slots), "and end", int(alive.sum()), "| births", births, flush=True)


def tail(ages, shares=(0.5, 0.1, 0.01)):
    """Survival curve (Kaplan-Meier) of lives born in the run: age in days by which only this share is left."""
    dead, still = ages[1].astype(float), ages[0].astype(float)
    risk = (dead + still)[::-1].cumsum()[::-1]
    s = np.cumprod(1 - dead / np.maximum(risk, 1))
    return [(np.argmax(s <= q) + 1) * sc.AGE / DAY if (s <= q).any() else np.nan for q in shares]


def read(out):
    show = lambda c: "%6.3f > %6.3f %+6.1f %% (z %+5.1f)" % (*c[:3], c[2] / c[3] if c[3] else np.nan)
    for path in sorted(glob.glob(os.path.join(out, "*-swap.npz"))):
        with np.load(path) as f:
            z = {k: f[k] for k in f.files}
        T, D, half, one = z["time"] / DAY, z["deaths"], z["half"], np.ones(len(z["way"]))
        print("==", os.path.basename(path)[:-9], "| early > late | risk within", sc.SOON, "steps of a split: parent %.2f %%, child %.2f %%" % tuple(100 * z["soon"] / z["splits"]))
        for g in range(6):
            m = (z["way"] == g) if g < 5 else one > 0
            cut = lambda a, b, k=m: show(sc.compare(a[k], b[k], half[k]))
            A, B = T.sum((1, 2)), D.sum((1, 2))
            print("%-10s founders %6d | life, days %s | descendants %s" % ((WAYS + ("ALL",))[g], m.sum(), cut(A, B), cut(z["end"], one)))
            print("     life while on land %s | in lowlands %s" % (cut(T[:, :, 0].sum(1), D[:, :, 0].sum(1)), cut(T[:, :, 1].sum(1), D[:, :, 1].sum(1))))
            print("     share of time in lowlands %s | life by half day: %s" % (cut(T[:, :, 1].sum(1), A), ", ".join(cut(T[:, i].sum(1), D[:, i].sum(1)) for i in range(T.shape[1]))))
            print("     living after 0.1, 0.25, 0.5, 1, 2 days:", ", ".join(cut(z["living"][:, i], one) for i in range(z["living"].shape[1])))
            for tag, k in (("founders on land", m & ~z["low"]), ("founders in lowlands", m & z["low"]), ("founders in the dark on land", m & z["night"])):
                if k.sum() > 500:
                    print("     %-28s %6d | life %s | descendants %s | time in lowlands %s" % (tag, k.sum(), cut(A, B, k), cut(z["end"], one, k), cut(T[:, :, 1].sum(1), A, k)))
            home, B1 = m & z["donor_low"], z["births"]                  # looked at after the results: marked so in the report
            print("     first half day: births per creature and day %s | only donors from lowlands, %d: life %s, living after 1 day %s, 2 days %s" % (
                cut(B1[:, 0].sum(1), T[:, 0].sum(1)), home.sum(), cut(A, B, home), cut(z["living"][:, 3], one, home), cut(z["living"][:, 4], one, home)))
            a = [z["ages"][:, [g * 2 + h] if g < 5 else slice(h, None, 2)].sum(1) for h in (0, 1)]
            print("     born in the run: half / tenth / hundredth left at, days: early %s, late %s | donors from lowlands %.0f, %.0f %%" % (
                *(" ".join("%.3f" % x for x in tail(x)) for x in a), *(100 * z["donor_low"][m & (half == h)].mean() for h in (0, 1))))


def settle(out, tries=20000):
    """The follow-up on waste eaters, by the rule in brainswap.md: descendants after two days, and the age only a tenth of newborns reach."""
    g, kept = np.random.default_rng(9), {"descendants": [], "oldest tenth": []}
    paths = sorted(glob.glob(os.path.join(out, "*-2-swap.npz")))
    assert len(paths) == 4, "the rule needs all four runs"
    for path in paths:
        with np.load(path) as z:
            m = z["way"] == 0
            y, late, low, ages = z["living"][m, 4].astype(float), z["half"][m] == 1, z["low"][m], z["waste_ages"]
        places = [np.flatnonzero(low == p) for p in (False, True)]
        units = ages.transpose(2, 1, 0, 3).reshape(2 * BLOCKS, 2, -1)               # early blocks, then late blocks

        def more(h):
            return np.log(y[h].mean() / y[~h].mean())

        def older(h):
            a = np.array([tail(units[k].sum(0))[1] for k in (h, ~h)])
            gaps[0] += h is not first and np.isnan(a).any()
            a[np.isnan(a)] = 2.0            # more than a tenth outlived the two days: the age is at least the whole run
            return np.log(a[0] / a[1])

        def shuffled():
            h = late.copy()
            for k in places:
                h[k] = h[g.permutation(k)]
            return h
        first, gaps = np.arange(2 * BLOCKS) >= BLOCKS, [0]
        for what, real, luck in (("descendants", more(late), [more(shuffled()) for _ in range(tries)]), ("oldest tenth", older(first), [older(g.permutation(first)) for _ in range(tries)])):
            kept[what].append((real, luck))
            print("%-14s %-12s late against early %+6.1f %% | luck alone, one standard deviation %.1f %%" % (os.path.basename(path)[:-9], what, 100 * np.expm1(real), 100 * np.std(luck)))
        print("%-14s oldest tenth: %d shuffles where a half outlived the run (set to the run's length)" % (os.path.basename(path)[:-9], gaps[0]))
    for what, rows in kept.items():
        real, luck = np.array([a for a, _ in rows]), np.mean([b for _, b in rows], 0)
        p = (1 + (luck >= real.mean()).sum()) / (1 + tries)
        print("ALL FOUR %-12s %+6.1f %% | up in %d of 4 | luck does as well in %.3f %% of shuffles | %s" % (what, 100 * np.expm1(real.mean()), (real > 0).sum(), 100 * p, "YES" if (real > 0).all() and p < 0.001 else "NO"))
        three = np.mean([b for _, b in rows[:3]], 0) >= real[:3].mean()         # files in order of name: the last one is spec-late, the only one with such gaps
        print("     without the last run: %+.1f %%, luck does as well in %.3f %%" % (100 * np.expm1(real[:3].mean()), 100 * (1 + three.sum()) / (1 + tries)))


if __name__ == "__main__":
    t0 = time.time()
    if sys.argv[1] == "unpack":
        unpack(sys.argv[2])
    elif sys.argv[1] == "read":
        read(sys.argv[2])
    elif sys.argv[1] == "settle":
        settle(sys.argv[2])
    else:
        os.makedirs(sys.argv[3], exist_ok=True)
        run(sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]) if len(sys.argv) > 5 else 2)
    print(sys.argv[1], "done in %.0f s" % (time.time() - t0))
