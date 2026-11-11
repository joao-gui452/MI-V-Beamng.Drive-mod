import numpy as np
class Hull:
    def __init__(s,S):
        v=np.load(S+'/vox.npz'); s.ext=v['ext']; s.lo=v['lo']; s.h=float(v['h'])
        P=np.load(S+'/src_pts.npy').astype(np.float64)
        e=s.ext; d=e.copy(); d[1:]|=e[:-1]; d[:-1]|=e[1:]; d[:,1:]|=e[:,:-1]; d[:,:-1]|=e[:,1:]; d[:,:,1:]|=e[:,:,:-1]; d[:,:,:-1]|=e[:,:,1:]
        i=s.vi(P); s.P=P[d[i[:,0],i[:,1],i[:,2]]]
        # bucket grid 10cm
        s.b=0.1; k=np.floor(s.P/s.b).astype(int); s.keys={}
        order=np.lexsort((k[:,2],k[:,1],k[:,0])); k=k[order]; s.P=s.P[order]
        uk,st=np.unique(k,axis=0,return_index=True); en=np.r_[st[1:],len(k)]
        for u,a,b in zip(map(tuple,uk),st,en): s.keys[u]=(a,b)
    def vi(s,P): return np.floor((np.asarray(P)-s.lo)/s.h).astype(int)
    def outside(s,p):
        i=s.vi(p)
        if (i<0).any() or (i>=np.array(s.ext.shape)).any(): return True
        return bool(s.ext[tuple(i)])
    def nearest(s,p,r=6,mask=None):
        p=np.asarray(p,float); c=np.floor(p/s.b).astype(int); best=(1e9,None)
        for rr in range(1,r+1):
            idx=[s.keys[(c[0]+i,c[1]+j,c[2]+k)] for i in range(-rr,rr+1) for j in range(-rr,rr+1) for k in range(-rr,rr+1) if (c[0]+i,c[1]+j,c[2]+k) in s.keys]
            if not idx: continue
            Q=np.vstack([s.P[a:b] for a,b in idx])
            if mask is not None: Q=Q[mask(Q)]
            if not len(Q): continue
            d=np.linalg.norm(Q-p,axis=1); j=d.argmin()
            if d[j]<=rr*s.b: return d[j],Q[j]
            best=min(best,(d[j],tuple(Q[j])),key=lambda t:t[0])
        return best[0],(np.array(best[1]) if best[1] is not None else None)
    def signed(s,p):
        d,q=s.nearest(p); return (d if s.outside(p) else -d),q
