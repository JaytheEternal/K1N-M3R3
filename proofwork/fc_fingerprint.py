"""Pre-FC fingerprints (Claude, spec FC fixture): sha256 of field + parts after 300 GPU steps, 2 worlds.
Run BEFORE FC-WIRE touches gpu/; the FC proof compares forests-off worlds against this file."""
import hashlib, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "gpu"))
import globe_cpu as gc
import globe_gpu as gg2

WORLDS = {
    "plain": dict(N=16, F=4, n0=2000, capacity=8000, seed=3, sun_total=6000.0),
    "brains": dict(N=16, F=4, n0=2000, capacity=8000, seed=5, sun_total=6000.0, brains=1, brain_H=16),
}
out = {}
for name, kw in WORLDS.items():
    w = gg2.GpuGlobe(gc.GlobeParams(**kw))
    for _ in range(300):
        w.step()
    h = hashlib.sha256(w.get_field().tobytes() + w.get_parts().tobytes()).hexdigest()
    out[name] = {"params": kw, "steps": 300, "sha256_field_then_parts": h}
    print(name, h)
json.dump(out, open(os.path.join(HERE, "fc_fingerprints.json"), "w"), indent=1)
