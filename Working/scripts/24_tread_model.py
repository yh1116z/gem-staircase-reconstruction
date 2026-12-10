"""Measured step model S(u): list of treads (u0,u1,z) from the mode of floor heights across the full width."""
import numpy as np, json
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
A=np.load("combined_faces_gem_z.npy"); R=json.load(open("erfan_refine2.json")); U=np.array(R["U"]); V=np.array([-U[1],U[0]])
u=A[:,:2]@U; v=A[:,:2]@V; z=A[:,2]; up=A[:,5]>0.97
BW=0.05; u0=-6.0; u1=82.0; nb=int((u1-u0)/BW)
mode=np.full(nb,np.nan); wsum=np.zeros(nb)
k=((u-u0)/BW).astype(int); sel=up&(k>=0)&(k<nb)&(v>-30)&(v<46)
for b in range(nb):
    m=sel&(k==b)
    if m.sum()<20: continue
    h,e=np.histogram(z[m],bins=np.arange(-0.5,15,0.02),weights=A[m,6]); i=np.argmax(h)
    if h[i]<0.02: continue
    zz=z[m]; w=A[m,6]; near=np.abs(zz-(e[i]+0.01))<0.03; mode[b]=np.average(zz[near],weights=w[near]); wsum[b]=h[i]
uu=u0+(np.arange(nb)+0.5)*BW
# segment into flat treads: runs where |dz|<1.5cm between neighbours; risers in between
treads=[]; cur=None
for b in range(nb):
    if np.isnan(mode[b]): continue
    if cur and abs(mode[b]-cur["zs"][-1])<0.035 and uu[b]-cur["u1"]<0.3: cur["u1"]=uu[b]+BW/2; cur["zs"].append(mode[b])
    else:
        if cur: treads.append(cur)
        cur={"u0":uu[b]-BW/2,"u1":uu[b]+BW/2,"zs":[mode[b]]}
treads.append(cur)
T=[(t["u0"],t["u1"],float(np.median(t["zs"]))) for t in treads if t["u1"]-t["u0"]>=0.15]
rises=np.diff([t[2] for t in T]); runs=[T[i+1][0]-T[i][0] for i in range(len(T)-1)]
json.dump({"bin":BW,"treads":T},open("treads_raw.json","w"),indent=0)
print("treads",len(T)); print("rise median",np.median(rises[(rises>0.05)&(rises<0.3)]),"run median",np.median(np.array(runs)[(rises>0.05)&(rises<0.3)]))
fig,ax=plt.subplots(4,1,figsize=(34,22))
for i,(a,b) in enumerate([(-6,16),(16,38),(38,60),(60,82)]):
    m=(uu>a)&(uu<b); ax[i].plot(uu[m],mode[m],'.',ms=3)
    for t in T:
        if t[1]>a and t[0]<b: ax[i].plot([t[0],t[1]],[t[2],t[2]],'r-',lw=1.5)
    ax[i].set_xticks(np.arange(a,b+.01,0.5)); ax[i].grid(alpha=.35); ax[i].tick_params(labelsize=7)
plt.tight_layout(); plt.savefig("treads.png",dpi=40)
