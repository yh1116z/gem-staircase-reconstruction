import numpy as np, sys, json
from numpy.fft import rfft2, irfft2
from scipy.spatial import cKDTree
RES=0.25
def load(n):
    F=np.load(n+"_fw.npy")
    # voxel downsample 0.1 m keeping first point per voxel
    k=np.floor(F[:,:3]/0.1).astype(np.int64); _,i=np.unique(k,axis=0,return_index=True); return F[i]
def rot(a): c,s=np.cos(a),np.sin(a); return np.array([[c,-s],[s,c]])
def raster(F,xy):
    lo=xy.min(0)-1; shape=tuple(np.ceil((xy.max(0)+1-lo)/RES).astype(int)+1)
    ij=((xy-lo)/RES).astype(int)
    wl=np.abs(F[:,5])<0.3; up=F[:,5]>0.85
    W=np.zeros(shape); W[ij[wl,0],ij[wl,1]]=1
    U=np.zeros(shape); U[ij[up,0],ij[up,1]]=1
    Hm=np.full(shape,np.inf); np.minimum.at(Hm,(ij[up,0],ij[up,1]),F[up,2])
    return W,U,Hm,lo
A=load(sys.argv[1]); B=load(sys.argv[2]); step=float(sys.argv[3]) if len(sys.argv)>3 else 2
WA,UA,HA,loA=raster(A,A[:,:2]); nA=np.array(WA.shape)
treeA=cKDTree(A[:,:3])
from scipy import ndimage
WAd=ndimage.binary_dilation(WA).astype(float)
cands=[]
for deg in np.arange(0,360,step):
    R=rot(np.radians(deg)); xyB=B[:,:2]@R.T
    WB,UB,HB,loB=raster(B,xyB); nB=np.array(WB.shape); S=tuple(nA+nB)
    C=irfft2(rfft2(WAd,S)*np.conj(rfft2(WB,S)),S)+0.5*irfft2(rfft2(UA,S)*np.conj(rfft2(UB,S)),S)
    for _ in range(3):
        k=np.array(np.unravel_index(np.argmax(C),C.shape)); val=C[tuple(k)]
        C[max(k[0]-8,0):k[0]+8,max(k[1]-8,0):k[1]+8]=0
        d=np.where(k>=S-nB+1,k-np.array(S),k)
        t=loA-loB+d*RES
        cands.append((val,deg,t))
cands.sort(key=lambda c:-c[0])
res=[]
sub=B[np.random.default_rng(0).choice(len(B),min(20000,len(B)),replace=False)]
for val,deg,t in cands[:40]:
    R=rot(np.radians(deg)); xy=sub[:,:2]@R.T+t
    # tz: try candidates from height diffs via nearest 2D floor points
    best=None
    for tz in np.arange(-20,20,0.25):
        pass
    # quick tz via 1D search using KD on xy-only floor
    upA=A[A[:,5]>0.85]; t2=cKDTree(upA[:,:2]); dd,ii=t2.query(xy[sub[:,5]>0.85],distance_upper_bound=0.3)
    m=np.isfinite(dd)
    if m.sum()<50: continue
    dz=upA[ii[m],2]-sub[sub[:,5]>0.85][m,2]
    h,e=np.histogram(dz,bins=np.arange(-25,25,0.1)); tz=e[np.argmax(h)]+0.05
    P=np.c_[xy,sub[:,2]+tz]; dist,_=treeA.query(P,distance_upper_bound=0.15)
    inl=np.isfinite(dist).mean()
    res.append((inl,deg,t.tolist(),tz,val))
res.sort(key=lambda r:-r[0])
for r in res[:10]: print("inlier %.3f yaw %.0f t %s tz %.2f corr %.0f"%(r[0],r[1],np.round(r[2],2),r[3],r[4]))
json.dump(res[:10],open("coarse_%s_%s.json"%(sys.argv[1],sys.argv[2]),"w"))
