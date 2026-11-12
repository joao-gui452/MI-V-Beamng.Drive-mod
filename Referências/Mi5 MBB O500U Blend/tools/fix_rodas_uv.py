# One-off fix applied to build/MilleniumV_BeamNG.blend on 2026-10-12, then re-exported:
#   blender -b build/MilleniumV_BeamNG.blend --python tools/fix_rodas_uv.py [-- --dry <preview dir>]
# The aluminium rim ("Alcoa" in the source blend) was UV-mapped for OMSI's bake_rodas.png, which is not on this PC;
# export_model.py aliases it to RodasAco.dds, so the rim sampled random spots of that atlas (black with chrome specks
# in game). The hub caps were all collapsed onto one black texel. Both are re-projected flat along the wheel axis onto
# the matching drawings of RodasAco: the 10-nut steel rim (top left) and the two hub caps that match the modelled ones.
# Material slots of the exported wheels still follow the source objects (RodaDEA/RodaTEA), so parts are picked by slot.
import bpy, math, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ACTIVE = next(p for p in ROOT.parents if (p / 'vehicles/mi5_o500u').is_dir()) / 'vehicles/mi5_o500u'  # mi_v2 (projeto em Referencias/ desde 2026-11-08)
MOD = ROOT / 'mod/vehicles/mi5_o500u'
TEX = 2048
# Texture drawings, px with top-left origin. The rim is drawn in slight perspective: its nut circle is centred at
# (333.5, 332.5) with radius 186, and the outer lip sits ~326 px out on the left/top.
RIM = (333.5, 332.5)            # steel rim, 10 nuts at +-18 deg from 12 o'clock, vent at 12 o'clock
HUB_FRONT = (1647.7, 1801.9)    # Mercedes star cap with 10 nuts on spokes, r 180.8 px
HUB_REAR = (1840.5, 1008.5)     # dome cap with 10 bolts and 5 brackets, r 180.7 px
# part: (drawing centre, radial knots in metres -> knots in px, clockwise rotation in degrees). Nut circles: front
# 0.1627 m, rear 0.160 m (measured on the modelled nuts), so the painted nuts land under the modelled ones.
FRONT_RIM = (RIM, (0, 0.1627, 0.287), (0, 186, 326), 0)
REAR_RIM = (RIM, (0, 0.160, 0.291), (0, 186, 326), 0)
FRONT_HUB = (HUB_FRONT, (0, 0.129), (0, 180.8), 90)  # 90 puts the painted spoke nuts under the modelled ones
FRONT_STAR = (HUB_FRONT, (0, 0.129), (0, 180.8), 30)  # the modelled star is 60 deg off the painted one
REAR_HUB = (HUB_REAR, (0, 0.136), (0, 180.7), 0)
STAR_EDGE = 0.036      # front cap: faces inside the star dome, inside the ring of small bolts (~0.05 m)
REAR_HUB_EDGE = 0.137  # rear slot 2 also holds the rim nuts outside the cap; those go on the rim drawing

def front_part(slot, r): return FRONT_RIM if slot == 7 else (FRONT_STAR if r < STAR_EDGE else FRONT_HUB) if slot == 1 else None
def rear_part(slot, r): return REAR_RIM if slot == 10 else (REAR_HUB if r <= REAR_HUB_EDGE else REAR_RIM) if slot == 2 else None
WHEELS = {'mi5_wheel_FL': front_part, 'mi5_wheel_FR': front_part, 'mi5_wheel_RL': rear_part, 'mi5_wheel_RR': rear_part}

def radial(r, src, dst):
    for i in range(1, len(src)):
        if r <= src[i] or i == len(src) - 1:
            return dst[i - 1] + (r - src[i - 1]) * (dst[i] - dst[i - 1]) / (src[i] - src[i - 1])

def project(o, pick):
    me = o.data; uv = me.uv_layers['UVMap']
    ys = [v.co.y for v in me.vertices]; zs = [v.co.z for v in me.vertices]; xs = [v.co.x for v in me.vertices]
    cy, cz = (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2
    side = 1 if sum(xs) > 0 else -1  # outside view: screen right is +Y on the left wheels, -Y on the right
    count = {}
    for p in me.polygons:
        part = pick(p.material_index, math.hypot(p.center.y - cy, p.center.z - cz))
        if not part: continue
        (tx, ty), src, dst, rot = part
        c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            sx, sy = side * (co.y - cy), co.z - cz
            sx, sy = sx * c + sy * s, -sx * s + sy * c
            r = math.hypot(sx, sy); k = radial(r, src, dst) / r if r > 1e-9 else 0
            uv.data[li].uv = ((tx + k * sx) / TEX, 1 - (ty - k * sy) / TEX)
        key = 'rim' if part[0] is RIM else 'star' if part is FRONT_STAR else 'hub'
        count[key] = count.get(key, 0) + 1
    print(o.name, 'faces reprojected', count)

for name, pick in WHEELS.items():
    project(bpy.data.objects[name], pick)

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if args[:1] == ['--dry']:
    out = args[1]; sc = bpy.context.scene
    img = bpy.data.images.load(str(ACTIVE / 'textures/RodasAco.color.png'), check_existing=True)
    for m in bpy.data.materials:
        if m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image and 'rodasaco' in n.image.name.lower(): n.image = img
    for o in list(bpy.data.objects):
        if o.name not in WHEELS: bpy.data.objects.remove(o)
    from mathutils import Vector
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x = sc.render.resolution_y = 900
    sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_cavity = True
    for name in WHEELS:
        o = bpy.data.objects[name]; me = o.data
        c = sum((Vector(b) for b in o.bound_box), Vector()) / 8; side = 1 if c.x > 0 else -1
        for tag, off, ortho in (('front', Vector((side * 3, 0, 0)), 0.65), ('persp', Vector((side * 1.6, -0.9, 0.5)), 0)):
            cam.data.type = 'ORTHO' if ortho else 'PERSP'; cam.data.ortho_scale = ortho or 1
            cam.location = c + off; cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
            sc.render.filepath = f'{out}/{name}_{tag}.png'; bpy.ops.render.render(write_still=True)
    raise SystemExit

bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects:
    if o.type == 'MESH': o.select_set(True)
dae = ACTIVE / 'mi5_o500u.dae'
bpy.ops.wm.collada_export(filepath=str(dae), selected=True, apply_modifiers=True, triangulate=True,
                          use_texture_copies=False, include_children=False, include_armatures=False)
shutil.copy2(dae, MOD / 'mi5_o500u.dae')
bpy.ops.wm.save_mainfile()
print('EXPORTED', dae)
