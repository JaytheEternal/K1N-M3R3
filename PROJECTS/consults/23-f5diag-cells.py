# Consult 23 readings: per-cell g3 retention, intake per head, stock3, births/deaths per head (report only).
# Usage (from the Kinmere checkout): python -B PROJECTS/consults/23-f5diag-cells.py  -> prints the tables.
import os, pandas as pd, numpy as np
B = os.path.join(os.path.dirname(__file__), '..', '..', 'runs')
CELLS = {'push_gate': 'f5-s{s}/scr16384.csv', 'push_nogate': 'f5diag-s{s}/push_nogate.csv',
         'pull_gate': 'f5diag-s{s}/pull_gate.csv', 'pull_nogate': 'f5diag-s{s}/pull_nogate.csv',
         'pull_nogate_hz0': 'f5diag-s{s}/pull_nogate_hz0.csv', 'push_gate_hz0': 'f5-s{s}/hz0.csv'}
DAY = 4296  # 24 rows x 179 steps
rows = []
for c, p in CELLS.items():
    for s in (1, 7, 8, 9):
        v = pd.read_csv(os.path.join(B, p.format(s=s)))
        v['day'] = ((v.t - v.t.iloc[0]) // DAY).clip(upper=3)
        r = dict(cell=c, seed=s, g3_share=round(100 * v.n_g3.iloc[-1] / v.n_g3.iloc[0], 1),
                 g0_d4=int(v.n_g0.iloc[-1]), g1_d4=int(v.n_g1.iloc[-1]), g2_d4=int(v.n_g2.iloc[-1]))
        for dd in (0, 1, 3):
            w = v[v.day == dd]
            g3 = w.n_g3.replace(0, np.nan)
            r[f'food/g3 d{dd}'] = round((w.food_g3 / g3).mean(), 1)
            r[f'stock3 d{dd}'] = float(f"{w.stock3.mean():.3g}")
            r[f'b/g3 d{dd}'] = round((w.births_g3 / g3).mean(), 4)
            r[f'd/g3 d{dd}'] = round((w.deaths_g3 / g3).mean(), 4)
        rows.append(r)
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 40)
print(pd.DataFrame(rows).sort_values(['cell', 'seed']).to_string(index=False))
