#!/usr/bin/env python3
# Claude Science — the python cells of one conversation, exported 2026-12-27 08:29 UTC
# assembled by Claude Science from its record of each cell (the cell's code as read back after it ran) — the code that RAN, nothing re-derived but for ACCOUNT-ID-REMOVED, which stands for an account's folder in a path, and for a cell marked kept, which stands indented inside try/except and ends with the statement that failed; run it top to bottom in one interpreter

# ── cell 1 · run_m6m5p3y9ssfsdp12xj0pj2k0k0 · succeeded ─────────────────────────────────────────────

import numpy as np, scipy.stats as st
# published table: effect, errors  (off, on)
T={'waste':((.66,4.1),(.60,2.9)),'grass':((-1.08,2.9),(-1.30,5.0)),'plains':((-.45,2.5),(-1.46,7.7)),'own':((-.26,1.5),(-.07,.2)),'every':((.14,1.1),(-.06,.4))}
ref={'waste':2.32,'grass':3.30,'plains':3.25,'own':1.47,'every':1.96}  # stage 0a, 10 % cheaper step
P=lambda z,df=14:2*st.t.sf(abs(z),df)
print('p at the bar 3.5 (t, 14 df)',P(3.5),' ten tests',1-(1-P(3.5))**10,' fifteen',1-(1-P(3.5))**15)
for k,((a,za),(b,zb)) in T.items():
    sa,sb=abs(a)/za,abs(b)/zb
    d=b-a; sd=np.hypot(sa,sb); m=(a+b)/2; sm=sd/2
    print(f"{k:7s} SEoff {sa:.2f} SEon {sb:.2f} | p off {P(za):.4f} on {P(zb):.5f} | on-off {d:+.2f} ({abs(d)/sd:.1f} SE, p {P(d/sd,28):.4f}) | both {m:+.2f} ({abs(m)/sm:.1f} SE) | as step cost %: off {a/ref[k]*10:+.1f} on {b/ref[k]*10:+.1f} both {m/ref[k]*10:+.1f}")

# ── cell 2 · run_8x4vx0y9wz2g8xds18pzb90nf5 · succeeded ─────────────────────────────────────────────

src = r'''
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
'''
open('sim30.py','w').write(src); ns={}; exec(src,ns)
import time
for c in ('none','child','fate'):
    t0=time.time(); o=ns['world'](c,1); print(c, round(time.time()-t0,1), np.round(o['eff'][:4],2), np.round(o['across'][:4],2), np.round(o['mean'][:4],2))

# ── cell 3 · run_cwq5gq3me9x25vvdr6xn7p9yg8 · succeeded ─────────────────────────────────────────────

import json, multiprocessing as mp, sys, os
sys.path.insert(0, os.getcwd()); import sim30
CASES=('none','nofate','fate','child','parent','both','both-','child+parent-','child-parent+')
jobs=[(c,s,16000,b) for c in CASES for b in (3.,8.) for s in range(24 if b==8 else 32)]
with mp.get_context('fork').Pool(4) as p: R=p.starmap(sim30.world,jobs,chunksize=4)
json.dump(R,open('sim30.json','w'))
def table(R):
    print('case            b | reading gap  its errors(2 worlds) signs+/- of pairs | across gap | plain gap day16 (idle sd)')
    for c in CASES:
        for b in (3.,8.):
            Q=[r for r in R if r['case']==c and r['b']==b]
            E=np.array([r['eff'] for r in Q]);X=np.array([r['across'] for r in Q]);M=np.array([r['mean'] for r in Q])
            g=E[:,0]-E[:,2:].mean(1); v=E[:,2:].var(1,ddof=1)
            G2=g.reshape(-1,2).mean(1); S=np.sqrt(v.reshape(-1,2).mean(1)*9/8/2); Z=G2/S
            m=M[:,0]-M[:,2:].mean(1)
            print(f"{c:14s} {b:.0f} | {g.mean():+.3f} +- {g.std(ddof=1)/len(g)**.5:.3f}  Z mean {Z.mean():+.1f} sd {Z.std(ddof=1):.1f}  {np.mean(Z>=3.5):.2f}/{np.mean(Z<=-3.5):.2f} | {(X[:,0]-X[:,2:].mean(1)).mean():+.3f} | {m.mean():+.3f} +- {m.std(ddof=1)/len(m)**.5:.3f} ({M[:,2:].std(1,ddof=1).mean():.3f})")
table(R)

# ── cell 4 · run_n4e6a6vbfvk49h43p7yxw0mt94 · succeeded ─────────────────────────────────────────────

jobs=[(c,100+s,16000,b,16,12,e) for c in ('both','both-') for b in (3.,8.,16.) for e in (.1,.2,.4) for s in range(4)]
with mp.get_context('fork').Pool(4) as p: R2=p.starmap(sim30.world,jobs,chunksize=1)
json.dump(R2,open('sim30-strong.json','w'))
print('case b e | reading | plain gap 16 | mean stay on days 1,2,4,8,16')
for i in range(0,len(R2),4):
    Q=R2[i:i+4];c,_,_,b,_,_,e=jobs[i]
    E=np.array([r['eff'] for r in Q]);M=np.array([r['mean'] for r in Q]);T=np.mean([r['traj'] for r in Q],0)
    print(f"{c:6s}{b:3.0f} {e} | {(E[:,0]-E[:,2:].mean(1)).mean():+.2f} | {(M[:,0]-M[:,2:].mean(1)).mean():+.2f} |",T[[0,1,3,7,15]].round(2))

# ── added by Claude Science, not run in the chat ──
# These cells ran in separate Python sessions. Each __variables__ call simulates a session switch by saving, clearing or restoring variables (keep and back are cell numbers).
# If you re-run this file, the working directory, global random seeds, open figures and library settings will still carry over between cells.
def __variables__(keep, names, back, saved={}):
    now = __import__("sys")._getframe(1).f_locals
    if keep:
        saved[keep] = {**now}
    for n in names.split():
        now.pop(n, None)
    now.update({**saved.pop(back, {}), **now})

# ── A separate Python from here: the variables above aren't in it ──
__variables__(keep=0, names="E M T b c d e i k m o sd table z", back=0)

# ── cell 5 · run_cj3kh00qh7pfnf0rrjn7tkjqw6 · failed — kept as far as the statement that failed in the chat, since later cells may use what it set before that; a re-run prints its error and goes on ──
try:

    import json, numpy as np
    D=json.load(open('/mnt/project-files/30-reread.json')); W=['waste','grass','plains','own','every']
    A={r['run']:r for r in D}; print(list(A)); print({k:v['table'] and list(v['table']) for k,v in A.items()})
    arr=lambda r,k:np.array([d[k] for d in r['days']])   # day x gene x way
    idle=range(2,10); first=slice(1,16)
    def eff(r,k,den='den',days=first,g=0):
        n=arr(r,k)[days].sum(0); q=arr(r,den)[days].sum(0); return n/np.maximum(q,1e-9)
    def gap(rs,k,den='den',days=first,g=0):
        E=np.array([eff(r,k,den,days) for r in rs]); b=E[:,2:]; m=(E[:,g]-b.mean(1)).mean(0)
        s=np.sqrt(b.var(1,ddof=1).mean(0)*9/8/len(rs)); return m,m/s
    sets={'shut':[A['s1-mixed-shut'],A['s1-spec-shut']],'free':[A['s1-mixed-free'],A['s1-spec-free']]}
    f=lambda m,z:' '.join(f"{W[i]} {m[i]:+.2f}({z[i]:+.1f})" for i in range(5))
    print('\nkeeping: alive per creature after a day, descendants, var')
    for k,r in A.items(): print(k,arr(r,'alive')[first].mean(0).round(2),arr(r,'desc')[first].mean(0).round(2),arr(r,'desc_var')[first].mean(0).round(0))
    for nm,rs in sets.items():
        print('\n==',nm); 
        for lab,k,den in (('within','all','den'),('itself alive','alive_num','den'),('across families','across','across_den'),('land','all_low0','den_low0'),('lowland','all_low1','den_low1')): print(f"{lab:16s}",f(*gap(rs,k,den)))
        for lab,dd in (('day 1',slice(0,1)),('days 2-4',slice(1,4)),('days 5-8',slice(4,8)),('days 9-16',slice(8,16))): print(f"{lab:16s}",f(*gap(rs,'all',days=dd)),'\n   across        ',f(*gap(rs,'across','across_den',days=dd)))
        print('valve within    ',f(*gap(rs,'all',g=1)),'\nvalve across    ',f(*gap(rs,'across','across_den',g=1)))
except Exception:
    __import__("builtins").print("cell 5 failed; going on:", __import__("builtins").ascii(__import__("sys").exc_info()[1]))

# ── cell 6 · run_hskyva1mmetw3h198939crqjzg · succeeded ─────────────────────────────────────────────

arr=lambda r,k:(lambda a: a.transpose(0,2,1) if k.startswith(('all','across')) and k!='across_den' or k=='alive_num' else a)(np.array([d[k] for d in r['days']]))
def eff(r,k,den='den',days=first,g=0):
    n=arr(r,k)[days].sum(0); q=arr(r,den)[days].sum(0); return n/np.maximum(q,1e-9)
def gap(rs,k,den='den',days=first,g=0):
    E=np.array([eff(r,k,den,days) for r in rs]); b=E[:,2:]; m=(E[:,g]-b.mean(1)).mean(0)
    s=np.sqrt(b.var(1,ddof=1).mean(0)*9/8/len(rs)); return m,m/s
sets={'shut':[A['s1-mixed-shut'],A['s1-spec-shut']],'free':[A['s1-mixed-free'],A['s1-spec-free']],'0a TEST GENE':[A['0a-mixed-s1'],A['0a-spec-s7']]}
f=lambda m,z:' '.join(f"{W[i]} {m[i]:+.2f}({z[i]:+.1f})" for i in range(5))
print('check',eff(A['s1-mixed-free'],'all')[:, :].round(4)[0])
print('alive after a day, by day (waste, every)')
for k,r in A.items(): print(k,arr(r,'alive')[:,0].round(2),arr(r,'alive')[:,4].round(2))
for nm,rs in sets.items():
    print('\n==',nm)
    for lab,k,den in (('within','all','den'),('itself alive','alive_num','den'),('across families','across','across_den'),('land','all_low0','den_low0'),('lowland','all_low1','den_low1')): print(f"{lab:16s}",f(*gap(rs,k,den)))
    for lab,dd in (('day 1',slice(0,1)),('days 2-4',slice(1,4)),('days 5-8',slice(4,8)),('days 9-16',slice(8,16))): print(f"{lab:10s} within",f(*gap(rs,'all',days=dd)),'\n           across',f(*gap(rs,'across','across_den',days=dd)))
    print('valve within',f(*gap(rs,'all',g=1)),'\nvalve across',f(*gap(rs,'across','across_den',g=1)))
E={n:np.array([eff(r,'all') for r in rs]) for n,rs in sets.items()}; d=E['free']-E['shut']; m=(d[:,0]-d[:,2:].mean(1)); s=np.sqrt(d[:,2:].var(1,ddof=1).mean(0)*9/8/2)
print('\npaired on-off',f(m.mean(0),m.mean(0)/s),'per world',m.round(2).tolist())
print('\nplain gap day 16, per run (idle sds)')
for k,r in A.items():
    M=np.array(r['last_mean']); g=M[0]-M[2:].mean(0); sd=M[2:].std(0,ddof=1); print(f"{k:14s}",f(g,g/sd/np.sqrt(9/8)),'| idle sd',sd.round(3))
print('\nmean stay minus idle on days 0 1 2 3 4 6 8 10 12 14 16')
for k,r in A.items():
    M=np.concatenate([arr(r,'mean'),np.array(r['last_mean'])[None]]); g=M[:,0]-M[:,2:].mean(1)
    for w in range(5): print(f"{k:14s} {W[w]:7s}",g[[0,1,2,3,4,6,8,10,12,14,16],w].round(2),'idle sd d4,16',M[4,2:,w].std(ddof=1).round(2),M[16,2:,w].std(ddof=1).round(2))
print('\nshare whose day-old ancestor had another way')
for k,r in A.items():
    S=np.array([d['switch'] for d in r['days']])[first].sum(0); print(k,(1-np.diag(S)/S.sum(0)).round(2))
for k,r in A.items(): print(k,'effective lines a day (n/desc_var) ',(arr(r,'n')[first]/arr(r,'desc_var')[first]).mean(0).round(0)); 
t=A['s1-mixed-free']['table']['s1-mixed-free.csv']; print(t['cols'],t['rows'][:3])

# ── cell 7 · run_vkx6h1devecq433skw803bqmp8 · succeeded ─────────────────────────────────────────────

rs=sets['free']
for lab,k,den in (('within','all','den'),('itself alive','alive_num','den'),('across families','across','across_den'),('land','all_low0','den_low0'),('lowland','all_low1','den_low1')): print(f"{lab:16s}",f(*gap(rs,k,den)))
for lab,dd in (('day 1',slice(0,1)),('days 2-4',slice(1,4)),('days 5-8',slice(4,8)),('days 9-16',slice(8,16))): print(f"{lab:10s} within",f(*gap(rs,'all',days=dd)),'\n           across',f(*gap(rs,'across','across_den',days=dd)))
def pr(rs,k,den,days=first):
    E=np.array([eff(r,k,den,days) for r in rs]); return (E[:,0]-E[:,2:].mean(1)).round(2).tolist()
print('per world (mixed, spec): across'); 
for n in ('shut','free'): print(n,'across',pr(sets[n],'across','across_den'),'| lowland',pr(sets[n],'all_low1','den_low1'),'| land',pr(sets[n],'all_low0','den_low0'))
print('all days 1-16 across:',{n:f(*gap(sets[n],'across','across_den',days=slice(0,16))) for n in ('shut','free')})
E={n:np.array([eff(r,'across','across_den') for r in sets[n]]) for n in ('shut','free')}; d=E['free']-E['shut']; m=d[:,0]-d[:,2:].mean(1); s=np.sqrt(d[:,2:].var(1,ddof=1).mean(0)*9/8/2); print('paired on-off across',f(m.mean(0),m.mean(0)/s))
# false alarms: every idle gene as if it were stay, both readings, stage 1 only
for k,den in (('all','den'),('across','across_den')):
    Z=[]
    for n in ('shut','free'):
        X=np.array([eff(r,k,den) for r in sets[n]])
        for g in range(2,10):
            o=[h for h in range(2,10) if h!=g]; q=(X[:,g]-X[:,o].mean(1)).mean(0)/np.sqrt(X[:,o].var(1,ddof=1).mean(0)*(8/7)/2); Z+=list(q)
    Z=np.array(Z); print(k,'idle as stay: n',Z.size,'past 3.5:',(abs(Z)>=3.5).sum(),'largest',abs(Z).max().round(2),'sd',Z.std().round(2))
print('waste numbers in lowland share; n on days'); 
for k in ('s1-mixed-free','s1-mixed-shut','s1-spec-free','s1-spec-shut','0a-mixed-s1','0a-spec-s7'):
    n=arr(A[k],'n'); t=A[k]['table'][k+'.csv']; T=np.array(t['rows'],float); b=T[1:,1]; print(k,'waste n d0,8,15',n[[0,8,15],0].astype(int),'last',int(A[k]['last_n'][0]),'| births per 179 steps early/late',int(b[:5].mean()),int(b[-5:].mean()))
    M=np.array([d['mean'] for d in A[k]['days']]); print('   raw mean stay d4/d15',M[4,0].round(2),M[15,0].round(2),' var of stay by way d8 (den across/n)',(arr(A[k],'across_den')[8][0]/n[8]).round(3))

# ── cell 8 · run_88w94jrp931ernn0gnpytynn5m · succeeded ─────────────────────────────────────────────

for k,r in A.items(): print(k,'alive % days 2-16',(100*arr(r,'alive')[first].mean(0)).round(2),'last day',(100*arr(r,'alive')[-1]).round(2))
c=0
for n in ('shut','free'):
    for r in sets[n]:
        for w in (1,2):
            for nm,dd in (('2-4',slice(1,4)),('5-8',slice(4,8)),('9-16',slice(8,16))):
                e=eff(r,'across','across_den',dd); v=e[0,w]-e[2:,w].mean(); c+=v<0
print('sun eaters, across families, windows below idle:',c,'of 24')
# all four runs together (same starts, so not fully independent)
R4=sets['shut']+sets['free']
print('four runs within',f(*gap(R4,'all'))); print('four runs across',f(*gap(R4,'across','across_den')))

