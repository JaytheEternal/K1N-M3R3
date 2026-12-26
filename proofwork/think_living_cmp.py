"""Faster brains: digests and speed of one code folder on real worlds.  python cmp.py <code dir> <out.json> <world>... """
import sys, os, time, json, hashlib, gc as garbage
sys.path.insert(0, os.path.abspath(sys.argv[1])); os.chdir(sys.argv[1])
import numpy as np
import bp_detect as bd, globe_cpu as gc, tr1_world
out = {}
for spec in sys.argv[3:]:
    path, _, opt = spec.partition("@")
    w = bd.load(path)
    if opt == "grow": w.set_brain_size(655, 0)
    if opt == "scr": w.set_brain_scramble(True)
    d = []; T = []
    for n in (1, 99, 400):
        t0 = time.perf_counter()
        for _ in range(n): r = w.step(); assert r["error"] == 0 and not r["overflow"]
        dt = time.perf_counter() - t0
        if n > 1: T.append(1000 * dt / n)
        nb = np.frombuffer(w.device.queue.read_buffer(w.brains.LIST, 0, 8 * max(1, r["births"])), np.uint32)[::2][:r["births"]]
        P = w.get_parts(); a = np.setdiff1d(np.flatnonzero(P[gc.ROW_ALIVE] == 1), nb)   # not the newborn: they have not thought yet
        h = {k: hashlib.md5(np.ascontiguousarray(v).tobytes()).hexdigest() for k, v in dict(parts=P, field=w.get_field(), fam=w.family(), out=w.last_outputs()[a]).items()}
        d.append(dict(h, t=int(w.t), n=int(a.size), X=hashlib.md5(w.device.queue.read_buffer(w.brains.X)).hexdigest()))
    s = tr1_world.snapshot(w); d.append(tr1_world.digest(s)); del s
    out[spec] = dict(d=d, ms=T); print(spec, r["n_alive"], [round(x, 2) for x in T], flush=True)
    del w; garbage.collect()
json.dump(out, open(sys.argv[2], "w"))
