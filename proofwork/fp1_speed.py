"""FP1 prototype measure: how far do creatures travel? Great-circle displacement of slots alive (same family) at t0
and t0+dt, in degrees, for the Owner world (N128, room 450k, sun 6000), full start. Read-only measure (no sim change)."""
import os, sys, time, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gpu"))
import globe_cpu as gc, globe_gpu as gq, globe_geom as gg

def dirs(w):
    P = w.get_parts(); a = P[gc.ROW_ALIVE] == 1
    d = gg.pos_to_dir(P[gc.ROW_FACE].astype(np.int64), P[gc.ROW_PU], P[gc.ROW_PV], w.p.N * 65536)
    return a, d / np.linalg.norm(d, axis=1, keepdims=True), w.family()

def run(label, **kw):
    p = gc.GlobeParams(N=128, F=4, n0=300000, capacity=450000, seed=1, sun_total=6000.0, **kw)
    w = gq.GpuGlobe(p); t0 = time.time()
    for _ in range(430): w.step()                      # settle 0.1 day
    a0, d0, f0 = dirs(w); out = []
    for dt in (100, 430, 1290):
        while w.t < 430 + dt: w.step()
        a1, d1, f1 = dirs(w)
        keep = a0 & a1 & (f0 == f1)
        ang = np.degrees(np.arccos(np.clip((d0[keep] * d1[keep]).sum(1), -1, 1)))
        out.append((dt, int(keep.sum()), np.median(ang), np.percentile(ang, 90)))
    print(f"{label}: ({time.time() - t0:.0f} s)")
    for dt, n, med, p90 in out:
        print(f"  dt {dt:5d} steps ({dt / 4300:.2f} day): n {n:7d}  median {med:6.2f} deg  p90 {p90:6.2f} deg"
              f"  -> median {med / dt * 4300:6.1f} deg/day")

run("smell 0.5, no brains", brains=0, taxis_gain=0.5)
run("smell 0, no brains", brains=0, taxis_gain=0.0)
run("brains S1 H64", brains=1, brain_H=64, brain_senses=1, brain_noise=0, brain_const=64, brain_round=1, taxis_gain=0.0)
