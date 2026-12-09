import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
E=np.load("SRC_Erfan_Upper_fw.npy"); P=np.load("SRC_Youssef_Primary_fw.npy")
def prof(F,c,yaw,wmax=5.5,lo=-40,hi=60):
    ax=np.array([np.cos(np.radians(yaw)),np.sin(np.radians(yaw))]); pp=np.array([-ax[1],ax[0]])
    up=F[F[:,5]>0.9]; s=(up[:,:2]-c[:2])@ax; w=(up[:,:2]-c[:2])@pp
    m=np.abs(w)<wmax; s=s[m]; z=up[m,2]
    bins=np.arange(lo,hi,0.25); idx=np.digitize(s,bins)
    out=np.full(len(bins),np.nan); cnt=np.zeros(len(bins))
    for k in range(len(bins)):
        zz=z[idx==k]
        if len(zz)>20: out[k]=np.percentile(zz,20); cnt[k]=len(zz)
    return bins,out,s,z,w[m] if False else None
bP,pP,sP,zP,_=prof(P,np.array([-12.97,15.4]),-139.9)
bE,pE,sE,zE,_=prof(E,np.array([-3.96,1.19]),48.5)
np.save("profP.npy",np.c_[bP,pP]); np.save("profE.npy",np.c_[bE,pE])
# search shift s0 (E profile coordinate + s0 = P coordinate) and dz
best=[]
for s0 in np.arange(0,60,0.25):
    for dz in np.arange(4.8,6.4,0.02):
        k=int(round(s0/0.25)); a=pP[k:]; b=pE[:len(a)]+dz
        m=~np.isnan(a)&~np.isnan(b)
        if m.sum()<8: continue
        d=np.abs(a[m]-b[m]); best.append((np.mean(d<0.06),m.sum(),np.median(d),s0,dz))
best.sort(key=lambda r:(-r[0]*min(r[1],40),r[2]))
for r in best[:10]: print("frac<6cm %.2f overlap_bins %d median|dz| %.3f  s0 %.2f dz %.2f"%r)
s0,dz=best[0][3],best[0][4]
fig,ax=plt.subplots(2,1,figsize=(16,9))
ax[0].scatter(sP[::5],zP[::5],s=0.2,c="b",label="primary (along upper-band axis)"); ax[0].scatter(sE[::5]+s0,zE[::5]+dz,s=0.2,c="r",label=f"Erfan shifted s0={s0} dz={dz:.2f}")
ax[0].legend(); ax[0].grid(); ax[0].set_xlabel("distance along staircase axis (m)"); ax[0].set_ylabel("floor height (m, primary frame)")
ax[1].plot(bP,pP,"b.-",label="primary 20th pct floor"); ax[1].plot(bE+s0,pE+dz,"r.-",label="Erfan"); ax[1].grid(); ax[1].legend()
ax[1].set_xlim(s0-15,s0+40)
plt.tight_layout(); plt.savefig("profile.png",dpi=60)
