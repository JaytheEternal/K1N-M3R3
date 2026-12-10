"""Claude's proof checks for spec v0.3C job P5b (creature symbols). Run: python -B check_glyphs.py [g1..g7 | gall]
A hand-built world: GpuGlobe N=32 F=4, every slot dead except 8 creatures placed by hand on face 0 (net view),
2 squares apart, with chosen diet genes, output genes, energy and velocity. Net view px=3, main window = zoom x16
(100, 101, 124, 119) -> one ground square = 48 screen px (P5e 12/9: r = s * 0.20 * (0.5 + 0.5 t), so x16 keeps
outlines and centre dots in the test; g1 also runs at x8 = 24 px). Expected pictures are drawn on the CPU.
g1 each creature's neighbourhood == CPU reference picture (>= 97% of pixels)     g2 shape class right (all 8)
g3 more energy -> bigger symbol      g4 tick pixels on the velocity side; still creatures have no tick
g5 shapes=False, or squares < 12 px (x1, x3) -> 1-px dots exactly as in P5a; x4 = 12 px -> symbols                 g6 centre dot = output-gene colour
g7 map + sphere smoke test: a symbol of plausible size is drawn around creature 0
--selftest draws the CPU reference only (no shapes call) and saves snaps/glyph_reference.png
"""
import sys, math, numpy as np
import globe_cpu as gc, globe_gpu as gq, painter

stage = sys.argv[1] if len(sys.argv) > 1 else "gall"
F, N, PX = 4, 32, 3
p = gc.GlobeParams(N=N, F=F, n0=100, capacity=4096, seed=3); w = gq.GpuGlobe(p)
cap = p.capacity; ROW_W = gc.row_w(F)
VMAX = float(p.vmax16)

# ---- the 8 hand-built creatures: (ui, vi, diet a0..a3, output w0..w3, E, vu, vv, expected shape)
CIRCLE, TRIANGLE, DIAMOND, SQUARE = 0, 1, 2, 3
GREEN, BROWN, BLUE, GREY = (0, 190, 40), (170, 90, 20), (20, 40, 190), (128, 128, 128)
C8 = [
    (2, 28, (60000, 2000, 2000, 1536), (2000, 60000, 2000, 1536), 100, 30000, 0, CIRCLE),
    (4, 28, (2000, 50000, 8000, 5536), (60000, 2000, 2000, 1536), 1000, 0, 30000, TRIANGLE),
    (6, 28, (2000, 23536, 20000, 20000), (2000, 2000, 30000, 31536), 10000, -20000, 20000, DIAMOND),
    (8, 28, (22000, 21768, 10884, 10884), (22000, 21768, 10884, 10884), 100000, 0, 0, SQUARE),   # 34/33/33
    (2, 26, (32768, 32768, 0, 0), (0, 0, 0, 65536), 1000000, 10000, -40000, SQUARE),            # 50/50 tie
    (4, 26, (32769, 32767, 0, 0), (32769, 32767, 0, 0), 200000, -50000, -10000, CIRCLE),            # just over half
    (6, 26, (0, 0, 0, 65536), (40000, 0, 25536, 0), 5000, 0, 0, DIAMOND),                      # one chem channel
    (8, 26, (1000, 40000, 20000, 4536), (1000, 1000, 1000, 62536), 300000, 40000, 30000, TRIANGLE),
]
for c in C8:
    assert sum(c[2]) == 65536 and sum(c[3]) == 65536, f"bad gene sums {c}"

parts = w.get_parts()
parts[gc.ROW_ALIVE, :] = 0
for k, (ui, vi, a, ww, E, vu, vv, _) in enumerate(C8):
    parts[gc.ROW_ALIVE, k] = 1
    parts[gc.ROW_FACE, k] = 0
    parts[gc.ROW_PU, k] = (ui << 16) | 32768
    parts[gc.ROW_PV, k] = (vi << 16) | 32768
    parts[gc.ROW_E, k] = E
    parts[gc.ROW_VU, k] = np.int32(vu).view(np.uint32)
    parts[gc.ROW_VV, k] = np.int32(vv).view(np.uint32)
    parts[gc.ROW_A:gc.ROW_A + F, k] = a
    parts[ROW_W:ROW_W + F, k] = ww
w.device.queue.write_buffer(w.parts_buf, 0, np.ascontiguousarray(parts).tobytes())

P = painter.GpuPainter(w, refresh=1)
sun = np.array(gc.sun_vector(p, w.t), np.float64); sun /= np.linalg.norm(sun)
W, H = 4 * N * PX, 3 * N * PX
WIN = (100, 101, 124, 119)                    # zoom x16 on face 0 (net block col 1, row 1): 48 px squares
WIN8 = (96, 96, 144, 132)                     # zoom x8: 24 px squares (small symbols, g1 only)
FACTOR, MIN_S = 0.20, 12.0                    # P5e (Owner 12/9 10:17 PM): radius factor, symbols from 12 px squares


def paint(view="net", window=WIN, dots=True, shapes=False, yaw=100.0, pitch=-30.0):
    kw = {"shapes": True} if shapes else {}           # --selftest runs before shapes= exists
    return np.asarray(P.paint(view, PX, sun, dim=0.5, pct=99.9, yaw=yaw, pitch=pitch, dots=dots,
                              window=window, **kw)).astype(np.int64)


# ---- CPU reference maths (spec v0.3C P5b + D5)
def group(g):
    s = [g[0], g[1], sum(g[2:])]
    m = int(np.argmax(s))                     # ties -> lower group
    return m if s[m] > 32768 else 3


le = np.log1p(np.array([c[4] for c in C8], np.float32)).astype(np.float32)
elo, ehi = float(np.percentile(le.astype(np.float64), 5.0)), float(np.percentile(le.astype(np.float64), 99.0))


def geom(k, win=WIN):
    X0, Y0, X1, Y1 = win; SX, SY = (X1 - X0) / W, (Y1 - Y0) / H
    S_PX = PX * W / (X1 - X0)                 # screen px per ground square
    ui, vi, a, ww, E, vu, vv, shape = C8[k]
    fxf = (1 * N + ui) * PX + 32768 * PX / 65536.0
    fyf = (1 * N + (N - 1 - vi)) * PX + (65535 - 32768) * PX / 65536.0
    cx, cy = (fxf - X0) / SX, (fyf - Y0) / SY
    t = 0.5 if ehi <= elo else min(1.0, max(0.0, (le[k] - elo) / (ehi - elo)))
    r = min(24.0, S_PX * FACTOR * (0.5 + 0.5 * t))
    sp = math.hypot(vu, vv)
    h = (vu / sp, -vv / sp) if sp > 0 else None          # net: +u = right, +v = up (screen y down)
    L = max(2.0, r * 0.8 * sp / VMAX) if sp > 0 else 0.0
    return cx, cy, r, h, L, group(a), group(ww)


def inside(shape, dx, dy, r):
    up = -dy
    if shape == CIRCLE: return dx * dx + dy * dy <= r * r
    if shape == TRIANGLE: return (-0.5 * r <= up <= r) and abs(dx) <= (r - up) / math.sqrt(3.0)
    if shape == DIAMOND: return abs(dx) + abs(dy) <= r
    return max(abs(dx), abs(dy)) <= 0.8 * r


def seg_dist(px_, py_, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay; ll = vx * vx + vy * vy
    tt = 0.0 if ll == 0 else max(0.0, min(1.0, ((px_ - ax) * vx + (py_ - ay) * vy) / ll))
    return math.hypot(px_ - (ax + tt * vx), py_ - (ay + tt * vy))


def reference(k, ground, fill, win=WIN):
    """Expected RGB in creature k's box, drawn from the spec. Returns (box, expected, classes)."""
    cx, cy, r, h, L, shape, out = geom(k, win)
    ext = int(math.ceil(r + L + 3))
    bx0, bx1 = max(0, int(cx) - ext), min(W, int(cx) + ext + 1)
    by0, by1 = max(0, int(cy) - ext), min(H, int(cy) + ext + 1)
    exp = ground[by0:by1, bx0:bx1].copy(); cls = np.zeros(exp.shape[:2], np.int8)   # 0 ground
    dotc = [GREEN, BROWN, BLUE, GREY][out]
    for yy in range(by0, by1):
        for xx in range(bx0, bx1):
            dx, dy = xx + 0.5 - cx, yy + 0.5 - cy
            j, i = yy - by0, xx - bx0
            if h is not None and seg_dist(xx + 0.5, yy + 0.5, cx + h[0] * (r + 1), cy + h[1] * (r + 1),
                                          cx + h[0] * (r + 1 + L), cy + h[1] * (r + 1 + L)) <= 0.75:
                exp[j, i] = (255, 255, 255); cls[j, i] = 4                                # tick
            elif r >= 5 and dx * dx + dy * dy <= (0.3 * r) ** 2:
                exp[j, i] = dotc; cls[j, i] = 3                                           # centre dot
            elif inside(shape, dx, dy, r):
                exp[j, i] = fill; cls[j, i] = 2                                           # fill
            elif r >= 3 and inside(shape, dx, dy, r + 1):
                exp[j, i] = (0, 0, 0); cls[j, i] = 1                                      # outline
    return (bx0, by0, bx1, by1), exp, cls


def setup(win):
    """Ground (no dots), plain 1-px dots, and each creature's dot colour (= symbol fill) in window win."""
    ground = paint(window=win, dots=False)
    plain = paint(window=win, dots=True, shapes=False)
    fills = []
    for k in range(8):
        cx, cy = geom(k, win)[:2]
        fills.append(tuple(int(v) for v in plain[int(math.floor(cy)), int(math.floor(cx))]))
        assert fills[-1] != tuple(int(v) for v in ground[int(cy), int(cx)]), f"setup: creature {k} has no plain dot"
    return ground, plain, fills


ground, plain, fills = setup(WIN)

if stage == "--selftest":
    from PIL import Image
    img = ground.copy()
    for k in range(8):
        (a0, b0, a1, b1), exp, _ = reference(k, ground, fills[k]); img[b0:b1, a0:a1] = exp
    Image.fromarray(img.astype(np.uint8)).resize((W * 2, H * 2), Image.NEAREST).save("snaps/glyph_reference.png")
    for k in range(8):
        cx, cy, r, h, L, sh, out = geom(k)
        print(f"creature {k}: centre ({cx:.1f},{cy:.1f}) r={r:.2f} shape={sh} out={out} tick={'none' if h is None else f'L={L:.1f}'}")
    sys.exit(0)

stages = ["g1", "g2", "g3", "g4", "g5", "g6", "g7"] if stage == "gall" else [stage]
got = paint(dots=True, shapes=True)

if "g1" in stages:
    ground8, _, fills8 = setup(WIN8)
    got8 = paint(window=WIN8, dots=True, shapes=True)
    for name, win, gr, fl, gt in (("x16", WIN, ground, fills, got), ("x8", WIN8, ground8, fills8, got8)):
        for k in range(8):
            (a0, b0, a1, b1), exp, _ = reference(k, gr, fl[k], win)
            ok = (gt[b0:b1, a0:a1] == exp).all(-1).mean()
            assert ok >= 0.97, f"FAIL g1 {name} creature {k}: only {ok:.2%} of its box matches the reference picture (min 97%)"
        print(f"  g1 {name}: radii {[round(geom(k, win)[2], 2) for k in range(8)]}")
    print("G1 OK: all 8 symbols match the CPU reference picture at x16 and x8 (>= 97% of pixels each)")

if "g2" in stages:
    for k in range(8):
        cx, cy, r, h, L, shape, out = geom(k)
        assert shape == C8[k][7], f"FAIL g2 setup: creature {k} reference class {shape} != planned {C8[k][7]}"
        (a0, b0, a1, b1), _, _ = reference(k, ground, fills[k])
        fillmask = (got[b0:b1, a0:a1] == np.array(fills[k])).all(-1)
        scores = []
        for s in range(4):
            tm = np.array([[inside(s, xx + 0.5 - cx, yy + 0.5 - cy, r) and not (r >= 5 and (xx + 0.5 - cx) ** 2 +
                            (yy + 0.5 - cy) ** 2 <= (0.3 * r) ** 2) for xx in range(a0, a1)] for yy in range(b0, b1)])
            scores.append((fillmask & tm).sum() / max(1, (fillmask | tm).sum()))
        assert int(np.argmax(scores)) == shape, f"FAIL g2 creature {k}: drawn shape looks like {int(np.argmax(scores))}, expected {shape} (IoU {np.round(scores, 2)})"
    print("G2 OK: shape class right for all 8 (circle/triangle/diamond/square incl. 50/50 tie and 34/33/33 mix)")

if "g3" in stages:
    def area(k):
        (a0, b0, a1, b1), _, _ = reference(k, ground, fills[k])
        return int(((got[b0:b1, a0:a1] != ground[b0:b1, a0:a1]).any(-1)).sum())
    pairs = [(1, 7), (0, 5)]                  # same shape, different energy (low, high)
    for lo, hi in pairs:
        elo_k, ehi_k = (lo, hi) if C8[lo][4] < C8[hi][4] else (hi, lo)
        assert area(ehi_k) > area(elo_k), f"FAIL g3: creature {ehi_k} (E={C8[ehi_k][4]}) not bigger than {elo_k} (E={C8[elo_k][4]})"
    print("G3 OK: more energy -> bigger symbol")

if "g4" in stages:
    for k in range(8):
        cx, cy, r, h, L, shape, out = geom(k)
        (a0, b0, a1, b1), _, _ = reference(k, ground, fills[k])
        ys, xs = np.nonzero((got[b0:b1, a0:a1] == 255).all(-1))
        if h is None:
            assert len(xs) == 0, f"FAIL g4 creature {k}: standing still but has {len(xs)} white tick pixels"
            continue
        assert len(xs) >= 2, f"FAIL g4 creature {k}: moving but only {len(xs)} white tick pixels"
        side = ((xs + a0 + 0.5 - cx) * h[0] + (ys + b0 + 0.5 - cy) * h[1]) > 0
        assert side.all(), f"FAIL g4 creature {k}: {int((~side).sum())} tick pixels behind the creature"
    print("G4 OK: ticks point the way each creature moves; still creatures have none")

if "g5" in stages:
    a = paint(dots=True, shapes=False)
    for name, win in (("zoom 1 (3 px squares)", None), ("x3 (9 px squares)", (96, 96, 224, 192))):
        b = paint(dots=True, shapes=True, window=win)       # squares < 12 px -> plain dots
        c = paint(dots=True, shapes=False, window=win)
        assert (b == c).all(), f"FAIL g5: shapes=True at {name} differs from plain dots on {(b != c).any(-1).sum()} px"
    X4 = (96, 96, 192, 168)                                  # x4: exactly 12 px squares -> symbols start
    assert PX * W / (X4[2] - X4[0]) == MIN_S
    b = paint(dots=True, shapes=True, window=X4); c = paint(dots=True, shapes=False, window=X4)
    assert (b != c).any(-1).sum() > 8, f"FAIL g5: at x4 (12 px squares) shapes=True should draw symbols, got {(b != c).any(-1).sum()} changed px"
    for k in range(8):
        cx, cy = geom(k)[:2]
        ch = (a != ground).any(-1)
        assert ch.sum() == 8, f"FAIL g5: shapes=False in the zoom window should change exactly 8 pixels, got {ch.sum()}"
        assert ch[int(math.floor(cy)), int(math.floor(cx))], f"FAIL g5: plain dot of creature {k} not at its centre pixel"
    print("G5 OK: shapes off (or squares < 12 px: x1, x3) -> exactly the P5a 1-px dots; 12 px (x4) -> symbols")

if "g6" in stages:
    n6 = 0
    for k in range(8):
        cx, cy, r, h, L, shape, out = geom(k)
        if r < 5: continue
        n6 += 1
        c = tuple(int(v) for v in got[int(math.floor(cy)), int(math.floor(cx))])
        assert c == [GREEN, BROWN, BLUE, GREY][out], f"FAIL g6 creature {k}: centre colour {c}, expected {[GREEN, BROWN, BLUE, GREY][out]}"
    assert n6 >= 6, f"FAIL g6 setup: only {n6} creatures have r >= 5 (test would be empty)"
    print(f"G6 OK ({n6} of 8 have a centre dot): centre dots show what each creature gives off (green food / brown detritus / blue chemicals / grey mix)")

if "g7" in stages:
    import globe_geom as gg, snap_globe as sg
    d = gg.pos_to_dir(np.array([0]), np.array([parts[gc.ROW_PU, 0]]), np.array([parts[gc.ROW_PV, 0]]), N * 65536)[0]
    for view in ("map", "sphere"):
        if view == "map":
            Wv, Hv = 4 * N * PX, 2 * N * PX
            fx = (math.atan2(d[1], d[0]) + math.pi) / (2 * math.pi) * Wv; fy = (math.pi / 2 - math.asin(d[2])) / math.pi * Hv
            yaw, pitch = 100.0, -30.0
        else:
            Wv = Hv = 3 * N * PX
            # turn the camera to face creature 0: best yaw/pitch on a 15-degree grid
            best = max(((float(np.dot(d, sg.sphere_camera(w, float(yw), float(pt))[0])), yw, pt)
                        for yw in range(0, 360, 15) for pt in range(-75, 76, 15)))
            assert best[0] > 0.8, f"FAIL g7 setup: no camera faces creature 0 (best dot {best[0]:.2f})"
            yaw, pitch = float(best[1]), float(best[2])
            c, r_, u = sg.sphere_camera(w, yaw, pitch)
            R = Wv / 2 - 2; fx = Wv / 2 + float(np.dot(d, r_)) * R; fy = Wv / 2 - float(np.dot(d, u)) * R
        z = 16.0; cw, ch_ = Wv / z, Hv / z
        x0 = int(min(max(fx - cw / 2, 0), Wv - cw)); y0 = int(min(max(fy - ch_ / 2, 0), Hv - ch_))
        win = (x0, y0, int(x0 + cw), int(y0 + ch_))
        g0 = paint(view, win, dots=False, yaw=yaw, pitch=pitch)
        g1 = paint(view, win, dots=True, shapes=True, yaw=yaw, pitch=pitch)
        n = int((g0 != g1).any(-1).sum())
        assert n >= 30, f"FAIL g7 {view}: only {n} pixels changed around creature 0 (no symbol drawn?)"
        print(f"  g7 {view}: {n} symbol pixels drawn in a zoom x16 window")
    print("G7 OK: symbols drawn in map and sphere views too (zoom x16)")
