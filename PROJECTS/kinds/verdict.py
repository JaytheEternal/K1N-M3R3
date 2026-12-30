# verdict.py -- the rules of kinds.md read off clumps.json. python -B PROJECTS/kinds/verdict.py DATA_FOLDER
import json
import sys

import numpy as np

R = json.load(open(sys.argv[1] + "/clumps.json"))
get = lambda N, g, s=.03: sorted((r for r in R if r["N"] == N and r["gene"] == g and r["sigma"] == s), key=lambda r: r["t"])
far = lambda a, b: 50 * np.abs(np.array(a["peak"]) - b["peak"]).sum()
for N in (124, 200):
    for g in ("diet", "recipe"):
        for s in (.03, .02, .045):
            rows = get(N, g, s)
            n = np.array([len(r["clumps"]) for r in rows])
            chain = rows if N == 124 else [r for r in rows if r["t"] % 86000 == 0]      # N 200: the saves 20 days apart
            kept, moved = [], []
            for a, b in zip(chain, chain[1:]):
                best = [min([far(c, q) for q in b["clumps"]], default=99) for c in a["clumps"]]
                kept.append(sum(x <= 10 for x in best))
                moved += best
            print("N %d %-6s smoothing %.1f: 2 or more clumps in %d of %d saves | 2 or more matched in %d of %d steps, %d of %d clumps matched" % (
                N, g, 100 * s, (n >= 2).sum(), n.size, sum(k >= 2 for k in kept), len(kept), sum(kept), len(moved)))
    for s in (.03, .02, .045):
        a, b = get(N, "diet", s), get(N, "recipe", s)
        ov = [x["overlap"][i][j] for x in a for i in range(len(x["clumps"])) for j in range(i)]
        print("N %d smoothing %.1f: more clumps in the diet than in the recipe in %d of %d saves, fewer in %d | highest family overlap %.3f" % (
            N, 100 * s, sum(len(x["clumps"]) > len(y["clumps"]) for x, y in zip(a, b)), len(a), sum(len(x["clumps"]) < len(y["clumps"]) for x, y in zip(a, b)), max(ov)))
    a = get(N, "diet")
    own = [[c["part"] for c in x["clumps"] if c["labels"][4] >= .5] for x in a]
    print("N %d: part of the box in clumps of its own (most members labelled everything), save by save, %%:" % N, [round(100 * sum(o)) for o in own])
    print("N %d: part of the box within 5 points of another label, %%:" % N, [round(100 * x["line"]["any"]) for x in a])
