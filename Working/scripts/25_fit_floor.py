"""Fit riser phase per flight + smooth drift-correction field D(u,v) so crisp steps follow the scan."""
import sys, json, numpy as np
from scipy import ndimage
sys.path.insert(0, "/Users/youssefashraf/Documents/3D/GEM_Reconstruction/Working/scripts"); import gem_polish_model as G
A=np.load("combined_faces_gem_z.npy"); u,v=G.xy_to_uv(A[:,:2]); z=A[:,2]; up=A[:,5]>0.97; w=A[:,6]
RES=1.0; ulo,uhi,vlo,vhi=-48,83,-46,47; nu,nv=int((uhi-ulo)/RES),int((vhi-vlo)/RES)
def grid_median(r,m):
    i=((u[m]-ulo)/RES).astype(int); j=((v[m]-vlo)/RES).astype(int); ok=(i>=0)&(i<nu)&(j>=0)&(j<nv)
    key=i[ok]*nv+j[ok]; rr=r[m][ok]; o=np.lexsort((rr,key)); ks=key[o]; rs=rr[o]
    uk,st,cn=np.unique(ks,return_index=True,return_counts=True); g=np.full(nu*nv,np.nan); good=cn>=6
    g[uk[good]]=rs[st[good]+cn[good]//2]; return g.reshape(nu,nv)
def smooth(g,sig=3.0):
    m=~np.isnan(g); a=ndimage.gaussian_filter(np.where(m,g,0),sig); b=ndimage.gaussian_filter(m.astype(float),sig)
    a2=ndimage.gaussian_filter(np.where(m,g,0),12); b2=ndimage.gaussian_filter(m.astype(float),12)
    far=np.where(b2>1e-3,a2/np.maximum(b2,1e-9),0.0)
    wgt=np.clip(b/0.15,0,1); return wgt*np.where(b>1e-6,a/np.maximum(b,1e-9),0)+(1-wgt)*far
phases={}
# pass 1: drift field from ramp-free reference (landings + floor) and flights (local median vs stepped model, phase 0)
def model(uu, ph):
    S=G.SECTIONS; zz=np.zeros_like(uu)
    for idx,(a,b,za,zb,kind,n) in enumerate(S):
        m=(uu>=a)&(uu<b) if b<G.U_END else (uu>=a)
        if not m.any(): continue
        t=(uu[m]-a)/(b-a)
        if kind=="flight":
            p=ph.get(idx,0.0); k=np.clip(np.floor(t*n-p)+1,0,n); zz[m]=za+(zb-za)*k/n
        else: zz[m]=za+(zb-za)*t
    return zz
ph={}
for it in range(3):
    base=model(u,ph); r=z-base; cand=up&(np.abs(r)<0.45)
    D=smooth(grid_median(r,cand))
    Du=ndimage.map_coordinates(D,[(u-ulo)/RES-0.5,(v-vlo)/RES-0.5],order=1,mode="nearest")
    # phase search per flight (fraction of a going)
    for idx,(a,b,za,zb,kind,n) in enumerate(G.SECTIONS):
        if kind!="flight": continue
        m=up&(u>a+0.2)&(u<b-0.2)&(np.abs(z-base-Du)<0.4)
        best=None
        for p in np.arange(-0.5,0.5,0.02):
            tmp=dict(ph); tmp[idx]=p; s=np.average(np.abs(z[m]-model(u[m],tmp)-Du[m])<0.03,weights=w[m])
            if best is None or s>best[0]: best=(s,p)
        ph[idx]=best[1]
    print("iter",it,{k:round(vv,2) for k,vv in ph.items()})
base=model(u,ph); r=z-base-Du
for name,(a,b) in {"ground":(-47,-2.5),"flightA":(-2.43,26.27),"landing1":(26.3,45.1),"erfan":(45.2,66.3),"top":(66.3,81)}.items():
    m=up&(u>a)&(u<b)&(np.abs(r)<0.5); print(f"{name:9s} within 3cm {np.average(np.abs(r[m])<0.03,weights=w[m]):.2f}  8cm {np.average(np.abs(r[m])<0.08,weights=w[m]):.2f}  med {np.median(r[m]):+.3f}")
print("D range", np.nanmin(D), np.nanmax(D))
np.savez("floor_fit.npz",D=D,ulo=ulo,vlo=vlo,res=RES,phase_keys=np.array(list(ph.keys())),phase_vals=np.array(list(ph.values())))
