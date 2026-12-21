"""Impact study analysis: brains 0 vs 1, seeds 1-3. Prints a markdown table + the determinism cross-check.
Usage: python -B proofwork/impact_analyze.py  (from the repo root)."""
import csv
import os
import statistics as stx

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
SEEDS = (1, 2, 3)
SETTLED = 10000  # steady state starts after ~2 days (baseline report)


def rows(name):
    with open(os.path.join(ROOT, 'runs', name, 'log.csv'), newline='') as f:
        return list(csv.DictReader(f))


def summary(r):
    late = [x for x in r if int(x['t']) >= SETTLED]
    f = lambda k: [float(x[k]) for x in late]
    out = dict(
        alive=stx.mean(f('n_alive')),
        alive_sd=stx.pstdev(f('n_alive')),
        births=stx.mean(f('births')),
        crowds=stx.mean(f('crowd_squares')),
        busiest=stx.mean(f('max_on_square')),
        a0=float(r[-1]['a0_mean']),
        w0=float(r[-1]['w0_mean']),
        err=max(float(x['max_abs_error']) for x in r),
    )
    if 'split_share' in r[0]:
        out.update(split=stx.mean(f('split_share')), push=stx.mean(f('push_mean')), speed=stx.mean(f('speed_mean')))
    return out


def fmt(v):
    return '%.0f' % v if abs(v) >= 100 else '%.3f' % v


def main():
    res = {}
    for b in (0, 1):
        for s in SEEDS:
            name = 'impact_b%d_s%d' % (b, s)
            if os.path.exists(os.path.join(ROOT, 'runs', name, 'log.csv')):
                res[(b, s)] = summary(rows(name))
    keys = ['alive', 'alive_sd', 'births', 'crowds', 'busiest', 'a0', 'w0', 'err', 'split', 'push', 'speed']
    print('| metric (after step %d) | ' % SETTLED + ' | '.join('b%d s%d' % k for k in sorted(res)) + ' |')
    print('|---' * (len(res) + 1) + '|')
    for key in keys:
        cells = [fmt(res[k][key]) if key in res[k] else '-' for k in sorted(res)]
        print('| %s | %s |' % (key, ' | '.join(cells)))
    print()
    for key in ('alive', 'births', 'crowds', 'busiest', 'a0', 'w0'):
        a = [res[(0, s)][key] for s in SEEDS if (0, s) in res]
        c = [res[(1, s)][key] for s in SEEDS if (1, s) in res]
        if a and c:
            gap = min(abs(x - y) for x in a for y in c)
            sep = 'SEPARATED' if (max(a) < min(c) or max(c) < min(a)) else 'overlap'
            print('%-8s baseline %s..%s | brains %s..%s | %s (closest gap %s)' % (
                key, fmt(min(a)), fmt(max(a)), fmt(min(c)), fmt(max(c)), sep, fmt(gap)))
    print()
    for b in (0, 1):
        tl = os.path.join(ROOT, 'saves', 'impact_study', 'tl_b%d_s1' % b, 'frames.csv')
        name = 'impact_b%d_s1' % b
        if not (os.path.exists(tl) and (b, 1) in res):
            continue
        log = {int(x['t']): int(x['n_alive']) for x in rows(name)}
        with open(tl, newline='') as f:
            fr = [(int(x['t']), int(x['alive'])) for x in csv.DictReader(f)]
        both = [(t, a) for t, a in fr if t in log]
        bad = [(t, a, log[t]) for t, a in both if a != log[t]]
        print('DETERMINISM b%d s1: %d frames matched against the recorder, %d differ %s' % (
            b, len(both), len(bad), bad[:3]))


if __name__ == '__main__':
    main()
