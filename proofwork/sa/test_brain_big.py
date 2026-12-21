import numpy as np
import brain
import globe_cpu as gc
import globe_gpu

EXP1 = {64: (2248, 8776), 72: (2672, 10448), 96: (4136, 16232), 128: (6536, 25736)}
for H in (64, 72, 96, 128):
    lay = brain.layout(H)
    BW, numbers = EXP1[H]
    if lay["BW"] == BW and lay["numbers"] == numbers:
        print("OK: check1 layout H=" + str(H))
    else:
        print("FAIL: check1 layout H=" + str(H) + " got=(" + str(lay["BW"]) + ", " + str(lay["numbers"]) + ") want=(" + str(BW) + ", " + str(numbers) + ")")
        raise SystemExit(1)
for H in (132, 130, 2, 0):
    try:
        brain.layout(H)
    except AssertionError:
        print("OK: check1 layout reject H=" + str(H))
    else:
        print("FAIL: check1 layout reject H=" + str(H) + " got=no raise want=AssertionError")
        raise SystemExit(1)
rng = np.random.default_rng(5)
CASES2 = ((16, 600, 0), (64, 700, 0), (72, 700, 250), (96, 700, 0), (128, 700, 200))
for H, cap, per in CASES2:
    cpu = brain.CpuBrains(H, cap, 7)
    gpu = brain.GpuBrains(H, cap, 7, per=per)
    slots = np.arange(600)
    name = "check2 H=" + str(H)
    cpu.randomize(slots, 11)
    gpu.randomize(slots, 11)
    Wc, HSc = cpu.get_state()
    Wg, HSg = gpu.get_state()
    if not (np.array_equal(Wc, Wg) and np.array_equal(HSc, HSg)):
        print("FAIL: " + name + " randomize state got=mismatch want=equal W and HS")
        raise SystemExit(1)
    for r in range(3):
        X = rng.integers(-127, 128, size=(600, 64)).astype(np.int32)
        co = cpu.think(slots, X)
        go = gpu.think(slots, X)
        if not np.array_equal(co, go):
            print("FAIL: " + name + " think round " + str(r) + " got=mismatch want=equal outputs")
            raise SystemExit(1)
    Wc, HSc = cpu.get_state()
    Wg, HSg = gpu.get_state()
    if not (np.array_equal(Wc, Wg) and np.array_equal(HSc, HSg)):
        print("FAIL: " + name + " think state got=mismatch want=equal W and HS")
        raise SystemExit(1)
    cpu.copy_mutate(np.arange(300, 600), np.arange(0, 300), 5, 6000, 4)
    gpu.copy_mutate(np.arange(300, 600), np.arange(0, 300), 5, 6000, 4)
    Wc, HSc = cpu.get_state()
    Wg, HSg = gpu.get_state()
    if not (np.array_equal(Wc, Wg) and np.array_equal(HSc, HSg)):
        print("FAIL: " + name + " mutate state got=mismatch want=equal W and HS")
        raise SystemExit(1)
    X = rng.integers(-127, 128, size=(600, 64)).astype(np.int32)
    co = cpu.think(slots, X)
    go = gpu.think(slots, X)
    if not np.array_equal(co, go):
        print("FAIL: " + name + " final think got=mismatch want=equal outputs")
        raise SystemExit(1)
    print("OK: " + name)
try:
    brain.GpuBrains(96, 1000, 1, per=200)
except AssertionError:
    print("OK: check3 table reject per=200")
else:
    print("FAIL: check3 table reject per=200 got=no raise want=AssertionError")
    raise SystemExit(1)
try:
    brain.GpuBrains(96, 1000, 1, per=250)
except AssertionError:
    print("FAIL: check3 table accept per=250 got=AssertionError want=ok")
    raise SystemExit(1)
print("OK: check3 table accept per=250")
q = gc.GlobeParams(N=32, F=4, n0=400, capacity=3000, seed=3, sun_total=4000.0, brains=1, brain_H=96)
c = gc.CpuGlobe(q)
g = globe_gpu.GpuGlobe(q)
total_births = 0
for i in range(1, 31):
    cL = c.step()
    gL = g.step()
    if cL["error"] != 0 or gL["error"] != 0:
        print("FAIL: check4 world H96 step " + str(i) + " got error c=" + str(cL["error"]) + " g=" + str(gL["error"]) + " want 0")
        raise SystemExit(1)
    total_births = total_births + cL["births"]
    if i in (10, 20, 30):
        if not (np.array_equal(c.get_parts(), g.get_parts()) and np.array_equal(c.get_field(), g.get_field())):
            print("FAIL: check4 world H96 parts+field step " + str(i) + " got=mismatch want=equal")
            raise SystemExit(1)
Wc, HSc = c.brains.get_state()
Wg, HSg = g.brains.get_state()
if not (np.array_equal(Wc, Wg) and np.array_equal(HSc, HSg)):
    print("FAIL: check4 world H96 brain state got=mismatch want=equal W and HS")
    raise SystemExit(1)
if total_births <= 0:
    print("FAIL: check4 world H96 births got=" + str(total_births) + " want=positive")
    raise SystemExit(1)
print("OK: check4 world H96")
print("BRAIN BIG OK")
