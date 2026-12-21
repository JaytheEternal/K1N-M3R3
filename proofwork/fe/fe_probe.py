import sys, numpy as np
sys.path.insert(0, "<KINMERE>/gpu")
import globe_cpu as gc, globe_gpu, forest_ref as fr
p = gc.GlobeParams(N=16, F=4, n0=200, capacity=800, seed=3, forests=1, forest_share=0.5, forest_spinup=1.0)
def mk():
    w = globe_gpu.GpuGlobe(p); w.reset(); return w
def snap(w):
    c, s = w.forest.cover_soil()
    return w.get_field(), w.get_parts(), w.forest.get_store(), c, s, w.forest.tick_no
def restore(w, st, bump=0):
    f, pa, store, c, s, tn = st
    fw = w.forest
    fw.rig.cur = 0; fw.rig.upload(c, s, fr.init_state(p.seed, p.S)[2]); fw.set_store(store); fw.tick_no = tn + bump
    w.set_field(f); w.set_parts(pa)
for A in (430, 451):
    a = mk()
    while a.t < A: a.step()
    st = snap(a); tot = a._total
    for bump in (0, 1):
        b = mk(); restore(b, st, bump); b.t = A
        if bump == 0: print(f"save {A}: _total equal after load:", b._total == tot)
        x = a if bump == 0 else None
        ref = mk()
        while ref.t < A: ref.step()
        for _ in range(129): ref.step(); b.step()
        same = [np.array_equal(u, v) for u, v in zip(snap(ref)[:5], snap(b)[:5])] + [snap(ref)[5] == snap(b)[5]]
        print(f"save {A} tick_no+{bump}: field,parts,store,cover,soil,tick_no identical =", same)
