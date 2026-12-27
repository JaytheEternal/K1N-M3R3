
import numpy as np, sys, json
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def world(case, seed, n=16000, b=4., days=16, per=12, e=.10, luck=.5):
    """one way of life, constant numbers. b = births per creature a day. Tied = child to parent, by the child's own gene 0.
    e = change in the chance to give birth (log). luck = size of the slowly changing random fortune, shared inside a body."""
    r = np.random.default_rng(seed); G = r.random((n, 10)); par = np.full(n, -1); z = r.normal(size=n)
    line = np.arange(n); steps = int(b * per); p = 1 / per; rho = np.exp(-4 / steps)      # fortune lasts about a quarter of a day
    num = np.zeros(10); den = np.zeros(10); an = np.zeros(10); ad = np.zeros(10); idx = np.arange(n); traj=[]
    for d in range(days + 1):
        A = G.copy(); L = line.copy(); line = idx.copy()
        if d == days: break
        for s in range(steps):
            t = par >= 0; k = np.bincount(par[t], minlength=n)
            w = np.zeros(n)
            if case == 'child': w += e * t
            if case == 'parent': w += e * np.minimum(k, 2)
            if case == 'child+parent-': w += e * t - e * k
            if case == 'child-parent+': w += -e * t + e * k
            if case == 'both': w += e * (t | (k > 0))
            if case == 'both-': w -= e * (t | (k > 0))
            if case == 'fate':
                body = connected_components(coo_matrix((np.ones(t.sum()), (idx[t], par[t])), (n, n)), directed=False)[1]
                z = rho * z + np.sqrt(1 - rho ** 2) * r.normal(size=n)[body]; w += luck * z
            if case == 'nofate':
                z = rho * z + np.sqrt(1 - rho ** 2) * r.normal(size=n); w += luck * z
            dead = r.random(n) < p; m = int(dead.sum()); gone = idx[dead]
            t2 = par >= 0; par[t2 & dead[par]] = -1; par[dead] = -1
            live = idx[~dead]; c = np.cumsum(np.exp(w[live])); mo = live[np.searchsorted(c, r.random(m) * c[-1])]
            G[gone] = np.clip(G[mo] + r.normal(0, .05, (m, 10)), 0, 1); line[gone] = line[mo]; z[gone] = z[mo]
            par[gone] = np.where(r.random(m) < G[gone, 0], mo, -1)
        y = np.bincount(line, minlength=n).astype(float)
        if d >= 1:
            _, gr, cn = np.unique(L, return_inverse=True, return_counts=True)
            x = A - np.stack([np.bincount(gr, A[:, g]) for g in range(10)], 1)[gr] / cn[gr][:, None]
            num += x.T @ y; den += (x ** 2).sum(0)
            xa = A - A.mean(0); an += xa.T @ y; ad += (xa ** 2).sum(0)
        traj.append(G[:, 0].mean())
    return dict(case=case, b=b, seed=seed, eff=(num / den).tolist(), across=(an / ad).tolist(), mean=G.mean(0).tolist(), traj=traj)
