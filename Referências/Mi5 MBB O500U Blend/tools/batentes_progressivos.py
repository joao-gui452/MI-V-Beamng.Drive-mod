"""Progressive bump stops + 2-3 cm more bump travel for mi5_o500u (2026-10-24, user: "bate seco muito facil").

Usage: python batentes_progressivos.py <in.jbeam> <out.jbeam>

At the low ride height (front axle +10 cm, rear +9 cm above the node positions) the bus had 5.5 / 4.5 cm
of free travel, then a single stiff rubber stage (front ~600 kN/m per side over 2.9 cm, rear 400 kN/m
over 2.8 cm, i.e. only ~11 kN before the 20 MN/m rear SUPPORT stop), so loaded humps went straight into
the hard stop. This script, keeping the ride height:
  * front: makes the wheel-well ceiling triangle (fs17ll-fs17l-fs18l, mirrored) NONCOLLIDABLE - it sat
    7 cm under the 3D fender and was the first thing the tyre touched - and moves the hard stops from
    +18.4 to +21.0 cm (SUPPORT fax4-fs17/fs18) and the 50 MN/m BOUNDED backup to +22.5 cm;
  * rear: moves the SUPPORT ax4-fs14l hard stop from +16.3 to +18.3 cm (tyre still 1.2 cm from the
    collidable frame triangles) and the BOUNDED airbag backup to +20 cm;
  * replaces the single rubber stage by three progressive stages (BOUNDED limit-spring beams on the shock
    node pairs), rates given below as vertical stiffness per side.
All heights are axle travel above the jbeam node positions; the bounds/precompressions are solved from the
actual node geometry, so this stays right if mount nodes move (rerun from the backup).
"""
import sys, json, math
sys.path.insert(0, r"C:/Users/lambo/AppData/Local/BeamNG/BeamNG.drive/current/mods/unpacked/mi_v2/Mi5 MBB O500U Blend/tools")
from jbeam_utils import loads
SRC, DST = sys.argv[1], sys.argv[2]

# (start height m, added vertical stiffness per side N/m)
FRONT_STAGES = [(0.150, 250e3), (0.175, 600e3), (0.195, 1500e3)]
FRONT_HARD, FRONT_BACKUP = 0.210, 0.225
REAR_STAGES = [(0.125, 400e3), (0.150, 1000e3), (0.170, 2500e3)]
REAR_HARD, REAR_BACKUP = 0.183, 0.200
RUBBER_DAMP = 0.02            # limit damping as a fraction of the limit spring (same as the old rubber)

raw = open(SRC, 'rb').read().decode('utf8'); crlf = '\r\n' in raw
text = raw.replace('\r\n', '\n'); header = text.split('\n', 1)[0] if text.startswith('//') else ''
assert 'batente_' not in text, 'already patched - run from the backup'
d = loads(text)

nodes = {}
for p in d.values():
    for r in p.get('nodes', []):
        if isinstance(r, list) and len(r) >= 4 and isinstance(r[1], (int, float)):
            nodes[r[0]] = r[1:4]
AXLE = ('fax', 'ab1', 'ab2', 'ax')

def length(a, b, dz):
    pa, pb = list(nodes[a]), list(nodes[b])
    if a.startswith(AXLE): pa[2] += dz
    if b.startswith(AXLE): pb[2] += dz
    return math.dist(pa, pb)

def ratio(a, b, dz):           # length at axle height dz / node length
    return length(a, b, dz) / length(a, b, 0)

def slope(a, b, dz):           # dL/dz
    return (length(a, b, dz + 1e-4) - length(a, b, dz - 1e-4)) / 2e-4

r4 = lambda v: round(v, 4)

def beam_rows(part):
    return [r for r in d[part]['beams'][1:] if isinstance(r, list)]

def set_inline(part, pairs, fn):
    n = 0
    for r in beam_rows(part):
        if tuple(r[:2]) in pairs:
            if len(r) < 3 or not isinstance(r[2], dict): r[2:] = [{}]
            r[2].update(fn(r[0], r[1])); n += 1
    assert n == len(pairs), (part, n, pairs)

# ---- front -------------------------------------------------------------------------------------------
FS = [('fax4l', 'fs17l'), ('fax4l', 'fs18l'), ('fax4r', 'fs17r'), ('fax4r', 'fs18r')]
set_inline('mi5_o500u_axle_F', FS, lambda a, b: {'beamPrecompression': r4(ratio(a, b, FRONT_HARD))})
set_inline('mi5_o500u_airbag_F', FS, lambda a, b: {'beamShortBound': r4(1 - ratio(a, b, FRONT_BACKUP))})

def rubber(a, b, h, kv, share):
    k = share * kv / slope(a, b, h) ** 2
    return {'beamShortBound': r4(1 - ratio(a, b, h)), 'beamLimitSpring': round(k, -2), 'beamLimitDamp': round(k * RUBBER_DAMP, -1)}

SHOCK_F = [('fax8l', 'fs17l'), ('fax8l', 'fs18l'), ('fax8r', 'fs17r'), ('fax8r', 'fs18r')]
SHOCK_R = [('ab1l', 'ab3l'), ('ab2l', 'ab4l'), ('ab1r', 'ab3r'), ('ab2r', 'ab4r')]

def stages(part, pairs, st):
    # stage 1 replaces the old rubber on the shock beams themselves
    h, kv = st[0]
    set_inline(part, pairs, lambda a, b: rubber(a, b, h, kv, 0.5))
    rows = [{'beamPrecompression': 1, 'beamType': '|BOUNDED', 'beamLongBound': 1, 'beamShortBound': 1},
            {'beamSpring': 0, 'beamDamp': 0, 'beamDeform': 'FLT_MAX', 'beamStrength': 'FLT_MAX'}]
    for i, (h, kv) in enumerate(st[1:], 2):
        for a, b in pairs:
            o = rubber(a, b, h, kv, 0.5); o['name'] = 'batente_%d_%s_%s' % (i, a, b)
            rows.append([a, b, o])
    rows += [{'beamLimitSpring': 0, 'beamLimitDamp': 0},
             {'beamPrecompression': 1, 'beamType': '|NORMAL', 'beamLongBound': 1, 'beamShortBound': 1}]
    bl = d[part]['beams']
    # insert before the trailing reset rows, after the last beam
    last = max(i for i, r in enumerate(bl) if isinstance(r, list) and i > 0)
    bl[last + 1:last + 1] = rows

stages('mi5_o500u_shock_F', SHOCK_F, FRONT_STAGES)

# wheel-well ceiling: drop collision on the triangle the tyre reaches first.
# Frame belly over the front axle (peak at fm4, z 0.40): at the low ride height the axle centre node
# fax4 sits 3-4 cm under it, so the axle hit it after ~4 cm of bump and the airbags/rubber never worked
# (2026-10-25, user: front still "batendo seco", worst on the articulado).
tris = d['mi5_o500u_frame']['triangles']
CEIL = {('fs17ll', 'fs17l', 'fs18l'), ('fs17r', 'fs17rr', 'fs18r'),
        ('fm3l', 'fm3r', 'fm4r'), ('fm4r', 'fm4l', 'fm3l'), ('fm4l', 'fm4r', 'fm5r'), ('fm5r', 'fm5l', 'fm4l')}
ttype, n = 'NORMALTYPE', 0
i = 1
while i < len(tris):
    r = tris[i]
    if isinstance(r, dict) and 'triangleType' in r: ttype = r['triangleType']
    if isinstance(r, list) and tuple(r[:3]) in CEIL:
        tris[i:i + 1] = [{'triangleType': 'NONCOLLIDABLE'}, r, {'triangleType': ttype}]
        i += 2; n += 1
    i += 1
assert n == len(CEIL), n

# ---- rear --------------------------------------------------------------------------------------------
RS = [('ax4l', 'fs14l'), ('ax4r', 'fs14r')]
set_inline('mi5_o500u_axle_R', RS, lambda a, b: {'beamPrecompression': r4(ratio(a, b, REAR_HARD))})
n = 0
for r in d['mi5_o500u_airbag_R']['beams'][1:]:
    # the BOUNDED backup rows are the plain (no inline) copies after the PRESSURED airbags
    if isinstance(r, list) and tuple(r[:2]) in SHOCK_R and len(r) == 2:
        r.append({'beamShortBound': r4(1 - ratio(r[0], r[1], REAR_BACKUP))}); n += 1
assert n == 4, n
stages('mi5_o500u_shock_R', SHOCK_R, REAR_STAGES)

out = (header + '\n' if header else '') + json.dumps(d, ensure_ascii=False, indent=2)
if crlf: out = out.replace('\n', '\r\n')
open(DST, 'wb').write(out.encode('utf8'))
for part in ('mi5_o500u_shock_F', 'mi5_o500u_shock_R'):
    for r in beam_rows(part):
        o = r[2] if len(r) > 2 else {}
        print(part[10:], r[0], r[1], o.get('beamShortBound'), o.get('beamLimitSpring'))
print('front hard', [r4(ratio(a, b, FRONT_HARD)) for a, b in FS], 'rear hard', [r4(ratio(a, b, REAR_HARD)) for a, b in RS])
