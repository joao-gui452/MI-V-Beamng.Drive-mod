import sys, time; sys.path.insert(0, sys.argv[1]); S=sys.argv[1]
import numpy as np; from sample import sample
Z=np.load(S+'/src_all.npz'); P=sample(Z['V'],Z['T'],0.012)
np.save(S+'/src_pts.npy',P.astype(np.float32)); print('pts',len(P))
h=0.02; lo=np.array([-1.7,-6.8,-0.1]); hi=np.array([1.7,7.1,3.8])
shape=tuple(np.ceil((hi-lo)/h).astype(int))
idx=np.floor((P-lo)/h).astype(int)
occ=np.zeros(shape,bool); occ[idx[:,0],idx[:,1],idx[:,2]]=True
xs=lo[0]+(np.arange(shape[0])+0.5)*h; ys=lo[1]+(np.arange(shape[1])+0.5)*h; zs=lo[2]+(np.arange(shape[2])+0.5)*h
blk=np.zeros(shape,bool)
for y0,y1 in ((-4.45,-2.75),(2.25,3.75)):
    yi=(ys>y0)&(ys<y1)
    for sx in (1,-1):
        blk[np.ix_(np.abs(xs-sx*0.85)<0.025,yi,(zs>0.45)&(zs<1.38))]=True
        blk[np.ix_((np.abs(xs)>0.83)&(np.abs(xs)<1.26)&(np.sign(xs)==sx),yi,np.abs(zs-1.36)<0.025)]=True
    for ye in (y0,y1):
        blk[np.ix_(np.abs(xs)>0.83,np.abs(ys-ye)<0.025,(zs>0.45)&(zs<1.38))]=True
def dil(a):
    b=a.copy()
    b[1:]|=a[:-1]; b[:-1]|=a[1:]; b[:,1:]|=a[:,:-1]; b[:,:-1]|=a[:,1:]; b[:,:,1:]|=a[:,:,:-1]; b[:,:,:-1]|=a[:,:,1:]
    return b
occd=dil(occ|blk); free=~occd; ext=np.zeros(shape,bool)
for ax in range(3):
    ext|=np.cumsum(occd,axis=ax)==0
    ext|=np.flip(np.cumsum(np.flip(occd,axis=ax),axis=ax),axis=ax)==0
dist=np.full(shape,-1,np.int32); dist[ext]=0; it=0
while True:
    n=dil(ext)&free; new=n&~ext
    if not new.any(): break
    it+=1; dist[new]=it; ext=n
def vi(p): return tuple(np.floor((np.array(p)-lo)/h).astype(int))
probes={'cabin':(0,0,1.8),'cabin_front':(0,-4.5,1.6),'cabin_rear':(0,4.0,2.0),'underfloor':(0,0,0.4),'wheelwell':(1.1,-3.5,0.9)}
print('iters',it,'extfrac',round(ext.mean(),3),{n:bool(ext[vi(p)]) for n,p in probes.items()})
if ext[vi((0,0,1.8))]:
    cur=vi((0,0,1.8)); path=[cur]
    while dist[cur]>0:
        for d in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):
            q=(cur[0]+d[0],cur[1]+d[1],cur[2]+d[2])
            if dist[q]>=0 and dist[q]<dist[cur]: cur=q; break
        path.append(cur)
    print('leak end', np.round(lo+(np.array(path[-1])+0.5)*h,2), 'len',len(path))
    i,j,k=path[-1]; print('-x',occd[:i,j,k].any(),'+x',occd[i+1:,j,k].any(),'-y',occd[i,:j,k].any(),'+y',occd[i,j+1:,k].any(),'-z',occd[i,j,:k].any(),'+z',occd[i,j,k+1:].any())
ext=dil(ext)&~occ
np.savez_compressed(S+'/vox.npz',ext=ext,occ=occ,lo=lo,h=h)
