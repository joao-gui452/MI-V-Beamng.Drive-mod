"""Passenger interior of the articulated Millenium V taken from the LC3D articulated model.

Used by gen_art_3d.py (Blender 4.5).  The LC3D edit file (a Proton Bus model, material name ==
texture file name) is appended into the running session; its interior is cut out loose part by
loose part and converted to JBeam coordinates:

    x = -x_model,  y = 2.85 - y_model,  z = z_model + DZ

DZ puts the LC3D floor and ceiling on the rigid miV's (floor 0.46 -> 0.61, ceiling 3.10 -> 3.25,
rear platform 1.56 -> 1.71); its doors, wheels and joint already match art_layout.py.

What is taken: floors, wheel podiums, steps, seats, stanchions and handrails, partitions,
turnstile, the joint (turntable plate, inner and outer bellows, end-frame linings, the handrail
at the pivot).  What stays from the rigid bus: exterior, walls with their linings, ceiling (with
the cabin lights driven by the cabine system), cockpit and the front door area (y < Y_CUT).
"""
import bpy, bmesh, os, re, glob, math, shutil
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
MODROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
LC3D_DIR = os.path.join(MODROOT, 'Arquivo de edição - Millennium V Natalino by LC3D')
LC3D_BLEND = os.path.join(LC3D_DIR, 'Arquivo de edição - Millennium V Natalino by LC3D.blend')
TEX_DIR = os.path.join(LC3D_DIR, 'Texturas')

DZ = 0.071 + 0.155
Y_CUT = -4.45            # cockpit / front door area stays the rigid's
Y_REAR = 11.55           # the rear wall and its fittings stay the rigid's
# visible collections of the edit file (9 = colliders, 2 = wet windows, 5 = wheels, 16-20 hidden)
COLLS = ['Collection 1', 'Collection 3', 'Collection 4', 'Collection 6', 'Collection 7', 'Collection 8',
         'Collection 10', 'Collection 11', 'Collection 12', 'Collection 14', 'Collection 15']

DROP_NAME = ('sombra', 'meshcollider', '_emissive', 'door_', 'door1', 'door2', 'door3', '_skin', 'wheel',
             'suspens', 'wipers', 'mirror', '_driver_window', 'lameiros', 'placa', 'faixa_mercedes',
             'logo_caio', '_tex_low_beam', '_tex_high', '_tex_electric', '_tex_brake', '_tex_reverse',
             '_tex_left', '_tex_right', '_tex_light', '_ref003', '_ref001_', 'sunshade', 'luzes das portas',
             'fundo letreiro', '_anim002_on_', 'display', 'disque181', '_t1_luzes_')
DROP_MAT = ('chuva', 'vidroescuro', 'vidro color', 'vidro.png', 'mascara', 'base cor', 'shadow', 'roda ',
            '295', 'material.002', 'capelam5', 'grade.png', 'mercedes-benz', 'placa cr3d', 'adesivos_volvo')
FLOOR_MAT = ('piso', 'assoalho')
# joint pieces: object name -> role
JOINT = {'mesh_198.010': 'giro', 'mesh_198.060': 'giro',
         'mesh_198.082': 'portal_F', 'mesh_198.079': 'portal_F',
         '_t1_.008': 'portal_R', '_t1_.005': 'portal_R', '_t1_suporte_lixeiras_': 'R',
         'Sem título.002': 'sanfona_int', 'articulação.002': 'sanfona',
         'mesh_198.163': 'alca', 'mesh_198.164': 'alca', 'mesh_198.022': 'alca',
         '_t1_.009': None, '_t1_.007': None}
# y spans of the bellows in the model (after conversion) and where they go
SANFONA_SRC = {'sanfona': (3.73, 4.97), 'sanfona_int': (3.74, 4.86)}


def log(*a):
    print('[lc3d]', *a, flush=True)


# ---------------------------------------------------------------- materials
def tex_files():
    return {os.path.basename(f).lower(): f for f in glob.glob(os.path.join(TEX_DIR, '*'))}


def tex_for(matname, files):
    n = re.sub(r'(\.\d{3})+$', '', matname).lower()
    best = None
    for fn, path in files.items():
        stem = os.path.splitext(fn)[0]
        if n.endswith(fn) or n.endswith(stem) or n == stem:
            if best is None or len(fn) > len(best[0]):
                best = (fn, path)
    return best[1] if best else None


def slug(s):
    s = re.sub(r'(\.\d{3})+$', '', s)
    s = os.path.splitext(s)[0] if s.lower().endswith(('.png', '.dds', '.tga')) else s
    s = s.encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '_', s).strip('_') or 'x'


class Mats:
    """LC3D material -> output material 'mi5a_lc_<texture>' (one per texture or solid colour)."""

    def __init__(self):
        self.files = tex_files()
        self.out = {}        # out name -> dict(material, tex, color, kind)
        self.map = {}        # source material name -> out name

    def get(self, m):
        if m is None:
            return self.get_named('mi5a_lc_cinza', None, (0.35, 0.35, 0.35))
        if m.name in self.map:
            return self.out[self.map[m.name]]['material']
        tex = tex_for(m.name, self.files)
        if tex:
            name = 'mi5a_lc_' + slug(os.path.basename(tex))
        else:
            # untextured: one material per colour ('Materiais', 'Materiais.001'... differ in colour)
            name = 'mi5a_lc_cor_%02x%02x%02x' % tuple(int(round(min(max(c, 0), 1) * 255)) for c in m.diffuse_color[:3])
        self.map[m.name] = name
        return self.get_named(name, tex, tuple(m.diffuse_color[:3]))

    def get_named(self, name, tex, color):
        if name not in self.out:
            mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
            mat.diffuse_color = (*color, 1)
            kind = 'opaque'
            low = (tex or name).lower()
            if 'vidro' in low:
                kind = 'glass'
            elif tex and has_alpha(tex):
                kind = 'alpha'
            if tex:
                mat.use_nodes = True
                nt = mat.node_tree
                bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                ti = nt.nodes.new('ShaderNodeTexImage')
                ti.image = bpy.data.images.load(tex, check_existing=True)
                if bsdf:
                    nt.links.new(ti.outputs['Color'], bsdf.inputs['Base Color'])
                nt.nodes.active = ti
            self.out[name] = {'material': mat, 'tex': tex, 'color': color, 'kind': kind}
        return self.out[name]['material']


def has_alpha(path):
    with open(path, 'rb') as f:
        head = f.read(32)
    if head[:8] != b'\x89PNG\r\n\x1a\n' or head[25] not in (4, 6):
        return False
    im = bpy.data.images.load(path, check_existing=True)
    px = np.empty(len(im.pixels), dtype=np.float32)
    im.pixels.foreach_get(px)
    a = px[3::4]
    return bool((a < 0.5).mean() > 0.002)


# ---------------------------------------------------------------- loading
def append_lc3d():
    with bpy.data.libraries.load(LC3D_BLEND, link=False) as (src, dst):
        dst.collections = [c for c in src.collections if c in COLLS]
    root = bpy.data.collections.new('lc3d_tmp')
    bpy.context.scene.collection.children.link(root)
    objs = set()
    for c in dst.collections:
        if c is None:
            continue
        root.children.link(c)
        objs |= set(c.all_objects)
    T = Matrix.Translation((0, 2.85, DZ)) @ Matrix.Rotation(math.pi, 4, 'Z')
    roots = set()
    for o in objs:
        r = o
        while r.parent is not None:
            r = r.parent
        roots.add(r)
    for r in roots:
        if r.name not in bpy.context.scene.objects:
            root.objects.link(r)          # parent empties outside the visible collections
        # matrix_world of a freshly appended object is stale (identity) until evaluated
        r.matrix_world = T @ r.matrix_basis
    bpy.context.view_layer.update()
    log('appended', len(objs), 'objects from', len([c for c in dst.collections if c]), 'collections')
    return root, sorted(objs, key=lambda o: o.name)


def obj_ok(o, names):
    if o.type != 'MESH' or o.hide_render:
        return False
    n = o.name.lower()
    if any(k in n for k in DROP_NAME):
        return False
    if '_on_' in o.name and o.name.replace('_on_', '_off_') in names:
        return False
    return True


# ---------------------------------------------------------------- classification
def classify(lo, hi, cen, mats):
    ext = hi - lo
    ax = max(abs(lo[0]), abs(hi[0]))
    floor = any(any(k in m for k in FLOOR_MAT) for m in mats)
    if cen[1] < Y_CUT and hi[1] < Y_CUT + 0.05:
        return 'cockpit'
    if cen[1] > Y_REAR:
        return 'rear'
    if ax > (1.235 if floor else 1.212):
        return 'exterior'
    if hi[2] < 0.50:
        return 'under'
    if min(abs(lo[0]), abs(hi[0])) > 1.12 and lo[0] * hi[0] > 0 and (ext[1] > 0.30 or ext[2] > 0.40):
        return 'wall'
    if lo[2] > 2.78:
        return 'ceiling'
    if any(any(k in m for k in DROP_MAT) for m in mats):
        return 'material'
    return 'keep'


def loose_groups(bm):
    bm.verts.ensure_lookup_table()
    n = len(bm.verts)
    parent = np.arange(n)

    def find(a):
        r = a
        while parent[r] != r:
            r = parent[r]
        while parent[a] != r:
            parent[a], a = r, parent[a]
        return r
    for e in bm.edges:
        a, b = find(e.verts[0].index), find(e.verts[1].index)
        if a != b:
            parent[a] = b
    root = [find(i) for i in range(n)]
    groups = {}
    for f in bm.faces:
        groups.setdefault(root[f.verts[0].index], []).append(f)
    return groups.values()


def single_uv(bm, name):
    """Keep only the render UV map, renamed 'UVMap' (merged meshes otherwise keep one layer per
    source name and every other part reads zeros from it)."""
    layers = bm.loops.layers.uv

    def copy(a, b):
        la, lb = layers[a], layers[b]
        for f in bm.faces:
            for lp in f.loops:
                lp[lb].uv = lp[la].uv
    if not len(layers):
        layers.new('UVMap')
        return
    src = name if name in layers.keys() else layers.keys()[0]
    if src != 'UVMap':
        layers.new('uv_tmp'); copy(src, 'uv_tmp')
        for k in [k for k in layers.keys() if k != 'uv_tmp']:
            layers.remove(layers[k])
        layers.new('UVMap'); copy('uv_tmp', 'UVMap')
        layers.remove(layers['uv_tmp'])
    for k in [k for k in layers.keys() if k != 'UVMap']:
        layers.remove(layers[k])


def remap_y(bm, src, dst):
    k = (dst[1] - dst[0]) / (src[1] - src[0])
    for v in bm.verts:
        v.co.y = dst[0] + (v.co.y - src[0]) * k


def build(portal_f, portal_r, pivot):
    """-> {role: object}: int_F, int_R, giro, portal_F, portal_R, sanfona, sanfona_int, alca."""
    root, objs = append_lc3d()
    names = {o.name for o in objs}
    mats = Mats()
    roles = ('int_F', 'int_R', 'giro', 'portal_F', 'portal_R', 'sanfona', 'sanfona_int', 'alca')
    out = {r: bmesh.new() for r in roles}
    out_mats = {r: [] for r in roles}
    stats = {}
    dg = bpy.context.evaluated_depsgraph_get()
    dst_bel = {'sanfona': (portal_f - 0.02, portal_r + 0.02), 'sanfona_int': (portal_f + 0.01, portal_r - 0.07)}
    for o in objs:
        if not obj_ok(o, names):
            continue
        jrole = JOINT.get(o.name, 'none')
        if jrole is None:
            continue
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        uvname = next((u.name for u in me.uv_layers if u.active_render), me.uv_layers[0].name if me.uv_layers else None)
        bm = bmesh.new(); bm.from_mesh(me)
        ev.to_mesh_clear()
        single_uv(bm, uvname)
        bm.transform(o.matrix_world)
        if o.matrix_world.determinant() < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        srcm = list(o.data.materials) or [None]
        mnames = [(m.name.lower() if m else '') for m in srcm]
        if jrole in SANFONA_SRC:
            remap_y(bm, SANFONA_SRC[jrole], dst_bel[jrole])
        # straddling the cockpit cut: keep the passenger side only
        if jrole == 'none':
            cut_cockpit(bm)
        bm.faces.index_update()
        sel = {}
        for faces in loose_groups(bm):
            vs = {v for f in faces for v in f.verts}
            pts = np.array([v.co[:] for v in vs])
            lo, hi, cen = pts.min(0), pts.max(0), pts.mean(0)
            fm = list({mnames[min(f.material_index, len(mnames) - 1)] for f in faces})
            if jrole != 'none':
                c = 'keep'
                role = jrole if jrole != 'R' else 'int_R'
            else:
                c = classify(lo, hi, cen, fm)
                role = ('int_F' if cen[1] < pivot else 'int_R') if c == 'keep' else None
            stats.setdefault(c, 0)
            stats[c] += len(faces)
            for f in faces:
                sel[f] = role
        for role in roles:
            fs = [f for f, r in sel.items() if r == role]
            if not fs:
                continue
            sub = bm.copy()
            keep_idx = {f.index for f in fs}
            sub.faces.ensure_lookup_table()
            bmesh.ops.delete(sub, geom=[f for f in sub.faces if f.index not in keep_idx], context='FACES')
            # material slots of the output object
            ol = out_mats[role]
            remap = []
            for m in srcm:
                om = mats.get(m)
                if om not in ol:
                    ol.append(om)
                remap.append(ol.index(om))
            for f in sub.faces:
                f.material_index = remap[min(f.material_index, len(remap) - 1)]
            tmp = bpy.data.meshes.new('tmp'); sub.to_mesh(tmp); sub.free()
            out[role].from_mesh(tmp)
            bpy.data.meshes.remove(tmp)
        bm.free()
    log('faces by class', stats)
    result = {}
    names_out = {'int_F': 'mi5a_interior_F', 'int_R': 'mi5a_interior_R', 'giro': 'mi5a_giratorio_F',
                 'portal_F': 'mi5a_portal_int_F', 'portal_R': 'mi5a_portal_int_R', 'sanfona': 'mi5a_sanfona',
                 'sanfona_int': 'mi5a_sanfona_int', 'alca': 'mi5a_alca_junta'}
    for role, b in out.items():
        nm = names_out[role]
        me = bpy.data.meshes.new(nm); b.to_mesh(me); b.free()
        for m in out_mats[role]:
            me.materials.append(m)
        ob = bpy.data.objects.new(nm, me)
        bpy.context.scene.collection.objects.link(ob)
        result[role] = ob
        log(nm, len(me.polygons), 'faces', [m.name for m in out_mats[role]])
    # the appended source is not needed any more
    for c in list(root.children_recursive) + [root]:
        for o in list(c.objects):
            bpy.data.objects.remove(o)
    for c in list(root.children_recursive):
        bpy.data.collections.remove(c)
    bpy.data.collections.remove(root)
    return result, mats


def cut_cockpit(bm):
    """Split faces crossing y = Y_CUT and disconnect the two sides."""
    if not any(v.co.y < Y_CUT for v in bm.verts) or not any(v.co.y > Y_CUT for v in bm.verts):
        return
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    r = bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=(0, Y_CUT, 0), plane_no=(0, 1, 0))
    cut = [e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
    if cut:
        bmesh.ops.split_edges(bm, edges=cut)


# ---------------------------------------------------------------- export helpers
def material_json(mats, tex_rel='/vehicles/mi5_o500u/textures/lc3d/'):
    js = {}
    for name, d in mats.out.items():
        st = {'baseColorFactor': [1, 1, 1, 1] if d['tex'] else [*d['color'], 1], 'roughnessFactor': 0.7,
              'metallicFactor': 0, 'useAnisotropic': True}
        if d['tex']:
            st['baseColorMap'] = tex_rel + slug(os.path.basename(d['tex'])) + '.color.png'
        entry = {'name': name, 'mapTo': name, 'class': 'Material', 'Stages': [st, {}, {}, {}],
                 'doubleSided': True, 'materialTag0': 'beamng', 'materialTag1': 'vehicle', 'version': 1.5,
                 'dynamicCubemap': True}
        low = name.lower()
        if 'millennium_base' in low or 'cromado' in low:
            st['roughnessFactor'] = 0.45
        if d['kind'] == 'alpha':
            entry['alphaTest'] = True; entry['alphaRef'] = 100
        elif d['kind'] == 'glass':
            entry['translucent'] = True; entry['translucentBlendOp'] = 'PreMulAlpha'
            st['opacityFactor'] = 0.35; st['roughnessFactor'] = 0.1
            # The clear acrylic partitions (black texture, alpha 0.36) are closed solids ~5 mm thick:
            # double-sided, the stacked translucent faces rendered as black speckle ("acrílicos estranhos",
            # 2026-11-10), like the rigid's window glass.  The frosted ones (vidro_fosco) stay double-sided:
            # both layers are what makes them read white, and they never speckled.
            if 'vidroclaro' in low:
                entry['doubleSided'] = False
        js[name] = entry
    return js


def pot(n):
    """Power-of-two size for BeamNG's texture cooker (rounded up, 16..2048)."""
    p = 16
    while p < n and p < 2048:
        p *= 2
    return p


def copy_textures(mats, dirs):
    """Copy the used LC3D textures as <name>.color.png; sizes that are not powers of two (the
    cooker refuses them) are resampled, UVs being normalised they still fit."""
    n = 0
    for d in dirs:
        td = os.path.join(d, 'textures', 'lc3d')
        os.makedirs(td, exist_ok=True)
        for name, m in mats.out.items():
            if not m['tex']:
                continue
            dst = os.path.join(td, slug(os.path.basename(m['tex'])) + '.color.png')
            im = bpy.data.images.load(m['tex'], check_existing=False)
            w, h = im.size
            if (pot(w), pot(h)) == (w, h) and m['tex'].lower().endswith('.png'):
                shutil.copyfile(m['tex'], dst)
            else:
                im.scale(pot(w), pot(h))
                im.filepath_raw = dst; im.file_format = 'PNG'; im.save()
                log('texture resized', os.path.basename(m['tex']), (w, h), '->', (pot(w), pot(h)))
            bpy.data.images.remove(im)
            n += 1
    return n
