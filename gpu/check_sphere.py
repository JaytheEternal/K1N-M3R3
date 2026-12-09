"""Claude's proof checks for the sphere view (v0.3). Run: python -B check_sphere.py"""
import numpy as np, globe_cpu as gc, globe_geom as gg, snap_globe as sg
N = 32; S = 6 * N * N; rng = np.random.default_rng(0)
# 1 round trip: the centre direction of a square must look up that same square (guards map AND sphere)
s = rng.integers(0, S, 3000); f = s // (N * N); ui = (s // N) % N; vi = s % N
d = gg.pos_to_dir(f, ui * 65536 + 32768, vi * 65536 + 32768, N * 65536)
assert np.array_equal(sg.dir_to_square(d, N), s), "FAIL round trip"
p = gc.GlobeParams(N=N, F=4, n0=2000, capacity=20000, seed=1); w = gc.CpuGlobe(p)
for _ in range(3): w.step()
# 2 camera: orthonormal, right vector horizontal
c, r, u = sg.sphere_camera(w)
M = np.array([c, r, u]); assert np.allclose(M @ M.T, np.eye(3), atol=1e-9), "FAIL camera not orthonormal"
assert abs(r[2]) < 1e-9, "FAIL right vector not horizontal"
# 3 picture: square D x D, space outside the disk is black, the centre pixel looks along c
px = 4; D = 3 * N * px; a = np.asarray(sg.render(w, "sphere", 99.9, px, "relative"))
assert a.shape == (D, D, 3), f"FAIL size {a.shape}"
R = D / 2 - 2; yy, xx = np.mgrid[0:D, 0:D]; X = (xx + 0.5 - D / 2) / R; Y = (D / 2 - (yy + 0.5)) / R
assert (a[X ** 2 + Y ** 2 > 1.02] == 0).all(), "FAIL something drawn in space"
dirs = sg.sphere_dirs(D, c, r, u); k = D // 2
assert np.allclose(dirs[k, k], c, atol=3.0 / R), "FAIL centre pixel does not look along the camera"
assert np.isnan(dirs[0, 0]).all(), "FAIL corner should be outside the disk (nan)"
inside = ~np.isnan(dirs[..., 0]); assert np.allclose(np.linalg.norm(dirs[inside], axis=-1), 1, atol=1e-9), "FAIL dirs not unit"
# 4 rotation: any yaw/pitch gives an orthonormal camera with a horizontal right vector; yaw changes the picture
for yaw, pitch in ((137.0, -50.0), (-20.0, 85.0)):
    c2, r2, u2 = sg.sphere_camera(w, yaw, pitch)
    M = np.array([c2, r2, u2]); assert np.allclose(M @ M.T, np.eye(3), atol=1e-9) and abs(r2[2]) < 1e-9, "FAIL rotated camera"
b = np.asarray(sg.render(w, "sphere", 99.9, px, "relative", yaw=150.0, pitch=0.0))
assert not np.array_equal(a, b), "FAIL yaw has no effect"
assert np.array_equal(a, np.asarray(sg.render(w, "sphere", 99.9, px, "relative", yaw=sg.SPHERE_YAW, pitch=sg.SPHERE_PITCH))), "FAIL default yaw/pitch differ"
# 5 ground dim: every pixel is either unchanged (a creature dot) or the ground colour scaled down exactly
for view in ("net", "map", "sphere"):
    full = np.asarray(sg.render(w, view, 99.9, px, "relative")).astype(np.int64)
    half = np.asarray(sg.render(w, view, 99.9, px, "relative", dim=0.5)).astype(np.int64)
    assert ((half == full).all(-1) | (half == full // 2).all(-1)).all(), f"FAIL dim {view}"
    assert (half < full).any(), f"FAIL dim had no effect {view}"
print("SPHERE OK", D, "px, disk pixels", int(inside.sum()), "| ROTATE+DIM OK")
