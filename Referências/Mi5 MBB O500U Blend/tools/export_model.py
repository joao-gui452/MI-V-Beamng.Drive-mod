import bpy, os, json, re, math, shutil, sys
from pathlib import Path
from mathutils import Matrix, Vector
ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'mod/vehicles/mi5_o500u'; OUT.mkdir(parents=True,exist_ok=True)
TEX=OUT/'textures'; TEX.mkdir(exist_ok=True)
legacy=json.loads((ROOT/'build/legacy_materials.json').read_text(encoding='utf8'))
files={p.name.lower():p for folder in ('Texturas_LFD','02. Vidros') for p in (ROOT/folder).iterdir() if p.is_file()}
R=Matrix.Diagonal((-1,-1,1,1))
for c in bpy.data.collections: c.hide_render=False; c.hide_viewport=False
def unhide(lc):
    lc.exclude=False; lc.hide_viewport=False
    for c in lc.children: unhide(c)
unhide(bpy.context.view_layer.layer_collection)
bpy.context.view_layer.update()
excluded=[]; missing={}; manifest={'meshes':[], 'materials':{},'excluded':excluded,'missing_textures':missing}
exclude_exact={'Carroc_Mascaras.001','Emblema_Millennium.001','Retrovisores.001','RodaDD','RodaTD','RodaDE','RodaTE','Sombra','Skin_Vidros','Cobrador','Cinto_on','Pracheta_Tabela_on','Placa_antiga','PlacaFrente_off','PlacaFrente_on','PlacaLateral_off','PlacaLateral_on','Suporte_PlacaLateral','Seletor_Base','M3_Marcha_D','M3_Marcha_N','M3_Marcha_R','PN_Display_Boot','PN_Display_alertas','Ibis_TelaBoot','Numero_Carro_FT','Numero_Placa_FT','Trans','CortinaMotora','Mochila'}
exclude_prefix=('Cone','Humano','1 Humano','Parabrisa_','Chuva_','_Placas','Pl_Placas','Numero_','Txt_','AVL_txt','AVL_new_txt','Catraca_Txt','VDONew_txt','Pranch_','Indic_Texto','Matrix_txt','Matrix_Fase','Luz_Engine_On','Luz_Door_Off')
lamp_funcs={'Farol_Baixo_D':'lowbeam','Farol_Baixo_E':'lowbeam','Farol_Alto':'highbeam','DRL_D':'running','DRL_E':'running','Brakelight':'brakelights','Brakelight_Meio':'brakelights','Re':'reverse','Luzes_Seta_D.001':'signal_R','Luzes_Seta_E':'signal_L','Luz_Salao':'interior','PN_FarolAlto':'highbeam','PN_FreioMao':'parkingbrake','PN_SetaD':'signal_R','PN_SetaE':'signal_L'}
mat_cache={}; mats={}
# Cluster face and its dial/telltale overlays: the OMSI InstrumentalEuroVI_OFF.png is missing, so
# tools/gen_painel_texture.py draws a replacement (run it first). Needles spin about the dial normal
# (zzzPainel_instrumentos X rotation, 1.085 rad); any other tilt makes them swing out of the dial.
PAINEL_OBJS={'zzzPainel_instrumentos','PN_FarolBaixo','PN_Bateria','PN_ArBaixo','PN_Retarder'}
PAINEL_TILT=-62.166
painel=[]; painel_mats={}
def painel_material():
    if painel: return painel[0]
    new=bpy.data.materials.new('mi5_painel_instr'); new.use_nodes=True
    tex=TEX/'Painel_Instrumentos.color.png'
    if tex.exists():
        node=new.node_tree.nodes.new('ShaderNodeTexImage'); node.image=bpy.data.images.load(str(tex),check_existing=True)
        new.node_tree.links.new(node.outputs['Color'],new.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    path='/vehicles/mi5_o500u/textures/'
    stage={'baseColorMap':path+'Painel_Instrumentos.color.png','baseColorFactor':[1,1,1,1],'roughnessFactor':0.55,'metallicFactor':0}
    record={'name':new.name,'mapTo':new.name,'class':'Material','Stages':[stage,{},{},{}],'doubleSided':True,'materialTag0':'beamng','materialTag1':'vehicle','version':1.5,'dynamicCubemap':True}
    # Dial backlight with the headlights on, as citybus_gauges_on does.
    on=json.loads(json.dumps(record)); on['name']=on['mapTo']=new.name+'_on'
    on['Stages'][0].update(emissiveMap=path+'Painel_Instrumentos_g.color.png',emissiveFactor=[1,1,1],emissiveIntensityNits=50)
    painel_mats.update({new.name:record,new.name+'_on':on})
    manifest['materials'][new.name]={'source':'Instrumental','texture':str(tex),'glass':False,'mirror':False,'function':'lowhighbeam'}
    painel.append(new); return new
def texture_for(mat):
    slots=legacy.get(mat.name,{}).get('textures',[])
    slots=sorted(slots,key=lambda t: not bool(t['mapto']&1))
    for s in slots:
        n=s['path'].replace('\\','/').split('/')[-1].lower()
        if n in files: return files[n]
        aliases={'volante_e5.png':'volante-mb.dds','millennium_base3.dds':'Millennium_Base2.dds','mp_off_elsy.png':'MP_off.bmp','bake_rodas.png':'RodasAco.dds','banco_caio_motora_new.png':'BancoMotora.dds','banco_caio_motora_new_suporte.png':'Chassi.dds','skin_vidros_mi5.png':'Skin_Vidros_O500U.png','mercedesluzes_off.png':'mbluzesOFF.dds','instrumentos_painel.png':'mboff.dds','instrumentalmb_euro6.png':'Botoes.dds'}
        if n in aliases and aliases[n].lower() in files: return files[aliases[n].lower()]
        stem=Path(n).stem
        for p in files.values():
            if p.stem.lower()==stem: return p
    if slots: missing[mat.name]=[s['path'].replace('\\','/').split('/')[-1] for s in slots]
    return None
def material(mat, objname):
    if objname in PAINEL_OBJS: return painel_material()
    orig=mat.name if mat else 'unassigned'
    tex=texture_for(mat) if mat else None
    # Rain overlays and the window-paint template are glass layers in OMSI; drawn opaque they turn windows white.
    glasstex=bool(tex and (tex.parent.name=='02. Vidros' or tex.name.lower().startswith('skin_vidros')))
    isglass=('vidro' in orig.lower() and 'capelinha' not in orig.lower()) or objname.endswith('_Vidro') or glasstex
    mirror=objname.lower().startswith('reflexion')
    func=lamp_funcs.get(objname)
    color=(0.8,0.8,0.8,1)
    if mat: color=tuple(mat.diffuse_color)
    alpha=False
    # vidro_fosco.tga (grey, alpha 0.94) is the frosted partition behind the driver and by the doors, not a window.
    frosted=isglass and bool(tex and tex.name.lower().startswith('vidro_fosco'))
    if isglass: tex=None; color=(0.12,0.19,0.23,0.16); alpha=True
    if mirror: tex=None; color=(0.75,0.8,0.85,1)
    if not tex and ('ponteiro' in orig.lower()): color=(0.9,0.16,0.04,1)
    if not tex and ('preto' in orig.lower() or 'tela' in orig.lower() or 'display' in orig.lower() or objname.startswith('Bt_')): color=(0.015,0.015,0.015,1)
    if func and not tex: color=(0.7,0.05,0.025,1) if func=='brakelights' else ((0.8,0.35,0.02,1) if func.startswith('signal') else (0.8,0.8,0.7,1))
    # Only the sticker sheet has real transparency (grille and reflective-strip textures are fully opaque).
    # Alpha testing keeps stickers sorted correctly against the translucent glass.
    cutout=bool(tex and tex.name.lower().startswith('adesivos'))
    if objname in ('Matrix_F','Matrix_T'): tex=None; color=(0.006,0.006,0.006,1)
    special=objname if objname in ('PN_Display','sign_text') else None
    if objname=='PN_Display': tex=None; color=(0.03,0.07,0.06,1)
    key=(str(tex),color if not tex else (),alpha,isglass,frosted,mirror,func,special)
    if key in mat_cache: return mat_cache[key]
    name=('mirror_mi5_' if mirror else 'mi5_mat_')+'%03d'%len(mat_cache)
    new=bpy.data.materials.new(name); new.use_nodes=True; bsdf=new.node_tree.nodes.get('Principled BSDF')
    rough=0.15 if isglass or mirror else (0.3 if tex and tex.name=='Base_mi5_LFD.png' else 0.67)
    metallic=1 if mirror else (0.45 if 'chrome' in orig.lower() else 0)
    bsdf.inputs['Base Color'].default_value=color; bsdf.inputs['Roughness'].default_value=rough; bsdf.inputs['Metallic'].default_value=metallic
    bsdf.inputs['Alpha'].default_value=color[3]
    stage={'baseColorFactor':list(color), 'roughnessFactor':rough, 'metallicFactor':metallic, 'useAnisotropic':True}
    if tex:
        safe=re.sub('[^A-Za-z0-9_.-]','_',tex.name)
        if tex.suffix.lower() not in ('.dds','.png'):
            safe=Path(safe).stem+'.png'
            converted=bpy.data.images.load(str(tex),check_existing=False)
            _=converted.pixels[0] # Decode from the original path before changing output metadata.
            converted.filepath_raw=str(TEX/safe); converted.file_format='PNG'; converted.save()
        else: shutil.copy2(tex,TEX/safe)
        stage['baseColorMap']='vehicles/mi5_o500u/textures/'+safe; stage['baseColorFactor']=[1,1,1,1]
        im=bpy.data.images.load(str(tex),check_existing=True)
        node=new.node_tree.nodes.new('ShaderNodeTexImage'); node.image=im
        new.node_tree.links.new(node.outputs['Color'],bsdf.inputs['Base Color'])
        if cutout: new.node_tree.links.new(node.outputs['Alpha'],bsdf.inputs['Alpha'])
    if func=='interior': bsdf.inputs['Emission Color'].default_value=(0.8,0.8,0.65,1); bsdf.inputs['Emission Strength'].default_value=0.15
    record={'name':name,'mapTo':name,'class':'Material','Stages':[stage,{}, {}, {}],'doubleSided':True,'materialTag0':'beamng','materialTag1':'vehicle','version':1.5,'dynamicCubemap':True}
    if objname=='PN_Display': stage.update(baseColorMap='@mi5Dashboard',baseColorFactor=[1,1,1,1],emissive=True,emissiveFactor=[0.8,0.8,0.8]); record['dynamicCubemap']=False
    if alpha:
        # Material v1.5 takes opacity from opacityFactor (base colour alpha is ignored); set up like the Wentward glass.
        # Opacity 0.25 matches OMSI's vidro.tga alpha (0.263).
        if frosted: stage.update(baseColorFactor=[0.2,0.2,0.2,1],opacityFactor=0.8,metallicFactor=0,roughnessFactor=0.6)
        else: stage.update(baseColorFactor=[0.1,0.15,0.16,1],opacityFactor=0.25,metallicFactor=1,roughnessFactor=0.064,pixelSpecular=True)
        record.update(translucent=True,translucentBlendOp='PreMulAlpha',translucentRecvShadows=True,castShadows=False,alphaRef=0)
        new.surface_render_method='DITHERED'
    if cutout:
        record.update(alphaTest=True,alphaRef=127)
        new.surface_render_method='DITHERED'
    if mirror: record.update(dynamicCubemap=True)
    if func:
        record['glow_function']=func
    mats[name]=record; mat_cache[key]=new
    manifest['materials'][name]={'source':orig,'texture':str(tex) if tex else None,'glass':isglass,'mirror':mirror,'function':func}
    return new
# OMSI stacks coplanar layers on each pane (inner glass, outer reflection, rain, window paint). BeamNG draws them all
# as one translucent glass and the stack turns the windows almost opaque, so overlay faces lying on an inner pane are
# dropped. Overlay faces with no pane under them (windows modelled with a single layer) are kept.
import bmesh
from mathutils.bvhtree import BVHTree
def textures_of(mat): return [t['path'].replace('\\','/').split('/')[-1].lower() for t in legacy.get(mat.name,{}).get('textures',[])] if mat else []
def face_textures(o,p): return textures_of(o.data.materials[p.material_index]) if p.material_index<len(o.data.materials) else []
exported=[o for o in bpy.data.objects if o.type=='MESH' and len(o.data.polygons) and o.name not in exclude_exact and not o.name.startswith(exclude_prefix)]
pane=bmesh.new()
for o in exported:
    for p in o.data.polygons:
        if any(t.startswith(('vidro.','vidro_fosco')) for t in face_textures(o,p)):
            pane.faces.new([pane.verts.new(o.matrix_world@o.data.vertices[v].co) for v in p.vertices])
pane_tree=BVHTree.FromBMesh(pane); pane.free()
glass_overlays={}
for o in exported:
    for p in o.data.polygons:
        if any(t.startswith(('vidro_fora','regen','skin_vidros')) for t in face_textures(o,p)):
            dist=pane_tree.find_nearest(o.matrix_world@p.center)[3]
            if dist is not None and dist<0.03: glass_overlays.setdefault(o.name,[]).append(p.index)
manifest['dropped_glass_overlays']={k:len(v) for k,v in glass_overlays.items()}
groups={}; props={}
wheel_names={'RodaDEA':'mi5_wheel_FL','RodaDDA':'mi5_wheel_FR','RodaTEA':'mi5_wheel_RL','RodaTDA':'mi5_wheel_RR'}
for obj in list(bpy.data.objects):
    if obj.type!='MESH' or not len(obj.data.polygons) or obj.name in exclude_exact or obj.name.startswith(exclude_prefix):
        excluded.append(obj.name); bpy.data.objects.remove(obj,do_unlink=True); continue
    name=obj.name
    obj.hide_render=False; obj.hide_viewport=False; obj.hide_set(False)
    # Bake evaluated source coordinates: old layers and parent transforms can differ from location fields.
    obj.data=obj.data.copy(); world=obj.matrix_world.copy()
    if name in glass_overlays:
        bm=bmesh.new(); bm.from_mesh(obj.data); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm,geom=[bm.faces[i] for i in glass_overlays[name]],context='FACES'); bm.to_mesh(obj.data); bm.free()
    # All joined meshes must use the same primary UV layer; OMSI used different layer names.
    if obj.data.uv_layers:
        active=next((uv.name for uv in obj.data.uv_layers if uv.active_render),obj.data.uv_layers.active.name)
        for uvname in [uv.name for uv in obj.data.uv_layers]:
            if uvname!=active: obj.data.uv_layers.remove(obj.data.uv_layers[uvname])
        obj.data.uv_layers[0].name='UVMap'
    obj.parent=None; obj.animation_data_clear(); obj.constraints.clear(); obj.matrix_world=Matrix.Identity(4)
    obj.data.transform(R@world)
    if name=='PN_Display' and obj.data.uv_layers:
        xx=[v.co.x for v in obj.data.vertices]; zz=[v.co.z for v in obj.data.vertices]
        uv=obj.data.uv_layers[0]
        for poly in obj.data.polygons:
            for li in poly.loop_indices:
                co=obj.data.vertices[obj.data.loops[li].vertex_index].co
                uv.data[li].uv=((max(xx)-co.x)/(max(xx)-min(xx)),(co.z-min(zz))/(max(zz)-min(zz)))
    for i,m in enumerate(list(obj.data.materials)): obj.data.materials[i]=material(m,name)
    if not obj.data.materials: obj.data.materials.append(material(None,name))
    if name in wheel_names: group=wheel_names[name]
    elif re.match(r'Porta[DE]_\d',name): group='mi5_'+re.match(r'Porta[DE]_\d',name)[0].lower()
    elif name=='Volante' or name.startswith('PN_Ponteiro'): group='mi5_'+name.lower()
    elif name.lower().startswith('reflexion'): group='mi5_'+name.lower()
    elif name in ('Chassi_Frente','Chassi_Tras','Catalisador'): group='mi5_chassis'
    elif name in ('Vidros','Vidro_Mot1','Vidro_Mot2'): group='mi5_glass'
    else: group='mi5_body'
    groups.setdefault(group,[]).append(obj)
    if group.startswith('mi5_porta'):
        bounds=[v.co for v in obj.data.vertices]
        # Both leaves rotate inward about the outer vertical jamb.
        side=1 if 'portae' in group else -1
        index=int(group[-1]); ys=[v.y for v in bounds]
        pivot=Vector((side*1.14, min(ys) if index%2==0 else max(ys),0.523))
        props[group]={'pivot':list(pivot),'rotation':[0,0,side*(90 if index%2==0 else -90)],'func':'doorLever'}
    elif name=='Volante':
        pivot=R@world.translation
        props[group]={'pivot':list(pivot),'rotation':[0,0,1],'func':'steering','tilt':-math.degrees(0.35780859)}
    elif name.startswith('PN_Ponteiro'):
        pivot=R@world.translation
        specs={'PN_PonteiroVEL':('wheelspeed',-6,36.111),'PN_PonteiroRPM':('rpm',-0.065,3500),'PN_PonteiroGAS':('fuel',-80,1),'PN_PonteiroAR':('airpressure',-0.16,1000)}
        func,coef,maximum=specs[name]
        props[group]={'pivot':list(pivot),'rotation':[0,0,coef],'func':func,'tilt':PAINEL_TILT,'max':maximum}
# Join per physical or animated component.
for group,objs in groups.items():
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]; bpy.ops.object.join(); obj=objs[0]; obj.name=group; obj.data.name=group
    if group in props:
        pivot=Vector(props[group]['pivot']); obj.data.transform(Matrix.Translation(-pivot)); obj.location=pivot
        if 'tilt' in props[group]:
            tilt=props[group]['tilt']; obj.data.transform(Matrix.Rotation(math.radians(-tilt),4,'X')); obj.rotation_euler.x=math.radians(tilt)
    manifest['meshes'].append({'name':group,'vertices':len(obj.data.vertices),'triangles':sum(len(p.vertices)-2 for p in obj.data.polygons),'sources':[o for o in []]})
# Readable destination displays, independent of external OMSI fonts.
signmat=material(None,'sign_text'); signmat.diffuse_color=(1,0.48,0.04,1)
bs=signmat.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(1,0.45,0.025,1); bs.inputs['Emission Color'].default_value=(1,0.35,0.01,1); bs.inputs['Emission Strength'].default_value=1
mats[signmat.name]['Stages'][0].update(baseColorFactor=[1,0.48,0.04,1],emissiveFactor=[1,0.48,0.04],emissive=True)
for nam,pos,rot,size,text in [('front',(0,-5.924,2.94),(math.pi/2,0,0),0.132,'MILLENIUM V'),('rear',(0,6.571,2.865),(math.pi/2,0,math.pi),0.093,'O 500 U')]:
    bpy.ops.object.text_add(location=pos,rotation=rot); o=bpy.context.object; o.data.body=text; o.data.align_x='CENTER'; o.data.size=size; o.data.extrude=0; o.data.materials.append(signmat)
    bpy.ops.object.convert(target='MESH'); o=bpy.context.object; bpy.ops.object.transform_apply(location=True,rotation=True,scale=True); o.name='mi5_sign_'+nam; o.data.name=o.name
    manifest['meshes'].append({'name':o.name,'vertices':len(o.data.vertices)})
manifest['props']=props
(ROOT/'build/model_manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False),encoding='utf8')
# Glow variants are switched by electrics in JBeam.
glow={}
for name,record in list(mats.items()):
    func=record.pop('glow_function',None)
    if func:
        off=json.loads(json.dumps(record)); on=json.loads(json.dumps(record)); on['name']=on['mapTo']=name+'_on'; on['Stages'][0].update(emissive=True,emissiveFactor=[2,2,2],glow=True)
        mats[name+'_on']=on; glow[name]={'simpleFunction':func,'off':name,'on':name+'_on'}
if painel_mats:
    mats.update(painel_mats); glow['mi5_painel_instr']={'simpleFunction':'lowhighbeam','off':'mi5_painel_instr','on':'mi5_painel_instr_on'}
(OUT/'main.materials.json').write_text(json.dumps(mats,indent=2),encoding='utf8')
# Source DDS files are 24-bit, non power-of-two or lack mips; BeamNG renders those as NO TEXTURE.
sys.path.insert(0,str(Path(__file__).resolve().parent)); import fix_textures; fix_textures.fix_vehicle(OUT)
(ROOT/'build/glowmap.json').write_text(json.dumps(glow,indent=2))
bpy.ops.object.select_all(action='SELECT')
try:
    bpy.ops.wm.collada_export(filepath=str(OUT/'mi5_o500u.dae'),selected=True,apply_modifiers=True,triangulate=True,use_texture_copies=False,include_children=False,include_armatures=False)
except Exception as e:
    raise RuntimeError('COLLADA export failed: '+str(e))
# Preserve an editable converted file alongside the untouched original.
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'build/MilleniumV_BeamNG.blend'))
# Studio preview also supplies the vehicle-selector thumbnail.
scene=bpy.context.scene; scene.render.engine='CYCLES'; scene.cycles.samples=24
scene.render.resolution_x=1280; scene.render.resolution_y=720; scene.render.resolution_percentage=100
scene.world.color=(0.45,0.45,0.45)
scene.view_settings.view_transform='AgX'
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-0.035)); floor=bpy.context.object
fm=bpy.data.materials.new('studio_floor'); fm.diffuse_color=(0.12,0.14,0.17,1); floor.data.materials.append(fm)
for loc,energy,size in [((4,-3,12),2600,10),((-6,3,9),2000,8),((2,8,10),2100,7)]:
    bpy.ops.object.light_add(type='AREA',location=loc); o=bpy.context.object; o.data.energy=energy; o.data.shape='DISK'; o.data.size=size; o.rotation_euler=(Vector((0,0,1))-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(-12,-15,7)); cam=bpy.context.object; cam.rotation_euler=(Vector((0,0,1.5))-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.type='ORTHO'; cam.data.ortho_scale=16.5; scene.camera=cam
scene.render.image_settings.file_format='PNG'; scene.render.filepath=str(ROOT/'build/preview.png'); bpy.ops.render.render(write_still=True)
print('EXPORTED',len(manifest['meshes']),'meshes,',len(mats),'materials,',len(missing),'texture fallbacks')
