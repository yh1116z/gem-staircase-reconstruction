import numpy as np, sys, json, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
def Rz(a): c,s=np.cos(a),np.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
A=np.load(sys.argv[1]+"_fw.npy"); B=np.load(sys.argv[2]+"_fw.npy")
cands=json.loads(sys.argv[3]); out=sys.argv[4]
fig,axs=plt.subplots(2,len(cands),figsize=(11*len(cands),20),squeeze=False)
for j,(yaw,t) in enumerate(cands):
    R=Rz(np.radians(yaw)); P=B[:,:3]@R.T+np.array(t)
    ax=axs[0,j]
    a=A[::4]; ax.scatter(a[:,0],a[:,1],c="0.75",s=0.05)
    upA=A[A[:,5]>0.85][::3]; ax.scatter(upA[:,0],upA[:,1],c=upA[:,2],cmap="viridis",s=0.1,vmin=-9,vmax=8)
    wB=np.abs(B[:,5])<0.3; ax.scatter(P[wB,0][::3],P[wB,1][::3],c="r",s=0.05,alpha=0.5)
    upB=B[:,5]>0.85; sc=ax.scatter(P[upB,0][::6],P[upB,1][::6],c=P[upB,2][::6],cmap="plasma",s=0.1,vmin=-9,vmax=8,alpha=0.5)
    ax.set_aspect("equal"); ax.set_title(f"yaw {yaw} t {t}: primary floor=viridis, Erfan floor=plasma, Erfan walls=red"); ax.grid(alpha=.3)
    # elevation profile along primary's principal direction
    ax=axs[1,j]
    ax.scatter(upA[:,0],upA[:,2],c="b",s=0.05,label="primary floor"); ax.scatter(P[upB,0][::4],P[upB,2][::4],c="r",s=0.05,label="Erfan floor")
    ax.set_xlabel("x"); ax.set_ylabel("height"); ax.legend(); ax.grid(alpha=.3)
plt.tight_layout(); plt.savefig(out,dpi=45)
