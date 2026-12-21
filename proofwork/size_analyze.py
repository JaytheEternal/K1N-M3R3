"""Brain-size study phase A analysis: baseline (no brains) vs S0 brains H16/H32/H48/H64, seeds 1-3, one year each.
Reuses impact_analyze.summary (averages after step 10,000). Usage: python -B proofwork/size_analyze.py (repo root)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import impact_analyze as ia   # noqa: E402

GROUPS = [('none', 'impact_b0_s%d'), ('H16', 'size_h16_s%d'), ('H32', 'size_h32_s%d'), ('H48', 'size_h48_s%d'),
          ('H64', 'impact_b1_s%d')]
KEYS = ['alive', 'births', 'crowds', 'busiest', 'a0', 'w0', 'err', 'split', 'push', 'speed']


def main():
    res = {}
    for g, pat in GROUPS:
        res[g] = [ia.summary(ia.rows(pat % s)) for s in ia.SEEDS]
    print('| after step %d (seeds 1 / 2 / 3) | ' % ia.SETTLED + ' | '.join(g for g, _ in GROUPS) + ' |')
    print('|---' * (len(GROUPS) + 1) + '|')
    for k in KEYS:
        cells = []
        for g, _ in GROUPS:
            vals = [r[k] for r in res[g] if k in r]
            cells.append(' / '.join(ia.fmt(v) for v in vals) if vals else '-')
        print('| %s | %s |' % (k, ' | '.join(cells)))
    print()

    def sep(a, b):
        return max(a) < min(b) or max(b) < min(a)

    print('P2: each brain size vs no brains (SEPARATED = every seed of one outside the range of the other)')
    for g, _ in GROUPS[1:]:
        line = []
        for k in ('alive', 'births', 'crowds', 'busiest'):
            a = [r[k] for r in res['none']]
            b = [r[k] for r in res[g]]
            line.append('%s %s' % (k, 'SEP' if sep(a, b) else 'overlap'))
        print('  %s: %s' % (g, ', '.join(line)))
    print()
    print('P3: brain sizes against each other (SEP = the two sizes never overlap across seeds)')
    names = [g for g, _ in GROUPS[1:]]
    for k in ('alive', 'births', 'busiest', 'a0', 'w0', 'split', 'push', 'speed'):
        pairs = []
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                a = [r[k] for r in res[names[i]]]
                b = [r[k] for r in res[names[j]]]
                if sep(a, b):
                    pairs.append('%s-%s' % (names[i], names[j]))
        means = ' '.join('%s=%s' % (g, ia.fmt(sum(r[k] for r in res[g]) / 3.0)) for g in names)
        print('  %-7s means %s | separated pairs: %s' % (k, means, ', '.join(pairs) if pairs else 'none'))


if __name__ == '__main__':
    main()
