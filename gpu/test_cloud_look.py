# test_cloud_look.py -- clouds in the picture (PROJECTS/clouds/spec-CLOUDS.md, part D). Prints CLOUD LOOK OK only if every check passes.
# Expected shade comes from clouds.py, the sim's own reference; needs a graphics card, no window.
import kin_tmp; kin_tmp.use()
import sys
import numpy as np
import clouds
import look
import test_sky_clock as tc
import test_look as tl

SKY = 5
LUM = np.array([0.3, 0.6, 0.1])


def sky_world(mode, strength=65536, rows=(), t=0, **kw):
    w = tl.scene(list(rows), **kw)
    w.set_clouds(mode, SKY, strength)
    w.t = t                                          # only the clock: the picture may depend on nothing else
    return w


def shown(w, lp, view="net", px=8, opacity=0.5, **kw):
    a, b = (lp.paint(view, px, tl.SUN, clouds=o, **kw).astype(float) for o in (0.0, opacity))
    return a, b


def part_same_sky():
    """The picture's clouds lie where the sim's shade lies."""
    for mode, t in ((clouds.DRIFT, 0), (clouds.DRIFT, 9000), (clouds.FROZEN, 9000)):
        w = sky_world(mode, t=t)
        lp = look.LookPainter(w)
        shade = 1 - clouds.shade(w.geom["nq"], *clouds.words(SKY, mode, t, w.p.day_steps)) / 65536.0     # 0 to 0.6
        for view in ("net", "map", "sphere"):
            kw = dict(yaw=0.3, pitch=0.2) if view == "sphere" else {}
            sq = tl.squares(w, view, 8, **kw)
            for fine in ((False, True) if view != "sphere" else (False,)):     # the Quality globe is a little smaller than squares() says
                a, b = shown(w, lp, view, opacity=1.0, quality=fine, **kw)
                on = sq >= 0
                s = shade[np.maximum(sq, 0)] / 0.6
                moved = np.abs(b - a).max(-1)
                name = "%s, %s, step %d%s" % (view, ("", "drifting", "frozen")[mode], t, ", Quality" if fine else "")
                tl.check((moved[on & (s > 0.9)] > 8).mean() > 0.97, "cloud where the sim has full shade: " + name)
                tl.check((moved[on & (s == 0)] > 8).mean() < 0.03, "clear where the sim has none: " + name)
                tl.check((moved[~on] == 0).all(), "nothing drawn beside the world: " + name)


def part_edges():
    """The Quality globe, a picture that grows, and a window that reaches past the net."""
    w = sky_world(clouds.DRIFT)
    lp = look.LookPainter(w)
    shade = (1 - clouds.shade(w.geom["nq"], *clouds.words(SKY, clouds.DRIFT, 0, w.p.day_steps)) / 65536.0) / 0.6
    c, r, u = tl.sg.sphere_camera(w, 0.3, 0.2)
    for px in (4, 10):                               # the second one needs a larger buffer
        D = 3 * tl.N * px
        k = (np.arange(D) + 0.5 - D / 2) / (D / 2 * look.AIR)
        a, b = np.meshgrid(k, -k)
        z2 = 1 - a * a - b * b
        s = np.where(z2 < 0, -1, shade[tl.sg.dir_to_square(a[..., None] * r + b[..., None] * u + np.sqrt(np.maximum(z2, 0))[..., None] * c, tl.N)])
        x, y = shown(w, lp, "sphere", px, opacity=1.0, quality=True, yaw=0.3, pitch=0.2)
        moved = np.abs(y - x).max(-1)
        tl.check((moved[z2 < 0] == 0).all() and (moved[s > 0.9] > 8).mean() > 0.97 and (moved[s == 0] > 8).mean() < 0.03, "Quality globe, %d wide" % D)
    x, y = shown(w, lp, "net", 8, opacity=1.0, quality=True, window=(-128.0, -96.0, 384.0, 288.0))
    tl.check(np.array_equal(x[:, :255], y[:, :255]) and np.array_equal(x[:191], y[:191]), "nothing left of or above the net")


def part_only_picture():
    """0 hides them, and no opacity changes the world."""
    rows = [(0, 5.5 + i, 9.5, 5000, tl.DIETS[i % 5]) for i in range(20)]
    w = sky_world(clouds.DRIFT, strength=clouds.STRENGTH16, rows=rows, t=43)
    before = (w.get_parts().copy(), w.cloud_table().copy())
    lp = look.LookPainter(w)
    clear = sky_world(clouds.OFF, rows=rows, t=43)
    lc = look.LookPainter(clear)
    for fine in (False, True):
        a = lp.paint("net", 8, tl.SUN, clouds=0.0, quality=fine)
        tl.check(np.array_equal(a, lc.paint("net", 8, tl.SUN, clouds=0.0, quality=fine)), "hidden clouds: the picture of a clear world, quality %d" % fine)
        tl.check(np.array_equal(lc.paint("net", 8, tl.SUN, clouds=1.0, quality=fine), a), "a clear world has no clouds to draw, quality %d" % fine)
        c, d = (lp.paint("net", 8, tl.SUN, clouds=o, quality=fine).astype(float) for o in (0.5, 1.0))
        tl.check(np.abs(c - a).sum() * 1.5 < np.abs(d - a).sum(), "a higher opacity shows more, quality %d" % fine)
    tl.check(np.array_equal(before[0], w.get_parts()) and np.array_equal(before[1], w.cloud_table()) and w.t == 43, "the world is unchanged")


def part_creatures():
    """Close up, at the starting opacity, a creature under the thickest cloud keeps at least half of its contrast."""
    w0 = sky_world(clouds.DRIFT)
    shade = clouds.shade(w0.geom["nq"], *clouds.words(SKY, clouds.DRIFT, 0, w0.p.day_steps)).reshape(6, tl.N, tl.N).astype(int)
    lit = np.maximum(0, w0.geom["nq"] / 32768.0 @ tl.SUN).reshape(6, tl.N, tl.N)
    edge = 3
    inner = np.where(lit > 0.3, shade, 99999)[:, edge:-edge, edge:-edge]
    f, i, j = np.unravel_index(np.argmin(inner), inner.shape)
    i, j = i + edge, j + edge
    tl.check(shade[f, i, j] < 27000, "found a thick cloud by day")
    px = 48
    for fine in (False, True):
        pics = {}
        for alive in (False, True):
            w = sky_world(clouds.DRIFT, rows=[(f, i + 0.5, j + 0.5, 1 << 20, tl.DIETS[1])] if alive else [])
            X, Y = (tl.COL[f] * tl.N + i) * px, (tl.ROW[f] * tl.N + tl.N - 1 - j) * px
            lp = look.LookPainter(w)
            win = (X - 2 * px, Y - 2 * px, X + 4 * px, Y + 2.5 * px)      # the shape of the net picture, 4 to 3
            pics[alive] = [lp.paint("net", 1, tl.SUN, window=tuple(v / px for v in win), clouds=o, quality=fine).astype(float) for o in (0.0, 0.5)]
        d0, d1 = (np.abs(pics[True][k] - pics[False][k]).max(-1) for k in (0, 1))
        body = d0 > 40
        tl.check(body.sum() > 20, "the creature is in the picture, quality %d" % fine)
        tl.check(d1[body].mean() > 0.5 * d0[body].mean(), "a creature under a cloud stays visible, quality %d: %.0f of %.0f" % (fine, d1[body].mean(), d0[body].mean()))


def part_glide():
    """JOB-010: sky_step glides between ticks; None is the world's own step."""
    k = 3
    w = sky_world(clouds.DRIFT, t=43 * k)
    lp = look.LookPainter(w)
    at_tick = lp.paint("net", 8, tl.SUN, clouds=1.0)
    kept, look.sky_numbers = look.sky_numbers, tc.old_numbers_for_card      # the numbers as they were made before, through the same uniform
    try:
        old = lp.paint("net", 8, tl.SUN, clouds=1.0)
    finally:
        look.sky_numbers = kept
    same = lp.paint("net", 8, tl.SUN, clouds=1.0, sky_step=43 * k)
    tl.check(np.abs(at_tick.astype(int) - old.astype(int)).max() <= 1,
             "a picture at step 43*k equals the old numbers within 1 of 255")
    tl.check(np.array_equal(same, at_tick),
             "sky_step as the world's own step equals None")
    between = lp.paint("net", 8, tl.SUN, clouds=1.0, sky_step=43 * k + 20)
    tl.check(not np.array_equal(between, at_tick) and np.abs(between.astype(int) - at_tick.astype(int)).max() > 1,
             "a picture at 43*k+20 differs from the tick")
    frozen = sky_world(clouds.FROZEN, t=100)
    lf = look.LookPainter(frozen)
    a = lf.paint("net", 8, tl.SUN, clouds=1.0)
    frozen.t = 9000
    tl.check(np.array_equal(a, lf.paint("net", 8, tl.SUN, clouds=1.0)),
             "a frozen world gives the same picture at two steps")


def main():
    for part in (part_same_sky, part_edges, part_only_picture, part_creatures, part_glide):
        try:
            part()
        except Exception as e:
            tl.check(False, "%s raised %s: %s" % (part.__name__, type(e).__name__, str(e)[:300]))
    print("CLOUD LOOK OK" if not tl.BAD else "CLOUD LOOK FAILED %d" % len(tl.BAD))
    return 1 if tl.BAD else 0


if __name__ == "__main__":
    sys.exit(main())
