from pathlib import Path
import json, math, xml.etree.ElementTree as ET
from jbeam_utils import loads
from fix_textures import dds_header, dds_ok
ROOT=Path(__file__).resolve().parent.parent; OUT=ROOT/'mod/vehicles/mi5_o500u'
# The game merges every *.jbeam and *.materials.json of the vehicle folder (mi5_o500u_volvo, mi5_o500u_recursos...)
parts={}; errors=[]; stats={}
for f in sorted(OUT.glob('*.jbeam')): parts.update(loads(f.read_text(encoding='utf8')))
mat={}
for f in sorted(OUT.glob('*.materials.json')): mat.update(json.loads(f.read_text()))
model=json.loads((ROOT/'build/model_manifest.json').read_text(encoding='utf8'))
meshes={m['name'] for m in model['meshes']}
for cfgname in ('urbano','lotado'):
    cfg=json.loads((OUT/(cfgname+'.pc')).read_text()); selected={}; pending=['mi5_o500u']; shared=set()
    while pending:
        name=pending.pop()
        if name in selected or not name: continue
        if name not in parts:
            if name.startswith('mi5_'): errors.append('Missing part '+name)
            else: shared.add(name)
            continue
        p=parts[name]; selected[name]=p
        for slot in p.get('slots2',[])[1:]:
            if not isinstance(slot,list): continue
            choice=cfg['parts'].get(slot[0],slot[3]); pending.append(choice)
            if choice in parts and parts[choice]['slotType'] not in slot[1]: errors.append('Slot mismatch '+choice)
    nodes={}; groups=set(); beams=0
    for p in selected.values():
        defaults={}
        for row in p.get('nodes',[])[1:]:
            if isinstance(row,dict): defaults.update(row); continue
            opts=dict(defaults)
            if len(row)>4: opts.update(row[4])
            nodes[row[0]]=row[1:4]
            gr=opts.get('group',[]); groups.update([gr] if isinstance(gr,str) else gr)
    for n,p in selected.items():
        for section in ('beams','hydros','triangles','refNodes','props','mirrors','pressureWheels','camerasInternal'):
            rows=p.get(section,[])
            if not rows: continue
            header=rows[0]
            refs=[i for i,v in enumerate(header) if v.endswith(':') and v!='[group]:']
            for row in rows[1:]:
                if not isinstance(row,list): continue
                if section=='beams': beams+=1
                for i in refs:
                    if i<len(row) and isinstance(row[i],str) and row[i] not in nodes: errors.append(f'{cfgname}/{n}/{section}: missing node {row[i]}')
        for row in p.get('flexbodies',[])[1:]:
            if not isinstance(row,list): continue
            if row[0] not in meshes: errors.append('Missing mesh '+row[0])
            # Wheels generate their group nodes at runtime.
            if not any(g in groups or g.startswith(('wheel','tire')) for g in row[1]): errors.append('Missing flexbody group '+row[0])
        for row in p.get('props',[])[1:]:
            if isinstance(row,list) and row[1] not in meshes and row[1] not in ('SPOTLIGHT','POINTLIGHT'): errors.append('Missing prop '+row[1])
    for n,xyz in nodes.items():
        if not all(isinstance(v,(float,int)) and math.isfinite(v) for v in xyz): errors.append('Invalid node '+n)
    devices={}
    for p in selected.values():
        for d in p.get('powertrain',[])[1:]:
            if isinstance(d,list): devices[d[1]]=d
    for n,d in devices.items():
        # The official rear-drive bus declares disconnected front shafts. The engine
        # intentionally makes them roots so the front wheels can freewheel.
        freewheel=(n in ('wheelaxle_FL','wheelaxle_FR') and d[2]=='differential_F')
        if d[2]!='dummy' and d[2] not in devices and not freewheel: errors.append('Missing powertrain input '+str(d))
    stats[cfgname]={'parts':len(selected),'nodes':len(nodes),'beams':beams,'powertrain_devices':list(devices),'shared_parts':sorted(shared)}
for name,m in mat.items():
    for stage in m['Stages']:
        for k,v in stage.items():
            if not (k.endswith('Map') and isinstance(v,str) and v.lstrip('/').startswith('vehicles/mi5_o500u/')): continue
            tex=ROOT/'mod'/v.lstrip('/')
            if not tex.is_file(): errors.append('Missing texture '+v)
            elif tex.suffix.lower()=='.dds' and not dds_ok(dds_header(tex.read_bytes()[:128])): errors.append('DDS the game cannot load well (24-bit, non power-of-two or no mips) '+v)
ns={'c':'http://www.collada.org/2005/11/COLLADASchema'}
dae=ET.parse(OUT/'mi5_o500u.dae')
scene_names={n.attrib.get('name') for n in dae.findall('.//c:library_visual_scenes//c:node',ns)}
for mesh in meshes:
    if mesh not in scene_names: errors.append('Mesh not found in DAE '+mesh)
for m in dae.findall('.//c:library_materials/c:material',ns):
    if m.attrib.get('name') not in mat: errors.append('Unmapped Collada material '+m.attrib.get('name',''))
report={'ok':not errors,'errors':sorted(set(errors)),'configurations':stats,'materials':len(mat),'meshes':len(meshes),'texture_files':len(list((OUT/'textures').iterdir()))}
(ROOT/'build/validation_report.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2)); raise SystemExit(1 if errors else 0)
