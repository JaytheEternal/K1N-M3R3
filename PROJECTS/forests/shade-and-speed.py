# Two design numbers, no evolution in them: how much light trees would take from EACH OTHER at today's planned heights, and how long a forest-only run takes.
# Usage: python -B shade-and-speed.py PATH_TO_gpu PATH_TO_PROJECTS/trees      CPU only
import sys,types,time
sys.modules.setdefault('wgpu',types.ModuleType('wgpu')); sys.path[:0]=sys.argv[1:3]; sys.dont_write_bytecode=True
import numpy as np, globe_cpu as gc, globe_geom as gg, forest_ref as fr, tall_trees as tt
def blockers_all(tab,nq,cover,h16,sv):
    """like tall_trees.blockers, but trees look too, from their own tops"""
    q,s=nq.astype(np.int64),np.array(sv,np.int64); by=np.full(len(q),tt.NONE,np.uint32); i=np.flatnonzero(q@s>0)
    lim=tt.limit(tab,h16); top=int(lim.max()); base=(q*q).sum(1)-lim       # a ray that starts h higher
    for j in range(1,2*tt.REACH+1):
        v=q[i]+((s*(j*tab.stride))>>15); rise=(v*v).sum(1)-base[i]; k=rise<top; i,v,rise=i[k],v[k],rise[k]
        if i.size==0: break
        sq=tab.square(v); hit=(rise<lim[sq])&(sq!=i); by[i[hit]]=sq[hit]; i=i[~hit]
    return by
for N,seed in ((64,1),(64,7),(128,1)):
    S=6*N*N; p=gc.GlobeParams(N=N,F=4,n0=1000,capacity=450000,seed=seed,sun_total=6000.0*(N/128)**2); g=gg.build_geom(N,d16=p.d16); K=gc.sun_K(p,g)
    nbr=g["nbr"].astype(np.int64).reshape(S,4); L16=fr.light16(g["centre"]); tab=tt.Tables(N); full=tt.full_height(seed,S); c,so,kq=fr.init_state(seed,S)
    a=time.time(); cov=[]; 
    for t in range(3000): c,so=fr.tick(c,so,L16,kq,nbr,seed,t); cov.append((c==255).mean())
    tick=(time.time()-a)/3000; T=0; own=0; lost=0; opn=0; bt=0; lo=np.zeros(3); li=np.zeros(3); births=0
    for t in range(3000,3400):
        p0=c; c,so=fr.tick(c,so,L16,kq,nbr,seed,t); births+=((p0==0)&(c==255)).sum(); cov.append((c==255).mean())
        if t%5: continue
        sv=gc.sun_vector(p,(t%100)*43+22); L=gc.sun_light(p,g,K,sv).astype(float); h=tt.height(c,so,full); a=time.time(); by=blockers_all(tab,g["nq"],c,h,sv); bt+=time.time()-a
        tr=c==255; b=by!=tt.NONE; T+=L.sum(); own+=L[tr].sum(); lost+=L[tr&b].sum(); opn+=L[~tr&b].sum()
        for j,(x,y) in enumerate(((0,1),(1,3),(3,7))): m=tr&(h>=x*65536)&(h<y*65536); lo[j]+=L[m&b].sum(); li[j]+=L[m].sum()
    print(f"N {N} seed {seed}: forest {np.mean(cov[-400:]):.3f} of squares, mean life {np.sum(cov[-400:])*S/births/100:.1f} days; of light on trees {lost/own:.2f} is behind another tree; by own height <1, 1-3, >3: {np.round(lo/li,2)}; of all light: on trees {own/T:.3f}, open but shaded {opn/T:.3f}; tick {tick*1e3:.1f} ms, shadow table {bt/80*1e3:.0f} ms",flush=True)
