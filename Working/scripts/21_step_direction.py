import numpy as np
FS="/Users/youssefashraf/Documents/3D/GEM_Reconstruction/Working/Alignment/face_samples"
def Rz(a):
    c,s=np.cos(np.radians(a)),np.sin(np.radians(a)); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
P=np.load(FS+"/SRC_Youssef_Primary_fw.npy"); E=np.load(FS+"/SRC_Erfan_Upper_fw.npy").copy()
E[:,:3]=E[:,:3]@Rz(171.6).T+np.array([-58.402,-17.949,5.79]); E[:,3:6]=E[:,3:6]@Rz(171.6).T
c0=np.array([-12.97,15.4])
def sharp(X, yaw_deg, binw=0.04):
    a=np.radians(yaw_deg); ax=np.array([np.cos(a),np.sin(a)])
    s=(X[:,:2]-c0)@ax; z=X[:,2]
    k=np.floor(s/binw).astype(int); k-=k.min()
    n=np.bincount(k); m=np.bincount(k,z)/np.maximum(n,1); v=np.bincount(k,z*z)/np.maximum(n,1)-m*m
    ok=n>20; return np.sqrt(np.average(v[ok],weights=n[ok]))
def flight(X, smin, smax, zmin, zmax):
    a=np.radians(-139.9); ax=np.array([np.cos(a),np.sin(a)]); s=(X[:,:2]-c0)@ax; z=X[:,2]+8.2039
    m=(X[:,5]>0.95)&(s>smin)&(s<smax)&(z>zmin)&(z<zmax); return X[m]
for name,X,rng in [("primary",P,(-15,22,1.2,6.9)),("erfan",E,(40,64,7.6,12.3))]:
    F=flight(X,*rng)
    yaws=np.arange(-230,-50,0.5); sc=[sharp(F,y) for y in yaws]; yb=yaws[int(np.argmin(sc))]
    fine=np.arange(yb-1,yb+1.01,0.05); sf=[sharp(F,y,0.03) for y in fine]; yb=fine[int(np.argmin(sf))]
    print(name,"n",len(F),"best step-normal yaw",round(yb,2),"height-std at best",round(min(sf),4),"at -139.9",round(sharp(F,-139.9,0.03),4))
