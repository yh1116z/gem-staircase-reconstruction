"""Stair-aligned analysis: heightmap in (s along flight, w across flight) from upward faces of both scans."""
import numpy as np, json
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
FS="/Users/youssefashraf/Documents/3D/GEM_Reconstruction/Working/Alignment/face_samples"
OUT="/Users/youssefashraf/Documents/3D/GEM_Reconstruction/Working/Polish"
def Rz(a):
    c,s=np.cos(np.radians(a)),np.sin(np.radians(a)); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
P=np.load(FS+"/SRC_Youssef_Primary_fw.npy"); E=np.load(FS+"/SRC_Erfan_Upper_fw.npy").copy()
E[:,:3]=E[:,:3]@Rz(171.6).T+np.array([-58.402,-17.949,5.79]); E[:,3:6]=E[:,3:6]@Rz(171.6).T
A=np.vstack([np.c_[P,np.zeros(len(P))],np.c_[E,np.ones(len(E))]]); A[:,2]+=8.2039   # z: ground = 0
yaw=np.radians(-139.9); ax=np.array([np.cos(yaw),np.sin(yaw)]); pp=np.array([-ax[1],ax[0]]); c0=np.array([-12.97,15.4])
s=(A[:,:2]-c0)@ax; w=(A[:,:2]-c0)@pp
np.save(OUT+"/sw.npy",np.c_[s,w])
up=A[:,5]>0.9
fig,axs=plt.subplots(2,1,figsize=(30,16))
sc=axs[0].scatter(s[up][::3],w[up][::3],c=A[up,2][::3],s=0.3,cmap="turbo"); axs[0].set_aspect("equal"); axs[0].grid(alpha=.3); plt.colorbar(sc,ax=axs[0])
axs[0].set_title("plan in stair frame (s along flight, w across); colour = height")
band=up&(np.abs(w)<4)
axs[1].scatter(s[band][::2],A[band,2][::2],s=0.2,c=A[band,7][::2],cmap="coolwarm"); axs[1].grid(alpha=.3); axs[1].set_title("profile |w|<4: height vs s (blue primary, red Erfan)")
axs[1].set_xticks(np.arange(-60,100,5))
plt.tight_layout(); plt.savefig(OUT+"/stair_frame.png",dpi=45)
print("s range",s.min(),s.max(),"w range",w.min(),w.max())
