# replay.py -- carry the save on, and every 43 steps write who lives where and who descends from whom.
# python -B PROJECTS/rings/replay.py CODE_GPU_FOLDER SAVE OUT_FOLDER SAMPLES
# Each sample: slot, square, way of life, energy, "from" (the slot this creature or its ancestor had one sample ago)
# and "same" (it is that very creature, not a child). The labels go back to the own slot after every sample.
import os
import sys
import time

import numpy as np

code, save, out, samples = sys.argv[1:4] + [int(sys.argv[4])]
sys.path.insert(0, code)
os.chdir(code)
import globe_cpu as gc
import savegame
from bp_terrain import ways

EVERY = 43
os.makedirs(out, exist_ok=True)
w, _ = savegame.load(save, "gpu")
print("loaded", w.t, flush=True)
R = lambda buf: np.frombuffer(w.device.queue.read_buffer(buf), np.uint32)


def sample(prev):
    A = w.get_parts()
    at = np.flatnonzero(A[gc.ROW_ALIVE] == 1)
    N = w.p.N
    sq = (A[gc.ROW_FACE][at].astype(np.int64) * N + (A[gc.ROW_PU][at] >> 16)) * N + (A[gc.ROW_PV][at] >> 16)
    key = np.zeros(A.shape[1], np.uint64)   # the diet and waste genes: never change in a life, change at a birth
    for r in range(gc.ROW_A, gc.ROW_A + 8):
        key = key * np.uint64(1000003) + A[r]
    key[A[gc.ROW_ALIVE] != 1] = 0
    line = w.line()[at]
    same = (line == at) & (key[at] == prev[at]) if prev is not None else np.ones(at.size, bool)
    cover, soil = w.forest.cover_soil()
    np.savez(os.path.join(out, "s%07d.npz" % w.t), t=w.t, slot=at.astype(np.uint32), sq=sq.astype(np.int32),
             way=ways(A[gc.ROW_A:gc.ROW_A + 4][:, at]).astype(np.int8), energy=A[gc.ROW_E][at], src=line, same=same,
             cover=(cover > 0), soil=soil.astype(np.uint16), store=w.forest.get_store(), field=w.get_field(), light=w.light())
    w.reset_line()
    return key


w.reset_line()
key, t0 = sample(None), time.time()
for k in range(1, samples + 1):
    for _ in range(EVERY):
        L = w.step()
        assert not L["error"] and not L.get("overflow"), L
    key = sample(key)
    if k % 25 == 0:
        print("step %d, %d samples, %.0f s" % (w.t, k, time.time() - t0), flush=True)
print("DONE", w.t, flush=True)
