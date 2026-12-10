import numpy as np, json
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
FS="/Users/youssefashraf/Documents/3D/GEM_Reconstruction/Working/Alignment/face_samples"; OUT="/Users/youssefashraf/Documents/3D/GEM_Reconstruction/Working/Polish"
def Rz(a):
    c,s=np.cos(np.radians(a)),np.sin(np.radians(a)); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
DZ=8.2039
P=np.load(FS+"/SRC_Youssef_Primary_fw.npy"); Eo=np.load(FS+"/SRC_Erfan_Upper_fw.npy")
YAW0,T0=171.6,np.array([-58.402,-17.949,5.79])
E=Eo.copy(); E[:,:3]=E[:,:3]@Rz(YAW0).T+T0; E[:,3:6]=E[:,3:6]@Rz(YAW0).T
# pivot: Erfan shared-landing centroid
land=(np.abs(E[:,2]+DZ-7.18)<0.25)&(E[:,5]>0.95); piv=E[land,:3].mean(0); piv[2]=0
DYAW=-184.95-(-187.9)
def erfan_pose(dyaw, du, dz, U):
    X=E.copy(); X[:,:3]=(X[:,:3]-piv)@Rz(dyaw).T+piv; X[:,3:6]=X[:,3:6]@Rz(dyaw).T
    X[:,:2]+=du*U; X[:,2]+=dz; return X
a=np.radians(-184.95); U=np.array([np.cos(a),np.sin(a)]); V=np.array([-U[1],U[0]])
E1=erfan_pose(DYAW,0,0,U)
def prof(X, lo, hi, binw=0.05):
    m=X[:,5]>0.95; u=X[m,:2]@U; z=X[m,2]+DZ
    k=np.floor((u-lo)/binw).astype(int); ok=(k>=0)&(k<int((hi-lo)/binw))
    nb=int((hi-lo)/binw); out=np.full(nb,np.nan)
    for i in np.unique(k[ok]):
        zz=z[ok][k[ok]==i]
        if len(zz)>15: out[i]=np.percentile(zz,20)
    return out
uP=P[P[:,5]>0.95,:2]@U; uE=E1[E1[:,5]>0.95,:2]@U
lo=min(uP.min(),uE.min()); hi=max(uP.max(),uE.max()); print("u range",lo,hi)
pp=prof(P,lo,hi); pe=prof(E1,lo,hi)
# refine du, dz on overlap via profile matching
best=None
for du in np.arange(-3,3.01,0.05):
    sh=int(round(du/0.05)); pe_s=np.roll(pe,sh)
    if sh>0: pe_s[:sh]=np.nan
    elif sh<0: pe_s[sh:]=np.nan
    ok=~np.isnan(pp)&~np.isnan(pe_s)
    if ok.sum()<40: continue
    d=pp[ok]-pe_s[ok]; dz=np.median(d); r=np.mean(np.abs(d-dz)<0.04)
    if best is None or r>best[0]: best=(r,du,dz,ok.sum())
print("refine: share within 4cm",round(best[0],3),"du",round(best[1],2),"dz",round(best[2],3),"overlap bins",best[3])
json.dump({"pivot_blender":piv.tolist(),"dyaw":DYAW,"du":best[1],"dz":best[2],"U":U.tolist(),"share":best[0]},open(OUT+"/erfan_refine2.json","w"),indent=1)
E2=erfan_pose(DYAW,best[1],best[2],U); pe2=prof(E2,lo,hi)
uu=lo+np.arange(len(pp))*0.05
fig,ax=plt.subplots(2,1,figsize=(34,14))
ax[0].plot(uu,pp,'b.',ms=2,label="primary"); ax[0].plot(uu,pe2,'r.',ms=2,label="erfan refined"); ax[0].legend(); ax[0].grid(alpha=.3); ax[0].set_xticks(np.arange(int(lo),int(hi)+1,2))
m=P[:,5]>0.95; ax[1].scatter(P[m,:2][::4]@U,P[m,:2][::4]@V,s=.2,c=P[m,2][::4],cmap="turbo"); m2=E2[:,5]>0.95; ax[1].scatter(E2[m2,:2][::4]@U,E2[m2,:2][::4]@V,s=.2,c=E2[m2,2][::4],cmap="turbo"); ax[1].set_aspect("equal"); ax[1].grid(alpha=.3)
plt.tight_layout(); plt.savefig(OUT+"/step_profile.png",dpi=45)
np.save(OUT+"/profile_primary.npy",np.c_[uu,pp]); np.save(OUT+"/profile_erfan.npy",np.c_[uu,pe2])
