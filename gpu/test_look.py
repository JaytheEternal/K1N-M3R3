# test_look.py -- the world look (proofwork/spec-LOOK.md, L1 to L9): expected pictures worked out in numpy, from the rules alone.
# Plan of the parts by Qwen4, geometry by Claude. Prints LOOK OK only if every part passes.
import kin_tmp; kin_tmp.use()
import sys
import numpy as np
import body_stats
import bond_run
import bp_terrain
import globe_cpu as gc
import globe_geom as gg
import globe_gpu
import snap_globe as sg
import terrain

N, CAP, NONE = 32, 4096, 0xFFFFFFFF
FR = np.asarray(gg.FRAMES, float)
SUN = np.array([1.0, 0.0, 0.0])
COL, ROW = (1, 2, 3, 0, 1, 1), (1, 1, 1, 1, 0, 2)
LAND = np.array(bp_terrain.FILM_LAND["colors"], float)
WAY = np.array(bp_terrain.FILM_COLORS, float)
SIZE = np.array(bond_run.SIZE_COLORS, float)
FOREST, BOND = np.array([22.0, 70.0, 38.0]), np.array([235, 235, 225])
G = 65536
DIETS = [[0, G, 0, 0], [G, 0, 0, 0], [0, 0, G, 0], [G // 2, G // 2, 0, 0], [G // 4] * 4]   # one of every way of life, 0 to 4
BAD = []


def check(ok, name):
    print("OK  " if ok else "FAIL", name, flush=True)
    if not ok:
        BAD.append(name)


def scene(rows, pairs=(), valve=0, shut=False, genes=True, **kw):
    """The rows are the only living creatures: (face, u, v, energy, diet), u and v in squares; slot = place in the list."""
    w = globe_gpu.GpuGlobe(gc.GlobeParams(N=N, F=4, n0=16, capacity=CAP, seed=3, **kw))
    P = np.zeros_like(w.get_parts())
    for k, (f, u, v, e, diet) in enumerate(rows):
        P[[gc.ROW_FACE, gc.ROW_PU, gc.ROW_PV, gc.ROW_E, gc.ROW_ALIVE], k] = f, int(u * 65536), int(v * 65536), e, 1
        P[gc.ROW_A:gc.ROW_A + 4, k] = diet
    w.set_parts(P)
    if genes:
        genes = np.zeros((CAP, 10), np.uint32)
        genes[:, 1] = valve
        w.set_bgenes(3, genes, ms16=0)
        T = np.full((CAP, 6), NONE, np.uint32)
        for i, j in pairs:
            for a, b in ((i, j), (j, i)):
                T[a, int(np.flatnonzero(T[a] == NONE)[0])] = b
        w.set_bonds(shut=shut, table=T)
    return w


def direction(f, u, v):
    a, b = u * (np.pi / 2) / N - np.pi / 4, v * (np.pi / 2) / N - np.pi / 4
    d = FR[f, 0] + np.tan(a) * FR[f, 1] + np.tan(b) * FR[f, 2]
    return d / np.linalg.norm(d)


def spot(d):
    """(face, u, v) of a direction."""
    f = int(np.argmax(FR[:, 0] @ d))
    n, a, b = FR[f] @ d
    return f, (np.arctan(a / n) + np.pi / 4) / (np.pi / 2) * N, (np.arctan(b / n) + np.pi / 4) / (np.pi / 2) * N


def place(w, view, px, f, u, v, window=None, yaw=None, pitch=None):
    """(x, y, near): the place on the picture."""
    d, near = direction(f, u, v), True
    if view == "net":
        W, H = 4 * N * px, 3 * N * px
        x, y = (COL[f] * N + u) * px, (ROW[f] * N + N - v) * px
    elif view == "map":
        W, H = 4 * N * px, 2 * N * px
        x, y = (np.arctan2(d[1], d[0]) / (2 * np.pi) + 0.5) * W, (0.5 - np.arcsin(d[2]) / np.pi) * H
    else:
        W = H = 3 * N * px
        c, r, up = sg.sphere_camera(w, yaw, pitch)
        x, y, near = W / 2 + d @ r * (W / 2 - 2), W / 2 - d @ up * (W / 2 - 2), d @ c > 0
    if window is not None:
        x, y = (x - window[0]) * W / (window[2] - window[0]), (y - window[1]) * H / (window[3] - window[1])
    return x, y, near


def squares(w, view, px, yaw=None, pitch=None):
    """(H, W) int: the square under each pixel, -1 = black."""
    if view == "net":
        out = np.full((3 * N, 4 * N), -1)
        for f in range(6):
            sq = f * N * N + np.arange(N)[None, :] * N + (N - 1 - np.arange(N))[:, None]
            out[ROW[f] * N:(ROW[f] + 1) * N, COL[f] * N:(COL[f] + 1) * N] = sq
        return out.repeat(px, 0).repeat(px, 1)
    if view == "map":
        W, H = 4 * N * px, 2 * N * px
        lon, lat = np.meshgrid(-np.pi + (np.arange(W) + 0.5) * 2 * np.pi / W, np.pi / 2 - (np.arange(H) + 0.5) * np.pi / H)
        return sg.dir_to_square(np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], -1), N)
    D = 3 * N * px
    k = np.arange(D) + 0.5 - D / 2
    a, b = np.meshgrid(k / (D / 2 - 2), -k / (D / 2 - 2))
    z2 = 1 - a * a - b * b
    c, r, u = sg.sphere_camera(w, yaw, pitch)
    d = a[..., None] * r + b[..., None] * u + np.sqrt(np.maximum(z2, 0))[..., None] * c
    return np.where(z2 < 0, -1, sg.dir_to_square(d, N))


def ground(w, sun=SUN, dim=1.0, forest=0.5):
    """(S, 3) float: L2, L4, L3."""
    kind = np.zeros(w.p.S, int)
    if w.terrain is not None:
        split, sink, k = terrain.unpack(w.terrain)
        kind = bp_terrain.film_ground(dict(kind=k, split=split)).astype(int)
    c = (w.forest.cover_soil()[0] / 255.0 if w.forest is not None else np.zeros(w.p.S))[:, None] * forest
    day = 0.55 + 0.45 * np.sqrt(np.maximum(0, w.geom["nq"] / 32768.0 @ sun))
    return (LAND[kind] * (1 - c) + FOREST * c) * day[:, None] * dim


def far(w, colour="way", **kw):
    """(S, 3) float: L6 over the ground."""
    P = w.get_parts()
    alive = P[gc.ROW_ALIVE] == 1
    if colour == "way":
        col = WAY[bp_terrain.ways(P[gc.ROW_A:gc.ROW_A + 4, alive])]
    else:
        size = body_stats.bodies(w.bonds(), P[gc.ROW_ALIVE])[1][alive]
        col = SIZE[np.searchsorted(bond_run.SIZES, size, "right") - 1]
    sq = (P[gc.ROW_FACE] * N * N + (P[gc.ROW_PU] >> 16) * N + (P[gc.ROW_PV] >> 16))[alive].astype(int)
    n = np.bincount(sq, minlength=w.p.S)[:, None]
    mean = np.stack([np.bincount(sq, col[:, k], w.p.S) for k in range(3)], 1) / np.maximum(n, 1)
    a = np.minimum(0.85, 0.75 * np.sqrt(n / 12.0))
    return ground(w, **kw) * (1 - a) + mean * a


def same(img, want, sq, wrong=0.0):
    """All pixels as wanted (2 of 255), black outside; a share `wrong` may differ (rounding at the borders of squares)."""
    exp = np.where(sq[..., None] < 0, 0, want[np.maximum(sq, 0)])
    off = (np.abs(img.astype(float) - exp) > 2).any(-1).mean()
    if off > wrong:
        print("      %.4f of the pixels differ" % off)
    return img.dtype == np.uint8 and img.shape == exp.shape and off <= wrong


def crowd(n, seed, energy=(1, 1 << 24)):
    r = np.random.default_rng(seed)
    rows = [(int(r.integers(6)), r.uniform(0, N), r.uniform(0, N), int(r.integers(*energy)), r.integers(0, 50000, 4)) for _ in range(n)]
    ties = [(1, 5.5, 5.5 + k, 1000, d) for k, d in enumerate(([0, 0, 0, 0], [G, G, G, G], [G, G, 0, 0], [0, 0, G, G], [0, G, G, 0], [3, 0, 1, 0],
            [0, 3, 0, 1], [8, 1, 1, 0], [4, 4, 1, 1], [5, 5, 3, 0], [2, 0, 6, 0], [15, 5, 0, 0], [1, 1, 1, 0]))]
    heap = [(0, 9.5, 9.5, 500, DIETS[k % 5]) for k in range(40)] + [(2, 3.5, 3.5, 500, DIETS[0]) for _ in range(12)]
    return rows + ties + heap


def part_ground(look):
    w = scene([])
    for view in ("net", "map", "sphere"):
        for px in (1, 8):
            img = look.LookPainter(w).paint(view, px, SUN)
            check(same(img, ground(w), squares(w, view, px), 0 if view == "net" else 0.003), "L1 L2 L3 empty world, %s, px %d" % (view, px))
    lp = look.LookPainter(w)
    sun = direction(4, 9, 20)
    check(same(lp.paint("net", 1, sun, dim=0.5), ground(w, sun, 0.5), squares(w, "net", 1)), "L3 another sun, dim 0.5")
    r = np.random.default_rng(1)
    w.terrain = terrain.pack(r.choice([0, 32768, 65536], w.p.S), np.zeros(w.p.S, int), r.integers(0, 2, w.p.S))
    check(same(lp.paint("net", 1, SUN), ground(w), squares(w, "net", 1)), "L2 four kinds of ground, set after the painter was made")
    w = scene([], forests=1, forest_spinup=1.0)
    share = (w.forest.cover_soil()[0] > 0).mean()
    lp = look.LookPainter(w)
    for x in (0.0, 0.5, 1.0):
        check(0 < share < 1 and same(lp.paint("net", 1, SUN, forest=x), ground(w, forest=x), squares(w, "net", 1)), "L4 forest %.1f" % x)
    for _ in range(150):
        w.step()
    check(same(lp.paint("net", 1, SUN, forest=1.0), far(w, forest=1.0), squares(w, "net", 1)), "L4 L6 after 150 steps with the same painter")


def part_far(look):
    r = np.random.default_rng(5)
    rows = crowd(1500, 2)
    free = [int(i) for i in r.permutation(len(rows))]
    pairs, chain = [], (2, 3, 5, 8, 9, 12)
    for n in chain:
        body = [free.pop() for _ in range(n)]
        pairs += list(zip(body, body[1:]))
    w = scene(rows, pairs, valve=9)
    lp = look.LookPainter(w)
    for view in ("net", "map", "sphere"):
        img = lp.paint(view, 1, SUN)
        check(same(img, far(w), squares(w, view, 1), 0 if view == "net" else 0.01), "L5 L6 ways of life, " + view)
    check(lp.bonds_drawn == 0, "L8 no bonds in the far case")
    check(same(lp.paint("net", 1, SUN, colour="size"), far(w, "size"), squares(w, "net", 1)), "L5 L6 body sizes")
    T = np.full((CAP, 6), NONE, np.uint32)
    T[7, 0], T[8, 0] = 8, 7
    w.set_bonds(table=T)
    lp.forget_sizes()       # sizes are worked out about once a second, not every picture (test_size_clock.py)
    check(same(lp.paint("net", 1, SUN, colour="size"), far(w, "size"), squares(w, "net", 1)), "L5 body sizes follow the bonds when worked out again")


def part_near(look):
    e = [1, 10, 100, 1000, 10000, 100000]
    rows = [(0, 4.5 + 4 * k, 6.5, x, DIETS[k % 5]) for k, x in enumerate(e)]
    w = scene(rows)
    lp, empty = look.LookPainter(w), look.LookPainter(scene([]))
    le = np.log1p(np.array(e, float))
    lo, hi = np.percentile(le, 5), np.percentile(le, 99)
    for view, window in (("net", None), ("net", (264, 420, 392, 516)), ("net", (300, 440, 364, 488)), ("map", None), ("sphere", None)):
        px, yaw, pitch = 8, 180.0 / np.pi * np.arctan2(FR[0, 0, 1], FR[0, 0, 0]), 0.0
        if view == "sphere":
            sun = np.array(gc.sun_vector(w.p, w.t), float)
            yaw -= np.degrees(np.arctan2(sun[1], sun[0]))
        img = lp.paint(view, px, SUN, window=window, yaw=yaw, pitch=pitch).astype(int)
        gone = np.abs(img - empty.paint(view, px, SUN, window=window, yaw=yaw, pitch=pitch)).sum(-1) > 0
        W = img.shape[1]
        width = (W / 2 - 2) * np.pi / 2 / N if view == "sphere" else px * W / (window[2] - window[0] if window else W)
        good = True
        for k, (f, u, v, _, _) in enumerate(rows):
            x, y, near = place(w, view, px, f, u, v, window, yaw, pitch)
            if not (near and 25 < x < W - 25 and 25 < y < img.shape[0] - 25):
                continue
            want = np.clip(0.16 * width * (0.6 + 0.4 * np.clip((le[k] - lo) / (hi - lo), 0, 1)), 1, 20)
            got = np.sqrt(gone[int(y) - 24:int(y) + 25, int(x) - 24:int(x) + 25].sum() / np.pi)
            if np.abs(img[int(y), int(x)] - WAY[k % 5]).max() > 2 or abs(got - want) > 0.8:
                good = False
                print("      creature %d: colour %s, radius %.1f, wanted %.1f" % (k, img[int(y), int(x)], got, want))
        check(good, "L7 discs, %s%s" % (view, " in a window %d wide" % (window[2] - window[0]) if window else ""))
    trio = scene([(0, 4.5 + 3 * k, 6.5, 9, DIETS[0]) for k in range(6)], [(0, 1), (2, 3), (3, 4)])
    lp = look.LookPainter(trio)
    lp.paint("net", 8, SUN)
    lp.paint("net", 1, SUN)                          # near, far, near with the same painter
    img = lp.paint("net", 8, SUN, colour="size").astype(int)
    at = [place(trio, "net", 8, 0, 4.5 + 3 * k, 6.5) for k in range(6)]
    check(all(np.abs(img[int(y), int(x)] - SIZE[c]).max() <= 2 for (x, y, _), c in zip(at, (1, 1, 2, 2, 2, 0))), "L5 L7 discs by body size")
    pile = scene([(0, 9.5, 9.5, 1000, DIETS[k % 5]) for k in range(9)] + [(0, 20.5, 9.5, 1000, DIETS[1])])
    lp = look.LookPainter(pile)
    a, b = lp.paint("net", 8, SUN), lp.paint("net", 8, SUN)
    x, y, _ = place(pile, "net", 8, 0, 9.5, 9.5)
    check(np.abs(a[int(y), int(x)] - WAY[8 % 5]).max() <= 2, "L7 the higher slot wins")
    check(np.array_equal(a, b), "L7 twice the same picture")


def drawn(lp, *a, **kw):
    """(count, pixels that the bonds changed, picture)."""
    img = lp.paint(*a, **kw)
    n = lp.bonds_drawn
    return n, (img != lp.paint(*a, bonds=False, **kw)).any(-1), img


def on_line(mask, p, q, share=0.9):
    """Is the straight line p to q covered, but for the discs at its ends?"""
    p, q = np.array(p[:2]), np.array(q[:2])
    t = np.linspace(0, 1, 200)[:, None]
    at = p + (q - p) * t
    far_ = (np.hypot(*(at - p).T) > 4) & (np.hypot(*(at - q).T) > 4)
    at = at[far_].astype(int)
    return len(at) > 0 and mask[np.clip(at[:, 1], 0, mask.shape[0] - 1), np.clip(at[:, 0], 0, mask.shape[1] - 1)].mean() >= share


def part_bonds(look):
    px = 8
    edges = [(f, g) for f in range(6) for g in range(f) if abs(FR[f, 0] @ FR[g, 0]) < 0.5]
    check(len(edges) == 12, "fixture: 12 edges")
    for view in ("net", "map", "sphere"):
        good = True
        for f, g in edges:
            for k in (-0.5, 0.2):
                side = np.cross(FR[f, 0], FR[g, 0]) * k
                A, B = (spot(d / np.linalg.norm(d)) for d in (1.2 * FR[f, 0] + FR[g, 0] + side, FR[f, 0] + 1.3 * FR[g, 0] + side))
                w = scene([A + (1, DIETS[0]), B + (1, DIETS[1])], [(0, 1)], valve=65535)
                mid = direction(*A) + direction(*B)
                sun = np.array(gc.sun_vector(w.p, w.t), float)
                cam = {}
                if view == "sphere":
                    cam = dict(yaw=float(np.degrees(np.arctan2(mid[1], mid[0]) - np.arctan2(sun[1], sun[0]))),
                               pitch=float(np.degrees(np.arcsin(mid[2] / np.linalg.norm(mid)))))
                n, mask, _ = drawn(look.LookPainter(w), view, px, SUN, **cam)
                p, q = place(w, view, px, *A, **cam), place(w, view, px, *B, **cam)
                if view == "net":   # each half runs from its creature to the edge of its own face, and nowhere else
                    ok, S = n == 1, N * px
                    for (F, u, v), at, (F2, u2, v2) in ((A, p, B), (B, q, A)):
                        d = direction(F2, u2, v2)
                        d = FR[F] @ d / (FR[F, 0] @ d)
                        to = (COL[F] * N + (np.arctan(d[1]) / (np.pi / 2) + 0.5) * N) * px, (ROW[F] * N + N - (np.arctan(d[2]) / (np.pi / 2) + 0.5) * N) * px
                        x0, y0 = COL[F] * S, ROW[F] * S
                        t = np.linspace(0, 1, 400)[:, None]
                        path = np.array(at[:2]) + (np.array(to) - at[:2]) * t
                        inside = ((path > (x0, y0)) & (path < (x0 + S, y0 + S))).all(1)
                        end = path[inside][-1]
                        ok = ok and (on_line(mask, at, end) or np.hypot(*(end - at[:2])) < 9)
                        mask[y0:y0 + S, x0:x0 + S] &= False
                    ok = ok and not mask.any()
                elif view == "map" and abs(p[0] - q[0]) > mask.shape[1] / 2:   # off both edges
                    W = mask.shape[1]
                    left, right = (p, q) if p[0] < q[0] else (q, p)
                    ok = n == 1 and on_line(mask, left, (0, (p[1] + q[1]) / 2), 0.4) and mask[:, W // 4:3 * W // 4].sum() == 0
                else:
                    ok = n == 1 and on_line(mask, p, q)
                if not ok:
                    good = False
                    print("      faces %d and %d, offset %.1f: %d drawn, %d pixels" % (f, g, k, n, mask.sum()))
        check(good, "L8 a bond over every edge of the cube, " + view)
    r = np.random.default_rng(4)
    rows = crowd(700, 9)
    P = np.array([direction(*row[:3]) for row in rows])
    room, pairs = np.zeros(len(rows), int), []
    for i in r.permutation(len(rows)):
        for j in np.argsort(-(P @ P[i]))[:4]:
            if i != j and room[i] < 6 and room[j] < 6 and (i, j) not in pairs and (j, i) not in pairs:
                pairs.append((i, j))
                room[i] += 1
                room[j] += 1
    w = scene(rows, pairs, valve=30000)
    lp = look.LookPainter(w)
    for view in ("net", "map", "sphere"):
        n, mask, _ = drawn(lp, view, px, SUN)
        want = len(pairs)
        if view == "sphere":
            c = sg.sphere_camera(w, None, None)[0]
            want = sum(1 for i, j in pairs if P[i] @ c > 0 and P[j] @ c > 0)
        check(n == want and mask.any(), "L8 %d bonds counted once, %s: %d" % (want, view, n))
    for view in ("net", "map", "sphere"):            # a window counts the bonds that reach into it
        H, W = lp.paint(view, px, SUN).shape[:2]
        window = (W // 2 - W // 12, H // 2 - H // 12, W // 2 + W // 12, H // 2 + H // 12)
        n, mask, _ = drawn(lp, view, px, SUN, window=window)
        lo = hi = 0
        for i, j in pairs:
            p, q = place(w, view, px, *rows[i][:3], window), place(w, view, px, *rows[j][:3], window)
            if view == "net" and rows[i][0] != rows[j][0] or not (p[2] and q[2]) or np.hypot(p[0] - q[0], p[1] - q[1]) > W * 2:
                hi += view == "net"                  # over an edge: counted or not, not worked out here
                continue
            t = np.linspace(0, 1, 3000)[:, None]
            path = np.array(p[:2]) + (np.array(q[:2]) - p[:2]) * t
            near = lambda m: ((path > -m) & (path < (W + m, H + m))).all(1).any()
            lo += near(0.0)
            hi += near(5.0)
        check(0 < lo <= n <= hi and n < len(pairs) and mask.any(), "L8 window, %s: %d bonds, wanted %d to %d" % (view, n, lo, hi))
    star = scene([(0, 16.3, 16.3, 9, DIETS[0])] + [(0, 16.3 + 5 * np.cos(k), 16.3 + 5 * np.sin(k), 9, DIETS[1]) for k in range(6)], [(0, k) for k in range(1, 7)], valve=65535)
    n, mask, _ = drawn(look.LookPainter(star), "net", px, SUN)
    at = [place(star, "net", px, 0, 16.3, 16.3)] + [place(star, "net", px, 0, 16.3 + 5 * np.cos(k), 16.3 + 5 * np.sin(k)) for k in range(6)]
    check(n == 6 and all(on_line(mask, at[0], q) for q in at[1:]), "L8 six bonds on one creature")
    window = (1.25 * N * px, 1.25 * N * px, 1.75 * N * px, 1.625 * N * px)
    width = px * 4 * N * px / (window[2] - window[0])
    for valve, shut in ((0, False), (32768, False), (65535, False), (65535, True)):
        w = scene([(0, 12.5, 22.5, 9, DIETS[0]), (0, 20.5, 22.5, 9, DIETS[1])], [(0, 1)], valve=valve, shut=shut)
        _, mask, img = drawn(look.LookPainter(w), "net", px, SUN, window=window)
        x, y, _ = place(w, "net", px, 0, 16.5, 22.5, window)
        got, want = mask[:, int(x)].sum(), np.clip(width * (0.03 + 0.09 * (0 if shut else valve / 65535)), 1, 8)
        ok = abs(got - want) <= 1.1 and np.abs(img[int(y), int(x)].astype(int) - BOND).max() <= 2
        check(ok, "L8 width with valve %d%s: %d pixels, wanted %.1f" % (valve, ", shut" if shut else "", got, want))


def part_plain(look):
    w = scene(crowd(200, 3), genes=False)
    lp = look.LookPainter(w)
    before = [w.get_parts(), w.get_field()]
    for view in ("net", "map", "sphere"):
        for px in (1, 8):
            a, b = lp.paint(view, px, SUN), lp.paint(view, px, SUN, colour="size")
            check(lp.bonds_drawn == 0 and a.shape == b.shape and (a != b).any(), "L9 no genes, no bonds, %s, px %d" % (view, px))
    w.set_bgenes(3, np.full((CAP, 10), 65535, np.uint32), ms16=0)
    T = np.full((CAP, 6), NONE, np.uint32)
    T[200, 0], T[201, 0] = 201, 200         # two neighbours of the crowd
    w.set_bonds(table=T)
    lp.paint("net", 8, SUN)
    check(lp.bonds_drawn == 1, "L8 bonds switched on after the painter was made")
    lp.paint("map", 8, SUN, colour="size")
    after = [w.get_parts(), w.get_field()]
    check(all(np.array_equal(a, b) for a, b in zip(before, after)) and np.array_equal(w.bonds(), T)
          and (w.bgenes() == 65535).all(), "watching changes nothing")


def main():
    import look
    for part in (part_ground, part_far, part_near, part_bonds, part_plain):
        try:
            part(look)
        except Exception as e:
            check(False, "%s raised %s: %s" % (part.__name__, type(e).__name__, str(e)[:300]))
    print("LOOK OK" if not BAD else "LOOK FAILED %d" % len(BAD))
    return 1 if BAD else 0


if __name__ == "__main__":
    sys.exit(main())
