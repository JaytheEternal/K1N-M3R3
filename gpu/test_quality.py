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
    cases = [("net", 8, None), ("net", 20, None), ("net", 4, None), ("map", 4, None), ("map", 20, None), ("sphere", 4, None), ("sphere", 8, None), ("sphere", 8, (200, 200, 400, 400)), ("net", 8, (100, 260, 300, 410))]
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
            want(tag + ": bonds", lp.bonds_drawn == (0 if lp.far else n), "%d, Performance %d" % (lp.bonds_drawn, n))
            want(tag + ": Performance after Quality is unchanged", np.array_equal(plain, lp.paint(view, px, sun, **kw)) and lp.far == far)
            if old:
                want(tag + ": Performance as before", np.array_equal(plain, old.paint(view, px, sun, **kw)))
    want("watching changes nothing", savegame.differences(before, savegame.pack(w)) == [])

    seen, plain = (lp.paint("net", 20, sun, quality=q)[:640, :640].any(2) for q in (True, False))
    want("no light on the empty corner of the net", not (seen & ~plain).any(), "%d pixels of bodies on the edge" % plain.sum())
    want("without bonds none are drawn", lp.paint("net", 20, sun, quality=True, bonds=False) is not None and lp.bonds_drawn == 0)
    w0 = recipe.new("plain", recipe.lowlands_params(32, seed=3), "gpu")
    w0.device.queue.write_buffer(w0.parts_buf, 4 * 5 * w0.p.capacity, np.zeros(w0.p.capacity, np.uint32))
    q0 = look.LookPainter(w0, refresh=1)
    for px in (4, 20):
        want("a world where all have died, %d px" % px, q0.paint("net", px, sun, quality=True).any() and q0.bonds_drawn == 0)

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
