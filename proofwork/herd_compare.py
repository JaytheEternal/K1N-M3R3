# herd_compare.py -- test 2 of PROJECTS/bonding/herding.md: clumping in the whole-world films, second half of the day. Reads only.
# Usage: python -B proofwork/herd_compare.py CLEAN BLIND LUCK [MORE ...]   (names without -film.bin; the first day of each film is used)
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gpu"))
import numpy as np
import film

WAY = ("waste", "grass", "plains", "own waste", "everything")


def clumping(count):
    """spread of the counts per square divided by their mean: 1 = scattered at random, more = bunched up"""
    count = np.asarray(count, float)
    return count.var() / count.mean()


def day(path):
    N = film.head(path)["N"]
    got = []
    for k, (t, c) in enumerate(film.looks(path)):
        if k > 24:
            break
        if k >= 12:
            c = np.asarray(c).reshape(5, -1)
            got.append([[clumping(c[w]) for w in range(5)], c.sum(1)])
    return np.array(got, float).mean(0)   # (clumping, creatures) x way


if __name__ == "__main__":
    rng = np.random.default_rng(1)
    flat = clumping(rng.poisson(3, 98304))
    herd = clumping(np.repeat(rng.poisson(3 / 4, 98304 // 4) * 4, 4))
    print("made-up: scattered %.2f, in fours %.2f" % (flat, herd))
    D = {os.path.basename(a): day(a + "-film.bin") for a in sys.argv[1:]}
    names = list(D)
    clean, blind, luck = (D[n] for n in names[:3])
    for w in range(5):
        print("%-11s" % WAY[w], "  ".join("%s %.3f (%d)" % (n, D[n][0, w], D[n][1, w]) for n in names), end="  ")
        gain, chance = clean[0, w] / blind[0, w] - 1, abs(clean[0, w] - luck[0, w])
        yes = gain >= 0.05 and clean[0, w] - blind[0, w] > 2 * chance
        print("| sense adds %+.1f %%, luck %.1f %% | %s" % (100 * gain, 100 * chance / blind[0, w], "BUNCHES UP" if yes else "no"))
