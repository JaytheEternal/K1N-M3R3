# test_glass.py -- the glassy creatures of the Quality look (proofwork/spec-GLASS.md): arms are bonds, gold is a real escape, watching changes nothing.
import sys

import kin_tmp
kin_tmp.use()
import numpy as np

import look
import recipe
import savegame

BAD = []
SUN = np.array([1.0, 0.0, 0.0])
NONE = 0xFFFFFFFF


def want(name, ok, note=""):
    print("OK  " if ok else "FAIL", name, note, flush=True)
    if not ok:
        BAD.append(name)


def crowd():
    w = recipe.new("lowlands", recipe.lowlands_params(32, seed=3), "gpu")
    for _ in range(400):
        w.step()
    before, lp = savegame.pack(w), look.LookPainter(w, refresh=1000)
    px = 8
    W, H = 4 * 32 * px, 3 * 32 * px
    def shot(x, y, sq, view="net"):
        wide = (W if view == "net" else H) * px / sq
        return lp.paint(view, px, SUN, yaw=0.4, pitch=0.2, quality=True, window=(x, y, x + wide, y + H * px / sq)).astype(int)
    for view, x, y in (("net", 40 * px, 40 * px), ("sphere", 40 * px, 44 * px)):
        a = shot(x, y, 256, view)
        want(view + ": it is glass", lp.glassy and lp.bonds_drawn > 0, "%d bonds" % lp.bonds_drawn)
        want(view + ": same picture twice", np.array_equal(a, shot(x, y, 256, view)))
        # moved by 64 pixels: what is in both pictures looks the same, so nobody at the edge is forgotten
        b = shot(x + 64 * px / 256, y, 256, view)
        off = np.abs(a[:, 64:] - b[:, :-64]).max(2)
        want(view + ": nothing changes at the edge when the picture moves", (off > 40).mean() < 0.002, "%.5f of the pixels" % (off > 40).mean())
    a, b, c = shot(40 * px, 40 * px, 128.5), shot(40 * px, 40 * px, 129.9), shot(40 * px, 40 * px, 131.3)
    one, two = np.abs(b - a).mean(), np.abs(c - b).mean()
    want("no jump where solids start turning into glass", two < 1.5 * one + 1.0, "%.2f before, %.2f across" % (one, two))
    want("watching changes nothing", savegame.differences(before, savegame.pack(w)) == [])


def hub():
    """One creature with n partners around it has n arms."""
    w = recipe.new("lowlands", recipe.lowlands_params(32, seed=3), "gpu")
    cap = w.p.capacity
    q = w.device.queue
    rows = np.frombuffer(q.read_buffer(w.parts_buf, 0, 4 * 11 * cap), np.uint32).reshape(11, cap).copy()
    lp = look.LookPainter(w, refresh=1)
    for n in range(7):
        rows[5] = 0
        bond = np.full((cap, 6), NONE, np.uint32)
        for k in range(n + 1):
            turn = 2 * np.pi * (k - 1) / max(n, 1) + 0.3
            far = 0.0 if k == 0 else 1.5
            rows[0, k], rows[1, k] = int((16 + far * np.cos(turn)) * 65536), int((16 + far * np.sin(turn)) * 65536)
            rows[2:4, k], rows[4, k], rows[5, k], rows[6, k], rows[7:11, k] = 0, 10 ** 6, 1, 0, (9, 0, 0, 0)
            if k:
                bond[0, k - 1], bond[k, 0] = k, 0
        q.write_buffer(w.parts_buf, 0, rows)
        q.write_buffer(w.bond_buf, 0, bond)
        px, sq = 8, 240
        W, H = 1024 * px / sq, 768 * px / sq
        x, y = 48 * px, 48 * px
        a = lp.paint("net", px, SUN, quality=True, dim=0.01, forest=0.0, window=(x - W / 2, y - H / 2, x + W / 2, y + H / 2)).max(2)
        turn = np.linspace(0, 2 * np.pi, 2000, endpoint=False)
        ring = a[(384 + 0.6 * sq * np.sin(turn)).astype(int), (512 + 0.6 * sq * np.cos(turn)).astype(int)] > 60
        wide = np.convolve(np.r_[ring[-20:], ring, ring[:20]], np.ones(41), "valid") > 0          # both edges of an arm count as one
        arms = int((wide & ~np.roll(wide, 1)).sum()) if not wide.all() else -1
        want("%d bonds, %d arms" % (n, n), arms == n and lp.bonds_drawn == n, "arms seen %d, bonds counted %d" % (arms, lp.bonds_drawn))


def gold():
    w = recipe.new("lowlands", recipe.lowlands_params(32, seed=3), "gpu")
    cap = w.p.capacity
    q = w.device.queue
    rows = np.frombuffer(q.read_buffer(w.parts_buf, 0, 4 * 11 * cap), np.uint32).reshape(11, cap).copy()
    rows[5] = 0
    rows[5, :6] = 1
    lp = look.LookPainter(w, refresh=1000)
    start = w.t
    def see(shares, steps=10):
        rows[4, :6] = [int(s * w.p.split_q) for s in shares]
        q.write_buffer(w.parts_buf, 0, rows)
        w.t += steps
        lp.paint("net", 2, SUN, quality=True)
        return (np.frombuffer(q.read_buffer(lp.mended_buf, 0, 8 * cap), np.uint32).reshape(cap, 2)[:6, 1] & 0xFFFF).tolist()
    # 0: starves, climbs, recovers. 1: always well. 2: low, but never nearly out. 3: a newborn takes the slot. 4: dies on the way. 5: falls back
    see((.5, .5, .06, .5, .5, .5))
    see((.01, .5, .04, .01, .01, .01))
    rows[7, 4] ^= 1                                # 4 is somebody else from now on
    see((.1, .5, .1, .5, .1, .1))
    g = see((.3, .5, .3, .5, .3, .01))
    want("gold only for the one that nearly starved, climbed and recovered", g[0] > 0 and g[1:] == [0] * 5, str(g))
    g2 = see((.3, .5, .3, .5, .3, .1), 100)
    want("gold runs out with time", g2[0] == g[0] - 100, "%d, %d" % (g[0], g2[0]))
    g3 = see((.3, .5, .3, .5, .3, .3), int(w.p.day_steps))
    want("after a day it is gone, the late one has it now", g3[0] == 0 and g3[5] > 0, str(g3))
    w.t = start
    want("going back in time forgets it", see((.5,) * 6, 0) == [0] * 6)


def nerves():
    w = recipe.new("lowlands", recipe.lowlands_params(32, seed=3), "gpu")
    cap = w.p.capacity
    k = int(np.flatnonzero(np.frombuffer(w.device.queue.read_buffer(w.parts_buf, 20 * cap, 4 * cap), np.uint32) == 1)[0])
    rows = np.frombuffer(w.device.queue.read_buffer(w.parts_buf, 0, 4 * 11 * cap), np.uint32).reshape(11, cap).copy()
    rows[5] = 0
    rows[0, k], rows[1, k], rows[5, k], rows[6, k], rows[7:11, k] = 16 * 65536, 16 * 65536, 1, 0, (9, 0, 0, 0)
    w.device.queue.write_buffer(w.parts_buf, 0, rows)
    lp, real, seen = look.LookPainter(w, refresh=1), look.brain_units, []
    try:
        for units in (0.0, 16.0, 32.0, -1.0):
            look.brain_units = lambda p, u=units: u
            a = lp.paint("net", 8, SUN, quality=True, bonds=False, dim=0.01, forest=0.0, window=(48 * 8 - 16, 48 * 8 - 12, 48 * 8 + 16, 48 * 8 + 12)).astype(int)
            seen.append(int(((a[..., 2] > a[..., 1] + 40) & (a[..., 0] > a[..., 1])).sum()))
    finally:
        look.brain_units = real
    want("no brain, no violet; a larger brain has more of it", seen[0] == 0 and 0 < 1.3 * seen[1] < seen[2], str(seen))
    want("a size nobody knows yet is not drawn", seen[3] == 0)


if __name__ == "__main__":
    for part in (crowd, hub, gold, nerves):
        part()
    print("GLASS OK" if not BAD else "GLASS FAILED %d" % len(BAD))
    sys.exit(1 if BAD else 0)
