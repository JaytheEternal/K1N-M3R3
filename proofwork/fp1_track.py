"""FP1 prototype measure v2: TRUE travel of individual creatures. A slot's track is valid only while it stays alive every
step and never moves more than JUMP degrees in one step (a death + birth into the same slot jumps, since a child appears
next to its own parent). Net displacement after DT steps vs path length (straight-ish vs wandering)."""
import os, sys, time, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gpu"))
import globe_cpu as gc, globe_gpu as gq, globe_geom as gg

def dirs(w):
    P = w.get_parts()
    d = gg.pos_to_dir(P[gc.ROW_FACE].astype(np.int64), P[gc.ROW_PU], P[gc.ROW_PV], w.p.N * 65536)
    return P[gc.ROW_ALIVE] == 1, d / np.linalg.norm(d, axis=1, keepdims=True)

def ang(a, b):
    return np.degrees(np.arccos(np.clip((a * b).sum(1), -1, 1)))

def run(label, DT=430, **kw):
    p = gc.GlobeParams(N=128, F=4, n0=300000, capacity=450000, seed=1, sun_total=6000.0, **kw)
    w = gq.GpuGlobe(p)
    for _ in range(430): w.step()
    JUMP = 1.0   # deg per step: a real move is ~0.18 (no brain) / ~0.26 (brains) median, p99.9 0.61 (no brain)
    a, d = dirs(w); start = d.copy(); prev = d; ok = a.copy(); path = np.zeros(len(a)); steps = []
    for k in range(DT):
        w.step(); a1, d1 = dirs(w); s = ang(prev, d1)
        both = ok & a1
        if k < 20: steps.append(s[both])
        ok &= a1 & (s <= JUMP); path += np.where(ok, s, 0); prev = d1
        if k in (99, 429):
            net = ang(start[ok], d1[ok])
            print(f"{label} dt {k + 1}: tracks {int(ok.sum()):7d}  net median {np.median(net):6.2f} deg (p90 {np.percentile(net, 90):6.2f})"
                  f"  path median {np.median(path[ok]):7.2f} deg  straightness {np.median(net / np.maximum(path[ok], 1e-9)):.2f}")
    st = np.concatenate(steps)
    print(f"  {label}: one-step move (alive both steps) median {np.median(st):.4f} deg, p99 {np.percentile(st, 99):.4f},"
          f" share cut as jumps {(st > JUMP).mean() * 100:.2f}%")

run("smell 0.5 nobrain", brains=0, taxis_gain=0.5)
run("brains S1 H64   ", brains=1, brain_H=64, brain_senses=1, brain_noise=0, brain_const=64, brain_round=1, taxis_gain=0.0)
