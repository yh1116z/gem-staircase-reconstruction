import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
names=["SRC_Youssef_Primary","SRC_Erfan_Upper","SRC_Additional1"]
fig,axs=plt.subplots(1,3,figsize=(27,9))
for ax,n in zip(axs,names):
    F=np.load(n+"_f.npy"); F[:,3:6]=np.stack([F[:,3],-F[:,5],F[:,4]],1); np.save(n+"_fw.npy",F)
    up=F[:,5]>0.85; c=F[up]
    w=F[np.abs(F[:,5])<0.3]; d=F[F[:,5]<-0.85]
    ax.scatter(w[::3,0],w[::3,1],c="0.6",s=0.05)
    sc=ax.scatter(c[:,0],c[:,1],c=c[:,2],s=0.2,cmap="turbo")
    ax.set_aspect("equal"); ax.set_title(n+": upward faces coloured by height (m); grey = walls"); ax.grid(alpha=.3)
    plt.colorbar(sc,ax=ax,fraction=0.04)
    print(n,"floor-like area",c[:,6].sum().round(1),"wall",w[:,6].sum().round(1),"ceiling-like",d[:,6].sum().round(1),"total",F[:,6].sum().round(1))
plt.tight_layout(); plt.savefig("heightmaps.png",dpi=65)
