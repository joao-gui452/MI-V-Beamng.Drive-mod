import sys; sys.path.insert(0, sys.argv[1]); S=sys.argv[1]
from jbnodes import *; from hull import Hull
H=Hull(S); A=nodes_of(load(sys.argv[2])); B=nodes_of(load(sys.argv[3]))
skip={'mi5_o500u_seats','mi5_o500u_driverseat','mi5_o500u_stanchions','mi5_o500u_load','mi5_o500u_interior','mi5_o500u_axle_F','mi5_o500u_axle_R','mi5_o500u_steering_F','mi5_o500u_engine','mi5_o500u_transmission_6A','mi5_o500u_oilpan','mi5_o500u_wheel_F_steel','mi5_o500u_wheel_R_steel','mi5_o500u_fueltank','mi5_o500u_swaybar_F'}
rows=[]
for k,n in B.items():
    if n['part'] in skip or n['collision'] is False: continue
    a,_=H.signed(A[k]['pos']); b,_=H.signed(n['pos']); rows.append((b,a,k,n['part'].replace('mi5_o500u_','')))
out=[r for r in rows if r[0]>0.03]
print('collidable outer nodes > 3 cm outside the 3D: before',sum(1 for r in rows if r[1]>0.03),'after',len(out))
for b,a,k,p in sorted(out,reverse=True): print(f'   {k:8s} {p:16s} {a*100:6.1f} -> {b*100:5.1f} cm')
import numpy as np
print('max protrusion before %.1f cm, after %.1f cm'%(max(r[1] for r in rows)*100,max(r[0] for r in rows)*100))
