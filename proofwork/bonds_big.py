# bonds_big.py -- speed and memory of a real world with bonds (spec BONDS, build part 7).
# Usage: bonds_big.py WORLD.npz off|on|shut STEPS     off = the same world with its bonds left out. Prints speed and a digest.
import hashlib
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("BONDS_CODE", os.path.join(HERE, "bondsgpu")))
import kin_tmp; kin_tmp.use()   # noqa: E402
import numpy as np   # noqa: E402
import bp_detect as bd   # noqa: E402


def one(path, mode, steps, wait=None):
    w = bd.load(path)
    if mode == "off":
        w.bond_on = False
        w._write_bgdials()
    elif mode == "shut":
        w.set_bonds(shut=True)
    for _ in range(20):
        w.step()
    print("READY", mode, flush=True)
    t0, bad, n = time.time(), 0, 0
    ends = []
    while n < steps or (wait and not os.path.exists(wait)):
        r = w.step()
        bad += r["error"] != 0 or bool(r["overflow"])
        n += 1
        if n == steps:
            ends.append(time.time() - t0)
            parts = w.get_parts()
            dig = hashlib.md5(parts.tobytes() + w.get_field().tobytes() + (w.bonds().tobytes() if w.bond_on else b"")).hexdigest()[:16]
            print("%s: %.2f ms a step over %d steps, bad steps %d, alive %d, digest %s" % (mode, 1000 * ends[0] / steps, steps, bad, r["n_alive"], dig), flush=True)


if __name__ == "__main__":
    if sys.argv[2] == "pair":   # two worlds at once, the second loaded only when the first one runs
        me = [sys.executable, "-B", os.path.abspath(__file__), sys.argv[1], "on", sys.argv[3]]
        a = subprocess.Popen(me, stdout=subprocess.PIPE, text=True)
        assert "READY" in a.stdout.readline()
        b = subprocess.Popen(me, stdout=subprocess.PIPE, text=True)
        print("first ", a.stdout.read().strip())
        print("second", b.stdout.read().strip().replace("\n", " | "))
    else:
        one(sys.argv[1], sys.argv[2], int(sys.argv[3]))
