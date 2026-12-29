# Second round (12/29/2026): one fixed sun strength, swings of the totals, and a test of the largest-swarm measure on make-believe creatures.
# CPU only, about 50 s. Needs numpy.
# Numbers behind the drifting clouds design (12/29/2026). CPU only, no creatures, about 85 s.
# Run from a folder beside K1N-M3R3/ or set the path in the list below.
import sys, types
sys.modules.setdefault('wgpu', types.ModuleType('wgpu'))   # terrain.py's imports ask for it; nothing here uses it

import sys, math, time, glob, os
import numpy as np
sys.dont_write_bytecode=True
g=[d for d in (os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..","gpu"),"project/K1N-M3R3/gpu","../K1N-M3R3/gpu","/home/user/K1N-M3R3/gpu") if os.path.isdir(d)][0]; sys.path.insert(0,g)
import globe_cpu as gc, globe_geom as gg, terrain
N=128;S=6*N*N;DAY=4300
p=gc.GlobeParams(N=N,F=4,n0=1000,capacity=450000,seed=1,sun_total=6000.0,bp_on=1,sun_split16=32768) if 'sun_split16' in gc.GlobeParams.__dataclass_fields__ else gc.GlobeParams(N=N)
geom=gg.build_geom(N,d16=p.d16);K=gc.sun_K(p,geom);C=np.asarray(geom["centre"],float);C/=np.linalg.norm(C,axis=1,keepdims=True)
terr=terrain.build(p,geom,K,regions=True,natural=True); land=terr["light"]/65536.; second=terr["split"]==65536; low=terr["kind"]==terrain.LOW
print("lowland share",low.mean(),"map light max",land.max())
class Clouds:
    def __init__(s,seed,width,turn,life,cover,thru,nw=24):
        r=np.random.default_rng(seed); k=math.pi/math.radians(width)
        d=r.standard_normal((nw,3)); d/=np.linalg.norm(d,axis=1,keepdims=True)
        s.k=d*k*r.uniform(.7,1.3,nw)[:,None]; s.f=r.uniform(0,2*math.pi,nw); s.w=r.standard_normal(nw)/life if life else np.zeros(nw)
        s.turn=turn; s.thru=thru; s.sd=math.sqrt(nw/2)
        from statistics import NormalDist
        s.c=NormalDist().inv_cdf(1-cover)
    def at(s,t,pts=C):   # t in days; turn = days per trip round the globe, clouds move east
        a=2*math.pi*t/s.turn if s.turn else 0.; ca,sa=math.cos(a),math.sin(a)
        X=np.stack([ca*pts[:,0]+sa*pts[:,1],-sa*pts[:,0]+ca*pts[:,1],pts[:,2]],1)
        G=np.cos(X@s.k.T+s.f+s.w*t).sum(1)/s.sd
        u=np.clip((G-s.c+.25)/.5,0,1); u=u*u*(3-2*u)
        return 1-(1-s.thru)*u
def sun(step): return gc.sun_light(p,geom,K,gc.sun_vector(p,step)).astype(float)

sun=lambda st: gc.sun_light(p,geom,K,gc.sun_vector(p,st)).astype(float)
# coarse sample of squares keeps 40+ days cheap; weights = the real light at those squares
r0=np.random.default_rng(5); q=np.sort(r0.choice(S,6000,replace=False)); P=C[q]
steps=np.arange(0,DAY,DAY//25)[:25]
Lq=np.stack([sun(s)[q]*land[q] for s in steps]) if 'sun' in globals() else None
if Lq is None:
    sun=lambda st: gc.sun_light(p,geom,K,gc.sun_vector(p,st)).astype(float); Lq=np.stack([sun(s)[q]*land[q] for s in steps])
sec=second[q]&(land[q]>0); gra=~second[q]&(land[q]>0)
print("sample check: share of light on plains",Lq[:,sec].sum()/Lq.sum())
D=64; res=[]
for sd in range(1,13):
    c=Clouds(sd,20,4,1.5,.4,.4)
    A=np.zeros((D,3)); inst=[]
    for d in range(D):
        for i,s in enumerate(steps):
            m=c.at(d+s/DAY,P); x=Lq[i]*m
            A[d]+=(x.sum(),x[gra].sum(),x[sec].sum()); inst.append(x.sum()/Lq[i].sum())
    A/=np.array([Lq.sum(),Lq[:,gra].sum(),Lq[:,sec].sum()]); inst=np.array(inst); res.append((A,inst))
means=np.array([a[:,0].mean() for a,_ in res]); G=1/means.mean()
print("long-run light kept per seed",np.round(means,3),"mean",means.mean().round(4),"strength",round(G,3))
allA=np.stack([a for a,_ in res]); n=allA/ means[:,None,None]
print("one strength PER SKY SEED (64-day mean = today):")
for j,nm in enumerate(("total","grass","plains")): print(nm,"daily sd",n[:,:,j].std().round(3),"min",n[:,:,j].min().round(2),"max",n[:,:,j].max().round(2),"5-95%",np.quantile(n[:,:,j],[.05,.95]).round(2))
ins=np.stack([i/m for (_,i),m in zip(res,means)]); print("moment to moment total sd",ins.std().round(3),"range",ins.min().round(2),ins.max().round(2))
w=np.stack([n[:,k:k+16,0].mean(1) for k in range(0,64,16)],1); print("16-day mean of total vs today: sd",w.std().round(4),"range",w.min().round(3),w.max().round(3))
w4=np.stack([n[:,k:k+4,0].mean(1) for k in range(0,64,4)],1); print("4-day mean: sd",w4.std().round(4),"range",w4.min().round(3),w4.max().round(3))
r=n[:,:,2]/n[:,:,1]; print("plains/grass ratio daily sd",r.std().round(3),"5-95%",np.quantile(r,[.05,.95]).round(2)); 
x=n[:,:,0]-n[:,:,0].mean(1,keepdims=True); print("day-to-day autocorr of total lag1,2,4",[round(float((x[:,:-k]*x[:,k:]).mean()/(x*x).mean()),2) for k in (1,2,4)])
one=allA*G; print("ONE strength for all seeds: 64-day mean per seed range",one[:,:,0].mean(1).min().round(3),one[:,:,0].mean(1).max().round(3))
# frozen: daily total for sky frozen at day 0
fz=[]
for sd in range(1,13):
    m=Clouds(sd,20,4,1.5,.4,.4).at(0,P); fz.append([(Lq*m).sum()/Lq.sum(),(Lq*m)[:,gra].sum()/Lq[:,gra].sum(),(Lq*m)[:,sec].sum()/Lq[:,sec].sum()])
fz=np.array(fz); print("frozen kept, per seed",fz[:,0].round(3)); print("frozen grass, plains relative to its total sd",(fz[:,1]/fz[:,0]).std().round(3),(fz[:,2]/fz[:,0]).std().round(3), "seed1,2:",(fz[:2]/fz[:2,:1]).round(2).tolist())

# ---- the largest swarm

nb_=np.asarray(geom["nbr"],np.int64); idx=np.arange(S); f=idx//(N*N); a=(idx//N)%N; b=idx%N
def blocks(k): return f*(N//k)**2+(a//k)*(N//k)+b//k
def largest(cnt_sq,lit,k,mult):
    B=blocks(k); nB=B.max()+1
    use=np.bincount(B,(lit&(land>0)).astype(float),minlength=nB); c=np.bincount(B,cnt_sq*(lit&(land>0)),minlength=nB)
    ok=use>=k*k/4
    if c[ok].sum()==0: return 0.0,0,0.0
    d=np.where(ok,c/np.maximum(use,1),0); thr=mult*c[ok].sum()/use[ok].sum(); hi=ok&(d>thr)
    u=np.repeat(B,4); v=B[nb_.reshape(-1)]; e=(u!=v)&hi[u]&hi[v]; E=np.unique(np.stack([u[e],v[e]],1),axis=0)
    l=np.arange(nB)   # every full block takes the lowest number among its full neighbours until nothing changes
    while True:
        m=l.copy(); np.minimum.at(m,E[:,0],l[E[:,1]]); m=m[m]
        if (m==l).all(): break
        l=m
    w=np.bincount(l[hi],c[hi]); w=w[w>0]
    cv=np.sqrt(np.average((d[ok]-np.average(d[ok],weights=use[ok]))**2,weights=use[ok]))/np.average(d[ok],weights=use[ok])
    a=c[ok].sum()   # creatures on counting blocks (Gemini's review 12/29: this was c.sum(), all blocks)
    return (w.max()/a if len(w) else 0.0), int((w>.05*a).sum()), cv
rg=np.random.default_rng(9)
for k in (4,8):
  for mult in (1.0,):
    out={x:[] for x in ("clear","clouds")}
    for sd in (1,2,3):
      c=Clouds(sd,20,4,1.5,.4,.4)
      for t in np.arange(.1,6,.37):
        L=sun(int(t*DAY)); lit=L>0; m=c.at(t)*1.318
        for nm,x in (("clear",L*land),("clouds",L*land*m)):
            n=rg.poisson(x/ (L*land).sum()*60000); out[nm].append(largest(n,lit,k,mult))
    for nm in out: v=np.array(out[nm]); print("block",k,"thr x",mult,nm,"largest piece holds mean",v[:,0].mean().round(3),"10-90%",np.quantile(v[:,0],[.1,.9]).round(2),"| pieces over 5%:",v[:,1].mean().round(2),"| unevenness",v[:,2].mean().round(3))
