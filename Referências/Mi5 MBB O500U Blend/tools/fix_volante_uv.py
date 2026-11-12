# One-off fix applied to build/MilleniumV_BeamNG.blend on 2026-10-12, then re-exported:
#   blender -b build/MilleniumV_BeamNG.blend --python tools/fix_volante_uv.py [-- --dry <preview dir>]
# The modelled steering wheel is the 4-spoke Mercedes bus wheel with button pods, but OMSI's volante_e5.png is aliased
# to volante-mb.dds, a photo of the 3-spoke Atego/OF wheel shot with the dashboard and pedals behind it. Its planar UVs
# put the floor's checker plate on the lower right spoke and the dark background on the pods. The wheel is re-projected
# flat along its axis (driver view) and a texture is painted for its own parts: grained rim, satin spokes and pods,
# horn pad, buttons, cavity shading from the depth buffer, and the chrome star cut out of the photo on the hub emblem.
import bpy, bmesh, math, shutil, sys
import numpy as np
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ACTIVE = next(p for p in ROOT.parents if (p / 'vehicles/mi5_o500u').is_dir()) / 'vehicles/mi5_o500u'  # mi_v2 (projeto em Referencias/ desde 2026-11-08)
MOD = ROOT / 'mod/vehicles/mi5_o500u'
TEX = 2048
NAME = 'volante_mi5.color.png'
PHOTO = ACTIVE / 'textures/volante-mb.color.png'
S = 4800.0  # px per metre; the 0.204 m rim lands 979 px from the centre
# The driver looks down local -Z (the object's -20.5 deg X tilt leans +Z towards the seat) with screen up = local -Y
# and screen right = local -X; the emblem sits on the +Z face.
def to_px(x, y): return TEX / 2 - S * x, TEX / 2 + S * y  # column, row from the top
EMBLEM_C = (0.0, 0.013)   # hub emblem centre, m: flat chrome face r 0.022 inside a raised bezel r 0.032
EMBLEM_R, BEZEL_R = 0.022, 0.034
STAR = (1029.3, 1007.1)   # photo px of the chrome ring centre (circle fit, band r 96-108)
STAR_R = 110.0            # photo px of the ring's outer edge -> EMBLEM_R
STAR_ROT = 8.5            # the photographed star arms sit at 7/131/248 deg clockwise from 12 o'clock
RIM, FRAME, PAD, BUTTON, BEZEL, EMBLEM = range(6)
# Faces nearly edge-on to the projection (spoke and pod side walls) would smear the painted seams into stripes;
# they collapse onto a plain swatch of their part's colour in the empty top-left corner instead.
FLAT, FLAT_PX = 0.35, (40, 40)
# sRGB base colour and grain amplitudes (fine, coarse, mottling)
LOOK = {RIM: ((40, 41, 44), (5, 4, 2)), FRAME: ((36, 37, 39), (2.5, 1, 1.5)), PAD: ((44, 45, 47), (3, 2.5, 1.5)),
        BUTTON: ((28, 28, 30), (1.5, 0, 0.5)), BEZEL: ((22, 22, 24), (1, 0, 0)), EMBLEM: ((22, 22, 24), (0, 0, 0))}

def classify(me):
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    seen, comps = set(), []
    for f in bm.faces:
        if f.index in seen: continue
        stack, comp = [f], []; seen.add(f.index)
        while stack:
            g = stack.pop(); comp.append(g.index)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); stack.append(h)
        comps.append(comp)
    label = np.full(len(me.polygons), FRAME, np.int32); info = []
    for comp in comps:
        vs = np.array([me.vertices[v].co[:] for i in comp for v in me.polygons[i].vertices])
        r = np.hypot(vs[:, 0], vs[:, 1]); er = np.hypot(vs[:, 0] - EMBLEM_C[0], vs[:, 1] - EMBLEM_C[1])
        area = sum(me.polygons[i].area for i in comp)
        if er.max() <= EMBLEM_R + 0.001: lab = EMBLEM
        elif er.max() <= BEZEL_R: lab = BEZEL
        elif r.max() > 0.2: lab = RIM
        elif np.abs(vs[:, 0]).min() > 0.095 and vs[:, 2].min() > 0.04 and area < 0.002: lab = BUTTON
        else: lab = FRAME
        info.append((comp, lab, r.min(), area))
    pad = max((c for c in info if c[1] == FRAME and c[2] < 0.03), key=lambda c: c[3])  # horn pad around the emblem
    for comp, lab, _, _ in info:
        label[comp] = PAD if comp is pad[0] else lab
    bm.free()
    print('volante parts', {n: int((label == k).sum()) for k, n in enumerate(('rim', 'frame', 'pad', 'button', 'bezel', 'emblem'))})
    return label

def raster(me, label):
    co = np.array([v.co[:] for v in me.vertices]); cx, cy = to_px(co[:, 0], co[:, 1])
    nz_poly = np.array([abs(p.normal.z) for p in me.polygons])
    zbuf = np.full((TEX, TEX), -1.0); pid = np.full((TEX, TEX), -1, np.int32); nz = np.zeros((TEX, TEX))
    me.calc_loop_triangles()
    for t in me.loop_triangles:
        idx = list(t.vertices); xs, ys, zs = cx[idx], cy[idx], co[idx, 2]
        x0, x1 = max(int(xs.min()), 0), min(int(xs.max()) + 1, TEX - 1)
        y0, y1 = max(int(ys.min()), 0), min(int(ys.max()) + 1, TEX - 1)
        d = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
        if abs(d) < 1e-9 or x1 < x0 or y1 < y0: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        w0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / d
        w1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / d
        w2 = 1 - w0 - w1; z = w0 * zs[0] + w1 * zs[1] + w2 * zs[2]
        sl = np.s_[y0:y1 + 1, x0:x1 + 1]
        upd = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6) & (z > zbuf[sl])
        zbuf[sl][upd] = z[upd]; pid[sl][upd] = label[t.polygon_index]; nz[sl][upd] = nz_poly[t.polygon_index]
    return zbuf, pid, nz

def blur(a, sigma):
    fy = np.fft.fftfreq(a.shape[0])[:, None]; fx = np.fft.rfftfreq(a.shape[1])[None, :]
    return np.fft.irfft2(np.fft.rfft2(a) * np.exp(-2 * (math.pi * sigma) ** 2 * (fx ** 2 + fy ** 2)), a.shape)

def sample(img, x, y):  # bilinear, img rows from the top
    x = np.clip(x, 0, img.shape[1] - 1.001); y = np.clip(y, 0, img.shape[0] - 1.001)
    x0, y0 = x.astype(int), y.astype(int); fx, fy = (x - x0)[..., None], (y - y0)[..., None]
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy)
            + img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy)

def paint(zbuf, pid, nz):
    cov = pid >= 0; rng = np.random.default_rng(7)
    noise = [blur(rng.standard_normal((TEX, TEX)), s) for s in (0.8, 2.5, 25)]
    fine, coarse, mott = (n / n.std() for n in noise)
    coarse = np.abs(coarse) - 0.8  # creased, leather-like grain
    grain_mask = np.clip((nz - 0.3) / 0.4, 0, 1)  # steep walls are stretched by the projection: keep them flat
    out = np.zeros((TEX, TEX, 3))
    for k, (base, (a, b, c)) in LOOK.items():
        m = (pid == k) | (~cov & (k == FRAME))
        out[m] = base
        out[m] += ((a * fine + b * coarse) * grain_mask + c * mott)[m][:, None]
    # cavity: pixels lower than their neighbourhood (feet of the pad, pods, spokes) darken, crests lighten a little
    zf = np.where(cov, zbuf, 0.0); w = cov.astype(float)
    cav = 0
    for s, k in ((4, 90), (16, 35)):
        nb = blur(zf, s) / np.maximum(blur(w, s), 1e-3); cav = cav + k * (nb - zf)
    shade = np.where(cav > 0, 1 - np.clip(cav, 0, 0.5), 1 + np.clip(-cav * 0.5, 0, 0.12))
    # moulding seams between separate parts
    seam = np.zeros_like(cov)
    for sh in ((0, 1), (1, 0)):
        nbp = np.roll(pid, sh, axis=(0, 1)); seam |= (nbp != pid) & cov & (nbp >= 0)
    seam &= (pid != EMBLEM) & (np.roll(pid, (0, 1), (0, 1)) != EMBLEM) & (np.roll(pid, (1, 0), (0, 1)) != EMBLEM)
    shade = np.where(seam, shade * 0.6, shade)
    out *= np.where(cov, shade, 1)[..., None]
    # chrome star from the photo, straightened and scaled so its ring edge meets the emblem face edge
    img = bpy.data.images.load(str(PHOTO), check_existing=True); W = img.size[0]
    photo = np.flipud(np.array(img.pixels[:], np.float32).reshape(W, W, 4))[..., :3] * 255
    ec = np.array(to_px(*EMBLEM_C)); rr = EMBLEM_R * S
    ys, xs = np.nonzero(pid == EMBLEM); dc, dr = xs + 0.5 - ec[0], ys + 0.5 - ec[1]
    t = math.radians(STAR_ROT); k = STAR_R / rr
    px = STAR[0] + k * (dc * math.cos(t) - dr * math.sin(t)); py = STAR[1] + k * (dc * math.sin(t) + dr * math.cos(t))
    a = np.clip((rr - np.hypot(dc, dr)) / 2.0, 0, 1)[:, None]
    star = sample(photo, px, py); grey = star.mean(axis=1, keepdims=True)
    star = grey + 0.35 * (star - grey)  # keep the chrome, drop the photo's green/orange reflections
    out[ys, xs] = a * star + (1 - a) * np.array(LOOK[BEZEL][0])
    for k, (base, _) in LOOK.items():  # flat swatches for the walls, see FLAT
        out[FLAT_PX[1] - 8:FLAT_PX[1] + 8, FLAT_PX[0] + 32 * k - 8:FLAT_PX[0] + 32 * k + 8] = base
    return np.clip(out, 0, 255)

def save_png(rgb, path):
    im = bpy.data.images.new('volante_paint', TEX, TEX, alpha=False)
    px = np.ones((TEX, TEX, 4), np.float32); px[..., :3] = np.flipud(rgb) / 255
    im.pixels[:] = px.ravel(); im.filepath_raw = str(path); im.file_format = 'PNG'; im.save()
    bpy.data.images.remove(im)

o = bpy.data.objects['mi5_volante']; me = o.data
label = classify(me)
rgb = paint(*raster(me, label))
uv = me.uv_layers['UVMap']
for p in me.polygons:
    for li in p.loop_indices:
        if abs(p.normal.z) < FLAT:
            col, row = FLAT_PX[0] + 32 * label[p.index], FLAT_PX[1]
        else:
            col, row = to_px(*me.vertices[me.loops[li].vertex_index].co[:2])
        uv.data[li].uv = (col / TEX, 1 - row / TEX)

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
dry = args[1] if args[:1] == ['--dry'] else None
tex_path = Path(dry) / NAME if dry else ACTIVE / 'textures' / NAME
save_png(rgb, tex_path)
img = bpy.data.images.load(str(tex_path), check_existing=True)
for m in me.materials:
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE': n.image = img

if dry:
    from mathutils import Vector, Matrix
    sc = bpy.context.scene
    for ob in list(bpy.data.objects):
        if ob is not o: bpy.data.objects.remove(ob)
    o.rotation_euler = (0, 0, 0); o.location = (0, 0, 0)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x = sc.render.resolution_y = 1000
    sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'
    for tag, loc, ortho in (('drv', (0, 0, 2), 0.45), ('persp', (0.35, 0.6, 0.7), 0), ('seat', (0.05, 0.25, 0.75), 0)):
        cam.data.type = 'ORTHO' if ortho else 'PERSP'; cam.data.ortho_scale = ortho or 1
        fwd = (-Vector(loc)).normalized(); right = fwd.cross(Vector((0, -1, 0))).normalized(); up = right.cross(fwd)
        M = Matrix.Identity(4)
        for i in range(3): M[i][0], M[i][1], M[i][2], M[i][3] = right[i], up[i], -fwd[i], loc[i]
        cam.matrix_world = M
        sc.render.filepath = f'{dry}/volante_{tag}.png'; bpy.ops.render.render(write_still=True)
    raise SystemExit

shutil.copy2(tex_path, MOD / 'textures' / NAME)
for d in (ACTIVE, MOD):
    f = d / 'main.materials.json'; s = f.read_text(encoding='utf8')
    f.write_text(s.replace('/textures/volante-mb.color.png', '/textures/' + NAME), encoding='utf8')
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.data.objects:
    if ob.type == 'MESH': ob.select_set(True)
dae = ACTIVE / 'mi5_o500u.dae'
bpy.ops.wm.collada_export(filepath=str(dae), selected=True, apply_modifiers=True, triangulate=True,
                          use_texture_copies=False, include_children=False, include_armatures=False)
shutil.copy2(dae, MOD / 'mi5_o500u.dae')
bpy.ops.wm.save_mainfile()
print('EXPORTED', dae)
