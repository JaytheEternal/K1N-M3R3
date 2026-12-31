# Checks of Claude-Null's numbers in answer 41, on the forests of the two study worlds, rebuilt from the forest rule alone. CPU only.
# Usage: python -B study-forests.py PATH_TO_gpu mixed|spec
import sys, types
sys.modules.setdefault('wgpu', types.ModuleType('wgpu')); sys.path.insert(0, sys.argv[1]); sys.dont_write_bytecode = True
import numpy as np, globe_cpu as gc, globe_geom as gg, forest_ref as fr, terrain, tall_trees as tt
# the study worlds: 30 days of forest before step 0; the map came on at the start of the lowlands runs, 32 days before their day "16" of stage 1's end
seed,start=dict(mixed=(1,258000),spec=(7,189200))[sys.argv[2]]; N=128; S=6*N*N; EV=5; CAP=2.**30; day=100
p=gc.GlobeParams(N=N,F=4,n0=1000,capacity=450000,seed=seed,sun_total=6000.0,bp_on=1,sun_split16=32768)
g=gg.build_geom(N,d16=p.d16); K=gc.sun_K(p,g); nbr=g["nbr"].astype(np.int64).reshape(S,4); terr=terrain.build(p,g,K,regions=True,natural=True)
land=terr["light"]/65536.; plains=terr["split"]==65536; low=terr["kind"]==terrain.LOW; allL=fr.light16(g["centre"]); L16=np.where(low,0,allL).astype(np.uint32)
tab=tt.Tables(N); full=tt.full_height(seed,S); lat=np.degrees(np.arcsin(g["nq"][:,2]/32768.)); z=g["nq"][:,2]
t0=3000+(start-32*4300)//43; tq=3000+start//43                 # map on; start of the runs (day 17)
cover,soil,kq=fr.init_state(seed,S)
for t in range(t0): cover,soil=fr.tick(cover,soil,allL,kq,nbr,seed,t)
for t in range(t0,tq): cover,soil=fr.tick(cover,soil,L16,kq,nbr,seed,t)
MODES=dict(today=(None,.8,.4,1),tall=(full,.8,.4,1),early=(full,.95,.6,1),drip2=(full,.8,.4,2))      # full height, soil at height 0 and at full height, drip x
A={n:dict(st=np.zeros(S),inc=0.,fruit=0.,waste=0.,spill=0.,by=np.zeros(S),bys=np.zeros((3,2))) for n in MODES}; dq=43/(4*4300)
tot=0.; mv=0.; near={"tall":np.zeros((12,2)),"even":np.zeros((12,2))}; swap=np.zeros(4); side=np.zeros((3,2,2)); inside=0; covs=[]; soilb=np.zeros((3,3)); second=np.zeros(S,int); was=cover==255; opn=np.zeros(2)
for step in range(16*day):
    k=step%day; prev=cover; cover,soil=fr.tick(cover,soil,L16,kq,nbr,seed,tq+step); second+=((prev==0)&(cover==255)); ms=step>=12*day
    if k%EV!=2: continue
    sv=gc.sun_vector(p,start+step*43+22); L=gc.sun_light(p,g,K,sv)*land; tree=cover==255
    if ms:
        tot+=L.sum(); covs.append((tree&~low).sum()/(~low).sum())
        dist=np.where(tree,0,11)
        for i in range(1,10): dist=np.where((dist==11)&((dist[nbr]==i-1).any(1)),i,dist)
    for n,(top,lo,hi,dr) in MODES.items():
        a=A[n]; got=np.where(tree,L*.5,0)
        if top is not None:
            h=np.where(tree,top*np.clip((lo-soil/65536.)/(lo-hi),0,1),0).astype(np.uint32)
            b=tt.blockers(tab,g["nq"],cover,h,sv); q=np.flatnonzero(b!=tt.NONE); s=b[q].astype(np.int64); l=L[q]*.5; got=got+np.bincount(s,weights=l,minlength=S)
            if ms:
                a["by"]+=np.bincount(s,weights=l,minlength=S); a["mv"]=a.get("mv",0)+l.sum()
                if n=="tall":
                    lost=np.zeros(S); lost[q]=l; opened=~tree&~low; f=l.sum()/L[~tree].sum()
                    for i in range(1,12):
                        m=opened&(dist==i); near["tall"][i]+=[lost[m].sum(),L[m].sum()]; near["even"][i]+=[L[m].sum()*f,L[m].sum()]
                    P=plains; swap+=[l[P[q]&~P[s]].sum()-l[~P[q]&P[s]].sum(), l[P[q]!=P[s]].sum(), (L[~tree&P].sum()*f-l[P[s]].sum()), l.sum()]
                    one=opened&(tree[nbr].sum(1)==1); which=np.argmax(tree[nbr],1); tr=nbr[np.arange(S),which]; pol=np.abs(z[tr])>np.abs(z)     # tree nearer the pole than the open square
                    off=np.abs(np.abs(z[tr])-np.abs(z))/32768.>.006
                    for bi,(x,y) in enumerate(((0,20),(20,45),(45,91))):
                        m=one&off&(np.abs(lat)>=x)&(np.abs(lat)<y)
                        for j,e in enumerate((~pol,pol)): side[bi,j]+=[lost[m&e].sum(),L[m&e].sum()]
                    third=np.searchsorted(np.quantile(full[~low],[1/3,2/3]),full); so=soil/65536.
                    for j in range(3): m=tree&(third==j); a["bys"][j]+=[np.bincount(s,weights=l,minlength=S)[m].sum(),m.sum()]
                    ex=np.bincount(s,weights=l,minlength=S)
                    for j,m in enumerate((tree&(so<.4),tree&(so>=.4)&(so<.6),tree&(so>=.6))): soilb[j,:2]+=[ex[m].sum(),m.sum()]
                    inside+=np.array([(tree&(tree[nbr].all(1))).sum(),tree.sum()])
        st=a["st"]
        if ms: a["waste"]+=st[~tree].sum()
        st[~tree]=0; st+=got*43*EV; o=np.maximum(st-CAP,0); st-=o; d=st*(1-(1-dq*dr)**EV); st-=d
        if ms: a["inc"]+=got.sum()*43*EV-o.sum(); a["fruit"]+=d.sum(); a["spill"]+=o.sum()/(43*EV)
T=A["today"]; print("== %s: forest on %.3f to %.3f of the land; second tree on %.3f of forest squares"%(sys.argv[2],min(covs),max(covs),((second+was)[(second+was)>0]>1).mean()))
print("today: fruit %.2f, waste %.2f of income"%(T["fruit"]/T["inc"],T["waste"]/T["inc"]))
for n in ("tall","early","drip2"):
    a=A[n]; df,dw=a["fruit"]-T["fruit"],a["waste"]-T["waste"]; print("%-6s moved %.4f of light, spill %.4f; income x %.2f fruit x %.2f waste x %.2f; extra light: fruit %.2f waste %.2f"%(n,a["mv"]/tot,a["spill"]/tot,a["inc"]/T["inc"],a["fruit"]/T["fruit"],a["waste"]/T["waste"],df/(df+dw),dw/(df+dw)))
print("light lost by distance 1,2,3,4,6,9,10+: tall",np.round(near["tall"][[1,2,3,4,6,9,11],0]/near["tall"][[1,2,3,4,6,9,11],1],3),"even",round(near["even"][1:,0].sum()/near["even"][1:,1].sum(),3))
print("food kind: net plains->grass %.4f of all light (gross %.3f of moved)"%(swap[0]/tot,swap[1]/swap[3]),"| even shade: plains food taken less plains food given %.4f of all light"%(swap[2]/tot))
print("extra light per tree, top third / bottom third of full height: %.1f; soil <.4, .4-.6, >.6 against the mean:"%((A["tall"]["bys"][2,0]/A["tall"]["bys"][2,1])/(A["tall"]["bys"][0,0]/A["tall"]["bys"][0,1])),np.round(soilb[:,0]/soilb[:,1]/(soilb[:,0].sum()/soilb[:,1].sum()),2))
print("trees with four tree neighbours %.2f; one tree beside: light lost with it on the equator side / polar side, by latitude <20, 20-45, >45:"%(inside[0]/inside[1]),np.round(side[:,:,0]/side[:,:,1],3).tolist())
y=np.sort(A["tall"]["by"])[::-1]; c=np.cumsum(y)/y.sum(); print("half of the moved light over days 29-32 goes to %.3f of the land squares"%((c<.5).sum()/(~low).sum()))
