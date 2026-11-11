import bpy, numpy as np, sys
out=sys.argv[sys.argv.index('--')+1]
skip=('Cone','Humano','1 Humano','Sombra','Cobrador','RodaDD','RodaTD','RodaDE','RodaTE','RodaDDA','RodaDEA','RodaTDA','RodaTEA','Mochila','Trans')
vs=[];ts=[];off=0
for o in bpy.data.objects:
    if o.type!='MESH' or not len(o.data.polygons) or o.name.startswith(skip): continue
    me=o.data; me.calc_loop_triangles()
    co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)
    M=np.array(o.matrix_world); w=co@M[:3,:3].T+M[:3,3]; w[:,0]*=-1; w[:,1]*=-1
    t=np.empty(len(me.loop_triangles)*3,np.int64); me.loop_triangles.foreach_get('vertices',t)
    vs.append(w); ts.append(t.reshape(-1,3)+off); off+=len(w)
V=np.vstack(vs); T=np.vstack(ts); print(V.shape,T.shape,V.min(0),V.max(0))
np.savez(out,V=V.astype(np.float32),T=T.astype(np.int32))
