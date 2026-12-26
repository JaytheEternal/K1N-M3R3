# side_by_side.py -- are two worlds at once faster than one after the other, and is each the same world as alone?
# Runs mixed seeds 1 and 7 on the natural map: each alone, then both together. Usage: side_by_side.py [days]
import os
import subprocess
import sys
import threading
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GPU, RUNS = os.path.join(HERE, "..", "gpu"), os.path.join(HERE, "..", "runs")
OUT = os.path.join(RUNS, "side-by-side")
DAYS = sys.argv[1] if len(sys.argv) > 1 else "3"
WATCH = ("$o = Get-CimInstance Win32_OperatingSystem; $g = (Get-Counter '\\GPU Adapter Memory(*)\\Dedicated Usage')"
         ".CounterSamples | Measure-Object CookedValue -Maximum; '{0} {1} {2}' -f ($o.FreePhysicalMemory/1MB),"
         " ($o.FreeVirtualMemory/1MB), ($g.Maximum/1GB)")


def start(folder, seed):
    out = os.path.join(OUT, folder)
    os.makedirs(out, exist_ok=True)
    log = open(os.path.join(out, "s%d.log" % seed), "w")
    return subprocess.Popen([sys.executable, "-B", "bp_terrain.py", "--start", "../runs/size-s%d/fixed-world.npz" % seed,
                             "--arm", "nat", "--days", DAYS, "--out", os.path.abspath(out), "--name", "s%d" % seed],
                            cwd=GPU, stdout=log, stderr=log)


def timed(folder, seeds):
    low, stop = [], threading.Event()

    def watch():
        while not stop.is_set():
            r = subprocess.run(["powershell", "-NoProfile", "-Command", WATCH], capture_output=True, text=True)
            try:
                low.append([float(x) for x in r.stdout.split()])
            except ValueError:
                pass
            stop.wait(5)
    th = threading.Thread(target=watch)
    th.start()
    t0 = time.time()
    failed = []
    procs, ends = [start(folder, s) for s in seeds], {}
    while len(ends) < len(procs):
        for s, p in zip(seeds, procs):
            if s not in ends and p.poll() is not None:
                ends[s] = time.time() - t0
                if p.returncode:
                    failed.append(s)
        time.sleep(0.5)
    stop.set()
    th.join()
    if failed:
        sys.exit("%s: seeds %s failed, see the logs in %s" % (folder, failed, OUT))
    a = np.array([x for x in low if len(x) == 3] or [[np.nan] * 3])
    for s in seeds:   # the simulated days only: from the first look to the last row of the table
        o = os.path.join(OUT, folder, "s%d" % s)
        loop = os.path.getmtime(o + ".csv") - os.path.getmtime(o + "-fam.npz")
        print("%-6s seed %d: %.0f s in all, %.0f s for the days themselves" % (folder, s, ends[s], loop), flush=True)
    print("%-6s least free memory %.1f GB (with page file %.1f), most graphics memory in use %.1f GB" % (
        folder, a[:, 0].min(), a[:, 1].min(), a[:, 2].max()), flush=True)
    return max(ends.values())


def same(seed):
    a, b = (os.path.join(OUT, f, "s%d" % seed) for f in ("alone", "both"))
    with np.load(a + "-world.npz", allow_pickle=True) as x, np.load(b + "-world.npz", allow_pickle=True) as y:
        bad = sorted(set(x.files) ^ set(y.files)) + [k for k in x.files if k in y.files and (x[k].dtype != y[k].dtype or not np.array_equal(x[k], y[k]))]
        n = len(x.files)
    for end in (".csv", "-days.csv", "-fams.csv", "-film.bin"):
        with open(a + end, "rb") as f, open(b + end, "rb") as g:
            bad += [] if f.read() == g.read() else [end]
    print("seed %d: %d arrays, tables and film %s" % (seed, n, "IDENTICAL" if not bad else "DIFFERENT: %s" % bad))
    return not bad


if __name__ == "__main__":
    if os.path.exists(OUT):
        sys.exit("remove %s first: finished runs would be skipped" % OUT)
    for s in (1, 7):   # both start files are in the disk cache before the clock starts
        with open(os.path.join(RUNS, "size-s%d" % s, "fixed-world.npz"), "rb") as fh:
            while fh.read(1 << 24):
                pass
    one = timed("alone", [1]) + timed("alone", [7])
    two = timed("both", [1, 7])
    print("one after the other %.0f s, together %.0f s: %.2f times as many worlds per hour" % (one, two, one / two))
    sys.exit(0 if same(1) & same(7) else 1)
