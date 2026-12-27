# guard_run.py -- run one command, stop it (and its children) when free memory gets low, and say the lowest free memory seen.
# Usage: python -B proofwork/guard_run.py [--floor GB] [--limit SECONDS] -- command ...   (exit 97 = stopped by the guard)
import argparse
import ctypes
import subprocess
import sys
import time


class Mem(ctypes.Structure):
    _fields_ = [("n", ctypes.c_uint32), ("load", ctypes.c_uint32)] + [
        (k, ctypes.c_uint64) for k in ("total", "free", "tpage", "fpage", "tvirt", "fvirt", "ext")]


def free_gb():
    m = Mem()
    m.n = ctypes.sizeof(m)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.free / 2 ** 30


ap = argparse.ArgumentParser()
ap.add_argument("--floor", type=float, default=2.5)
ap.add_argument("--limit", type=float, default=900)
ap.add_argument("cmd", nargs=argparse.REMAINDER)
a = ap.parse_args()
cmd = a.cmd[1:] if a.cmd[:1] == ["--"] else a.cmd
start = low = free_gb()
if start < a.floor + 1:
    print("GUARD not started: only %.1f GB free" % start)
    raise SystemExit(97)
t0 = time.time()
p = subprocess.Popen(cmd)
why = ""
while p.poll() is None:
    time.sleep(0.25)
    f = free_gb()
    low = min(low, f)
    if f < a.floor or time.time() - t0 > a.limit:
        why = "free memory %.1f GB" % f if f < a.floor else "time limit"
        subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True)
        p.wait()
        break
print("GUARD %s%.0f s, free memory %.1f GB at the start, lowest %.1f GB" % ("STOPPED (" + why + "), " if why else "", time.time() - t0, start, low))
raise SystemExit(97 if why else p.returncode)
