"""Claude's proof checks for the GPU painter (spec v0.3B). Run: python -B check_painter.py p1"""
import sys, numpy as np, globe_cpu as gc, globe_gpu as gq, globe_colors as gcol
stage = sys.argv[1] if len(sys.argv) > 1 else "p1"
p = gc.GlobeParams(N=32, F=4, n0=3000, capacity=20000, seed=1); w = gq.GpuGlobe(p)
for _ in range(50): w.step()
import painter
P = painter.GpuPainter(w)
if stage == "p1":
    worst = 0
    for rnd in range(2):                      # two steps apart -> both field buffers A/B are exercised
        sun = np.array(gc.sun_vector(p, w.t), np.float64); sun /= np.linalg.norm(sun)
        ref = gcol.square_rgb(w.get_field(), w.geom, sun, 99.9).astype(np.int64)
        for dim in (1.0, 0.5):
            exp = ref if dim == 1.0 else (ref.astype(np.float32) * dim).astype(np.int64)
            got = np.asarray(P.square_colours(sun, dim=dim, pct=99.9)).astype(np.int64)
            assert got.shape == (p.S, 3), f"FAIL shape {got.shape}"
            d = np.abs(got - exp).max(); worst = max(worst, int(d))
            assert d <= 2, f"FAIL square colours differ by {d} (dim {dim}, field buffer {w.fld.cur})"
        w.step()
    print("P1 OK: GPU square colours match square_rgb, worst difference", worst)
if stage == "p2":
    import snap_globe as sg, time
    N, px = p.N, 3
    sun = np.array(gc.sun_vector(p, w.t), np.float64); sun /= np.linalg.norm(sun)
    col = gcol.square_rgb(w.get_field(), w.geom, sun, 99.9)
    col = (col.astype(np.float32) * 0.5).astype(np.uint8)                       # dim 0.5
    ref = {}
    canvas = np.zeros((3 * N * px, 4 * N * px, 3), np.uint8)                    # net, the FIXED layout
    for face, (cc, rr) in {3: (0, 1), 0: (1, 1), 1: (2, 1), 2: (3, 1), 4: (1, 0), 5: (1, 2)}.items():
        blk = col[face * N * N:(face + 1) * N * N].reshape(N, N, 3).transpose(1, 0, 2)[::-1]
        canvas[rr * N * px:(rr + 1) * N * px, cc * N * px:(cc + 1) * N * px] = np.repeat(np.repeat(blk, px, 0), px, 1)
    ref["net"] = canvas
    H, W = 2 * N * px, 4 * N * px
    lon = -np.pi + (np.arange(W) + 0.5)[None, :] * 2 * np.pi / W; lat = np.pi / 2 - (np.arange(H) + 0.5)[:, None] * np.pi / H
    d = np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.broadcast_to(np.sin(lat), (H, W))], -1)
    ref["map"] = col[sg.dir_to_square(d, N)]
    D = 3 * N * px; c, r, u = sg.sphere_camera(w, 100.0, -30.0); dirs = sg.sphere_dirs(D, c, r, u)
    sph = np.zeros((D, D, 3), np.uint8); ins = ~np.isnan(dirs[..., 0]); sph[ins] = col[sg.dir_to_square(dirs[ins], N)]
    ref["sphere"] = sph
    for view in ("net", "map", "sphere"):
        t0 = time.perf_counter()
        got = np.asarray(P.paint(view, px, sun, dim=0.5, pct=99.9, yaw=100.0, pitch=-30.0))
        ms = (time.perf_counter() - t0) * 1000
        assert got.shape == ref[view].shape, f"FAIL {view} shape {got.shape} vs {ref[view].shape}"
        bad = (got != ref[view]).any(-1).mean()
        limit = 0.0 if view == "net" else 0.005
        assert bad <= limit, f"FAIL {view}: {bad * 100:.3f}% pixels differ (limit {limit * 100}%)"
        print(f"  {view}: {bad * 100:.3f}% pixels differ, {ms:.1f} ms")
    if True:
        assert (got[~ins] == 0).all(), "FAIL sphere: space not black"
    print("P2 OK: GPU ground pictures match (net exact, map/sphere within 0.5%)")
if stage == "p3":
    import snap_globe as sg
    px = 3; sun = np.array(gc.sun_vector(p, w.t), np.float64); sun /= np.linalg.norm(sun)
    for view, hue in (("net", "relative"), ("map", "relative"), ("sphere", "relative"), ("map", "absolute"),
                      ("net", "family"), ("sphere", "family")):   # spec CF1 C3: family hue, GPU == CPU
        ref = np.asarray(sg.render(w, view, 99.9, px, hue, yaw=100.0, pitch=-30.0, dim=0.5)).astype(np.int64)
        ground = np.asarray(P.paint(view, px, sun, dim=0.5, pct=99.9, yaw=100.0, pitch=-30.0)).astype(np.int64)
        got = np.asarray(P.paint(view, px, sun, dim=0.5, pct=99.9, yaw=100.0, pitch=-30.0, dots=True, hue=hue)).astype(np.int64)
        assert got.shape == ref.shape, f"FAIL {view} shape"
        rd = (ref != ground).any(-1); gd = (got != ground).any(-1)
        n = int(rd.sum()); miss = int((rd ^ gd).sum())
        # colours compared only on pixels drawn by exactly ONE creature (overlaps: the winner is arbitrary on a GPU)
        Pp = w.get_parts(); lv = Pp[gc.ROW_ALIVE] == 1; N = p.N
        pu, pv, cf = Pp[gc.ROW_PU][lv], Pp[gc.ROW_PV][lv], Pp[gc.ROW_FACE][lv].astype(np.int64)
        H, W = ref.shape[:2]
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
                c, r, u = sg.sphere_camera(w, 100.0, -30.0); R = W / 2 - 2; fr = dd @ c > 0
                xx = np.floor(W / 2 + (dd @ r) * R).astype(np.int64)[fr]; yy = np.floor(W / 2 - (dd @ u) * R).astype(np.int64)[fr]
        xx = np.clip(xx, 0, W - 1); yy = np.clip(yy, 0, H - 1)
        k, cnt = np.unique(yy * W + xx, return_counts=True); solo = np.zeros(H * W, bool); solo[k[cnt == 1]] = True
        both = rd & gd & solo.reshape(H, W)
        close = (np.abs(got[both] - ref[both]).max(-1) <= 10).mean() if both.any() else 0.0
        print(f"  {view} {hue}: dot pixels {n}, position mismatch {miss / max(n, 1) * 100:.2f}%, colour within 10: {close * 100:.1f}%")
        assert n > 100 and miss / n <= 0.03, f"FAIL {view} {hue}: dot positions differ {miss}/{n}"
        assert close >= 0.99, f"FAIL {view} {hue}: single-creature dot colours differ ({close * 100:.1f}% within 10)"
    print("P3 OK: GPU creature dots match (positions within 3%; single-creature dot colours within 10 for 99%+)")
