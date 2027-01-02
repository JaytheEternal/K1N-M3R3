# savegame.py -- Kinmere save / load (spec v0.4 V4A). One .kin file = a compressed numpy archive holding
# the settings (as JSON text), the step number, the creatures table, the ground fields and the graph history.
# The sim has no hidden random state, so a loaded world continues EXACTLY as the original would have.

import json
import os

import numpy as np

import brain
import brain_v2
import globe_cpu as gc

FORMAT = 1            # worlds without brains (unchanged since v0.4)
FORMAT_BRAINS = 2     # worlds with brains: + the living creatures' brains and memories (spec v0.5 V5D1)
FORMAT_BRAINS_V2 = 3  # worlds with brain v2 (spec BV2 v2 (4)(a))
FOREST_KEYS = ("fcover", "fsoil", "fstore", "ftick")   # spec FE-a: forest state (forest worlds only)
TREE_KEYS = ("ttab", "tcatch", "tcover", "ttick")   # = tree_world.STATE: worlds with the new trees only (tree_rules 1)
TERRAIN_KEYS = ("tmap", "tlight", "tcarry", "tpool1", "tpool3")   # spec TR1: terrain state (terrain worlds only)


def _bv2_header():
    """Expected [I, HMAX, O, R, BW] header for format 3 brain v2 saves."""
    return np.array([brain_v2.I, brain_v2.HMAX, brain_v2.O, brain_v2.R, brain_v2.layout_v2()["BW"]], dtype=np.int32)


def make(kind, p):
    """A fresh world of the given kind ('gpu' or 'cpu')."""
    if kind == "gpu":
        import globe_gpu
        return globe_gpu.GpuGlobe(p)
    return gc.CpuGlobe(p)


def pack(world, history=()):
    """Everything a save file holds: dict name -> array."""
    if getattr(world.p, "chem_k", 0) or getattr(world.p, "chem_preset", 0) or getattr(world.p, "chem_scramble", 0) or getattr(world.p, "poison_f16", 0) or getattr(world.p, "tox_on", 0):   # spec CH1, CH1b, PZ, SA
        raise ValueError("saving a chemistry world is not supported yet (spec CH1)")
    p = world.p
    settings = gc.settings_of(p)
    hist = np.array([tuple(float(x) for x in row) for row in history],
                    dtype=np.float64).reshape(-1, 8)
    parts = world.get_parts()
    extra = dict()
    fmt = FORMAT
    if p.brains:
        slots = np.flatnonzero(parts[gc.ROW_ALIVE] == 1)
        W, HS = world.brains.get_rows(slots)
        assert int(np.abs(HS).max(initial=0)) <= 127, "a memory value does not fit one byte"
        if getattr(p, "brain_v2", 0):
            fmt = FORMAT_BRAINS_V2
            extra = dict(
                bslots=slots.astype(np.int32),
                bw2=np.ascontiguousarray(W, dtype=np.uint32),
                bmem=HS.astype(np.int8),
                bv2hdr=_bv2_header(),
            )
        else:
            fmt = FORMAT_BRAINS
            order, data = brain.pack_rows(W)
            del W
            extra = dict(bslots=slots[order].astype(np.int32), bpack=np.frombuffer(data, np.uint8),
                         bmem=HS[order].astype(np.int8))
    if hasattr(world, "family"):   # spec LS1 F2: family IDs of the living creatures, slots ascending
        extra["fam"] = world.family()[np.flatnonzero(parts[gc.ROW_ALIVE] == 1)].astype(np.uint32)
    if p.tree_rules:   # the new trees: every table of tree_world.STATE
        extra.update((k, np.asarray(v)) for k, v in world.tree_tables().items())
    elif getattr(p, "forests", 0):   # spec FE-a
        fcover, fsoil = world.forest.cover_soil()
        extra.update(fcover=fcover.astype(np.uint32), fsoil=fsoil.astype(np.uint32),
                     fstore=world.forest.get_store().astype(np.uint32),
                     ftick=np.array(world.forest.tick_no, dtype=np.int64))
    if getattr(world, "terrain", None) is not None:   # spec TR1: the packed map and the light and the pools
        extra.update(tmap=np.ascontiguousarray(world.terrain, dtype=np.uint32),
                     tlight=world.light_mult().astype(np.uint32),
                     tcarry=np.array(int(world.carry16), dtype=np.uint32),
                     tpool1=np.array(int(world.pool1), dtype=np.uint64),
                     tpool3=np.array(int(world.pool3), dtype=np.uint64))
    if getattr(world, "bgene_seed", None) is not None:   # spec GENES: ten body genes + labels of the living, slots ascending
        slots = np.flatnonzero(parts[gc.ROW_ALIVE] == 1)
        extra.update(bgen=world.bgenes()[slots].astype(np.uint32),
                     bline=world.line()[slots].astype(np.uint32),
                     bseed=np.array(world.bgene_seed, dtype=np.int64),
                     bdial=np.array([world.bgene_ms16, world.bgene_test16], dtype=np.uint32))
        if world.bond_on:   # spec BOND: six partner slots per living creature, and whether the valves are shut
            extra.update(bond=world.bonds()[slots].astype(np.uint32),
                         bshut=np.array(int(world.bond_shut), dtype=np.uint32))
    if getattr(world, "record", None) is not None:   # spec RECIPE: how it began and every switch since
        extra["record"] = np.array(json.dumps(world.record))
    if getattr(world, "compass", 0):   # spec GLOBE-DIRECTIONS: only while on
        extra["compass"] = np.array(1)
    if getattr(world, "spacing", 0):   # spec SPACING C5: bodies take room - the spacing and the touch of the living
        if not hasattr(world, "set_spacing"):
            raise ValueError("a world whose bodies take room cannot be saved: it has no set_spacing")
        slots = np.flatnonzero(parts[gc.ROW_ALIVE] == 1)
        extra.update(spacing=np.array([world.spacing, world.body_r16, world.touch_mode], dtype=np.int64),
                     touch=np.ascontiguousarray(world.touch()[slots], dtype=np.int32))
    return dict(format=np.array(fmt), settings=np.array(json.dumps(settings)), t=np.array(world.t, dtype=np.int64),
                parts=parts, field=world.get_field(), history=hist, **extra)


def save(world, path, history=()):
    """Write world (+ the viewer's graph history rows) to path.

    The file is written beside its real name, as path + ".part", flushed and
    fsynced, and only then put in place with os.replace, so a program killed
    or a disk filled halfway leaves any older save at path byte for byte as
    it was. A .part left behind by a killed program is written over by the
    next save of that name; one this save did not make is never deleted."""
    data = pack(world, history)
    path = os.fspath(path)
    part = path + ".part"
    made = False
    try:
        with open(part, "wb") as fh:
            made = True
            np.savez_compressed(fh, **data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(part, path)
    except BaseException:
        if made:
            try:
                os.remove(part)
            except OSError:
                pass   # the first error is the one that comes out, never this one
        raise


def differences(a, b):
    """Names of what differs between two packed worlds; the graph history and the record are not part of the world."""
    names = (set(a) | set(b)) - {"history", "record"}
    return sorted(k for k in names if k not in a or k not in b or not np.array_equal(a[k], b[k]))


def peek(path):
    """Read only the format, the settings, the step and the list of names in the file, never the big tables.
    -> dict(p=settings, t=step, genes, bonds, terrain). A file that is not a save raises ValueError."""
    try:
        with np.load(path, allow_pickle=False) as z:
            names = list(z.files)
            fmt, settings, t = int(z["format"]), json.loads(str(z["settings"])), int(z["t"])
    except Exception as e:
        raise ValueError(f"not a Kinmere save file ({type(e).__name__}: {e})")
    if fmt not in (FORMAT, FORMAT_BRAINS, FORMAT_BRAINS_V2):
        raise ValueError(f"not a Kinmere save file (format {fmt}, this viewer reads formats "
                         f"{FORMAT}, {FORMAT_BRAINS}, and {FORMAT_BRAINS_V2})")
    try:
        p = gc.GlobeParams(**settings)
    except Exception as e:
        raise ValueError(f"not a Kinmere save file (settings: {type(e).__name__}: {e})")
    return dict(p=p, t=t, genes=("bgen" in names), bonds=("bond" in names), terrain=("tmap" in names))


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
            trees = dict((k, z[k]) for k in TREE_KEYS if k in z.files)   # absent = today's trees
            tkeys = dict((k, z[k]) for k in TERRAIN_KEYS if k in z.files)   # spec TR1: absent = no terrain
            gkeys = dict((k, z[k]) for k in ("bgen", "bline", "bseed", "bdial") if k in z.files)   # spec GENES
            record = json.loads(str(z["record"])) if "record" in z.files else None   # spec RECIPE: absent in older saves
            okeys = dict((k, z[k]) for k in ("bond", "bshut") if k in z.files)   # spec BOND: absent = bonds off
            skeys = dict((k, z[k]) for k in ("spacing", "touch") if k in z.files)   # spec SPACING C5: absent = off
            compass_key = z["compass"] if "compass" in z.files else None   # spec GLOBE-DIRECTIONS: absent = off
            if fmt == FORMAT_BRAINS:
                bslots, bpack, bmem = z["bslots"], z["bpack"], z["bmem"]
            elif fmt == FORMAT_BRAINS_V2:
                bslots, bw2, bmem, bv2hdr = z["bslots"], z["bw2"], z["bmem"], z["bv2hdr"]
    except Exception as e:
        raise ValueError(f"not a Kinmere save file ({type(e).__name__}: {e})")
    if fmt not in (FORMAT, FORMAT_BRAINS, FORMAT_BRAINS_V2):
        raise ValueError(
            f"save file format {fmt}, this viewer reads formats {FORMAT}, {FORMAT_BRAINS}, and {FORMAT_BRAINS_V2}"
        )
    try:
        p = gc.GlobeParams(**settings)
    except Exception as e:
        raise ValueError(f"save file settings are invalid ({type(e).__name__}: {e})")
    if record is not None:
        import recipe
        recipe.check(record)
    if parts.shape != (p.NROWS, p.capacity) or field.shape != (p.F, p.S):
        raise ValueError("save file sizes do not match its settings")
    if trees and not p.tree_rules:
        raise ValueError("save file holds new trees but its settings have them switched off")
    if p.tree_rules:
        import tree_world
        try:
            tree_world.check(trees, p.S)
            if int(trees["ttick"]) != (t + tree_world.tr.TICK - 1) // tree_world.tr.TICK:   # a tick at step 0, 43, 86, ...
                raise ValueError("the trees' clock does not fit the step")
        except ValueError as e:
            raise ValueError(f"save file: {e}")
        if fst:
            raise ValueError("save file holds two kinds of trees")
    elif getattr(p, "forests", 0):   # spec FE-a
        if len(fst) != len(FOREST_KEYS):
            raise ValueError("save file has forests switched on but holds no forest state")
        if any(fst[k].shape != (p.S,) for k in FOREST_KEYS[:3]) or fst["ftick"].shape != ():
            raise ValueError("save file forest state does not match its settings")
    elif fst:
        raise ValueError("save file holds forest state but its settings have forests switched off")
    if tkeys:   # spec TR1
        if kind == "cpu":
            raise ValueError("spec TR1: terrain worlds load on the GPU only")
        if len(tkeys) != len(TERRAIN_KEYS):
            raise ValueError("save file terrain state is incomplete")
        if tkeys["tmap"].shape != (p.S,) or tkeys["tlight"].shape != (p.S,) \
                or tkeys["tcarry"].shape != () or tkeys["tpool1"].shape != () or tkeys["tpool3"].shape != ():
            raise ValueError("save file terrain state does not match its settings")
    if gkeys:   # spec GENES: body genes and the second ancestor label load on the GPU only
        if kind == "cpu":
            raise ValueError("spec GENES: gene worlds load on the GPU only")
        import globe_gpu
        n_alive = int((parts[gc.ROW_ALIVE] == 1).sum())
        if len(gkeys) != 4:
            raise ValueError("save file gene state is incomplete")
        if (gkeys["bgen"].shape != (n_alive, globe_gpu.BGENES) or gkeys["bline"].shape != (n_alive,)
                or gkeys["bseed"].shape != () or gkeys["bdial"].shape != (2,)):
            raise ValueError("save file gene state does not match its settings")
        if int(gkeys["bgen"].max(initial=0)) > 65536 or int(gkeys["bdial"][0]) > 65536 \
                or int(gkeys["bdial"][1]) > 65536:
            raise ValueError("save file gene values must be 0..65536")
    if okeys:   # spec BOND (set_bonds checks the table itself)
        if len(okeys) != 2 or not gkeys:
            raise ValueError("save file bond state is incomplete")
        if okeys["bond"].shape != (n_alive, 6) or okeys["bshut"].shape != () or int(okeys["bshut"]) > 1:
            raise ValueError("save file bond state does not match its settings")
    if skeys:   # spec SPACING C5: a spacing save must be whole and fit before the world is made
        if kind == "cpu":
            raise ValueError("spec SPACING C5: worlds whose bodies take room load on the GPU only")
        if len(skeys) != 2:
            raise ValueError("save file spacing state is incomplete")
        sp, touch = skeys["spacing"], skeys["touch"]
        if sp.shape != (3,):
            raise ValueError("save file spacing state does not match its settings")
        if not (1 <= int(sp[0]) <= 16) or not (0 <= int(sp[1]) <= 10923) or not (0 <= int(sp[2]) <= 2):
            raise ValueError("save file spacing must be spacing 1..16, room 0..10923, mode 0..2")
        if touch.shape != (int((parts[gc.ROW_ALIVE] == 1).sum()), 3):
            raise ValueError("save file touch table does not match its living creatures")
    if compass_key is not None:
        if kind == "cpu":
            raise ValueError("spec GLOBE-DIRECTIONS: compass worlds load on the GPU only")
        if compass_key.shape != () or compass_key.dtype.kind not in "iu" or int(compass_key) != 1:
            raise ValueError("save file compass must be the single number 1, or absent for off")
    if p.brains and fmt == FORMAT:
        raise ValueError("this save has brains switched on but holds no brains (made before v0.5 V5D)")
    if fmt == FORMAT_BRAINS:
        if not p.brains:
            raise ValueError("save file holds brains but its settings have brains switched off")
        if getattr(p, "brain_v2", 0):
            raise ValueError("save file has brain_v2 switched on but holds format 2 v1 brains")
        alive = np.flatnonzero(parts[gc.ROW_ALIVE] == 1)
        if (bslots.ndim != 1 or bmem.shape != (bslots.size, p.brain_H)
                or not np.array_equal(np.sort(bslots.astype(np.int64)), alive)):
            raise ValueError("save file brains do not match its living creatures")
        W = brain.unpack_rows(bpack, bslots.size, brain.layout(p.brain_H)["BW"])
    elif fmt == FORMAT_BRAINS_V2:
        if not (p.brains and getattr(p, "brain_v2", 0)):
            raise ValueError("save file holds brain v2 rows but its settings have brains or brain_v2 switched off")
        want_hdr = _bv2_header()
        if bv2hdr.shape != (5,) or not np.array_equal(bv2hdr.astype(np.int64), want_hdr.astype(np.int64)):
            raise ValueError(
                f"save file brain v2 header {bv2hdr.tolist()} does not match running {want_hdr.tolist()}"
            )
        alive = np.flatnonzero(parts[gc.ROW_ALIVE] == 1)
        BW = int(want_hdr[4])
        HMAX = int(want_hdr[1])
        if (bslots.ndim != 1 or bslots.size != alive.size
                or not np.array_equal(np.sort(bslots.astype(np.int64)), alive)
                or bw2.shape != (bslots.size, BW) or bmem.shape != (bslots.size, HMAX)):
            raise ValueError("save file brain v2 rows do not match its living creatures")
    if kind == "cpu" and getattr(p, "brain_v2", 0):
        raise ValueError("brain v2 worlds load on the GPU only")
    world = make(kind, p)
    world.reset()
    if tkeys:   # spec TR1: before set_field / set_parts (they recompute the total, which includes the pools)
        import terrain
        split, sink, kind_a = terrain.unpack(tkeys["tmap"])
        world.set_terrain(dict(light=tkeys["tlight"], split=split, sink=sink, kind=kind_a),
                          int(tkeys["tcarry"]))
        world.pool1 = int(tkeys["tpool1"])
        world.pool3 = int(tkeys["tpool3"])
    if trees:
        world.set_tree_tables(trees)
    if fst:   # spec FE-a: before set_field / set_parts (they recompute the energy total, which includes the store)
        world.set_forest_state(fst["fcover"], fst["fsoil"], fst["fstore"], int(fst["ftick"]))
    world.set_field(field.astype(np.uint32))
    world.set_parts(parts.astype(np.uint32))
    world.t = t
    if fmt == FORMAT_BRAINS:
        world.brains.load_rows(bslots, W, bmem.astype(np.int32))
    elif fmt == FORMAT_BRAINS_V2:
        world.brains.load_rows(bslots, bw2.astype(np.uint32, copy=False), bmem.astype(np.int32))
        del bw2   # 4 GB in a world of a million creatures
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
    if gkeys:   # spec GENES: full arrays, 0 in the dead slots, the living rows filled in; then the world takes them on
        import globe_gpu
        alive = np.flatnonzero(parts[gc.ROW_ALIVE] == 1)
        genes = np.zeros((p.capacity, globe_gpu.BGENES), dtype=np.uint32)
        line = np.zeros(p.capacity, dtype=np.uint32)
        genes[alive] = gkeys["bgen"].astype(np.uint32)
        line[alive] = gkeys["bline"].astype(np.uint32)
        world.set_bgenes(int(gkeys["bseed"]), genes, line, int(gkeys["bdial"][0]), int(gkeys["bdial"][1]))
        if okeys:   # spec BOND: dead slots have six empty places
            table = np.full((p.capacity, 6), 0xFFFFFFFF, dtype=np.uint32)
            table[alive] = okeys["bond"].astype(np.uint32)
            world.set_bonds(shut=bool(int(okeys["bshut"])), table=table)
    if skeys:   # spec SPACING C5: set_parts cleared the touch and set_touch uses world.t, so the world takes it last
        alive = np.flatnonzero(parts[gc.ROW_ALIVE] == 1)
        table = np.zeros((p.capacity, 3), dtype=np.int32)
        table[alive] = skeys["touch"].astype(np.int32)
        world.set_spacing(int(skeys["spacing"][0]), int(skeys["spacing"][1]), int(skeys["spacing"][2]))
        world.set_touch(table)
    if compass_key is not None:   # spec GLOBE-DIRECTIONS: on after everything else is back
        world.set_compass(True)
    world.record = record
    return world, [tuple(row) for row in hist.tolist()]


def _selftest():
    import os
    import tempfile
    import kin_tmp; kin_tmp.use()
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
    print("SAVEGAME PASS exact continue cpu/gpu and cross load gpu<->cpu")
    bad = path + ".bad"
    with open(bad, "wb") as fh:
        fh.write(b"not a save file")
    try:
        load(bad, "cpu")
        print("SAVEGAME FAIL a bad file was accepted")
        return 1
    except ValueError:
        pass
    print("SAVEGAME PASS bad file refused")

    path2 = os.path.join(tempfile.gettempdir(), "kin_selftest_v2.kin")
    for scramble in (0, 1):
        p2 = gc.GlobeParams(
            N=16, F=4, n0=2000, capacity=8000, seed=3, sun_total=6000.0,
            brains=1, brain_v2=1, brain_h0=16, brain_grow16=6554, brain_bc16=4096,
            brain_scramble=scramble,
        )
        orig = make("gpu", p2)
        for _ in range(60):
            orig.step()
        save(orig, path2, [(1, 2, 3, 4, 5, 6, 7, float(scramble))])
        for _ in range(40):
            orig.step()
        copy, hist2 = load(path2, "gpu")
        loaded_alive = np.flatnonzero(copy.get_parts()[gc.ROW_ALIVE] == 1)
        sizes = copy.brains.get_sizes(loaded_alive)
        if sizes.size == 0 or np.all(sizes == 16):
            print(f"SAVEGAME FAIL brain v2 (scramble={scramble}) widths stayed all 16")
            return 1
        for _ in range(40):
            copy.step()
        parts_o = orig.get_parts()
        parts_c = copy.get_parts()
        alive_end = np.flatnonzero(parts_o[gc.ROW_ALIVE] == 1)
        wo, hso = orig.brains.get_rows(alive_end)
        wc, hsc = copy.brains.get_rows(alive_end)
        if (copy.t != orig.t or len(hist2) != 1
                or not np.array_equal(parts_c, parts_o)
                or not np.array_equal(copy.get_field(), orig.get_field())
                or not np.array_equal(wc, wo) or not np.array_equal(hsc, hso)):
            print(f"SAVEGAME FAIL brain v2 exact continue (scramble={scramble})")
            return 1
        print(f"SAVEGAME PASS brain v2 round trip (scramble={scramble}, widths={sorted(set(sizes.tolist()))})")

    bad_hdr = os.path.join(tempfile.gettempdir(), "kin_selftest_v2_badhdr.kin")
    with np.load(path2, allow_pickle=False) as z:
        payload = {k: z[k] for k in z.files}
    payload["bv2hdr"] = payload["bv2hdr"] + 1
    with open(bad_hdr, "wb") as fh:
        np.savez_compressed(fh, **payload)
    try:
        load(bad_hdr, "gpu")
        print("SAVEGAME FAIL wrong bv2hdr was accepted")
        return 1
    except ValueError:
        pass
    print("SAVEGAME PASS wrong bv2hdr refused")

    try:
        load(path2, "cpu")
        print("SAVEGAME FAIL cpu load of brain v2 world was accepted")
        return 1
    except ValueError as e:
        if "brain v2 worlds load on the GPU only" not in str(e):
            print(f"SAVEGAME FAIL cpu load wrong message: {e}")
            return 1
    print("SAVEGAME PASS cpu load of brain v2 refused")

    print("SAVEGAME OK exact continue cpu/gpu, cross load gpu<->cpu, bad file refused, brain v2")
    return 0


if __name__ == "__main__":
    raise SystemExit(_selftest())