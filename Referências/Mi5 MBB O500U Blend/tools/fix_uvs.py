"""Re-register the body UV islands of Mi5O500UAtt.blend to the supplied Texturas_LFD/Base_mi5_LFD.png.

The UVs were laid out for another revision of that skin: the right side and the roof are swapped, the left
side sits 53 px low, both caps are ~12% narrower (the front one also non-uniformly taller), and the light masks
and mudflaps land on empty areas.
Each UV island is moved by an affine map in texture pixels (2896 px, top-left origin), measured from wheel
arches, doors, roof hatches, windows and the painted light/mudflap shapes.
Usage: blender -b Mi5O500UAtt.blend --python tools/fix_uvs.py -- <output.blend>
"""
import bpy, bmesh, json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
SIZE = 2896  # Base_mi5_LFD.png is 2896x2896
# x' = ax*x + bx, y' = ay*y + by
AFFINE = {
    'left':  (0.98298, 13.5, 1, -53),       # arches + doors, least squares
    'right': (0.99266, -6.7, 1, 496),       # arches + doors, least squares
    'roof':  (0.9963, -1, 1, -748),         # roof vents + hatches
    'rear':  (1.118, -8.5, 1.08, -218.8),   # outline, window centre, sign tray
    'front': (1.1218, -14.6, 1.0644, -144.7),
}
# Box fits: (source bbox of the current island, painted target bbox), both x0, y0, x1, y1.
BOXES = {
    'taillight_L': ((1710.2, 2041.5, 1862.5, 2853.3), (1910, 2180, 2027, 2791)),
    'taillight_R': ((1925.8, 2041.5, 2078.1, 2853.3), (2072, 2180, 2189, 2791)),
    'headmask_A':  ((1789.8, 2415.2, 1961.4, 2554.5), (2330, 2363, 2436, 2494)),  # "/" shape
    'headmask_B':  ((1792.3, 2586.0, 1963.9, 2725.2), (2197, 2363, 2303, 2494)),  # "\" shape
    'mudflap':     ((2114.3, 2095.9, 2351.2, 2281.3), (2525, 1980, 2771, 2171)),  # box under "PARALAMAS"
}
for name, ((sx0, sy0, sx1, sy1), (tx0, ty0, tx1, ty1)) in BOXES.items():
    ax, ay = (tx1 - tx0) / (sx1 - sx0), (ty1 - ty0) / (sy1 - sy0)
    AFFINE[name] = (ax, tx0 - ax * sx0, ay, ty0 - ay * sy0)
# The front cap is not uniformly scaled: after its affine the UVs still sit low, by an amount that grows from the
# sign box down to the grille (texture vs UV profiles at x=1060/1250/1419). (y after affine, dy), interpolated.
FRONT_DY = ((1976, -30), (2150, -34), (2584, -43), (2637, -53), (2700, -55))

def classify(obj, center, bbox):
    """Pick the transform for one island from its object, mean 3D centre (local) and pixel bbox."""
    x, y, z = center; cx = (bbox[0] + bbox[2]) / 2
    if obj == 'Carroceria_Lateral_Teto': return 'roof' if z >= 1.38 else ('left' if x < 0.35 else 'right')
    if obj == 'Carroceria_Frente_Tras': return 'rear' if y < 0 else 'front'
    if obj.startswith('Alcapao'): return 'roof'
    if obj.startswith('PortaE_'): return 'left'
    if obj.startswith('PortaD_'): return 'right'
    if obj.startswith('Paralamas_'): return 'mudflap'
    if obj == 'Mascara_Farois':
        if bbox[3] - bbox[1] > 200: return 'taillight_L' if cx < 1890 else 'taillight_R'
        return 'headmask_A' if bbox[1] < 2500 else 'headmask_B'
    return None

def islands(bm, uvl, faces):
    parent = {f.index: f.index for f in faces}
    def find(i):
        while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
        return i
    seen = {}
    for f in faces:
        for l in f.loops:
            key = (l.vert.index, round(l[uvl].uv.x, 5), round(l[uvl].uv.y, 5))
            if key in seen: parent[find(f.index)] = find(seen[key])
            else: seen[key] = f.index
    groups = {}
    for f in faces: groups.setdefault(find(f.index), []).append(f)
    return list(groups.values())

def main(out):
    scene = bpy.context.scene
    if scene.get('mi5_uv_fixed'): raise SystemExit('UVs already re-registered in this file')
    legacy = json.loads((ROOT / 'build/legacy_materials.json').read_text(encoding='utf8'))
    base = {k for k, v in legacy.items() if any('base_mi5_lfd' in t['path'].lower() for t in v['textures'])}
    report = {}
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.data.uv_layers: continue
        slots = {i for i, m in enumerate(o.data.materials) if m and m.name in base}
        if not slots: continue
        bm = bmesh.new(); bm.from_mesh(o.data)
        layer = next(u.name for u in o.data.uv_layers if u.active_render); uvl = bm.loops.layers.uv[layer]
        for isl in islands(bm, uvl, [f for f in bm.faces if f.material_index in slots]):
            uv = np.array([l[uvl].uv[:] for f in isl for l in f.loops])
            bbox = (uv[:, 0].min() * SIZE, (1 - uv[:, 1].max()) * SIZE, uv[:, 0].max() * SIZE, (1 - uv[:, 1].min()) * SIZE)
            center = np.mean([f.calc_center_median()[:] for f in isl], 0)
            kind = classify(o.name, center, bbox)
            if kind is None: print(f'  unhandled island in {o.name}: {len(isl)} faces bbox={np.round(bbox)}'); continue
            ax, bx, ay, by = AFFINE[kind]
            if kind == 'mudflap':
                # Keep the logo at the bottom: pixel y must grow as the flap goes down (3D z decreases).
                pz = np.array([(l.vert.co.z, (1 - l[uvl].uv.y) * SIZE) for f in isl for l in f.loops])
                if np.corrcoef(pz.T)[0, 1] > 0:
                    (_, sy0, _, sy1), (_, ty0, _, ty1) = BOXES['mudflap']; ay = -ay; by = ty1 + (ty1 - ty0) / (sy1 - sy0) * sy0
            for f in isl:
                for l in f.loops:
                    x, y = l[uvl].uv.x * SIZE, (1 - l[uvl].uv.y) * SIZE
                    x, y = ax * x + bx, ay * y + by
                    if kind == 'front': y += np.interp(y, *zip(*FRONT_DY))
                    l[uvl].uv = (x / SIZE, 1 - y / SIZE)
            report.setdefault(o.name, {}).setdefault(kind, 0); report[o.name][kind] += len(isl)
        bm.to_mesh(o.data); bm.free()
    for name, kinds in report.items(): print(f'  {name}: ' + ', '.join(f'{k}={n} faces' for k, n in kinds.items()))
    scene['mi5_uv_fixed'] = True
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(out).resolve()))
    print('SAVED', out)

if __name__ == '__main__':
    main(sys.argv[sys.argv.index('--') + 1])
