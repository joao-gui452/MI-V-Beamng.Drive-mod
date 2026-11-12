"""Driver seat texture (rigid O 500 U and articulado O 500 UA share material mi5_mat_011).

The seat mesh in mi5_body was UV-mapped for 'banco_caio_motora_new.png', which is not in any of the
project's sources.  export_model.py aliases it to BancoMotora.dds, a texture with a different layout
(black islands on a white background), so the seat rendered white with black blotches ("vaca").

This script writes textures/banco_motorista.color.png, a dark charcoal seat fabric that does not depend
on the UV layout (fine weave + low-frequency mottling, tileable), and points mi5_mat_011 at it in
main.materials.json.  Rerun it after export_model.py (which rewrites main.materials.json).

Plain Python 3 (no bpy, no PIL):
    "<blender python>" fix_banco_motorista.py
"""
import json, math, os, random, struct, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
MAT = 'mi5_mat_011'
TEX_NAME = 'banco_motorista.color.png'
SIZE = 1024
BASE = (40, 40, 43)          # charcoal fabric (sRGB)


def find_vehicle_dirs():
    """vehicles/mi5_o500u of the mod (walking up from tools/) + the old mirror mod/vehicles, if present."""
    out, d = [], HERE
    for _ in range(6):
        d = os.path.dirname(d)
        v = os.path.join(d, 'vehicles', 'mi5_o500u')
        if os.path.isfile(os.path.join(v, 'main.materials.json')):
            out.append(v)
            break
    mirror = os.path.join(os.path.dirname(HERE), 'mod', 'vehicles', 'mi5_o500u')
    if os.path.isfile(os.path.join(mirror, 'main.materials.json')):
        out.append(mirror)
    if not out:
        raise SystemExit('vehicles/mi5_o500u not found above ' + HERE)
    return out


def fabric():
    rnd = random.Random(5011)
    n = SIZE
    # tileable low-frequency mottling: sum of a few integer-frequency sines
    waves = [(rnd.randint(1, 6), rnd.randint(1, 6), rnd.uniform(0, 2 * math.pi), rnd.uniform(0.6, 1.0))
             for _ in range(6)]
    low = [[0.0] * n for _ in range(n)]
    for y in range(n):
        row = low[y]
        for x in range(n):
            s = 0.0
            for fx, fy, ph, a in waves:
                s += a * math.sin(2 * math.pi * (fx * x + fy * y) / n + ph)
            row[x] = s / 6.0
    rows = []
    for y in range(n):
        line = bytearray([0])                      # filter: none
        for x in range(n):
            weave = 3.0 if ((x // 2) + (y // 2)) % 2 == 0 else -3.0       # fine twill-like checker
            v = weave + 4.0 * low[y][x] + rnd.gauss(0, 2.2)
            line += bytes(max(0, min(255, int(round(c + v)))) for c in BASE)
        rows.append(bytes(line))
    return b''.join(rows)


def write_png(path, raw, w, h):
    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) \
        + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b'')
    tmp = path + '.tmp'
    with open(tmp, 'wb') as f:
        f.write(png)
    os.replace(tmp, path)


def patch_materials(vdir):
    p = os.path.join(vdir, 'main.materials.json')
    with open(p, encoding='utf8') as f:
        text = f.read()
    js = json.loads(text)
    st = js[MAT]['Stages'][0]
    new = '/vehicles/mi5_o500u/textures/' + TEX_NAME
    old = st.get('baseColorMap')
    if old == new:
        return 'already'
    # textual replace keeps the file's formatting/key order for a readable diff
    assert text.count('"%s"' % old) == 1, 'baseColorMap of %s is shared, refusing textual patch' % MAT
    text = text.replace('"%s"' % old, '"%s"' % new)
    assert json.loads(text)[MAT]['Stages'][0]['baseColorMap'] == new
    with open(p, 'w', encoding='utf8', newline='') as f:
        f.write(text)
    return '%s -> %s' % (old, new)


def main():
    raw = fabric()
    for v in find_vehicle_dirs():
        write_png(os.path.join(v, 'textures', TEX_NAME), raw, SIZE, SIZE)
        print(v, '| texture written |', patch_materials(v))


if __name__ == '__main__':
    main()
