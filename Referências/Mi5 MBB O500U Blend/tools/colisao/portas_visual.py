"""Door leaf meshes driven kinematically by the (smooth) door levers (2026-10-17, "ainda esta balancando").

Usage: python portas_visual.py <in.jbeam> <out.jbeam> [sign]

Riding the physical leaf nodes still showed the leaves' small vibrations. Now each mi5_portad_*/mi5_portae_*
prop hangs on body-fixed nodes of its own door frame (idRef h0, idX h2 = hinge axis, idY sill _s) and turns
90 deg about the hinge axis with its lever electric (doorLever right, doorLeverL left: unchanged func column).
The physical leaf follows the same lever through its torsionHydro, so mesh and collision stay together.
The mesh origin sits ~7 cm off the OMSI pivot, so a linear translation (meters) puts it on the true pivot at 90 deg.
Idempotent; touches only the door props.
"""
import sys, json, math
sys.path.insert(0, r"C:/Users/lambo/AppData/Local/BeamNG/BeamNG.drive/current/mods/unpacked/mi_v2/Mi5 MBB O500U Blend/tools")
from jbeam_utils import loads
SRC, DST = sys.argv[1], sys.argv[2]
SIGN = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
OUTWARD = True   # the user: the doors open OUTWARD, like the real bus (2026-10-17)
raw = open(SRC, 'rb').read().decode('utf8'); crlf = '\r\n' in raw
text = raw.replace('\r\n', '\n'); header = text.split('\n', 1)[0] if text.startswith('//') else ''
d = loads(text)
pos = {}
for p in d.values():
    for r in p.get('nodes', [])[1:]:
        if isinstance(r, list) and isinstance(r[0], str): pos[r[0]] = r[1:4]
sub = lambda a, b: [a[i] - b[i] for i in range(3)]
dot = lambda a, b: sum(a[i] * b[i] for i in range(3))
cross = lambda a, b: [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]
def norm(a): l = math.sqrt(dot(a, a)); return [v / l for v in a]
n = 0
for pn in ('mi5_o500u_sidedoor_F', 'mi5_o500u_sidedoor_R', 'mi5_o500u_sidedoor_L'):
    for r in d.get(pn, {}).get('props', [])[1:]:
        if not (isinstance(r, list) and isinstance(r[1], str) and r[1].startswith(('mi5_portad_', 'mi5_portae_'))): continue
        leaf = r[2].rsplit('_', 1)[0]; door = leaf[:-1]
        h0, h2, s = pos[leaf + '_h0'], pos[leaf + '_h2'], pos[door + '_s']
        side = -1 if h0[0] < 0 else 1
        front = leaf.endswith('a')
        world = (-90 if front else 90) * -side        # inward: right front leaf turns clockwise seen from above
        if OUTWARD: world = -world
        X = norm(sub(h2, h0)); Yp = sub(s, h0); Y = norm([Yp[i] - X[i] * dot(X, Yp) for i in range(3)]); Z = cross(Y, X)
        o = r[12]['baseTranslationGlobal']; O = [o['x'], o['y'], o['z']]
        th = math.radians(world)
        v = [O[0] - h0[0], O[1] - h0[1], 0]           # pivot -> mesh origin, horizontal
        rv = [v[0] * math.cos(th) - v[1] * math.sin(th), v[0] * math.sin(th) + v[1] * math.cos(th), 0]
        t = [rv[i] - v[i] for i in range(3)]          # where the origin must go at 90 deg
        r[2:5] = [leaf + '_h0', leaf + '_h2', door + '_s']
        r[6] = {'x': 0, 'y': 0, 'z': SIGN * world}   # prop rotation is about the MESH axes (vehicle axes here), right-hand about +z
        r[7] = {'x': round(dot(t, X), 4), 'y': round(dot(t, Y), 4), 'z': round(dot(t, Z), 4)}
        r[8:12] = [0, 1, 0, 1]
        r[12]['translationUseMeters'] = True
        n += 1
assert n == 8, n
# physical leaves: torsionHydro factor follows the same direction (row order: leaf a, leaf b per door)
m = 0
for pn in ('mi5_o500u_sidedoor_F', 'mi5_o500u_sidedoor_R', 'mi5_o500u_sidedoor_L'):
    for r in d.get(pn, {}).get('torsionHydros', [])[1:]:
        if isinstance(r, list) and len(r) > 4 and isinstance(r[4], dict) and 'factor' in r[4]:
            leaf = r[3].rsplit('_', 1)[0]; side = -1 if pos[r[1]][0] < 0 else 1
            w = (-90 if leaf.endswith('a') else 90) * -side
            if OUTWARD: w = -w
            r[4]['factor'] = round(math.radians(w), 5); m += 1
assert m == 8, m
out = (header + '\n' if header else '') + json.dumps(d, ensure_ascii=False, indent=2)
if crlf: out = out.replace('\n', '\r\n')
open(DST, 'wb').write(out.encode('utf8')); print('door props', n, 'sign', SIGN)
