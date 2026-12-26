# test_film_draw.py -- spec FILM: what is drawn is in the right place and colour, and a broken film never spoils a run.
# Run from gpu/:  python -B test_film_draw.py   -> last line: FILM DRAW OK
import json
import os
import sys
import tempfile
import types

import kin_tmp; kin_tmp.use()
import numpy as np
from PIL import Image

import closeup
import film

N, S = 16, 6 * 16 * 16
NAMES, COLORS = ["a", "b"], [[245, 205, 70], [70, 160, 235]]
tmp = tempfile.mkdtemp()
fails = []


def need(ok, msg):
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        fails.append(msg)


# 1. the outline: every pixel that differs from its right OR lower neighbour, colour = the mean of its own and the line's
ground = np.zeros(S, np.uint8).reshape(6, N, N)
ground[:, 4:12, 4:12] = 1
ground = ground.ravel()
hd = dict(N=N, day=2400, t0=0, names=NAMES, colors=COLORS, ground=ground)
full = np.zeros((2, S), np.uint8)
full[0] = 16
img = np.asarray(film.picture(0, full, hd)).astype(int)[40:]
low = ground[film.pixels(N, 1024)]
edge = np.zeros(low.shape, bool)
edge[:, :-1] |= low[:, :-1] != low[:, 1:]
edge[:-1] |= low[:-1] != low[1:]
need((img[~edge] == COLORS[0]).all(), "squares away from the outline have the class colour")
need((np.abs(img[edge] - (np.array(COLORS[0]) + (150, 160, 200)) / 2) <= 1).all(), "every outline pixel is the mean colour")

# 2. the strip keeps the shape of the picture; 3. an odd picture shows the last look BEFORE the entry
r = film.Recorder(os.path.join(tmp, "x-film.bin"), N, NAMES, COLORS, 2400, 0, None)
for i in range(30):   # looks at 0, 100, ...: look i has i + 1 creatures of class 0 on every square
    r.add(100 * i, np.repeat(np.arange(S), min(i + 1, 16)), np.zeros(S * min(i + 1, 16), np.int64))
r.close()
film.strip(os.path.join(tmp, "x-film.bin"), os.path.join(tmp, "x.png"))
need(Image.open(os.path.join(tmp, "x.png")).size == (1920, 259), "a strip picture is 480 x 259")
cols = ["t", "n_alive", "n_g0", "n_g1", "n_g2", "n_g3", "n_gen"]
with open(os.path.join(tmp, "x.csv"), "w") as fh:
    fh.write(",".join(cols) + "\n")
    for i in range(26):   # row 24 stands at t 250 = between the looks at 200 and 300
        fh.write("%d,1000,%d,0,0,0,500\n" % (250 - (24 - i) if i <= 24 else 260, 100 if i < 24 else 400))
res = film.make(tmp, "x")
with open(os.path.join(tmp, "x-odd.json")) as fh:   # g0 jumps in the csv, class a (1 to 16 a square) in the film itself
    groups = [(e["group"], e["t"], e["up"]) for e in json.load(fh)]
need(res["errors"] == [] and groups == [("g0", 250, True), ("a", 2400, True)], "both odd moments, no errors: %r" % (groups,))
hx = film.head(os.path.join(tmp, "x-film.bin"))
want = [c for t, c in film.looks(os.path.join(tmp, "x-film.bin")) if t == 200][0]
got = np.asarray(Image.open(os.path.join(tmp, "x-odd-1.png")))
need(np.array_equal(got, np.asarray(film.picture(200, want, hx))), "the odd picture is the look at 200, not 300")

# 4. make never raises
need(film.make(tmp, "missing")["errors"] != [], "make on a missing recording reports it")

# 5. a close-up: the ground lies where the creatures lie (u right, v down)
g = [[1 if u >= 18 else 0 for v in range(24)] for u in range(24)]
hc = dict(N=32, size=24, face=0, u0=0, v0=0, t0=0, day=2400, names=NAMES, colors=COLORS, ground=g)
one = [np.array([v]) for v in (7, 20 * 256 + 128, 3 * 256 + 128, 1)]   # slot, x (square 20), y (square 3), class
im = closeup.picture(0, *one, hc)
need(im.getpixel((20 * 30 + 15, 40 + 3 * 30 + 15)) == tuple(COLORS[1]), "the creature is in column 20, row 3")
need(im.getpixel((20 * 30 + 15, 40 + 10 * 30 + 15)) == (10, 14, 40), "lowland at u 20 is on the right")
need(im.getpixel((3 * 30 + 15, 40 + 20 * 30 + 15)) == (24, 24, 30), "land at u 3 is on the left")

# 6. a film that cannot be written leaves the run alone
import bp_terrain
w = types.SimpleNamespace(p=types.SimpleNamespace(N=N), t=0)
fl = bp_terrain.Films(w, dict(kind=ground), os.path.join(tmp, "no", "such", "folder"), "y", 0, [0])
fl.look(0, None, None, None)
fl.step(0)
fl.stop()
fl.make()
need(len(fl.errors) == 1, "one error is noted, nothing is raised")

# 7. a close-up of the last day fits in the run: 240 looks, the last one at the last step
fl = bp_terrain.Films(w, dict(kind=ground), tmp, "z", 0, [0, 1, 2], 2)
need(sorted(fl.closeups.items()) == [(0, 0), (4300, 1), (8600 - 239, 2)], "close-up starts: %r" % (fl.closeups,))
fl.stop()

print("FILM DRAW FAILED (%d)" % len(fails) if fails else "FILM DRAW OK")
sys.exit(1 if fails else 0)
