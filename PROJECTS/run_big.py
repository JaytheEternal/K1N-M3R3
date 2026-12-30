# run_big.py -- carry a saved world on without a window, saving under new names. The start save is only read.
# python -B run_big.py SAVE OUTFOLDER [--gpu FOLDER] [--every STEPS] [--steps N] [--same SAVE2] [--check]
#   --check   load, compare every part of the world on the card with the file, stop
#   --same    after the run, compare the world with another save of the same step, save nothing
# A file named STOP in OUTFOLDER ends the run: it saves first.
import argparse
import os
import sys
import time
from collections import deque

ap = argparse.ArgumentParser()
ap.add_argument("save")
ap.add_argument("out")
ap.add_argument("--gpu", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gpu"))
ap.add_argument("--every", type=int, default=86000)
ap.add_argument("--steps", type=int, default=0)
ap.add_argument("--check", action="store_true")
ap.add_argument("--same", default="")
a = ap.parse_args()
a.save, a.out = os.path.abspath(a.save), os.path.abspath(a.out)
a.same = os.path.abspath(a.same) if a.same else ""
sys.path.insert(0, os.path.abspath(a.gpu))
os.chdir(os.path.abspath(a.gpu))

import numpy as np

import globe_cpu as gc
import savegame

T0 = time.time()


def say(text):
    print(time.strftime("%H:%M:%S"), text, flush=True)


def compare(world, path):
    """Names of what differs between the world on the card and a save. The brains are compared piece by piece."""
    br, real = world.brains, world.brains.get_rows
    kept = {}

    def small(slots):   # pack() without the 4 GB of brains
        kept["slots"] = np.asarray(slots)
        hs = np.frombuffer(br.device.queue.read_buffer(br.HSb), np.int32).reshape(br.capacity, -1)
        return np.zeros((0, br.L["BW"]), np.uint32), hs[kept["slots"]].copy()

    br.get_rows = small
    try:
        now = savegame.pack(world)
    finally:
        br.get_rows = real
    now.pop("bw2")
    bad = []
    with np.load(path, allow_pickle=False) as z:
        names = set(z.files) - {"bw2", "history"}
        bad += sorted(names ^ (set(now) - {"history"}))
        bad += sorted(k for k in names & set(now) if not np.array_equal(z[k], now[k]))
        W = z["bw2"]
    slots, BW = kept["slots"], br.L["BW"]
    if W.shape[0] != slots.size:
        return bad + ["bw2 rows"]
    seen = 0
    for b, first_row, m, first in br._pieces():
        rows = np.frombuffer(br.device.queue.read_buffer(br.blocks[b], first_row * BW * 4, m * BW * 4),
                             np.uint32).reshape(m, BW)
        i0, i1 = np.searchsorted(slots, [first, first + m])
        if not np.array_equal(rows[slots[i0:i1] - first], W[i0:i1]):
            bad.append("bw2 from slot %d" % first)
        seen += i1 - i0
    if seen != slots.size:
        bad.append("bw2 not all compared")
    return bad


def keep(world, hist):
    p = world.p
    path = os.path.join(a.out, "world_N%d_seed%d_step%d.kin" % (p.N, p.seed, world.t))
    if os.path.exists(path):
        say("exists already, not written again: " + path)
        return
    savegame.save(world, path + ".part", list(hist))
    os.replace(path + ".part", path)
    say("saved %s (%.2f GB)" % (os.path.basename(path), os.path.getsize(path) / 2 ** 30))


os.makedirs(a.out, exist_ok=True)
STOP = os.path.join(a.out, "STOP")
if os.path.exists(STOP):
    raise SystemExit("remove the STOP file first")
world, hist = savegame.load(a.save, "gpu")
say("loaded step %d in %.0f s, %d alive" % (world.t, time.time() - T0, int((world.get_parts()[gc.ROW_ALIVE] == 1).sum())))
if a.check:
    bad = compare(world, a.save)
    say("SAME as the file" if not bad else "DIFFERENT: " + ", ".join(bad))
    raise SystemExit(1 if bad else 0)
hist = deque(hist, maxlen=3000)
start, t1, last, worst = world.t, time.monotonic(), world.t, 0
end = start + a.steps if a.steps else None
while end is None or world.t < end:
    L = world.step()
    hist.append((L["t"], L["n_alive"], L["births"], L["deaths"], L["sun_in"], L["decay_out"], L["metabolism_out"],
                 L["error"]))   # the viewer's graphs, same rows as Viewer.append_ledger
    if L["error"]:
        worst = max(worst, abs(L["error"]))
    if L.get("overflow"):
        say("OVERFLOW at step %d: the table is full" % world.t)
        break
    if world.t % 1000 == 0:
        alive = int((world.get_parts()[gc.ROW_ALIVE] == 1).sum())
        say("step %d day %.2f alive %d, %.1f steps/s, largest energy error %d" % (world.t, 1 + world.t / world.p.day_steps, alive,
                                                       (world.t - last) / max(time.monotonic() - t1, 1e-9), worst))
        t1, last = time.monotonic(), world.t
        if alive == 0:
            break
    if os.path.exists(STOP):
        break
    if not a.steps and world.t % a.every == 0:
        keep(world, hist)
        t1, last = time.monotonic(), world.t
if a.same:
    bad = compare(world, a.same)
    say("step %d: " % world.t + ("SAME as " + os.path.basename(a.same) if not bad else "DIFFERENT: " + ", ".join(bad)))
    raise SystemExit(1 if bad else 0)
if not a.same:
    keep(world, hist)
say("ended at step %d" % world.t)
