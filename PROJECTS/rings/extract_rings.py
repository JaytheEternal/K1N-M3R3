# extract_rings.py -- take the small tables out of big saves, read only: no graphics card, no brains.
# python -B PROJECTS/rings/extract_rings.py OUT_FOLDER SAVE.kin [SAVE.kin ...]
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "gpu"))
import globe_cpu as gc
from bp_terrain import ways


def main(out, paths):
    for path in paths:
        with np.load(path, allow_pickle=False) as z:   # each table is read by name; the brains (bw2) never are
            t, P = int(z["t"]), z["parts"]
            at = np.flatnonzero(P[gc.ROW_ALIVE] == 1)
            N = int(round((z["tmap"].size / 6) ** 0.5))
            sq = (P[gc.ROW_FACE][at].astype(np.int64) * N + (P[gc.ROW_PU][at] >> 16)) * N + (P[gc.ROW_PV][at] >> 16)
            np.savez(os.path.join(out, "rings-t%07d.npz" % t), t=t, slot=at, sq=sq.astype(np.int32),
                     way=ways(P[gc.ROW_A:gc.ROW_A + 4][:, at]).astype(np.int8), energy=P[gc.ROW_E][at],
                     line=z["bline"], fam=z["fam"], tied=(z["bond"] != 0xFFFFFFFF).any(axis=1),
                     cover=z["fcover"], soil=z["fsoil"], store=z["fstore"], tmap=z["tmap"],
                     field=z["field"].reshape(4, -1))
        print(os.path.basename(path), "day", round(t / 4300, 2), "alive", at.size, flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
