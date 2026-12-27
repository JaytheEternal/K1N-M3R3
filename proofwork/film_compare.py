# film_compare.py -- stage 0: day 1 with bonds against day 1 of stage 0a without them, from the whole-world films; and body sizes per way of life. Reads only.
import sys; sys.path.insert(0,'gpu'); import numpy as np, film, body_stats as bs, bp_terrain
T='F:/Kinmere-data/bonding/'; W=("waste","grass","plains","own waste","everything")
print(bp_terrain.FILM_NAMES)
N=film.head(T+'trial/t1-film.bin')['N']
def look(f):
    out=[]
    for k,(t,c) in enumerate(film.looks(f)):
        if k<25: out.append(np.asarray(c).reshape(5,6,N,N).astype(np.float32))
        else: break
    return out
def pool(a,b): return a.reshape(6,N//b,b,N//b,b).sum((2,4))
R={n:look(T+f) for n,f in(('without','stage0a/0a-mixed-s1-film.bin'),('with','trial/t1-film.bin'))}
for n,L in R.items():
    print(n,len(L))
    for w in range(5):
        cor=[]; mv=[]; clump=[]
        for a,b in zip(L[12:],L[13:]):
            A,B=pool(a[w],4),pool(b[w],4); cor.append(np.corrcoef(A.ravel(),B.ravel())[0,1])
            x=a[w]; clump.append(x.var()/x.mean())
            # shift of each 32x32 tile that explains the next picture best
            P,Q=pool(a[w],2),pool(b[w],2); s=16; best=[]
            for f in range(6):
                for i in range(8,P.shape[1]-s-8,s):
                    for j in range(8,P.shape[1]-s-8,s):
                        q=P[f,i:i+s,j:j+s]
                        if q.sum()<60: continue
                        q=q-q.mean(); sc={}
                        for dx in range(-8,9,1):
                            for dy in range(-8,9,1):
                                r=Q[f,i+dx:i+dx+s,j+dy:j+dy+s]; r=r-r.mean(); sc[dx,dy]=(q*r).sum()/(np.sqrt((q*q).sum()*(r*r).sum())+1e-9)
                        m=max(sc,key=sc.get); best.append((2*np.hypot(*m),sc[m]))
            if best: mv.append(np.array(best).mean(0))
            if len(mv)>=3: break
        print('  %-10s picture stays alike %.3f | tile shift %.1f squares, match %.2f | clumping %.2f'%(W[w],np.mean(cor),*(np.mean(mv,0) if mv else (np.nan,np.nan)),np.mean(clump)))
t=bs.read(T+'trial/t1-bodies.csv'); m=t['t']==t['t'].max()
for w in range(5):
    q=m&(t['way']==w); n=t['n'][q].sum(); print(W[w],n,{k:round(100*t[v][q].sum()/n,1) for k,v in(('alone','s1'),('2','s2'),('3-4','s3'),('5-8','s5'),('9-16','s9'),('17-32','s17'),('33+','s33'))})
print('gave/n per way',[round(t['gave'][m&(t['way']==w)].sum()/t['n'][m&(t['way']==w)].sum()/2**20,4) for w in range(5)])
