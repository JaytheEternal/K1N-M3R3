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
w = types.SimpleNamespace(p=types.SimpleNamespace(N=N, day_steps=4300, year_days=12, tilt_deg=0.0), t=0)
fl = bp_terrain.Films(w, dict(kind=ground), os.path.join(tmp, "no", "such", "folder"), "y", 0, [0])
fl.look(0, None, None, None)
fl.step(0)
fl.stop()
fl.make()
need(len(fl.errors) == 2 and fl.off == {"film", "close-up"}, "both errors are noted, nothing is raised: %r" % (fl.errors,))

# 7. a close-up of the last day fits in the run: 240 looks, the last one at the last step
fl = bp_terrain.Films(w, dict(kind=ground), tmp, "z", 0, [0, 1, 2], 2)
need(sorted(fl.closeups.items()) == [(0, 0), (4300, 1), (8600 - 239, 2)], "close-up starts: %r" % (fl.closeups,))
need(sorted(bp_terrain.Films(w, dict(kind=ground), tmp, "z2", 16, [1, 16, 17, 24, 30], 8).closeups.items())
     == [(0, 16), (4300, 17), (8 * 4300 - 239, 24)], "a run that goes on at day 16: days 1 and 30 are left out")

# 8. a failing close-up leaves the film on, and a recording that cannot be closed raises nothing
fl.step(0)   # this small stand-in world has no creature table
fl.look(5, np.ones((40, 1), np.uint32), np.array([0]), np.array([3]))
need(fl.off == {"close-up"} and len(list(film.looks(os.path.join(tmp, "z-film.bin")))) == 0 + 1, "the film goes on")
fl.rec.close()
fl.rec.close = lambda: 1 / 0
fl.stop()
need(len(fl.errors) == 2, "a failing close is noted, not raised")

# 9. the strip of a run that goes on starts at its own first day; dead slots with odd places do no harm
r = film.Recorder(os.path.join(tmp, "e-film.bin"), N, NAMES, COLORS, 2400, 0, None)
for i in range(49):
    r.add(16 * 2400 + 100 * i, np.zeros(1, int), np.zeros(1, int))
r.close()
need(film.strip(os.path.join(tmp, "e-film.bin"), os.path.join(tmp, "e.png")) == 3, "days 16, 17 and 18 give 3 pictures")
import globe_cpu as gc
P = np.full((max(gc.ROW_ALIVE, gc.ROW_FACE, gc.ROW_PU, gc.ROW_PV) + 1, 5), 4000000000, np.uint32)
P[gc.ROW_ALIVE] = 0
P[[gc.ROW_ALIVE, gc.ROW_FACE, gc.ROW_PU, gc.ROW_PV], 0] = 1, 2, 5 << 16, 5 << 16
need(closeup.pick(P, 32, None) == (2, 0, 0), "pick looks only at the living")

# 10. the earth look: the land shows in its own colour, bright by day and dim by night, creatures over it
split = np.where(np.arange(S) < S // 2, 0, 65536)
eg = bp_terrain.film_ground(dict(kind=ground, split=split))
need(set(eg[ground == 1]) == {1} and set(eg[(ground == 0) & (split == 0)]) == {2} and set(eg[(ground == 0) & (split > 0)])
     == {3}, "the film's ground names each kind of land")
need(set(bp_terrain.film_ground(dict(kind=ground * 0, split=split * 0 + 32768))) == {0}, "land with both foods is 0")
he = dict(N=N, day=2400, t0=0, names=NAMES, colors=COLORS, ground=eg, land=bp_terrain.FILM_LAND,
          sun=dict(day_steps=2400, year_days=12, tilt_deg=0.0))
none = np.zeros((len(NAMES), S), np.uint8)
pic = lambda t, c: np.asarray(film.picture(t, c, he)).astype(int)[40:]
noon, night = pic(0, none), pic(1200, none)     # at t 0 the sun stands over the middle of the picture
gpx = eg[film.pixels(N, 1024)].reshape(512, 1024)
want = np.array(bp_terrain.FILM_LAND["colors"])[gpx[256, 512]]
need(abs(noon[256, 512] - want).max() <= 2, "under the sun the land has its full colour")
need(abs(night[256, 512] - 0.55 * want).max() <= 2, "at midnight the same place is dimmed")
one_cls = none.copy()
one_cls[1] = 200
need((abs(pic(0, one_cls)[256, 512] - (0.15 * want + 0.85 * np.array(COLORS[1]))) <= 2).all(), "a crowd covers most of it")
im = closeup.picture(0, *one, dict(hc, ground=[[1 if u >= 18 else 2 for v in range(24)] for u in range(24)],
                                   land=bp_terrain.FILM_LAND))
need(im.getpixel((3 * 30 + 15, 40 + 20 * 30 + 15)) == tuple(bp_terrain.FILM_LAND["colors"][2]), "a close-up shows grassland as grassland")

path = os.path.join(tmp, "earth-film.bin")
r = film.Recorder(path, N, NAMES, COLORS, 2400, 0, eg, bp_terrain.FILM_LAND, he["sun"])
r.add(1200, np.arange(S), np.zeros(S, int))
r.close()
need(np.array_equal(np.asarray(film.picture(*next(film.looks(path)), film.head(path))),
                    np.asarray(film.picture(1200, np.stack([np.ones(S, np.uint8)] + [none[0]] * (len(NAMES) - 1)), he))),
     "the earth look survives the file")
plain = [[1 if u >= 18 else 2 if u >= 9 else 3 for v in range(24)] for u in range(24)]
need(np.array_equal(np.asarray(closeup.picture(0, *one, dict(hc, ground=plain))), np.asarray(closeup.picture(0, *one, hc))),
     "without land colours a close-up is drawn the old way")

print("FILM DRAW FAILED (%d)" % len(fails) if fails else "FILM DRAW OK")
sys.exit(1 if fails else 0)
