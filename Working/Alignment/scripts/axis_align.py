import numpy as np, json
from scipy.spatial import cKDTree
E=np.load("SRC_Erfan_Upper_fw.npy"); P=np.load("SRC_Youssef_Primary_fw.npy")
def Rz(a): c,s=np.cos(a),np.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
cE=np.array([-3.96,1.19,-3.91]); cP=np.array([-12.97,15.4,-3.83])
yawP=np.radians(-139.9); yawE=np.radians(48.5)
axP=np.array([np.cos(yawP),np.sin(yawP)]); perpP=np.array([-axP[1],axP[0]])
RES=0.25
def grid(F,R=np.eye(3),t=np.zeros(3)):
    up=F[F[:,5]>0.9]; X=up[:,:3]@R.T+t
    ij=np.floor(X[:,:2]/RES).astype(int)
    d={}
    for (i,j),z in zip(map(tuple,ij),X[:,2]):
        if (i,j) not in d or z<d[(i,j)]: d[(i,j)]=z
    return d
GP=grid(P)
Pw=P[np.abs(P[:,5])<0.3]; treeW=cKDTree(Pw[:,:3]); treeAll=cKDTree(P[:,:3])
Ew=E[np.abs(E[:,5])<0.3]; Eu=E[E[:,5]>0.9]
res=[]
for dyaw in np.arange(-6,6.01,1.0):
    R=Rz(yawP-yawE+np.radians(dyaw))
    for s in np.arange(-10,50,1.0):          # along primary ascending axis, measured from cP
        for l in np.arange(-4,4.01,0.5):     # lateral
            for dz in [5.4,5.5,5.6,5.7]:
                t=np.r_[cP[:2]+s*axP+l*perpP, cP[2]+dz] - R@cE
                # floors: sample erfan upward points
                X=Eu[::25,:3]@R.T+t
                ij=np.floor(X[:,:2]/RES).astype(int)
                agree=conf=0
                for (i,j),z in zip(map(tuple,ij),X[:,2]):
                    h=GP.get((i,j))
                    if h is None: continue
                    if abs(h-z)<0.08: agree+=1
                    elif abs(h-z)<2.5: conf+=1     # contradicting floor within body height
                # walls of erfan crossing primary space: erfan wall pts within 0.3m of primary floor-level surfaces? use nearest any surface far>0.4 but inside primary floor footprint
                res.append((agree-3*conf,agree,conf,dyaw,s,l,dz,t.tolist()))
res.sort(key=lambda r:-r[0])
for r in res[:12]: print("score %d agree %d conflict %d  dyaw %.0f s %.0f l %.1f dz %.1f"%r[:7])
json.dump(res[:50],open("axis_align_top.json","w"))
