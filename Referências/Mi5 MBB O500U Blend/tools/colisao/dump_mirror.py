import bpy, numpy as np, sys
out=sys.argv[sys.argv.index('--')+1]
vs=[];ts=[];off=0
for o in bpy.data.objects:
    if o.type!='MESH' or not (o.name.startswith('Retrovisor') or o.name.startswith('Chuva_Espelho') or o.name.lower().startswith('reflexion')): continue
    me=o.data; me.calc_loop_triangles()
    co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)
    M=np.array(o.matrix_world); w=co@M[:3,:3].T+M[:3,3]; w[:,0]*=-1; w[:,1]*=-1
    t=np.empty(len(me.loop_triangles)*3,np.int64); me.loop_triangles.foreach_get('vertices',t)
    vs.append(w); ts.append(t.reshape(-1,3)+off); off+=len(w); print(o.name,len(w))
np.savez(out,V=np.vstack(vs).astype(np.float32),T=np.vstack(ts).astype(np.int32))
