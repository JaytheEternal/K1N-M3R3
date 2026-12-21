"""Spec FP1 part E1 planted bugs (Claude, 12/13). Run: python -B proofwork/fp1e_plant.py [Q1 ...]
Same harness as fp1s_plant.py, against test_fp1e.py."""
import hashlib
import os
import subprocess
import sys

G = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gpu")
W = "particles_globe.wgsl"
BUGS = [
    ("Q1 trim gives too much", W, "if (gr > room) {\r\n                    gr = room;",
     "if (gr > room) {\r\n                    gr = room + room / 2lu;"),
    ("Q2 room never shrinks", W, "                room = room - gr;", "                room = room;"),
    ("Q3 cap ignored", W, "if (PP.ecap_q != 0u) {   // spec FP1 E1", "if (false) {   // spec FP1 E1"),
    ("Q4 cap sent doubled", "globe_gpu.py", "self.n_sense, self.ecap_q, 0, 0],", "self.n_sense, self.ecap_q * 2, 0, 0],"),
    ("Q5 trim runs when off", W, "if (PP.ecap_q != 0u) {   // spec FP1 E1", "if (true) {   // spec FP1 E1"),
    ("Q6 CPU world accepts a cap", "globe_cpu.py", "\r\n                or p.energy_cap != 0.0):", "):"),
    ("Q7 bad caps accepted", "globe_gpu.py", "not 1.0 <= p.energy_cap <= 64.0", "False"),
]
only = sys.argv[1:]
res = []
for name, fn, old, new in BUGS:
    if only and name.split()[0] not in only:
        continue
    path = os.path.join(G, fn)
    orig = open(path, "rb").read()
    md5 = hashlib.md5(orig).hexdigest()
    s = orig.decode("utf-8")
    n = s.count(old)
    if n != 1:
        res.append((name, f"PLANT FAILED: text found {n} times"))
        continue
    try:
        open(path, "wb").write(s.replace(old, new).encode("utf-8"))
        r = subprocess.run([sys.executable, "-B", "test_fp1e.py"], cwd=G, capture_output=True, text=True, timeout=1800)
        out = (r.stdout + r.stderr).strip().splitlines()
        fails = [ln for ln in out if ln.startswith("FAIL")]
        if fails:
            res.append((name, "CAUGHT " + fails[0][:150]))
        elif r.returncode != 0:
            res.append((name, "CAUGHT (crash) " + (out[-1][:150] if out else "")))
        else:
            res.append((name, "MISSED " + (out[-1] if out else "")))
    finally:
        open(path, "wb").write(orig)
        assert hashlib.md5(open(path, "rb").read()).hexdigest() == md5, f"{fn} NOT RESTORED"
    print(res[-1][0], "->", res[-1][1], flush=True)
caught = sum(1 for _, v in res if v.startswith("CAUGHT"))
print(f"PLANTED {caught}/{len(res)} caught; all files restored (md5)")
