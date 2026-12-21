"""LS1 planted bugs (Claude, 12/13): plant one bug, run the proof(s) that should catch it, restore. Prints CAUGHT/MISSED.
  python -B proofwork/ls1_plant.py [first_index]   (from the worktree root; files are restored even on Ctrl+C)"""
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GPU = os.path.join(ROOT, "gpu")
FAM, BS = "test_family.py", "test_brain_settings.py"

BUGS = [  # (name, file, old, new, proofs)
    ("child gets parent's slot number", "particles_globe.wgsl", "fam[j] = fam[i];", "fam[j] = i;", [FAM]),
    ("parent gets child's ID", "particles_globe.wgsl", "fam[j] = fam[i];", "fam[i] = fam[j];", [FAM]),
    ("ID copied only with brains", "particles_globe.wgsl", "fam[j] = fam[i];",
     "if (PP.brains != 0u) { fam[j] = fam[i]; }", [FAM]),
    ("reset keeps old IDs", "globe_gpu.py", "        self.queue.write_buffer(self.fam_buf, 0, fam)\n",
     "        if not getattr(self, '_famset', False):\n            self.queue.write_buffer(self.fam_buf, 0, fam)\n"
     "            self._famset = True\n", [FAM]),
    ("n_split / n_free swapped", "globe_gpu.py", '"n_split": _ns,', '"n_split": _nf,', [FAM]),
    ("save order reversed", "savegame.py", 'extra["fam"] = world.family()[np.flatnonzero(parts[gc.ROW_ALIVE] == 1)]',
     'extra["fam"] = world.family()[np.flatnonzero(parts[gc.ROW_ALIVE] == 1)[::-1]]', [FAM]),
    ("no length check", "savegame.py", "if fam.ndim != 1 or fam.size != alive.size:", "if False:", [FAM]),
    ("old save -> NO_FAMILY", "savegame.py", "arr[alive] = alive.astype(np.uint32)", "pass", [FAM]),
    ("rewind skips set_family", "rewind.py", "        if fam is not None:   # spec LS1 F3",
     "        if False:   # spec LS1 F3", [FAM]),
    ("ties pick largest", "baseline_run.py", "int(np.argmax(c))", "int(c.size - 1 - np.argmax(c[::-1]))", [FAM]),
    ("blocked not reset per row", "baseline_run.py", "                    blocked = 0\n", "", [FAM]),
    ("noise rounds (+63)", "particles_globe.wgsl", "(r * i32(PP.noise)) / 127", "(r * i32(PP.noise) + 63) / 127", [BS]),
    ("scramble never flips", "particles_globe.wgsl", "if ((h3(i, 300u) & 1u) == 1u) {", "if ((h3(i, 300u) & 1u) == 2u) {",
     [BS]),
    ("u/v share stream 300", "particles_globe.wgsl", "if ((h3(i, 301u) & 1u) == 1u) {",
     "if ((h3(i, 300u) & 1u) == 1u) {", [BS]),
    ("shift ignored (>> 10u)", "particles_globe.wgsl", "m = m >> PP.shift;", "m = m >> 10u;", [BS]),
    ("const only for alive", "particles_globe.wgsl", "        bx[i * 64u + 3u] = bitcast<u32>(i32(PP.konst));",
     "        if (is_alive(i)) { bx[i * 64u + 3u] = bitcast<u32>(i32(PP.konst)); }", [BS]),
    ("rounding on hidden layer only", "brain.wgsl", "OUT[k * O + j] = bitcast<u32>(act(acc));",
     "OUT[k * O + j] = bitcast<u32>(clamp(acc >> SHIFT, -127, 127));", [BS]),
    ("CPU rounding ignores rnd", "brain.py", "r = 256 if self.rnd == 1 else 0", "r = 0", [BS]),
    ("CPU guard misses const", "globe_cpu.py", "or p.brain_const != 0\n", "\n", [BS]),
]


def swap(path, old, new):
    b = open(path, "rb").read()
    crlf = b"\r\n" in b
    s = b.decode("utf-8")
    if crlf:
        old, new = old.replace("\n", "\r\n"), new.replace("\n", "\r\n")
    assert s.count(old) == 1, f"bug anchor found {s.count(old)}x in {path}: {old!r}"
    open(path, "wb").write(s.replace(old, new).encode("utf-8"))


def main():
    first = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    missed = []
    for n, (name, f, old, new, proofs) in enumerate(BUGS):
        if n < first:
            continue
        path = os.path.join(GPU, f)
        bak = path + ".plantbak"
        shutil.copyfile(path, bak)
        t0 = time.time()
        try:
            swap(path, old, new)
            caught = []
            for pf in proofs:
                r = subprocess.run([sys.executable, "-B", pf], cwd=GPU, capture_output=True, text=True, timeout=900)
                fails = [ln for ln in (r.stdout + r.stderr).splitlines() if ln.startswith("FAIL") or "Error" in ln]
                if r.returncode != 0:
                    caught.append(f"{pf}: {fails[0][:110] if fails else 'exit ' + str(r.returncode)}")
        finally:
            shutil.copyfile(bak, path)
            os.remove(bak)
        tag = "CAUGHT" if caught else "MISSED"
        if not caught:
            missed.append(name)
        print(f"{n + 1:2d} {tag} {name} ({time.time() - t0:.0f} s){' | ' + caught[0] if caught else ''}", flush=True)
    print(f"PLANTED {len(BUGS) - first - len(missed)}/{len(BUGS) - first} caught; missed: {missed}")


if __name__ == "__main__":
    main()
