# savegame.py -- Kinmere save / load (spec v0.4 V4A). One .kin file = a compressed numpy archive holding
# the settings (as JSON text), the step number, the creatures table, the ground fields and the graph history.
# The sim has no hidden random state, so a loaded world continues EXACTLY as the original would have.

import dataclasses
import json

import numpy as np

import brain
import globe_cpu as gc

FORMAT = 1            # worlds without brains (unchanged since v0.4)
FORMAT_BRAINS = 2     # worlds with brains: + the living creatures' brains and memories (spec v0.5 V5D1)
FOREST_KEYS = ("fcover", "fsoil", "fstore", "ftick")   # spec FE-a: forest state (forest worlds only)


def make(kind, p):
    """A fresh world of the given kind ('gpu' or 'cpu')."""
    if kind == "gpu":
        import globe_gpu
        return globe_gpu.GpuGlobe(p)
    return gc.CpuGlobe(p)


def save(world, path, history=()):
    """Write world (+ the viewer's graph history rows) to path."""
    if getattr(world.p, "chem_k", 0) or getattr(world.p, "chem_preset", 0) or getattr(world.p, "chem_scramble", 0) or getattr(world.p, "poison_f16", 0) or getattr(world.p, "tox_on", 0):   # spec CH1, CH1b, PZ, SA
        raise ValueError("saving a chemistry world is not supported yet (spec CH1)")
    p = world.p
    settings = {f.name: getattr(p, f.name) for f in dataclasses.fields(p) if f.init}
    hist = np.array([tuple(float(x) for x in row) for row in history],
                    dtype=np.float64).reshape(-1, 8)
    parts = world.get_parts()
    extra = dict()
    fmt = FORMAT
    if p.brains:
        fmt = FORMAT_BRAINS
        slots = np.flatnonzero(parts[gc.ROW_ALIVE] == 1)
        W, HS = world.brains.get_rows(slots)
        assert int(np.abs(HS).max(initial=0)) <= 127, "a memory value does not fit one byte"
        order, data = brain.pack_rows(W)
        del W
        extra = dict(bslots=slots[order].astype(np.int32), bpack=np.frombuffer(data, np.uint8),
                     bmem=HS[order].astype(np.int8))
    if hasattr(world, "family"):   # spec LS1 F2: family IDs of the living creatures, slots ascending
        extra["fam"] = world.family()[np.flatnonzero(parts[gc.ROW_ALIVE] == 1)].astype(np.uint32)
    if getattr(p, "forests", 0):   # spec FE-a
        fcover, fsoil = world.forest.cover_soil()
        extra.update(fcover=fcover.astype(np.uint32), fsoil=fsoil.astype(np.uint32),
                     fstore=world.forest.get_store().astype(np.uint32),
                     ftick=np.array(world.forest.tick_no, dtype=np.int64))
    with open(path, "wb") as fh:
        np.savez_compressed(fh, format=np.array(fmt), settings=np.array(json.dumps(settings)),
                            t=np.array(world.t, dtype=np.int64), parts=parts,
                            field=world.get_field(), history=hist, **extra)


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
            fam = z["fam"] if "fam" in z.files else None   # spec LS1 F2: absent in saves made before LS1
            fst = dict((k, z[k]) for k in FOREST_KEYS if k in z.files)   # spec FE-a
            if fmt == FORMAT_BRAINS:
                bslots, bpack, bmem = z["bslots"], z["bpack"], z["bmem"]
    except Exception as e:
        raise ValueError(f"not a Kinmere save file ({type(e).__name__}: {e})")
    if fmt not in (FORMAT, FORMAT_BRAINS):
        raise ValueError(f"save file format {fmt}, this viewer reads formats {FORMAT} and {FORMAT_BRAINS}")
    try:
        p = gc.GlobeParams(**settings)
    except Exception as e:
        raise ValueError(f"save file settings are invalid ({type(e).__name__}: {e})")
    if parts.shape != (p.NROWS, p.capacity) or field.shape != (p.F, p.S):
        raise ValueError("save file sizes do not match its settings")
    if getattr(p, "forests", 0):   # spec FE-a
        if len(fst) != len(FOREST_KEYS):
            raise ValueError("save file has forests switched on but holds no forest state")
        if any(fst[k].shape != (p.S,) for k in FOREST_KEYS[:3]) or fst["ftick"].shape != ():
            raise ValueError("save file forest state does not match its settings")
    elif fst:
        raise ValueError("save file holds forest state but its settings have forests switched off")
    if p.brains and fmt != FORMAT_BRAINS:
        raise ValueError("this save has brains switched on but holds no brains (made before v0.5 V5D)")
    if fmt == FORMAT_BRAINS:
        if not p.brains:
            raise ValueError("save file holds brains but its settings have brains switched off")
        alive = np.flatnonzero(parts[gc.ROW_ALIVE] == 1)
        if (bslots.ndim != 1 or bmem.shape != (bslots.size, p.brain_H)
                or not np.array_equal(np.sort(bslots.astype(np.int64)), alive)):
            raise ValueError("save file brains do not match its living creatures")
        W = brain.unpack_rows(bpack, bslots.size, brain.layout(p.brain_H)["BW"])
    world = make(kind, p)
    world.reset()
    if fst:   # spec FE-a: before set_field / set_parts (they recompute the energy total, which includes the store)
        world.set_forest_state(fst["fcover"], fst["fsoil"], fst["fstore"], int(fst["ftick"]))
    world.set_field(field.astype(np.uint32))
    world.set_parts(parts.astype(np.uint32))
    world.t = t
    if fmt == FORMAT_BRAINS:
        world.brains.load_rows(bslots, W, bmem.astype(np.int32))
    if hasattr(world, "family"):   # spec LS1 F2 (CPU worlds have no family IDs: the key is ignored)
        import globe_gpu
        alive = np.flatnonzero(parts[gc.ROW_ALIVE] == 1)
        arr = np.full(p.capacity, globe_gpu.NO_FAMILY, dtype=np.uint32)
        if fam is not None:
            if fam.ndim != 1 or fam.size != alive.size:
                raise ValueError("save file family IDs do not match its living creatures")
            arr[alive] = fam.astype(np.uint32)
        else:   # old save: each living creature starts its own family at the load
            arr[alive] = alive.astype(np.uint32)
        world.set_family(arr)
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