"""Build an isolated Millenium V vehicle from the installed Wentward physics."""
import json, copy, shutil, zipfile, math
from pathlib import Path
from jbeam_utils import loads
ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'mod/vehicles/mi5_o500u'; OUT.mkdir(parents=True,exist_ok=True)
REF=ROOT/'build/reference/vehicles/citybus'
allparts=json.loads((ROOT/'build/donor_parts.json').read_text())
config=loads((REF/'base.pc').read_text()); config['parts']['citybus_transmission']='citybus_transmission_6A'
config['parts']['citybus_finaldrive_R']='citybus_finaldrive_R_456'
# Resolve the full default part tree so every mechanical dependency remains present.
selected={}; pending=['citybus']
while pending:
    name=pending.pop()
    if name in selected or name not in allparts: continue
    part=copy.deepcopy(allparts[name]); selected[name]=part
    for s in part.get('slots2',[])[1:]:
        if isinstance(s,list): pending.append(config['parts'].get(s[0],s[3]))
for name in ('citybus_transmission_6A','citybus_finaldrive_R_456'): selected[name]=copy.deepcopy(allparts[name])
def ymap(y):
    anchors=[(-6.155,-6.30),(-4.09,-3.50017),(3.356,2.99681),(6.24,6.72)]
    index=0 if y<anchors[1][0] else (1 if y<anchors[2][0] else 2)
    a,b=anchors[index:index+2]; return a[1]+(y-a[0])*(b[1]-a[1])/(b[0]-a[0])
def zmap(z): return z+0.0745 if z<0.8 else 0.8745+(z-0.8)*(3.35-0.8745)/(2.79-0.8)
def xyz(x,y,z): return [round(x*0.96,6),round(ymap(y),6),round(zmap(z),6)]
for name,p in selected.items():
    for k in ('flexbodies','props','mirrors','glowMap','triggers2','triggerEventLinks2','actionsEnabled','destsign','nextstop','analogOdometer'):
        p.pop(k,None)
    p['information']['authors']='BeamNG (estrutura base); conversao local Millenium V'
    for n in p.get('nodes',[])[1:]:
        if isinstance(n,list) and len(n)>3 and all(isinstance(v,(int,float)) for v in n[1:4]): n[1:4]=xyz(*n[1:4])
    for cam in p.get('camerasInternal',[])[1:]:
        if isinstance(cam,list): cam[1:4]=xyz(*cam[1:4])
    for s in p.get('slots2',[])[1:]:
        if not isinstance(s,list): continue
        # Keep selectable names internally private, and remove options requiring donor artwork.
        for options in s[5:]:
            if isinstance(options,dict) and 'variables' in options:
                v=options['variables']
                if all(k in v for k in ('$posX','$posY','$posZ')): v['$posX'],v['$posY'],v['$posZ']=xyz(v['$posX'],v['$posY'],v['$posZ'])
        if s[0] in config['parts']:
            s[3]=config['parts'][s[0]] if config['parts'][s[0]]!='none' else ''
        if s[3].startswith('citybus') and s[3] not in selected: s[3]=''
    for w in p.get('pressureWheels',[]):
        if isinstance(w,dict) and 'radius' in w: w['radius']=0.521
    if 'controller' in p:
        p['controller']=[r for r in p['controller'] if not (isinstance(r,list) and r[0]=='gauges/analogOdometer')]
# Engine: target net full-load OM926 LA curve. Turbo boost is represented in the curve.
engine=selected['citybus_engine']; engine['information']['name']='Mercedes-Benz OM 926 LA 7.2L - 286 cv'
engine['slots2']=[s for s in engine['slots2'] if not(isinstance(s,list) and s[0] in ('citybus_turbo','n2o_system'))]
engine['mainEngine'].pop('turbocharger',None)
curve=[(0,0),(200,280),(400,420),(650,590),(800,810),(1000,1020),(1200,1100),(1400,1100),(1600,1100),(1800,1080),(2000,1004),(2200,913),(2400,700),(2600,350)]
engine['mainEngine']['torque']=[['rpm','torque']]+[[rpm,round(tq+30+0.3*rpm*math.pi/30,2) if rpm else 0] for rpm,tq in curve]
engine['mainEngine'].update(idleRPM=650,maxRPM=2400,inertia=2.1,engineBrakeTorque=100,uiName='OM 926 LA')
selected.pop('citybus_turbo_280',None)
tr=selected['citybus_transmission_6A']; tr['information']['name']='ZF EcoLife - 6 marchas automaticas'
tr['gearbox']['gearRatios']=[-3.77,0,3.36,1.87,1.44,1,0.72,0.615]
tr['vehicleController'].update(highShiftUpRPM=2150,highShiftDownRPM=1100,lowShiftUpRPM=1500,lowShiftDownRPM=850,transmissionGearChangeDelay=0.6)
selected['citybus_finaldrive_R_456']['differential_R']['gearRatio']=5.875
selected['citybus_finaldrive_R_456']['information']['name']='Diferencial urbano 5.875:1'
fuel=selected['citybus_fueltank']; fuel['mainTank']['fuelCapacity']=300; fuel['variables'][1][4]=200; fuel['variables'][1][6]=300
# The variant is fixed: hide unused paint/seats/extra-part options without changing game-wide slots.
for p in selected.values():
    if 'slots2' in p:
        p['slots2']=[s for s in p['slots2'] if not(isinstance(s,list) and s[0] in ('paint_design','skin_seats','skin_signtype','licenseplate_design_2_1','citybus_mod','citybus_body_mod','citybus_roof_mod','citybus_intdisplays','citybus_seats_ballast'))]
frame=selected['citybus_frame']
frame['cameraExternal'].update(distance=13,offset={'x':0.49,'y':4.05,'z':1.7})
frame['cameraChase'].update(distance=13,offset={'x':0.49,'y':4.05,'z':1.9})
for c in frame['camerasInternal']:
    if isinstance(c,list) and c[0]=='dash': c[1:5]=[0.67,-5.1,2.18,68]
    if isinstance(c,list) and c[0]=='rider': c[1:5]=[0,-1.1,2.3,75]
selected['citybus']['information']['name']='Caio Millenium V - Mercedes-Benz O 500 U'
# Rename parts and node groups, preserving standard shared wheel / engine electric names.
parts=json.loads(json.dumps(selected).replace('citybus','mi5_o500u'))
P='mi5_o500u'
bodygroups=[P+'_frame',P+'_frame_upper',P+'_side_L',P+'_side_R',P+'_frontpanel',P+'_roof',P+'_interior']
model=json.loads((ROOT/'build/model_manifest.json').read_text(encoding='utf8'))
body=parts[P+'_body']; body['flexbodies']=[['mesh','[group]:','nonFlexMaterials']]
for mesh in ('mi5_body','mi5_glass','mi5_sign_front','mi5_sign_rear','mi5_reflexion0','mi5_reflexion1','mi5_reflexion2'):
    body['flexbodies'].append([mesh,bodygroups,[]])
parts[P+'_frame']['flexbodies']=[['mesh','[group]:','nonFlexMaterials'],['mi5_chassis',[P+'_frame',P+'_frame_upper'],[]]]
for axle in ('F','R'):
    wheel=parts[P+'_wheel_'+axle+'_steel']; wheel['flexbodies']=[['mesh','[group]:','nonFlexMaterials']]
    for side in ('L','R'):
        corner=axle+side; groups=['wheel_'+corner,'wheelhub_'+corner,'tire_'+corner]
        if axle=='R': groups+=['wheel_'+corner+'2','tire_'+corner+'2']
        wheel['flexbodies'].append(['mi5_wheel_'+corner,groups,[]])
body['glowMap']=json.loads((ROOT/'build/glowmap.json').read_text())
# Props use global placement to avoid inheriting an unrelated donor steering-column transform.
body['props']=[['func','mesh','idRef:','idX:','idY:','baseRotation','rotation','translation','min','max','offset','multiplier']]
zero={'x':0,'y':0,'z':0}
# baseRotationGlobal.x is the negated Blender object X rotation (official traffic_ardente/vivace, md_series, sunburst2 DAEs all do this).
for mesh,spec in model['props'].items():
    pivot=dict(zip('xyz',spec['pivot'])); rotation=dict(zip('xyz',spec['rotation']))
    body['props'].append([spec['func'],mesh,'fm3r','fm3l','fm5r',zero,rotation,zero,-1000 if spec['func']=='steering' else 0,spec.get('max',1000 if spec['func']=='steering' else 1),0,1,{'baseTranslationGlobal':pivot,'baseRotationGlobal':{'x':-spec.get('tilt',0),'y':0,'z':0}}])
body['mirrors']=[['mesh','idRef:','id1:','id2:']]
for mesh,pos,angle,label in [('mi5_reflexion0',(1.35,-5.49,2.2),-22,'Retrovisor esquerdo'),('mi5_reflexion1',(-1.37,-6.28,2.25),24,'Retrovisor direito'),('mi5_reflexion2',(-0.25,-5.85,2.8),0,'Retrovisor interno')]:
    nodes={r[0]:r[1:4] for r in parts[P+'_frame']['nodes'] if isinstance(r,list) and isinstance(r[1],(int,float))}
    offset={k:pos[i]-nodes['fm3r'][i] for i,k in enumerate('xyz')}
    body['mirrors'].append([mesh,'fm3r','fm3l','fm5r',{'refBaseTranslation':offset,'baseRotationGlobal':{'x':0,'y':0,'z':angle},'label':label}])
# Position headlight sources on the new face. Shared bulb slots keep BeamNG's light rendering.
for s in body['slots2'][1:]:
    if isinstance(s,list) and 'headlight_' in s[0]:
        v=s[-1]['variables']; side=1 if '_L_' in s[0] else -1
        v.update({'$posX':side*(0.947 if 'low' in s[0] else 1.06),'$posY':-6.19,'$posZ':1.08 if 'low' in s[0] else 1.14})
# UI, button bindings, pneumatics and reverse warning.
parts[P]['controller'].append(['mi5_instruments'])
parts[P]['slots2'].append([P+'_load',[P+'_load'],[],'','Carga de passageiros'])
parts[P+'_load']={'information':{'authors':'Conversao local','name':'60 passageiros - lastro de 4.200 kg','value':0},'slotType':P+'_load','nodes':[['id','posX','posY','posZ'],{'nodeWeight':700,'collision':False,'selfCollision':False,'group':'mi5_passenger_load'}], 'beams':[['id1:','id2:'],{'beamSpring':3000000,'beamDamp':2500,'beamDeform':'FLT_MAX','beamStrength':'FLT_MAX'}]}
# Six independently constrained ballast masses, without duplicate node IDs.
floor=[r for r in parts[P+'_frame']['nodes'] if isinstance(r,list) and len(r)>3 and isinstance(r[1],(int,float)) and r[0].startswith('fm') and -2.5<r[2]<3.8]
for i,y in enumerate((-2.2,-1.2,-0.2,0.8,1.8,2.8)):
    node='mi5load'+str(i); parts[P+'_load']['nodes'].append([node,0,y,1.15])
    attachments=sorted(floor,key=lambda r:(r[2]-y)**2+(abs(r[1])-1.0)**2)[:6]
    for row in attachments: parts[P+'_load']['beams'].append([node,row[0]])
(OUT/'mi5_o500u.jbeam').write_text('// Adapted from the installed BeamNG Wentward citybus. See CREDITS.txt.\n'+json.dumps(parts,ensure_ascii=False,indent=2),encoding='utf8')
(OUT/'lua/controller').mkdir(parents=True,exist_ok=True)
shutil.copy2(REF/'lua/controller/bus.lua',OUT/'lua/controller/bus.lua')
(OUT/'inputmaps').mkdir(exist_ok=True)
shutil.copy2(REF/'inputmaps/keyboard.json',OUT/'inputmaps/keyboard.json')
bindings=json.loads((OUT/'inputmaps/keyboard.json').read_text())
bindings['bindings']=[b for b in bindings['bindings'] if b['action']!='jato']
(OUT/'inputmaps/keyboard.json').write_text(json.dumps(bindings,indent=2))
actions=loads((REF/'citybus_default.interaction.json').read_text())['actions']
labels={'toggle_doors':'Abrir/fechar portas','toggle_kneel':'Ajoelhar suspensao','max_rideHeight':'Elevar suspensao','default_rideHeight':'Altura normal','setGearR':'Selecionar re','setGearD':'Selecionar D'}
for name,a in actions.items(): a.update(title=labels[name],desc=labels[name],cat='vehicle_specific')
(OUT/'input_actions.json').write_text(json.dumps(actions,indent=2))
pcparts={k.replace('citybus',P):v.replace('citybus',P) for k,v in config['parts'].items() if v not in ('none','') and v!='citybus_turbo_280'}
pcparts[P+'_transmission']=P+'_transmission_6A'; pcparts[P+'_finaldrive_R']=P+'_finaldrive_R_456'
for k in list(pcparts):
    if k in ('paint_design','skin_seats','skin_signtype','licenseplate_design_2_1') or (pcparts[k].startswith(P) and pcparts[k] not in parts): del pcparts[k]
pc={'format':2,'model':P,'mainPartName':P,'parts':pcparts,'vars':{'$fuel':200,'$tirepressure_F':95,'$tirepressure_R':95,'$ffbstrength':0.75}}
for name,loaded in [('urbano',False),('lotado',True)]:
    pc['parts'][P+'_load']=P+'_load' if loaded else ''
    (OUT/(name+'.pc')).write_text(json.dumps(pc,indent=2))
    info={'Configuration':'O 500 U - '+('60 passageiros (A)' if loaded else 'Urbano (A)'),'Description':'Millenium V, OM 926 LA, ZF EcoLife 6 marchas, suspensao pneumatica. '+('Lastro de passageiros.' if loaded else 'Configuracao sem passageiros.'),'Transmission':'Automatic','Drivetrain':'RWD','Fuel Type':'Diesel','Config Type':'Factory','defaultPaintName1':'White','Value':220000,'Weight':None}
    info.pop('Weight'); (OUT/('info_'+name+'.json')).write_text(json.dumps(info,indent=2))
    shutil.copy2(ROOT/'build/preview.png',OUT/(name+'.png'))
info={'Name':'Millenium V O 500 U','Brand':'Caio / Mercedes-Benz','Author':'Modelo fornecido pelo usuario; fisica adaptada do Wentward/BeamNG','Country':'Brazil','Type':'Truck','Body Style':'Bus','Drivetrain':'RWD','Transmission':'Automatic','Fuel Type':'Diesel','Region':'southAmerica','Derby Class':'Heavy Truck','default_pc':'urbano','Description':'Caio Millenium V com chassi Mercedes-Benz O 500 U. Conversao local.','Years':{'min':2022,'max':2026},'paints':{'White':{'baseColor':[0.85,0.85,0.85,1],'metallic':0,'roughness':0.45,'clearcoat':0.5,'clearcoatRoughness':0.2}},'defaultPaintName1':'White'}
(OUT/'info.json').write_text(json.dumps(info,indent=2)); shutil.copy2(ROOT/'build/preview.png',OUT/'default.png')
# Document the build's exact donor fingerprint for reproducibility.
(ROOT/'build/build_report.json').write_text(json.dumps({'parts':len(parts),'node_count':sum(sum(isinstance(r,list) for r in p.get('nodes',[])[1:]) for p in parts.values()),'wheelbase_m':6.49698,'body_length_m':13.02,'target_engine_cv':286,'target_torque_nm':1100,'source':'content/vehicles/citybus.zip'},indent=2))
print('Built',len(parts),'parts in',OUT)
