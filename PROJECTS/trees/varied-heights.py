# The design's numbers again with trees of different full heights, from the answer key tall_trees.py. CPU only, no creatures, about a minute.
# Usage: python -B varied-heights.py PATH_TO_gpu SEED
import sys, types
sys.modules.setdefault('wgpu', types.ModuleType('wgpu')); sys.path.insert(0, sys.argv[1]); sys.dont_write_bytecode = True
import numpy as np, globe_cpu as gc, globe_geom as gg, forest_ref as fr, terrain, tall_trees as tt
seed=int(sys.argv[2]); N=128; S=6*N*N; EV=5
p=gc.GlobeParams(N=N,F=4,n0=1000,capacity=450000,seed=seed,sun_total=6000.0,bp_on=1,sun_split16=32768)
g=gg.build_geom(N,d16=p.d16); K=gc.sun_K(p,g); nbr=g["nbr"].astype(np.int64).reshape(S,4); terr=terrain.build(p,g,K,regions=True,natural=True)
land=terr["light"]/65536.; plains=terr["split"]==65536; low=terr["kind"]==terrain.LOW; L16=np.where(low,0,fr.light16(g["centre"])).astype(np.uint32)
tab=tt.Tables(N); full=tt.full_height(seed,S); f=full[~low]/65536
print("full heights: quarter below %.1f, half below %.1f, one in ten above %.1f, highest %.1f, mean %.2f"%(*np.quantile(f,[.25,.5,.9]),f.max(),f.mean()))
cover,soil,kq=fr.init_state(seed,S)
for t in range(4000): cover,soil=fr.tick(cover,soil,L16,kq,nbr,seed,t)
A={}; HS={"today":None,"all 3":np.full(S,3<<16,np.uint32),"1 to 6":full}; CAP=2.**30; dq=43/(4*4300)
for n in HS: A[n]=dict(st={1:np.zeros(S),1.318:np.zeros(S)},sp={1:0.,1.318:0.},mv=0.,tot=0.,x=0.,dump=0.,store=0.,loss=np.zeros(S),day=np.zeros(S))
near=np.zeros((5,2)); nearv={n:np.zeros((5,2)) for n in HS}
for step in range(1000):
    k=step%100; cover,soil=fr.tick(cover,soil,L16,kq,nbr,seed,4000+step)
    if k%EV!=2: continue
    sv=gc.sun_vector(p,k*43+22); L=gc.sun_light(p,g,K,sv)*land; tree=cover==255; ms=step>=600
    if ms:
        dist=np.where(tree,0,9)
        for i in range(1,5): dist=np.where((dist==9)&((dist[nbr]==i-1).any(1)),i,dist)
    for n,top in HS.items():
        a=A[n]; got=np.where(tree,L*.5,0); lost=np.zeros(S)
        if top is not None:
            by=tt.blockers(tab,g["nq"],cover,tt.height(cover,soil,top),sv); q=np.flatnonzero(by!=tt.NONE); b=by[q].astype(np.int64); l=L[q]*.5
            got+=np.bincount(b,weights=l,minlength=S); lost[q]=l
            if ms: a["mv"]+=l.sum(); a["x"]+=l[plains[q]!=plains[b]].sum()
        if ms:
            a["tot"]+=L.sum()
            for i in range(1,5): m=(dist==i)&~low; nearv[n][i]+=[lost[m].sum(),L[m].sum()]
        for s,z in a["st"].items():
            if ms and s==1: a["dump"]+=z[~tree].sum()
            z[~tree]=0; z+=got*s*43*EV; o=np.maximum(z-CAP,0); z-=o; z*=(1-dq)**EV
            if ms: a["sp"][s]+=o.sum()/(43*EV*s)
        if ms: a["store"]+=a["st"][1].sum()
h=tt.height(cover,soil,full)[cover==255]/65536
print("standing trees now: below 1 square %.2f, 1 to 3 %.2f, 3 to 5 %.2f, above 5 %.3f; highest %.1f"%((h<1).mean(),((h>=1)&(h<3)).mean(),((h>=3)&(h<5)).mean(),(h>=5).mean(),h.max()))
for n in HS:
    a=A[n]; v=nearv[n]; print("%-7s light moved %.4f; loss 1 to 4 squares away %s; stores x %.2f; waste x %.2f; spill clear %.4f, with clouds' sun %.4f; other food %.2f"%(n,a["mv"]/a["tot"],np.round(v[1:,0]/v[1:,1],3),a["store"]/A["today"]["store"],a["dump"]/A["today"]["dump"],a["sp"][1]/a["tot"],a["sp"][1.318]/a["tot"],a["x"]/max(a["mv"],1)))
