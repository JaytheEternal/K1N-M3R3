# test_quality.py -- the Quality look (proofwork/spec-QUALITY.md): it only reads, never flickers, and says the same as the Performance look.
#   python -B test_quality.py              python -B test_quality.py OLD_FOLDER   (also: Performance is byte for byte that folder's look.py)
import importlib.util
import os
import sys

import kin_tmp
kin_tmp.use()
import numpy as np

import globe_geom
import look
import recipe
import savegame

BAD = []


def want(name, ok, note=""):
    print("OK  " if ok else "FAIL", name, note, flush=True)
    if not ok:
        BAD.append(name)


def main():
    w = recipe.new("lowlands", recipe.lowlands_params(32, seed=3), "gpu")
    for _ in range(400):
        w.step()
    before = savegame.pack(w)
    lp = look.LookPainter(w, refresh=1)
    sun = np.array([1.0, 0.0, 0.0])
    cases = [("net", 8, None), ("net", 20, None), ("net", 4, None), ("map", 4, None), ("map", 20, None), ("sphere", 4, None), ("sphere", 8, (380, 300, 412, 332)), ("sphere", 8, None), ("sphere", 8, (200, 200, 400, 400)), ("net", 8, (100, 260, 300, 410))]
    old = None
    if len(sys.argv) > 1:
        spec = importlib.util.spec_from_file_location("old_look", os.path.join(sys.argv[1], "look.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        old = mod.LookPainter(w, refresh=1)
    for view, px, box in cases:
        for colour in ("way", "size"):
            kw = dict(yaw=0.4, pitch=0.2, window=box, colour=colour)
            plain = lp.paint(view, px, sun, **kw)
            n, far = lp.bonds_drawn, lp.far
            a = lp.paint(view, px, sun, quality=True, **kw)
            tag = "%s %d %s %s" % (view, px, "window" if box else "whole", colour)
            want(tag + ": same picture twice", np.array_equal(a, lp.paint(view, px, sun, quality=True, **kw)) and a.shape == plain.shape)
            want(tag + ": bonds", (lp.bonds_drawn == 0 if lp.far else lp.bonds_drawn > 0 if view == "sphere" else lp.bonds_drawn == n), "%d, Performance %d" % (lp.bonds_drawn, n))
            want(tag + ": Performance after Quality is unchanged", np.array_equal(plain, lp.paint(view, px, sun, **kw)) and lp.far == far)
            if old:
                want(tag + ": Performance as before", np.array_equal(plain, old.paint(view, px, sun, **kw)))
    want("watching changes nothing", savegame.differences(before, savegame.pack(w)) == [])

    # tiny trees: the slider rules them, they never hide a creature, and they stand still
    bare, thin, full = (lp.paint("net", 40, sun, quality=True, bonds=False, forest=f).astype(int) for f in (0.0, 0.2, 0.5))
    some, most = np.abs(thin - bare).mean(), np.abs(full - bare).mean()
    want("the forest slider rules the trees", 0.1 < some < most, "%.2f, %.2f" % (some, most))
    # spec QUALITY Q10: from afar every tree stays inside its own square, up close trees stand as tall as before
    class Bare(look.LookPainter):                   # the same picture without the trees: what differs is a tree
        def _dispatch(self, enc, cp, name, grid=None):
            if name != "trees":
                super()._dispatch(enc, cp, name, grid)
    nt, N = Bare(w, refresh=1), w.p.N
    cover = np.frombuffer(w.device.queue.read_buffer(w.forest.rig.cover[w.forest.rig.cur], 0, 4 * w.p.S), np.uint32).reshape(6, N, N)
    place = {0: (1, 1), 1: (2, 1), 2: (3, 1), 3: (0, 1), 4: (1, 0), 5: (1, 2)}
    for px, zoom in ((20, 1), (30, 1), (36, 1), (36, 4)):
        W, H = 4 * N * px, 3 * N * px
        box = None if zoom == 1 else (W // 4, H // 3, W // 4 + W // zoom, H // 3 + H // zoom)       # face 0
        kw = dict(quality=True, creatures=False, window=box)
        y, x = np.nonzero((lp.paint("net", px, sun, **kw) != nt.paint("net", px, sun, **kw)).any(2))
        x0, y0 = (0, 0) if box is None else box[:2]
        X, Y = (x0 + (x + 0.5) / zoom) / px, (y0 + (y + 0.5) / zoom) / px        # in squares of the net
        col, row = (X // N).astype(int), (Y // N).astype(int)
        face = np.full((3, 4), -1)
        for f, (c, r) in place.items():
            face[r, c] = f
        f = face[row, col]
        woods = (f >= 0) & (cover[f, (X % N).astype(int), np.clip(N - Y % N, 0, N - 1).astype(int)] > 0)
        inside, beside = int(woods.sum()), int((~woods).sum())
        want("trees at %d pixels a square %s" % (px * zoom, "stay inside their squares" if zoom == 1 else "stand tall"),
             inside > 1000 and (beside == 0 if zoom == 1 else beside > 1000), "%d pixels inside, %d beside" % (inside, beside))

    # the switch that hides the creatures: the land stays, nothing alive is left, and they come back
    for view, px, q in (("net", 4, False), ("net", 20, False), ("net", 4, True), ("net", 20, True), ("sphere", 8, True)):
        with_, bare_ = lp.paint(view, px, sun, quality=q), lp.paint(view, px, sun, quality=q, creatures=False)
        alive = w.device.queue.read_buffer(w.parts_buf, 4 * 5 * w.p.capacity, 4 * w.p.capacity)
        w.device.queue.write_buffer(w.parts_buf, 4 * 5 * w.p.capacity, np.zeros(w.p.capacity, np.uint32))
        dead = lp.paint(view, px, sun, quality=q)
        w.device.queue.write_buffer(w.parts_buf, 4 * 5 * w.p.capacity, np.frombuffer(alive, np.uint32))
        want("creatures hidden, %s %d %s" % (view, px, q), np.array_equal(bare_, dead) and not np.array_equal(with_, bare_) and np.array_equal(with_, lp.paint(view, px, sun, quality=q)))

    cap = w.p.capacity
    rows = np.frombuffer(w.device.queue.read_buffer(w.parts_buf, 0, 4 * 11 * cap), np.uint32).reshape(11, cap)
    ks = np.flatnonzero((rows[5] == 1) & (rows[6] == 0))
    x, y = ((32 + rows[0, ks] / 65536.0) * 40).astype(int), ((64 - rows[1, ks] / 65536.0) * 40).astype(int)
    seen = [abs(full[b, a] - bare[b, a]).max() for a, b in zip(x, y) if bare[b, a].max() > 150]
    want("no creature is hidden by a tree", len(seen) > 20 and np.percentile(seen, 95) < 60, "%d creatures, 95 %% change less than %.0f of 255" % (len(seen), np.percentile(seen, 95)))
    want("the empty corner of the net stays black, but for bodies on its edge", not lp.paint("net", 20, sun, quality=True)[:616, :616].any())
    want("without bonds none are drawn", lp.paint("net", 20, sun, quality=True, bonds=False) is not None and lp.bonds_drawn == 0)
    w0 = recipe.new("plain", recipe.lowlands_params(32, seed=3), "gpu")
    w0.device.queue.write_buffer(w0.parts_buf, 4 * 5 * w0.p.capacity, np.zeros(w0.p.capacity, np.uint32))
    q0 = look.LookPainter(w0, refresh=1)
    for px in (4, 20):
        want("a world where all have died, %d px" % px, q0.paint("net", px, sun, quality=True).any() and q0.bonds_drawn == 0)

    # the five bodies: one way of life each, side by side on one face; by their outline, not by their colour
    p5 = recipe.lowlands_params(32, seed=3)
    p5.n0 = 5
    w5 = recipe.new("plain", p5, "gpu")
    cap = p5.capacity
    rows = np.frombuffer(w5.device.queue.read_buffer(w5.parts_buf, 0, 4 * 11 * cap), np.uint32).reshape(11, cap).copy()
    five = np.flatnonzero(rows[5] == 1)[:5]
    diets = ((0, 9, 0, 0), (9, 0, 0, 0), (0, 0, 9, 0), (5, 5, 0, 0), (3, 3, 3, 3))
    for i, k in enumerate(five):
        rows[0, k], rows[1, k], rows[6, k] = (4 + 5 * i) * 65536, 16 * 65536, 0
        rows[2, k], rows[3, k], rows[4, k] = 2000, 0, 10 ** 6       # all move to the right, all have the same energy
        rows[7:11, k] = diets[i]
    w5.device.queue.write_buffer(w5.parts_buf, 0, rows)
    q5 = look.LookPainter(w5, refresh=1)
    a = q5.paint("net", 60, sun, quality=True, bonds=False, dim=0.01)
    size = q5.paint("net", 60, sun, quality=True, bonds=False, dim=0.01, colour="size")
    area, middle = [], []
    for i in range(5):
        x, y = (32 + 4 + 5 * i) * 60, (32 + 16) * 60
        x, y = int(x), int(y)
        spot = a[y - 40:y + 40, x - 40:x + 40].astype(int)
        area.append(int((spot.max(2) > 100).sum()))
        middle.append(a[y, x].max() / spot.max())
    want("bodies cover about the same area", max(area) < 1.8 * min(area) and min(area) > 120, str(area))
    want("only the ring has a hole", middle[3] < 0.45 and spot.max() > 200, "%.2f" % middle[3])
    want("the shape stays when the colour tells the size", not np.array_equal(a, size))

    # one creature on a world without others: its own colour at its own place, also at night; the ground is darker at night
    p = recipe.lowlands_params(32, seed=3)
    p.n0 = 1
    w1 = recipe.new("plain", p, "gpu")
    parts = np.frombuffer(w1.device.queue.read_buffer(w1.parts_buf, 0, 4 * 11 * p.capacity), np.uint32).reshape(11, p.capacity)
    k = int(np.flatnonzero(parts[5] == 1)[0])
    face, u, v = int(parts[6, k]), parts[0, k] / 65536.0, parts[1, k] / 65536.0
    col, row = {0: (1, 1), 1: (2, 1), 2: (3, 1), 3: (0, 1), 4: (1, 0), 5: (1, 2)}[face]
    q1 = look.LookPainter(w1, refresh=1)
    for px in (8, 24):
        x, y = int((col * 32 + u) * px), int((row * 32 + 32 - v) * px)
        for name, s in (("one side", np.array([0.3, 0.5, 0.8])), ("other side", np.array([-0.3, -0.5, -0.8]))):
            a = q1.paint("net", px, s, quality=True).astype(int)
            b = q1.paint("net", px, s).astype(int)
            spot, plain = a[y - 1:y + 2, x - 1:x + 2].reshape(-1, 3), b[y - 1:y + 2, x - 1:x + 2].reshape(-1, 3).max(0)
            best = spot[spot.sum(1).argmax()]
            want("lone creature, %d px, %s" % (px, name), best.max() > 110 and best @ plain > 0.95 * np.linalg.norm(best) * np.linalg.norm(plain), str(best))
    out = np.asarray(globe_geom.FRAMES[0][0], float)          # the middle of face 0 looks this way
    day, night = (q1.paint("net", 8, side * out, quality=True)[33 * 8:63 * 8, 33 * 8:63 * 8].mean() for side in (1, -1))
    want("night is much darker than day", night < 0.5 * day, "%.0f against %.0f" % (night, day))
    print("QUALITY OK" if not BAD else "QUALITY FAILED %d" % len(BAD))
    return 1 if BAD else 0


if __name__ == "__main__":
    sys.exit(main())
