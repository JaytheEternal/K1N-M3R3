# genes_big.py -- a real starting world, 300 steps: today's code (gpu/) against the code with genes, genes off and on (spec GENES, passes when 3).
# Usage: python -B proofwork/genes_big.py old|off|on|test   (run from the repo, one after the other); prints one digest line and the pace.
import os
import sys
import time

mode = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
START = os.path.join(HERE, "..", "runs", "natural", "nat-mixed-s1-world.npz")
code = os.path.join(HERE, "..", "gpu") if mode == "old" else os.path.join(HERE, "..", "gpu")
os.chdir(code)
sys.path.insert(0, code)
import savegame   # noqa: E402
import tr1_world   # noqa: E402

w = savegame.load(START)[0]
if mode in ("on", "test"):
    w.set_bgenes(5, test16=6554 if mode == "test" else 0)
for _ in range(20):
    w.step()
t0 = time.perf_counter()
bad = 0
for _ in range(280):
    r = w.step()
    bad += r["error"] != 0 or r["overflow"]
ms = (time.perf_counter() - t0) / 280 * 1000
d = tr1_world.digest(tr1_world.snapshot(w))
print(mode, "alive", r["n_alive"], "bad steps", bad, "pools", w.pool1, w.pool3, " ".join(v[:12] for v in d.values()))
print(mode, "%.2f ms a step" % ms, file=sys.stderr)
