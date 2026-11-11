import sys, json, math; sys.path.insert(0, sys.argv[1]); S=sys.argv[1]
import numpy as np
from jbnodes import *
from hull import Hull
A=load(sys.argv[2]); B=load(sys.argv[3])
NA=nodes_of(A); NB=nodes_of(B)
moved={k for k in NB if k in NA and math.dist(NA[k]['pos'],NB[k]['pos'])>1e-4}
print('moved nodes:',len(moved))
def rows(d,sec):
    for pn,p in d.items():
        for r in p.get(sec,[])[1:]:
            if isinstance(r,list) and len(r)>=2 and all(isinstance(x,str) for x in r[:2]) and r[0] not in ('id1:',):
                yield pn,r
short=[]; 
for sec in ('beams','hydros'):
    for pn,r in rows(B,sec):
        a,b=r[0],r[1]
        if a in NB and b in NB and (a in moved or b in moved):
            L=math.dist(NB[a]['pos'],NB[b]['pos']); L0=math.dist(NA[a]['pos'],NA[b]['pos']) if a in NA and b in NA else None
            if L<0.05: short.append((L,L0,pn,a,b))
print('beams < 5 cm touching moved nodes:',len(short))
for s in sorted(short)[:30]: print('   %.3f (was %s) %s %s-%s'%(s[0],'%.3f'%s[1] if s[1] else '-',s[2].replace('mi5_o500u_',''),s[3],s[4]))
# close node pairs
K=list(NB); P=np.array([NB[k]['pos'] for k in K]); P0=np.array([NA[k]['pos'] if k in NA else NB[k]['pos'] for k in K])
close=[]
for i,k in enumerate(K):
    if k not in moved: continue
    d=np.linalg.norm(P-P[i],axis=1); d0=np.linalg.norm(P0-P0[i],axis=1)
    for j in np.nonzero((d<0.04)&(d>0))[0]:
        if d0[j]>=0.04 or True: close.append((round(float(d[j]),3),round(float(d0[j]),3),k,K[j]))
seen=set(); print('node pairs < 4 cm (new, old):')
for c in sorted(close):
    key=tuple(sorted(c[2:]))
    if key in seen: continue
    seen.add(key); print('  ',c)
# triangles
bad=[]
for pn,r in rows(B,'triangles'):
    ids=r[:3]
    if not all(isinstance(x,str) and x in NB for x in ids) or not any(x in moved for x in ids): continue
    p=[np.array(NB[x]['pos']) for x in ids]; q=[np.array(NA[x]['pos']) if x in NA else np.array(NB[x]['pos']) for x in ids]
    n=np.cross(p[1]-p[0],p[2]-p[0]); n0=np.cross(q[1]-q[0],q[2]-q[0])
    area=np.linalg.norm(n)/2
    cos=float(n@n0/(np.linalg.norm(n)*np.linalg.norm(n0)+1e-12))
    if area<0.002 or cos<0.3: bad.append((round(area,4),round(cos,2),pn.replace('mi5_o500u_',''),'-'.join(ids)))
print('triangles tiny (<20 cm2) or turned >72 deg:',len(bad))
for b in bad: print('  ',b)
H=Hull(S)
out=[]
for k in sorted(moved):
    sd,_=H.signed(NB[k]['pos']); out.append((sd,k))
out.sort()
print('signed distance of moved nodes (cm): min %.1f max %.1f'%(out[0][0]*100,out[-1][0]*100))
print('  most outside:',[(k,round(s*100,1)) for s,k in out[-12:]])
print('  most inside :',[(k,round(s*100,1)) for s,k in out[:12]])
