# How much waste would rotting wood give, and when? Today's forest rule (all trees alike), heights by dice, light taken from open ground AND other trees.
# Of what a tree earns: a share is burned (living), a share built (wood + seeds), the rest is fruit. Built energy rots only after the tree is dead (seeds that fail rot at once in the same heap).
# Usage: python -B rot-numbers.py PATH_TO_gpu PATH_TO_PROJECTS/trees SEED      CPU only, no creatures
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); gpu,trees,seed=sys.argv[1],sys.argv[2],int(sys.argv[3])
import types; sys.modules.setdefault('wgpu',types.ModuleType('wgpu')); sys.path[:0]=[gpu,trees]; sys.dont_write_bytecode=True
import numpy as np, globe_cpu as gc, globe_geom as gg, forest_ref as fr, tall_trees as tt
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'shade-and-speed.py')).read(); exec(src[src.index('def blockers_all'):src.index('for N,seed in')])
N=64; S=6*N*N; p=gc.GlobeParams(N=N,F=4,n0=1000,capacity=450000,seed=seed,sun_total=1500.0); g=gg.build_geom(N,d16=p.d16); K=gc.sun_K(p,g)
nbr=g["nbr"].astype(np.int64).reshape(S,4); L16=fr.light16(g["centre"]); tab=tt.Tables(N); full=tt.full_height(seed,S); c,so,kq=fr.init_state(seed,S)
for t in range(3000): c,so=fr.tick(c,so,L16,kq,nbr,seed,t)
HALF=(0.25,1,2,3); E=5; wood=np.zeros(S); heap={h:np.zeros(S) for h in HALF}; out={h:[0.,0.,0.,0.] for h in HALF}; sun=inc=opn=0.; dead0=0; st=np.zeros(S); today=[0.,0.]
for t in range(3000,6000):
    prev=c; c,so=fr.tick(c,so,L16,kq,nbr,seed,t); died=(prev==255)&(c==0); ms=t>=4500
    born=(prev==0)&(c==255)
    for h in HALF:
        heap[h][died]+=wood[died]
        if ms: out[h][3]+=heap[h][born].sum()
    if ms: dead0+=wood[died].sum(); today[0]+=st[died].sum()
    wood[died]=0; st[died]=0
    if t%E: continue
    sv=gc.sun_vector(p,(t%100)*43+22); n=(g["nq"].astype(np.int64)@np.array(sv,np.int64))<=0; L=gc.sun_light(p,g,K,sv).astype(float); hh=tt.height(c,so,full); by=blockers_all(tab,g["nq"],c,hh,sv)
    tr=c==255; b=by!=tt.NONE; got=np.where(tr,L*.5,0); q=np.flatnonzero(b); l=L[q]*.5; got[q[tr[q]]]-=l[tr[q]]; got+=np.bincount(by[q].astype(np.int64),weights=l,minlength=S)
    wood+=got; x=np.where(tr,L*.5,0); st=(st+x)*(1-(43/17200)*E) # wood here = everything earned; scaled by the built share below
    if ms: sun+=L.sum(); inc+=got.sum(); opn+=l[~tr[q]].sum()
    for h in HALF:
        r=heap[h]*(1-.5**(E/100/h)); heap[h]-=r
        if ms: o=out[h]; o[0]+=r.sum(); o[1]+=r[n].sum(); o[2]+=heap[h].sum()
print(f"seed {seed}: trees earn {inc/sun*100:.1f} % of sunlight ({opn/sun*100:.1f} from open ground). If a share s of it is built, waste from rot = s x {out[1][0]/sun*100:.1f} %; today's rule {today[0]/sun*100:.1f} %")
for b in (.25,.5,.75): print(f"   built {b:.2f}: {b*out[1][0]/sun*100:.1f} % of sunlight")
for h in HALF: o=out[h]; print(f"   half rotted after {h} days: {o[1]/o[0]*100:.0f} % falls at night; lying dead at any time = {o[2]/(1500/E)/(o[0]/15):.2f} days of rot; still there when a new tree starts {o[3]/dead0*100:.0f} %")
