import sys, numpy as np
sys.path.insert(0, "<KINMERE>/gpu")
import globe_cpu as gc, globe_gpu
p = gc.GlobeParams(N=16, F=4, n0=200, capacity=800, seed=3, forests=1, forest_share=0.5, forest_spinup=1.0)
def mk():
    w = globe_gpu.GpuGlobe(p); w.reset(); return w
a, b = mk(), mk()
A = 430   # world.t == 430 -> next step runs with t=430, a tick step (430 % 43 == 0)
for w in (a, b):
    while w.t < A: w.step()
lt = a.light(); print("light nonzero squares at save point:", int((lt > 0).sum()), "of", lt.size)
b.queue.write_buffer(b.fld.light_buf, 0, np.zeros_like(lt))   # what a load without S4 would hold
for w in (a, b): w.step()
ca, _ = a.forest.cover_soil(); cb, _ = b.forest.cover_soil()
print("cover squares differing after the tick:", int((ca != cb).sum()))
print("field identical:", np.array_equal(a.get_field(), b.get_field()))
