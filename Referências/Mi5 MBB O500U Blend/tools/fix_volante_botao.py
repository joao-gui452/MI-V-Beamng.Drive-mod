# One-off fix applied to build/MilleniumV_BeamNG.blend on 2026-10-24, then re-exported:
#   blender -b build/MilleniumV_BeamNG.blend --python tools/fix_volante_botao.py [-- --out <dir>]
# The knob of the steering wheel's left button pod (448 faces, mi5_mat_019) was exported inside mi5_body instead of
# mi5_volante, so it stayed still in front of the dashboard while the wheel turned. It is the exact mirror of the right
# pod's knob, which is part of the wheel. This moves it into mi5_volante (wheel local frame) and maps it, mirrored,
# onto the right knob's paint in volante_mi5.color.png with fix_volante_uv.py's projection, so neither that texture nor
# volante_mi5_volvo.color.png changes. The articulated bus (mi5_o500ua.dae) carried a copy of the knob in
# mi5a_carroceria_F; that triangle block is cut out of the DAE text (gen_art_3d.py reads the fixed mi5_body next time).
# --out writes both DAEs and the manifest to <dir> only (no .blend save), for testing before touching the mod.
import bpy, bmesh, json, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ACTIVE = next(p for p in ROOT.parents if (p / 'vehicles/mi5_o500u').is_dir()) / 'vehicles/mi5_o500u'  # mi_v2 (projeto em Referencias/ desde 2026-11-08)
MOD = ROOT / 'mod/vehicles/mi5_o500u'
KNOB_FACES = 448
TEX, S = 2048, 4800.0                   # fix_volante_uv.py: px per metre, screen right = local -X
FLAT, FLAT_PX, BUTTON = 0.35, (40, 40), 3   # fix_volante_uv.py: edge-on faces use the BUTTON swatch

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
out = Path(args[args.index('--out') + 1]) if '--out' in args else None

wheel = bpy.data.objects['mi5_volante']; body = bpy.data.objects['mi5_body']
bb = bmesh.new(); bb.from_mesh(body.data)
slots = [i for i, m in enumerate(body.data.materials) if m and m.name == 'mi5_mat_019']
knob = [f for f in bb.faces if f.material_index in slots]
# On a build blend this script already fixed (pos_export.py run twice), the knob is already in mi5_volante.
assert len(knob) in (0, KNOB_FACES), len(knob)
if not knob:
    print('KNOB already in mi5_volante, nothing to move')
else:
    to_wheel = wheel.matrix_world.inverted() @ body.matrix_world
    bw = bmesh.new(); bw.from_mesh(wheel.data)
    uv = bw.loops.layers.uv['UVMap']
    vmap, made = {}, []
    for f in knob:
        vs = []
        for v in f.verts:
            if v.index not in vmap: vmap[v.index] = bw.verts.new(to_wheel @ v.co)
            vs.append(vmap[v.index])
        g = bw.faces.new(vs); g.smooth = True; g.material_index = 0; made.append(g)
    bw.normal_update()
    for g in made:
        for l in g.loops:
            if abs(g.normal.z) < FLAT: col, row = FLAT_PX[0] + 32 * BUTTON, FLAT_PX[1]
            else: col, row = TEX / 2 + S * l.vert.co.x, TEX / 2 + S * l.vert.co.y  # to_px(-x, y)
            l[uv].uv = (col / TEX, 1 - row / TEX)
    bw.to_mesh(wheel.data); bw.free(); wheel.data.update()
    bmesh.ops.delete(bb, geom=knob, context='FACES')
    bb.to_mesh(body.data); bb.free(); body.data.update()
    print('KNOB moved', KNOB_FACES, 'faces,', len(vmap), 'verts')

def update_manifest(dst):
    # build/model_manifest.json lists the DAE meshes for validate_mod.py; same json.dumps layout as fix_recursos_cabine.py
    src = ROOT / 'build/model_manifest.json'
    raw = src.read_bytes().decode('utf-8')
    man = json.loads(raw)
    for entry in man['meshes']:
        if entry['name'] in ('mi5_body', 'mi5_volante'):
            me = bpy.data.objects[entry['name']].data
            entry['vertices'] = len(me.vertices)
            entry['triangles'] = sum(len(p.vertices) - 2 for p in me.polygons)
    text = json.dumps(man, indent=2)
    dst.write_bytes((text.replace('\n', '\r\n') if '\r\n' in raw else text).encode('utf-8'))

def cut_articulado(src, dst):
    s = src.read_bytes().decode('utf-8')
    g0 = s.index('<geometry id="mi5a_carroceria_F-mesh"'); g1 = s.index('</geometry>', g0)
    blocks = list(re.finditer(r'\n[ \t]*<triangles material="mi5_mat_019-material" count="(\d+)">.*?</triangles>',
                              s[g0:g1], re.S))
    assert len(blocks) <= 1 and all(int(b.group(1)) == KNOB_FACES for b in blocks), [b.group(1) for b in blocks]
    if not blocks:  # already cut (second run)
        if dst != src: dst.write_bytes(s.encode('utf-8'))
        print('ARTICULADO knob block already cut'); return
    a, b = g0 + blocks[0].start(), g0 + blocks[0].end()
    dst.write_bytes((s[:a] + s[b:]).encode('utf-8'))
    print('ARTICULADO knob block cut from', dst)

bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects:
    if o.type == 'MESH': o.select_set(True)
if out: out.mkdir(parents=True, exist_ok=True)
dae = (out or ACTIVE) / 'mi5_o500u.dae'
bpy.ops.wm.collada_export(filepath=str(dae), selected=True, apply_modifiers=True, triangulate=True,
                          use_texture_copies=False, include_children=False, include_armatures=False)
update_manifest((out / 'model_manifest.json') if out else ROOT / 'build/model_manifest.json')
cut_articulado(ACTIVE / 'mi5_o500ua.dae', (out or ACTIVE) / 'mi5_o500ua.dae')
if out is None:
    shutil.copy2(dae, MOD / 'mi5_o500u.dae')
    shutil.copy2(ACTIVE / 'mi5_o500ua.dae', MOD / 'mi5_o500ua.dae')
    bpy.ops.wm.save_mainfile()
print('EXPORTED', dae)
