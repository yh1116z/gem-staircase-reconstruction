import numpy as np, sys, json, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
def Rz(a): c,s=np.cos(a),np.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
A=np.load("PTOP_fw.npy"); B=np.load("SRC_Erfan_Upper_fw.npy")
cands=[(10.81,[-12.92,9.25,5.53]),(16.48,[-14.31,7.56,5.53]),(23.93,[-16.09,10.98,5.54])]
fig,axs=plt.subplots(1,4,figsize=(40,11))
ax=axs[0]; w=np.abs(A[:,5])<0.3; ax.scatter(A[w,0],A[w,1],c=A[w,2],s=0.3,cmap="viridis"); ax.set_title("primary z>-2.6 vertical surfaces"); ax.set_aspect("equal"); ax.set_xlim(-48,5); ax.set_ylim(-45,30); ax.grid()
for ax,(yaw,t) in zip(axs[1:],cands):
    P=B[:,:3]@Rz(np.radians(yaw)).T+np.array(t)
    ax.scatter(A[w,0],A[w,1],c="b",s=0.2)
    wb=(np.abs(B[:,5])<0.3)&(P[:,2]<1.5); ax.scatter(P[wb,0],P[wb,1],c="r",s=0.2,alpha=0.6)
    ax.set_title(f"yaw {yaw}: primary walls blue, Erfan walls (z<1.5) red"); ax.set_aspect("equal"); ax.set_xlim(-48,5); ax.set_ylim(-45,30); ax.grid()
plt.tight_layout(); plt.savefig("zoom.png",dpi=40)
