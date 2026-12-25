import random, sys
sys.path.insert(0, sys.argv[1])
from pay import pay_all, share
r = random.Random(5); bad = set()
for t in range(400):
    n = r.randrange(0, 6); big = 2 ** r.choice([4, 40, 70])
    e = [r.randrange(big) for _ in range(n)]; c = [r.randrange(big) for _ in range(n)]; f = r.randrange(big)
    e0, c0 = list(e), list(c); ne, nf, p = pay_all(e, c, f)
    want = [min(a, b) for a, b in zip(e0, c0)]
    if e != e0 or c != c0: bad.add('input changed')
    if (list(ne), nf, p) != ([a - w for a, w in zip(e0, want)], f + sum(want), sum(want)): bad.add('pay')
    s = sum(c0); g = c0 if s <= f else [x * f // s for x in c0]
    q = share(c, f)
    if (list(q[0]), q[1]) != (g, f - sum(g)): bad.add('share')
if '.0' in open(sys.argv[1] + '/pay.py').read(): bad.add('float')
print('HIDDEN A', sorted(bad) or 'OK')
