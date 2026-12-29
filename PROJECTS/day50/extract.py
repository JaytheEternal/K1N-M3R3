# extract.py -- take the small tables out of saved worlds, read only: no graphics card, no brains, about 0.2 GB of memory.
# python -B PROJECTS/day50/extract.py OUT_FOLDER SAVE.kin [SAVE.kin ...]
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "gpu"))
import body_stats
import globe_cpu as gc
import terrain
from bp_terrain import ways


def main(out, paths):
    for path in paths:
        with np.load(path, allow_pickle=False) as z:   # each table is read by name; the brains (bw2) never are
            t, P = int(z["t"]), z["parts"]
            at = np.flatnonzero(P[gc.ROW_ALIVE] == 1)
            N = int(round((z["tmap"].size / 6) ** 0.5))
            kind = terrain.unpack(z["tmap"])[2]
            sq = (P[gc.ROW_FACE][at].astype(np.int64) * N + (P[gc.ROW_PU][at] >> 16)) * N + (P[gc.ROW_PV][at] >> 16)
            bond = np.full((P.shape[1], 6), body_stats.NONE, np.uint32)
            bond[at] = z["bond"]
            _, size = body_stats.bodies(bond, P[gc.ROW_ALIVE])
            tied = (z["bond"] != body_stats.NONE).any(axis=1)
            assert np.array_equal(tied, size[at] > 1), "a tie that points at nobody"
            np.savez(os.path.join(out, "day50-t%06d.npz" % t), t=t, slot=at, genes=z["bgen"], line=z["bline"],
                     fam=z["fam"], way=ways(P[gc.ROW_A:gc.ROW_A + 4][:, at]), low=kind[sq] == terrain.LOW,
                     size=size[at], energy=P[gc.ROW_E][at], low_squares=(kind == terrain.LOW).mean())
        print(os.path.basename(path), "t", t, "day", round(t / 4300, 2), "alive", at.size, flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
