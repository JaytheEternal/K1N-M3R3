# full_world.py -- a small world with everything study worlds have (lowlands, forests, brain v2, body genes, bonds), and one
# fingerprint per part of its state. For tests: two worlds are the same world when same(a, b) is empty.
import dataclasses
import gc as pygc
import hashlib

import numpy as np

import globe_cpu as gc
import globe_gpu
import terrain
import tr1_world


def world(genes=True, bonds=True, land=True, **kw):
    """32-square faces, 5,000 creatures at step 0, about 14,000 at step 150 with 20 to 60 births and deaths a step.
    Keywords are GlobeParams settings."""
    pygc.collect()   # a dropped world hangs in a ring of references: without this its graphics memory stays taken
    w = globe_gpu.GpuGlobe(tr1_world.params(**dict(dict(sun_total=300.0, capacity=30000), **kw)))
    if land:
        w.set_terrain(terrain.build(w.p, w.geom, w.K, regions=True, sham=False, natural=True), 32768)
    if genes:
        w.set_bgenes(5)
        if bonds:
            w.set_bonds()
    return w


def run(w, n):
    """n steps; stops with an error when the energy books are off. Returns the last report."""
    r = None
    for _ in range(n):
        r = w.step()
        assert r["error"] == 0 and not r["overflow"], "step %d: books off" % r["t"]
    return r


def state(w):
    """Fingerprints of the whole state, dead slots too: dict name -> text or number."""
    d = dict(t=w.t, total=int(w.total()), parts=w.get_parts(), field=w.get_field(), fam=w.family(), sun=w.light_mult())
    d.update(("p_" + f.name, getattr(w.p, f.name)) for f in dataclasses.fields(w.p) if f.init)
    if w.brains is not None:
        d["weights"], d["memories"] = w.brains.get_state()
        living = np.flatnonzero(d["parts"][gc.ROW_ALIVE] == 1)
        d["living_weights"] = d["weights"][living]
    if w.p.tree_rules:
        d.update(w.tree_tables())
    elif w.forest is not None:
        d["cover"], d["soil"] = w.forest.cover_soil()
        d["store"], d["tick"] = w.forest.get_store(), w.forest.tick_no
    d.update(land=w.terrain is not None, carry=w.carry16, pool1=int(w.pool1), pool3=int(w.pool3))
    if w.terrain is not None:
        d["map"] = w.terrain
    d["genes_on"], d["bonds_on"] = w.bgene_seed is not None, bool(w.bond_on)
    if d["genes_on"]:
        d.update(genes=w.bgenes(), line=w.line(), gdials=(w.bgene_seed, w.bgene_ms16, w.bgene_test16))
    if d["bonds_on"]:
        d.update(bonds=w.bonds(), shut=bool(w.bond_shut))
    return dict((k, hashlib.md5(np.ascontiguousarray(v).tobytes()).hexdigest() if isinstance(v, np.ndarray) else v)
                for k, v in d.items())


def same(a, b):
    """Names of the parts in which two state() results differ; [] = the same world."""
    return sorted(k for k in set(a) | set(b) if k not in a or k not in b or a[k] != b[k])


if __name__ == "__main__":   # the fixture itself: twice the same run, and different after one more step
    A, B = world(), world()
    ra, rb = run(A, 60), run(B, 60)
    sa, sb = state(A), state(B)
    assert same(sa, sb) == [], same(sa, sb)
    run(B, 1)
    print("differs after one more step:", same(sa, state(B)))
    print("alive", ra["n_alive"], "births", ra["births"], "bonds", int((A.bonds() != 0xFFFFFFFF).sum()) // 2)
    print("FULL WORLD OK")
