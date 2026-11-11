"""Move the outer collision nodes of mi5_o500u onto the Millenium V skin.

Usage: python remap.py <scratch> <in.jbeam> <out.jbeam>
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
H = Hull(S)
P = H.P
# Mirror arms/heads are not body skin: drop hull points within ~2 cm of the mirror geometry.
from sample import sample
Mz = np.load(S + '/mirror.npz'); MP = sample(Mz['V'], Mz['T'], 0.01)
MP = MP[MP[:, 1] < -5.3]  # outside mirrors only (reflexion2 is the interior one)
mk = set(map(tuple, np.floor(MP / 0.02).astype(int)))
mk = {(a + i, b + j, c + k) for a, b, c in mk for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)}
pk = np.floor(P / 0.02).astype(int)
cand = (P[:, 1] < -5.3) & (np.abs(P[:, 0]) > 1.1) & (P[:, 2] > 1.6) & (P[:, 2] < 2.8)
keep = np.ones(len(P), bool)
keep[np.nonzero(cand)[0]] = [tuple(k) not in mk for k in pk[cand]]
SK = P[keep]
print('mirror points removed from skin:', (~keep).sum())
SKIN = 0.01  # nodes sit 1 cm inside the visible surface

def ray_y(x, z, zone):
    """Skin y straight ahead (front) or behind (rear) at (x, z), keeping x."""
    for tol in (0.012, 0.02, 0.035):
        m = (np.abs(SK[:, 0] - x) < tol) & (np.abs(SK[:, 2] - z) < tol)
        m &= (SK[:, 1] < -4.8) if zone == 'F' else (SK[:, 1] > 4.6)
        if m.any(): break
    else:
        raise RuntimeError('no skin ahead of x=%.3f z=%.3f %s' % (x, z, zone))
    return SK[m, 1].min() + SKIN if zone == 'F' else SK[m, 1].max() - SKIN

def on_rail(k, rail):
    """Put a door slidenode back on its (moved) rail polyline, interpolating x and z by y."""
    x, y, z = N[k]['pos']
    pts = sorted(pos(r) for r in rail)
    pts.sort(key=lambda p: p[1])
    for a, b in zip(pts, pts[1:]):
        if a[1] <= y <= b[1]:
            t = (y - a[1]) / (b[1] - a[1])
            setp(k, [a[0] + (b[0] - a[0]) * t, y, a[2] + (b[2] - a[2]) * t]); return
    raise RuntimeError(k)

def H_proj(p, zone):
    """Nearest skin point in the horizontal plane through p (front/rear faces and vertical corners)."""
    m = np.abs(SK[:, 2] - p[2]) < 0.012
    m &= (SK[:, 1] < -4.8) if zone == 'F' else (SK[:, 1] > 4.6) if zone == 'R' else True
    Q = SK[m]
    dd = np.hypot(Q[:, 0] - p[0], Q[:, 1] - p[1]); i = dd.argmin(); q = Q[i]
    v = np.array([q[0] - p[0], q[1] - p[1]]); n = np.linalg.norm(v)
    if not H.outside(p):  # node already inside: push to the skin along the outward ray
        v = -v
    u = v / n if n > 1e-6 else np.zeros(2)
    return [q[0] + u[0] * SKIN, q[1] + u[1] * SKIN, p[2]]

def Y_proj(p, zmin=2.9):
    """Nearest skin point in the cross-section through p (rounded roof edge)."""
    m = (np.abs(SK[:, 1] - p[1]) < 0.012) & (SK[:, 2] > zmin) & (np.sign(SK[:, 0]) == np.sign(p[0]))
    Q = SK[m]; dd = np.hypot(Q[:, 0] - p[0], Q[:, 2] - p[2]); q = Q[dd.argmin()]
    v = np.array([q[0] - p[0], q[2] - p[2]]); v = v / np.linalg.norm(v)
    if not H.outside(p): v = -v
    return [q[0] + v[0] * SKIN, p[1], q[2] + v[1] * SKIN]

def X_proj(p, ylo, yhi, zmin=2.6):
    """Nearest skin point in the longitudinal section through p (front/rear roof curve)."""
    m = (np.abs(SK[:, 0] - p[0]) < 0.012) & (SK[:, 1] > ylo) & (SK[:, 1] < yhi) & (SK[:, 2] > zmin)
    Q = SK[m]; dd = np.hypot(Q[:, 1] - p[1], Q[:, 2] - p[2]); q = Q[dd.argmin()]
    v = np.array([q[1] - p[1], q[2] - p[2]]); v = v / np.linalg.norm(v)
    if not H.outside(p): v = -v
    return [p[0], q[1] + v[0] * SKIN, q[2] + v[1] * SKIN]

def roof_z(x, y):
    m = (np.abs(SK[:, 0] - x) < 0.02) & (np.abs(SK[:, 1] - y) < 0.02)
    return SK[m, 2].max()

def bottom_z(x, y, r=0.02):
    while True:
        m = (np.abs(SK[:, 0] - x) < r) & (np.abs(SK[:, 1] - y) < r) & (SK[:, 2] < 1.0)
        if m.any(): return SK[m, 2].min()
        r *= 1.5
        if r > 0.2: raise RuntimeError('no underside at %.3f %.3f' % (x, y))

new = {}
def setp(k, p): new[k] = [round(float(v), 4) for v in p]
def pos(k): return list(new.get(k, N[k]['pos']))

# ---------------------------------------------------------------- bottom edge (side skirts)
# Outer frame row hangs 15 cm under the skirts. Door rail nodes move in Z only, so the
# door slidenodes can follow along the same rail line.
# fm2ll/fm3ll stay: the steering box (fx4l) sits right above the fm3l-fm3ll-fm2ll floor triangle.
outer_bottom = ['fm%d%s' % (i, s) for i in (1, 2, 3, 5, 6, 7, 8, 9, 11, 15, 16, 17) for s in ('rr', 'll')]
outer_bottom.remove('fm2ll'); outer_bottom.remove('fm3ll')
for k in outer_bottom:
    x, y, z = N[k]['pos']
    zb = bottom_z(math.copysign(1.20, x), y) + SKIN
    if zb > z + 0.02: setp(k, [x, y, zb])
for s in ('rr', 'll'):
    # rear arch front corner: only part way up, the floor triangles fm11-fm13 face the dual tyres (>= 7 cm at the bump stop)
    x, y, z = N['fm13' + s]['pos']; setp('fm13' + s, [x, y, 0.42])
    # rear underside corner, rounded in plan; kept 6 cm ahead of the bumper corner that hangs on it
    x, y, z = N['fm18' + s]['pos']; q = H_proj(np.array([x, y, 0.60]), 'R'); setp('fm18' + s, [q[0], q[1] - 0.065, q[2]])
# (fm1r/fm1/fm1l stay: the Wentward cabin floor fs1r/fs1l sits only 9.5 cm above them.)
# rear crossmember plate (bumper/engine-door latch pairs ac1-ec5 move together) and the engine-door/hatch
# backing: a few cm forward so the panels in front of them can sit on the skin
for k, dy in (('ac1r', -0.05), ('ac1l', -0.05), ('ec5r', -0.05), ('ec5l', -0.05), ('fm18r', -0.05), ('fm18l', -0.05),
              ('sp18r', -0.03), ('sp18l', -0.03)):
    x, y, z = N[k]['pos']; setp(k, [x, y + dy, z])
for k in ('fdd6r', 'fdd6l'): on_rail(k, ['fm1rr', 'fm2rr', 'fm3rr'])
for k in ('dd6r', 'dd6l'): on_rail(k, ['fm9rr', 'fm11rr'])
# The door rails now sit 13-17 cm higher, above the Wentward step-well floor edge. Lift that edge and the
# bottom of the door leaves/bars by the same amount so the step risers and the door mechanism keep their
# original stacking (rail < floor edge < door bottom).
DOOR_LIFT = 0.13
for k in ('fs1rr', 'fs2rr', 'fs4rr', 'fs9rr', 'fs10rr',
          'fdb1l', 'fdb1r', 'fdb3l', 'fdb3r', 'fdb5l', 'fdb5r', 'fdd1r', 'fdd1rr', 'fdd1l', 'fdd1ll', 'fdx1r', 'fdx1l',
          'db1l', 'db1r', 'db3l', 'db3r', 'db5l', 'db5r', 'dd1r', 'dd1rr', 'dd1l', 'dd1ll', 'dx1r', 'dx1l'):
    x, y, z = N[k]['pos']; setp(k, [x, y, z + DOOR_LIFT])

# ---------------------------------------------------------------- front face
def front(k, z=None):
    """Front-face node: straight ray for the middle columns, plan projection for the rounded corners."""
    x, y, z0 = N[k]['pos']; z = z0 if z is None else z
    if abs(x) < 0.9: setp(k, [x, ray_y(x, z, 'F'), z])
    else: setp(k, H_proj(np.array([x, y, z]), 'F'))

# fp0 goes up 5 cm so the flush bumper below it keeps a sane gap
for s in ('rr', 'r', '', 'l', 'll'): front('fp0' + s, 0.70)
for k in ['fp1rr', 'fp1r', 'fp1', 'fp1l', 'fp1ll', 'fp2rr', 'fp2r', 'fp2', 'fp2l', 'fp2ll', 'fp3rr', 'fp3', 'fp3ll',
          'fp4rr', 'fp4r', 'fp4', 'fp4l', 'fp4ll', 'sb1rr', 'sb1ll', 'sm1rr', 'sm1ll', 'sp1rr', 'sp1ll', 'st1rr', 'st1ll',
          'kc1l', 'kc1r', 'kc2l', 'kc2r', 'wi1r', 'wi1l', 'ap11l', 'ap12l', 'ap14l']:
    front(k)
front('ap13l', 0.70)  # same height as fp0, clear of fc1ll
# st1rr is the end of the front door's upper rail: keep its slidenodes on the rail
for k in ('fdd7r', 'fdd7l'): on_rail(k, ['st1rr', 'st2rr', 'st3rr'])

# front bumper: flush plate on the lower front (the 3D ends at z~0.53, no protruding bumper)
ZB, ZT = 0.55, 0.625
for row_out, row_in, z in (('fb4', 'fb2', ZB), ('fb3', 'fb1', ZT)):
    for s in ('rr', 'r', '', 'l', 'll'):
        x = N[row_out + s]['pos'][0]; yo = ray_y(x, z, 'F')
        setp(row_out + s, [x, yo, z]); setp(row_in + s, [x, yo + 0.06, z])
    for s in ('rrr', 'lll'):
        x = N[row_out + s]['pos'][0]
        setp(row_out + s, H_proj(np.array([x, -6.36, z]), 'F'))
        q = H_proj(np.array([x, -5.96, z]), 'F'); setp(row_in + s, [q[0], -5.96, z])
for k in ('fb5r', 'fb5l'):
    x, y, z = N[k]['pos']; setp(k, [x, y, 0.58])

# front destination sign: flush with the face above the windshield instead of a box 20 cm proud
for row, z in (('ds2', 2.94), ('ds1', 3.18)):
    for s in ('r', '', 'l'):
        x = N[row + s]['pos'][0]; setp(row + s, [x, ray_y(x, z, 'F'), z])
    for s in ('rr', 'll'):
        x = math.copysign(1.22, N[row + s]['pos'][0])
        setp(row + s, H_proj(np.array([x, -5.92, z]), 'F'))
for back, front_, z in (('ds3rr', 'ds1rr', 3.18), ('ds3ll', 'ds1ll', 3.18), ('ds4rr', 'ds2rr', 2.94), ('ds4ll', 'ds2ll', 2.94)):
    fy = new[front_][1] + 0.11
    setp(back, H_proj(np.array([math.copysign(1.30, N[back]['pos'][0]), fy, z]), 'F'))

# roof front row sits on the roof behind the sign
Y1 = -5.55
for s in ('r', 'l'):
    x = N['tt1' + s]['pos'][0]; setp('tt1' + s, [x, Y1, roof_z(x, Y1) - SKIN])
for s in ('rr', 'll'):
    x = N['tt1' + s]['pos'][0]; setp('tt1' + s, Y_proj(np.array([x, Y1, 3.2878])))

# ---------------------------------------------------------------- roof
for i in (2, 3, 5, 7, 9, 11, 14, 16, 17):
    for s in ('rr', 'll'):
        setp('tt%d%s' % (i, s), Y_proj(np.array(N['tt%d%s' % (i, s)]['pos'])))
    for s in ('r', 'l'):
        x, y, z = N['tt%d%s' % (i, s)]['pos']
        setp('tt%d%s' % (i, s), [x, y, roof_z(x, y) - SKIN])  # includes the A/C unit on tt7/tt9
for s in ('r', 'l'):
    setp('tt18' + s, X_proj(np.array(N['tt18' + s]['pos']), 5.8, 7.0))
for s in ('rr', 'll'):
    p = np.array(N['tt18' + s]['pos']); q = Y_proj(p)
    setp('tt18' + s, H_proj(np.array(q), 'R') if H.outside(np.array(q)) else q)

# ---------------------------------------------------------------- rear face
rear = ['sm18rr', 'sm18ll', 'sp18rr', 'sp18ll', 'st18rr', 'st18ll', 'ac1rr', 'ac1ll',
        'ec1ll', 'ec1l', 'ec1', 'ec1r', 'ec1rr', 'ec2ll', 'ec2l', 'ec2', 'ec2r', 'ec2rr',
        'ec3ll', 'ec3l', 'ec3', 'ec3r', 'ec3rr', 'hc1l', 'hc1', 'hc1r', 'hc2l', 'hc2', 'hc2r']
for k in rear:
    x, y, z = N[k]['pos']
    if abs(x) < 0.9: setp(k, [x, ray_y(x, z, 'R'), z])
    else: setp(k, H_proj(np.array([x, y, z]), 'R'))
# rear access panels on the engine bay sides
for s in ('l', 'r'):
    for i in (1, 2, 3, 4, 5, 6):
        k = 'ap%d%s' % (i, s); x, y, z = N[k]['pos']
        z = max(z, bottom_z(math.copysign(1.20, x), y) + SKIN + (0.025 if i == 6 else 0))  # ap6 clear of fm16
        setp(k, H_proj(np.array([x, y, z]), 'R'))

# rear bumper: flush with the rear face, bottom row up to the 3D underside
RB, RT = 0.605, 0.745
for row_out, row_in, z in (('rb4', 'rb2', RB), ('rb3', 'rb1', RT)):
    for s in ('rr', 'r', '', 'l', 'll'):
        x = N[row_out + s]['pos'][0]; yo = ray_y(x, z, 'R')
        setp(row_out + s, [x, yo, z]); setp(row_in + s, [x, yo - 0.09, z])
    for s in ('rrr', 'lll'):
        x = N[row_out + s]['pos'][0]
        setp(row_out + s, H_proj(np.array([x, 6.80, z]), 'R'))
        q = H_proj(np.array([x, 6.33, z]), 'R'); setp(row_in + s, [q[0], 6.33, z])  # clear of the ap4 panel corner
for k in ('rb5r', 'rb5l'):
    x, y, z = N[k]['pos']; setp(k, [x, y, 0.64])

# Side wall stays flat across the recessed doors: the Wentward seats sit right behind it there.

# ---------------------------------------------------------------- mirrors (OMSI heads, not the Wentward ones)
mir = {
    # left (driver) head: Retrovisor_Mot x 1.256..1.453, y -5.60..-5.448, z 2.015..2.387
    'mi1l': [1.445, -5.47, 2.375], 'mi2l': [1.27, -5.47, 2.375], 'mi3l': [1.27, -5.47, 2.03], 'mi4l': [1.445, -5.47, 2.03],
    'mi7l': [1.36, -5.585, 2.20], 'mi5l': [1.235, -5.83, 1.71], 'mi6l': [1.225, -5.69, 2.60],
    # right head x -1.454..-1.283, y -6.38..-6.21, z 2.078..2.453
    'mi1r': [-1.445, -6.225, 2.44], 'mi2r': [-1.295, -6.225, 2.44], 'mi3r': [-1.295, -6.225, 2.09], 'mi4r': [-1.445, -6.225, 2.09],
    'mi7r': [-1.37, -6.37, 2.265], 'mi5r': [-1.20, -5.86, 2.68], 'mi6r': [-1.22, -5.89, 1.82],
}
for k, p in mir.items():
    # snap onto the mirror housing/arm surface itself
    p = np.array(p); setp(k, MP[np.linalg.norm(MP - p, axis=1).argmin()])

# ---------------------------------------------------------------- exhaust: catalyst box at the rear right, outlet pointing down
exh = {'ex1': [-0.83, 6.21, 0.59], 'ex2': [-0.75, 6.18, 0.76], 'ex3': [-0.91, 6.18, 0.76],
       'ex4': [-0.75, 5.95, 0.76], 'ex5': [-0.91, 5.95, 0.76], 'ex7': [-0.83, 5.90, 0.98]}
for k, p in exh.items(): setp(k, p)

# ---------------------------------------------------------------- apply
p = pos('mi5l'); setp('mi5l', [p[0] + 0.025, p[1], p[2]])  # arm root off the side wall triangle

# ---------------------------------------------------------------- panel stand-off
# Bolt-on panels lie over body triangles. The Wentward keeps them >= ~2.6 cm proud of the body underneath;
# flush (or coplanar) node/triangle pairs of one vehicle fight each other through self-collision.
# Push each panel node outward until it is >= STANDOFF from every collidable triangle of the other parts,
# and every other part's node is >= STANDOFF from the panel's triangles.
STANDOFF = 0.025
panels = {'mi5_o500u_enginedoor': (0, 1, 0), 'mi5_o500u_accessdoor_R': (0, 1, 0), 'mi5_o500u_bumper_R': (0, 1, 0),
          'mi5_o500u_accessdoor_RL': (1, 0, 0), 'mi5_o500u_accessdoor_RR': (-1, 0, 0), 'mi5_o500u_accessdoor_FL': (1, 0, 0),
          'mi5_o500u_accessdoor_F': (0, -1, 0), 'mi5_o500u_bumper_F': (0, -1, 0), 'mi5_o500u_sign_F': (0, -1, 0)}
def tri_rows(d):
    out = []
    for pn, p in d.items():
        opts = {}
        for r in p.get('triangles', [])[1:]:
            if isinstance(r, dict): opts.update(r); continue
            if isinstance(r, list) and all(isinstance(x, str) for x in r[:3]):
                tt = (r[3] if len(r) > 3 and isinstance(r[3], dict) else {}).get('triangleType', opts.get('triangleType'))
                if tt != 'NONCOLLIDABLE': out.append((pn, r[0], r[1], r[2]))
    return out
TRIS = [t for t in tri_rows(d) if all(x in N for x in t[1:])]
def pdist(p, a, b, c):
    ab, ac = b - a, c - a; n = np.cross(ab, ac); nn = n @ n
    if nn < 1e-12: return 9.0
    t = ((p - a) @ n) / nn; q = p - t * n; v2 = q - a
    d00, d01, d11 = ab @ ab, ab @ ac, ac @ ac; d20, d21 = v2 @ ab, v2 @ ac; den = d00 * d11 - d01 * d01
    v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den
    if v >= 0 and w >= 0 and v + w <= 1: return abs(t) * math.sqrt(nn)
    def seg(p0, p1):
        e = p1 - p0; s = min(max(((p - p0) @ e) / (e @ e), 0), 1); return np.linalg.norm(p - (p0 + s * e))
    return min(seg(a, b), seg(b, c), seg(c, a))
colnode = {k for k, n in N.items() if n['collision'] is not False}
def clashes(k, pos=pos):
    """Distance problems for panel node k (as node vs others' tris, and its tris vs others' nodes)."""
    part = N[k]['part']; p = np.array(pos(k)); worst = 9.0
    for pn, a, b, c in TRIS:
        if pn == part or k in (a, b, c): continue
        A, B, C = (np.array(pos(x)) for x in (a, b, c))
        lo = np.minimum(np.minimum(A, B), C) - 0.04; hi = np.maximum(np.maximum(A, B), C) + 0.04
        if (p > lo).all() and (p < hi).all(): worst = min(worst, pdist(p, A, B, C))
    for pn, a, b, c in TRIS:
        if pn != part or k not in (a, b, c): continue
        A, B, C = (np.array(pos(x)) for x in (a, b, c))
        lo = np.minimum(np.minimum(A, B), C) - 0.04; hi = np.maximum(np.maximum(A, B), C) + 0.04
        for o in colnode:
            if N[o]['part'] == part or o in (a, b, c): continue
            q = np.array(pos(o))
            if (q > lo).all() and (q < hi).all(): worst = min(worst, pdist(q, A, B, C))
    return worst
panel_nodes = [k for k in N if N[k]['part'] in panels and N[k]['collision'] is not False]
# never demand more clearance than the untouched Wentward layout had
need = {k: min(STANDOFF, clashes(k, lambda n: N[n]['pos']) - 0.002) for k in panel_nodes}
for it in range(16):
    pushed = 0
    for k in panel_nodes:
        if clashes(k) < need[k]:
            p = np.array(pos(k)) + 0.005 * np.array(panels[N[k]['part']]); setp(k, p); pushed += 1
    if not pushed: break
print('stand-off passes', it + 1)
# bumpers keep >= 3 cm between their inner and outer faces
for out_row, in_row, sgn in (('rb3', 'rb1', 1), ('rb4', 'rb2', 1), ('fb3', 'fb1', -1), ('fb4', 'fb2', -1)):
    for s in ('rr', 'r', '', 'l', 'll'):
        o, i = pos(out_row + s), pos(in_row + s)
        if sgn * (o[1] - i[1]) < 0.03: setp(out_row + s, [o[0], i[1] + sgn * 0.03, o[2]])

locked = {'fm3r', 'fm5r', 'fm3l', 'refup', 'fm2ll', 'fm3ll', 'st2rr', 'st3rr', 'st9rr', 'st11rr',
          'sm18r', 'sm18l', 'sp16r', 'sp16l'}
assert not locked & set(new), locked & set(new)
for pn, p in d.items():
    for r in p.get('nodes', [])[1:]:
        if isinstance(r, list) and r[0] in new and N[r[0]]['part'] == pn:
            r[1:4] = new[r[0]]

# exhaust part: re-anchor from the roof to the rear right underframe; drop the struts to the engine's ex6
ex = d['mi5_o500u_exhaust']
anchor = {'tt17ll': 'fm17rr', 'tt18ll': 'fm18rr', 'tt18l': 'fm18r', 'st17ll': 'fm17r', 'sp18l': 'ac1r', 'sp18ll': 'ac1rr'}
beams = []
for r in ex['beams']:
    if isinstance(r, list) and r[0] != 'id1:':
        a, b = r[0], r[1]
        if 'ex6' in (a, b):
            if {a, b} & {'ex1', 'ex2', 'ex3', 'ex4', 'ex5'}:
                continue  # these struts would now span the whole engine bay
        else:
            r = [anchor.get(a, a), anchor.get(b, b)] + r[2:]
    beams.append(r)
ex['beams'] = beams
# the outlet now points down instead of up: keep the (non-collidable) triangle facing the same way
ex['triangles'] = [['ex1', 'ex3', 'ex2'] if r == ['ex1', 'ex2', 'ex3'] else r for r in ex['triangles']]

open(DST, 'w', encoding='utf8').write(header + '\n' + json.dumps(d, ensure_ascii=False, indent=2))
json.dump({k: [N[k]['pos'], v] for k, v in new.items()}, open(S + '/moved.json', 'w'), indent=1)
print('moved', len(new), 'nodes')
for k, v in new.items():
    o = N[k]['pos']; dl = math.dist(o, v)
    if dl > 0.005: print(f'{k:8s} {str([round(c,3) for c in o]):28s} -> {str(v):28s} {dl*100:5.1f} cm')
