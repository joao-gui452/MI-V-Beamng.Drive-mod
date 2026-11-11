import numpy as np
def sample(V,T,spacing=0.01,seed=0):
    rng=np.random.default_rng(seed)
    A=V[T[:,0]].astype(np.float64); B=V[T[:,1]].astype(np.float64); C=V[T[:,2]].astype(np.float64)
    area=np.linalg.norm(np.cross(B-A,C-A),axis=1)/2
    k=np.clip(np.ceil(area/spacing**2).astype(np.int64),1,200000)
    idx=np.repeat(np.arange(len(T)),k)
    r1=np.sqrt(rng.random(len(idx))); r2=rng.random(len(idx))
    P=(1-r1)[:,None]*A[idx]+(r1*(1-r2))[:,None]*B[idx]+(r1*r2)[:,None]*C[idx]
    return np.vstack([P,V.astype(np.float64)])
