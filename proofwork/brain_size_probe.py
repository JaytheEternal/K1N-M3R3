"""brain_size_probe.py - short probe for the brain-size study (Claude, 12/11).

One brain size per process (clean VRAM reading): the Owner world (N=128, F=4, sun 6000, cap 450,000, start 5, seed 1),
brains ON at --H, 1,200 steps. Speed = steps 1,000-1,200 (the population has settled by then). VRAM = this process's
dedicated GPU memory from the Windows counter. Prints ONE line: PROBE H=.. alive=.. steps_per_s=.. vram_GB=.. table_GiB=..
"""
import argparse
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', 'gpu')))
import globe_cpu as gc   # noqa: E402
import savegame          # noqa: E402
import brain             # noqa: E402


def proc_vram_gb():
    cmd = ("$s = (Get-Counter '\\GPU Process Memory(pid_" + str(os.getpid()) + "_*)\\Dedicated Usage')"
           ".CounterSamples | Measure-Object CookedValue -Sum; [math]::Round($s.Sum / 1GB, 2)")
    out = subprocess.run(['powershell', '-NoProfile', '-Command', cmd], capture_output=True, text=True)
    return out.stdout.strip() or 'n/a'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--H', type=int, required=True)
    ap.add_argument('--steps', type=int, default=1200)
    ap.add_argument('--timed', type=int, default=200)
    a = ap.parse_args()
    p = gc.GlobeParams(N=128, F=4, n0=5, capacity=450000, seed=1, sun_total=6000.0, brains=1, brain_H=a.H)
    world = savegame.make('gpu', p)
    for _ in range(a.steps - a.timed):
        world.step()
    t0 = time.time()
    for _ in range(a.timed):
        L = world.step()
    sps = a.timed / (time.time() - t0)
    table = brain.layout(a.H)['BW'] * 4 * 450000 / 2 ** 30
    print(f"PROBE H={a.H} alive={int(L['alive']) if 'alive' in L else 'n/a'} steps_per_s={sps:.1f} "
          f"vram_GB={proc_vram_gb()} table_GiB={table:.2f}", flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
