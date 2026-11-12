# One-off fix applied to build/MilleniumV_BeamNG.blend on 2026-10-12, then re-exported:
#   blender -b build/MilleniumV_BeamNG.blend --python tools/fix_espelhos.py [-- --out <dir>]
# BeamNG 0.39 draws a mirror from a dynamic cubemap captured at the mirror camera ("focused" around the JBeam
# baseRotationGlobal normal) and samples it with the view ray reflected about the *mesh* normals
# (shaders/common/material/shadergen/permutations.h.hlsl, correctFocusCubemapReflectVector). The OMSI glass kept the
# flat normals of its fake reflection texture: the left mirror looked at the ground 25 deg outboard, the right one
# into the bus side, and the cabin pair (one mesh, one camera between them) fell partly outside the capture (black).
# 1. The passenger mirror over the door is split from the cabin mirror (mi5_reflexion3), so each gets its own camera.
#    The main and wide-angle panes of a side mirror stay in one mesh and share one camera: they are 17 cm apart, and
#    every extra mirror camera costs another scene render (~0.7 ms each at 512 px on an empty map).
# 2. Normals are rebuilt as a convex mirror per pane: aimed so the default driver eye sees AIM at the pane centre,
#    then bent by (p - centre) / radius, which widens the view like the real convex glass.
# Prints, per mirror, the camera position (main pane) and the JBeam baseRotationGlobal (normal = (0,1,0) rotated by
# x, then z) that centres the capture on the views of all its panes.
# Also refreshes the mirror entries of build/model_manifest.json. Safe to run again on the fixed .blend.
# --out writes the DAE and the manifest to <dir> only (no .blend save), for testing before touching the mod.
import bpy, bmesh, json, math, shutil, sys
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
ACTIVE = next(p for p in ROOT.parents if (p / 'vehicles/mi5_o500u').is_dir()) / 'vehicles/mi5_o500u'  # mi_v2 (projeto em Referencias/ desde 2026-11-08)
MOD = ROOT / 'mod/vehicles/mi5_o500u'
EYE = Vector((0.69, -4.88, 2.17))  # JBeam "dash" camera, BeamNG coordinates (+X left, -Y forward)
CAMERA_GAP = 0.02                 # camera sits this far in front of the main pane
# mirror object: (source object, panes); pane: (picker by centre, aim yaw deg (+ = towards +X), aim pitch deg,
# convex radius m). The first pane is the main one and holds the camera.
MIRRORS = {
    'mi5_reflexion0': ('mi5_reflexion0', [(lambda c: c.z > 2.15, 9, -5, 1.5),       # left main
                                          (lambda c: c.z <= 2.15, 18, -15, 0.5)]),  # left wide-angle
    'mi5_reflexion1': ('mi5_reflexion1', [(lambda c: c.z > 2.2, -8, -4, 1.0),       # right main
                                          (lambda c: c.z <= 2.2, -20, -18, 0.5)]),  # right wide-angle
    'mi5_reflexion2': ('mi5_reflexion2', [(lambda c: c.z < 2.8, 2, -8, 1.2)]),      # cabin mirror
    'mi5_reflexion3': ('mi5_reflexion2', [(lambda c: c.z >= 2.8, 2.5, -15, 0.8)]),  # passenger mirror over the door
}

def components(bm):
    seen, out = set(), []
    for f in bm.faces:
        if f in seen: continue
        stack, comp = [f], []
        while stack:
            g = stack.pop()
            if g in seen: continue
            seen.add(g); comp.append(g)
            stack.extend(h for e in g.edges for h in e.link_faces if h not in seen)
        out.append(comp)
    return out

def centre(faces):
    area = sum(f.calc_area() for f in faces)
    return sum((f.calc_center_median() * f.calc_area() for f in faces), Vector()) / area

def direction(yaw, pitch):
    y, p = math.radians(yaw), math.radians(pitch)
    return Vector((math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p)))

def reflect(d, n): return d - 2 * d.dot(n) * n

def yaw_pitch(v): return math.degrees(math.atan2(v.x, v.y)), math.degrees(math.asin(max(-1, min(1, v.z))))

originals = {src: bpy.data.objects[src] for src, _ in MIRRORS.values()}
for name, (src, _) in MIRRORS.items():
    if bpy.data.objects.get(name) is None:  # new mirror object: copy of the source with its own mesh
        o = originals[src].copy(); o.data = originals[src].data.copy(); o.name = o.data.name = name
        for col in originals[src].users_collection: col.objects.link(o)

report = {}
for name, (src, panes) in MIRRORS.items():
    o = bpy.data.objects[name]; me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    comps = components(bm)
    keep, aims = set(), []
    for pick, yaw, pitch, radius in panes:
        hits = [c for c in comps if pick(centre(c))]
        assert len(hits) == 1, (name, len(hits))
        c = centre(hits[0])
        n = (direction(yaw, pitch) - (c - EYE).normalized()).normalized()  # reflects the eye ray into the aim
        keep.update(hits[0]); aims.append((c, n, radius))
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in keep], context='FACES')
    bm.to_mesh(me); bm.free()

    bm = bmesh.new(); bm.from_mesh(me); bm.faces.index_update()  # face order matches me.polygons
    pane_of_face = {}
    for comp in components(bm):
        k = next(i for i, (pick, *_) in enumerate(panes) if pick(centre(comp)))
        pane_of_face.update((f.index, aims[k]) for f in comp)
    bm.free()
    loops = [None] * len(me.loops); views = []
    for p in me.polygons:
        c, n, radius = pane_of_face[p.index]
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            d = co - c
            d -= d.dot(n) * n
            nn = (n + d / radius).normalized()
            loops[li] = tuple(nn); views.append(yaw_pitch(reflect((co - EYE).normalized(), nn)))
    for p in me.polygons: p.use_smooth = True
    me.normals_split_custom_set(loops)

    # capture: camera in front of the main pane, focus in the middle of the views of all panes
    c0, n0, _ = aims[0]
    cam = c0 + n0 * CAMERA_GAP
    ys, ps = [v[0] for v in views], [v[1] for v in views]
    focus = direction((min(ys) + max(ys)) / 2, (min(ps) + max(ps)) / 2)
    nj = (focus - (cam - EYE).normalized()).normalized()
    report[name] = {
        'camera': [round(v, 4) for v in cam],
        'baseRotationGlobal': {'x': round(math.degrees(math.atan2(-nj.z, nj.y)), 2), 'y': 0,
                               'z': round(math.degrees(math.asin(nj.x)), 2)},
        'view_yaw': [round(min(ys), 1), round(max(ys), 1)], 'view_pitch': [round(min(ps), 1), round(max(ps), 1)],
        'faces': len(me.polygons)}
print('ESPELHOS ' + json.dumps(report))

def update_manifest(dst):
    # build/model_manifest.json lists the DAE meshes for validate_mod.py; same json.dumps layout as export_model.py
    src = ROOT / 'build/model_manifest.json'
    raw = src.read_bytes().decode('utf-8')
    man = json.loads(raw); meshes = man['meshes']
    for name in MIRRORS:
        me = bpy.data.objects[name].data
        entry = next((m for m in meshes if m['name'] == name), None)
        if entry is None:
            entry = {'name': name, 'vertices': 0, 'triangles': 0, 'sources': []}
            meshes.insert(max(i for i, m in enumerate(meshes) if m['name'].startswith('mi5_reflexion')) + 1, entry)
        entry['vertices'] = len(me.vertices)
        entry['triangles'] = sum(len(p.vertices) - 2 for p in me.polygons)
    text = json.dumps(man, indent=2)
    dst.write_bytes((text.replace('\n', '\r\n') if '\r\n' in raw else text).encode('utf-8'))

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
out = Path(args[1]) if args[:1] == ['--out'] else None
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects:
    if o.type == 'MESH': o.select_set(True)
dae = (out or ACTIVE) / 'mi5_o500u.dae'
bpy.ops.wm.collada_export(filepath=str(dae), selected=True, apply_modifiers=True, triangulate=True,
                          use_texture_copies=False, include_children=False, include_armatures=False)
update_manifest((out / 'model_manifest.json') if out else ROOT / 'build/model_manifest.json')
if out is None:
    shutil.copy2(dae, MOD / 'mi5_o500u.dae')
    bpy.ops.wm.save_mainfile()
print('EXPORTED', dae)
