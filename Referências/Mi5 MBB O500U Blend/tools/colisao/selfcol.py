import sys, math; sys.path.insert(0, sys.argv[1])
import numpy as np
from jbnodes import *
def tris_full(d):
    out=[]
    for pn,p in d.items():
        opts={}
        for r in p.get('triangles',[])[1:]:
            if isinstance(r,dict): opts.update(r); continue
            if isinstance(r,list) and all(isinstance(x,str) for x in r[:3]):
                o=dict(opts)
                if len(r)>3 and isinstance(r[3],dict): o.update(r[3])
                out.append((pn,r[0],r[1],r[2],o.get('triangleType','NORMALTYPE')))
    return out
def ptri(P,a,b,c):
    # distance from points P (n,3) to triangle abc
    ab=b-a; ac=c-a; n=np.cross(ab,ac); nn=n@n
    if nn<1e-12: return np.full(len(P),9.0)
    ap=P-a; t=(ap@n)/nn; proj=P-np.outer(t,n)
    v2=proj-a; d00=ab@ab; d01=ab@ac; d11=ac@ac; d20=v2@ab; d21=v2@ac; den=d00*d11-d01*d01
    v=(d11*d20-d01*d21)/den; w=(d00*d21-d01*d20)/den; u=1-v-w
    inside=(u>=0)&(v>=0)&(w>=0)
    d=np.abs(t)*math.sqrt(nn)
    # outside: distance to edges
    def seg(p0,p1):
        e=p1-p0; s=np.clip(((P-p0)@e)/(e@e),0,1); return np.linalg.norm(P-(p0+np.outer(s,e)),axis=1)
    de=np.minimum(np.minimum(seg(a,b),seg(b,c)),seg(c,a))
    return np.where(inside,d,de)
def run(path):
    d=load(path); N=nodes_of(d); T=tris_full(d)
    K=[k for k,n in N.items() if n['collision'] is not False]
    P=np.array([N[k]['pos'] for k in K],float)
    res={}
    for pn,a,b,c,tt in T:
        if tt=='NONCOLLIDABLE' or not all(x in N for x in (a,b,c)): continue
        A,B,C=(np.array(N[x]['pos'],float) for x in (a,b,c))
        lo=np.minimum(np.minimum(A,B),C)-0.03; hi=np.maximum(np.maximum(A,B),C)+0.03
        m=np.all((P>lo)&(P<hi),axis=1)
        if not m.any(): continue
        idx=np.nonzero(m)[0]; dist=ptri(P[idx],A,B,C)
        for i,dd in zip(idx,dist):
            k=K[i]
            if k in (a,b,c) or dd>=0.02: continue
            res[(k,a,b,c)]=(dd,pn)
    return res
if __name__=="__main__":
    old=run(sys.argv[2]); new=run(sys.argv[3])
    fresh={k:v for k,v in new.items() if k not in old}
    print('node-triangle contacts < 2 cm: old',len(old),'new',len(new),'introduced',len(fresh))
    for k,v in sorted(fresh.items(),key=lambda kv:kv[1][0]): print('   %.3f %s node %s vs tri %s-%s-%s'%(v[0],v[1].replace('mi5_o500u_',''),*k))
