# tr1_world.py -- the small test world of TR1 (Claude 12/25): bp_on, split sun, forests, v2 brains, on 32-square faces.
import dataclasses
import hashlib

import numpy as np

import globe_cpu as gc
import make_ref_scr


def params(**kw):
    """A small copy of the real run's settings; keywords change any of them."""
    base = dict(bp_on=1, bp_link=1, bp_hz16=0, sun_split16=32768, energy_cap=4.0, mut_sigma=0.005,
                taxis_gain=0.0, forest_share=0.5, forest_spinup=30.0)
    base.update(kw)
    return dataclasses.replace(make_ref_scr.world_a(), **base)


def snapshot(w):
    """Everything that must match bit for bit: dict name -> array."""
    parts = w.get_parts()
    alive = np.flatnonzero(parts[gc.ROW_ALIVE] == 1)
    weights, mem = w.brains.get_rows(alive)
    cover, soil = w.forest.cover_soil()
    return dict(parts=parts, field=w.get_field(), fam=w.family(), weights=np.asarray(weights), mem=np.asarray(mem),
                cover=cover, soil=soil, store=w.forest.get_store())


def digest(snap):
    """md5 of every array of a snapshot: dict name -> text."""
    return dict((k, hashlib.md5(np.ascontiguousarray(v).tobytes()).hexdigest()) for k, v in snap.items())


def report(r):
    """One step's result dict as a flat dict name -> int (forest numbers get the prefix forest_)."""
    out = dict((k, int(v)) for k, v in r.items() if k != "forest")
    out.update(("forest_" + k, int(v)) for k, v in r["forest"].items())
    return out
