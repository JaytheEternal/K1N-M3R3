"""The start.py world (lowlands, N 64, seed 1) replayed to the grove Jay saw fall, looked at closely (reads only).
Writes start.kin (step 28,600) for the film and grove.npz: every fallen tree square, the waste it dropped, who stood where."""
import os, sys, time; sys.path.insert(0, os.getcwd()); import kin_tmp; kin_tmp.use()
import numpy as np, globe_cpu as gc, recipe, savegame, terrain, bp_terrain as bt
OUT = "F:/Kinmere-data/release036"; os.makedirs(OUT, exist_ok=True); A, B = 28600, 30400
w = recipe.new("lowlands", recipe.lowlands_params(64, 1)); N, S = w.p.N, w.p.S; t0 = time.time()
low = terrain.unpack(w.terrain)[2] == terrain.LOW
while w.t < A:
    L = w.step()
    if L["error"] or L["overflow"]: raise SystemExit("BROKEN BOOKS at %d" % w.t)
    if w.t % 4000 == 0: print("step", w.t, "alive", L["n_alive"], "%.0f s" % (time.time() - t0), flush=True)
savegame.save(w, OUT + "/start.kin")
def who():
    P = w.get_parts(); a = np.flatnonzero(P[gc.ROW_ALIVE] == 1)
    q = (P[gc.ROW_FACE][a].astype(int) * N + (P[gc.ROW_PU][a] >> 16)) * N + (P[gc.ROW_PV][a] >> 16)
    c = np.zeros((5, S), np.uint16); np.add.at(c, (bt.slot_ways(P, a)[a], q), 1); return c
F = w.forest; cov = F.rig.read()[0] == 255; falls = []; looks = []; Ls = []
while w.t < B:
    st = F.get_store(); t = int(w.t); L = w.step(); Ls.append((t, L["n_alive"], L["births"], L["deaths"], L["forest"]["dumped"]))
    if L["error"]: raise SystemExit("BROKEN BOOKS")
    new = F.rig.read()[0] == 255
    if (new != cov).any() or L["forest"]["dumped"]:
        q = np.flatnonzero(cov & ~new); falls += [(t, int(s), int(st[s]), bool(low[s])) for s in q]
        assert int(st[~new].astype(np.uint64).sum()) == L["forest"]["dumped"], "the store of the fallen squares is not the waste dropped"
    cov = new
    if w.t % 5 == 0: looks.append((int(w.t), who(), w.get_field()[1].astype(np.uint32), cov.copy()))
np.savez_compressed(OUT + "/grove.npz", falls=np.array(falls, np.int64), t=[x[0] for x in looks], who=np.array([x[1] for x in looks]),
                    waste=np.array([x[2] for x in looks]), cover=np.array([x[3] for x in looks]), low=low, led=np.array(Ls, np.int64), split_q=w.p.split_q)
print("GROVE DONE", len(falls), "fallen squares, %.0f s" % (time.time() - t0))
