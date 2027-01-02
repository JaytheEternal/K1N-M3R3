# test_memory_need.py -- memory_need.world_bytes against the tables real worlds make (viewer 0.3.6, step 1).
# Run: python -B test_memory_need.py   -> prints MEMORY NEED OK
import gc
import sys

import kin_tmp
kin_tmp.use()
import full_world
import globe_cpu
import globe_gpu
import memory_need
import painter

BAD, made = [], [0]


def counted(make):
    def f(self, *a, **k):
        b = make(self, *a, **k)
        made[0] += b.size
        return b
    return f


def small(**kw):
    return globe_gpu.GpuGlobe(globe_cpu.GlobeParams(**dict(dict(N=16, F=4, n0=50, capacity=2000, seed=1, sun_total=6000.0,
                                                               brains=0, brain_H=16), **kw)))


D = type(full_world.world().device)
D.create_buffer, D.create_buffer_with_data = counted(D.create_buffer), counted(D.create_buffer_with_data)
for name, make, genes, bonds in (
        ("study world", full_world.world, True, True),
        ("no genes, no bonds", lambda: full_world.world(genes=False), False, False),
        ("no bonds", lambda: full_world.world(bonds=False), True, False),
        ("bigger study world", lambda: full_world.world(N=64, capacity=200000), True, True),
        ("the new trees", lambda: full_world.world(tree_rules=1), True, True),
        ("small, no brains", small, False, False),
        ("small, old brains", lambda: small(brains=1), False, False),
        ("60,000 old brains", lambda: small(N=64, n0=500, capacity=60000, brains=1, brain_H=64), False, False)):
    gc.collect()
    made[0] = 0
    w = make()
    painter.GpuPainter(w)
    said = memory_need.world_bytes(w.p, genes, bonds)
    ok = abs(said - made[0]) <= 0.01 * made[0] + 50000
    print("%s %-20s real %d, said %d" % ("OK  " if ok else "FAIL", name, made[0], said))
    if not ok:
        BAD.append(name)
    del w
print("MEMORY NEED FAILED " + ", ".join(BAD) if BAD else "MEMORY NEED OK")
sys.exit(1 if BAD else 0)
