import sys, numpy as np
sys.path.insert(0, "<KINMERE>/gpu")
import globe_cpu as gc, globe_gpu
p = gc.GlobeParams(N=16, F=4, n0=200, capacity=800, seed=3, forests=1, forest_share=0.5, forest_spinup=1.0)
a = globe_gpu.GpuGlobe(p); a.reset()
c0, s0 = a.forest.cover_soil()
while a.t < 430: a.step()
c1, s1 = a.forest.cover_soil()
print("cover squares changed 0->430:", int((c0 != c1).sum()), " soil changed:", int((s0 != s1).sum()), " store total:", a.forest.store_total())
b = globe_gpu.GpuGlobe(p); b.reset(); b.set_field(a.get_field()); b.set_parts(a.get_parts()); b.t = 430   # load WITHOUT forest state
for w in (a, b):
    for _ in range(129): w.step()
print("no-restore load: field identical", np.array_equal(a.get_field(), b.get_field()), " store identical", np.array_equal(a.forest.get_store(), b.forest.get_store()))
