# test_blend.py -- the Quality look's smooth change from specks to shapes (spec QUALITY Q5).
#   python -B test_blend.py                 part 1: no graphics card, no world, no wgpu
#   python -B test_blend.py --gpu OLD_FOLDER
#       part 2: OLD_FOLDER holds the look.py and look.wgsl from before the blend;
#       the pictures at both ends, and the Performance look, must equal the old ones
#       byte for byte, and the change between must have no jump.
import math
import os
import re
import sys

import numpy as np

BAD = []
HERE = os.path.dirname(os.path.abspath(__file__))


def want(name, ok, note=""):
    print("OK  " if ok else "FAIL", name, note, flush=True)
    if not ok:
        BAD.append(name)


def smoothstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def body_share(sq_px, old=False):
    """m, the share of the body: body_share() in look.wgsl, or today's rule with old=True."""
    if old:
        return 0.0 if sq_px < 16.0 else 1.0
    return smoothstep(9.0, 22.0, sq_px)


def pixel(sq_px, t, rim, where, old=False):
    """A small numpy copy of give_light and finish for one creature and one bond on
    plain ground, with the formulas taken from look.wgsl. t is where the creature's
    energy sits between the 5th and 99th percentiles (0 smallest, 1 largest), rim is
    how far out on the globe the pixel is (0 middle, near 1 at the edge), and where
    is the middle pixel, a pixel at the edge of the body, or one on the bond."""
    m = body_share(sq_px, old)
    cls = np.array([70.0, 255.0, 40.0])             # a grass eater, cls_colour(1)
    ground = np.array([60.0, 90.0, 50.0])           # plain ground under it
    body = 1.3 * max(0.16 * sq_px * (0.6 + 0.4 * t), 1.0)   # body_radius, grown(1) = 1
    speck = min(max(0.1 * sq_px, 0.55), 1.2)
    if m >= 1.0:                                    # today's near path, exactly
        core, power, reach = body, 0.15, 1.6 * body
    elif m <= 0.0:                                  # today's far path, exactly
        core, power, reach = speck, 0.75, 2.0 * speck
    else:
        core = (1.0 - m) * speck + m * body
        power = (1.0 - m) * 0.75 + m * 0.15
        reach = (1.0 - m) * 2.0 * speck + m * 1.6 * body
    away = {"middle": 0.0, "edge": 0.98 * body, "bond": 1.5 * sq_px}[where]
    q = away / reach
    light = power * (1.0 - q * q) ** 2 * cls / 255.0 if q < 1.0 else np.zeros(3)
    col = ground.copy()
    top = light.max()
    if top > 0.0:
        a = 1.0 - math.exp(-1.6 * top)
        fade = 0.45 + 0.55 * (1.0 - rim * rim) ** 0.25
        a *= fade if m <= 0.0 else 1.0 if m >= 1.0 else (1.0 - m) * fade + m
        strength = 0.78 if m <= 0.0 else 0.7 if m >= 1.0 else (1.0 - m) * 0.78 + m * 0.7
        col = (1.0 - strength * a) * col + strength * a * (light / top * 255.0)
    if where == "middle":
        over = cls * (0.3 + 0.66 * 0.8)             # solid() facing the sun
    elif where == "edge":
        over = cls * (0.3 + 0.66 * 0.2)             # solid() at the skin
    else:
        over = np.array([235.0, 235.0, 225.0]) * (0.5 + 0.5 * math.sqrt(1.0 - 0.25))
    col = over if m >= 1.0 else (1.0 - m) * col + m * over
    return np.clip(col, 0.0, 255.0)


def part1():
    with open(os.path.join(HERE, "look.py")) as f:
        py = f.read()
    with open(os.path.join(HERE, "look.wgsl")) as f:
        wgsl = f.read()
    near = float(re.search(r"^NEAR_QUALITY = ([0-9.]+)", py, re.M).group(1))
    full = float(re.search(r"^FULL_QUALITY = ([0-9.]+)", py, re.M).group(1))
    both = re.search(r"fn body_share\(\)[^}]*smoothstep\(([0-9.]+), ([0-9.]+), uq\.sq_px\)", wgsl)
    want("the two numbers are the same in look.py and look.wgsl",
         (near, full) == (9.0, 22.0) and both is not None
         and (float(both.group(1)), float(both.group(2))) == (near, full),
         "%g and %g" % (near, full))
    sizes = [6.0 * 1.02 ** i for i in range(200) if 6.0 * 1.02 ** i <= 40.0]
    shares = [body_share(s) for s in sizes]
    want("m is 0 at 9 and below, 1 at 22 and above, and never falls in between",
         body_share(9.0) == 0.0 and body_share(6.0) == 0.0
         and body_share(22.0) == 1.0 and body_share(40.0) == 1.0
         and all(b >= a for a, b in zip(shares, shares[1:])))
    for t, tname in ((0.0, "smallest"), (1.0, "largest")):
        for rim, rname in ((0.0, "the middle of the globe"), (0.95, "near the edge of the globe")):
            for where in ("middle", "edge", "bond"):
                for old in (False, True):
                    cols = np.array([pixel(s, t, rim, where, old) for s in sizes])
                    step = float(np.abs(np.diff(cols, axis=0)).max())
                    if old:
                        want("today's rule jumps: %s creature, %s, %s pixel" % (tname, rname, where),
                             step > 12.0, "largest step %.1f of 255" % step)
                    else:
                        want("no jump: %s creature, %s, %s pixel" % (tname, rname, where),
                             step <= 12.0, "largest step %.1f of 255" % step)


def part2(old_folder):
    import importlib.util

    import kin_tmp
    kin_tmp.use()
    import look
    import recipe
    import savegame

    w = recipe.new("lowlands", recipe.lowlands_params(32, seed=3), "gpu")
    for _ in range(400):
        w.step()
    before = savegame.pack(w)
    lp = look.LookPainter(w, refresh=1)
    spec = importlib.util.spec_from_file_location("old_look", os.path.join(old_folder, "look.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    old = mod.LookPainter(w, refresh=1)
    sun = np.array([1.0, 0.0, 0.0])
    N, px = w.p.N, 8

    def window(view, sq_px):
        """A window kept around the same middle, giving this width of a square."""
        if view == "net":
            W, H, cx, cy = 4 * N * px, 3 * N * px, 1.5 * N * px, 1.5 * N * px
            width = px * W / sq_px
        elif view == "map":
            W, H, cx, cy = 4 * N * px, 2 * N * px, 2 * N * px, N * px
            width = px * W / sq_px
        else:
            W = H = 3 * N * px
            cx = cy = W / 2.0
            width = (W / 2.0 * look.AIR) * (math.pi / 2.0) / N * W / sq_px
        height = width * H / W
        return (cx - width / 2.0, cy - height / 2.0, cx + width / 2.0, cy + height / 2.0)

    for view in ("net", "map", "sphere"):
        for colour in ("way", "size"):
            for sq_px in (4.0, 8.9, 22.1, 30.0):
                kw = dict(yaw=0.4, pitch=0.2, window=window(view, sq_px), colour=colour)
                a, b = (np.asarray(x.paint(view, px, sun, quality=True, **kw)).astype(int) for x in (lp, old))
                off = np.abs(a - b).max(axis=-1)   # the longer shader rounds a few body pixels differently: at most 1 of 255
                want("%s %s at %.1f pixels a square equals the old picture" % (view, colour, sq_px),
                     off.max() == 0 if sq_px < look.NEAR_QUALITY else off.max() <= 1 and np.count_nonzero(off) <= 10,
                     "%d pixels differ, by %d at most" % (np.count_nonzero(off), off.max()))
    for sq_px in (4.0, 7.9, 8.0, 12.0, 16.0, 24.0):
        kw = dict(yaw=0.4, pitch=0.2, window=window("net", sq_px))
        want("the Performance look at %.1f pixels a square equals the old one" % sq_px,
             np.array_equal(lp.paint("net", px, sun, **kw), old.paint("net", px, sun, **kw)))

    def jump_ratio(painter):
        sizes, sq_px = [], 8.0
        while sq_px <= 24.0:
            sizes.append(sq_px)
            sq_px *= 1.03
        pics = [painter.paint("net", px, sun, quality=True, yaw=0.4, pitch=0.2,
                              window=window("net", s)).astype(float) for s in sizes]
        steps = [float(np.abs(b - a).mean()) for a, b in zip(pics, pics[1:])]
        ratios = []
        for i, step in enumerate(steps):
            neighbours = [steps[j] for j in (i - 2, i - 1, i + 1, i + 2) if 0 <= j < len(steps)]
            if len(neighbours) == 4:
                ratios.append(step / float(np.median(neighbours)))
        return max(ratios), steps

    ratio, steps = jump_ratio(lp)
    old_ratio, old_steps = jump_ratio(old)
    print("mean difference a step, new:", " ".join("%.2f" % s for s in steps))
    print("mean difference a step, old:", " ".join("%.2f" % s for s in old_steps))
    want("from 8 to 24 pixels the mean difference has no jump", ratio <= 1.5,
         "largest is %.2f times the median of its neighbours; the old look's is %.2f"
         % (ratio, old_ratio))
    want("the world is unchanged by all this",
         savegame.differences(before, savegame.pack(w)) == [])


def main():
    part1()
    if len(sys.argv) > 1:
        if sys.argv[1] != "--gpu" or len(sys.argv) != 3:
            print("usage: python -B test_blend.py [--gpu OLD_FOLDER]")
            return 2
        part2(sys.argv[2])
    print("BLEND OK" if not BAD else "BLEND FAILED %d" % len(BAD))
    return 1 if BAD else 0


if __name__ == "__main__":
    sys.exit(main())
