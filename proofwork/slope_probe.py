"""slope_probe.py - Phase C S1 slope-scale probe (Claude, 12/11 PM). Reads year-end saves (no GPU, no sim run).

S1 = the food slope a creature feels: channel 0 of its 4 neighbour squares (+u, -u, +v, -v; the same nbr table the
GPU uses in p_move_death), du = f[+u] - f[-u], dv = f[+v] - f[-v] (raw u32 field units). A brain sense slot holds
-127..127, so S1 needs a scale: sense = clamp(d >> k, -127, 127) (a power-of-two shift, like the rest of the sim).
Question: which k keeps most real slopes un-clipped AND un-zeroed?
Prediction (before running): slopes span several powers of two; no-brain worlds (creatures climb the slope) sit on
gentler slopes than brain worlds; a single k exists where < 5% clip and < 30% round to 0.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', 'gpu')))
import globe_cpu as gc    # noqa: E402
import globe_geom         # noqa: E402

SAVES = os.path.normpath(os.path.join(HERE, '..', 'saves'))
RUNS = ['impact_b0_s1', 'impact_b0_s2', 'impact_b1_s1', 'impact_b1_s2', 'size_h16_s1', 'size_h48_s1']


def last_save(run):
    d = os.path.join(SAVES, run)
    files = sorted(f for f in os.listdir(d) if f.endswith('.kin'))
    return os.path.join(d, files[-1]) if files else None


def main():
    geoms = {}
    print('| run | step | alive | |d| p50 | p90 | p99 | max | today pull ((d*tg16)>>21) p50 / p99 |')
    print('|---|---|---|---|---|---|---|---|')
    allk = {}
    for run in RUNS:
        path = last_save(run)
        if path is None:
            print('| %s | no save |' % run)
            continue
        with np.load(path, allow_pickle=False) as z:
            st = json.loads(str(z['settings']))
            parts = z['parts']
            field = z['field']
            t = int(z['t'])
        p = gc.GlobeParams(**st)
        if p.N not in geoms:
            geoms[p.N] = globe_geom.build_geom(p.N)
        g = geoms[p.N]
        nbr = np.asarray(g['nbr'], np.int64)
        alive = parts[gc.ROW_ALIVE] == 1
        sq = (parts[gc.ROW_FACE].astype(np.int64) * p.N * p.N + (parts[gc.ROW_PU].astype(np.int64) >> 16) * p.N
              + (parts[gc.ROW_PV].astype(np.int64) >> 16))[alive]
        f0 = field[0].astype(np.int64)
        du = f0[nbr[sq, 0]] - f0[nbr[sq, 1]]
        dv = f0[nbr[sq, 2]] - f0[nbr[sq, 3]]
        d = np.abs(np.concatenate([du, dv]))
        pull = (d * p.tg16) >> 21
        q = np.percentile(d, [50, 90, 99])
        print('| %s | %d | %d | %d | %d | %d | %d | %d / %d |' % (run, t, alive.sum(), q[0], q[1], q[2], d.max(),
                                                               np.percentile(pull, 50), np.percentile(pull, 99)))
        for k in range(0, 40):
            s = d >> k
            allk.setdefault(k, []).append(((s > 127).mean(), (s == 0).mean()))
    print('\n| shift k | worst run: clipped at 127 | worst run: rounds to 0 |')
    print('|---|---|---|')
    for k in sorted(allk):
        clip = max(a for a, _ in allk[k])
        zero = max(b for _, b in allk[k])
        if clip < 0.5 and zero < 0.95:
            print('| %d | %.1f%% | %.1f%% |' % (k, 100 * clip, 100 * zero))


if __name__ == '__main__':
    main()
