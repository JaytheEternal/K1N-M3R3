# seams.py -- are creatures crowded along the 12 edges of the cube the world is built from? Matched pairs: the squares at an edge
# against the squares 6 to 9 further in on the same face, same place along the edge, both fully land or both fully lowland.
# Control: the same comparison around lines drawn through the middle of the faces, where nothing should happen.
# python -B PROJECTS/lines/seams.py SAVE.kin [SAVE.kin ...]
import sys

import numpy as np

from lines import gc, gg, read, terrain

NAMES = {0: "turn 0", 1: "turn 90", 2: "turn 180"}


def main(path):
    d = read(path)
    p, N = d["p"], d["p"].N
    S = 6 * N * N
    g = gg.build_geom(N)
    area = g["area"] / g["area"].mean()
    sun = (g["centre"] @ (np.array(gc.sun_vector(p, d["t"]), float) / 32768)).reshape(6, N, N)
    low = (d["kind"] == terrain.LOW).reshape(6, N, N)
    cnt = {"all": np.bincount(d["sq"], minlength=S)}
    cnt["waste"] = np.bincount(d["sq"][d["way"] == 0], minlength=S)
    cnt = {k: (v / area).reshape(6, N, N) for k, v in cnt.items()}
    EM = g["EM"]
    print("\n%s step %d alive %d N %d spacing %s clouds %s" % (path[-36:], d["t"], d["sq"].size, N, d["spacing"], p.clouds))

    def strip(a, f, s, k):
        """k-th line of squares in from side s of face f, as a line along the edge"""
        return [a[f, N - 1 - k, :], a[f, k, :], a[f, :, N - 1 - k], a[f, :, k]][s]

    rows = {}
    for f in range(6):
        for s in range(4):
            R = EM[f, s, 3:]
            turn = {1: 0, 0: 1, -1: 2}[int(R[0])]
            for where, want in (("lowland", True), ("land", False)):
                for light in ("night", "day"):
                    ok = np.ones(N, bool)
                    for k in range(10):
                        ok &= strip(low, f, s, k) == want
                        ok &= (strip(sun, f, s, k) < 0) == (light == "night")
                    for kind, a in cnt.items():
                        near = (strip(a, f, s, 0) + strip(a, f, s, 1)) / 2
                        far = sum(strip(a, f, s, k) for k in (6, 7, 8, 9)) / 4
                        rows.setdefault((where, light, kind, NAMES[turn]), []).append((near[ok].sum(), far[ok].sum(), ok.sum()))
            # control: the line through the middle of the face
    ctl = {}
    for f in range(6):
        for axis in (0, 1):
            for mid in (N // 4, N // 2, 3 * N // 4):
                for where, want in (("lowland", True), ("land", False)):
                    for light in ("night", "day"):
                        line = lambda a, k: (a[f, mid + k, :] if axis == 0 else a[f, :, mid + k])
                        ok = np.ones(N, bool)
                        for k in range(10):
                            ok &= (line(low, k) == want) & ((line(sun, k) < 0) == (light == "night"))
                        for kind, a in cnt.items():
                            near = (line(a, 0) + line(a, 1)) / 2
                            far = sum(line(a, k) for k in (6, 7, 8, 9)) / 4
                            ctl.setdefault((where, light, kind), []).append((near[ok].sum(), far[ok].sum(), ok.sum()))
    for where in ("lowland", "land"):
        for light in ("night", "day"):
            for kind in ("all", "waste"):
                txt = "%-8s%-6s%-6s" % (where, light, kind)
                for name in NAMES.values():
                    a = np.array(rows[(where, light, kind, name)]).sum(0)
                    txt += "  %s: %5.2f (%5.2f/%5.2f, n %4d)" % (name, a[0] / max(a[1], 1e-9), a[0] / max(a[2], 1), a[1] / max(a[2], 1), a[2])
                a = np.array(ctl[(where, light, kind)]).sum(0)
                each = [q[0] / q[1] for q in ctl[(where, light, kind)] if q[2] >= 20 and q[1] > 0]
                print(txt, "  control %.2f (%.2f..%.2f)" % (a[0] / max(a[1], 1e-9), min(each, default=0), max(each, default=0)))


if __name__ == "__main__":
    for path in sys.argv[1:]:
        main(path)
