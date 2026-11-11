"""Doors and side-wall openings of mi5_o500u matched to the Millenium V 3D (2026-10-15).

Usage: python portas.py <in.jbeam> <out.jbeam> [torsion_sign]

What it does (idempotence is NOT a goal: run it on the pre-door jbeam, see backup_antes_portas_2026-10-15):
  * The Wentward plug doors (sidedoor_F / sidedoor_R) are replaced by rotating-column doors where the 3D
    doors are: front right y -5.77..-4.69, rear right y 3.99..5.07 (behind the rear axle) and, in a new
    part sidedoor_L, the two BRT doors on the left (y -2.21..-1.13 and 0.76..1.84).
    Each leaf = 3 body-fixed nodes on the OMSI pivot axis (x +-1.092, 6 cm in from the outer jamb) and
    3 free-edge nodes; it rotates INWARD 90 deg, driven by a torsionHydro on electrics.doorLever.
    The visual leaves (mi5_portad_*/mi5_portae_* props) ride on the leaf nodes (idRef h0, idX f0, idY h2)
    instead of turning about the front-axle frame, so they can never fly off the physical door.
    Fixed-length PRESSURED beams keep the frontDoors/rearDoors air groups (interlock, hiss, air use).
  * Right wall: the old Wentward opening (y 0.40..1.46) is closed with mirrored left-wall triangles and
    window 5_R; the rear opening is cut at y 3.94..5.13 (columns 15/16 moved onto the jambs).
  * Left wall: columns 6/7 and 9/11 moved onto the BRT door jambs, panels/windows inside them removed.
  * Invisible Wentward seats inside the doorways removed (se1l, se2l, se5l, se8r) or nudged (se3l, se6l);
    the engine-bay hatch accessdoor_RR shortened so it starts behind the rear door.
"""
import sys, json, math, copy
sys.path.insert(0, r"C:/Users/lambo/AppData/Local/BeamNG/BeamNG.drive/current/mods/unpacked/mi_v2/Mi5 MBB O500U Blend/tools")
from jbeam_utils import loads

SRC, DST = sys.argv[1], sys.argv[2]
TSIGN = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0   # torsionbar angle convention (checked in game)
raw = open(SRC, 'rb').read().decode('utf8')
crlf = '\r\n' in raw
text = raw.replace('\r\n', '\n')
header = text.split('\n', 1)[0] if text.startswith('//') else ''
d = loads(text)
P = lambda n: 'mi5_o500u_' + n

# ------------------------------------------------------------------ helpers
def node_index():
    idx = {}
    for pn, p in d.items():
        for r in p.get('nodes', [])[1:]:
            if isinstance(r, list) and isinstance(r[0], str): idx[r[0]] = (pn, r)
    return idx
NI = node_index()
def pos(k): return list(NI[k][1][1:4])
def setpos(k, x=None, y=None, z=None):
    r = NI[k][1]
    for i, v in ((1, x), (2, y), (3, z)):
        if v is not None: r[i] = round(v, 4)
def tri_key(r): return frozenset(r[:3])
def remove_tris(part, triples):
    want = {frozenset(t) for t in triples}
    rows = d[P(part)]['triangles']; keep = []; hit = set()
    for r in rows:
        if isinstance(r, list) and len(r) >= 3 and all(isinstance(x, str) for x in r[:3]) and tri_key(r) in want and r[0] != 'id1:':
            hit.add(tri_key(r)); continue
        keep.append(r)
    missing = want - hit
    assert not missing, (part, [sorted(m) for m in missing])
    d[P(part)]['triangles'] = keep
def remove_rows(part, sec, pred):
    rows = d[P(part)][sec]; n0 = len(rows)
    d[P(part)][sec] = [rows[0]] + [r for r in rows[1:] if not (isinstance(r, list) and pred(r))]
    return n0 - len(d[P(part)][sec])
def insert_after_opt(part, sec, opt_pred, new_rows):
    """Insert rows right after the first option-dict row matching opt_pred (keeps that option context)."""
    rows = d[P(part)][sec]
    for i, r in enumerate(rows):
        if isinstance(r, dict) and opt_pred(r):
            rows[i + 1:i + 1] = new_rows; return
    raise KeyError((part, sec))
def insert_before_opt(part, sec, opt_pred, new_rows):
    rows = d[P(part)][sec]
    for i, r in enumerate(rows):
        if isinstance(r, dict) and opt_pred(r):
            rows[i:i] = new_rows; return
    raise KeyError((part, sec))
def opts_at(part, sec):
    """Cumulative option dict per row (for copying beams with their settings)."""
    o = {}; out = []
    for r in d[P(part)][sec][1:]:
        if isinstance(r, dict): o = {**o, **r}; continue
        out.append((r, dict(o)))
    return out
def flip(t): return [t[0], t[2], t[1]]
def mirror_name(k):
    for a, b in (('lll', 'rrr'), ('ll', 'rr')):
        if k.endswith(a): return k[:-len(a)] + b
    return k

# ------------------------------------------------------------------ 1. seats in the doorways
gone_units = ('se1l_', 'se2l_', 'se5l_', 'se8r_')
gone = lambda k: isinstance(k, str) and k.startswith(gone_units)
for sec in ('nodes', 'beams', 'triangles'):
    n = remove_rows('seats', sec, lambda r: any(gone(x) for x in r[:3] if isinstance(x, str)) if sec != 'nodes' else gone(r[0]))
    print('seats', sec, 'removed', n)
print('stanchions beams removed', remove_rows('stanchions', 'beams', lambda r: gone(r[0]) or gone(r[1])))
# the Wentward partition panel stc8l-wall would stand in the left BRT door 2 once column 11 moves to its jamb
remove_tris('stanchions', [('stc8l', 'fs11l', 'fs11ll'), ('fs11ll', 'sm11ll', 'stc8l')])
NI = node_index()
for k in list(NI):
    if k.startswith('se3l_'): setpos(k, y=pos(k)[1] + 0.12)   # clear of the L1 rear jamb strip
    if k.startswith('se6l_'): setpos(k, y=pos(k)[1] + 0.15)   # clear of the L2 rear jamb

# ------------------------------------------------------------------ 2. wall columns onto the 3D jambs
# left, BRT door 1 (y -2.211..-1.131) and door 2 (0.761..1.841)
for k in ('fm6ll', 'fs6ll', 'sb6ll', 'sm6ll', 'st6ll'): setpos(k, y=-2.27)
for k in ('fm7ll', 'fs7ll', 'sb7ll', 'sm7ll', 'sp7ll', 'st7ll'): setpos(k, y=-1.07)
for k in ('fm9ll', 'fs9ll', 'sb9ll', 'sm9ll', 'sp9ll', 'st9ll'): setpos(k, y=0.70)
for k in ('fm11ll', 'fs10ll', 'fs11ll', 'sm11ll', 'sp11ll', 'st11ll'): setpos(k, y=1.90)
# right, rear door (3.994..5.074): column 15 = front jamb, column 16 = rear jamb
for k in ('sm15rr', 'st15rr'): setpos(k, y=3.94)
for k in ('fm16rr', 'fs16rr', 'sm16rr', 'sp16rr', 'st16rr'): setpos(k, y=5.13)
# engine-bay hatch starts behind the door now (3D grille y ~5.3..6.2)
setpos('ap3r', x=-1.265, y=5.20); setpos('ap6r', y=5.20)
for r in d[P('accessdoor_RR')]['beams'][1:]:
    if isinstance(r, list) and r[:2] == ['ap3r', 'sm15rr']: r[1] = 'fs16rr'
    if isinstance(r, list) and r[:2] == ['ap3r', 'fs15rr']: r[1] = 'fm16rr'

# ------------------------------------------------------------------ 3. wall triangles
# left door 1
remove_tris('body', [('fm7ll', 'sb7ll', 'sb6ll'), ('sb6ll', 'fm6ll', 'fm7ll'), ('sb7ll', 'sm7ll', 'sm6ll'),
                     ('sm6ll', 'sb6ll', 'sb7ll'), ('sm6ll', 'sm7ll', 'sp7ll'), ('sp7ll', 'st7ll', 'st6ll')])
remove_tris('glass', [('sp5ll', 'sm6ll', 'sp7ll'), ('sp7ll', 'st6ll', 'sp5ll')])
insert_after_opt('glass', 'triangles', lambda o: o.get('breakGroup') == 'wallglass_3_L_break', [['sp5ll', 'sm6ll', 'st6ll']])
remove_rows('glass', 'beams', lambda r: r[:2] in (['st5ll', 'sm7ll'], ['sm5ll', 'st7ll'], ['sp5ll', 'sp7ll']))
insert_after_opt('glass', 'beams', lambda o: o.get('breakGroup') == 'wallglass_3_L_break', [['sp5ll', 'st6ll'], ['sm5ll', 'st6ll']])
# left door 2: wall + window 5_L inside the opening go; their mirror closes the old Wentward door on the right
L2_body = [('fm11ll', 'fs11ll', 'sb9ll'), ('sb9ll', 'fm9ll', 'fm11ll'), ('fs11ll', 'sm11ll', 'sm9ll'), ('sm9ll', 'sb9ll', 'fs11ll')]
L2_glass = [('sp9ll', 'sm9ll', 'sm11ll'), ('sm11ll', 'sp11ll', 'sp9ll'), ('sp9ll', 'sp11ll', 'st11ll'), ('st11ll', 'st9ll', 'sp9ll')]
L2_gbeams = [['st9ll', 'sm11ll'], ['sm9ll', 'st11ll'], ['sm11ll', 'st9ll'], ['sp11ll', 'sp9ll']]
remove_tris('body', L2_body); remove_tris('glass', L2_glass)
remove_rows('glass', 'beams', lambda r: r[:2] in L2_gbeams)
# right side, old Wentward rear door (0.40..1.46) closed
add = [flip([mirror_name(k) for k in t]) for t in L2_body]
d[P('body')]['triangles'].extend([{'triangleType': 'NORMALTYPE', 'breakGroup': ''}] + add)
insert_before_opt('glass', 'triangles', lambda o: o.get('breakGroup') == 'wallglass_6_R_break',
                  [{'breakGroup': 'wallglass_5_R_break'}] + [flip([mirror_name(k) for k in t]) for t in L2_glass])
insert_after_opt('glass', 'beams', lambda o: o.get('breakGroup') == 'wallglass_5_R_break', [[mirror_name(a), mirror_name(b)] for a, b in L2_gbeams])
# body beams of the closed panel: copy the left wall's beams between columns 9 and 11 that the right lacks
col = {'fm9', 'fs9', 'sb9', 'sm9', 'sp9', 'st9', 'fm11', 'fs10', 'fs11', 'sm11', 'sp11', 'st11'}
have = {frozenset(r[:2]) for pn in d for r in d[pn].get('beams', [])[1:] if isinstance(r, list) and len(r) >= 2}
new_beams = []
for pn in ('mi5_o500u_body', 'mi5_o500u_frame'):
    for r, o in opts_at(pn[10:], 'beams'):
        if not (isinstance(r, list) and len(r) >= 2 and isinstance(r[0], str) and isinstance(r[1], str)): continue
        a, b = r[0], r[1]
        if not (a.endswith('ll') and b.endswith('ll') and a[:-2] in col and b[:-2] in col): continue
        ma, mb = mirror_name(a), mirror_name(b)
        if frozenset((ma, mb)) in have: continue
        keep = {k: o[k] for k in ('beamType', 'beamSpring', 'beamDamp', 'beamDeform', 'beamStrength', 'beamPrecompression',
                                  'deformLimitExpansion', 'deformGroup', 'deformationTriggerRatio') if k in o}
        new_beams.append([ma, mb, {**keep, 'breakGroup': ''}])
        have.add(frozenset((ma, mb)))
d[P('body')]['beams'].extend(new_beams)
print('closing panel beams added', len(new_beams), [b[:2] for b in new_beams])
# right rear door opening
remove_tris('body', [('fs15rr', 'sm15rr', 'fs16rr'), ('sm16rr', 'fs16rr', 'sm15rr'), ('sm16rr', 'sm15rr', 'sp16rr'), ('st16rr', 'sp16rr', 'st15rr')])
remove_tris('frame', [('fm15rr', 'fs15rr', 'fm16rr'), ('fs16rr', 'fm16rr', 'fs15rr')])
remove_tris('glass', [('sm15rr', 'sp14rr', 'sp16rr'), ('st15rr', 'sp16rr', 'sp14rr')])
insert_after_opt('glass', 'triangles', lambda o: o.get('breakGroup') == 'wallglass_7_R_break', [['sm15rr', 'sp14rr', 'st15rr']])
remove_rows('glass', 'beams', lambda r: r[:2] in (['sp14rr', 'sp16rr'], ['sm16rr', 'st14rr'], ['sm15rr', 'st16rr']))
insert_after_opt('glass', 'beams', lambda o: o.get('breakGroup') == 'wallglass_7_R_break', [['sm15rr', 'st14rr'], ['sp14rr', 'st15rr']])
# the rear door hiss comes from the new door
for r in d['mi5_o500u']['doorBeamSoundData'][1:]:
    if isinstance(r, list) and r[0] == 'rearDoors': r[5] = 'st15rr'

# ------------------------------------------------------------------ 4. doors
NI = node_index()
ANCHOR_PARTS = {P(x) for x in ('body', 'frame', 'roof', 'interior')}
anchor_pool = [(k, pn) for k, (pn, r) in NI.items() if pn in ANCHOR_PARTS]
DOORS = [
    # code, part, side, y0, y1, pivot a, pivot b, leaf bottom, props, air group, jamb columns (bottom->top)
    dict(code='pd1', part='sidedoor_F', s=-1, y0=-5.774, y1=-4.693, pa=(-1.092, -5.712), pb=(-1.092, -4.753), zb=0.58,
         props=('mi5_portad_0', 'mi5_portad_1'), air='frontDoors',
         ja=['fm1rr', 'fc1rr', 'sb1rr', 'sm1rr', 'sp1rr', 'st1rr'], jb=['fm3rr', 'sb3rr', 'sm3rr', 'sp3rr', 'st3rr']),
    dict(code='pd2', part='sidedoor_R', s=-1, y0=3.994, y1=5.074, pa=(-1.088, 4.054), pb=(-1.088, 5.014), zb=0.66,
         props=('mi5_portad_2', 'mi5_portad_3'), air='rearDoors',
         ja=['fm15rr', 'fs15rr', 'sm15rr', 'st15rr'], jb=['fm16rr', 'fs16rr', 'sm16rr', 'sp16rr', 'st16rr']),
    dict(code='pe1', part='sidedoor_L', s=1, y0=-2.211, y1=-1.131, pa=(1.096, -2.150), pb=(1.096, -1.190), zb=0.64,
         props=('mi5_portae_0', 'mi5_portae_1'), air='rearDoors',
         ja=['fm6ll', 'sb6ll', 'sm6ll', 'st6ll'], jb=['fm7ll', 'sb7ll', 'sm7ll', 'sp7ll', 'st7ll']),
    dict(code='pe2', part='sidedoor_L', s=1, y0=0.761, y1=1.841, pa=(1.096, 0.818), pb=(1.096, 1.778), zb=0.64,
         props=('mi5_portae_2', 'mi5_portae_3'), air='rearDoors',
         ja=['fm9ll', 'sb9ll', 'sm9ll', 'sp9ll', 'st9ll'], jb=['fm11ll', 'fs11ll', 'sm11ll', 'sp11ll', 'st11ll']),
]
ZM, ZT, ZH = 1.70, 2.86, 2.95      # leaf middle/top, header
XL = 1.100                          # |x| of the leaf free edge (3D leaf panel)
GAP = 0.01                          # half gap between the two leaves
LEAF_BEAM = {'beamType': '|NORMAL', 'beamSpring': 1001000, 'beamDamp': 250, 'beamDeform': 45000, 'beamStrength': 120000, 'beamPrecompression': 1}
FIX_BEAM = {'beamType': '|NORMAL', 'beamSpring': 2001000, 'beamDamp': 100, 'beamDeform': 60000, 'beamStrength': 300000, 'beamPrecompression': 1}
body_props = d[P('body')]['props']
prop_rows = {r[1]: r for r in body_props[1:] if isinstance(r, list) and isinstance(r[1], str) and r[1].startswith(('mi5_portad_', 'mi5_portae_'))}
assert len(prop_rows) == 8, prop_rows.keys()
d[P('body')]['props'] = [r for r in body_props if not (isinstance(r, list) and r[1] in prop_rows)]

def nearest_anchors(p, k=6, rmax=1.0, exclude=()):
    p = list(p)
    c = sorted((math.dist(p, NI[a][1][1:4]), a) for a, pn in anchor_pool if a not in exclude)
    out = [a for dd, a in c if dd < rmax][:k]
    inboard = [a for dd, a in c if dd < 1.4 and abs(NI[a][1][1]) < abs(p[0]) - 0.25][:2]   # depth for x stiffness
    return out + [a for a in inboard if a not in out]

def strip(P_, Q_):
    """Triangulate between two node polylines sorted by z."""
    z = lambda k: NODEPOS[k][2]
    i = j = 0; out = []
    while i < len(P_) - 1 or j < len(Q_) - 1:
        if j == len(Q_) - 1 or (i < len(P_) - 1 and z(P_[i + 1]) <= z(Q_[j + 1])):
            out.append([P_[i], P_[i + 1], Q_[j]]); i += 1
        else:
            out.append([P_[i], Q_[j + 1], Q_[j]]); j += 1
    return out
def orient(t, want):
    a, b, c = (NODEPOS[k] for k in t)
    n = [(b[1]-a[1])*(c[2]-a[2]) - (b[2]-a[2])*(c[1]-a[1]), (b[2]-a[2])*(c[0]-a[0]) - (b[0]-a[0])*(c[2]-a[2]), (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])]
    return t if sum(x*y for x, y in zip(n, want)) >= 0 else flip(t)

parts = {}
for D in DOORS:
    part = P(D['part']); c = D['code']; s = D['s']; yc = (D['y0'] + D['y1']) / 2
    if part not in parts:
        old = d.get(part, {})
        parts[part] = {
            'information': old.get('information', {'authors': 'conversao local Millenium V', 'name': 'Left Side Doors (BRT)', 'value': 2200}),
            'slotType': part,
            'controller': [['fileName']],
            'doorBeamData': [['beamName', 'groupName']],
            'nodes': [['id', 'posX', 'posY', 'posZ'], {'frictionCoef': 0.5}, {'nodeMaterial': '|NM_METAL'}, {'collision': True}, {'selfCollision': False}],
            'beams': [['id1:', 'id2:'], {'beamLongBound': 1, 'beamShortBound': 1}],
            'torsionHydros': [['id1:', 'id2:', 'id3:', 'id4:']],
            'triangles': [['id1:', 'id2:', 'id3:'], {'triangleType': 'NORMALTYPE', 'groundModel': 'metal'}],
            'props': [copy.deepcopy(body_props[0])],
        }
        if 'sounds' in old: parts[part]['sounds'] = old['sounds']
    Q = parts[part]
    NODEPOS = {k: NI[k][1][1:4] for k in NI}
    fixed = {}
    # body-fixed: sill (torsion reference + kick plate) and header
    fixed[c + '_s'] = [s * XL, yc, D['zb'] - 0.10]
    fixed[c + '_c'] = [s * XL, yc, ZH]
    leaves = {}
    for leaf, (px, py), sign_edge in (('a', D['pa'], 1), ('b', D['pb'], -1)):
        pre = c + leaf
        ye = yc - sign_edge * GAP
        for i, zz in enumerate((D['zb'], ZM, ZT)):
            fixed[f'{pre}_h{i}'] = [px, py, zz]
        leaves[leaf] = {f'{pre}_f{i}': [s * XL, ye, zz] for i, zz in enumerate((D['zb'], ZM, ZT))}
    NODEPOS.update(fixed)
    for L in leaves.values(): NODEPOS.update(L)
    Q['nodes'] += [{'group': 'mi5_o500u_doorframe', 'nodeWeight': 4}] + [[k, *[round(v, 4) for v in p]] for k, p in fixed.items()]
    for leaf, L in leaves.items():
        Q['nodes'] += [{'group': f'mi5_o500u_door_{c}{leaf}', 'nodeWeight': 4}] + [[k, *[round(v, 4) for v in p]] for k, p in L.items()]
    Q['nodes'] += [{'group': ''}]
    # anchor the fixed nodes to the body
    Q['beams'].append({**FIX_BEAM, 'breakGroup': f'{c}_frame'})
    for k, p in fixed.items():
        for a in nearest_anchors(p, exclude=set()):
            Q['beams'].append([k, a])
    for leaf in 'ab':
        h = [f'{c}{leaf}_h{i}' for i in range(3)]
        Q['beams'] += [[h[0], h[1]], [h[1], h[2]], [h[0], h[2]], [h[0], c + '_s'], [h[2], c + '_c'], [h[1], c + '_s'], [h[1], c + '_c']]
    Q['beams'] += [[c + '_s', c + '_c']]
    # leaves: every free-edge node tied to the three axis nodes -> one rotational DOF about the pivot axis
    for leaf in 'ab':
        h = [f'{c}{leaf}_h{i}' for i in range(3)]; f = [f'{c}{leaf}_f{i}' for i in range(3)]
        Q['beams'].append({**LEAF_BEAM, 'breakGroup': f'{c}{leaf}_hinge'})
        Q['beams'] += [[fi, hi] for fi in f for hi in h]
        Q['beams'].append({'breakGroup': ''})
        Q['beams'] += [[f[0], f[1]], [f[1], f[2]], [f[0], f[2]]]
    # air "cylinders": fixed length between header and pivot top, only for the pneumatic door state + hiss
    for leaf in 'ab':
        tag = f'door_{c}{leaf}'
        Q['beams'] += [{'beamType': '|PRESSURED', 'beamSpring': 0, 'beamDamp': 15, 'beamDeform': 200000, 'beamStrength': 350000, 'beamPrecompression': 1},
                       [f'{c}{leaf}_h2', c + '_c', {'pressurePSI': 50, 'surface': 0.0005, 'volumeCoef': 1, 'pressureLimitPSI': 300, 'name': tag, 'tag': tag}]]
        Q['doorBeamData'] += [{'crossFlowTag': D['air']}, [tag, D['air']]]
    # door stop sound: a force-free sensor beam sill -> leaf a bottom edge
    sens = f'doorpos_{c}'
    Q['beams'] += [{'beamType': '|NORMAL', 'beamSpring': 0, 'beamDamp': 0, 'beamDeform': 'FLT_MAX', 'beamStrength': 'FLT_MAX', 'beamPrecompression': 1},
                   [c + '_s', f'{c}a_f0', {'name': sens, 'tag': sens}]]
    a_h = NODEPOS[f'{c}a_h0']; f0 = NODEPOS[f'{c}a_f0']; sp = NODEPOS[c + '_s']
    r_ = math.hypot(f0[0] - a_h[0], f0[1] - a_h[1])
    open_pt = [a_h[0] - s * r_, a_h[1], f0[2]]
    Lc, Lo = math.dist(sp, f0), math.dist(sp, open_pt)
    Q['controller'].append(['sound/linearMovement', {'name': f'{c}_movement'}])
    Q[f'{c}_movement'] = {'hasSegments': False, 'hasEndstops': True, 'minPositionSoundEvent': 'event:>Vehicle>Pneumatics>Door_Stop',
                          'maxPositionSoundEvent': 'event:>Vehicle>Pneumatics>Door_Stop', 'movementSoundVolume': 1,
                          'movementSoundNode:': [f'{c}a_f1'], 'positionSensorBeamTag': sens,
                          'minPosition': round(Lc + 0.02, 3), 'maxPosition': round(Lo - 0.02, 3), 'debugMode': False,
                          'movementSoundPitchMaxVelocity': 2, 'movementSoundVolumeCoefMinVelocity': 0.05,
                          'movementSoundVolumeCoefMaxVelocity': 0.1, 'movementSoundPlayingThresholdVelocity': 0.01,
                          'movementSoundPlayingThresholdVolume': 0.05}
    # rotation: both leaves swing inward 90 deg (world z: right-side front leaf -90, rear leaf +90; left mirrored)
    # 6000/80 let the leaves sway ~1 deg with engine and road vibration ("as portas estao tremendo", 2026-10-17)
    Q['torsionHydros'].append({'spring': 120000, 'damp': 500, 'deform': 'FLT_MAX', 'strength': 30000})
    for leaf, world in (('a', -90 * -s), ('b', 90 * -s)):
        fac = TSIGN * math.radians(world)
        Q['torsionHydros'].append([c + '_s', f'{c}{leaf}_h0', f'{c}{leaf}_h2', f'{c}{leaf}_f1',
                                   {'inputSource': 'doorLever', 'factor': round(fac, 5), 'inRate': 2.5, 'outRate': 2.5,
                                    'inputCenter': 0, 'inputInLimit': -1, 'inputOutLimit': 1}])
    # collision skin: leaves (normal outward), jamb strips (normal into the recess), kick plate and header
    out = [s, 0, 0]
    for leaf in 'ab':
        h = [f'{c}{leaf}_h{i}' for i in range(3)]; f = [f'{c}{leaf}_f{i}' for i in range(3)]
        for t in ([h[0], f[0], f[1]], [h[0], f[1], h[1]], [h[1], f[1], f[2]], [h[1], f[2], h[2]]):
            Q['triangles'].append(orient(t, out))
    for jam, leaf in ((D['ja'], 'a'), (D['jb'], 'b')):
        hn = [f'{c}{leaf}_h{i}' for i in range(3)]
        jy = NODEPOS[jam[0]][1]
        want = [s * 0.5, (yc - jy), 0]
        for t in strip(jam, hn): Q['triangles'].append(orient(t, want))
    Q['triangles'].append(orient([f'{c}a_h0', c + '_s', f'{c}b_h0'], out))
    Q['triangles'].append(orient([f'{c}a_h2', c + '_c', f'{c}b_h2'], out))
    # visual leaves follow the physical ones
    for leaf, mesh in zip('ab', D['props']):
        r = copy.deepcopy(prop_rows[mesh])
        r[2:5] = [f'{c}{leaf}_h0', f'{c}{leaf}_h2', f'{c}{leaf}_f0']   # X = hinge axis (long, body-fixed) keeps the mesh from tilting
        r[6] = {'x': 0, 'y': 0, 'z': 0}
        Q['props'].append(r)

for part, Q in parts.items():
    old = d.get(part, {})
    newp = {'information': Q['information'], 'slotType': part}
    if 'slots2' in old: newp['slots2'] = old['slots2']
    for k in ('controller',) + tuple(k for k in Q if k.endswith('_movement')) + ('doorBeamData',):
        newp[k] = Q[k]
    if 'sounds' in Q: newp['sounds'] = Q['sounds']
    for k in ('nodes', 'beams', 'torsionHydros', 'triangles', 'props'): newp[k] = Q[k]
    if part in d: d[part] = newp
    else:
        # place the new part right after sidedoor_R
        items = list(d.items()); i = [k for k, _ in items].index(P('sidedoor_R'))
        items.insert(i + 1, (part, newp)); d.clear(); d.update(items)
# body slot for the left doors
slots = d[P('body')]['slots2']
if not any(isinstance(r, list) and r[0] == P('sidedoor_L') for r in slots):
    i = next(i for i, r in enumerate(slots) if isinstance(r, list) and r[0] == P('sidedoor_R'))
    slots.insert(i + 1, [P('sidedoor_L'), [P('sidedoor_L')], [], P('sidedoor_L'), 'Left Side Doors (BRT)'])

out_text = (header + '\n' if header else '') + json.dumps(d, ensure_ascii=False, indent=2)
if crlf: out_text = out_text.replace('\n', '\r\n')
open(DST, 'wb').write(out_text.encode('utf8'))
print('written', DST)
