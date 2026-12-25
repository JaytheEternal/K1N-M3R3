# Lowlands spec TR1 driver: python low-toy-driver.py low-toy-jobs.json out.jsonl (needs numpy, numba)
import sys, os, json, time, numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from multiprocessing import Pool
import kin_toy_low
P=np.eye(4)
MIX={'2+3':[0,0,.5,.5],'0+3':[.5,0,0,.5],'0+2':[.5,0,.5,0],'0+1':[.5,.5,0,0],'1+2':[0,.5,.5,0],'even':[.3,.2,.35,.15]}
def go(job):
    t0=time.time(); j=dict(job); name=j.pop('name'); L=j.pop('L',512); Wd=j.pop('W',16); days=j.pop('days'); seed=j.pop('seed'); start=j.pop('start'); warm=j.pop('warm',0); keep=j.pop('keep',None)
    S=L*Wd; cap=S*8; n0=int(S*3.5); rng=np.random.default_rng(seed); A=np.zeros((cap,4)); K=np.zeros(cap,np.int64)
    if start=='pure': g=rng.choice(4,n0,p=[.345,.177,.342,.136]); A[:n0]=P[g]; K[:n0]=g
    if start=='pure+mix':   # 84 % pure guilds, 4 % of each mixed type
        g=rng.choice(8,n0,p=np.r_[np.array([.345,.177,.342,.136])*.84,[.04]*4]); D=np.vstack([P]+[np.array(MIX[k]) for k in MIX]); A[:n0]=D[g]; K[:n0]=g
    if start.startswith('evolved'):   # diets of an evolved population, optionally + 4 % of each pure guild
        d=np.load(j.pop('diets')); A[:n0]=d[rng.integers(len(d),size=n0)]; K[:n0]=8
        if start=='evolved+pure':
            u=rng.random(n0)
            for g in range(4): m=(u>=.04*g)&(u<.04*(g+1)); A[:n0][m]=P[g]; K[:n0][m]=g
    if start=='mixed': A[:n0]=rng.dirichlet([3,2,3.5,1.5],n0)
    T=A.copy(); E=np.zeros(cap); E[:n0]=rng.uniform(.3,1.7,n0)
    b=rng.random((L//8,Wd//8))<.15; fo=np.kron(b,np.ones((8,8))).ravel().astype(np.int64)
    p=dict(sun=6000/98304,day=4300,steady=0,scatter=0,price=0.,sigma=.005,seas=0.,rec_every=2150,absr=.5,hz=0.,death_all=0.,mixcap=0.,drip=.0005,jump=0,wash=0.,flow=0.,conv=-1,CD=np.zeros((1,4)),torpor=0.)
    sp=j.pop('sun_patch',0); sm=np.full(S,.5)
    if sp:   # sp = contrast: 32 x 16 stretches where the sun's share on food 2 is .5 +- sp/2
        pw=j.pop('patch_w',32); sm=np.repeat(np.where((np.arange(L)//pw)%2==0,.5-sp/2,.5+sp/2),Wd)
    lit=np.ones(S)
    va=j.pop('valleys',0); anyw=j.pop('washany',0)
    if va:   # 32-wide strips: sun food 0, 2, 0, dark, 2, 0, 2, dark; total sunlight kept
        q=(np.arange(L)//32)%8; sm=np.repeat(np.array([0,1,0,.5,1,0,1,.5])[q],Wd).astype(float); lit=np.repeat(np.where((q==3)|(q==7),0.,4/3),Wd)
    if va==2: sm=np.full(S,.5)   # valleys only: same sun-food mix in every lit place
    dark=np.flatnonzero(lit==0) if (lit==0).any() else np.zeros(1,np.int64)
    if j.pop('washforest',0): dark=np.flatnonzero(fo)   # wash into the forest squares that already exist
    if anyw: dark=np.arange(S)   # sham: the same waste is moved, but to anywhere
    if j.pop('blocks',0):   # 32 x 32 blocks as planned on each 128 x 128 face: a lowland at (i, [1,3,0,2][i]), the rest by checkerboard
        bi=(np.arange(L)//32)%4; bj=(np.arange(Wd)//32)%4; I,Jj=np.meshgrid(bi,bj,indexing='ij'); lowb=np.array([1,3,0,2])[I]==Jj
        lit=np.where(lowb,0.,4/3).ravel(); foodr=j.pop('regions',0); sm=(np.where(lowb,.5,((I+Jj)%2).astype(float)) if foodr else np.full((L,Wd),.5)).ravel().astype(float)
        dark=np.flatnonzero(lit==0)
        if anyw: dark=np.arange(S)
    j.pop('regions',0)
    dirx=np.zeros(L,np.int64); low=np.flatnonzero(lit[::Wd]==0)
    if len(low) and len(low)<L:
        for i in range(L):
            if lit[i*Wd]>0:
                d=(low-i+L//2)%L-L//2; dirx[i]=int(np.sign(d[np.abs(d).argmin()]))
    cd=j.pop('convert',None)
    if cd: p['CD']=np.array([MIX.get(c,P[int(c[1])] if c[0]=='g' else None) for c in cd],float); p['conv']=int(j.pop('at',1)*4300)
    if j.pop('forest_food',0): sm=fo.astype(float)
    bd=j.pop('band',0.); band=np.ones(L)
    if bd: band=1+bd*((np.arange(L)//64)%4)/3.   # four steps of rising upkeep, up to 1+bd
    p.update(j)
    o,x,y,E,A,T,al,fam=kin_toy_low.run(L,Wd,int(days*4300),seed,A,T,K,E,int(warm*4300),cap=cap,forest=fo,split_map=sm,band=band,lit=lit,dark=dark,dirx=dirx,isdark=(lit==0),**p)
    if keep: np.savez(keep,A=A[al],x=x[al],y=y[al],fam=fam[al])
    ph=np.floor(8*(((x[al]/L+int(days*4300)%4300/4300)+1/16)%1)).astype(int)   # 0 noon, 2 dusk side or dawn side, 4 midnight
    r=dict(job); r['phase']=np.array([[int(((ph==q)&(K[al]==k)).sum()) for k in range(12)] for q in range(8)]).tolist(); r['breadth_phase']=[float(np.mean(1/(A[al][ph==q]**2).sum(1))) if (ph==q).any() else None for q in range(8)]
    we=(A[al][:,1]+A[al][:,3])>=.75; low=lit[(x[al].astype(int)%L)*Wd+y[al].astype(int)%Wd]==0
    r['waste_eaters_in_lowland']=[float(we[low].mean()) if low.any() else None, float(we[~low].mean()), float(low.mean())]
    r['out']=o.round(4).tolist(); r['sec']=time.time()-t0
    return r
if __name__=='__main__':
    jobs=json.load(open(sys.argv[1])); 
    with Pool(4) as pool, open(sys.argv[2],'a') as f:
        for r in pool.imap_unordered(go,jobs): f.write(json.dumps(r)+'\n'); f.flush(); print(r['name'],r['seed'],round(r['sec']),flush=True)
