# Cabin features for the Capsule-style systems (2026-10-13), applied to build/MilleniumV_BeamNG.blend:
#   blender -b build/MilleniumV_BeamNG.blend --python tools/fix_recursos_cabine.py [-- --out <dir>]
# Everything comes from objects that already exist in the OMSI model (Mi5O500UAtt_UVcorrigido.blend); the body
# topology is not touched, only face material indices, so the custom normals of mi5_body stay as they are.
# 1. Moving parts become props: the pantograph wipers (LP_D_* / LP_E_*: two arms each, rotating about their own hub,
#    plus the blade, which translates along the arc without turning) and the driver fan blade (Vent_Helice).
#    The original faces in mi5_body get the invisible material mi5_invisivel (same recipe as the Volvo sign skin).
#    Arms/fan are baked so their spin axis is local +Y; JBeam baseRotationGlobal {x, 0, z} turns local +Y into
#    (sin z, cos z cos x, -cos z sin x) (measured for the mirrors, see the mirror notes in LEIA-ME).
# 2. Screens driven by HTML textures: front/rear LED destination signs (in front of Matrix_F / Matrix_T, so they
#    also cover the fixed text meshes), the Mobitec ICU402 LCD (Ibis_TelaBoot outline), the Valeo A/C display
#    (Indic_Texto_Tela_AC), the on-board monitor (glass of NX6000) and the multiplex keypad LCD (Multiplex_Tela).
#    UVs are planar with u to the viewer's right and v up.
# 3. Lights split off the shared materials so each one can glow on its own electric: the three saloon light circuits,
#    the PARADA SOLICITADA strips (new UVs on textures/parada_solicitada.color.png), the lamps over the doors, the driver
#    lamp and the six multiplex LEDs.
# Prints RECURSOS {json}: pivots, rotations and wiper data to paste into mi5_o500u_recursos.jbeam, plus trigger
# positions of the dashboard buttons. Writes the DAE to vehicles/ and mod/, refreshes build/model_manifest.json and
# saves the .blend. Safe to run again: it rebuilds its own objects and re-assigns the same faces.
# --out writes the DAE, the manifest and the report to <dir> only (no .blend save).
import bpy, bmesh, json, math, shutil, sys
from pathlib import Path
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
ACTIVE = next(p for p in ROOT.parents if (p / 'vehicles/mi5_o500u').is_dir()) / 'vehicles/mi5_o500u'  # mi_v2 (projeto em Referencias/ desde 2026-11-08)
MOD = ROOT / 'mod/vehicles/mi5_o500u'
SRC = ROOT / 'Mi5O500UAtt_UVcorrigido.blend'
R = Matrix.Diagonal((-1, -1, 1, 1))   # OMSI/Blender -> BeamNG (+X left, -Y forward), as in export_model.py
EYE = Vector((0.67, -4.88, 2.17))     # JBeam "dash" camera
TOL = 2e-4

WIPERS = {  # prop mesh: (source object, side +1 = left/+X, role)
    'mi5_limpador_e_braco1': ('LP_D_Braco_01', 1, 'arm1'), 'mi5_limpador_e_braco2': ('LP_D_Braco_02', 1, 'arm2'),
    'mi5_limpador_e_palheta': ('LP_D_Palheta', 1, 'blade'),
    'mi5_limpador_d_braco1': ('LP_E_Braco_01', -1, 'arm1'), 'mi5_limpador_d_braco2': ('LP_E_Braco_02', -1, 'arm2'),
    'mi5_limpador_d_palheta': ('LP_E_Palheta', -1, 'blade'),
}
FAN = ('mi5_ventilador_helice', 'Vent_Helice')
# (source object, source material or None) -> new body material
SPLITS = [
    ('Luz_Salao', 'Luz_Salao_3', 'mi5_luz_salao1'),   # front section (y -5.3 .. -2.8)
    ('Luz_Salao', 'Luz_Salao_1', 'mi5_luz_salao2'),   # middle section
    ('Luz_Salao', 'Luz_Salao_2', 'mi5_luz_salao3'),   # rear section
    ('LuzesPortas', 'PFD', 'mi5_luz_porta'), ('LuzesPortas', 'PTD', 'mi5_luz_porta'),
    ('LuzesPortas', 'PFE', 'mi5_luz_porta'), ('LuzesPortas', 'PTE', 'mi5_luz_porta'),
    ('LuzesPortas', 'MTO', 'mi5_luz_motorista'),
    ('LuzParada', None, 'mi5_led_parada'), ('LuzAlerta', None, 'mi5_led_alerta'),
    ('LuzLetreiro', None, 'mi5_led_letreiro'), ('LuzDesemb', None, 'mi5_led_desemb'),
    ('LuzExaustores', None, 'mi5_led_exaustores'), ('LuzCadeirante', None, 'mi5_led_cadeirante'),
]
BUTTONS = ['AC_bt_vent', 'AC_Valeo_bt_Gelar', 'Painel_AC_Valeo_Recirc', 'Painel_AC_Valeo_TempDn',
           'Painel_AC_Valeo_TempUp', 'bt_LuzSalao1', 'bt_LuzSalao2', 'bt_LuzSalao3', 'bt_LuzMot', 'bt_LimpadorLD',
           'bt_PSolicReset', 'bt_Letreiro', 'bt_VentiladorMot', 'Bt_Alerta', 'Bt_Susp_UP', 'Bt_Susp_DW',
           'bt_Exaustores', 'ICU402_ok', 'ICU402_up', 'ICU402_down', 'ICU402_left', 'ICU402_right', 'ICU402_cancel',
           'bt_Porta_P2D.001', 'bt_Porta_P2D.003', 'Bt_Porta_Troca', 'Ventilador', 'Parasol_Anim']
SCREENS = ['Matrix_F', 'Matrix_T', 'Ibis_TelaBoot', 'Indic_Texto_Tela_AC', 'NX6000', 'Multiplex_Tela']
WANT = sorted({w[0] for w in WIPERS.values()} | {FAN[1], 'Luz_Salao', 'bt_ParadaSolicitada'} |
              {s[0] for s in SPLITS} | set(BUTTONS) | set(SCREENS))
NEW_OBJECTS = list(WIPERS) + [FAN[0], 'mi5_led_frente', 'mi5_led_tras', 'mi5_icu_tela', 'mi5_ac_tela', 'mi5_monitor_tela',
               'mi5_multiplex_tela']

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
out = Path(args[1]) if args[:1] == ['--out'] else None

# ---------------------------------------------------------------- source geometry (BeamNG coordinates)
with bpy.data.libraries.load(str(SRC), link=False) as (src, dst):
    missing = [w for w in WANT if w not in src.objects]
    assert not missing, missing
    dst.objects = list(WANT)
source = {}
for name, o in zip(WANT, dst.objects):
    assert o.parent is None and not o.constraints, name
    M = R @ o.matrix_basis  # unlinked appended objects are never evaluated: matrix_world stays identity
    me = o.data
    verts = np.array([tuple(M @ v.co) for v in me.vertices])
    polys = []
    for p in me.polygons:
        mat = me.materials[p.material_index] if p.material_index < len(me.materials) else None
        polys.append((M @ p.center, len(p.vertices), mat.name if mat else None, list(p.vertices)))
    source[name] = {'verts': verts, 'polys': polys}
for o in list(dst.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me and me.users == 0: bpy.data.meshes.remove(me)

# ---------------------------------------------------------------- body face lookup
body = bpy.data.objects['mi5_body']; bme = body.data
assert body.matrix_world == Matrix.Identity(4)
npoly = len(bme.polygons)
cent = np.empty(npoly * 3, np.float32); bme.polygons.foreach_get('center', cent); cent = cent.reshape(-1, 3)
ltot = np.empty(npoly, np.int32); bme.polygons.foreach_get('loop_total', ltot)
mati = np.empty(npoly, np.int32); bme.polygons.foreach_get('material_index', mati)
kd = KDTree(npoly)
for i, c in enumerate(cent): kd.insert(c, i)
kd.balance()

def vert(bm, cache, key, co):
    v = cache.get(key)
    if v is None: v = cache[key] = bm.verts.new(co)
    return v

def body_faces(objname, matname=None, pick=None):
    found = []
    for c, nv, mn, _ in source[objname]['polys']:
        if matname is not None and mn != matname: continue
        if pick is not None and not pick(c): continue
        hits = [h[1] for h in kd.find_range(c, TOL) if ltot[h[1]] == nv]
        assert hits, (objname, matname, tuple(c))
        found.extend(hits)
    return sorted(set(found))

def material(name, like=None):
    m = bpy.data.materials.get(name)
    if m is None:
        m = like.copy() if like else bpy.data.materials.new(name)
        m.name = name
    return m

def slot(mat):
    for i, m in enumerate(bme.materials):
        if m == mat: return i
    bme.materials.append(mat); return len(bme.materials) - 1

report = {'materials': {}, 'wipers': {}, 'buttons': {}, 'stop_buttons': [], 'screens': {}}
first_run = bpy.data.materials.get('mi5_invisivel') is None
invisible = material('mi5_invisivel')

# ---------------------------------------------------------------- 1. lights: re-assign faces to new materials
for objname, matname, newname in SPLITS:
    faces = body_faces(objname, matname)
    old = {bme.materials[int(i)].name for i in mati[faces]} - {newname}
    like = bpy.data.materials.get(sorted(old)[0]) if old else None
    mati[faces] = slot(material(newname, like))
    report['materials'].setdefault(newname, {'from': sorted(old), 'faces': 0})['faces'] += len(faces)

# PARADA SOLICITADA strips: per connected panel, a planar UV on the text texture. Faces facing the viewer get the
# text (top band: one line for the long side strips, bottom band: two lines for the square front panel), the rest
# a black texel. The tiny dash indicator goes with the multiplex LED.
parada = material('mi5_parada_solicitada', bpy.data.materials.get('mi5_mat_036'))
bm = bmesh.new()
src_parada = [(c, nv, mn, vi) for c, nv, mn, vi in source['Luz_Salao']['polys'] if mn == 'Parada.001']
verts = source['Luz_Salao']['verts']
vmap = {}
for c, nv, mn, vi in src_parada:
    bm.faces.new([vert(bm, vmap, i, verts[i]) for i in vi])
bm.normal_update()
seen, comps = set(), []
for f in bm.faces:
    if f in seen: continue
    st, comp = [f], []
    while st:
        g = st.pop()
        if g in seen: continue
        seen.add(g); comp.append(g); st.extend(h for e in g.edges for h in e.link_faces if h not in seen)
    comps.append(comp)
uv_of_face = {}   # body face -> list of (u, v) per loop, same vertex order as the body polygon
uvlayer = bme.uv_layers['UVMap']
for comp in comps:
    area = sum(g.calc_area() for g in comp)
    c = sum((g.calc_center_median() * g.calc_area() for g in comp), Vector()) / area
    n = sum((g.normal * g.calc_area() for g in comp), Vector()).normalized()
    if c.z < 1.8:  # dash indicator next to the multiplex
        faces = body_faces('Luz_Salao', 'Parada.001', lambda p, c=c: (p - c).length < 0.05)
        mati[faces] = slot(material('mi5_led_parada'))
        continue
    viewer = Vector((0, c.y + 1.5, 1.7)) if c.y < -5.6 else Vector((0, c.y, 1.7))  # front panel faces the saloon
    if n.dot(viewer - c) < 0: n = -n
    up = (Vector((0, 0, 1)) - n * n.z).normalized()
    right = up.cross(n)
    pts = [v.co for g in comp for v in g.verts]
    us = [(p - c).dot(right) for p in pts]; vs = [(p - c).dot(up) for p in pts]
    u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
    band = (0.75, 1.0) if (u1 - u0) / max(v1 - v0, 1e-6) > 4 else (0.0, 0.75)
    for g in comp:
        bf = body_faces('Luz_Salao', 'Parada.001', lambda p, gc=g.calc_center_median(): (p - gc).length < 1e-4)
        front = g.normal.dot(n) > 0.6
        for fi in bf:
            loops = []
            for li in bme.polygons[fi].loop_indices:
                p = Vector(bme.vertices[bme.loops[li].vertex_index].co)
                if front:
                    u = ((p - c).dot(right) - u0) / (u1 - u0)
                    v = band[0] + ((p - c).dot(up) - v0) / (v1 - v0) * (band[1] - band[0])
                    loops.append((0.02 + 0.96 * u, v))
                else:
                    loops.append((0.002, 0.74))
            uv_of_face[fi] = loops
            mati[fi] = slot(parada)
bm.free()
report['materials']['mi5_parada_solicitada'] = {'from': ['mi5_mat_036'], 'faces': len(uv_of_face), 'panels': len(comps)}
for fi, loops in uv_of_face.items():
    for li, uv in zip(bme.polygons[fi].loop_indices, loops): uvlayer.data[li].uv = uv

# ---------------------------------------------------------------- 2. moving parts -> separate prop meshes
corner_n = np.empty(len(bme.loops) * 3, np.float32); bme.corner_normals.foreach_get('vector', corner_n)
corner_n = corner_n.reshape(-1, 3)
coords = np.empty(len(bme.vertices) * 3, np.float32); bme.vertices.foreach_get('co', coords); coords = coords.reshape(-1, 3)

def extract(name, faces, matrix):
    """New mesh from body faces (positions, UVs, materials, loop normals), transformed by matrix."""
    old = bpy.data.objects.get(name)
    if old is not None:
        me_old = old.data; bpy.data.objects.remove(old, do_unlink=True); bpy.data.meshes.remove(me_old)
    used = sorted({int(mati[f]) for f in faces})
    if used == [slot(invisible)]:  # second run: the faces already carry the invisible material
        used = [int(i) for i in report['_orig_mat'][name]]
    me = bpy.data.meshes.new(name); bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
    vmap, normals = {}, []
    rot = matrix.to_3x3()
    for f in faces:
        p = bme.polygons[f]
        vs = [vert(bm, vmap, v, matrix @ Vector(coords[v])) for v in p.vertices]
        try: nf = bm.faces.new(vs)
        except ValueError: continue  # coincident duplicate face
        mi = int(mati[f]); nf.material_index = used.index(report['_orig'][f] if mi == slot(invisible) else mi)
        nf.smooth = True
        for l, li in zip(nf.loops, p.loop_indices):
            l[uvl].uv = uvlayer.data[li].uv
            normals.append(tuple((rot @ Vector(corner_n[li])).normalized()))
    bm.to_mesh(me); bm.free()
    for i in used: me.materials.append(bme.materials[i])
    me.normals_split_custom_set(normals)
    o = bpy.data.objects.new(name, me); body.users_collection[0].objects.link(o)
    return o

report['_orig'] = {}; report['_orig_mat'] = {}
prev = ROOT / 'build/recursos_cabine_faces.json'   # original materials of the hidden faces, for re-runs
if not first_run and prev.exists():
    saved = json.loads(prev.read_text())
    report['_orig'] = {int(k): v for k, v in saved['faces'].items()}
    report['_orig_mat'] = saved['mats']

def hub(pts, axis, top):
    """Centroid of the vertices within 3 cm of one end of a link along axis."""
    proj = pts @ np.array(axis)
    sel = pts[proj <= proj.min() + 0.03] if top else pts[proj >= proj.max() - 0.03]
    return Vector(sel.mean(0))

def rot_y_to(axis):
    """baseRotationGlobal (x, z) that turns local +Y into axis, and the matching 3x3 (local -> vehicle)."""
    zr = math.asin(max(-1, min(1, axis.x))); xr = math.atan2(-axis.z, axis.y)
    Mx = Matrix.Rotation(-xr, 3, 'X'); Mz = Matrix.Rotation(-zr, 3, 'Z')
    m = Mx @ Mz
    assert (m @ Vector((0, 1, 0)) - axis).length < 1e-6
    return {'x': round(math.degrees(xr), 4), 'y': 0, 'z': round(math.degrees(zr), 4)}, m

# windshield normal per half, pointing into the bus (the arms turn about it)
glass = bpy.data.objects['mi5_glass']; gn = {1: Vector(), -1: Vector()}
for p in glass.data.polygons:
    c = glass.matrix_world @ p.center
    if c.y < -5.95 and 1.8 < c.z < 2.9 and abs(c.x) < 1.0:
        nn = (glass.matrix_world.to_3x3() @ p.normal).normalized()
        gn[1 if c.x > 0 else -1] += (nn if nn.y > 0 else -nn) * p.area
gn = {k: v.normalized() for k, v in gn.items()}

for side in (1, -1):
    tag = 'e' if side > 0 else 'd'
    arms = {}
    for role in ('arm1', 'arm2'):
        srcname = next(s for s, sd, r in WIPERS.values() if sd == side and r == role)
        pts = source[srcname]['verts']
        c = pts.mean(0); w, V = np.linalg.eigh(np.cov((pts - c).T)); axis = Vector(V[:, 2])
        if axis.z > 0: axis = -axis   # pointing down, from the hub to the blade
        arms[role] = {'pivot': hub(pts, axis, True), 'tip': hub(pts, axis, False)}
    n = gn[side]
    P1, A = arms['arm1']['pivot'], arms['arm1']['tip']
    v = A - P1
    s = 1 if (n.cross(v)).x * side > 0 else -1   # positive angle moves the blade outwards
    base_rot, m = rot_y_to(n)
    data = {'normal': [round(x, 5) for x in n], 'sign': s, 'arm': [round(x, 5) for x in v],
            'length': round(v.length, 4), 'baseRotationGlobal': base_rot}
    for role in ('arm1', 'arm2'):
        name = 'mi5_limpador_%s_braco%s' % (tag, role[-1])
        piv = arms[role]['pivot']
        faces = body_faces(WIPERS[name][0])
        if first_run:
            report['_orig'].update({f: int(mati[f]) for f in faces})
            report['_orig_mat'][name] = sorted({int(mati[f]) for f in faces})
        local = (m.inverted().to_4x4()) @ Matrix.Translation(-piv)
        o = extract(name, faces, local)
        o.matrix_world = Matrix.Translation(piv) @ m.to_4x4()
        mati[faces] = slot(invisible)
        data[role] = {'mesh': name, 'baseTranslationGlobal': [round(x, 5) for x in piv]}
    name = 'mi5_limpador_%s_palheta' % tag
    faces = body_faces(WIPERS[name][0])
    if first_run:
        report['_orig'].update({f: int(mati[f]) for f in faces})
        report['_orig_mat'][name] = sorted({int(mati[f]) for f in faces})
    o = extract(name, faces, Matrix.Translation(-A))
    o.matrix_world = Matrix.Translation(A)
    mati[faces] = slot(invisible)
    data['blade'] = {'mesh': name, 'baseTranslationGlobal': [round(x, 5) for x in A]}
    report['wipers'][tag] = data

# driver fan blade: spins about the normal of its disc, aimed at the driver
fname, fsrc = FAN
pts = source[fsrc]['verts']; c = pts.mean(0)
w, V = np.linalg.eigh(np.cov((pts - c).T)); axis = Vector(V[:, 0])
if axis.dot(EYE - Vector(c)) < 0: axis = -axis
base_rot, m = rot_y_to(axis)
faces = body_faces(fsrc)
if first_run:
    report['_orig'].update({f: int(mati[f]) for f in faces}); report['_orig_mat'][fname] = sorted({int(mati[f]) for f in faces})
o = extract(fname, faces, m.inverted().to_4x4() @ Matrix.Translation(-Vector(c)))
o.matrix_world = Matrix.Translation(Vector(c)) @ m.to_4x4()
mati[faces] = slot(invisible)
report['fan'] = {'mesh': fname, 'baseTranslationGlobal': [round(x, 5) for x in c], 'baseRotationGlobal': base_rot,
                 'axis': [round(x, 4) for x in axis]}
bme.polygons.foreach_set('material_index', mati); bme.update()
if first_run:
    prev.write_text(json.dumps({'faces': report['_orig'], 'mats': report['_orig_mat']}))

# ---------------------------------------------------------------- 3. HTML screens (flat quads)
def quad(name, objname, offset, viewer, mat, matname=None):
    pts = source[objname]['verts']
    if matname:  # only the vertices of the faces with this source material (e.g. the glass of a monitor)
        pts = pts[sorted({v for c_, nv, mn, vi in source[objname]['polys'] if mn == matname for v in vi})]
    c = Vector(pts.mean(0))
    w, V = np.linalg.eigh(np.cov((pts - np.array(c)).T)); n = Vector(V[:, 0]).normalized()
    if n.dot(viewer - c) < 0: n = -n
    up = (Vector((0, 0, 1)) - n * n.z).normalized(); right = up.cross(n)
    us = [(Vector(p) - c).dot(right) for p in pts]; vs = [(Vector(p) - c).dot(up) for p in pts]
    u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
    corners = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    old = bpy.data.objects.get(name)
    if old is not None:
        me_old = old.data; bpy.data.objects.remove(old, do_unlink=True); bpy.data.meshes.remove(me_old)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(c + n * offset + right * u + up * v) for u, v in corners], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name='UVMap')
    for li, (u, v) in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]): uv.data[li].uv = (u, v)
    me.materials.append(material(mat))
    o = bpy.data.objects.new(name, me); body.users_collection[0].objects.link(o)
    report['screens'][name] = {'centre': [round(x, 4) for x in c + n * offset], 'normal': [round(x, 4) for x in n],
                               'size': [round(u1 - u0, 4), round(v1 - v0, 4)]}

quad('mi5_led_frente', 'Matrix_F', 0.0155, Vector((0, -20, 3)), 'mi5_led_frente')    # 2.5 mm in front of the text
quad('mi5_led_tras', 'Matrix_T', 0.0097, Vector((0, 20, 3)), 'mi5_led_tras')
quad('mi5_icu_tela', 'Ibis_TelaBoot', 0.0015, EYE, 'mi5_icu_tela')
quad('mi5_ac_tela', 'Indic_Texto_Tela_AC', 0.0012, EYE, 'mi5_ac_tela')
quad('mi5_monitor_tela', 'NX6000', 0.0015, EYE, 'mi5_monitor_tela', 'NX6000_2.dds')   # on-board monitor (AVL)
quad('mi5_multiplex_tela', 'Multiplex_Tela', 0.0012, EYE, 'mi5_multiplex_tela')     # multiplex keypad LCD

# ---------------------------------------------------------------- trigger positions for clickable buttons
for b in BUTTONS:
    pts = source[b]['verts']
    report['buttons'][b] = {'centre': [round(x, 4) for x in pts.mean(0)],
                            'size': [round(x, 4) for x in pts.max(0) - pts.min(0)]}
bm = bmesh.new(); verts = source['bt_ParadaSolicitada']['verts']; vmap = {}
for c, nv, mn, vi in source['bt_ParadaSolicitada']['polys']:
    try: bm.faces.new([vert(bm, vmap, i, verts[i]) for i in vi])
    except ValueError: pass
seen = set()
for f in bm.faces:
    if f in seen: continue
    st, comp = [f], []
    while st:
        g = st.pop()
        if g in seen: continue
        seen.add(g); comp.append(g); st.extend(h for e in g.edges for h in e.link_faces if h not in seen)
    vs = {v for g in comp for v in g.verts}
    report['stop_buttons'].append([round(x, 4) for x in sum((v.co for v in vs), Vector()) / len(vs)])
bm.free()
# the seven pieces of each button are 1 cm apart: keep one centre per button
merged = []
for p in sorted(report['stop_buttons'], key=lambda p: (p[1], p[0])):
    if not merged or (Vector(p) - Vector(merged[-1][:3])).length > 0.05: merged.append(p + [1])
    else:
        q = merged[-1]; k = q[3]; merged[-1] = [(q[i] * k + p[i]) / (k + 1) for i in range(3)] + [k + 1]
report['stop_buttons'] = [[round(x, 4) for x in q[:3]] for q in merged]

# ---------------------------------------------------------------- export
for k in ('_orig', '_orig_mat'): report.pop(k)
text = json.dumps(report, indent=1)
print('RECURSOS ' + json.dumps(report))
(out or ROOT / 'build').joinpath('recursos_cabine.json').write_text(text)

def update_manifest(dst):
    src = ROOT / 'build/model_manifest.json'
    raw = src.read_bytes().decode('utf-8')
    man = json.loads(raw); meshes = man['meshes']
    for name in NEW_OBJECTS:
        me = bpy.data.objects[name].data
        entry = next((m for m in meshes if m['name'] == name), None)
        if entry is None:
            entry = {'name': name, 'vertices': 0, 'triangles': 0, 'sources': []}; meshes.append(entry)
        entry['vertices'] = len(me.vertices)
        entry['triangles'] = sum(len(p.vertices) - 2 for p in me.polygons)
    text = json.dumps(man, indent=2)
    dst.write_bytes((text.replace('\n', '\r\n') if '\r\n' in raw else text).encode('utf-8'))

bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects:
    if o.type == 'MESH': o.select_set(True)
if out: out.mkdir(parents=True, exist_ok=True)
dae = (out or ACTIVE) / 'mi5_o500u.dae'
bpy.ops.wm.collada_export(filepath=str(dae), selected=True, apply_modifiers=True, triangulate=True,
                          use_texture_copies=False, include_children=False, include_armatures=False)
update_manifest((out / 'model_manifest.json') if out else ROOT / 'build/model_manifest.json')
if out is None:
    shutil.copy2(dae, MOD / 'mi5_o500u.dae')
    bpy.ops.wm.save_mainfile()
print('EXPORTED', dae)
