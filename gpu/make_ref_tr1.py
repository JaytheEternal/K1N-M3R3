# make_ref_tr1.py -- ref_tr1.json: 60 steps of the small TR1 world by the code BEFORE the TR1 change (run once, 12/25).
import json

import globe_gpu
import tr1_world

w = globe_gpu.GpuGlobe(tr1_world.params())
steps = [tr1_world.report(w.step()) for _ in range(60)]
assert all(s["error"] == 0 and s["overflow"] == 0 for s in steps)
with open("ref_tr1.json", "w") as fh:
    json.dump(dict(steps=steps, digest=tr1_world.digest(tr1_world.snapshot(w))), fh)
print("REF OK alive", steps[-1]["n_alive"], "births", sum(s["births"] for s in steps))
