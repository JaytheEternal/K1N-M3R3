"""Spec FP1 part S planted bugs (Claude, 12/13). Run: python -B proofwork/fp1s_plant.py [P1 ...]
Each: replace text that occurs exactly once, run test_fp1s.py, restore the original bytes (finally), check the md5."""
import hashlib
import os
import subprocess
import sys

G = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gpu")
W = "particles_globe.wgsl"
BUGS = [
    ("P1 v slope reads the u axis", W, "let d0 = (flags & 1u) * 2u;", "let d0 = 0u;"),
    ("P2 scramble salt off by one", W, "scramble(slope_sense(d, row.y), flags, row.z, i)",
     "scramble(slope_sense(d, row.y), flags, row.z + 1u, i)"),
    ("P3 relative slope divisor +1", W, "(d * u2i(scale)) / (here + u2i(flr))", "(d * u2i(scale)) / (here + u2i(flr) + 1li)"),
    ("P4 relative slope low cap -128", W, "if (m < -127li) {\r\n        m = -127li;", "if (m < -128li) {\r\n        m = -128li;"),
    ("P5 dead slots sense too", W, "} else if (alive) {", "} else {"),
    ("P6 weather multiplier ignored", "field_globe.wgsl", "light = (light * u64(lm[sq])) >> 16u;",
     "light = (light * 65536lu) >> 16u;"),
    ("P6b multiplier never below 1.0", "field_globe.wgsl", "light = (light * u64(lm[sq])) >> 16u;",
     "light = (light * u64(max(lm[sq], 65536u))) >> 16u;"),   # P6 crashes (unused binding); P6b must be CAUGHT by T4
    ("P7 level cap 255", W, ">> row.y, 127lu)", ">> row.y, 255lu)"),
    ("P8 energy halved", W, "u64(parts[ix(ROW_E, i)]) * u64(row.y)", "u64(parts[ix(ROW_E, i)] / 2u) * u64(row.y)"),
    ("P9 parser allows a slot twice", "senses.py", "        if slot in seen:", "        if False:"),
    ("P10 default rows lose the scramble", "senses.py", "sc = 1 if p.brain_senses == 2 else 0", "sc = 0"),
    ("P11 CPU world accepts a table", "globe_cpu.py", " or p.brain_table != \"\"):", "):"),
    ("P12 light layer code wrong", W, "if (layer == 32u) {", "if (layer == 33u) {"),
    ("P13 noise ignores the row salt", W, "let r = i32(h3(i, row.z) % 255u) - 127;", "let r = i32(h3(i, 9u) % 255u) - 127;"),
    ("P14 rows not sent to the GPU", "globe_gpu.py", "self.n_sense, 0, 0, 0],", "0, 0, 0, 0],"),
    ("P15 sunlight layer before clouds", "field_globe.wgsl",
     "            light = (light * u64(lm[sq])) >> 16u;   // spec FP1 D9: exact when lm = 65536 (light < 2^48)\r\n        }\r\n        lt[sq] = u32(min(light, U32_MAX));",
     "            lt[sq] = u32(min(light, U32_MAX));\r\n            light = (light * u64(lm[sq])) >> 16u;\r\n        }"),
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
        r = subprocess.run([sys.executable, "-B", "test_fp1s.py"], cwd=G, capture_output=True, text=True, timeout=1800)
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
