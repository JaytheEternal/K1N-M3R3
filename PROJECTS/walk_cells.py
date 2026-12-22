# Persistence test (consult 23): every arm next to the F5 / F5-DIAG arms, seeds 1 and 7. Day 1 and day 4 means = rows
# grouped by 24 x 179 steps, row 0 left out. Usage: python -B PROJECTS/walk_cells.py
import csv, os
import numpy as np
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'runs')
C = [('hz0 push+gate', 'f5-s%d/hz0'), ('hz0 none+split_q', 'f5diag-s%d/pull_nogate_hz0'), ('hz0 persist', 'walk-s%d/persist_hz0'),
     ('hz0 noise', 'walk-s%d/noise_hz0'), ('hz0 noisec', 'walk-s%d/noisec_hz0'), ('hz0 drift', 'walk-s%d/drift_hz0'),
     ('1/4 push scr', 'f5-s%d/scr16384'), ('1/4 none+gate', 'f5diag-s%d/pull_gate'), ('1/4 persist', 'walk-s%d/persist_hz4'),
     ('1/4 noise', 'walk-s%d/noise_hz4'), ('1/4 drift', 'walk-s%d/drift_hz4')]
print('%-17s s  inv   g0%%   g1%%   g2%%   g3%% | g3 k at row 1, day 1..4      | food/g3 d1 d4 (M) | deaths/g3 d1 d4 | births/g3 d1 d4 | spd2 d1 | own d1' % 'arm')
for c, p in C:
    for s in (1, 7):
        r = list(csv.DictReader(open(os.path.join(B, p % s + '.csv'))))
        f = lambda k: np.array([float(x[k]) for x in r])
        n3 = f('n_g3')
        def m(k, a, b):
            x = f(k)[a:b][n3[a:b] > 0] / n3[a:b][n3[a:b] > 0]
            return x.mean() if x.size else float('nan')
        pc = [100 * f('n_g%d' % g)[-1] / f('n_g%d' % g)[0] for g in range(4)]
        ks = ' '.join('%5.1f' % (n3[i] / 1e3) for i in (1, 24, 48, 72, -1))
        spd = own = float('nan')
        if 'spd2_g3' in r[0]:
            spd, own = f('spd2_g3')[1:25].mean(), f('own_g3')[1:25].mean()
        print('%-17s %d %3d ' % (c, s, f('invalid').max()) + ' '.join('%5.1f' % x for x in pc) + ' | ' + ks
              + ' | %6.2f %6.2f | %.3f %.3f | %.3f %.3f | %.3f | %.2f' % (
                  m('food_g3', 1, 25) / 1e6, m('food_g3', 73, 98) / 1e6, m('deaths_g3', 1, 25), m('deaths_g3', 73, 98),
                  m('births_g3', 1, 25), m('births_g3', 73, 98), spd, own))
