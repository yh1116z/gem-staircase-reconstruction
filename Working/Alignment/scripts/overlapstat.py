import numpy as np, sys, json
from scipy.spatial import cKDTree
def Rz(a): c,s=np.cos(a),np.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
A=np.load(sys.argv[1]+"_fw.npy"); B=np.load(sys.argv[2]+"_fw.npy")
t3=cKDTree(A[:,:3])
for yaw,t in json.loads(sys.argv[3]):
    P=B[:,:3]@Rz(np.radians(yaw)).T+np.array(t)
    d3,_=t3.query(P,distance_upper_bound=1.0)
    near=d3<1.0   # in region where primary has something within 1 m
    for kind,mask in [("all",np.ones(len(B),bool)),("walls/plinth sides",np.abs(B[:,5])<0.3),("floors",B[:,5]>0.85)]:
        m=near&mask
        print(f"yaw {yaw}: {kind}: Erfan pts near primary(<1m) {m.sum()} of {mask.sum()}; of those <5cm {np.mean(d3[m]<0.05):.2f} <10cm {np.mean(d3[m]<0.10):.2f} <25cm {np.mean(d3[m]<0.25):.2f}")
