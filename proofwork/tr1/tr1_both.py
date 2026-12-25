# tr1_both.py -- planted-bug proof: runs test_terrain and test_terrain2, prints TR1 BOTH OK only if both pass.
import subprocess
import sys

for name, ok in (("test_terrain2.py", "TERRAIN2 OK"), ("test_terrain.py", "TERRAIN OK")):
    r = subprocess.run([sys.executable, "-B", name], capture_output=True, text=True)
    out = r.stdout + r.stderr
    if r.returncode != 0 or ok not in out:
        print("\n".join(x for x in out.splitlines() if x.startswith("FAIL")) or "FAIL " + out[-300:])
        sys.exit(1)
print("TR1 BOTH OK")
