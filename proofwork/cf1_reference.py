"""Spec CF1 reference fingerprints (test_g_same_world + test_c3_old_modes).

Run with the gpu folder to measure as the working directory, e.g. a pre-CF1 copy:
    git archive 3fbeee7 gpu | tar -x -C <tmp>      (3fbeee7 = last commit before any CF1 edit)
    cd <tmp>/gpu && python -B <this file>
Prints one JSON object: sha256 of parts / field / family bytes after 300 steps (two worlds: no brains, and
brains with the food-slope sense) and of relative / absolute painter frames with dots. test_cf1.py holds the
pre-CF1 values and recomputes them with the CF1 code.
"""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.getcwd())
import numpy as np            # noqa: E402
import globe_cpu as gc        # noqa: E402
import globe_gpu as gq        # noqa: E402
import painter                # noqa: E402
import snap_globe as sg       # noqa: E402
import globe_colors as gcol   # noqa: E402

WORLDS = {
    "plain": dict(N=32, F=4, n0=3000, capacity=20000, seed=1, sun_total=6000.0),
    "brains": dict(N=32, F=4, n0=3000, capacity=20000, seed=2, sun_total=6000.0, brains=1, brain_H=16,
                   brain_senses=1),
}
FRAMES = (("net", "relative"), ("map", "absolute"), ("sphere", "relative"))


def sha(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def fingerprints(steps=300):
    out = {}
    for name, kw in WORLDS.items():
        w = gq.GpuGlobe(gc.GlobeParams(**kw))
        for _ in range(steps):
            w.step()
        out[name] = {"t": int(w.t), "parts": sha(w.get_parts()), "field": sha(w.get_field()),
                     "family": sha(w.family())}
        if name == "plain":
            # GPU dot frames are NOT bit-reproducible even with unchanged code (overlapping dots: the GPU picks the
            # winner in arbitrary order), so only deterministic pictures are fingerprinted: the GPU ground (no dots),
            # the CPU colour function and the CPU reference render (snap_globe) for the old hue modes.
            P = painter.GpuPainter(w)
            sun = np.array(gc.sun_vector(w.p, w.t), np.float64)
            sun /= np.linalg.norm(sun)
            parts = w.get_parts()
            for view, hue in FRAMES:
                img = np.asarray(P.paint(view, 3, sun, dim=0.5, pct=99.9, yaw=100.0, pitch=-30.0))
                out[name][f"ground_{view}"] = sha(img)
                ref = np.asarray(sg.render(w, view, 99.9, 3, hue, yaw=100.0, pitch=-30.0, dim=0.5))
                out[name][f"cpu_render_{view}_{hue}"] = sha(ref)
            for hue in ("relative", "absolute"):
                idx, rgb = gcol.creature_rgb(parts, w.p.F, mode=hue)
                out[name][f"creature_rgb_{hue}"] = sha(idx) + sha(rgb)
    return out


if __name__ == "__main__":
    print(json.dumps(fingerprints(), indent=1, sort_keys=True))
