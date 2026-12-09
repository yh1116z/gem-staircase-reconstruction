import numpy as np, sys, json
from scipy.spatial import cKDTree
def load(n):
    F=np.load(n+"_fw.npy"); k=np.floor(F[:,:3]/0.05).astype(np.int64); _,i=np.unique(k,axis=0,return_index=True); return F[i]
def Rz(a): c,s=np.cos(a),np.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def icp4(A,treeA,B,yaw,t,iters=40,maxd=(1.0,0.1)):
    rng=np.random.default_rng(1); sub=B[rng.choice(len(B),min(40000,len(B)),replace=False)]
    for it in range(iters):
        md=maxd[0]+(maxd[1]-maxd[0])*min(1,it/(iters*0.6))
        R=Rz(yaw); P=sub[:,:3]@R.T+t
        d,i=treeA.query(P,distance_upper_bound=md); m=np.isfinite(d)
        if m.sum()<100: return yaw,t,0,np.inf
        p=P[m]; q=A[i[m],:3]; n=A[i[m],3:6]
        # linearize: rotation about z by dθ: dp = dθ*(-p_y, p_x, 0)
        c=p-np.r_[t[:2]*0+0,0] # around origin
        J=np.c_[n[:,0]*(-p[:,1])+n[:,1]*p[:,0], n]  # [dθ, tx,ty,tz]
        r=np.sum((q-p)*n,1)
        x=np.linalg.lstsq(J,r,rcond=None)[0]
        dR=Rz(x[0]); yaw+=x[0]; t=dR@t+x[1:4]
        # note: P' = dR(R p0 + t) + dt
    R=Rz(yaw); P=B[:,:3]@R.T+t
    d,_=treeA.query(P,distance_upper_bound=0.1)
    return yaw,t,np.isfinite(d).mean(),np.sqrt(np.mean(d[np.isfinite(d)]**2))
if __name__=="__main__":
    a,b=sys.argv[1],sys.argv[2]
    A=load(a);B=load(b);treeA=cKDTree(A[:,:3])
    C=json.load(open("coarse_%s_%s.json"%(a,b)))
    out=[]
    for inl,deg,t2,tz,_ in C:
        yaw,t,f,rms=icp4(A,treeA,B,np.radians(deg),np.array([t2[0],t2[1],tz]))
        out.append((f,np.degrees(yaw)%360,t.tolist(),rms)); print("start yaw %d -> yaw %.2f t %s overlap@10cm %.3f rms %.3f"%(deg,np.degrees(yaw)%360,np.round(t,2),f,rms))
    json.dump(out,open("icp_%s_%s.json"%(a,b),"w"))
