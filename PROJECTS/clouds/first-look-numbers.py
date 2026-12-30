# first-look-numbers.py -- the numbers of first-look.md, read by the rules written there before the runs. CPU only, about a minute.
# Usage: python -B PROJECTS/clouds/first-look-numbers.py FOLDER_OF_THE_RUNS
import csv, json, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "gpu"))
WAYS, LAST = ("waste", "sun0", "sun2", "own", "broad"), (29, 30, 31, 32)
WORLDS, SKIES = ("mixed", "spec"), ("clear", "luck", "drift", "frozen")


def swarm_mean(stem):
    """The largest swarm's share of the grass and plains eaters on sunlit land, days 29 to 32; the light map comes from the save."""
    import cloud_count as cc, globe_cpu as gc, globe_geom as gg
    with np.load(stem + "-world.npz", allow_pickle=False) as z:
        p, light = gc.GlobeParams(**json.loads(str(z["settings"]))), z["tlight"]
    geom = gg.build_geom(p.N, d16=p.d16)
    # the film's day 0 is the start of the bonding study, as in the day table: its days 17 to 32 are this run
    share, looks = cc.film_swarm(stem + "-film.bin", p, geom, gc.sun_K(p, geom), light, LAST[0], LAST[-1])
    assert 95 <= looks <= 98, (stem, looks)   # 24 looks a day, one every 179 steps
    return share


def read(stem):
    rows = [r for r in csv.DictReader(open(stem + "-days.csv")) if int(r["day"]) in LAST]
    assert [int(r["day"]) for r in rows] == list(LAST), stem
    f = lambda r, k: float(r[k])
    out = {"creatures": np.mean([f(r, "n") for r in rows])}
    for w in WAYS:
        out[w + " %"] = 100 * np.mean([(f(r, "n_%s_low" % w) + f(r, "n_%s_land" % w)) / f(r, "n") for r in rows])
    for k in ("light", "light_grass", "light_plains"):
        out[k] = np.mean([f(r, k) for r in rows])
    d = json.load(open(stem + "-cday.json"))
    dead = np.array(d["dead"], float)
    out["shade/sun speed"], out["deaths"] = d["shade_over_sun"], d["deaths"]
    for i, k in enumerate(d["kinds"]):
        out["died: " + k + " %"] = 100 * dead.sum((0, 1))[i] / dead.sum()
    for i, k in enumerate(d["places"]):
        out["died in: " + k + " %"] = 100 * dead.sum((0, 2))[i] / dead.sum()
    out["largest swarm %"] = 100 * swarm_mean(stem)
    return out


def main():
    folder = sys.argv[1]
    names = [(w, s) for w in WORLDS for s in SKIES]
    with ProcessPoolExecutor(4) as ex:
        got = dict(zip(names, ex.map(read, [os.path.join(folder, "%s-%s" % n) for n in names])))
    print("%-34s" % "" + "".join("%13s" % ("%s-%s" % n) for n in names))
    for k in got[names[0]]:
        print("%-34s" % k + "".join("%13.5g" % got[n][k] for n in names))
    print("\nagainst clear; luck = |second clear run - clear|; the bar is twice luck; speeds times 100")
    for k, unit in (("waste %", 1), ("largest swarm %", 1), ("shade/sun speed", 100), ("creatures", 1)):
        for w in WORLDS:
            c = got[w, "clear"][k]
            luck = abs(got[w, "luck"][k] - c)
            print("%-18s %-6s clear %.5g  luck %.4g  bar %.4g  drift %+.4g  frozen %+.4g" % (
                k, w, c * unit, luck * unit, 2 * luck * unit, (got[w, "drift"][k] - c) * unit, (got[w, "frozen"][k] - c) * unit))


if __name__ == "__main__":
    main()
