# One-off fix applied to build/MilleniumV_BeamNG.blend (the exported scene) on 2026-10-11, then re-exported:
#   blender -b build/MilleniumV_BeamNG.blend --python tools/fix_painel_dae.py
# 1. The cluster face (zzzPainel_instrumentos + dial/telltale overlays) shared mi5_mat_010 with ~24k other faces because
#    its OMSI texture is missing; it gets its own material for the texture made by gen_painel_texture.py.
# 2. Needles were baked with a 70 degree tilt that is not the dial plane, so they swung out of the dial. They are
#    re-baked so the prop Z axis is the dial normal (zzzPainel_instrumentos rotation X = 1.085 rad = 62.166 degrees).
import bpy, math, shutil
from pathlib import Path
from mathutils import Matrix

ROOT = Path(__file__).resolve().parent.parent
ACTIVE = next(p for p in ROOT.parents if (p / 'vehicles/mi5_o500u').is_dir()) / 'vehicles/mi5_o500u'  # mi_v2 (projeto em Referencias/ desde 2026-11-08)
MOD = ROOT / 'mod/vehicles/mi5_o500u'
TILT = -62.166  # Blender object X rotation; the JBeam baseRotationGlobal.x is its negation
NEEDLES = ['mi5_pn_ponteiroar', 'mi5_pn_ponteirogas', 'mi5_pn_ponteirorpm', 'mi5_pn_ponteirovel']

body = bpy.data.objects['mi5_body']; me = body.data
old = me.materials.find('mi5_mat_010')
mat = bpy.data.materials.get('mi5_painel_instr') or bpy.data.materials.new('mi5_painel_instr')
mat.use_nodes = True
bsdf = mat.node_tree.nodes.get('Principled BSDF'); bsdf.inputs['Roughness'].default_value = 0.5
node = mat.node_tree.nodes.new('ShaderNodeTexImage')
node.image = bpy.data.images.load(str(ACTIVE / 'textures/Painel_Instrumentos.color.png'), check_existing=True)
mat.node_tree.links.new(node.outputs['Color'], bsdf.inputs['Base Color'])
if me.materials.find(mat.name) < 0: me.materials.append(mat)
idx = me.materials.find(mat.name)
lo, hi = (0.49, -5.74, 1.62), (0.84, -5.67, 1.75)  # cluster bounding box, BeamNG coordinates
count = 0
for p in me.polygons:
    if p.material_index == old and all(lo[i] < p.center[i] < hi[i] for i in range(3)):
        p.material_index = idx; count += 1
assert count == 1101, count  # zzzPainel_instrumentos 913 + PN_FarolBaixo 144 + PN_Bateria 37 + PN_Retarder 4 + PN_ArBaixo 3
print('cluster polygons moved to', mat.name, count)

for name in NEEDLES:
    o = bpy.data.objects[name]
    old_tilt = math.degrees(o.rotation_euler.x)
    o.data.transform(Matrix.Rotation(math.radians(old_tilt - TILT), 4, 'X'))
    o.rotation_euler.x = math.radians(TILT)
    print(name, 'tilt', round(old_tilt, 3), '->', TILT)

bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects:
    if o.type == 'MESH': o.select_set(True)
dae = ACTIVE / 'mi5_o500u.dae'
bpy.ops.wm.collada_export(filepath=str(dae), selected=True, apply_modifiers=True, triangulate=True,
                          use_texture_copies=False, include_children=False, include_armatures=False)
shutil.copy2(dae, MOD / 'mi5_o500u.dae')
bpy.ops.wm.save_mainfile()
print('EXPORTED', dae)
