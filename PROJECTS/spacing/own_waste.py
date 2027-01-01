# own_waste.py: the share of own-waste eaters by day in worlds with and without bodies, and births and deaths by way of life over the same two days. Saved files only, no card.
import csv, sys
import numpy as np
F = sys.argv[1]                                    # the big-data folder
WAYS = ("waste", "grass", "plains", "own waste", "everything")
SETS = (("before: day 1 to 16, no bodies", "bonding/stage1/s1-%s-free"), ("day 17 to 32, no bodies, no clouds", "clouds/first/%s-clear"), ("day 17 to 32, no bodies, drifting clouds", "clouds/first/%s-drift"),
        ("day 17 to 32, no bodies, frozen clouds", "clouds/first/%s-frozen"), ("day 17 to 32, no bodies, no clouds, other dice", "clouds/first/%s-luck"),
        ("day 17 to 32, bodies, real touch", "spacing/long/room-%s-real"), ("day 17 to 32, bodies, borrowed touch", "spacing/long/room-%s-borrowed"))
for world in ("mixed", "spec"):
    print("==", world, ": % own-waste eaters")
    for lab, path in SETS:
        s = [100 * (int(r["n_own_low"]) + int(r["n_own_land"])) / int(r["n"]) for r in csv.DictReader(open("%s/%s-days.csv" % (F, path % world))) if int(r["day"]) > 0]
        print("  %-42s %s | last four days %.1f" % (lab, " ".join("%2.0f" % v for v in s), np.mean(s[-4:])))
    for lab, path in (("no bodies", "spacing/ties/s1-%s-free-today"), ("bodies", "spacing/ties/s1-%s-free-real"), ("bodies, sharing shut", "spacing/ties/s1-%s-free-shut"), ("bodies, same directions", "spacing/long/first2/s1-%s-free-real")):
        z = np.load("%s/%s-ties.npz" % (F, path % world))
        marks, born, died = z["marks"], z["born"], z["died"]
        share = [100 * (z["m%02d_way" % i] == 3).mean() for i in range(20)]
        n, b, d = np.zeros(5), np.zeros(5), np.zeros(5)
        for i in range(9, 19):                     # the looks of the second day
            who, way, a, e = z["m%02d_id" % i], z["m%02d_way" % i], marks[i], marks[i + 1]
            kids = np.bincount(z["par"][(born > a) & (born <= e)], minlength=len(born))[who]
            gone = (died[who] > a) & (died[who] <= e)
            n += np.bincount(way, minlength=5)
            b += np.bincount(way, kids, 5)
            d += np.bincount(way, gone, 5)
        print("  two days, %-24s own-waste eaters %.0f -> %.0f %%; second day, per 100 creatures and %d steps, children / deaths: %s" % (
            lab, share[0], share[-1], marks[10] - marks[9], ", ".join("%s %.0f / %.0f" % (w, 100 * b[i] / n[i], 100 * d[i] / n[i]) for i, w in enumerate(WAYS))))
