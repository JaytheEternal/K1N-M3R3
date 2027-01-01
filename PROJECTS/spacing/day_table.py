# day_table.py FOLDER: the numbers of the one-day check, from the files day_check.py wrote. Results are day 2 only.
import json, os, sys
import numpy as np
for s in ("mixed", "spec"):
    D = {}
    for arm in ("today", "real"):
        f = os.path.join(sys.argv[1], "s1-%s-free-%s.json" % (s, arm))
        if os.path.exists(f):
            D[arm] = json.load(open(f))
    print("\n==", s)
    for arm, d in D.items():
        L, S, n = d["looks"], np.array(d["sums"]), len(d["looks"]) // 2
        two, per = L[n:], S[n:].sum(axis=0)
        tied, alive = np.mean([k["tied"] for k in two]), np.mean([k["alive"] for k in two])
        m = lambda key, i=None: np.mean([k[key] if i is None else k[key][i] for k in two])
        print(arm, "| tied %.1f %% (start %.1f, end day 1 %.1f, end %.1f)" % (100 * tied / alive, *[100 * k["tied"] / k["alive"] for k in (L[0], L[n - 1], L[-1])]),
              "| alive start %d, day 2 mean %d, end %d" % (L[0]["alive"], alive, L[-1]["alive"]))
        print("   births %d deaths %d (per creature %.2f) | ties made %d, lost: partner died %d, snapped %d (per 1000 tied a day %.2f); day 1 snapped %d" % (
            per[0], per[1], per[1] / alive, per[2], per[3], per[4], 1000 * per[4] / tied, S[:n, 4].sum()))
        print("   bodies %d, largest %d, size groups 1,2,3-4,5-8,9-16,17+ %%: %s" % (m("bodies"), max(k["largest"] for k in two),
              [round(float(100 * np.mean([k["sizes"][i] / k["alive"] for k in two])), 1) for i in range(6)]))
        print("   tied pairs apart 10/50/90/99 %%: %s, over 3 squares %.4f %%" % ([round(float(m("tie_far", i)), 2) for i in range(4)], 100 * m("tie_over3")))
        print("   others on own square 50/90/99 %%: %s, most %d, squares with 10+ %.3f %%" % ([round(float(m("crowd", i)), 1) for i in range(3)], max(k["most"] for k in two), 100 * m("full")))
        if "touched" in two[0]:
            print("   touched %.1f %%, press 50/90 %%: %.2f %.2f" % (100 * m("touched"), m("press", 0), m("press", 1)))
        for c in ("dusk", "night", "day"):
            a = np.array([k[c] for k in two]).sum(axis=0)
            print("   %-5s deaths per creature-day by others 0,1-2,3-5,6-10,11+: %s (deaths %s; all %.2f)" % (c, [round(float(x), 2) for x in d["day"] * a[1] / np.maximum(a[0], 1)], a[1].tolist(), d["day"] * a[1].sum() / a[0].sum()))
        W = np.array([k["ways"] for k in two]).sum(axis=0)
        for k, name in enumerate(d["ways"]):
            for g, lab in enumerate(("tied", "single")):
                c, dead, crowd, v, v2, made = W[k, g]
                if c:
                    print("   %-6s %-6s share %.3f  deaths/day %.2f  crowd %.2f  tried %.4f  tried^2 %.5f  made %.4f" % (name, lab, c / W[:, :, 0].sum(), d["day"] * dead / c, crowd / c, v / c, v2 / c, made / c))
        print("   stay gene tied %.2f single %.2f" % (m("stay", 0), m("stay", 1)))
        if "sun" in two[0]:
            a = np.array([k["sun"] for k in two]).sum(axis=0)
            print("   in daylight %%: %s; the edge moves %.4f squares a step" % (dict((q, round(100 * float(y) / max(x, 1), 1)) for q, (x, y) in zip(d["ways"], a)), 4 * d["N"] / d["day"]))
        print("   by 430 steps: alive %s" % [k["alive"] // 1000 for k in L[20::21]], "deaths", S[:, 1][: len(S) // 20 * 20].reshape(20, -1).sum(axis=1).tolist() if len(S) % 20 == 0 else [int(x.sum()) for x in np.array_split(S[:, 1], 20)])
