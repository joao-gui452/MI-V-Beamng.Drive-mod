# Generates the instrument-cluster texture that replaces the missing OMSI InstrumentalEuroVI_OFF.png.
# Run with the source model open:
#   blender -b Mi5O500UAtt_UVcorrigido.blend --python tools/gen_painel_texture.py
# The dial artwork is drawn in the plane of the cluster (dials centred on the needle pivots, scales matching the
# prop coefficients in the JBeam) and projected onto the UVs of every object that used the OMSI texture.
import bpy, bmesh, math, sys
import numpy as np
from pathlib import Path
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parent.parent
TARGETS = [ROOT / 'mod/vehicles/mi5_o500u/textures', ROOT.parent / 'vehicles/mi5_o500u/textures']
BUILD = ROOT / 'build'
ART_ONLY = '--art-only' in sys.argv
R = Matrix.Diagonal((-1, -1, 1, 1))  # source model -> BeamNG coordinates, as in export_model.py
FACE_OBJS = ['zzzPainel_instrumentos', 'PN_FarolBaixo', 'PN_Bateria', 'PN_ArBaixo', 'PN_Retarder']
WINDOW_OBJS = ['PN_Bateria', 'PN_ArBaixo', 'PN_Retarder']  # telltale and LCD windows, lit only in OMSI
TEX = 4096
ART_MM = 0.06  # artwork resolution, mm per pixel
# Degrees per unit of each prop in mi5_o500u.jbeam (wheelspeed in m/s, airpressure in kPa).
GAUGES = {
    'vel': {'obj': 'PN_PonteiroVEL', 'coef': -6 / 3.6},  # per km/h
    'rpm': {'obj': 'PN_PonteiroRPM', 'coef': -0.065},
    'gas': {'obj': 'PN_PonteiroGAS', 'coef': -80},
    'ar': {'obj': 'PN_PonteiroAR', 'coef': -16},  # per bar
}
# role: (colour, glow colour) as sRGB hex; glow is the emissive map used with the headlights on.
ROLES = {
    'bg': ('1d1e21', '000000'), 'rim': ('2b2c30', '000000'),
    'dial': ('0b0b0c', '050505'), 'ring': ('a4a8ae', '000000'),
    'window': ('090a0a', '000000'), 'winborder': ('3a3c40', '000000'),
    'mark': ('f2f2f2', 'f4f4f4'), 'label': ('c9cbce', 'd8d8d8'),
    'red': ('e2261c', 'ff2a1a'), 'green': ('1fb24c', '22d455'), 'yellow': ('f0c018', 'ffd21c'),
}

def srgb(hexstr):
    return [int(hexstr[i:i + 2], 16) / 255 for i in (0, 2, 4)]

def to_linear(c):
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]

# ---- cluster frame ------------------------------------------------------------------------------------------
face = bpy.data.objects['zzzPainel_instrumentos']
N = np.array(tuple(((R @ face.matrix_world).to_3x3() @ Vector((0, 0, 1))).normalized()))
if N[1] < 0: N = -N  # towards the driver (+Y is rearwards)
E1 = np.array([-1.0, 0, 0])  # driver's right
E2 = np.cross(N, E1)  # up along the dial face
piv = {k: np.array(tuple(R @ bpy.data.objects[g['obj']].matrix_world.translation)) for k, g in GAUGES.items()}
O = (piv['vel'] + piv['rpm']) / 2

def plane(P):
    Q = np.asarray(P) - O
    return np.stack([Q @ E1, Q @ E2, Q @ N], -1)

def world_tris(name):
    o = bpy.data.objects[name]; me = o.data; me.calc_loop_triangles(); uv = me.uv_layers[0].data
    M = R @ o.matrix_world
    V = np.array([tuple(M @ v.co) for v in me.vertices])
    P = np.array([V[list(t.vertices)] for t in me.loop_triangles])
    U = np.array([[tuple(uv[l].uv) for l in t.loops] for t in me.loop_triangles])
    return P, U

for k, g in GAUGES.items():
    o = bpy.data.objects[g['obj']]
    V = plane([tuple(R @ o.matrix_world @ v.co) for v in o.data.vertices])
    c = plane(piv[k][None])[0]
    d = V[:, :2] - c[:2]; r = np.linalg.norm(d, axis=1); tip = d[r.argmax()]
    g['c'] = c[:2]; g['len'] = r.max(); g['a0'] = math.degrees(math.atan2(tip[1], tip[0]))
# Dial faces (PN_FarolBaixo): each dial is a separate mesh island, a circle cut flat at the bottom.
def islands(name):
    o = bpy.data.objects[name]; me = o.data; me.calc_loop_triangles()
    parent = list(range(len(me.vertices)))
    def find(i):
        while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for t in me.loop_triangles:
        a, b, c = (find(i) for i in t.vertices); parent[b] = a; parent[find(c)] = a
    V = plane([tuple(R @ o.matrix_world @ v.co) for v in me.vertices])[:, :2]
    groups = {}
    for t in me.loop_triangles: groups.setdefault(find(t.vertices[0]), []).append(list(t.vertices))
    return [(V[np.unique(np.array(tris))], V[np.array(tris)]) for tris in groups.values()]

def contains(tris, p):
    for a, b, c in tris:
        d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-12: continue
        l1 = ((b[1] - c[1]) * (p[0] - c[0]) + (c[0] - b[0]) * (p[1] - c[1])) / d
        l2 = ((c[1] - a[1]) * (p[0] - c[0]) + (a[0] - c[0]) * (p[1] - c[1])) / d
        if l1 >= 0 and l2 >= 0 and l1 + l2 <= 1: return True
    return False

dial_islands = islands('PN_FarolBaixo')
for k, g in GAUGES.items():
    pts = next(v for v, t in dial_islands if contains(t, g['c'])) - g['c']
    g['R'] = float(np.linalg.norm(pts, axis=1).max()); g['chord'] = float(pts[:, 1].min())
    print('GAUGE', k, 'centre', g['c'].round(4), 'needle', round(g['len'], 4), 'rest', round(g['a0'], 1),
          'dial R', round(g['R'], 4), 'chord', round(g['chord'], 4))

# ---- artwork scene ------------------------------------------------------------------------------------------
scn = bpy.data.scenes.new('painel_art')
col = scn.collection
mats = {}
for role, (c, _) in ROLES.items():
    m = bpy.data.materials.new('art_' + role); m.diffuse_color = to_linear(srgb(c)) + [1]; mats[role] = m

def add_mesh(verts, faces, z, role):
    me = bpy.data.meshes.new('art'); me.from_pydata([(x, y, z) for x, y in verts], [], faces)
    me.materials.append(mats[role]); ob = bpy.data.objects.new('art', me); col.objects.link(ob)

def poly(points, z, role):  # convex polygon
    add_mesh(points, [list(range(len(points)))], z, role)

def rect(x0, y0, x1, y1, z, role):
    poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z, role)

def arc_band(c, r0, r1, a0, a1, z, role):
    n = max(2, int(abs(a1 - a0) / 1.5) + 1)
    angs = np.radians(np.linspace(a0, a1, n))
    verts = [(c[0] + r * math.cos(a), c[1] + r * math.sin(a)) for a in angs for r in (r0, r1)]
    add_mesh(verts, [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(n - 1)], z, role)

def tick(c, a, r0, r1, w, z, role):
    a = math.radians(a); d = np.array([math.cos(a), math.sin(a)]); t = np.array([-d[1], d[0]]) * w / 2
    p0 = np.asarray(c) + d * r0; p1 = np.asarray(c) + d * r1
    poly([tuple(p0 - t), tuple(p1 - t), tuple(p1 + t), tuple(p0 + t)], z, role)

def text(s, x, y, size, z, role, bold=0.035):
    # Bold by stacking shifted copies: offsetting the glyph outline breaks letters with holes (6, 8, 9).
    cu = bpy.data.curves.new('txt', 'FONT'); cu.body = s; cu.size = size
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.materials.append(mats[role])
    for i in range(9):
        a = i * math.pi / 4; r = 0 if i == 8 else size * bold
        ob = bpy.data.objects.new('txt', cu); ob.location = (x + r * math.cos(a), y + r * math.sin(a), z); col.objects.link(ob)

def dial_arc(g):
    s = math.degrees(math.asin(max(-1, min(1, g['chord'] / g['R']))))
    return s, 180 - s  # from the right end of the flat bottom, counter-clockwise over the top

def ang(g, v):
    return g['a0'] + g['coef'] * v

def at(g, a, r):
    return g['c'][0] + r * math.cos(math.radians(a)), g['c'][1] + r * math.sin(math.radians(a))

X0, X1, Y0, Y1 = -0.185, 0.185, -0.075, 0.075
rect(X0, Y0, X1, Y1, 0, 'bg')
# Telltale/LCD windows: dark glass with a thin frame.
for name in WINDOW_OBJS:
    T = plane(world_tris(name)[0].reshape(-1, 3)).reshape(-1, 3, 3)[:, :, :2]
    groups = []  # merge triangles that share a corner
    for tri in T:
        hit = [gi for gi, g in enumerate(groups) if any(np.min(np.linalg.norm(g - p, axis=1)) < 1e-4 for p in tri)]
        merged = np.vstack([tri] + [groups[gi] for gi in hit])
        groups = [g for gi, g in enumerate(groups) if gi not in hit] + [merged]
    for g in groups:
        (x0, y0), (x1, y1) = g.min(0), g.max(0)
        rect(x0 - 0.0006, y0 - 0.0006, x1 + 0.0006, y1 + 0.0006, 0.0004, 'winborder')
        rect(x0, y0, x1, y1, 0.0005, 'window')
for k, g in GAUGES.items():
    a_lo, a_hi = dial_arc(g)
    arc = [at(g, a, g['R']) for a in np.linspace(a_lo, a_hi, 120)]
    poly(arc, 0.001, 'dial')
    arc_band(g['c'], g['R'] - 0.0004, g['R'] + 0.0007, a_lo, a_hi, 0.0012, 'ring')
Z = 0.003
# Speedometer 0-130 km/h (needle sweeps 216.7 degrees).
g = GAUGES['vel']; ro = g['len'] + 0.0004
for v in range(0, 131, 5):
    major = v % 20 == 0; mid = v % 10 == 0
    tick(g['c'], ang(g, v), ro - (0.0090 if major else 0.0070 if mid else 0.0045), ro, 0.0011 if major else 0.0008 if mid else 0.0005, Z, 'mark')
for v in range(0, 121, 20):
    text(str(v), *at(g, ang(g, v), ro - 0.0165), 0.0068, Z, 'mark')
text('km/h', g['c'][0], g['c'][1] - 0.0090, 0.0040, Z, 'label', 0.03)
# Tachometer 0-3000 rpm: economy band and red line above the 2400 rpm governor.
g = GAUGES['rpm']; ro = g['len'] + 0.0004
arc_band(g['c'], ro + 0.0006, ro + 0.0026, ang(g, 1100), ang(g, 1700), 0.002, 'green')
arc_band(g['c'], ro + 0.0006, ro + 0.0026, ang(g, 2400), ang(g, 3000), 0.002, 'red')
for v in range(0, 3001, 100):
    major = v % 500 == 0
    role = 'red' if v > 2400 else 'mark'
    tick(g['c'], ang(g, v), ro - (0.0090 if major else 0.0050), ro, 0.0011 if major else 0.0006, Z, role)
for v in range(0, 31, 5):
    text(str(v), *at(g, ang(g, v * 100), ro - 0.0165), 0.0068, Z, 'red' if v * 100 > 2400 else 'mark')
text('x100 1/min', g['c'][0], g['c'][1] - 0.0090, 0.0034, Z, 'label', 0.03)
# Fuel 0-1: scale on the left edge; the AdBlue bar segments are separate meshes in the middle of this dial.
g = GAUGES['gas']; ro = g['len'] + 0.0003
arc_band(g['c'], ro - 0.0030, ro, ang(g, 0), ang(g, 0.12), 0.002, 'red')
for v in (0, 0.25, 0.5, 0.75, 1):
    major = v in (0, 0.5, 1)
    tick(g['c'], ang(g, v), ro - (0.0055 if major else 0.0035), ro, 0.0009 if major else 0.0006, Z, 'red' if v == 0 else 'mark')
text('0', *at(g, ang(g, 0) + 4, ro - 0.0100), 0.0040, Z, 'red')
px, py = g['c'][0] + 0.0205, g['c'][1]  # fuel pump pictogram
rect(px - 0.0016, py - 0.0024, px + 0.0010, py + 0.0022, Z, 'mark')
rect(px - 0.0011, py + 0.0004, px + 0.0005, py + 0.0016, Z + 0.0001, 'dial')
rect(px - 0.0022, py - 0.0030, px + 0.0016, py - 0.0024, Z, 'mark')
rect(px + 0.0010, py + 0.0010, px + 0.0019, py + 0.0016, Z, 'mark')
rect(px + 0.0016, py - 0.0016, px + 0.0021, py + 0.0016, Z, 'mark')
# Air pressure 0-10 bar, red below 5.5 bar.
g = GAUGES['ar']; ro = g['len'] + 0.0003
arc_band(g['c'], ro - 0.0030, ro, ang(g, 0), ang(g, 5.5), 0.002, 'red')
for v in range(0, 11):
    major = v % 5 == 0
    tick(g['c'], ang(g, v), ro - (0.0055 if major else 0.0035), ro, 0.0009 if major else 0.0006, Z, 'mark')
for v in (0, 5, 10):
    text(str(v), *at(g, ang(g, v), ro - 0.0100), 0.0042, Z, 'mark')
text('bar', g['c'][0] + 0.0085, g['c'][1] - 0.0035, 0.0030, Z, 'label', 0.03)

cam_data = bpy.data.cameras.new('art_cam'); cam_data.type = 'ORTHO'; cam_data.ortho_scale = X1 - X0
cam = bpy.data.objects.new('art_cam', cam_data); cam.location = ((X0 + X1) / 2, (Y0 + Y1) / 2, 1); col.objects.link(cam)
scn.camera = cam
scn.render.engine = 'BLENDER_WORKBENCH'
scn.display.shading.light = 'FLAT'; scn.display.shading.color_type = 'MATERIAL'
scn.display.shading.show_shadows = False; scn.display.shading.show_cavity = False
scn.display.shading.show_object_outline = False; scn.display.shading.show_specular_highlight = False
scn.display.render_aa = '32'
scn.view_settings.view_transform = 'Standard'; scn.view_settings.look = 'None'
scn.render.resolution_x = int(round((X1 - X0) * 1000 / ART_MM)); scn.render.resolution_y = int(round((Y1 - Y0) * 1000 / ART_MM))
scn.render.resolution_percentage = 100; scn.render.film_transparent = False
scn.render.image_settings.file_format = 'PNG'; scn.render.image_settings.color_mode = 'RGB'

def render(path, glow):
    for role, (c, gc) in ROLES.items(): mats[role].diffuse_color = to_linear(srgb(gc if glow else c)) + [1]
    scn.render.filepath = str(path)
    bpy.ops.render.render(write_still=True, scene=scn.name)
    img = bpy.data.images.load(str(path), check_existing=False); W, H = img.size
    buf = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    return (buf.reshape(H, W, 4)[..., :3] * 255 + 0.5).astype(np.uint8)  # rows bottom-up

art = render(BUILD / 'painel_arte.png', False)
if ART_ONLY: raise SystemExit
glow = render(BUILD / 'painel_arte_glow.png', True)

# ---- projection onto the UV layout --------------------------------------------------------------------------
AH, AW = art.shape[:2]

def sample(img, x, y):
    fx = np.clip((x - X0) / (X1 - X0) * AW - 0.5, 0, AW - 1.001); fy = np.clip((y - Y0) / (Y1 - Y0) * AH - 0.5, 0, AH - 1.001)
    ix = fx.astype(int); iy = fy.astype(int); tx = (fx - ix)[:, None]; ty = (fy - iy)[:, None]
    a = img[iy, ix].astype(np.float32); b = img[iy, ix + 1]; c = img[iy + 1, ix]; d = img[iy + 1, ix + 1]
    return (a * (1 - tx) * (1 - ty) + b * tx * (1 - ty) + c * (1 - tx) * ty + d * tx * ty)

out = np.zeros((TEX, TEX, 3), np.float32); out_g = np.zeros((TEX, TEX, 3), np.float32)
filled = np.zeros((TEX, TEX), bool)
rim, rim_g = np.array(srgb(ROLES['rim'][0])) * 255, np.array(srgb(ROLES['rim'][1])) * 255
cos_max = math.cos(math.radians(20))
for name in FACE_OBJS:
    P, U = world_tris(name)
    for tri, uv in zip(P, U):
        nrm = np.cross(tri[1] - tri[0], tri[2] - tri[0]); ln = np.linalg.norm(nrm)
        flat = ln > 0 and abs(nrm @ N) / ln > cos_max
        q = plane(tri)[:, :2]
        px = uv * TEX - 0.5
        x0, y0 = np.floor(px.min(0)).astype(int) - 1; x1, y1 = np.ceil(px.max(0)).astype(int) + 1
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, TEX - 1), min(y1, TEX - 1)
        if x1 < x0 or y1 < y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        (ax, ay), (bx, by), (cx, cy) = px
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9: continue
        l1 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / den
        l2 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / den
        l3 = 1 - l1 - l2
        eps = 1.0 / max(1.0, abs(den) ** 0.5)  # about one texel of overlap so neighbouring triangles meet
        m = (l1 >= -eps) & (l2 >= -eps) & (l3 >= -eps)
        if not m.any(): continue
        L = np.stack([l1[m], l2[m], l3[m]], 1); xy = L @ q
        rows, cols = Y[m], X[m]
        if flat:
            out[rows, cols] = sample(art, xy[:, 0], xy[:, 1]); out_g[rows, cols] = sample(glow, xy[:, 0], xy[:, 1])
        else:
            out[rows, cols] = rim; out_g[rows, cols] = rim_g
        filled[rows, cols] = True
print('texels filled', int(filled.sum()))
# Pad the islands so mipmaps do not bleed the black background into the edges.
for _ in range(24):
    grow = ~filled
    acc = np.zeros_like(out); acc_g = np.zeros_like(out_g); cnt = np.zeros((TEX, TEX), np.float32)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        f = np.roll(filled, (dy, dx), (0, 1)); acc += np.roll(out, (dy, dx), (0, 1)) * f[..., None]
        acc_g += np.roll(out_g, (dy, dx), (0, 1)) * f[..., None]; cnt += f
    new = grow & (cnt > 0)
    out[new] = acc[new] / cnt[new][:, None]; out_g[new] = acc_g[new] / cnt[new][:, None]; filled |= new
out[~filled] = np.array(srgb(ROLES['bg'][0])) * 255

def save(arr, fname):
    img = bpy.data.images.new(fname, TEX, TEX, alpha=False); img.colorspace_settings.name = 'sRGB'
    rgba = np.ones((TEX, TEX, 4), np.float32); rgba[..., :3] = np.clip(arr / 255, 0, 1)
    img.pixels.foreach_set(rgba.ravel())
    for folder in TARGETS:
        folder.mkdir(parents=True, exist_ok=True)
        img.filepath_raw = str(folder / fname); img.file_format = 'PNG'; img.save()
    print('saved', fname)

save(out, 'Painel_Instrumentos.color.png')
save(out_g, 'Painel_Instrumentos_g.color.png')
