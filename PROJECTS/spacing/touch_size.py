# touch_size.py GPUFOLDER SAVE: how big the touch numbers are in a real world with spacing 8, after the jolt. Only reads the save.
import sys, os
sys.path.insert(0, os.path.abspath(sys.argv[1])); save = os.path.abspath(sys.argv[2]); os.chdir(sys.argv[1])
import numpy as np, globe_cpu as gc, savegame
w, _ = savegame.load(save, "gpu"); D = w.p.day_steps; err = 0
for s in range(D):                       # grow over one day, as the spec's study does
    if s % 43 == 0: w.set_spacing(8, 10923 * s // D)
    err += abs(w.step()["error"])
w.set_spacing(8); A, Pr = [], []
for s in range(D):                       # then a full day, looked at 20 times
    err += abs(w.step()["error"])
    if s % (D // 20) == 0:
        t = w.touch(); q = w.get_parts()[gc.ROW_ALIVE] == 1
        A.append(np.abs(t[q, :2]).ravel()); Pr.append(t[q, 2])
a, p = np.concatenate(A), np.concatenate(Pr)
q = (50, 90, 95, 99, 99.9)
print(os.path.basename(save), "error", err, "alive", int((w.get_parts()[gc.ROW_ALIVE] == 1).sum()))
print("axis numbers exactly 0: %.1f %%, press exactly 0: %.1f %%" % (100 * (a == 0).mean(), 100 * (p == 0).mean()))
print("not touched at all: %.1f %%" % (100 * (p == 0).mean()))
print("axis |tu|,|tv| at", q, np.percentile(a, q).astype(int), " reads with full 13107:", np.minimum(np.percentile(a, q) * 127 // 13107, 127).astype(int), " at 127: %.2f %%" % (100 * (a >= 13107).mean()))
print("press at", q, np.percentile(p, q).astype(int), " reads with full 65536:", np.minimum(np.percentile(p, q) * 127 // 65536, 127).astype(int), " at 127: %.2f %%" % (100 * (p >= 65536).mean()), flush=True)
