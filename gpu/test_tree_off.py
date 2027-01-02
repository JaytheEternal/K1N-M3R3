# test_tree_off.py -- with tree_rules 0 every world is the world of before the new trees, byte for byte (spec TREES, step 5).
#   python -B test_tree_off.py            compares with tree_off_fingerprints.json; prints TREES OFF OK (names of worlds: only those)
#   python -B test_tree_off.py --store F  writes the fingerprints of the code as it is now into F (done once, from unchanged main)
# The fingerprints cover every table and the settings text of the save, every number of every step's report, the record and the
# memory count. They hold on every card, because all of it is whole numbers. Pictures and the bytes of a packed file depend on
# the card or on the zip library, so they are only compared on the card and the library they were stored with.
import hashlib
import json
import os
import sys
import zlib

import kin_tmp; kin_tmp.use()
import tempfile
import numpy as np
import bp_detect as bd
import full_world
import globe_cpu as gc
import globe_gpu
import look
import memory_need
import recipe
import savegame
import tr1_world

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(HERE, "tree_off_fingerprints.json")
LOOKS = (1, 44, 130, 260)            # steps after which the whole state is taken: right after a forest tick, and between two
SMALL = dict(N=16, F=4, n0=200, capacity=800, seed=3)
WOOD = dict(forests=1, forest_share=0.5, forest_spinup=1.0)


def small(**kw):
    return globe_gpu.GpuGlobe(gc.GlobeParams(**dict(SMALL, **kw)))


WORLDS = dict(
    plain=lambda: small(),
    forest=lambda: small(**WOOD),
    forest_full_stores=lambda: small(**dict(WOOD, forest_store_max=300000, forest_spinup=20.0)),
    forest_two_foods=lambda: small(**dict(WOOD, sun_split16=32768, bp_on=1)),
    forest_clouds=lambda: small(**dict(WOOD, clouds=1, cloud_seed=5, cloud_strength16=90000)),
    forest_two_layers=lambda: small(**dict(WOOD, F=2)),
    forest_tox=lambda: small(**dict(WOOD, tox_on=1, tox_hz16=2048, tox_mk16=65536, tox_tc16=16384)),
    study=lambda: full_world.world(),
    study_no_map=lambda: full_world.world(land=False),
    start_plain=lambda: recipe.new("plain", gc.GlobeParams(N=32, F=4, n0=3000, capacity=6000, seed=2, sun_total=300.0)),
    start_lowlands=lambda: recipe.new("lowlands", recipe.lowlands_params(N=32, seed=2)),
)


def md5(a):
    return hashlib.md5(np.ascontiguousarray(a).tobytes() if isinstance(a, np.ndarray) else a).hexdigest()


def tables(w):
    """name -> md5 of everything a save holds; a chemistry world, which can't be saved, gives its tables one by one"""
    if w.chem_on:
        cover, soil = w.forest.cover_soil()
        return dict(parts=md5(w.get_parts()), field=md5(w.get_field()), genome=md5(w.genome()), cover=md5(cover), soil=md5(soil),
                    store=md5(w.forest.get_store()), tick=w.forest.tick_no)
    return dict((k, str(v) if v.dtype.kind == "U" else md5(v)) for k, v in savegame.pack(w).items())


def file_md5(w):
    path = os.path.join(tempfile.gettempdir(), "off.kin")
    savegame.save(w, path)
    with open(path, "rb") as f:
        return md5(f.read())


def one(name):
    w = WORLDS[name]()
    out = dict(start=tables(w), reports="", looks={}, memory=memory_need.world_bytes(w.p), here={})
    sums = hashlib.md5()
    for t in range(1, LOOKS[-1] + 1):
        r = w.step()
        assert r["error"] == 0 and not r["overflow"], "%s step %d: books off" % (name, t)
        flat = dict((k, int(v)) for k, v in r.items() if k != "forest")
        flat.update(("forest_" + k, int(v)) for k, v in (r.get("forest") or {}).items())
        sums.update(json.dumps(flat, sort_keys=True).encode())
        if t in LOOKS:
            out["looks"][str(t)] = tables(w)
    out["reports"] = sums.hexdigest()
    if not w.chem_on:
        out["here"]["file zlib " + zlib.ZLIB_RUNTIME_VERSION] = file_md5(w)
    if name in ("forest", "study"):
        img = look.LookPainter(w).paint("net", 4, np.array([1.0, 0.0, 0.0]), forest=1.0)
        out["here"]["picture " + w.device.adapter.info["device"]] = md5(np.asarray(img))
    return out


def differ(a, b, path=""):
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            if path.endswith("/here") and (k not in a or k not in b):
                continue                                                  # another card or library: nothing to compare with
            out += differ(a.get(k), b.get(k), path + "/" + k)
        return out
    return [] if a == b else [path]


def main():
    now, only = {}, [a for a in sys.argv[1:] if a in WORLDS]
    for name in WORLDS if "--store" in sys.argv else only or WORLDS:
        now[name] = one(name)
        print("ran ", name, flush=True)
    if "--store" in sys.argv:
        with open(sys.argv[sys.argv.index("--store") + 1], "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(now, indent=1, sort_keys=True) + "\n")
        print("stored", len(now), "worlds")
        return 0
    with open(FILE, encoding="utf-8") as f:
        old = {n: x for n, x in json.load(f).items() if n in now or not only}
    bad = differ(old, now)
    here = sum(len(set(old[n]["here"]) & set(now[n]["here"])) for n in now if n in old)
    print("files and pictures that could be compared here: %d of %d" % (here, sum(len(v["here"]) for v in old.values())))
    if bad:
        print("DIFFERENT:", *bad, sep="\n  ")
        return 1
    print("TREES OFF OK (%d worlds, %d steps each)" % (len(now), LOOKS[-1]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
