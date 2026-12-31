# What becomes of the sunlight each day: sun food, fruit, waste from dead trees; day side and night side; in % of all sunlight.
# Forest rule and sun only, no creatures. Same forests as study-forests.py. Usage: python -B food-split.py PATH_TO_gpu mixed|spec
import sys, types
sys.modules.setdefault('wgpu', types.ModuleType('wgpu')); sys.path.insert(0, sys.argv[1]); sys.dont_write_bytecode = True
import numpy as np, globe_cpu as gc, globe_geom as gg, forest_ref as fr, terrain, tall_trees as tt
seed,start=dict(mixed=(1,258000),spec=(7,189200))[sys.argv[2]]; N=128; S=6*N*N; EV=5; CAP=2.**30; day=100
p=gc.GlobeParams(N=N,F=4,n0=1000,capacity=450000,seed=seed,sun_total=6000.0,bp_on=1,sun_split16=32768)
g=gg.build_geom(N,d16=p.d16); K=gc.sun_K(p,g); nbr=g["nbr"].astype(np.int64).reshape(S,4); terr=terrain.build(p,g,K,regions=True,natural=True)
land=terr["light"]/65536.; ss=terr["split"]/65536.; low=terr["kind"]==terrain.LOW; allL=fr.light16(g["centre"]); L16=np.where(low,0,allL).astype(np.uint32)
tab=tt.Tables(N); full=tt.full_height(seed,S); t0=3000+(start-32*4300)//43; tq=3000+start//43
cover,soil,kq=fr.init_state(seed,S)
for t in range(t0): cover,soil=fr.tick(cover,soil,allL,kq,nbr,seed,t)
for t in range(t0,tq): cover,soil=fr.tick(cover,soil,L16,kq,nbr,seed,t)
M=dict(none=(0,None,1),today=(.5,None,1),tall_waste=(.5,full,1),tall_fruit=(.5,full,2))
st={n:np.zeros(S) for n in M}; R={n:np.zeros((2,4)) for n in M}; lowdump={n:0. for n in M}; tot=0.; dq=43/(4*4300)      # rows day/night, columns grass, plains, waste, of which fruit
for step in range(16*day):
    k=step%day; cover,soil=fr.tick(cover,soil,L16,kq,nbr,seed,tq+step)
    if k%EV!=2: continue
    sv=gc.sun_vector(p,start+step*43+22); raw=gc.sun_light(p,g,K,sv).astype(float); L=raw*land; tree=cover==255; ms=step>=12*day
    night=(g["nq"].astype(np.int64)@np.asarray(sv,np.int64))<=0
    if ms: tot+=L.sum()*43*EV
    for n,(sh,top,dr) in M.items():
        got=np.where(tree,L*sh,0); left=L-got
        if top is not None:
            h=np.where(tree,top*np.clip((.8-soil/65536.)/.4,0,1),0).astype(np.uint32); b=tt.blockers(tab,g["nq"],cover,h,sv)
            q=np.flatnonzero(b!=tt.NONE); l=L[q]*.5; left[q]-=l; got=got+np.bincount(b[q].astype(np.int64),weights=l,minlength=S)
        s=st[n]; dead=np.where(tree,0,s); s=np.where(tree,s,0)+got*43*EV; o=np.maximum(s-CAP,0); s-=o; d=s*(1-(1-dq*dr)**EV); st[n]=s-d
        if ms:
            sun=left*43*EV+o+d
            for i,m in enumerate((~night,night)): R[n][i]+=[(sun*(1-ss))[m].sum(),(sun*ss)[m].sum(),dead[m].sum(),d[m].sum()]
print("==",sys.argv[2],"  % of all sunlight, days 29-32        grass  plains  dead-tree waste | of which fruit")
for n in M:
    r=100*R[n]/tot
    for i,w in enumerate(("day side","night side")): print("%-11s %-11s"%(n,w),np.round(r[i],2))
    print("%-11s %-11s"%(n,"together"),np.round(r.sum(0),2),"waste share of night food %.0f %%"%(100*r[1,2]/max(r[1,:3].sum(),1e-9)))
