import random, sys
sys.path.insert(0, sys.argv[1])
from rings import runs, unruns
r = random.Random(7); bad = set()
def want(g):
    n = len(g)
    if not n: return []
    if len(set(g)) == 1: return [(0, n, g[0])]
    out = []
    for s in range(n):
        if g[s] != g[s - 1]:
            k = 1
            while g[(s + k) % n] == g[s]: k += 1
            out.append((s, k, g[s]))
    return out
for t in range(3000):
    g = [r.randrange(3) for _ in range(r.randrange(0, 9))]; g0 = list(g)
    got = [tuple(x) for x in runs(g)]
    if got != want(g0): bad.add('runs')
    m = want(g0); r.shuffle(m)
    if unruns(m, len(g0)) != g0: bad.add('unruns')
    if g != g0: bad.add('input changed')
for items, n in [([], 2), ([(0, 1, 5)], 2), ([(0, 2, 5), (1, 1, 5)], 2), ([(0, 3, 5)], 2), ([(0, 0, 5), (0, 2, 5)], 2),
                 ([(2, 1, 5), (0, 1, 5)], 2), ([(-1, 1, 5), (0, 1, 5)], 2), ([(0, 1, 5)], 0), ([(0, -1, 1), (0, 1, 1)], 1)]:
    try: unruns(items, n); bad.add('no ValueError %s' % items)
    except ValueError: pass
    except Exception as e: bad.add(type(e).__name__)
print('HIDDEN B', sorted(bad) or 'OK')
