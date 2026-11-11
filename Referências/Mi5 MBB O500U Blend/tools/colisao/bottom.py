"""Stage 2: lift the underbody (cabin floor + chassis rails) to the Millenium V underside.

Usage: python bottom.py <scratch> <in.jbeam> <out.jbeam>
"""
import sys, json, math
S, SRC, DST = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, S)
import numpy as np
from jbnodes import nodes_of
sys.path.insert(0, r"C:/Users/lambo/AppData/Local/BeamNG/BeamNG.drive/current/mods/unpacked/mi_v2/Mi5 MBB O500U Blend/tools")
from jbeam_utils import loads
from hull import Hull

text = open(SRC, encoding='utf8').read()
header = text.split('\n', 1)[0]
d = loads(text)
N = nodes_of(d)
SK = Hull(S).P
SKIN = 0.01

def bottom_z(x, y, r=0.03):
    while True:
        m = (np.abs(SK[:, 0] - x) < r) & (np.abs(SK[:, 1] - y) < r) & (SK[:, 2] < 1.0)
        if m.any(): return SK[m, 2].min()
        r *= 1.5

new = {}
def setp(k, p): new[k] = [round(float(v), 4) for v in p]

# 1) Cabin floor: Wentward level 0.4345 -> the 3D floor (0.56-0.58). It only matters to things inside the
#    bus, and the front axle/steering box ride above its old height (the bus sits 10 cm low), so its
#    triangles become non-collidable below.
FLOOR = 0.5645
floor = [k for k, n in N.items() if n['part'] == 'mi5_o500u_interior' and k.startswith('fs') and n['pos'][2] < 0.6]
for k in floor:
    x, y, z = N[k]['pos']; setp(k, [x, y, FLOOR])

# 2) Chassis rails and the remaining low outer nodes up to the underside (kept >= 3 cm under the floor).
#    Suspension/axle mounts stay: fm3r/l, fm4r/l, fm5r/l, fm11r/l, fm13r/l, fm16r/l.
CAP = FLOOR - 0.04
lift = ['fm1r', 'fm1', 'fm1l', 'fm2r', 'fm2l', 'fm2ll', 'fm3ll', 'fm6r', 'fm6l', 'fm7r', 'fm7l', 'fm8r', 'fm8l',
        'fm9r', 'fm9l', 'fm17r', 'fm17l']
for k in lift:
    x, y, z = N[k]['pos']
    zt = min(bottom_z(x, y) + SKIN, CAP)
    if zt > z + 0.01: setp(k, [x, y, zt])
for k in ('fm18r', 'fm18l'):  # rear crossmember, under the rear bumper
    x, y, z = N[k]['pos']; setp(k, [x, y, 0.55])

for pn, p in d.items():
    for r in p.get('nodes', [])[1:]:
        if isinstance(r, list) and r[0] in new and N[r[0]]['part'] == pn:
            r[1:4] = new[r[0]]

# floor triangles (floor node only) -> NONCOLLIDABLE
fl = set(floor)
inter = d['mi5_o500u_interior']['triangles']
out = []
for r in inter:
    if isinstance(r, list) and len(r) >= 3 and all(isinstance(x, str) for x in r[:3]) and all(x in fl for x in r[:3]) \
            and not (len(r) > 3 and isinstance(r[3], dict)):
        r = r[:3] + [{'triangleType': 'NONCOLLIDABLE'}]
    out.append(r)
d['mi5_o500u_interior']['triangles'] = out

# extra triangles to make non-collidable (filled from the self-collision check)
for pn, ids in json.loads(sys.argv[4]) if len(sys.argv) > 4 else []:
    rows = d[pn]['triangles']
    for i, r in enumerate(rows):
        if isinstance(r, list) and r[:3] == ids:
            rows[i] = r[:3] + [{'triangleType': 'NONCOLLIDABLE'}]

open(DST, 'w', encoding='utf8').write(header + '\n' + json.dumps(d, ensure_ascii=False, indent=2))
for k, v in new.items():
    o = N[k]['pos']
    if math.dist(o, v) > 0.005: print(f'{k:8s} {str([round(c, 3) for c in o]):28s} -> {str(v):28s} {math.dist(o, v) * 100:5.1f} cm')
