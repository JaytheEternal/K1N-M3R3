# Numbers behind the taller trees design (12/30/2026). CPU only, no creatures. Real forest rule, real sun, natural map.
# Usage: python -B tree-numbers.py PATH_TO_gpu SEED TOP_HEIGHT ... (for example 1 1.5 3 5)
import sys, math, types, time
sys.modules.setdefault('wgpu', types.ModuleType('wgpu')); sys.path.insert(0, sys.argv[1]); sys.dont_write_bytecode = True
import numpy as np, globe_cpu as gc, globe_geom as gg, forest_ref as fr, terrain
seed=int(sys.argv[2]); N=128; S=6*N*N; DAY=4300; TK=43; T0=time.time()
p=gc.GlobeParams(N=N,F=4,n0=1000,capacity=450000,seed=seed,sun_total=6000.0,bp_on=1,sun_split16=32768)
geom=gg.build_geom(N,d16=p.d16); K=gc.sun_K(p,geom); C=np.asarray(geom["centre"],float); C/=np.linalg.norm(C,axis=1,keepdims=True)
nbr=np.asarray(geom["nbr"],np.int64).reshape(S,4); terr=terrain.build(p,geom,K,regions=True,natural=True)
land=terr["light"]/65536.; plains=terr["split"]==65536; low=terr["kind"]==terrain.LOW
L16=np.where(low,0,fr.light16(geom["centre"])).astype(np.uint32); R=4*N/(2*math.pi); FR=gg.FRAMES.astype(float)
def sq_of(D):
    f=np.argmax(np.einsum("...j,fj->...f",D,FR[:,0]),-1); n=np.einsum("...j,...j",D,FR[f,0])
    g=lambda i: np.clip(((np.arctan(np.einsum("...j,...j",D,FR[f,i])/n)+math.pi/4)*N/(math.pi/2)).astype(int),0,N-1)
    return f*N*N+g(1)*N+g(2)
assert (sq_of(C)==np.arange(S)).all()
SUN=[]; 
for k in range(100):
    sv=gc.sun_vector(p,k*TK+21); SUN.append((np.array(sv,float)/32768, gc.sun_light(p,geom,K,sv).astype(float)*land))
def shadow(k,cover,height,top,reach=40):
    """nearest tree square that stands in the way of the sun, or -1, for each lit bare square; and its distance"""
    sv,L=SUN[k]; q=np.flatnonzero((cover==0)&(L>0)); c=C[q]; se=np.clip(c@sv,-1,1); el=np.arcsin(se)
    tan=sv-se[:,None]*c; tan/=np.maximum(np.linalg.norm(tan,axis=1,keepdims=True),1e-12); by=np.full(q.size,-1); far=np.zeros(q.size)
    for d in np.arange(.5,reach+.5,.5):
        x=d/R; hh=np.where(el+x<math.pi/2,R*(np.cos(el)/np.maximum(np.cos(el+x),1e-9)-1),np.inf)
        i=np.flatnonzero((by<0)&(hh<top))
        if i.size==0: break
        s=sq_of(math.cos(x)*c[i]+math.sin(x)*tan[i]); ok=(cover[s]==255)&(height[s]>hh[i]); by[i[ok]]=s[ok]; far[i[ok]]=d
    return q,by,far,L
def grown(cover,soil,top): return np.where(cover==255,top*np.clip((0.8-soil/65536.)/0.4,0,1),0)   # full height at soil 0.4
cover,soil,kq=fr.init_state(seed,S); age=np.zeros(S)
t=0
while t<4000:
    c2,soil=fr.tick(cover,soil,L16,kq,nbr,seed,t); age=np.where(c2==255,age+1,0); cover=c2; t+=1
H=[0]+[float(x) for x in sys.argv[3:]]; HALF=.5; dq=43/(4*4300); CAP=2.**30
st={(h,s):np.zeros(S) for h in H for s in (1,1.318)}; spill={k:0. for k in st}; A={h:dict(mv=0,own=0,tot=0,x=0,dist=[],w=[],loss=np.zeros(S),day=np.zeros(S),bday=np.zeros(S),noon=0,noont=0,store=[],full=[],dump=0.,evn=[]) for h in H}
a_=age[cover==255]/100; hh=grown(cover,soil,1)[cover==255]
print("cover of land %.3f; of planet %.3f; age med %.2f; full height share %.2f; age at which full: %.2f"%((cover[~low]==255).mean(),(cover==255).mean(),np.median(a_),(hh>=1).mean(),np.median(a_[(hh>=.99)&(hh<1)]) if ((hh>=.99)&(hh<1)).any() else -1))
for a in range(8): 
    m=(a_>=a)&(a_<a+1); print("  age %d-%d days: %.2f of trees, mean height %.2f of full"%(a,a+1,m.mean(),hh[m].mean() if m.any() else 0),end=";")
print()
D=10; M=6; EV=5       # days run, days measured from, shadows worked out at every 5th update only (20 a day)
for step in range(D*100):
    k=step%100; c2,soil=fr.tick(cover,soil,L16,kq,nbr,seed,t); t+=1; cover=c2
    if k%EV!=2: continue
    L=SUN[k][1]; tree=c2==255; ms=step>=M*100
    for h in H:
        got=np.where(tree,L*HALF,0)
        if h:
            q,by,far,_=shadow(k,c2,grown(c2,soil,h),h); b=by>=0; l=L[q[b]]*HALF; got=got+np.bincount(by[b],weights=l,minlength=S)
            if ms:
                a=A[h]; a["mv"]+=l.sum(); a["x"]+=l[plains[q[b]]!=plains[by[b]]].sum(); a["dist"].append(far[b][::7]); a["w"].append(l[::7]); a["loss"][q[b]]+=l; a["evn"].append(l.sum()/L[~tree].sum())
        if ms: a=A[h]; a["tot"]+=L.sum(); a["own"]+=L[tree].sum()*HALF; a["bday"]+=np.where(tree,0,L)
        for s in (1,1.318):
            z=st[(h,s)]; dead=(z>0)&~tree
            if ms and s==1: A[h]["dump"]+=z[dead].sum()
            z[~tree]=0; z+=got*s*43*EV; o=np.maximum(z-CAP,0); 
            if ms: spill[(h,s)]+=o.sum()/(43*EV*s)
            z-=o; z*=(1-dq)**EV
        if ms: A[h]["store"].append(st[(h,1)].sum()); A[h]["full"].append((st[(h,1)][tree]).mean()/CAP)
n=(cover[nbr]==255).sum(1); touch=(cover==0)&(n>0)&~low
for h in H:
    a=A[h]; print("TOP %.1f: own banks %.3f of all light; shadows move %.3f; spill clear %.4f, with 1.318 sun %.4f; standing store %.2f x today; dumped at death %.2f x today; store/cap mean %.2f"%(h,a["own"]/a["tot"],a["mv"]/a["tot"],spill[(h,1)]/a["tot"],spill[(h,1.318)]/a["tot"],np.mean(a["store"])/np.mean(A[0]["store"]),a["dump"]/A[0]["dump"],np.mean(a["full"])))
    if h:
        f=a["loss"]/np.maximum(a["bday"],1); ok=(a["bday"]>0)&~low; d=np.concatenate(a["dist"]); w=np.concatenate(a["w"]); o=np.argsort(d); cw=np.cumsum(w[o])/w.sum()
        print("   bare land loses %.3f; bare land (6 days) losing >10%%: %.2f >20%%: %.2f >30%%: %.2f; other food kind %.3f of moved; shadow length (by light) median %.1f, 90%% %.1f, 99%% %.1f; moved/bare light over the day min %.3f max %.3f"%(a["loss"].sum()/a["bday"].sum(),(f[ok]>.1).mean(),(f[ok]>.2).mean(),(f[ok]>.3).mean(),a["x"]/a["mv"],*[d[o][np.searchsorted(cw,x)] for x in (.5,.9,.99)],min(a["evn"]),max(a["evn"])))
# one day with the forest held still: shade by distance to the nearest tree
dist=np.where(cover==255,0,99)
for i in range(1,12): dist=np.where((dist==99)&((dist[nbr]==i-1).any(1)),i,dist)
for h in H[1:]:
    g=grown(cover,soil,h); lo=np.zeros(S); dy=np.zeros(S); sh=np.zeros(S); lit=np.zeros(S)
    for k in range(2,100,4):
        q,by,far,L=shadow(k,cover,g,h); b=by>=0; lo[q[b]]+=L[q[b]]*HALF; dy+=L; sh[q[b]]+=1; lit+=L>0
    print("TOP",h,"by distance to trees (share of day's light lost | share of daylight hours in shade):"," ".join("%d: %.2f|%.2f"%(i,lo[(dist==i)&~low].sum()/dy[(dist==i)&~low].sum(),sh[(dist==i)&~low].sum()/lit[(dist==i)&~low].sum()) for i in (1,2,3,4,6,8,11)))
print("%.0f s"%(time.time()-T0))
