# poison_probe.py - READ-ONLY detect-check for poison (proofwork/detect-poison.txt). Changes no world code.
# Per creature-step, by family: energy soaked up from food (ch0), remains (ch1), own trail, OTHER trail;
# the 1% trail leak; the cost of living. Run from gpu/: python -B <this> GPU_DIR [--tiny]
import sys, os, json
import numpy as np

gpu = sys.argv[1]
tiny = '--tiny' in sys.argv
K = int(sys.argv[sys.argv.index('--k') + 1]) if '--k' in sys.argv else 0
DAYS = float(sys.argv[sys.argv.index('--days') + 1]) if '--days' in sys.argv else 0.5
sys.path.insert(0, gpu)
os.chdir(gpu)
import gate1_run as gr
import gate1_measures as gm
import savegame

F = 4
ROW_E, ROW_A = 4, 7
ROW_W, ROW_GR = 7 + F, 7 + 2 * F

if tiny:
    p = gr.world_params(1, K, 0, 2, 1.0, 415, 75368, N=32, n0=400, capacity=30000, sun=375.0)
    steps, every = 358, 179
else:
    p = gr.world_params(1, K, 0, 2, 30.0, 415, 75368)
    steps, every = int(round(DAYS * 4300)), 179
world = savegame.make('gpu', p)
wf16 = round(p.write_frac * 65536)
rows = []
for s in range(1, steps + 1):
    L = world.step()
    if s % every:
        continue
    P = world.get_parts()
    idx, _ = gm.alive_squares(P, p.N)
    isA = P[ROW_W + 2, idx] > 0
    isB = P[ROW_W + 3, idx] > 0
    g = P[ROW_GR:ROW_GR + F, idx].astype(np.float64)
    E = P[ROW_E, idx].astype(np.float64)
    cost = L['metabolism_out'] / max(L['n_alive'], 1)
    row = dict(t=int(world.t), alive=int(idx.size), cost=cost, absorbed=L['absorbed'] / max(L['n_alive'], 1),
               written=L['written'] / max(L['n_alive'], 1))
    for fam, m, own, oth in (('A', isA, 2, 3), ('B', isB, 3, 2)):
        if not m.any():
            continue
        other = g[oth, m]
        row[fam] = dict(n=int(m.sum()), food=g[0, m].mean(), dead=g[1, m].mean(), own=g[own, m].mean(),
                        other=other.mean(), other_p90=float(np.percentile(other, 90)),
                        other_max=float(other.max()), leak=(E[m] * wf16 / 65536).mean(), E=E[m].mean())
    rows.append(row)
    a, b = row.get('A', {}), row.get('B', {})
    nb = b.get('n', 0); na = a.get('n', 0)
    print('t %5d Bshare %.2f alive %6d cost %.0f | A n %d food %.0f own %.1f OTHER %.1f p90 %.1f | B n %d food %.0f own %.1f OTHER %.1f p90 %.1f'
          % (row['t'], nb / max(na + nb, 1), row['alive'], cost, a.get('n', 0), a.get('food', 0), a.get('own', 0), a.get('other', 0),
             a.get('other_p90', 0), b.get('n', 0), b.get('food', 0), b.get('own', 0), b.get('other', 0),
             b.get('other_p90', 0)), flush=True)

# summary over the samples
def avg(fam, key):
    v = [r[fam][key] for r in rows if fam in r]
    return float(np.mean(v)) if v else float('nan')

out = dict(cost=float(np.mean([r['cost'] for r in rows])), absorbed=float(np.mean([r['absorbed'] for r in rows])),
           written=float(np.mean([r['written'] for r in rows])), split_q=int(round(p.split_at * p.Q)))
for fam in ('A', 'B'):
    out[fam] = {k: avg(fam, k) for k in ('n', 'food', 'dead', 'own', 'other', 'other_p90', 'other_max', 'leak', 'E')}
print('SUMMARY ' + json.dumps(out), flush=True)
for fam in ('A', 'B'):
    f = out[fam]
    print('%s: OTHER trail (k %d) = %.2f%% of food intake, %.2f%% of cost of living (p90 creature %.2f%%, max %.2f%%)'
          % (fam, K, 100 * f['other'] / f['food'], 100 * f['other'] / out['cost'], 100 * f['other_p90'] / out['cost'],
             100 * f['other_max'] / out['cost']), flush=True)
if not tiny and K == 0:
    b = []
    for sd in (2, 3, 4):
        d = json.load(open(os.path.join('..', 'runs', 'g1', 'gate', 'p1_k0_s%d' % sd, 'summary.json')))
        b.append(d['births_total'])
    b = np.array(b, float)
    print('NOISE FLOOR: k0 births over 2 days, seeds 2-4: %s  sd/mean %.2f%%' % (b.astype(int).tolist(),
          100 * b.std(ddof=1) / b.mean()), flush=True)
print('PROBE DONE', flush=True)
