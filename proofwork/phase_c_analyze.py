"""Phase C analysis (spec-S1 section G + PRE-RUN AMENDMENTS 12/12 6:40 PM): S1-H64, S1-H96, S0-H64 (all brain_gain 90),
seeds 1-3, one sim year each. Claude, 12/12.
  P1 agreement: from each save (days 4, 8, 12): load on the GPU, step once; senses computed offline from the parts
     before + channel 0 after (check E2's formula, also for the S0 control whose brains never see them); among alive
     creatures with sense != 0, the share whose output 0 (u) / output 1 (v) has the SAME sign (output 0 = not agree).
  P2 births per creature per day (stand-in for food eaten), averaged after step 10,000; a0 (food held) as 2nd view.
  P3 no die-off (alive never under 50% of its settled mean), ledger error 0.
Usage (repo root): python -B proofwork/phase_c_analyze.py [--logs-only]   -> markdown tables on stdout."""
import csv
import glob
import os
import statistics as stx
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
GPU = os.path.join(ROOT, 'gpu')
SEEDS = (1, 2, 3)
ARMS = (('S1-H64', 'c_s1_h64'), ('S1-H96', 'c_s1_h96'), ('S0-H64', 'c_s0_h64'))
SETTLED = 10000


def log_summary(name):
    path = os.path.join(ROOT, 'runs', name, 'log.csv')
    if not os.path.exists(path):
        return None
    with open(path, newline='') as f:
        r = list(csv.DictReader(f))
    late = [x for x in r if int(x['t']) >= SETTLED]
    if len(late) < 2:
        return None
    every = int(late[1]['t']) - int(late[0]['t'])
    day_rows = 4300 / every
    alive = [float(x['n_alive']) for x in late]
    bpcd = stx.mean(float(x['births']) / max(1.0, float(x['n_alive'])) * day_rows for x in late)
    return dict(t=int(r[-1]['t']), alive=stx.mean(alive), min_alive=min(alive), bpcd=bpcd,
                a0=stx.mean(float(x['a0_mean']) for x in late), push=stx.mean(float(x['push_mean']) for x in late),
                speed=stx.mean(float(x['speed_mean']) for x in late),
                err=max(float(x['max_abs_error']) for x in r))


def agreement(save_path):
    """(agree_u, n_u, agree_v, n_v) for one save, measured over one GPU step."""
    sys.path.insert(0, GPU)
    import numpy as np
    import globe_cpu as gc
    import savegame
    g, _ = savegame.load(save_path, 'gpu')
    p = g.p
    P = g.get_parts().astype(np.int64)
    g.step()
    f0 = g.get_field()[0].astype(np.int64)
    OUT = np.frombuffer(g.device.queue.read_buffer(g.brains.OUT), np.int32).reshape(p.capacity, 8)
    nbr = g.geom['nbr'].reshape(-1).astype(np.int64)
    N = p.N
    al = P[gc.ROW_ALIVE] == 1
    sq = P[gc.ROW_FACE] * N * N + (P[gc.ROW_PU] >> 16) * N + (P[gc.ROW_PV] >> 16)
    res = []
    for col, a, b in ((0, 0, 1), (1, 2, 3)):
        d = f0[nbr[sq * 4 + a]] - f0[nbr[sq * 4 + b]]
        s = np.sign(d) * np.minimum(127, np.abs(d) >> 10)
        if p.brain_senses == 1:   # self-check (can fail): the offline sense == what the GPU fed the brains
            X = np.frombuffer(g.device.queue.read_buffer(g.brains.X), np.int32).reshape(p.capacity, 64)
            assert np.array_equal(X[al, col + 1], s[al]), 'offline sense differs from the GPU senses: ' + save_path
        m = al & (s != 0)
        o = OUT[:, col].astype(np.int64)
        res += [int((m & (np.sign(o) == np.sign(s))).sum()), int(m.sum())]
    del g
    return tuple(res)


def eaten_summary(name):
    """spec RF1: food eaten per creature per day (food units = quanta / 2**20), mean of rows after step 10,000."""
    path = os.path.join(ROOT, 'runs', name, 'eaten.csv')
    if not os.path.exists(path):
        return None
    with open(path, newline='') as f:
        late = [x for x in csv.DictReader(f) if int(x['t']) >= SETTLED]
    if not late:
        return None
    return stx.mean(int(x['eaten_q']) / 2 ** 20 / max(1, int(x['n_alive'])) * 4300 / int(x['steps']) for x in late)


def determinism(name):
    """The re-run (cr_) must write the same log.csv as the first run (c_), byte for byte."""
    a = os.path.join(ROOT, 'runs', name, 'log.csv')
    b = os.path.join(ROOT, 'runs', 'cr_' + name[2:], 'log.csv')
    if not (os.path.exists(a) and os.path.exists(b)):
        return 'not run'
    da, db = open(a, 'rb').read(), open(b, 'rb').read()
    if da == db:
        return 'IDENTICAL'
    if len(db) < len(da) and da.startswith(db[:db.rfind(b'\n') + 1]):
        return 'running (matches so far)'
    return 'DIFFERENT'


def spread(vals):
    return max(vals) - min(vals) if vals else float('nan')


def main():
    logs_only = '--logs-only' in sys.argv
    print('## P2 + P3: one year each, averages after step 10,000\n')
    print('| arm | seed | steps | alive | min alive | births / creature / day | food held a0 | push | speed | max ledger error |')
    print('|---|---|---|---|---|---|---|---|---|---|')
    per_arm = {}
    for label, pre in ARMS:
        for s in SEEDS:
            m = log_summary(f'{pre}_s{s}')
            if m is None:
                print(f'| {label} | {s} | (no run) | | | | | | | |')
                continue
            per_arm.setdefault(label, []).append(m)
            print(f"| {label} | {s} | {m['t']} | {m['alive']:.0f} | {m['min_alive']:.0f} | {m['bpcd']:.4f} | "
                  f"{m['a0']:.3f} | {m['push']:.4f} | {m['speed']:.4f} | {m['err']:.0f} |")
    print('\n| arm | runs | births / creature / day mean | seed spread (max-min) | die-off (min < 50% of mean) | ledger error |')
    print('|---|---|---|---|---|---|')
    for label, ms in per_arm.items():
        b = [m['bpcd'] for m in ms]
        die = any(m['min_alive'] < 0.5 * m['alive'] for m in ms)
        print(f"| {label} | {len(ms)} | {stx.mean(b):.4f} | {spread(b):.4f} | {'YES' if die else 'no'} | "
              f"{max(m['err'] for m in ms):.0f} |")
    print('\n## P2 direct (spec RF1, re-run cr_*): food eaten per creature per day + determinism vs the first run\n')
    print('| arm | seed | food eaten / creature / day | re-run log.csv vs first run |')
    print('|---|---|---|---|')
    food = {}
    for label, pre in ARMS:
        for s in SEEDS:
            e = eaten_summary(f'cr_{pre[2:]}_s{s}')
            if e is not None:
                food.setdefault(label, []).append(e)
            print(f"| {label} | {s} | {'(not run)' if e is None else '%.3f' % e} | {determinism(f'{pre}_s{s}')} |")
    print('\n| arm | runs | food eaten / creature / day mean | seed spread (max-min) |')
    print('|---|---|---|---|')
    for label, v in food.items():
        print(f'| {label} | {len(v)} | {stx.mean(v):.3f} | {spread(v):.3f} |')
    if logs_only:
        return
    print('\n## P1: does the push follow the slope? (share of alive creatures with a non-zero sense whose output has the same sign)\n')
    print('| arm | seed | day | u agree | v agree | creatures counted (u) |')
    print('|---|---|---|---|---|---|')
    day_tab = {}
    for label, pre in ARMS:
        for s in SEEDS:
            for path in sorted(glob.glob(os.path.join(ROOT, 'saves', f'{pre}_s{s}', 'baseline_step*.kin'))):
                t = int(os.path.basename(path)[13:19])
                au, nu, av, nv = agreement(path)
                day = t // 4300
                ru, rv = au / max(1, nu), av / max(1, nv)
                day_tab.setdefault((label, day), []).append((ru, rv))
                print(f'| {label} | {s} | {day} | {100 * ru:.1f}% | {100 * rv:.1f}% | {nu} |', flush=True)
    print('\n| arm | day | u agree mean (3 seeds) | v agree mean | lowest seed (u, v) |')
    print('|---|---|---|---|---|')
    for (label, day), v in sorted(day_tab.items()):
        print(f'| {label} | {day} | {100 * stx.mean(x[0] for x in v):.1f}% | {100 * stx.mean(x[1] for x in v):.1f}% | '
              f'{100 * min(x[0] for x in v):.1f}%, {100 * min(x[1] for x in v):.1f}% |')


if __name__ == '__main__':
    main()
