"""Spec CF1 planted bugs (B1-B8 from the spec, B5b + B9-B10 Claude). Run: python -B proofwork/cf1_plant.py [B1 ...]
Each: replace text that occurs exactly once, run test_cf1.py, restore the original bytes (finally)."""
import os, subprocess, sys
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gpu")
BUGS = [
 ("B1", "globe_colors.py", "np.uint64(0x9E3779B9)) >> np.uint64(8)", "np.uint64(0)) >> np.uint64(8)"),
 ("B2", "paint_globe.wgsl", "fam_hue(fam[k])", "fam_hue(k)"),
 ("B3", "paint_globe.wgsl", "0x9E3779B9u) >> 8u)", "0x9E3779B9u) >> 9u)"),
 ("B4", "globe_gpu.py", "if overflow and self.overflow_at is None:", "if overflow:"),
 ("B5", "globe_gpu.py", "        self.overflow_at = None   # spec CF1 G1: step of the FIRST", "        pass   # B5 # spec CF1 G1: step of the FIRST"),
 ("B5b", "globe_gpu.py", "        self.overflow_at = None   # spec CF1 G1: step of the FIRST", "        self.overflow_at = getattr(self, 'overflow_at', None)   # B5b: reset keeps it # spec CF1 G1: step of the FIRST"),
 ("B6", "viewer.py", "        if L.get(\"overflow\"):   # spec CF1 G3: stop at once, show the banner\r\n            self.paused = True", "        if L.get(\"overflow\"):   # spec CF1 G3: stop at once, show the banner\r\n            pass"),
 ("B7", "baseline_run.py", "raise SystemExit(5)", "raise SystemExit(0)"),
 ("B8", "globe_gpu.py", "max(1, int(self.get_field().max()), emax)", "max(1, int(self.get_field().max()))"),
 ("B9", "viewer.py", "        self.overflow_cpu = None           # spec CF1 G3: a new world", "        pass                               # B9: a new world"),
 ("B10", "viewer.py", "                    if self.paused:   # spec CF1 G3: an overflow paused", "                    if False:   # B10: an overflow paused"),
]
only = sys.argv[1:]
res = []
for name, fn, old, new in BUGS:
    if only and name not in only: continue
    path = os.path.join(G, fn)
    orig = open(path, "rb").read()
    s = orig.decode("utf-8")
    n = s.count(old)
    if n != 1:
        res.append((name, f"PLANT FAILED: text found {n} times")); continue
    try:
        open(path, "wb").write(s.replace(old, new).encode("utf-8"))
        r = subprocess.run([sys.executable, "-B", "test_cf1.py"], cwd=G, capture_output=True, text=True, timeout=900)
        fails = [l for l in r.stdout.splitlines() if l.startswith("FAIL")]
        res.append((name, ("CAUGHT" if r.returncode != 0 else "MISSED") + " | " + " ; ".join(f[:110] for f in fails)))
    finally:
        open(path, "wb").write(orig)
    assert open(path, "rb").read() == orig, f"{fn} NOT RESTORED"
for name, what in res: print(name, what)
