import sys, json; sys.path.insert(0, sys.argv[1])
from jbnodes import *
d=load(sys.argv[2])
# resolve the part tree for both configs
V=r"C:/Users/lambo/AppData/Local/BeamNG/BeamNG.drive/current/mods/unpacked/mi_v2/vehicles/mi5_o500u/"
for pc in ('urbano.pc','lotado.pc'):
    cfg=json.load(open(V+pc))['parts']
    sel=[]; todo=['mi5_o500u']
    while todo:
        n=todo.pop()
        if n not in d or n in sel: continue
        sel.append(n)
        for s in d[n].get('slots2',d[n].get('slots',[]))[1:]:
            if isinstance(s,list):
                ch=cfg.get(s[0],s[3]) if s[0] in cfg else s[3]
                if ch: todo.append(ch)
    nodes=set()
    for n in sel:
        for r in d[n].get('nodes',[])[1:]:
            if isinstance(r,list): nodes.add(r[0])
    missing=[]
    for n in sel:
        for sec in ('beams','triangles','hydros','torsionbars','rails','slidenodes'):
            v=d[n].get(sec)
            if not v: continue
            rows=v.values() if isinstance(v,dict) else v[1:]
            for r in rows:
                ids=r.get('links:',[]) if isinstance(r,dict) else [x for x in r[:4] if isinstance(x,str)] if isinstance(r,list) else []
                if isinstance(r,list) and sec in ('beams','hydros'): ids=r[:2]
                if isinstance(r,list) and sec=='triangles': ids=r[:3]
                if isinstance(r,list) and sec=='slidenodes': ids=r[:1]
                for x in ids:
                    if isinstance(x,str) and x not in nodes and not x.endswith(':'): missing.append((n,sec,x))
    print(pc,'parts',len(sel),'nodes',len(nodes),'missing refs',len(missing),missing[:10])
