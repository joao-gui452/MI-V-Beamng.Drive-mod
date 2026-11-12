# Separa do mi5_body / mi5_glass as pecas que se soltam na colisao (2026-11-08).
#   blender -b build/MilleniumV_BeamNG.blend --factory-startup --python tools/colisao/pecas_soltas_dae.py -- [--out <dir>] [--dry <dir>]
#
# Antes, todo o 3D externo era um mesh so (mi5_body) amarrado aos nos da carroceria. Quando as pecas fisicas
# (mirror_L/R, bumper_F/R) se soltavam, so os nos caiam e o 3D ficava no onibus. Agora:
#   mi5_retrovisor_L/R  carcaca e braco dos retrovisores externos (material mi5_mat_059)  -> grupo mirror_L/R
#   mi5_parachoque_F    para-choque dianteiro (ilha mi5_mat_021 de baixo + placa e batentes) -> bumper_F
#   mi5_farol_L/R       carcaca, lente, DRL e moldura dos farois (ficam no para-choque)      -> bumper_F
#   mi5_parachoque_R    para-choque traseiro (ilha mi5_mat_021 + placa, refletores)          -> bumper_R
# 2026-11-10:
#   mi5_capo_F          painel da estrela entre os farois                                     -> accessdoor_F
#   mi5_tampa_motor     tampa traseira do motor (com a grade e o filete do 3o freio)          -> enginedoor
#   mi5_tampa_RL/RR     grades dos lados do motor                                             -> accessdoor_RL/RR
#   mi5_tampa_FL        bagageiro dianteiro esquerdo                                          -> accessdoor_FL
#   mi5_farol_<L|R>_<mat>, mi5_lanterna_<L|R>_<mat>  farois e lanternas, um mesh por material, para a lente
#                       virar mi5_lente_quebrada no deformGroup do vidro (headlightglass_*/taillight_glass_*)
#   As tampas sao pecas proprias da malha, so encostadas na casca: sao achadas pelas ilhas da topologia (sem
#   soldar vertices), dentro de uma caixa medida no 3D. A tampa superior traseira (hvacdoor) e o letreiro
#   dianteiro nao tem peca propria no 3D e ficam na carroceria.
#   mi5_vidro_<grupo>_<mat>  vidros das janelas, para-brisa e letreiros, um mesh por deformGroup e material, para
#                       o JBeam trocar o material por quebrado quando as vigas do vidro deformam
# O que fica no mi5_body/mi5_glass nao muda. O .blend NAO e salvo: gen_art_3d.py le o mi5_body inteiro do .blend.
# Por isso, rode este script de novo depois de export_model.py ou de qualquer fix_*.py que reexporte o DAE, e
# depois dele fix_volvo_alavanca_dae.py (chamado aqui no fim). Grava build/pecas_soltas.json (lido por
# pecas_soltas_jbeam.py).
import bpy, bmesh, json, os, sys, shutil
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent                       # .../Mi5 MBB O500U Blend
MODROOT = next(p for p in ROOT.parents if (p / 'vehicles' / 'mi5_o500u').is_dir())   # .../mi_v2
ACTIVE = MODROOT / 'vehicles/mi5_o500u'
MIRROR = ROOT / 'mod/vehicles/mi5_o500u'
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = Path(args[args.index('--out') + 1]) if '--out' in args else None
DRY = Path(args[args.index('--dry') + 1]) if '--dry' in args else None


def islands(obj):
    """Ilhas de faces ligadas (vertices na mesma posicao contam como ligados: as normais separam vertices)."""
    me = obj.data
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    parent = list(range(len(bm.verts)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    pos = {}
    for v in bm.verts:
        k = tuple(round(c, 4) for c in v.co)
        if k in pos: parent[find(v.index)] = find(pos[k])
        else: pos[k] = v.index
    for f in bm.faces:
        r = find(f.verts[0].index)
        for v in f.verts[1:]: parent[find(v.index)] = find(r)
    isl = defaultdict(lambda: {'faces': [], 'mn': [9e9] * 3, 'mx': [-9e9] * 3, 'mats': defaultdict(int)})
    for f in bm.faces:
        d = isl[find(f.verts[0].index)]
        d['faces'].append(f.index)
        for v in f.verts:
            for i in range(3):
                d['mn'][i] = min(d['mn'][i], v.co[i]); d['mx'][i] = max(d['mx'][i], v.co[i])
        m = me.materials[f.material_index] if f.material_index < len(me.materials) else None
        d['mats'][m.name if m else '-'] += 1
    bm.free()
    return list(isl.values())


def inside(i, mn, mx, tol=0.01):
    return all(i['mn'][k] >= mn[k] - tol and i['mx'][k] <= mx[k] + tol for k in range(3))


def split_off(src, faces, name):
    """Copia as faces para um objeto novo e as apaga do original."""
    faces = set(faces)
    new = src.copy(); new.data = src.data.copy(); new.name = name; new.data.name = name
    bpy.context.scene.collection.objects.link(new)
    for obj, keep in ((new, True), (src, False)):
        bm = bmesh.new(); bm.from_mesh(obj.data); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if (f.index in faces) != keep], context='FACES')
        bm.to_mesh(obj.data); bm.free(); obj.data.update()
    return new


body = bpy.data.objects['mi5_body']; glass = bpy.data.objects['mi5_glass']
assert body.matrix_world.is_identity and glass.matrix_world.is_identity
I = islands(body)
MAT = [body.data.materials[p.material_index].name for p in body.data.polygons]
used = set()                                   # faces ja atribuidas a uma peca
plan = {}


def free(i): return not any(f in used for f in i['faces'])


def take(name, sel, expect):
    got = [i for i in I if free(i) and sel(i)]
    n = sum(len(i['faces']) for i in got)
    print('%-18s %3d ilhas %6d faces' % (name, len(got), n))
    assert expect[0] <= n <= expect[1], (name, n, expect)
    plan[name] = [f for i in got for f in i['faces']]
    used.update(plan[name])


def topo_islands(obj):
    """Ilhas pela topologia, SEM soldar vertices na mesma posicao: as tampas sao pecas proprias da malha, so
    encostadas na casca (a solda as junta ao resto)."""
    bm = bmesh.new(); bm.from_mesh(obj.data); bm.faces.ensure_lookup_table()
    seen = set(); out = []
    for f in bm.faces:
        if f.index in seen: continue
        st = [f]; seen.add(f.index); fs = []; mn = [9e9] * 3; mx = [-9e9] * 3
        while st:
            g = st.pop(); fs.append(g.index)
            for v in g.verts:
                for k in range(3): mn[k] = min(mn[k], v.co[k]); mx[k] = max(mx[k], v.co[k])
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); st.append(h)
        out.append({'faces': fs, 'mn': mn, 'mx': mx})
    bm.free()
    return out


T = topo_islands(body)


def take_topo(name, mn, mx, expect):
    got = [i for i in T if inside(i, mn, mx) and not any(f in used for f in i['faces'])]
    n = sum(len(i['faces']) for i in got)
    print('%-18s %3d ilhas(topo) %5d faces' % (name, len(got), n))
    assert expect[0] <= n <= expect[1], (name, n, expect)
    plan[name] = [f for i in got for f in i['faces']]
    used.update(plan[name])


def c(i, k): return (i['mn'][k] + i['mx'][k]) / 2

# Retrovisores: todo o mi5_mat_059 fica nos dois espelhos externos (conferido 2026-11-08).
take('mi5_retrovisor_L', lambda i: 'mi5_mat_059' in i['mats'] and c(i, 0) > 0, (3000, 4000))
take('mi5_retrovisor_R', lambda i: 'mi5_mat_059' in i['mats'] and c(i, 0) < 0, (3000, 4000))
# Farois: caixa de cada lado (carcaca 1027, moldura 247, DRL 52+106).
for s, sg in (('L', 1), ('R', -1)):
    lo, hi = sorted((sg * 0.82, sg * 1.19))
    take('mi5_farol_' + s, lambda i, lo=lo, hi=hi: inside(i, (lo, -6.22, 0.83), (hi, -5.99, 1.29), 0.005), (1300, 1600))
# Para-choque dianteiro: a ilha grande de mi5_mat_021 embaixo + o que esta preso nela abaixo de z 0.75 (placa,
# batentes). A estrela e o painel central ficam na carroceria.
big = [i for i in I if i['mats'].get('mi5_mat_021', 0) > 1500 and i['mx'][1] < -5.8 and i['mx'][2] < 1.1]
assert len(big) == 1, len(big)
B = big[0]
take('mi5_parachoque_F', lambda i: i is B or (inside(i, B['mn'], (B['mx'][0], B['mx'][1], 0.75)) and i['mn'][1] < -6.2),
     (2500, 4500))
# Painel da estrela entre os farois (tampa de acesso dianteira, nos kc* do accessdoor_F): ilha mi5_mat_021 de 618
# faces + estrela e friso dentro dela.
take('mi5_capo_F', lambda i: inside(i, (-0.9, -6.34, 0.66), (0.9, -6.1, 1.16)), (600, 2500))
# Lanternas traseiras: lentes nos cantos (mi5_mat_014 freio/posicao, 057 re, 037/038 setas). Antes do para-choque
# traseiro, que pegava as setas.
LUZ = {'mi5_mat_014', 'mi5_mat_016', 'mi5_mat_026', 'mi5_mat_028', 'mi5_mat_029', 'mi5_mat_037', 'mi5_mat_038',
       'mi5_mat_057'}
for s, sg in (('L', 1), ('R', -1)):
    take('mi5_lanterna_' + s, lambda i, sg=sg: set(i['mats']) <= LUZ and c(i, 1) > 6.4 and sg * c(i, 0) > 0.75
         and 1.0 < c(i, 2) < 2.0, (300, 1500))
big = [i for i in I if i['mats'].get('mi5_mat_021', 0) > 1500 and i['mn'][1] > 6.4 and i['mn'][2] < 0.7]
assert len(big) == 1, len(big)
B = big[0]
# A placa e as luzes dela (z > 1.0 no meio) ficam na tampa do motor, fora do para-choque.
take('mi5_parachoque_R', lambda i: i is B or (inside(i, B['mn'], B['mx']) and i['mx'][1] > 6.5
                                              and not (i['mn'][2] > 1.0 and abs(c(i, 0)) < 0.5)), (1500, 3500))


# Tampas: pecas proprias da malha (ilhas pela topologia) dentro da caixa de cada uma, medidas no 3D em 2026-11-10.
#   tampa_motor  tampa traseira do motor (octogono com a grade e o filete do 3o freio)  -> enginedoor
#   tampa_RL/RR  grades dos lados do motor                                               -> accessdoor_RL/RR
#   tampa_FL     bagageiro dianteiro esquerdo (com a seta lateral e o puxador)           -> accessdoor_FL
TAMPAS = {'mi5_tampa_motor': ((-0.9, 6.45, 1.2), (0.9, 6.8, 2.29), (2500, 4000)),
          'mi5_tampa_RL': ((1.18, 5.34, 0.70), (1.3, 6.17, 1.46), (2000, 3000)),
          'mi5_tampa_RR': ((-1.3, 5.33, 0.55), (-1.18, 6.13, 1.42), (2000, 3000)),
          'mi5_tampa_FL': ((1.18, -5.72, 0.49), (1.3, -4.30, 0.95), (250, 400))}
for n, (mn, mx, ex) in TAMPAS.items():
    take_topo(n, mn, mx, ex)
# Farois e lanternas: um mesh por material, para cada lente trocar pelo material quebrado no deformGroup do vidro
# do farol/lanterna (o JBeam so troca um material por linha de flexbody).
for base in ('mi5_farol_L', 'mi5_farol_R', 'mi5_lanterna_L', 'mi5_lanterna_R'):
    faces = plan.pop(base)
    for m in sorted({MAT[f] for f in faces}):
        plan['%s_%s' % (base, m.replace('mi5_mat_', 'm'))] = [f for f in faces if MAT[f] == m]

def split_many(src, groups):
    """groups: {nome: [indices de face no src atual]}. Cada corte renumera as faces do src, entao as faces sao
    marcadas num atributo antes e relidas a cada corte."""
    attr = src.data.attributes.new('peca', 'INT', 'FACE')
    order = list(groups)
    for k, n in enumerate(order, 1):
        for f in groups[n]: attr.data[f].value = k
    out = {}
    for k, n in enumerate(order, 1):
        vals = [0] * len(src.data.polygons)
        src.data.attributes['peca'].data.foreach_get('value', vals)
        out[n] = split_off(src, [i for i, v in enumerate(vals) if v == k], n)
    for o in [src] + list(out.values()):
        if 'peca' in o.data.attributes: o.data.attributes.remove(o.data.attributes['peca'])
    return out


pieces = split_many(body, plan)

# Vidros: cada face vai para o deformGroup da janela onde esta (faixas em y dos grupos do JBeam).
SIDE = {'L': [(1, -6.13, -4.16), (2, -4.37, -2.68), (3, -2.99, -1.07), (4, -1.26, 0.70), (5, 0.40, 1.90),
              (6, 1.46, 3.13), (7, 3.00, 6.30)],
        'R': [(1, -6.13, -4.46), (2, -4.46, -2.68), (3, -2.99, -1.26), (4, -1.26, 0.40), (5, 0.40, 1.46),
              (6, 1.46, 3.13), (7, 3.00, 6.30)]}


def glass_group(cx, cy, cz):
    if cy < -5.85:
        if cz > 2.84: return 'sign_F_break'
        return 'windshield_L_break' if cx >= 0 else 'windshield_R_break'
    if cy > 6.5: return 'sign_R_break'
    if abs(cx) < 1.17: return None                 # divisorias internas, adesivo do painel
    s = 'L' if cx > 0 else 'R'
    best = min(SIDE[s], key=lambda r: 0 if r[1] <= cy <= r[2] else min(abs(cy - r[1]), abs(cy - r[2])))
    return 'wallglass_%d_%s_break' % (best[0], s)


me = glass.data
buckets = defaultdict(list)
for p in me.polygons:
    g = glass_group(*p.center)
    if g:
        m = me.materials[p.material_index].name
        buckets[(g, m)].append(p.index)
vidros = {}
for (g, m), faces in sorted(buckets.items()):
    vidros['mi5_vidro_%s_%s' % (g.replace('_break', ''), m.replace('mi5_mat_', 'm'))] = (g, m, faces)
names = sorted(vidros)
for n, obj in split_many(glass, {n: vidros[n][2] for n in names}).items():
    pieces[n] = obj
    print('%-40s %4d faces  %s' % (n, len(obj.data.polygons), vidros[n][0]))

info = {'gerado': '2026-11-10 tools/colisao/pecas_soltas_dae.py',
        'pecas': {n: len(o.data.polygons) for n, o in pieces.items() if not n.startswith('mi5_vidro_')},
        'materiais': {n: sorted({o.data.materials[p.material_index].name for p in o.data.polygons})
                      for n, o in pieces.items() if not n.startswith('mi5_vidro_')},
        'vidros': {n: {'deformGroup': vidros[n][0], 'material': vidros[n][1], 'faces': len(pieces[n].data.polygons)}
                   for n in names},
        'restam': {'mi5_body': len(body.data.polygons), 'mi5_glass': len(glass.data.polygons)}}
print(json.dumps(info['pecas']), info['restam'])

if DRY:
    DRY.mkdir(parents=True, exist_ok=True)
    (DRY / 'pecas_soltas.json').write_text(json.dumps(info, indent=2), encoding='utf8')
    from mathutils import Vector
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.color_type = 'OBJECT'; sc.render.resolution_x = 1600; sc.render.resolution_y = 1000
    for o in bpy.data.objects:
        if o.type == 'MESH': o.color = (0.6, 0.6, 0.6, 1)
    cols = [(1, 0, 0, 1), (0, 0.8, 0, 1), (0, 0.3, 1, 1), (1, 0.8, 0, 1), (1, 0, 1, 1), (0, 1, 1, 1)]
    for k, o in enumerate(pieces.values()): o.color = cols[k % len(cols)]
    for nm, loc, tgt, sc_ in [('frente', (-8, -16, 3), (0, -5.5, 1.4), 4.5), ('tras', (8, 16, 3), (0, 6, 1.4), 4.5),
                              ('ladoL', (20, 0, 1.8), (0, 0, 1.8), 14), ('ladoR', (-20, 0, 1.8), (0, 0, 1.8), 14),
                              ('tras_perto', (0, 20, 1.6), (0, 6, 1.6), 2.8), ('frente_perto', (0, -20, 1.0), (0, -6, 1.0), 2.8),
                              ('ladoL_tras', (20, 5.5, 1.0), (0, 5.5, 1.0), 2.4), ('ladoR_tras', (-20, 5.5, 1.0), (0, 5.5, 1.0), 2.4),
                              ('ladoL_frente', (20, -5.0, 1.0), (0, -5.0, 1.0), 2.4)]:
        bpy.ops.object.camera_add(location=loc); cam = bpy.context.object
        cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        cam.data.type = 'ORTHO'; cam.data.ortho_scale = sc_; sc.camera = cam
        sc.render.filepath = str(DRY / (nm + '.png')); bpy.ops.render.render(write_still=True)
    raise SystemExit(0)

bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects:
    if o.type == 'MESH': o.select_set(True)
dst = OUT or ACTIVE
dst.mkdir(parents=True, exist_ok=True)
dae = dst / 'mi5_o500u.dae'
bpy.ops.wm.collada_export(filepath=str(dae), selected=True, apply_modifiers=True, triangulate=True,
                          use_texture_copies=False, include_children=False, include_armatures=False)
(ROOT / 'build/pecas_soltas.json' if OUT is None else dst / 'pecas_soltas.json').write_text(
    json.dumps(info, indent=2), encoding='utf8')
# Faces da configuracao Volvo (material proprio) e copia para mod/.
sys.path.insert(0, str(HERE.parent))
import fix_volvo_alavanca_dae as fva
fva.OUTS = [str(dae), str((OUT / 'mod_copy.dae') if OUT else MIRROR / 'mi5_o500u.dae')]
fva.main()
print('EXPORTED', dae)
