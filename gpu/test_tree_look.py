# test_tree_look.py -- the new trees in the Quality look: real height, crown and fruit
# (look.tree_tall_squares, tree_crown_squares, fruit_ripe, fruit_dots,
# fruit_dot_radius, tree_legend, and the same sums in look.wgsl). No graphics card,
# no window: wgpu and look.py's heavier neighbours are stubbed before look is
# imported; tree_ref is the real one, so the rows and units are the world's own.
# Run: python -B test_tree_look.py -> TREE LOOK OK
# The picture itself still needs a real card: this test cannot see it.
import os
import sys
import types

for name in ("wgpu", "bp_terrain", "bond_run", "body_stats", "terrain",
             "snap_globe", "globe_cpu", "globe_geom"):
    sys.modules[name] = types.ModuleType(name)
painter = types.ModuleType("painter")
painter.rgb_of = lambda raw, w, h: raw
sys.modules["painter"] = painter

import look
import tree_ref as tr

BAD = []
HERE = os.path.dirname(os.path.abspath(__file__))


def check(name, ok, note=""):
    print("OK  " if ok else "FAIL", name, note, flush=True)
    if not ok:
        BAD.append(name)


def near(a, b):
    return abs(a - b) < 1e-9


def main():
    g = 65536
    # height: in proportion to the real height (0 to 6 squares), with a floor
    check("a seedling still shows", near(look.tree_tall_squares(0), look.TREE_FLOOR))
    check("one square tall stands 0.55 squares", near(look.tree_tall_squares(g), 0.55))
    check("three squares stand 1.65", near(look.tree_tall_squares(3 * g), 1.65))
    check("the tallest tree (6) stands 3.3, near the old decoration's 3.2",
          near(look.tree_tall_squares(6 * g), 3.3))
    check("twice as tall really is twice as tall in the picture",
          near(look.tree_tall_squares(6 * g) / look.tree_tall_squares(3 * g), 2.0)
          and near(look.tree_tall_squares(2 * g) / look.tree_tall_squares(g), 2.0))
    hs = [look.tree_tall_squares(h) for h in range(0, 6 * g + 1, g // 16)]
    check("taller never stands shorter", all(a <= b for a, b in zip(hs, hs[1:])))
    check("past the top is held at the top", near(look.tree_tall_squares(99 * g), 3.3))

    # crown from above: grows with height, never leaves its own square
    check("a seedling's crown is small", near(look.tree_crown_squares(0), 0.42 * 0.45))
    check("the tallest tree's crown is the old crown", near(look.tree_crown_squares(6 * g), 0.42))
    cs = [look.tree_crown_squares(h) for h in range(0, 6 * g + 1, g // 16)]
    check("a taller tree's crown is never smaller, and stays in its square",
          all(a <= b <= 0.42 for a, b in zip(cs, cs[1:])))

    # fruit: the pot against its dropping size, 2 * u * W
    p = types.SimpleNamespace(sun_total=1500.0, Q=1 << 20, day_steps=4300, S=6 * 64 * 64)
    u = tr.unit(p)
    check("u is a real number of quanta", u > 0, str(u))
    half_w = g // 2                                     # W = 0.5: drops at 2 * u * 0.5 = u quanta
    check("an empty pot is no fruit", look.fruit_ripe(0, half_w, u) == 0.0)
    check("half a dropping size is half ripe", near(look.fruit_ripe(u // 2, half_w, u), 0.5))
    check("a full pot is ripe", near(look.fruit_ripe(u, half_w, u), 1.0))
    check("more than full is still just ripe", look.fruit_ripe(9 * u, half_w, u) == 1.0)
    check("a tree that drops at once (W 0) shows ripe fruit",
          look.fruit_ripe(1, 0, u) == 1.0 and look.fruit_ripe(0, 0, u) == 0.0)
    check("a smaller dropping size ripens sooner",
          look.fruit_ripe(u // 4, g // 4, u) > look.fruit_ripe(u // 4, g, u))

    # dots: none, then more and bigger as it ripens
    check("no fruit, no dots", look.fruit_dots(0.0) == 0)
    check("the first fruit shows", look.fruit_dots(0.01) == 1)
    check("ripe fruit shows seven dots", look.fruit_dots(1.0) == 7)
    ds = [look.fruit_dots(r / 20) for r in range(21)]
    check("dots never go away as fruit ripens", all(a <= b for a, b in zip(ds, ds[1:])))
    check("a dot is never under 1.2 pixels", look.fruit_dot_radius(16, 0.01) >= 1.2)
    check("dots grow with ripeness and with the square",
          look.fruit_dot_radius(36, 1.0) > look.fruit_dot_radius(36, 0.2) > 0
          and look.fruit_dot_radius(110, 1.0) > look.fruit_dot_radius(36, 1.0))

    # the guide: the old words for today's trees, the real ones for the new
    check("today's trees keep the old line word for word",
          look.tree_legend(False, True) == [(None, "hills and tree height are only for looks")]
          and look.tree_legend(False, False) == look.tree_legend(False, True))
    rows = look.tree_legend(True, True)
    check("the new trees' guide names the fruit and the height",
          rows[0][0] == look.FRUIT and "fruit" in rows[0][1]
          and "taller trees really are taller" in rows[1][1]
          and "only for looks" in rows[1][1] and "tree height" not in rows[1][1].split(";")[0])
    rows = look.tree_legend(True, False)
    check("with the forest slider off the guide says so, and shows no fruit dot",
          len(rows) == 1 and rows[0][0] is None and "slider is off" in rows[0][1])

    # the shader carries the same sums and reads the world's own rows on the card
    wgsl = open(os.path.join(HERE, "look.wgsl")).read()
    src = open(os.path.join(HERE, "look.py")).read()
    viewer = open(os.path.join(HERE, "viewer.py")).read()
    check("the rows the shader reads are height, pot and W",
          (tr.HEIGHT, tr.POT, tr.TW) == (1, 3, 12)
          and "tree_buf[uq.S + s]" in wgsl and "tree_buf[3u * uq.S + s]" in wgsl
          and "tree_buf[12u * uq.S + s]" in wgsl)
    check("the shader's sums are the pure ones above",
          all(x in wgsl for x in ("max(0.22, 0.55 * h)", "0.45 + 0.55 * h / 6.0",
                                  "min(1.0, pot / drop)", "1u + u32(6.0 * min(1.0, t.ripe))",
                                  "max(1.2, uq.sq_px * (0.03 + 0.05 * t.ripe))",
                                  "vec3<f32>(255.0, 170.0, 40.0)")))
    check("today's trees keep their decoration height in the shader",
          "1.7 + 1.5 * hash3(id + 37)" in wgsl and "uq.new_trees == 1u" in wgsl)
    check("the painter binds the tree table read-only and reads nothing back",
          "ent(19, wgpu.BufferBindingType.read_only_storage)" in src
          and "forest.T" in src and ".tables(" not in src and "tree_rules" in src)
    check("the viewer asks the pure guide, by the world's own trees",
          "look.tree_legend(bool(getattr(w.p, \"tree_rules\", 0)), shown)" in viewer)

    print("TREE LOOK OK" if not BAD else "TREE LOOK FAIL: %s" % ", ".join(BAD))
    return 1 if BAD else 0


if __name__ == "__main__":
    sys.exit(main())
