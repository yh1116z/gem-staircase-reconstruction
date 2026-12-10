import numpy as np, json
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
FS="/Users/youssefashraf/Documents/3D/GEM_Reconstruction/Working/Alignment/face_samples"; OUT="/Users/youssefashraf/Documents/3D/GEM_Reconstruction/Working/Polish"
def Rz(a):
    c,s=np.cos(np.radians(a)),np.sin(np.radians(a)); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
DZ=8.2039; R=json.load(open(OUT+"/erfan_refine2.json")); U=np.array(R["U"]); V=np.array([-U[1],U[0]]); piv=np.array(R["pivot_blender"])
P=np.load(FS+"/SRC_Youssef_Primary_fw.npy"); E=np.load(FS+"/SRC_Erfan_Upper_fw.npy").copy()
E[:,:3]=E[:,:3]@Rz(171.6).T+np.array([-58.402,-17.949,5.79]); E[:,3:6]=E[:,3:6]@Rz(171.6).T
E[:,:3]=(E[:,:3]-piv)@Rz(R["dyaw"]).T+piv; E[:,3:6]=E[:,3:6]@Rz(R["dyaw"]).T; E[:,:2]+=R["du"]*U; E[:,2]+=R["dz"]
A=np.vstack([np.c_[P,np.zeros(len(P))],np.c_[E,np.ones(len(E))]]); A[:,2]+=DZ
np.save(OUT+"/combined_faces_gem_z.npy",A)
u=A[:,:2]@U; v=A[:,:2]@V; z=A[:,2]; up=A[:,5]>0.95
res={}
# --- step heights: tread level histogram on flights
for name,(u0,u1) in {"primary_flight":(-2,26),"erfan_flights":(45,66)}.items():
    m=up&(u>u0)&(u<u1)
    h,_=np.histogram(z[m],bins=np.arange(0,14,0.01),weights=A[m,6])
    h=h-h.mean(); ac=np.correlate(h,h,"full")[len(h)-1:]; lag=np.argmax(ac[8:30])+8
    # tread depth: periodicity of z vs u along a narrow lane
    res[name]={"rise_m":lag*0.01}
    # run: for each tread level, u extent ; use slope of flight
    zz=z[m]; uu=u[m]; A_=np.vstack([uu,np.ones_like(uu)]).T; k,b=np.linalg.lstsq(A_,zz,rcond=None)[0]
    res[name]["mean_slope"]=round(float(k),4); res[name]["run_m_if_uniform"]=round(lag*0.01/max(k,1e-6),3)
# vertical surfaces: walls parallel to climb (normal ~ +-V) and across (normal ~ +-U)
vert=np.abs(A[:,5])<0.2; nv=np.abs(A[:,3:5]@V)>0.95; nu=np.abs(A[:,3:5]@U)>0.95
fig,ax=plt.subplots(3,1,figsize=(30,18))
m=vert&nv&(z>1.5); h,e=np.histogram(v[m],bins=np.arange(v.min(),v.max(),0.25),weights=A[m,6]); ax[0].bar(e[:-1],h,width=0.25); ax[0].set_title("vertical area (z>1.5 m) with normal along V, by v position (walls parallel to climb)"); ax[0].grid(alpha=.3)
m2=vert&nu&(z>1.5); h2,e2=np.histogram(u[m2],bins=np.arange(u.min(),u.max(),0.25),weights=A[m2,6]); ax[1].bar(e2[:-1],h2,width=0.25); ax[1].set_title("vertical area, normal along U, by u"); ax[1].grid(alpha=.3)
mm=vert&(z>2.0); ax[2].scatter(u[mm][::2],v[mm][::2],s=.3,c=z[mm][::2]-0,cmap="turbo"); ax[2].set_aspect("equal"); ax[2].grid(alpha=.3); ax[2].set_title("plan of vertical surfaces higher than 2 m (u,v)")
plt.tight_layout(); plt.savefig(OUT+"/walls.png",dpi=45)
top=np.argsort(h)[::-1][:8]; res["wall_peaks_v"]=[(round(float(e[i]),2),round(float(h[i]),1)) for i in top]
top2=np.argsort(h2)[::-1][:8]; res["wall_peaks_u"]=[(round(float(e2[i]),2),round(float(h2[i]),1)) for i in top2]
print(json.dumps(res,indent=0))
