import os, sys; sys.path.insert(0, os.getcwd()); import kin_tmp; kin_tmp.use()
import numpy as np, globe_cpu as gc, savegame
w = savegame.load("F:/Kinmere-data/release036/start.kin")[0]
def pos():
    P = w.get_parts(); return P[gc.ROW_ALIVE] == 1, P[gc.ROW_FACE].copy(), np.stack([P[gc.ROW_PU], P[gc.ROW_PV]]).astype(float) / 65536
a0, f0, p0 = pos(); D = []; T = []
for i in range(6):
    w.step(); a, f, p = pos(); ok = a & a0 & (f == f0); d = np.hypot(*(p - p0)); D.append(np.where(ok & (d < 3), d, np.nan)); a0, f0, p0 = a, f, p
D = np.array(D); px = 960 * .94 * np.pi / 2 / 64
print("one step, in squares: median %.3f, 90%% %.3f, 99%% %.3f" % tuple(np.nanpercentile(D, [50, 90, 99])))
for z in (9, 27): print("zoom %d: %.0f px median, %.0f px at 90%% (a picture is 1080 px high, a square %.0f px)" % (z, np.nanmedian(D) * px * z, np.nanpercentile(D, 90) * px * z, px * z))
