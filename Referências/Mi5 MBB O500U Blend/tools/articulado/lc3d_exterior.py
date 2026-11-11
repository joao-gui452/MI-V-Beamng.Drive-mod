"""Exterior pieces of the rear section taken from the LC3D articulated model (Blender 4.5, used by
gen_art_3d.py).

* rear_patch(): the right lower skin behind the rear axle.  The rigid had door pd2 and the radiator
  grille there; the O 500 UA has a service hatch, the engine hatch and a bottom edge rising to the
  tail.  LC3D's skin ('base cor', livery and hatches baked in 'base mi5_o500ua.png'), its latches and
  marker lamps are cut to PATCH_Y x (bottom..PATCH_Z), where both models are plain white, and replace
  the rigid's outer skin there.  The patch is joined into mi5a_carroceria_R, so the jbeam flexbody
  stays the same.  The used part of the 7000 px skin texture is cropped and its white set to the
  rigid's texel value.  It is saved as textures/lc3d/skin_traseira.png, WITHOUT '.color' like the
  rigid's Base_mi5_LFD.png: the game decodes '*.color.png' differently, and the same texel value in a
  '.color' file came out grey next to the body.
* wheels(): the wheels of the LC3D model, 295/80 tyres and a rim of its own on each axle: 'roda
  dianteira' (mi5a_roda_FL/FR), 'roda auxiliar' on the middle axle (mi5a_roda_ML/MR) and 'roda de
  tracao' on the drive axle (mi5a_roda_RL/RR).  Each is placed where the rigid wheel it replaces is:
  the jbeam moves the drive axle by SHIFT_R with nodeMove (part mi5_o500ua_wheeldata_R) and the middle
  wheels by SHIFT_M with the flexbody pos (part mi5_o500ua_wheel_M_steel).

Coordinates as in lc3d_interior.py: the body sits on the rigid's with LC.DZ (as the interior), the
wheels with DZ_WHEEL (wheel/ground alignment); the wheels are then fitted on the rigid's tyres anyway.
"""
import bpy, bmesh, os, math
import numpy as np
from mathutils import Matrix, Vector

import lc3d_interior as LC

DZ_WHEEL = 0.071
PATCH_Y = (9.22, 11.60)      # panel joint behind the rear arch (both models) .. flat wall before the corner
PATCH_Z = 1.34               # just under the black band (1.39 on the rigid, 1.365 on LC3D)
PATCH_ZG = (10.64, 11.44, 1.415)   # over the rigid's radiator grille its skin starts at 1.409 (LC3D white there)
X_OUT = -1.16                # outer skin of the right wall
PATCH_OBJS = ('_t1_skin001_ref001_', '_t1_detalhes_', '_t1_tex_low_beam_')
SKIN_MATS = ('base cor', 'mascara cor')
SKIN_TEX = os.path.join(LC.TEX_DIR, 'base mi5_o500ua.png')
SKIN_NAME = 'mi5a_lc_skin_traseira'
SKIN_FILE = 'skin_traseira.png'     # no '.color', as Base_mi5_LFD.png (see above)
SKIN_ROUGH = 0.3             # as the rigid's skin (mi5_mat_021)
# output mesh: (rigid wheel it sits on, LC3D objects)
WHEELS = {'mi5a_roda_FR': ('mi5_wheel_FR', ('_wheel_fr_', '_wheel_fr_.001', '_wheel_fr_.002', '_wheel_fr_ref002_skin005_')),
          'mi5a_roda_FL': ('mi5_wheel_FL', ('_wheel_fl_', '_wheel_fl_.001', '_wheel_fl_.002', '_wheel_fl_ref002_skin005_')),
          'mi5a_roda_MR': ('mi5_wheel_RR', ('_wheel_rr_', '_wheel_rr_.001', '_wheel_rr_ref002_skin006_')),
          'mi5a_roda_ML': ('mi5_wheel_RL', ('_wheel_rl_', '_wheel_rl_.001', '_wheel_rl_ref002_skin006_')),
          'mi5a_roda_RR': ('mi5_wheel_RR', ('_t1_wheel_rr2_', '_t1_wheel_rr2_.001', '_t1_wheel_rr2_ref002_skin007_')),
          'mi5a_roda_RL': ('mi5_wheel_RL', ('_t1_wheel_rl2_', '_t1_wheel_rl2_.001', '_t1_wheel_rl2_ref002_skin007_'))}

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.abspath(os.path.join(HERE, '..', '..', 'build'))


def log(*a):
    print('[lc3d-ext]', *a, flush=True)


def load(pick, dz):
    """{name: (bmesh in jbeam coordinates, source materials)} of the LC3D objects whose name pick()
    accepts (modifiers applied, a single UV layer 'UVMap')."""
    with bpy.data.libraries.load(LC.LC3D_BLEND, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if pick(n)]
    coll = bpy.data.collections.new('lc3d_ext_tmp')
    bpy.context.scene.collection.children.link(coll)
    T = Matrix.Translation((0, 2.85, dz)) @ Matrix.Rotation(math.pi, 4, 'Z')
    objs = [o for o in dst.objects if o is not None]
    linked = set()
    for o in objs:
        chain = [o]
        while chain[-1].parent is not None:
            chain.append(chain[-1].parent)
        for c in chain:
            if c.name not in linked:
                coll.objects.link(c); linked.add(c.name)
        chain[-1].matrix_world = T @ chain[-1].matrix_basis
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    out = {}
    for o in objs:
        if o.type != 'MESH':
            continue
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        uvname = next((u.name for u in me.uv_layers if u.active_render), me.uv_layers[0].name if me.uv_layers else None)
        bm = bmesh.new(); bm.from_mesh(me)
        ev.to_mesh_clear()
        LC.single_uv(bm, uvname)
        bm.transform(o.matrix_world)
        if o.matrix_world.determinant() < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        out[o.name] = (bm, list(o.data.materials) or [None])
    for o in list(coll.objects):
        bpy.data.objects.remove(o)
    bpy.data.collections.remove(coll)
    return out


def cut_box(bm, keep, xmax=X_OUT, cut_x=-1.0):
    """Bisect the right-side faces (centre x < cut_x) at the patch planes, then delete the faces whose
    centre lies inside (keep=False) or outside (keep=True) the patch box."""
    planes = [((0, y, 0), (0, 1, 0)) for y in (PATCH_Y[0], PATCH_Y[1], PATCH_ZG[0], PATCH_ZG[1])]
    planes += [((0, 0, z), (0, 0, 1)) for z in (PATCH_Z, PATCH_ZG[2])]
    for co, no in planes:
        side = [f for f in bm.faces if f.calc_center_median().x < cut_x]
        geom = list({e for f in side for e in f.edges}) + list({v for f in side for v in f.verts}) + side
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=co, plane_no=no)

    def inside(f):
        c = f.calc_center_median()
        top = PATCH_ZG[2] if PATCH_ZG[0] < c.y < PATCH_ZG[1] else PATCH_Z
        return c.x < xmax and PATCH_Y[0] < c.y < PATCH_Y[1] and c.z < top
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if inside(f) != keep], context='FACES')


def image_array(img):
    im = img if isinstance(img, bpy.types.Image) else bpy.data.images.load(img, check_existing=True)
    w, h = im.size
    px = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(px)
    return im, px.reshape(h, w, 4)


def whites(rgb):
    rgb = rgb.reshape(-1, 3)
    return rgb[(rgb.mean(1) > 0.55) & (rgb.max(1) - rgb.min(1) < 0.08)]


def rigid_white(body, polys):
    """Median white of the rigid's skin texture under the given faces (the material covering most area)."""
    by_mat = {}
    for p in polys:
        by_mat.setdefault(p.material_index, []).append(p)
    mi, ps = max(by_mat.items(), key=lambda kv: sum(p.area for p in kv[1]))
    m = body.data.materials[mi]
    img = next((n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image), None) if m and m.use_nodes else None
    if img is None:
        return None
    _, px = image_array(img)
    h, w = px.shape[:2]
    uvl = body.data.uv_layers.active
    cols = []
    for p in ps:
        for li in p.loop_indices:
            u, v = uvl.data[li].uv
            cols.append(px[int(np.clip(v % 1.0 * h, 0, h - 1)), int(np.clip(u % 1.0 * w, 0, w - 1)), :3])
    wt = whites(np.array(cols))
    log('rigid skin', m.name, img.name, len(ps), 'faces,', len(wt), 'white samples')
    return np.median(wt, axis=0) if len(wt) > 5 else None


def crop_skin(uvs, target_white):
    """Crop the used UV rectangle of the LC3D skin texture to a power-of-two PNG in build/, its white
    scaled to target_white.  -> (path, (u, v) -> new (u, v))."""
    im, px = image_array(SKIN_TEX)
    H, W = px.shape[:2]
    u0, v0 = uvs.min(0); u1, v1 = uvs.max(0)
    x0 = max(int(math.floor(u0 * W)) - 8, 0); x1 = min(int(math.ceil(u1 * W)) + 8, W)
    y0 = max(int(math.floor(v0 * H)) - 8, 0); y1 = min(int(math.ceil(v1 * H)) + 8, H)
    c = px[y0:y1, x0:x1].copy()
    del px
    bpy.data.images.remove(im)
    lw = whites(c[..., :3])
    if target_white is not None and len(lw) > 5:
        lw = np.median(lw, axis=0)
        k = np.clip(target_white / lw, 0.6, 1.2)
        c[..., :3] = np.clip(c[..., :3] * k, 0, 1)
        log('skin white', np.round(lw, 3), '-> rigid', np.round(target_white, 3), 'x', np.round(k, 3))
    c[..., 3] = 1.0
    h, w = c.shape[:2]
    out = bpy.data.images.new('skin_traseira', w, h, alpha=False)
    out.pixels.foreach_set(c.ravel())
    tw, th = LC.pot(w), LC.pot(h)
    if (tw, th) != (w, h):
        out.scale(tw, th)
    os.makedirs(BUILD, exist_ok=True)
    path = os.path.join(BUILD, SKIN_FILE)
    out.filepath_raw = path; out.file_format = 'PNG'; out.save()
    bpy.data.images.remove(out)
    log('skin crop', (x1 - x0, y1 - y0), 'px ->', (tw, th))
    su, sv, bu, bv = (x1 - x0) / W, (y1 - y0) / H, x0 / W, y0 / H
    return path, (lambda u, v: ((u - bu) / su, (v - bv) / sv))


def wall_x(polys):
    xs = [p.center.x for p in polys if abs(p.normal.x) > 0.95 and p.area > 1e-4]
    return float(np.median(xs)) if xs else None


def rear_patch(body, mats):
    """Replace the right lower skin of body (mi5a_carroceria_R) inside the patch box by LC3D's."""
    me = body.data
    near = [p for p in me.polygons
            if p.center.x < X_OUT and 0.6 < p.center.z < PATCH_Z
            and (PATCH_Y[0] - 0.5 < p.center.y < PATCH_Y[0] or PATCH_Y[1] < p.center.y < PATCH_Y[1] + 0.15)]
    target = rigid_white(body, near)
    x_rigid = wall_x(near)
    bm = bmesh.new(); bm.from_mesh(me)
    n0 = len(bm.faces)
    cut_box(bm, keep=False)
    log('rigid faces removed', n0 - len(bm.faces))
    bm.to_mesh(me); bm.free()

    src = load(lambda n: n.startswith(PATCH_OBJS) and 'transparent' not in n, LC.DZ)
    patch = bmesh.new()
    tmp = bpy.data.meshes.new('lc3d_patch_tmp')
    skin_uvs = []
    pieces = []
    for name, (bm, srcm) in sorted(src.items()):
        cut_box(bm, keep=True)
        if not bm.faces:
            bm.free(); continue
        uvl = bm.loops.layers.uv['UVMap']
        is_skin = [(m.name.lower() if m else '').startswith(SKIN_MATS) for m in srcm]
        for f in bm.faces:
            if is_skin[min(f.material_index, len(srcm) - 1)]:
                skin_uvs += [lp[uvl].uv[:] for lp in f.loops]
        pieces.append((name, bm, srcm, is_skin))
    path, remap = crop_skin(np.array(skin_uvs), target)
    # not registered as a texture of mats: copy_skin() copies it under its own name
    skin_mat = mats.get_named(SKIN_NAME, None, (1, 1, 1))
    skin_mat.use_nodes = True
    nt = skin_mat.node_tree
    ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = bpy.data.images.load(path, check_existing=True)
    bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf:
        nt.links.new(ti.outputs['Color'], bsdf.inputs['Base Color'])
    nt.nodes.active = ti
    slots = list(me.materials)
    uv_name = me.uv_layers.active.name
    for name, bm, srcm, is_skin in pieces:
        uvl = bm.loops.layers.uv['UVMap']
        idx = []
        for m, sk in zip(srcm, is_skin):
            om = skin_mat if sk else mats.get(m)
            if om not in slots:
                slots.append(om); me.materials.append(om)
            idx.append(slots.index(om))
        for f in bm.faces:
            sk = is_skin[min(f.material_index, len(srcm) - 1)]
            f.material_index = idx[min(f.material_index, len(idx) - 1)]
            if sk:
                for lp in f.loops:
                    lp[uvl].uv = remap(*lp[uvl].uv)
        log('patch', name, len(bm.faces), 'faces')
        bm.to_mesh(tmp); bm.free()
        patch.from_mesh(tmp)
    bpy.data.meshes.remove(tmp)
    # LC3D's wall is a few mm inside the rigid's: move it out so the seams close
    pm = bpy.data.meshes.new('lc3d_patch'); patch.to_mesh(pm)
    x_lc = wall_x(pm.polygons)
    dx = (x_rigid - x_lc) if (x_rigid is not None and x_lc is not None) else 0.0
    log('wall x rigid %.4f lc3d %.4f -> dx %.4f' % (x_rigid or 0, x_lc or 0, dx))
    for v in patch.verts:
        v.co.x += dx
    bpy.data.meshes.remove(pm)
    # join: the patch's UV layer must carry the body's name, or from_mesh adds a second layer
    pm = bpy.data.meshes.new('lc3d_patch')
    patch.to_mesh(pm); patch.free()
    if pm.uv_layers[0].name != uv_name:
        pm.uv_layers[0].name = uv_name
    bm = bmesh.new(); bm.from_mesh(me); bm.from_mesh(pm)
    bm.to_mesh(me); bm.free()
    bpy.data.meshes.remove(pm)
    log(body.name, len(me.polygons), 'faces after the patch')


def wheels(mats):
    """-> the mi5a_roda_* objects of WHEELS, each aligned on its rigid wheel mesh's tyre."""
    src = load(lambda n: any(n in w[1] for w in WHEELS.values()), DZ_WHEEL)
    made = []
    for nm, (rigid, names) in WHEELS.items():
        out = bmesh.new()
        tmp = bpy.data.meshes.new('lc3d_wheel_tmp')
        slots = []
        for n in names:
            bm, srcm = src[n]
            idx = []
            for m in srcm:
                om = mats.get(m)
                if om not in slots:
                    slots.append(om)
                idx.append(slots.index(om))
            for f in bm.faces:
                f.material_index = idx[min(f.material_index, len(idx) - 1)]
            bm.to_mesh(tmp); bm.free()
            out.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)
        lc = np.array([v.co[:] for v in out.verts])
        rig = bpy.data.objects[rigid]
        rw = np.array([rig.matrix_world @ Vector(c) for c in rig.bound_box])
        lo, hi = lc.min(0), lc.max(0)
        rlo, rhi = rw.min(0), rw.max(0)
        # y, z: tyre centre on the rigid's; x: the outer sidewall on the rigid's
        d = Vector(((rlo[0] - lo[0]) if nm.endswith('R') else (rhi[0] - hi[0]),
                    (rlo[1] + rhi[1] - lo[1] - hi[1]) / 2, (rlo[2] + rhi[2] - lo[2] - hi[2]) / 2))
        for v in out.verts:
            v.co += d
        me = bpy.data.meshes.new(nm); out.to_mesh(me); out.free()
        for m in slots:
            me.materials.append(m)
        ob = bpy.data.objects.new(nm, me)
        bpy.context.scene.collection.objects.link(ob)
        log(nm, len(me.polygons), 'faces, moved', tuple(round(c, 4) for c in d), 'diameter lc3d %.3f rigid %.3f'
            % (hi[2] - lo[2], rhi[2] - rlo[2]), [m.name for m in slots])
        made.append(ob)
    return made


def material_overrides(js, tex_rel='/vehicles/mi5_o500u/textures/lc3d/'):
    if SKIN_NAME in js:
        st = js[SKIN_NAME]['Stages'][0]
        st.update(baseColorFactor=[1, 1, 1, 1], baseColorMap=tex_rel + SKIN_FILE, roughnessFactor=SKIN_ROUGH)


def copy_skin(dirs):
    import shutil
    for d in dirs:
        td = os.path.join(d, 'textures', 'lc3d')
        os.makedirs(td, exist_ok=True)
        shutil.copyfile(os.path.join(BUILD, SKIN_FILE), os.path.join(td, SKIN_FILE))
        old = os.path.join(td, 'skin_traseira.color.png')       # first export (2026-10-24), decoded grey
        if os.path.exists(old):
            os.remove(old)
