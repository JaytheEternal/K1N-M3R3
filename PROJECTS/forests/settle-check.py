# Recheck of Claude-Null's numbers in answer 45: how long today's forest takes to settle. CPU only. Usage: python -B settle-check.py PATH_TO_gpu SEED
import sys,types; sys.modules.setdefault('wgpu',types.ModuleType('wgpu')); sys.path.insert(0,sys.argv[1]); sys.dont_write_bytecode=True
import numpy as np, globe_cpu as gc, globe_geom as gg, forest_ref as fr
N=64; S=6*N*N; seed=int(sys.argv[2]); g=gg.build_geom(N,d16=gc.GlobeParams(N=N,F=4,n0=1000,capacity=450000,seed=seed,sun_total=1500.0).d16)
nbr=g["nbr"].astype(np.int64).reshape(S,4); L=fr.light16(g["centre"]); c,so,kq=fr.init_state(seed,S); A=0; B=0; out=[]
for t in range(70000):
    p=c; c,so=fr.tick(c,so,L,kq,nbr,seed,t); A+=(c==255).sum(); B+=((p==0)&(c==255)).sum()
    if (t+1)%5000==0: out.append(f"day {(t+1)//100}: cover {A/5000/S:.2f} life {A/B/100:.1f} rested free {((c==0)&(so>=fr.S_GROW16)).mean():.2f}"); A=B=0
print("seed",seed,"(means of the 50 days before)"); print("\n".join(out))
