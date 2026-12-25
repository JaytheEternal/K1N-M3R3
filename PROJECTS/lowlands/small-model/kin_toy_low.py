# Lowlands spec TR1 small model: Kinmere feeding rules on a flat belt (numba). Used by low-toy-driver.py
import numpy as np, numba as nb, math
@nb.njit(cache=True)
def run(L, W, steps, seed, A, T, K, E0, warm, sun, day, steady, scatter, price, sigma, split_map, band, seas, rec_every, absr, hz, death_all, cap, forest, mixcap, drip, jump, conv, CD, torpor, lit, dark, wash, flow, dirx, isdark):
    # A,T: (cap,4) diet and idle twin; alive mask from E0>0. Kinmere rules on a flat torus, float energy (units of Q)
    np.random.seed(seed)
    S=L*W
    F=np.full((4,S),0.03); F2=np.zeros((4,S)); D=np.zeros((4,S))
    x=np.random.random(cap)*L; y=np.random.random(cap)*W
    vx=np.zeros(cap); vy=np.zeros(cap); E=E0.copy()
    alive=E>0
    free=np.empty(cap,np.int64); nf=0
    for i in range(cap-1,-1,-1):
        if not alive[i]: free[nf]=i; nf+=1
    sq=np.zeros(cap,np.int64)
    store=np.zeros(S)
    nrec=steps//rec_every
    out=np.zeros((nrec,40))
    births=np.zeros(5); deaths=np.zeros(5)
    fam=np.arange(cap)   # every founder starts its own family
    # list of creature squares for scatter
    order=np.empty(cap,np.int64); pool=np.zeros(4)
    for t in range(steps):
        r=0
        if wash>0:
            for ch in (1,3):
                q=pool[ch]/len(dark); pool[ch]=0.0
                for s in dark: F[ch,s]+=q
        for s in range(S):
            c=1.0 if steady else math.pi*max(0.0,math.cos(2*math.pi*((s//W)/L+(t%day)/day)))
            li=sun*c*lit[s]
            if forest[s]:
                b=0.5*li; li-=b; store[s]+=b; dr=store[s]*drip; store[s]-=dr; li+=dr
            f=split_map[s]
            if seas>0: f=min(1.0,max(0.0,0.5+seas*math.sin(2*math.pi*t/(4*day))))
            F[0,s]+=li*(1-f); F[2,s]+=li*f
        for ch in range(4):
            for i in range(L):
                iu=(i-1)%L; idn=(i+1)%L
                for j in range(W):
                    F2[ch,i*W+j]=(0.6*F[ch,i*W+j]+0.1*(F[ch,iu*W+j]+F[ch,idn*W+j]+F[ch,i*W+(j-1)%W]+F[ch,i*W+(j+1)%W]))*0.999
        F,F2=F2,F
        if flow>0:   # the two wastes slide one square per step (share `flow`) towards the nearest dark lowland
            for ch in (1,3):
                F2[ch,:]=F[ch,:]
                for s in range(S):
                    dx=dirx[s//W]
                    if dx!=0:
                        q=flow*F[ch,s]; F2[ch,s]-=q; F2[ch,((s//W+dx)%L)*W+s%W]+=q
                for s in range(S): F[ch,s]=F2[ch,s]
        D[:]=0
        no=0
        for i in range(cap):
            if alive[i]:
                sq[i]=(int(x[i])%L)*W+int(y[i])%W
                order[no]=i; no+=1
                for ch in range(4): D[ch,sq[i]]+=A[i,ch]*absr
        mut = t>=warm
        if t==conv:   # turn a random 4 % each into the rows of CD (types 4..)
            for k in range(no):
                i=order[k]; u=np.random.random()/0.04
                if u<CD.shape[0]:
                    for ch in range(4):
                        D[ch,sq[i]]+=(CD[int(u),ch]-A[i,ch])*absr; A[i,ch]=CD[int(u),ch]
                    K[i]=4+int(u)
        for k in range(no):
            i=order[k]; s=sq[i]; g=0.0; h=0.0
            mx=0.0
            for ch in range(4):
                d=D[ch,s]; q=A[i,ch]*absr
                if d>1.0: q/=d
                g+=q*F[ch,s]
                if hz>0 and (ch==1 or ch==3):
                    h+=F[ch,s]*absr*hz*max(0.0,1-A[i,ch]-A[i,(ch+3)%4])
            if price>0:   # breadth price: 1 - price*(1-sum a^2)/(3/4)
                b=(1-(A[i,0]**2+A[i,1]**2+A[i,2]**2+A[i,3]**2))/0.75
                g2=g*(1-price*max(0.0,b-mixcap)/(1-mixcap)); 
                g=g2
            E[i]=max(0.0,E[i]+g-h)
        for ch in range(4):
            for s in range(S):
                d=D[ch,s]; F[ch,s]*= (1-min(1.0,d))
        for k in range(no):
            i=order[k]; am=0.01*E[i]; E[i]-=am
            if scatter: s=sq[order[np.random.randint(no)]]
            else: s=sq[i]
            for ch in range(4):
                z=am*A[i,ch]
                if wash>0 and (ch==0 or ch==2):   # part of the two wastes is washed into the dark lowlands
                    pool[(ch+1)%4]+=wash*z; z*=1-wash
                F[(ch+1)%4,s]+=z
        for k in range(no):
            i=order[k]
            vx[i]=0.9*vx[i]+0.1*np.random.normal(); vy[i]=0.9*vy[i]+0.1*np.random.normal()
            v2=vx[i]**2+vy[i]**2
            if v2>1: 
                q=1/math.sqrt(v2); vx[i]*=q; vy[i]*=q; v2=1.0
            x[i]=(x[i]+vx[i])%L; y[i]=(y[i]+vy[i])%W
            cst=0.01*band[int(x[i])%L]+0.05*v2
            if torpor>0 and E[i]<0.5: cst*=1-torpor
            E[i]-=cst
            if jump: x[i]=np.random.random()*L; y[i]=np.random.random()*W
            m=0; mx=A[i,0]
            for ch in range(1,4):
                if A[i,ch]>mx: mx=A[i,ch]; m=ch
            if mx<0.5: m=4
            if death_all>0 and E[i]>1e-6 and np.random.random()<death_all:   # random death; its energy goes back as sun food
                q2=(int(x[i])%L)*W+int(y[i])%W; F[0,q2]+=0.5*E[i]; F[2,q2]+=0.5*E[i]; E[i]=0.0
            if E[i]<1e-6:
                alive[i]=False; free[nf]=i; nf+=1; deaths[m]+=1
            elif E[i]>=2.0 and nf>0:
                nf-=1; j=free[nf]; alive[j]=True; births[m]+=1
                E[i]*=0.5; E[j]=E[i]; vx[j]=0; vy[j]=0
                x[j]=(x[i]+0.5*np.random.normal())%L; y[j]=(y[i]+0.5*np.random.normal())%W
                K[j]=K[i]; fam[j]=fam[i]
                for G in (A,T):
                    tot=0.0
                    for ch in range(4):
                        z=G[i,ch]
                        if mut and sigma>0: z=max(0.0,z+sigma*np.random.normal())
                        G[j,ch]=z; tot+=z
                    for ch in range(4): G[j,ch]/=tot
        if (t+1)%rec_every==0:
            r=(t+1)//rec_every-1
            n=0
            for i in range(cap):
                if alive[i]:
                    if A[i,1]+A[i,3]>=0.75: out[r,37]+=1
                    if isdark[(int(x[i])%L)*W+int(y[i])%W]:
                        out[r,38]+=1
                        if A[i,1]+A[i,3]>=0.75: out[r,39]+=1
                    out[r,25+K[i]]+=1; n+=1; m=0; mx=A[i,0]; mt=T[i,0]
                    for ch in range(4):
                        out[r,6+ch]+=A[i,ch]
                        if A[i,ch]>mx: mx=A[i,ch]; m=ch
                        if T[i,ch]>mt: mt=T[i,ch]
                    out[r,10]+=mx; out[r,11]+=mt
                    if mx<0.5: m=4
                    if mx>0.9: out[r,12]+=1
                    if mt<0.5: out[r,13]+=1
                    out[r,1+m]+=1
                    out[r,14]+=A[i,0]*A[i,1]+A[i,1]*A[i,2]+A[i,2]*A[i,3]+A[i,3]*A[i,0]
            out[r,0]=n
            if n>0: out[r,6:15]/=n
            for g in range(5): out[r,15+g]=births[g]; out[r,20+g]=deaths[g]
            births[:]=0; deaths[:]=0
            if n==0: break
    return out, x, y, E, A, T, alive, fam
