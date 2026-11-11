import bpy, numpy as np, sys
out=sys.argv[sys.argv.index('--')+1]
data={}
for o in bpy.data.objects:
    if o.type!='MESH': continue
    me=o.data; n=len(me.vertices)
    co=np.empty(n*3,dtype=np.float32); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)
    M=np.array(o.matrix_world,dtype=np.float64)
    co=(co@M[:3,:3].T+M[:3,3]).astype(np.float32)
    nt=len(me.loop_triangles) if me.loop_triangles else 0
    me.calc_loop_triangles(); tri=np.empty(len(me.loop_triangles)*3,dtype=np.int32); me.loop_triangles.foreach_get('vertices',tri)
    data[o.name+'__v']=co; data[o.name+'__t']=tri.reshape(-1,3)
    print(o.name, n, len(me.loop_triangles), co.min(0), co.max(0), tuple(o.location), tuple(o.rotation_euler))
np.savez_compressed(out,**data)
