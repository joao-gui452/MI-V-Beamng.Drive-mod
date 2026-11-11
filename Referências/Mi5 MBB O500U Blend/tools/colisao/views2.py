import sys; sys.path.insert(0, sys.argv[1])
from jbnodes import *; from raster import *
import numpy as np
S=sys.argv[1]; J=sys.argv[2]; tag=sys.argv[3]
M=np.load(S+'/mesh.npz')
d=load(J); N=nodes_of(d); TR=tris_of(d)
meshes=['mi5_body','mi5_chassis','mi5_glass','mi5_wheel_FL','mi5_wheel_FR','mi5_wheel_RL','mi5_wheel_RR']+[f'mi5_porta{s}_{i}' for s in 'de' for i in range(4)]+['mi5_reflexion0','mi5_reflexion1']
skip={'mi5_o500u_seats','mi5_o500u_driverseat','mi5_o500u_stanchions','mi5_o500u_load','mi5_o500u_mirror_int','mi5_o500u_interior'}
views={'side':(1,2,-7.0,7.1,-0.05,3.75,False,90),'top':(1,0,-7.0,7.1,-1.6,1.6,False,90),'front':(0,2,-1.6,1.6,-0.05,3.75,True,150),
       'sidefront':(1,2,-6.6,-4.2,0.15,3.65,False,260),'siderear':(1,2,4.6,7.0,0.15,3.65,False,260),'rear':(0,2,-1.6,1.6,-0.05,3.75,False,150),
       'topfront':(1,0,-6.6,-4.6,-1.55,1.55,False,260)}
sel=sys.argv[4].split(',') if len(sys.argv)>4 else list(views)
for vn in sel:
    au,av,u0,u1,v0,v1,fl,ppm=views[vn]
    V=View(au,av,u0,u1,v0,v1,ppm=ppm,flipu=fl)
    for m in meshes: V.mesh(M[m+'__v'],M[m+'__t'])
    V.shade((190,190,190)); V.grid(0.5,(225,225,245))
    for (pn,a,b,c,o) in TR:
        if pn in skip: continue
        if a in N and b in N and c in N:
            for p,q in ((a,b),(b,c),(c,a)): V.line(N[p]['pos'],N[q]['pos'],(0,140,0))
    r=2 if ppm<120 else 3
    for k,n in N.items():
        if n['part'] in skip: continue
        col=(220,0,0) if n.get('collision') is not False else (0,0,230)
        V.dot(n['pos'],col,r)
    write_png(f"{S}/{tag}_{vn}.png",V.img); print(vn,V.w,V.h)
