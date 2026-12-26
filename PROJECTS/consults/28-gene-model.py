import numpy as np
PW=np.array([.10,.20,.22,.08,.40])
def world(a):
    """k28 without redraw, plus a WITHIN-FAMILY reading: every 9 births (a day) creatures are compared with others that share
    an ancestor one day earlier: does a higher gene leave more descendants one day later? Numerators and denominators per day, way, gene."""
    s0,sb,s,c,seed=a; mig=5e-4; sw=.005; D=16; n=2500; N=D*n; step=.05; P=9; ng=10
    r=np.random.default_rng([seed,int(s0*1000),int(sb*1e5),int(s*1000)+500,int(c*1000),0,29])
    b=(s0*r.standard_normal(N)).astype(np.float32); G=r.random((ng,N),dtype=np.float32)
    way=r.choice(5,N,p=PW); off=np.arange(D)[:,None]; anc=np.arange(N); snap=None; clade=anc
    num=np.zeros((17,5,ng)); den=np.zeros((17,5,ng)); day=0
    for k in range(1,154):
        f=(b+G[0]*(s-c*G[1])).reshape(D,n); w=np.exp((f-f.max(1,keepdims=True)).astype(float)); cc=np.cumsum(w,1); cc/=cc[:,-1:]
        i=np.searchsorted((cc+off).ravel(),(r.random((D,n))+off).ravel()).clip(0,N-1)
        m=r.random(N)<mig; i[m]=r.integers(0,N,m.sum())
        b=b[i]+sb*r.standard_normal(N,dtype=np.float32); way=way[i]; anc=anc[i]
        q=r.random(N)<sw; way[q]=r.choice(5,q.sum(),p=PW)
        G=np.clip(G[:,i]+step*r.standard_normal((ng,N),dtype=np.float32),0,1)
        if k%P==0:
            if snap is not None:
                Gs,ws,cl=snap; off_n=np.bincount(anc,minlength=N).astype(float)
                key=cl.astype(np.int64)*5+ws; u,inv=np.unique(key,return_inverse=True); cnt=np.bincount(inv)
                wm=(np.bincount(inv,off_n)/cnt)[inv]
                for g in range(ng):
                    x=Gs[g].astype(float); x=x-(np.bincount(inv,x)/cnt)[inv]
                    num[day,:,g]=np.bincount(ws,x*(off_n-wm),5); den[day,:,g]=np.bincount(ws,x*x,5)
            clade=anc; snap=(G.copy(),way.copy(),clade); anc=np.arange(N); day+=1
        if k==150:
            cn=np.bincount(way,minlength=5); M=np.array([np.bincount(way,g,5)/np.maximum(cn,1) for g in G]).T
            t=np.quantile(G[1],[1/3,2/3]); th=[]
            for z in (G[1]<=t[0],G[1]>=t[1]): th.append(np.array([np.bincount(way[z],g[z],5)/np.maximum(np.bincount(way[z],minlength=5),1) for g in G]).T)
    return dict(a=a,m=M,lo=th[0],hi=th[1],num=num,den=den)
