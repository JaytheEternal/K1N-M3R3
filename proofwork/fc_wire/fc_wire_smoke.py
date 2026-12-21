# fc_wire_smoke.py -- spec FC wire check: the no-forest fingerprints still match bit for bit,
# and a forests world runs 500 clean steps (error 0, no overflow, forest totals, trees bank energy).
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import globe_cpu as gc
import globe_gpu as gg2

HERE = os.path.dirname(os.path.abspath(__file__))
ok = True

# ---- (a) the recorded fingerprints: forests off must be today's world, bit for bit
with open(os.path.join(HERE, "fc_fingerprints.json")) as fh:
    fps = json.load(fh)
for name, entry in fps.items():
    world = gg2.GpuGlobe(gc.GlobeParams(**entry["params"]))
    for _ in range(entry["steps"]):
        world.step()
    blob = world.get_field().tobytes() + world.get_parts().tobytes()
    h = hashlib.sha256(blob).hexdigest()
    good = h == entry["sha256_field_then_parts"]
    print(name, "OK" if good else "FAIL")
    if not good:
        print("  " + name + ": hash " + h + " != " + entry["sha256_field_then_parts"])
        ok = False

# ---- (b) a forests world: 500 clean steps, trees alive, the store banks energy
world = gg2.GpuGlobe(gc.GlobeParams(N=16, F=4, n0=2000, capacity=8000, seed=3, sun_total=6000.0,
                                    forests=1, forest_spinup=2.0))
for _ in range(500):
    L = world.step()
    if int(L["error"]) != 0:
        print("FAIL forests step " + str(L["t"]) + " error " + str(L["error"]))
        ok = False
        break
    if L["overflow"]:
        print("FAIL forests step " + str(L["t"]) + " overflow")
        ok = False
        break
    if not isinstance(L["forest"], dict):
        print("FAIL forests step " + str(L["t"]) + " forest is not a dict: " + repr(L["forest"]))
        ok = False
        break
if ok and not world.forest.store_total() > 0:
    print("FAIL forest store is empty after 500 steps")
    ok = False

if ok:
    print("FC WIRE OK")
    sys.exit(0)
else:
    sys.exit(1)
