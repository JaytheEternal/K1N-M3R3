# test_diets_colours.py -- JOB-017: diets in the daily files, and the new eater colours. No card, no window.
import itertools
import os
import re
import sys
import tempfile
import types

import numpy as np

import bp_terrain as bp
import gene_report
import globe_cpu as gc
import kin_tmp
import terrain

kin_tmp.use()

BAD = []


def check(ok, what):
    print(("OK   " if ok else "FAIL ") + what, flush=True)
    if not ok:
        BAD.append(what)


class FakeWorld:
    def __init__(self, parts, line, genes, n, t):
        self.parts = parts
        self._line = line
        self._genes = genes
        self.p = types.SimpleNamespace(N=n)
        self.t = t
        self.reads = 0
        self.resets = 0

    def get_parts(self):
        self.reads += 1
        return self.parts

    def line(self):
        return self._line

    def bgenes(self):
        return self._genes

    def reset_line(self):
        self.resets += 1


def gene_day_case(alive_flags, what):
    cap = len(alive_flags)
    n = 4
    rng = np.random.default_rng(7)
    parts = np.zeros((gc.ROW_A + 4, cap), dtype=np.uint32)
    parts[gc.ROW_PU] = rng.integers(0, n * 65536, cap)
    parts[gc.ROW_PV] = rng.integers(0, n * 65536, cap)
    parts[gc.ROW_ALIVE] = alive_flags
    parts[gc.ROW_FACE] = rng.integers(0, 6, cap)
    # diets: dead slots hold old values too; living values pass 65535, which uint16 would spoil
    parts[gc.ROW_A:gc.ROW_A + 4] = rng.integers(0, 200000, (4, cap))
    parts[gc.ROW_A, 0] = 65536
    if cap > 2:
        parts[gc.ROW_A + 1, 2] = 131071
    line = rng.integers(0, cap + 5, cap).astype(np.uint32)
    genes = rng.integers(0, 65536, (cap, 10)).astype(np.uint32)
    terr = {"kind": rng.integers(0, 4, 6 * n * n).astype(np.uint8)}
    world = FakeWorld(parts.copy(), line, genes, n, 12345)
    before = parts.copy()
    with tempfile.TemporaryDirectory() as folder:
        bp.gene_day(world, terr, folder, "madeup", 3)
        with np.load(os.path.join(folder, "madeup-genes-d03.npz")) as z:
            got = dict((k, z[k]) for k in z.files)
    alive = np.flatnonzero(np.asarray(alive_flags) == 1)
    if alive.size:
        sq = ((before[gc.ROW_FACE][alive].astype(np.int64) * n
               + (before[gc.ROW_PU][alive].astype(np.int64) >> 16)) * n
              + (before[gc.ROW_PV][alive].astype(np.int64) >> 16))
        low = (np.asarray(terr["kind"]) == terrain.LOW)[sq].astype(np.uint8)
    else:
        low = np.zeros(0, dtype=np.uint8)
    want = dict(slot=alive.astype(np.int32),
                line=line[alive].astype(np.uint32),
                genes=genes[alive].astype(np.uint32),
                way=bp.ways(before[gc.ROW_A:gc.ROW_A + 4][:, alive]).astype(np.uint8),
                diet=before[gc.ROW_A:gc.ROW_A + 4][:, alive].astype(np.uint32),
                low=low, day=np.array(3, np.int64), t=np.array(12345, np.int64))
    check(list(got) == list(want), what + ": arrays in order " + ", ".join(got))
    for key in want:
        check(got[key].dtype == want[key].dtype and got[key].shape == want[key].shape
              and np.array_equal(got[key], want[key]),
              "%s: %s %s %s" % (what, key, got[key].dtype, got[key].shape))
    check(np.array_equal(bp.ways(got["diet"]), got["way"]), what + ": ways(diet) is way")
    check(np.array_equal(world.parts, before), what + ": parts unchanged afterwards")
    check(world.reads == 1, what + ": parts read once")
    check(world.resets == 1, what + ": reset_line ran once")
    return got


def report_case():
    rng = np.random.default_rng(11)
    days = []
    for d in (1, 2):
        n = 60
        days.append(dict(slot=np.arange(n, dtype=np.int32),
                         line=rng.integers(0, n, n).astype(np.uint32),
                         genes=rng.integers(0, 65536, (n, 10)).astype(np.uint32),
                         way=rng.integers(0, 5, n).astype(np.uint8),
                         low=rng.integers(0, 2, n).astype(np.uint8),
                         day=np.array(d, np.int64), t=np.array(4300 * d, np.int64)))
    sums = []
    for with_diet in (True, False):
        with tempfile.TemporaryDirectory() as folder:
            for i, day in enumerate(days):
                arrays = dict(day)
                if with_diet:
                    arrays["diet"] = rng.integers(0, 200000, (4, 60)).astype(np.uint32)
                np.savez_compressed(os.path.join(folder, "madeup-genes-d%02d.npz" % (i + 1)), **arrays)
            a = gene_report.load_day(folder, "madeup", 1)
            b = gene_report.load_day(folder, "madeup", 2)
            check(("diet" in a) == with_diet, "gene_report loads a file %s diet"
                  % ("with" if with_diet else "without"))
            sums.append(gene_report.day_sums(a, b))
    check(np.array_equal(sums[0][0], sums[1][0]) and np.array_equal(sums[0][1], sums[1][1]),
          "gene_report day_sums the same with and without diet")


def shader_colours():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "look.wgsl")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    start = text.index("\n  }", text.index("fn cls_colour"))   # after the branch for body sizes
    body = text[start:text.index("\n}", start)]
    found = re.findall(r"vec3<f32>\(([0-9.]+), ([0-9.]+), ([0-9.]+)\)", body)
    return [[float(v) for v in rgb] for rgb in found]   # all of them: five, or the check fails


# Machado et al. 2009, severity 1, applied to linear RGB
MACHADO = {
    "red": [[0.152286, 1.052583, -0.204868],
            [0.114503, 0.786281, 0.099216],
            [-0.003882, -0.048116, 1.051998]],
    "green": [[0.367322, 0.860646, -0.227968],
              [0.280085, 0.672501, 0.047413],
              [-0.011820, 0.042940, 0.968881]],
    "blue": [[1.255528, -0.076749, -0.178779],
             [-0.078411, 0.930809, 0.147602],
             [0.004733, 0.691367, 0.303900]],
}


def _linear(rgb):
    c = np.asarray(rgb, dtype=np.float64) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _oklab(rgb):
    l = 0.4122214708 * rgb[0] + 0.5363325363 * rgb[1] + 0.0514459929 * rgb[2]
    m = 0.2119034982 * rgb[0] + 0.6806995451 * rgb[1] + 0.1073969566 * rgb[2]
    s = 0.0883024619 * rgb[0] + 0.2817188376 * rgb[1] + 0.6299787005 * rgb[2]
    l, m, s = np.cbrt([l, m, s])
    return np.array([0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
                     1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
                     0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s])


def colour_distance(colours, i, j, sight=None):
    a, b = _linear(colours[i]), _linear(colours[j])
    if sight is not None:
        a = np.clip(np.asarray(MACHADO[sight]) @ a, 0.0, 1.0)
        b = np.clip(np.asarray(MACHADO[sight]) @ b, 0.0, 1.0)
    return 100.0 * float(np.linalg.norm(_oklab(a) - _oklab(b)))


def colour_case():
    check(shader_colours() == bp.FILM_COLORS,
          "look.wgsl way-of-life colours equal FILM_COLORS %s" % (bp.FILM_COLORS,))
    old = [[255, 45, 45], [70, 255, 40], [255, 225, 0], [255, 60, 235], [0, 235, 255]]
    for sight, want in ((None, 19), ("red", 3), ("green", 4)):
        got = colour_distance(old, 1, 2, sight)
        check(round(got) == want, "old grass against plains, %s sight: %.2f rounds to %d"
              % (sight or "full", got, want))
    got = colour_distance(old, 1, 4, "blue")
    check(round(got) == 3, "old grass against everything, blue sight: %.2f rounds to 3" % got)
    for sight in (None, "red", "green", "blue"):
        pairs = [(colour_distance(bp.FILM_COLORS, i, j, sight), i, j)
                 for i, j in itertools.combinations(range(5), 2)]
        closest = min(pairs)
        check(closest[0] >= 12.0, "closest pair, %s sight: %.2f (ways %d and %d) at least 12"
              % (sight or "full", closest[0], closest[1], closest[2]))
        gp = colour_distance(bp.FILM_COLORS, 1, 2, sight)
        check(gp >= 30.0, "grass against plains, %s sight: %.2f at least 30"
              % (sight or "full", gp))


def main():
    gene_day_case([1, 0, 1, 1, 0, 1, 0, 1], "some alive")
    gene_day_case([0, 0, 0, 0], "nobody alive")
    report_case()
    colour_case()
    print("DIETS COLOURS " + ("FAIL %s" % BAD if BAD else "OK"), flush=True)
    return 1 if BAD else 0


if __name__ == "__main__":
    sys.exit(main())
