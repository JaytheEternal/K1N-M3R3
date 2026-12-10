# savegame.py -- Kinmere save / load (spec v0.4 V4A). One .kin file = a compressed numpy archive holding
# the settings (as JSON text), the step number, the creatures table, the ground fields and the graph history.
# The sim has no hidden random state, so a loaded world continues EXACTLY as the original would have.

import dataclasses
import json

import numpy as np

import globe_cpu as gc

FORMAT = 1


def make(kind, p):
    """A fresh world of the given kind ('gpu' or 'cpu')."""
    if kind == "gpu":
        import globe_gpu
        return globe_gpu.GpuGlobe(p)
    return gc.CpuGlobe(p)


def save(world, path, history=()):
    """Write world (+ the viewer's graph history rows) to path."""
    p = world.p
    settings = {f.name: getattr(p, f.name) for f in dataclasses.fields(p) if f.init}
    hist = np.array([tuple(float(x) for x in row) for row in history],
                    dtype=np.float64).reshape(-1, 8)
    with open(path, "wb") as fh:
        np.savez_compressed(fh, format=np.array(FORMAT), settings=np.array(json.dumps(settings)),
                            t=np.array(world.t, dtype=np.int64), parts=world.get_parts(),
                            field=world.get_field(), history=hist)


def load(path, kind="gpu"):
    """Read path -> (world, history rows). A bad file raises ValueError with a plain message."""
    try:
        with np.load(path, allow_pickle=False) as z:
            fmt = int(z["format"])
            settings = json.loads(str(z["settings"]))
            t = int(z["t"])
            parts = z["parts"]
            field = z["field"]
            hist = z["history"]
    except Exception as e:
        raise ValueError(f"not a Kinmere save file ({type(e).__name__}: {e})")
    if fmt != FORMAT:
        raise ValueError(f"save file format {fmt}, this viewer reads format {FORMAT}")
    try:
        p = gc.GlobeParams(**settings)
    except Exception as e:
        raise ValueError(f"save file settings are invalid ({type(e).__name__}: {e})")
    if parts.shape != (p.NROWS, p.capacity) or field.shape != (p.F, p.S):
        raise ValueError("save file sizes do not match its settings")
    world = make(kind, p)
    world.reset()
    world.set_field(field.astype(np.uint32))
    world.set_parts(parts.astype(np.uint32))
    world.t = t
    return world, [tuple(row) for row in hist.tolist()]


def _selftest():
    import os
    import tempfile
    p = gc.GlobeParams(N=16, F=4, n0=2000, capacity=8000, seed=3, sun_total=6000.0)
    path = os.path.join(tempfile.gettempdir(), "kin_selftest.kin")
    for kind in ("cpu", "gpu"):
        a = make(kind, p)                 # the uninterrupted run: 60 steps
        for _ in range(60):
            a.step()
        b = make(kind, p)                 # the saved run: 30 steps, save
        for _ in range(30):
            b.step()
        save(b, path, [(1, 2, 3, 4, 5, 6, 7, 0.0)])
        for kind2 in ("cpu", "gpu"):      # load into both kinds, run the other 30 steps
            c, hist = load(path, kind2)
            for _ in range(30):
                c.step()
            if (c.t != a.t or len(hist) != 1
                    or not np.array_equal(c.get_parts(), a.get_parts())
                    or not np.array_equal(c.get_field(), a.get_field())):
                print(f"SAVEGAME FAIL exact continue {kind} -> {kind2}")
                return 1
    bad = path + ".bad"
    with open(bad, "wb") as fh:
        fh.write(b"not a save file")
    try:
        load(bad, "cpu")
        print("SAVEGAME FAIL a bad file was accepted")
        return 1
    except ValueError:
        pass
    print("SAVEGAME OK exact continue cpu/gpu, cross load gpu<->cpu, bad file refused")
    return 0


if __name__ == "__main__":
    raise SystemExit(_selftest())