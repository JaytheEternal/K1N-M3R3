# extract_diets.py -- take diets, places and families out of big saves, read only: no graphics card, no brains.
# python -B PROJECTS/kinds/extract_diets.py OUT_FOLDER SAVE.kin [SAVE.kin ...]
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "gpu"))
import globe_cpu as gc
import terrain

for path in sys.argv[2:]:
    with np.load(path, allow_pickle=False) as z:      # each table is read by name; the brains (bw2) never are
        p, t, P = json.loads(str(z["settings"])), int(z["t"]), z["parts"]
        assert p["F"] == 4 and p["bp_on"] == 1 and p["bp_link"] == 1, "here the waste recipe is not idle"
        at = np.flatnonzero(P[gc.ROW_ALIVE] == 1)
        N, W = p["N"], gc.row_w(4)
        sq = (P[gc.ROW_FACE][at].astype(np.int64) * N + (P[gc.ROW_PU][at] >> 16)) * N + (P[gc.ROW_PV][at] >> 16)
        diet, recipe = P[gc.ROW_A:gc.ROW_A + 4][:, at], P[W:W + 4][:, at]
        for g in (diet, recipe):
            assert (g.astype(np.int64).sum(axis=0) == 65536).all(), "shares that do not add up"
        np.savez(os.path.join(sys.argv[1], "diet-N%d-t%07d.npz" % (N, t)), t=t, N=N, slot=at.astype(np.uint32), sq=sq.astype(np.int32),
                 diet=diet.astype(np.uint32), recipe=recipe.astype(np.uint32), fam=z["fam"], low=terrain.unpack(z["tmap"])[2][sq] == terrain.LOW)
        print(os.path.basename(path), "day %.2f alive %d" % (t / 4300, at.size), "lowest total diet", int(diet.sum(axis=0).min()), flush=True)
