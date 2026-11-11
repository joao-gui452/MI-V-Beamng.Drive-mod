import sys, math; sys.path.insert(0, sys.argv[1]); S=sys.argv[1]
import numpy as np
from jbnodes import *
from selfcol import tris_full, ptri
def tire_pts(cx,cy,cz,W,R=0.521):
    a=np.radians(np.arange(0,360,5)); pts=[]
    for x in np.linspace(-W/2,W/2,6):
        pts+= [(x, R*math.sin(t), R*math.cos(t)) for t in a]
    for r in (0.3,0.4,0.48):
        for x in (-W/2,W/2): pts+=[(x, r*math.sin(t), r*math.cos(t)) for t in a]
    P=np.array(pts); P[:,0]+=cx; P[:,1]+=cy; P[:,2]+=cz; return P
def poses():
    out=[]
    for side in (1,-1):
        for dz in np.arange(0.10,0.2001,0.025):          # front: rest (-10 cm) to bump stop (20 cm above design)
            for st in range(-40,41,10):
                P=tire_pts(side*1.092,-3.50,0.5215+dz,0.364)
                kx=side*0.95; th=math.radians(st); c,s=math.cos(th),math.sin(th)
                X=P[:,0]-kx; Y=P[:,1]+3.50
                P[:,0]=kx+c*X-s*Y; P[:,1]=-3.50+s*X+c*Y
                out.append(('F%s'%('L' if side>0 else 'R'),dz,st,P))
        for dz in np.arange(0.09,0.1801,0.0225):
            out.append(('R%s'%('L' if side>0 else 'R'),dz,0,tire_pts(side*0.899,2.997,0.5215+dz,0.618)))
    return out
POSES=poses()
def clear(path):
    d=load(path); N=nodes_of(d); T=tris_full(d); res={}
    for pn,a,b,c,tt in T:
        if tt=='NONCOLLIDABLE' or not all(x in N for x in (a,b,c)): continue
        if not all(N[x]['collision'] is not False for x in (a,b,c)): pass
        A,B,C=(np.array(N[x]['pos'],float) for x in (a,b,c))
        lo=np.minimum(np.minimum(A,B),C)-0.15; hi=np.maximum(np.maximum(A,B),C)+0.15
        best=9
        for w,dz,st,P in POSES:
            m=np.all((P>lo)&(P<hi),axis=1)
            if m.any(): best=min(best,ptri(P[m],A,B,C).min())
        if best<0.15: res[(pn,a,b,c)]=best
    return res
if __name__=="__main__":
    old=clear(sys.argv[2]); new=clear(sys.argv[3])
    keys=set(old)|set(new)
    rows=sorted(((new.get(k,9),old.get(k,9),k) for k in keys))
    print('collidable triangles within 15 cm of a tire (rest..bump stop, steer +-40):')
    for n,o,k in rows:
        flag=' <-- closer' if n<o-0.005 else (' (better)' if n>o+0.005 else '')
        if flag or n<0.03: print('   new %5.1f  old %5.1f cm  %s %s-%s-%s%s'%(n*100,o*100,k[0].replace('mi5_o500u_',''),k[1],k[2],k[3],flag))
