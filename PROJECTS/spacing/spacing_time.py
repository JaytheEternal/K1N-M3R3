# spacing_time.py GPUFOLDER SAVE: ms per step of a real saved world with spacing off, 4 and 8. Only reads the save.
import sys, os, time
sys.path.insert(0, os.path.abspath(sys.argv[1])); save = os.path.abspath(sys.argv[2]); os.chdir(sys.argv[1])
import numpy as np, globe_cpu as gc, savegame
t0 = time.time(); w, _ = savegame.load(save, "gpu")
def crowd():
    P = w.get_parts(); q = P[gc.ROW_ALIVE] == 1
    s = (P[gc.ROW_FACE, q].astype(np.int64) * w.p.N + (P[gc.ROW_PU, q] >> 16)) * w.p.N + (P[gc.ROW_PV, q] >> 16)
    c = np.bincount(s); own = np.sort(c[s]); return "alive %d, median %d on its square, crowded tenth %d+, most %d" % (q.sum(), own[len(own)//2], own[int(len(own)*.9)], c.max())
print(os.path.basename(save), "loaded in %.0f s;" % (time.time() - t0), crowd(), "ties", w.bond_on, flush=True)
err = 0
for n, warm in ((0, 10), (8, 60), (4, 60), (8, 20), (0, 20)):
    w.set_spacing(n)
    for _ in range(warm): err += abs(w.step()["error"])
    ms = []
    for _ in range(60):
        a = time.perf_counter(); r = w.step(); ms.append((time.perf_counter() - a) * 1e3); err += abs(r["error"])
    print("spacing %d: %.1f ms a step (middle half %.1f to %.1f); %s" % (n, np.mean(ms), *np.percentile(ms, [25, 75]), crowd()), flush=True)
print("energy error in all steps:", err)
