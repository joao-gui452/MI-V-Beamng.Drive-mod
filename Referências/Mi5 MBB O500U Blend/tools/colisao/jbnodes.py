import sys, json
sys.path.insert(0, r"C:/Users/lambo/AppData/Local/BeamNG/BeamNG.drive/current/mods/unpacked/mi_v2/Mi5 MBB O500U Blend/tools")
from jbeam_utils import loads
def load(path):
    return loads(open(path,encoding='utf8').read())
def nodes_of(d, parts=None):
    out={}
    for pname,p in d.items():
        if parts and pname not in parts: continue
        opts={}
        rows=p.get('nodes',[])
        if not rows: continue
        hdr=rows[0]
        for r in rows[1:]:
            if isinstance(r,dict): opts.update(r); continue
            if not isinstance(r,list): continue
            o=dict(opts)
            if len(r)>4 and isinstance(r[4],dict): o.update(r[4])
            out[r[0]]=dict(pos=tuple(r[1:4]),part=pname,**{k:o.get(k) for k in ('group','collision','selfCollision','nodeWeight')})
    return out
def tris_of(d):
    out=[]
    for pname,p in d.items():
        opts={}
        for r in p.get('triangles',[])[1:]:
            if isinstance(r,dict): opts.update(r); continue
            if isinstance(r,list): out.append((pname,r[0],r[1],r[2],dict(opts)))
    return out
