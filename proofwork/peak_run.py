# peak_run.py -- run one Python script in this process and print the most memory it held. Windows only.
# Usage: python -B proofwork/peak_run.py SCRIPT [ARGS]
import atexit
import ctypes
import os
import runpy
import sys
from ctypes import wintypes


class Counters(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
        (k, ctypes.c_size_t) for k in ("peak_ram", "ram", "a", "b", "c", "d", "committed", "peak_committed")]


def say():
    m = Counters()
    m.cb = ctypes.sizeof(m)
    info = ctypes.WinDLL("psapi").GetProcessMemoryInfo
    info.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    here = ctypes.WinDLL("kernel32").GetCurrentProcess
    here.restype = wintypes.HANDLE
    ok = info(here(), ctypes.byref(m), m.cb)
    print("PEAK %s: %.1f GB in memory, %.1f GB reserved" % (os.path.basename(sys.argv[0]), m.peak_ram / 2 ** 30, m.peak_committed / 2 ** 30) if ok else "PEAK unknown", flush=True)


atexit.register(say)
sys.argv = sys.argv[1:]
sys.path[0] = os.path.dirname(os.path.abspath(sys.argv[0]))
runpy.run_path(sys.argv[0], run_name="__main__")
