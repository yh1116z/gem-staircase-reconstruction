import numpy as np, json, sys
sys.path.insert(0,".")
from scipy.spatial import cKDTree
from icp import icp4, Rz
P=np.load("SRC_Youssef_Primary_fw.npy"); E=np.load("SRC_Erfan_Upper_fw.npy")
yawP=np.radians(-139.9); yawE=np.radians(48.5); axP=np.array([np.cos(yawP),np.sin(yawP)])
cP=np.array([-12.97,15.4]); cE=np.array([-3.96,1.19,-3.91])
out=[]
for s0,dz in [(54.5,5.79),(54.0,5.78),(55.0,5.80)]:
    yaw=yawP-yawE; R=Rz(yaw)
    t=np.r_[cP+s0*axP-(R@cE)[:2], dz]
    # restrict ICP to the shared landing zone: primary points z in [-2.2, 0.8]; Erfan points with z_E < -5.2 (its bottom landing + lower walls)
    A=P[(P[:,2]>-2.2)&(P[:,2]<1.5)]; B=E[E[:,2]<-4.0]
    k=np.floor(A[:,:3]/0.05).astype(np.int64); _,i=np.unique(k,axis=0,return_index=True); A=A[i]
    tree=cKDTree(A[:,:3])
    y2,t2,f,rms=icp4(A,tree,B,yaw,t.copy(),iters=50,maxd=(0.6,0.08))
    # overlap stats near landing
    Q=B[:,:3]@Rz(y2).T+t2; d,_=tree.query(Q,distance_upper_bound=1.0); near=d<1.0
    out.append(dict(s0=s0,start_yaw=np.degrees(yaw)%360,start_t=t.round(3).tolist(),yaw=np.degrees(y2)%360,t=t2.round(3).tolist(),
        dyaw=np.degrees(y2-yaw),dt=(t2-t).round(3).tolist(),near=int(near.sum()),w10=float(np.mean(d[near]<0.10)),w5=float(np.mean(d[near]<0.05)),rms=float(rms)))
    print(out[-1])
json.dump(out,open("erfan_refine.json","w"),indent=1)
