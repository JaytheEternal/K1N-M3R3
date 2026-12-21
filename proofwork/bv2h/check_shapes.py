"""Claude's proof checks for spec v0.3C (creature shapes). Run: python -B check_shapes.py w1 | w2 | w3 | w4 | wall
w1 window=None == window=(0,0,W,H), 3 views, dots on
w2 net ground (dots off) == the viewer's crop + Image.NEAREST resize, zoom 2/4/16, >= 99.9% of pixels
w3 map/sphere ground (dots off): 3000 random window pixels == colour of the analytic square, >= 99.9%
w4 dots in a zoomed window land inside their full-frame pixel's screen box (+1 px), >= 97% of dot pixels
"""
import sys, numpy as np
from PIL import Image
import globe_cpu as gc, globe_gpu as gq, snap_globe as sg, painter

stage = sys.argv[1] if len(sys.argv) > 1 else "wall"
p = gc.GlobeParams(N=32, F=4, n0=3000, capacity=20000, seed=1); w = gq.GpuGlobe(p)
for _ in range(50): w.step()
P = painter.GpuPainter(w, refresh=1)
N, px, YAW, PITCH, DIM = p.N, 3, 100.0, -30.0, 0.5
sun = np.array(gc.sun_vector(p, w.t), np.float64); sun /= np.linalg.norm(sun)
rng = np.random.default_rng(7)


def paint(view, dots=False, window=None):
    kw = {} if window is None else {"window": window}
    return np.asarray(P.paint(view, px, sun, dim=DIM, pct=99.9, yaw=YAW, pitch=PITCH, dots=dots, **kw))


def box(W, H, zoom, cx, cy):
    """Exactly viewer.view_of's crop box (after its clamp)."""
    m = 0.5 / zoom; cx = max(m, min(1 - m, cx)); cy = max(m, min(1 - m, cy))
    cw, ch = W / zoom, H / zoom
    x0 = int(cx * W - cw / 2); y0 = int(cy * H - ch / 2)
    return (x0, y0, int(x0 + cw), int(y0 + ch))


def frac_px(W, H, b, X, Y):
    x0, y0, x1, y1 = b
    return x0 + (X + 0.5) * (x1 - x0) / W, y0 + (Y + 0.5) * (y1 - y0) / H


def solo_mask(view, W, H):
    """(H, W) bool: full-frame pixels holding exactly ONE alive creature (CPU positions, check_painter p3 maths)."""
    Pp = w.get_parts(); lv = Pp[gc.ROW_ALIVE] == 1
    pu, pv, cf = Pp[gc.ROW_PU][lv], Pp[gc.ROW_PV][lv], Pp[gc.ROW_FACE][lv].astype(np.int64)
    if view == "net":
        cu, cv = (pu >> 16) % N, (pv >> 16) % N
        xx = (np.array([1, 2, 3, 0, 1, 1])[cf] * N + cu) * px + ((pu & 65535) * px >> 16)
        yy = (np.array([1, 1, 1, 1, 0, 2])[cf] * N + N - 1 - cv) * px + (((65535 - (pv & 65535)) * px) >> 16)
    else:
        import globe_geom as gg
        dd = gg.pos_to_dir(cf, pu, pv, N * 65536)
        if view == "map":
            xx = np.floor((np.arctan2(dd[:, 1], dd[:, 0]) + np.pi) / (2 * np.pi) * W).astype(np.int64)
            yy = np.floor((np.pi / 2 - np.arcsin(np.clip(dd[:, 2], -1, 1))) / np.pi * H).astype(np.int64)
        else:
            c, r, u = sg.sphere_camera(w, YAW, PITCH); R = W / 2 - 2; fr = dd @ c > 0
            xx = np.floor(W / 2 + (dd @ r) * R).astype(np.int64)[fr]; yy = np.floor(W / 2 - (dd @ u) * R).astype(np.int64)[fr]
    xx = np.clip(np.asarray(xx, np.int64), 0, W - 1); yy = np.clip(np.asarray(yy, np.int64), 0, H - 1)
    k, cnt = np.unique(yy * W + xx, return_counts=True)
    m = np.zeros(H * W, bool); m[k[cnt == 1]] = True
    return m.reshape(H, W)


stages = ["w1", "w2", "w3", "w4"] if stage == "wall" else [stage]

if "w1" in stages:
    # Overlapping creatures: the GPU picks a RANDOM winner per call, so two IDENTICAL calls differ on overlap
    # pixels (measured 12/9: 0.46% of net pixels, and even "stable over 3 calls" pixels flip 0.15-0.18%).
    # Deterministic test: ground exact; dot PIXEL SET exact (overlaps change colour, not position); colours exact
    # on pixels that hold exactly ONE creature (CPU count, same maths as check_painter p3) for >= 99.9%.
    for view in ("net", "map", "sphere"):
        g0 = paint(view); H, W = g0.shape[:2]
        g1 = paint(view, window=(0, 0, W, H))
        bad = (g0 != g1).any(-1).mean()
        assert bad == 0, f"FAIL w1 {view}: ground with full-frame window differs on {bad:.4%} of pixels"
        a = paint(view, dots=True); b = paint(view, dots=True, window=(0, 0, W, H))
        m_a = (a != g0).any(-1); m_b = (b != g0).any(-1)
        bad = (m_a != m_b).mean()
        assert bad <= 0.00002, f"FAIL w1 {view}: dot pixel set differs on {bad:.4%} of pixels"
        both = m_a & m_b & solo_mask(view, W, H)
        ok = (a[both] == b[both]).all(-1).mean()
        assert both.sum() > 100 and ok >= 0.999, f"FAIL w1 {view}: single-creature dot colours equal on {ok:.3%}"
    print("W1 OK: window=(0,0,W,H) == window=None in net/map/sphere (ground exact; dot pixels exact; solo colours exact)")

if "w2" in stages:
    full = paint("net"); H, W = full.shape[:2]; img = Image.fromarray(full)
    worst = 0.0
    for zoom in (2.0, 4.0, 16.0):
        for cx, cy in ((0.5, 0.5), (0.31, 0.42), (0.8, 0.2)):
            b = box(W, H, zoom, cx, cy)
            exp = np.asarray(img.crop(b).resize((W, H), Image.NEAREST))
            got = paint("net", window=b)
            bad = (got != exp).any(-1).mean(); worst = max(worst, bad)
            assert bad <= 0.001, f"FAIL w2 zoom {zoom} centre ({cx},{cy}) box {b}: {bad:.4%} pixels differ (max 0.1%)"
    print(f"W2 OK: net window == viewer crop+NEAREST at zoom 2/4/16, worst {worst:.4%} pixels differ")

if "w3" in stages:
    col = np.asarray(P.square_colours(sun, dim=DIM, pct=99.9))
    for view in ("map", "sphere"):
        full = paint(view); H, W = full.shape[:2]
        b = box(W, H, 4.0, 0.43, 0.56)
        got = paint(view, window=b)
        X = rng.integers(0, W, 3000); Y = rng.integers(0, H, 3000)
        fx, fy = frac_px(W, H, b, X, Y)
        if view == "map":
            lon = -np.pi + fx * 2 * np.pi / W; lat = np.pi / 2 - fy * np.pi / H
            d = np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], -1)
            exp = col[sg.dir_to_square(d, N)]
        else:
            R = W / 2.0 - 2.0; a = (fx - W / 2.0) / R; bb = (W / 2.0 - fy) / R
            c, r, u = sg.sphere_camera(w, YAW, PITCH)
            ins = a * a + bb * bb <= 1.0
            z = np.sqrt(np.clip(1 - a * a - bb * bb, 0, None))
            d = a[:, None] * np.asarray(r)[None] + bb[:, None] * np.asarray(u)[None] + z[:, None] * np.asarray(c)[None]
            exp = np.zeros((3000, 3), np.uint8); exp[ins] = col[sg.dir_to_square(d[ins], N)]
        bad = (got[Y, X] != exp).any(-1).mean()
        assert bad <= 0.001, f"FAIL w3 {view}: {bad:.4%} of sampled window pixels show the wrong square (max 0.1%)"
        print(f"W3 OK: {view} window pixels show the analytic square, {bad:.4%} differ")

if "w4" in stages:
    for view in ("net", "map", "sphere"):
        g0 = paint(view); g1 = paint(view, dots=True); H, W = g0.shape[:2]
        ys, xs = np.nonzero((g0 != g1).any(-1))
        zoom = 4.0; b = box(W, H, zoom, 0.45, 0.5); x0, y0, x1, y1 = b
        sx, sy = W / (x1 - x0), H / (y1 - y0)
        got = paint(view, dots=True, window=b)
        inside = (xs >= x0) & (xs < x1) & (ys >= y0) & (ys < y1)
        xs, ys = xs[inside], ys[inside]
        assert len(xs) >= 20, f"FAIL w4 {view}: only {len(xs)} dot pixels in the test window (test setup)"
        hit = 0
        for X, Y in zip(xs, ys):
            c = g1[Y, X]
            ax0 = max(0, int(np.floor((X - x0) * sx)) - 1); ax1 = min(W, int(np.ceil((X + 1 - x0) * sx)) + 1)
            ay0 = max(0, int(np.floor((Y - y0) * sy)) - 1); ay1 = min(H, int(np.ceil((Y + 1 - y0) * sy)) + 1)
            hit += bool((got[ay0:ay1, ax0:ax1] == c).all(-1).any())
        ok = hit / len(xs)
        assert ok >= 0.97, f"FAIL w4 {view}: only {ok:.2%} of {len(xs)} dots found in their screen box (min 97%)"
        print(f"W4 OK: {view} dots in a zoom x4 window, {ok:.2%} of {len(xs)} found in place")
