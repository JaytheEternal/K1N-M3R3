"""Spec FP1 part S reference fingerprints (test_fp1s.py T1: the default sense table == today, bit for bit).

Run with the gpu folder to measure as the working directory, e.g. a pre-FP1 copy of gpu/:
    cd <copy>/gpu && python -B <this file>
Prints one JSON object: sha256 of parts / field / family / senses (bx) / outputs bytes after 300 steps for three
worlds (no brains; brains with the food-slope sense; brains with scrambled slope + noise 50 + constant 20 + shift 8)
and the ledger sums. test_fp1s.py holds the pre-FP1 values and recomputes them with the FP1 code.
"""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.getcwd())
import numpy as np            # noqa: E402
import globe_cpu as gc        # noqa: E402
import globe_gpu as gq        # noqa: E402

WORLDS = {
    "plain": dict(N=32, F=4, n0=3000, capacity=20000, seed=1, sun_total=6000.0),
    "s1": dict(N=32, F=4, n0=3000, capacity=20000, seed=2, sun_total=6000.0, brains=1, brain_H=16, brain_senses=1),
    "s2knobs": dict(N=32, F=4, n0=3000, capacity=20000, seed=4, sun_total=6000.0, brains=1, brain_H=16,
                    brain_senses=2, brain_noise=50, brain_const=20, sense_shift=8),
}


def sha(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def fingerprints(steps=300):
    out = {}
    for name, kw in WORLDS.items():
        w = gq.GpuGlobe(gc.GlobeParams(**kw))
        sun = 0
        err = 0
        for _ in range(steps):
            L = w.step()
            sun += int(L["sun_in"])
            err += abs(int(L["error"]))
        d = {"parts": sha(w.get_parts()), "field": sha(w.get_field()), "family": sha(w.family()),
             "sun_in": sun, "abs_error": err}
        if w.brains is not None:
            q = w.device.queue
            d["bx"] = sha(np.frombuffer(q.read_buffer(w.brains.X), np.int32))
            d["out"] = sha(np.frombuffer(q.read_buffer(w.brains.OUT), np.int32))
        out[name] = d
    return out


if __name__ == "__main__":
    print(json.dumps(fingerprints(), indent=1, sort_keys=True))
