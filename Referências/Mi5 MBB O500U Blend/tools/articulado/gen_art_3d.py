"""Build the articulated Millenium V meshes (O 500 UA) out of the rigid bus.

Run with Blender 4.5 (Blender 5 has no COLLADA):
  blender -b build/MilleniumV_BeamNG.blend --python tools/articulado/gen_art_3d.py -- [--dry <dir>]

Reads mi5_body / mi5_glass / mi5_chassis from the build blend (the exact meshes of
mi5_o500u.dae, after fix_rodas_uv / fix_espelhos / fix_volante_uv / fix_recursos_cabine),
composes the front and rear sections slab by slab as described in art_layout.py and adds the
end frames.  The rear section's right lower skin behind the axle and the wheels of all three axles
(mi5a_roda_*) come from the LC3D model (lc3d_exterior.py).  The passenger interior (behind the cockpit) and the joint (turntable plate, inner
and outer bellows) come from the LC3D articulated model (lc3d_interior.py); the rigid's own
interior is stripped there.  Exports vehicles/mi5_o500u/mi5_o500ua.dae, articulado.materials.json
and textures/lc3d/ (vehicles/ and mod/).  The build blend is never saved.
--dry <dir> renders preview images to <dir> instead of exporting.
"""
import bpy, bmesh, sys, os, json, math, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import art_layout as L
import lc3d_interior as LC
import lc3d_exterior as LX

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
MOD = os.path.abspath(os.path.join(ROOT, '..'))
OUTS = [os.path.join(MOD, 'vehicles', 'mi5_o500u'), os.path.join(ROOT, 'mod', 'vehicles', 'mi5_o500u')]
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
DRY = argv[argv.index('--dry') + 1] if '--dry' in argv else None

LONG = 0.45          # parts longer than this (in y) are bisected at slab seams, shorter ones move whole
T0 = time.time()


def log(*a):
    print('[art3d %5.1fs]' % (time.time() - T0), *a, flush=True)


# ---------------------------------------------------------------- loose parts
def loose_parts(me):
    n = len(me.vertices)
    co = np.empty(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    ev = np.empty(len(me.edges) * 2, dtype=np.int64); me.edges.foreach_get('vertices', ev); ev = ev.reshape(-1, 2)
    parent = np.arange(n)

    def find(a):
        r = a
        while parent[r] != r:
            r = parent[r]
        while parent[a] != r:
            parent[a], a = r, parent[a]
        return r
    for a, b in ev:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
    roots = np.array([find(i) for i in range(n)])
    uniq, vpart = np.unique(roots, return_inverse=True)
    lo = np.full((len(uniq), 3), 1e9); hi = np.full((len(uniq), 3), -1e9)
    np.minimum.at(lo, vpart, co); np.maximum.at(hi, vpart, co)
    cnt = np.bincount(vpart); cen = np.zeros((len(uniq), 3))
    np.add.at(cen, vpart, co); cen /= cnt[:, None]
    fv = np.empty(len(me.polygons), dtype=np.int64)
    me.polygons.foreach_get('loop_start', fv)
    lv = np.empty(len(me.loops), dtype=np.int64); me.loops.foreach_get('vertex_index', lv)
    fpart = vpart[lv[fv]]
    return fpart, lo, hi, cen


def zone_of(lo, hi):
    if hi[0] < -0.85: return 'R'
    if lo[0] > 0.85: return 'L'
    if lo[2] > 2.85: return 'T'
    return 'C'


def in_box(c, b, lo=None, hi=None):
    if len(b) > 6 and lo is not None and hi[0] - lo[0] > b[6]:
        return False
    return b[0] <= c[0] <= b[1] and b[2] <= c[1] <= b[3] and b[4] <= c[2] <= b[5]


# ---------------------------------------------------------------- composition
class Source:
    def __init__(self, obj):
        self.obj = obj
        me = obj.data
        self.fpart, self.lo, self.hi, self.cen = loose_parts(me)
        self.zone = np.array([zone_of(self.lo[i], self.hi[i]) for i in range(len(self.lo))])
        bm = bmesh.new(); bm.from_mesh(me)
        lay = bm.faces.layers.int.new('part')
        bm.faces.ensure_lookup_table()
        for f in bm.faces:
            f[lay] = int(self.fpart[f.index])
        self.bm = bm
        self.zbm = {}
        for z in 'RLTC':
            zb = bm.copy(); zl = zb.faces.layers.int['part']
            keep = set(np.nonzero(self.zone == z)[0].tolist())
            bmesh.ops.delete(zb, geom=[f for f in zb.faces if f[zl] not in keep], context='FACES')
            self.zbm[z] = zb
        # walls: window band and lower wall can be laid out separately (_mid: see L.MID_FROM_LO)
        bands = (('_lo', -1e9, L.WALL_SPLIT), ('_mid', L.WALL_SPLIT, L.WALL_MID), ('_hi', L.WALL_MID, 1e9))
        for z in 'RL':
            zb = self.zbm[z].copy()
            for h in (L.WALL_SPLIT, L.WALL_MID):
                geom = zb.verts[:] + zb.edges[:] + zb.faces[:]
                bmesh.ops.bisect_plane(zb, geom=geom, dist=1e-6, plane_co=(0, 0, h), plane_no=(0, 0, 1))
            for half, z0, z1 in bands:
                hb = zb.copy()
                bmesh.ops.delete(hb, geom=[f for f in hb.faces if not z0 < f.calc_center_median().z <= z1],
                                 context='FACES')
                self.zbm[z + half] = hb
            zb.free()
        log(obj.name, len(self.lo), 'parts', {z: int((self.zone == z).sum()) for z in 'RLTC'})

    def select(self, zone, s0, s1, opt):
        whole, cut = set(), set()
        drops = opt.get('drop', [])
        if opt.get('nocut'):
            opt = dict(opt, long=1e9)
        for pid in np.nonzero(self.zone == zone[0])[0]:
            p0, p1 = self.lo[pid][1], self.hi[pid][1]
            if p1 <= s0 or p0 >= s1:
                continue
            c = self.cen[pid]
            if p0 >= s0 - 1e-4 and p1 <= s1 + 1e-4:
                tgt = whole
            elif p1 - p0 > opt.get("long", LONG):
                if not opt.get('nocut'):
                    cut.add(int(pid))
                continue
            elif s0 <= c[1] < s1:
                tgt = whole
            else:
                continue
            if 'xmin' in opt and c[0] < opt['xmin']: continue
            if 'xmax' in opt and c[0] > opt['xmax']: continue
            if 'zmin' in opt and c[2] < opt['zmin']: continue
            if 'zmax' in opt and c[2] > opt['zmax']: continue
            if any(in_box(c, b, self.lo[pid], self.hi[pid]) for b in drops): continue
            tgt.add(int(pid))
        return whole, cut


def bisect_keep(bm, y, keep_above):
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=(0, y, 0), plane_no=(0, 1, 0),
                           clear_inner=keep_above, clear_outer=not keep_above)


def keep_spans(bm, spans, inside):
    """Keep the faces whose centre y is inside (or outside) the dst y spans."""
    for y in sorted(set(v for sp in spans for v in sp)):
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=(0, y, 0), plane_no=(0, 1, 0))
    gone = [f for f in bm.faces
            if any(a <= f.calc_center_median().y <= b for a, b in spans) != inside]
    bmesh.ops.delete(bm, geom=gone, context='FACES')


def compose(src, slabs, name, clip=None):
    """clip=(lo, hi) in dst y; everything outside is bisected away."""
    pieces = []
    expanded = []
    # the WALL_SPLIT..WALL_MID strip follows _lo inside L.MID_FROM_LO, explicit _mid slabs in their own
    # span and _hi everywhere else
    mid_lo = {z: list(L.MID_FROM_LO[z]) for z in 'RL'}
    mid_hi = {z: mid_lo[z] + [(d0, d1) for zone, s0, s1, d0, d1, opt in slabs if zone == z + '_mid'] for z in 'RL'}
    for zone, s0, s1, d0, d1, opt in slabs:
        if zone in ('R', 'L'):
            zs = (zone + '_lo', zone + '_mid', zone + '_hi')
        elif zone[-3:] in ('_lo', '_hi'):
            zs = (zone, zone[:-3] + '_mid')
        else:
            zs = (zone,)
        for z in zs:
            expanded.append((z, s0, s1, d0, d1, opt, zone))
    for zone, s0, s1, d0, d1, opt, given in expanded:
        if zone not in src.zbm:
            continue
        whole, cut = src.select(zone, s0, s1, opt)
        k = (d1 - d0) / (s1 - s0)
        for subset, do_cut in ((whole, False), (cut, True)):
            if not subset:
                continue
            if clip and not do_cut:
                keep = set()
                for pid in subset:
                    y0 = d0 + (src.lo[pid][1] - s0) * k; y1 = d0 + (src.hi[pid][1] - s0) * k
                    y0, y1 = min(y0, y1), max(y0, y1)
                    straddle = any(c is not None and y0 < c < y1 for c in clip)
                    if not (straddle and y1 - y0 < 0.8):
                        keep.add(pid)
                subset = keep
                if not subset:
                    continue
            bm = src.zbm[zone].copy(); lay = bm.faces.layers.int['part']
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[lay] not in subset], context='FACES')
            if do_cut:
                bisect_keep(bm, s0, True); bisect_keep(bm, s1, False)
            for v in bm.verts:
                v.co.y = d0 + (v.co.y - s0) * k
            if k < 0:
                bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
            if zone.endswith('_mid') and given.endswith('_lo'):
                keep_spans(bm, mid_lo[zone[0]], True)
            elif zone.endswith('_mid') and given.endswith('_hi'):
                keep_spans(bm, mid_hi[zone[0]], False)
            pieces.append(bm)
    out = bmesh.new()
    me_tmp = bpy.data.meshes.new('tmp')
    for bm in pieces:
        bm.to_mesh(me_tmp); bm.free()
        out.from_mesh(me_tmp)
    bpy.data.meshes.remove(me_tmp)
    if clip:
        if clip[0] is not None: bisect_keep(out, clip[0], True)
        if clip[1] is not None: bisect_keep(out, clip[1], False)
    me = bpy.data.meshes.new(name)
    out.to_mesh(me); out.free()
    for m in src.obj.data.materials:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    log(name, len(me.vertices), 'verts', len(me.polygons), 'faces')
    return ob


# ---------------------------------------------------------------- rigid interior strip
# textures of rigid parts that always go in the passenger area (seats, turnstile, floors, wheel boxes)
STRIP_TEX = ('banco', 'catraca', 'moed', 'caixa_rodas', 'piso')


def mat_tex(m):
    if m and m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image:
                return n.image.name.lower()
    return ''


X_WALL = 1.12            # faces closer to the side than this belong to the wall linings
Z_FLOOR, Z_CEIL = 0.45, 2.45


def strip_interior(ob, y0, y1, glass=False):
    """Remove the rigid passenger-area fittings between y0 and y1 (replaced by LC3D).

    Small loose parts go whole when they are mostly inside the cabin volume (or are seats,
    turnstile, floor...).  Big parts (floor sheets, podiums joined to wall panels) lose only their
    faces inside the volume; those crossing y0 are cut there first so the floor ends cleanly.
    Kept: outer skin, wall linings, ceiling, underbody and anything with a cabin-system material.
    """
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me)
    mats = list(me.materials)
    sysmat = [bool(m and m.name.startswith('mi5_') and not m.name.startswith('mi5_mat_')) for m in mats]
    stripmat = [any(k in mat_tex(m) for k in STRIP_TEX) for m in mats]

    def inside(c):
        return abs(c.x) < X_WALL and Z_FLOOR < c.z < Z_CEIL

    if not glass:
        cross = [f for f in bm.faces if not sysmat[f.material_index] and inside(f.calc_center_median())
                 and min(v.co.y for v in f.verts) < y0 < max(v.co.y for v in f.verts)]
        if cross:
            vs = list({v for f in cross for v in f.verts}); es = list({e for f in cross for e in f.edges})
            bmesh.ops.bisect_plane(bm, geom=vs + es + cross, dist=1e-6, plane_co=(0, y0, 0), plane_no=(0, 1, 0))
    bm.verts.index_update(); bm.faces.index_update()
    gone, nparts, nfaces = [], 0, 0
    for faces in LC.loose_groups(bm):
        if any(sysmat[f.material_index] for f in faces):
            continue
        pts = np.array([v.co[:] for f in faces for v in f.verts])
        lo, hi = pts.min(0), pts.max(0)
        cen = np.array([f.calc_center_median()[:] for f in faces])
        area = np.array([f.calc_area() for f in faces]) + 1e-9
        iny = (cen[:, 1] > y0) & (cen[:, 1] < y1)
        if not iny.any():
            continue
        if glass:
            if max(abs(lo[0]), abs(hi[0])) < 1.17 and y0 < cen[:, 1].mean() < y1:
                gone += faces; nparts += 1
            continue
        diag = np.linalg.norm(hi - lo)
        # handrail brackets and straps hanging from the ceiling
        hanging = lo[2] > Z_CEIL and hi[2] < 2.95 and max(abs(lo[0]), abs(hi[0])) < 1.0 and diag < 0.6
        if hi[2] < 0.50 or (lo[2] > Z_CEIL and not hanging):
            continue
        inb = (np.abs(cen[:, 0]) < X_WALL) & (cen[:, 2] > Z_FLOOR) & (cen[:, 2] < Z_CEIL) & iny
        strip = np.array([stripmat[f.material_index] for f in faces]) & iny
        if diag < 2.0:
            # small fitting: whole or nothing
            if iny.mean() > 0.5 and ((area * inb).sum() / area.sum() > 0.3 or strip.any() or hanging):
                gone += faces; nparts += 1
        else:
            sel = inb | strip
            gone += [f for f, s in zip(faces, sel) if s]; nfaces += int(sel.sum())
    bmesh.ops.delete(bm, geom=gone, context='FACES')
    bm.to_mesh(me); bm.free()
    log(ob.name, 'interior stripped: %d parts, %d faces of big parts (y %.2f..%.2f)' % (nparts, nfaces, y0, y1))


def floor_uv_matrix(ob, matname):
    """Median 2x2 map (x, y) -> (u, v) of the horizontal faces that use a material."""
    me = ob.data
    mi = [i for i, m in enumerate(me.materials) if m and m.name == matname]
    uv = me.uv_layers.active.data
    gs = []
    for p in me.polygons:
        if p.material_index not in mi or p.normal.z < 0.95 or p.area < 0.02:
            continue
        a, b, c = list(p.loop_indices)[:3]
        va, vb, vc = (me.vertices[me.loops[i].vertex_index].co for i in (a, b, c))
        M = np.array([[vb.x - va.x, vb.y - va.y], [vc.x - va.x, vc.y - va.y]])
        if abs(np.linalg.det(M)) < 1e-6:
            continue
        U = np.array([[uv[b].uv.x - uv[a].uv.x, uv[b].uv.y - uv[a].uv.y],
                      [uv[c].uv.x - uv[a].uv.x, uv[c].uv.y - uv[a].uv.y]])
        gs.append(np.linalg.solve(M, U))
    return np.median(np.array(gs), axis=0) if gs else np.eye(2)


def retexture_floor(ob, y1, mat, G):
    """The rigid's floor ahead of the cut (front door, cockpit) gets the LC3D floor material."""
    me = ob.data
    if mat.name not in [m.name for m in me.materials if m]:
        me.materials.append(mat)
    mi = [m.name for m in me.materials].index(mat.name)
    floors = {i for i, m in enumerate(me.materials) if m and 'piso' in mat_tex(m) and m != mat}
    s = math.sqrt(abs(np.linalg.det(G)))
    uv = me.uv_layers.active.data
    n = 0
    for p in me.polygons:
        if p.material_index not in floors or p.center.y > y1:
            continue
        p.material_index = mi
        nz, nx = abs(p.normal.z), abs(p.normal.x)
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if nz > 0.7:
                u, v = np.array([co.x, co.y]) @ G
            elif nx > abs(p.normal.y):
                u, v = co.y * s, co.z * s
            else:
                u, v = co.x * s, co.z * s
            uv[li].uv = (u, v)
        n += 1
    log(ob.name, 'floor faces retextured:', n)


def clip_chassis(ob, floor_objs):
    """Drop underbody parts that reach above the LC3D floor (the rigid's fuel tank and air tanks
    lived under its raised floors; the LC3D floor is low between the podiums)."""
    verts, polys = [], []
    for fo in floor_objs:
        me = fo.data
        fl = {i for i, m in enumerate(me.materials) if m and ('piso' in m.name or 'assoalho' in m.name)}
        for p in me.polygons:
            if p.material_index in fl and p.normal.z > 0.7 and p.center.z < 1.9:
                base = len(verts)
                verts += [tuple(me.vertices[i].co) for i in p.vertices]
                polys.append(list(range(base, base + len(p.vertices))))
    bvh = BVHTree.FromPolygons(verts, polys)
    me = ob.data
    fpart, lo, hi, cen = loose_parts(me)
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    lv = np.empty(len(me.loops), dtype=np.int64); me.loops.foreach_get('vertex_index', lv)
    ls = np.empty(len(me.polygons), dtype=np.int64); me.polygons.foreach_get('loop_start', ls)
    vpart = np.full(len(co), -1); vpart[lv[ls]] = fpart
    drop = set()
    for pid in range(len(lo)):
        if np.linalg.norm(hi[pid] - lo[pid]) > 2.0 or hi[pid][2] < 0.55:
            continue                      # frame rails stay
        idx = np.nonzero(vpart == pid)[0]
        top = idx[np.argsort(co[idx, 2])[-40:]]
        for v in co[top]:
            h = bvh.ray_cast(Vector((v[0], v[1], 2.0)), Vector((0, 0, -1)), 3.0)
            if h[0] is not None and v[2] > h[0].z + 0.01:
                drop.add(pid)
                if os.environ.get('ART_DEBUG'):
                    log('  drop', ob.name, lo[pid].round(2), hi[pid].round(2), 'floor', round(h[0].z, 2))
                break
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if int(fpart[f.index]) in drop], context='FACES')
    bm.to_mesh(me); bm.free()
    log(ob.name, 'parts above the floor dropped:', len(drop))


# ---------------------------------------------------------------- new geometry
def material(name, color, rough=0.8, metal=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    return m


def ring_profile(z_bottom=0.50):
    """Parametric outer outline (x, z) of the Millenium V body, right floor corner to left."""
    W, zs, zr, R = 1.243, 2.95, 3.33, 0.42
    pts = [(-W, z_bottom)]
    for i in range(1, 9):
        pts.append((-W, z_bottom + (zs - z_bottom) * i / 8))
    cx, cz = -W + R, zs
    for i in range(1, 9):
        a = math.pi - (math.pi / 2) * i / 8
        pts.append((cx + R * math.cos(a), cz + (zr - 0.06 - zs) / R * R * math.sin(a)))
    pts.append((0.0, zr))
    left = [(-x, z) for x, z in reversed(pts[:-1])]
    return pts + left


def offset_profile(pts, d):
    """Offset an open polyline (x,z) by d along its outward normal (outward = away from centre)."""
    out = []
    for i, (x, z) in enumerate(pts):
        a = pts[max(i - 1, 0)]; b = pts[min(i + 1, len(pts) - 1)]
        tx, tz = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(tx, tz) or 1
        nx, nz = -tz / ln, tx / ln          # left normal of the direction right->left = outward
        out.append((x + nx * d, z + nz * d))
    return out


def add_quad_strip(bm, ringA, ringB, mat, uvl, uscale=1.0, flip=False):
    va = [bm.verts.new(p) for p in ringA]
    vb = [bm.verts.new(p) for p in ringB]
    acc = [0.0]
    for i in range(1, len(ringA)):
        acc.append(acc[-1] + (Vector(ringA[i]) - Vector(ringA[i - 1])).length)
    for i in range(len(ringA) - 1):
        q = [va[i], va[i + 1], vb[i + 1], vb[i]]
        if flip: q.reverse()
        f = bm.faces.new(q); f.material_index = mat
        us = [acc[i], acc[i + 1], acc[i + 1], acc[i]]
        vs = [0, 0, 1, 1]
        if flip: us.reverse(); vs.reverse()
        for lp, u, v in zip(f.loops, us, vs):
            lp[uvl].uv = (u * uscale, v)


def build_portal(name, y0, y1, facing):
    """U-shaped end frame on the section end: outer skin +2 cm, 12 cm wide, y0..y1."""
    prof = ring_profile(0.47)
    outer = offset_profile(prof, 0.02)
    inner = offset_profile(prof, -0.12)
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
    P = lambda pr, y: [(x, y, z) for x, z in pr]
    ye, yi = (y1, y0) if facing > 0 else (y0, y1)     # ye = exposed face (toward the bellows)
    add_quad_strip(bm, P(outer, y0), P(outer, y1), 0, uvl, flip=facing < 0)
    add_quad_strip(bm, P(inner, y1), P(inner, y0), 0, uvl, flip=facing < 0)
    add_quad_strip(bm, P(outer, ye), P(inner, ye), 0, uvl, flip=facing < 0)
    add_quad_strip(bm, P(inner, yi), P(outer, yi), 0, uvl, flip=facing < 0)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(material('mi5a_quadro', (0.08, 0.08, 0.085)))
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob


def build_rear_sign():
    """Rear model plate 'O 500 UA' made like export_model.py's 'O 500 U' (font, size, material)."""
    src = bpy.data.objects.get('mi5_sign_rear')
    bpy.ops.object.text_add(location=(0, 6.571 + L.SHIFT_R, 2.865), rotation=(math.pi / 2, 0, math.pi))
    o = bpy.context.object
    o.data.body = 'O 500 UA'; o.data.align_x = 'CENTER'; o.data.size = 0.093; o.data.extrude = 0
    if src and src.data.materials:
        o.data.materials.append(src.data.materials[0])
    bpy.ops.object.convert(target='MESH')
    o = bpy.context.object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o.name = 'mi5a_letreiro_traseiro'; o.data.name = o.name
    return o


# ---------------------------------------------------------------- main
def main():
    body = Source(bpy.data.objects['mi5_body'])
    glass = Source(bpy.data.objects['mi5_glass'])
    chassis = Source(bpy.data.objects['mi5_chassis'])

    made = []
    made.append(compose(body, L.FRONT, 'mi5a_carroceria_F', (None, L.PORTAL_F)))
    made.append(compose(glass, L.FRONT, 'mi5a_vidros_F', (None, L.PORTAL_F)))
    made.append(compose(body, L.REAR, 'mi5a_carroceria_R', (L.PORTAL_R, None)))
    made.append(compose(glass, L.REAR, 'mi5a_vidros_R', (L.PORTAL_R, None)))
    made.append(compose(chassis, L.CHASSIS_F, 'mi5a_chassi_F', (None, L.PIVOT - 0.10)))
    made.append(compose(chassis, L.CHASSIS_R, 'mi5a_chassi_R', (L.PIVOT + 0.05, None)))
    # passenger interior: the rigid's goes, the LC3D one comes in
    strip_interior(made[0], LC.Y_CUT, L.PORTAL_F + 0.3)
    strip_interior(made[1], LC.Y_CUT, L.PORTAL_F + 0.3, glass=True)
    strip_interior(made[2], L.PORTAL_R - 0.3, LC.Y_REAR)
    strip_interior(made[3], L.PORTAL_R - 0.3, LC.Y_REAR, glass=True)
    made.append(build_portal('mi5a_quadro_F', L.PORTAL_F - 0.10, L.PORTAL_F, +1))
    made.append(build_portal('mi5a_quadro_R', L.PORTAL_R, L.PORTAL_R + 0.10, -1))
    lc, lc_mats = LC.build(L.PORTAL_F, L.PORTAL_R, L.PIVOT)
    made += [lc[r] for r in ('int_F', 'int_R', 'giro', 'portal_F', 'portal_R', 'sanfona', 'sanfona_int', 'alca')]
    piso = bpy.data.materials['mi5a_lc_piso']
    retexture_floor(made[0], LC.Y_CUT + 0.05, piso, floor_uv_matrix(lc['int_F'], 'mi5a_lc_piso'))
    for ch in (made[4], made[5]):
        clip_chassis(ch, [lc['int_F'], lc['int_R'], lc['giro']])
    made.append(build_rear_sign())
    # rear section: LC3D's right lower skin behind the rear axle; LC3D's wheels on all three axles
    LX.rear_patch(made[2], lc_mats)
    made += LX.wheels(lc_mats)

    if DRY:
        preview(made, DRY)
        return
    export(made, lc_mats)


def preview(made, out):
    os.makedirs(out, exist_ok=True)
    keep = set(o.name for o in made)
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o.name not in keep
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = os.environ.get('ART_SHADING', 'MATERIAL'); sc.display.shading.show_cavity = True
    sc.render.resolution_x = 4400; sc.render.resolution_y = 900
    cd = bpy.data.cameras.new('pc'); cd.type = 'ORTHO'; cd.ortho_scale = 20.0; cd.clip_end = 100
    cam = bpy.data.objects.new('pc', cd); sc.collection.objects.link(cam); sc.camera = cam
    yc = 2.9
    def shot(nm, loc, rot=None, clip=0.1):
        cam.location = Vector(loc)
        if rot is None:
            cam.rotation_euler = (Vector((0, yc, loc[2])) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        else:
            cam.rotation_euler = rot
        cd.clip_start = clip
        sc.render.filepath = os.path.join(out, nm + '.png'); bpy.ops.render.render(write_still=True)
    shot('art_right', (-30, yc, 1.7))
    shot('art_left', (30, yc, 1.7))
    shot('art_top', (0, yc, 30), (0, 0, math.pi / 2))
    shot('art_top_in', (0, yc, 30), (0, 0, math.pi / 2), 30 - 2.6)
    shot('art_right_in', (-30, yc, 1.7), None, 30 - 1.05)
    shot('art_left_in', (30, yc, 1.7), None, 30 - 1.05)
    shot('art_bottom', (0, yc, -30), (math.pi, 0, math.pi / 2))
    # passenger views (glass hidden)
    hide = [h for h in os.environ.get('ART_HIDE', '').split(',') if h]
    for o in made:
        if 'vidros' in o.name or any(o.name.startswith(h) for h in hide):
            o.hide_render = True
    sc.display.shading.color_type = 'TEXTURE'
    sc.render.resolution_x = 1600; sc.render.resolution_y = 900
    cd.type = 'PERSP'; cd.lens = 14; cd.clip_start = 0.05
    for nm, loc, tgt in (('in_front_back', (0.3, -2.6, 2.15), (0.0, 6.0, 1.3)),
                         ('in_mid_back', (0.0, 1.5, 2.15), (0.0, 9.0, 1.2)),
                         ('in_joint_fwd', (0.0, 6.0, 2.15), (0.0, -2.0, 1.2)),
                         ('in_rear_fwd', (0.0, 10.9, 2.3), (0.0, 3.0, 1.3)),
                         ('in_driver_back', (0.6, -4.8, 2.15), (0.0, 2.0, 1.4)),
                         ('in_cut_fwd', (-0.3, -2.0, 2.0), (0.3, -6.0, 1.2)),
                         ('in_front_door', (0.2, -3.4, 2.0), (-1.2, -5.2, 0.6)),
                         ('in_door3', (0.6, 7.4, 1.9), (-1.2, 5.6, 0.6)),
                         ('ext_door3', (-3.6, 5.8, 1.3), (0.0, 5.8, 0.9))):
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(out, nm + '.png'); bpy.ops.render.render(write_still=True)
    log('preview written to', out)


def export(made, lc_mats):
    for o in bpy.data.objects:
        o.select_set(False)
    for o in made:
        o.select_set(True)
    bpy.context.view_layer.objects.active = made[0]
    os.makedirs(OUTS[0], exist_ok=True)
    path = os.path.join(OUTS[0], 'mi5_o500ua.dae')
    bpy.ops.wm.collada_export(filepath=path, selected=True, apply_modifiers=True, triangulate=True,
                              use_texture_copies=False, include_children=False, include_armatures=False)
    mats = {
        'mi5a_quadro': {'baseColorFactor': [0.06, 0.06, 0.065, 1], 'roughnessFactor': 0.55, 'metallicFactor': 0.3},
    }
    js = {}
    for k, st in mats.items():
        js[k] = {'name': k, 'mapTo': k, 'class': 'Material', 'Stages': [dict(st, useAnisotropic=True), {}, {}, {}],
                 'doubleSided': True, 'materialTag0': 'beamng', 'materialTag1': 'vehicle', 'version': 1.5,
                 'dynamicCubemap': True}
    js.update(LC.material_json(lc_mats))
    LX.material_overrides(js)
    log('LC3D textures copied:', LC.copy_textures(lc_mats, OUTS))
    LX.copy_skin(OUTS)
    import shutil
    for o in OUTS:
        os.makedirs(o, exist_ok=True)
        with open(os.path.join(o, 'articulado.materials.json'), 'w', encoding='utf8') as f:
            json.dump(js, f, indent=2)
        if o != OUTS[0]:
            shutil.copyfile(path, os.path.join(o, 'mi5_o500ua.dae'))
    manifest = {o.name: {'vertices': len(o.data.vertices), 'faces': len(o.data.polygons),
                         'materials': [m.name for m in o.data.materials]} for o in made}
    with open(os.path.join(ROOT, 'build', 'articulado_3d.json'), 'w', encoding='utf8') as f:
        json.dump(manifest, f, indent=2)
    log('exported', path, os.path.getsize(path) // 1e6, 'MB')


main()
