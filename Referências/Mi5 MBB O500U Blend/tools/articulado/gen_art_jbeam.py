"""Generate the articulated Millenium V (O 500 UA) JBeam from the live rigid mi5_o500u JBeam.

  python tools/articulado/gen_art_jbeam.py            (Blender's bundled python is fine)

Writes vehicles/mi5_o500u/mi5_o500ua.jbeam (vehicles/ and mod/); articulado.pc and
info_articulado.json are kept by hand.  Nothing of the rigid bus is modified: re-run after any
edit of mi5_o500u*.jbeam.

How the rigid parts are reused (layout constants in art_layout.py):
* split   frame/body/roof/interior/seats/stanchions/glass/load/sidedoor_L are cut into
          - F: rigid nodes ahead of y -0.10, unchanged names and positions
          - A: rigid nodes of the rear-axle module (y 1.20..4.80) cloned as 'a'+name, moved by SHIFT_M
               (they carry the middle axle)
          - R: rigid nodes behind y -0.15, moved by SHIFT_R (rear section); names unchanged, 'b'+name
               where the name is also used by F.  Node groups / break groups present in both
               sections get '_t' in R.
          Every row (beam, triangle, hydro, prop, camera...) is emitted in each section where
          all of its nodes exist.  Rigid rows between stations 8 and 9 are re-pointed to the
          'a' station 11 to close the front section.
* front   parts ahead of the cut are used as they are (front axle, steering, front door...)
* rear    engine, drive axle, engine door, bumper... sit in slots with nodeMove SHIFT_R
* middle  the rigid rear axle parts are cloned with 'a' nodes and ML/MR wheel names (no drive)
* new     right doors 2 and 3 (clones of pd2), left doors L2 and L3 (clones of pe2), wall columns moved
          onto the door edges (JAMBS), doorways cut (OPEN_BAYS) and the rigid's old door bays closed
          (CLOSE_BAYS), end frames, bellows ring, turntable joint with yaw + pitch freedom, hydraulic
          dampers driven by lua/controller/mi5_articulacao.lua, OM 457 LA engine
"""
import sys, os, re, json, copy, math, glob

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import jbeam_utils
import art_layout as L

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
# a pasta do projeto foi movida para mi_v2/Referencias em 2026-11-08: procura para cima a pasta do mod
MOD = next(p for p in [os.path.dirname(ROOT), os.path.dirname(os.path.dirname(ROOT))]
           if os.path.isdir(os.path.join(p, 'vehicles', 'mi5_o500u')))
VEH = os.path.join(MOD, 'vehicles', 'mi5_o500u')
OUTS = [VEH, os.path.join(ROOT, 'mod', 'vehicles', 'mi5_o500u')]
ART_FILE = 'mi5_o500ua.jbeam'

Y_F, Y_A0, Y_A1, Y_R = -0.10, 1.20, 4.80, -0.15
PF_RING = L.PORTAL_F - 0.04          # front end-frame node ring
PR_RING = L.PORTAL_R + 0.04          # rear end-frame node ring
MOVE_R = {"x": 0, "y": L.SHIFT_R, "z": 0}

SPLIT = ['mi5_o500u_frame', 'mi5_o500u_body', 'mi5_o500u_roof', 'mi5_o500u_interior', 'mi5_o500u_seats',
         'mi5_o500u_stanchions', 'mi5_o500u_glass', 'mi5_o500u_load', 'mi5_o500u_sidedoor_L']
MID_SRC = {'mi5_o500u_axle_R': 'mi5_o500ua_axle_M', 'mi5_o500u_brake_R': 'mi5_o500ua_brake_M',
           'mi5_o500u_wheel_R_steel': 'mi5_o500ua_wheel_M_steel', 'mi5_o500u_wheeldata_R': 'mi5_o500ua_wheeldata_M',
           'mi5_o500u_shock_R': 'mi5_o500ua_shock_M', 'mi5_o500u_airbag_R': 'mi5_o500ua_airbag_M',
           # the fuel tank of the O 500 UA is in the front section (it sat in the door 3 well before)
           'mi5_o500u_fueltank': 'mi5_o500ua_fueltank'}

# ---- running gear and masses of the articulated bus (measured in game 2026-10-21, see LEIA-ME)
# The middle axle carried ~1/3 of the rigid rear axle's load and the copied drive-axle dampers lifted
# its wheels off the road on every transient (x0.5 then).  With BALLAST_R_KG it carries 4.8 t and
# x0.8 damps the joint bobbing after bumps (2026-10-24).
MID_DAMP = 0.80          # middle axle shocks x rigid rear shocks
REAR_DAMP = 1.50         # rear axle shocks x rigid rear shocks
# (the middle axle keeps the drive axle's node weights: with lighter nodes its 40-100 MN/m beams go
#  numerically unstable at 2 kHz and the axle tears off its hubs at spawn)
# front wheel lock x rigid: full lock settles the joint at ~44 deg, below the ATC alarm (46).  It was 0.82
# until the bellows ring stopped buckling (2026-10-24): the joint came out ~1 deg freer and beeped at full lock.
STEER_FACTOR = 0.80
# Gamepad/keyboard steering stabilization (game's input.lua) steers by the sideways velocity at the ref node, right
# behind the front bumper.  It reads the 0.1 deg crab left by the air levelling's 5 mm dead band (0.07 deg lean x roll
# steer) as a slide and steers into it, x1.5 through its own loop: R 4.7 km to the right on the pad, against 27-460 km
# with direct input (2026-11-01).  False turns it off for this vehicle only (the flag of the steering hydro); it also
# cost 36% of the yaw response on the pad at 50 km/h.  None leaves the game's setting in charge.
STEER_STABILIZATION = False
JOINT_W = {'F': 70, 'T': 40, 'R': 60}   # turntable joint node weights (HNGK ring, ATC hydraulics, sub-frame)
AC_REAR_KG = 300         # second roof A/C unit on the rear section (5.4..7.6 m)
TAIL_MOVE = 0.20         # share of the rear section's tail body/frame mass (y > 10.8) moved forward (5.0..6.6)
# The rear section's centre of mass sat 0.5 m behind the drive axle (OM 457 + gearbox in the tail): it
# see-sawed on the axle, the joint pulled the front section's tail up (middle axle 3.2 t) and the
# bumper hit the road.  Axle loads now 4.6 / 4.8 / 9.3 t; 10 cm hump at 45 km/h: tail 0.18 -> 0.27 m.
BALLAST_R_KG = 1500      # batteries / air tanks on the rear section's sub-frame (5.0..6.6), ahead of the axle
# The free +-9 deg pitch play let the rear section flop +-4 deg on a 10 cm hump; with the rubber
# bearings it works +-1 deg and still follows crests (1.5 MN m/rad at the hinge).
PITCH_K = 6000000        # pitch bearings of the turntable (jtu-jrul/jrur, N/m)
PITCH_D = 40000          # their damping (N s/m)
# ---- passenger load (no visible passengers, only mass; 2026-11-01).  The split rigid part gave 8 nodes of 700 kg
# (5.6 t under a "60 pax / 4.2 t" label) from y -2.2 to 8.1, on the centre line at z 1.15.  Now one row per seat
# bay, measured on the LC3D interior: 43 seats, 17.8 m2 of free floor (half on the turntable), 6 pax/m2 = 150.
PAX_KG = 70
PAX_X = 0.55             # L/R nodes of a row: the load is spread across the floor, not on the centre line
# parts: name, passengers.  Seats fill first, the rest stands evenly.  Axle loads measured in game (rated 7 / 10 /
# 12.5 t): empty 4.6 / 4.8 / 9.3, 43 pax 5.2 / 5.6 / 11.0, 90 pax 6.0 / 7.3 / 11.8, 140 pax 6.8 / 9.1 / 12.7 t.
# 140 stops at the drive axle's rating (1% over); 150 would put 12.8 t on it.
PAX_LEVELS = (('mi5_o500ua_load', 90), ('mi5_o500ua_load_sentados', 43), ('mi5_o500ua_load_lotado', 140))
# seats, their mean y and CoG z (shell bottom + 0.30); standing area m2, its mean y and CoG z (floor + 0.95); frame stations
PAX_ROWS = [
    (3, -4.07, 1.64, 1.56, -3.80, 1.61, ('fm3', 'fm5')),
    (3, -2.92, 1.51, 1.68, -2.70, 1.69, ('fm5', 'fm6')),
    (0, -1.70, 0.00, 2.12, -1.76, 1.57, ('fm6', 'fm7')),
    (2, -0.66, 1.32, 0.98, -0.30, 1.57, ('fm7', 'fm8')),
    (2, 0.49, 1.33, 1.60, 0.53, 1.78, ('fm8', 'afm11')),
    (4, 1.49, 1.57, 0.75, 1.53, 1.52, ('afm13', 'afm15')),
    (4, 2.34, 1.90, 1.08, 2.54, 1.55, ('afm13', 'afm15', 'afm16')),
    (4, 3.39, 1.64, 1.52, 3.74, 1.53, ('afm13', 'afm15', 'afm16')),
    (0, 5.50, 0.00, 2.54, 5.27, 1.53, ('prfm', 'fm9')),            # rear section from here
    (0, 6.40, 0.00, 1.02, 6.22, 1.68, ('fm9', 'fm11')),
    (8, 7.40, 1.76, 0.72, 7.45, 2.09, ('fm11', 'fm13')),
    (4, 8.48, 2.01, 0.79, 8.56, 2.09, ('fm13', 'fm15', 'fm16')),
    (2, 9.30, 2.01, 1.10, 9.34, 2.09, ('fm13', 'fm15', 'fm16')),
    (2, 10.06, 2.01, 0.33, 9.87, 2.09, ('fm15', 'fm16', 'fm17')),
    (5, 11.04, 2.44, 0.00, 11.04, 2.09, ('fm16', 'fm17', 'fm18')),
]
FLEX_GROUPS = ["mi5_o500u_frame", "mi5_o500u_frame_upper", "mi5_o500u_side_L", "mi5_o500u_side_R",
               "mi5_o500u_frontpanel", "mi5_o500u_roof", "mi5_o500u_interior"]
GROUP_KEYS = ('group',)
RENAME_KEYS = ('breakGroup', 'deformGroup')
BEAM_SECTIONS = ('beams', 'triangles', 'torsionbars', 'torsionHydros', 'hydros', 'quads')


def log(*a):
    print('[artjb]', *a, flush=True)


# ------------------------------------------------------------------ load rigid
def load_rigid():
    parts, origin = {}, {}
    for f in sorted(glob.glob(os.path.join(VEH, '*.jbeam'))):
        if os.path.basename(f) == ART_FILE:
            continue
        d = jbeam_utils.loads(open(f, encoding='utf-8').read())
        for k, v in d.items():
            parts[k] = v; origin[k] = os.path.basename(f)
    return parts, origin


P, ORIGIN = load_rigid()


def pin_rear_axle():
    """2026-11-08: the rigid's rear axle got longer travel, front-like progressive rubber, collision-free rear
    wheel-well walls and an anti-roll bar (tools/batente_traseiro_curso.py). The articulado's rear and middle axles
    are cloned from those parts but carry different loads and have their own tuning, so they keep the parts as they
    were until that change is tuned and tested for the articulado."""
    pin = json.load(open(os.path.join(HERE, 'eixo_traseiro_ate_2026-11-08.json'), encoding='utf-8'))
    tris = {tuple(t) for t in pin.pop('_frame_tris_colidiveis')}
    P.update(pin)
    rows, out, i = P['mi5_o500u_frame']['triangles'], [], 0
    while i < len(rows):
        r = rows[i]
        # drop the NONCOLLIDABLE / restore pair wrapped around each of those triangles
        if (isinstance(r, dict) and r.get('triangleType') == 'NONCOLLIDABLE' and i + 2 < len(rows)
                and isinstance(rows[i + 1], list) and tuple(rows[i + 1][:3]) in tris and isinstance(rows[i + 2], dict)):
            out.append(rows[i + 1]); i += 3; continue
        out.append(r); i += 1
    P['mi5_o500u_frame']['triangles'] = out


pin_rear_axle()


def is_header(row):
    return isinstance(row, list) and row and all(isinstance(c, str) for c in row)


def ref_cols(header):
    return [i for i, c in enumerate(header) if c.endswith(':') and c not in ('[group]:', 'group:')]


def node_rows(part):
    for r in part.get('nodes', [])[1:]:
        if isinstance(r, list) and len(r) >= 4 and isinstance(r[1], (int, float)):
            yield r


NODEPOS, NODEPART = {}, {}
for pname, part in P.items():
    for r in node_rows(part):
        NODEPOS.setdefault(r[0], (r[1], r[2], r[3])); NODEPART.setdefault(r[0], pname)


def station(n):
    m = re.match(r'^([a-z]+?)(\d+)([a-z]*)$', n)
    return (m.group(1), int(m.group(2)), m.group(3)) if m else None


# ------------------------------------------------------------------ part roles
def part_tree(pname, out):
    out.add(pname)
    for row in P[pname].get('slots2', [])[1:]:
        if isinstance(row, list) and len(row) > 3:
            for cand in [row[3]] + [k for k, v in P.items() if v.get('slotType') in row[1]]:
                if cand and cand in P and cand not in out:
                    part_tree(cand, out)
    return out


REAR_ROOTS = ['mi5_o500u_axle_R', 'mi5_o500u_engine', 'mi5_o500u_engine_volvo_d8c', 'mi5_o500u_bumper_R',
              'mi5_o500u_fueltank', 'mi5_o500u_sidedoor_R', 'mi5_o500u_accessdoor_R', 'mi5_o500u_accessdoor_RL',
              'mi5_o500u_accessdoor_RR', 'mi5_o500u_enginedoor', 'mi5_o500u_exhaust', 'mi5_o500u_airfilter']
REAR_PARTS = set()
for r in REAR_ROOTS:
    if r in P:
        part_tree(r, REAR_PARTS)


# ------------------------------------------------------------------ node copies
def node_copies(n):
    """[(section, newname, dy)] for a rigid node referenced by a split part."""
    if n not in NODEPOS:
        return []
    pname = NODEPART[n]
    x, y, z = NODEPOS[n]
    if pname in REAR_PARTS:
        return [('R', n, 0.0)]          # their own slot moves them
    if pname not in SPLIT:
        return [('F', n, 0.0)]
    out = []
    if y < Y_F:
        out.append(('F', n, 0.0))
    if Y_A0 <= y <= Y_A1:
        d = y + L.SHIFT_M
        frame_ok = pname == 'mi5_o500u_frame' and abs(x) < 0.62 and z < 1.0 and d < L.PIVOT - 0.15
        if d <= PF_RING - 0.02 or frame_ok:
            out.append(('F', 'a' + n, L.SHIFT_M))
    if y >= Y_R:
        out.append(('R', ('b' + n) if y < Y_F else n, L.SHIFT_R))
    return out


COPY = {}
for n in NODEPOS:
    COPY[n] = node_copies(n)


def copy_in(n, sec):
    for s, nn, dy in COPY.get(n, []):
        if s == sec:
            return nn, dy
    return None


# station 9 -> 'a' station 11 (closes the front section)
ST11 = {}
for n in NODEPOS:
    s = station(n)
    if s and s[1] == 11 and NODEPART[n] in SPLIT and copy_in(n, 'F'):
        ST11[n] = s
S9MAP = {}
for n in NODEPOS:
    s = station(n)
    if not s or s[1] != 9 or NODEPART[n] not in SPLIT:
        continue
    cand = s[0] + '11' + s[2]
    if cand in ST11:
        S9MAP[n] = copy_in(cand, 'F')[0]; continue
    x, y, z = NODEPOS[n]
    best = None
    for m in ST11:
        mx, my, mz = NODEPOS[m]
        if mx * x < -0.01 or abs(abs(mx) - abs(x)) > 0.25:
            continue
        dd = abs(mx - x) + abs(mz - z)
        if dd < 0.30 and (best is None or dd < best[0]):
            best = (dd, m)
    if best:
        S9MAP[n] = copy_in(best[1], 'F')[0]

def wall_side(n):
    """'R' / 'L' for the outer wall columns below the roof, else None."""
    x, y, z = NODEPOS[n]
    if z >= 3.0:
        return None
    return 'R' if x < -1.0 else ('L' if x > 1.0 else None)


# wall columns moved onto the door edges: (section, side, rigid station) -> art y
JAMBS = {('F', 'R', 8): L.DOOR2[0], ('F', 'R', 11): L.DOOR2[1],
         ('R', 'R', 9): L.DOOR3[1], ('R', 'L', 9): L.DOORL2[1],
         ('R', 'L', 15): L.DOORL3[0], ('R', 'L', 16): L.DOORL3[1]}
MOVE_Y = {}
for n in NODEPOS:
    s_ = station(n)
    if not s_ or NODEPART[n] not in SPLIT or not wall_side(n):
        continue
    for sec_ in 'FR':
        c_ = copy_in(n, sec_)
        if c_ and (sec_, wall_side(n), s_[1]) in JAMBS:
            MOVE_Y[c_[0]] = JAMBS[(sec_, wall_side(n), s_[1])]

# door openings cut into the rigid walls: (section, side, stations of the bay)
OPEN_BAYS = [('F', 'R', {8, 9}), ('R', 'L', {15, 16})]
# rigid door bays that are plain walls here: (side, bay stations, template wall bay stations)
CLOSE_BAYS = [('R', (15, 16), (13, 14)), ('L', (9, 11), (11, 13))]


def opening_row(names, sec):
    """Wall rows spanning a door bay (sill and header beams stay)."""
    for bsec, side, sts in OPEN_BAYS:
        if bsec != sec:
            continue
        got, ok = set(), True
        for n in names:
            st = station(n)
            if not st or n not in NODEPOS or wall_side(n) != side or st[1] not in sts:
                ok = False
                break
            got.add(st[1])
        if not ok or got != sts:
            continue
        if len(names) == 2 and {station(n)[0] for n in names} in ({'fm'}, {'st'}):
            return False
        return True
    return False


def station_node(n, st, side):
    """Wall node of station st on the same side playing the role of rigid node n."""
    pre, _, suf = station(n)
    cand = pre + str(st) + suf
    if cand in NODEPOS and NODEPART[cand] in SPLIT and wall_side(cand) == side:
        return cand
    z = NODEPOS[n][2]
    best = None
    for m in NODEPOS:
        sm = station(m)
        if sm and sm[1] == st and NODEPART[m] in SPLIT and wall_side(m) == side:
            d = abs(NODEPOS[m][2] - z)
            if d < 0.25 and (best is None or d < best[0]):
                best = (d, m)
    return best[1] if best else None


def closing_rows(rows):
    """Wall rows for rigid door bays that are plain walls in the rear section (copied from a wall bay)."""
    header = rows[0]
    out = []
    for side, (a, b), (ta, tb) in CLOSE_BAYS:
        smap = {ta: a, tb: b}
        for row in rows[1:]:
            if isinstance(row, dict):
                out.append(copy.deepcopy(row))
                continue
            if not isinstance(row, list):
                continue
            refs = row_refs(header, row)
            names = [n for _, v in refs for n in (v if isinstance(v, list) else [v])]
            sts, ok = set(), bool(names)
            for n in names:
                st = station(n)
                if not st or n not in NODEPOS or wall_side(n) != side or st[1] not in smap:
                    ok = False
                    break
                sts.add(st[1])
            if not ok or sts != {ta, tb}:
                continue
            new, good, mapped = copy.deepcopy(row), True, []
            for i, v in refs:
                mm = []
                for n in (v if isinstance(v, list) else [v]):
                    t = station_node(n, smap[station(n)[1]], side)
                    c = copy_in(t, 'R') if t else None
                    if not c:
                        good = False
                        break
                    mm.append(c[0])
                if not good:
                    break
                mapped += mm
                new[i] = mm if isinstance(v, list) else mm[0]
            if good and len(set(mapped)) == len(mapped):
                out.append(new)
    return out if any(isinstance(x, list) for x in out) else []


# ------------------------------------------------------------------ row emission
class Renamer:
    """Groups that end up on both sections get '_t' in R."""
    def __init__(self):
        self.used = {'F': set(), 'R': set()}

    def note(self, sec, val):
        for g in (val if isinstance(val, list) else [val]):
            if isinstance(g, str) and g:
                self.used[sec].add(g)

    def dup(self):
        return self.used['F'] & self.used['R']


REN = Renamer()


def map_value(v, sec, extra=None):
    """Map node names in a value (str or list) to the section copy; None if missing."""
    if isinstance(v, str):
        if extra and v in extra:
            return extra[v]
        c = copy_in(v, sec)
        return c[0] if c else None
    if isinstance(v, list):
        out = []
        for x in v:
            m = map_value(x, sec, extra)
            if m is None:
                return None
            out.append(m)
        return out
    return v


def row_refs(header, row):
    refs = []
    for i in ref_cols(header):
        if i < len(row) and isinstance(row[i], (str, list)):
            refs.append((i, row[i]))
    return refs


def emit_section(sname, rows, sec, extra=None, skip=None, shift_xyz=False):
    """Copy a list section for one section: rows whose nodes all exist, renamed."""
    if not rows or not is_header(rows[0]):
        return None
    header = rows[0]
    out = [header]
    any_row = False
    state = {}
    for row in rows[1:]:
        if isinstance(row, dict):
            for k in GROUP_KEYS + RENAME_KEYS:
                if k in row:
                    state[k] = row[k]
            d = copy.deepcopy(row)
            for k in list(d.keys()):
                if k.endswith(':') and isinstance(d[k], (str, list)) and k not in ('[group]:',):
                    m = map_value(d[k], sec, extra)
                    if m is not None:
                        d[k] = m
            out.append(d)
            continue
        if not isinstance(row, list):
            continue
        new = copy.deepcopy(row)
        ok = True
        names = []
        for i, v in row_refs(header, row):
            m = map_value(v, sec, extra)
            if m is None:
                ok = False; break
            names += v if isinstance(v, list) else [v]
            new[i] = m
        if ok and isinstance(new[-1], dict):
            for k in list(new[-1].keys()):
                if k.endswith(':') and isinstance(new[-1][k], (str, list)):
                    m = map_value(new[-1][k], sec, extra)
                    if m is None:
                        ok = False; break
                    new[-1][k] = m
        if not ok:
            continue
        if skip and skip(row, names):
            continue
        for k, v in state.items():
            REN.note(sec, v)
        if isinstance(new[-1], dict):
            for k in GROUP_KEYS + RENAME_KEYS:
                if k in new[-1]:
                    REN.note(sec, new[-1][k])
        out.append(new)
        any_row = True
    return out if any_row else None


def emit_nodes(rows, sec):
    header = rows[0]
    out = [header]
    any_row = False
    state = {}
    for row in rows[1:]:
        if isinstance(row, dict):
            for k in GROUP_KEYS:
                if k in row:
                    state[k] = row[k]
            out.append(copy.deepcopy(row)); continue
        if not (isinstance(row, list) and len(row) >= 4 and isinstance(row[1], (int, float))):
            continue
        c = copy_in(row[0], sec)
        if not c or NODEPART.get(row[0]) not in SPLIT:
            continue
        new = copy.deepcopy(row)
        new[0] = c[0]
        ART_ORIGIN[c[0]] = NODEPART[row[0]]
        new[2] = round(MOVE_Y.get(c[0], row[2] + c[1]), 5)
        for v in state.values():
            REN.note(sec, v)
        if isinstance(new[-1], dict) and 'group' in new[-1]:
            REN.note(sec, new[-1]['group'])
        out.append(new); any_row = True
    return out if any_row else None


def shift_props(rows, dy):
    for r in rows[1:]:
        if isinstance(r, list) and r and isinstance(r[-1], dict):
            t = r[-1].get('baseTranslationGlobal')
            if t:
                t['y'] = round(t['y'] + dy, 6)
    return rows


def shift_cams(rows, dy):
    h = rows[0]
    if 'y' in h:
        iy = h.index('y')
        for r in rows[1:]:
            if isinstance(r, list) and len(r) > iy and isinstance(r[iy], (int, float)):
                r[iy] = round(r[iy] + dy, 6)
    return rows


def rename_groups(rows, dup):
    """R section: '_t' on duplicated node groups, break and deform groups."""
    def ren(v):
        if isinstance(v, list):
            return [ren(x) for x in v]
        return v + '_t' if isinstance(v, str) and v in dup else v
    for r in rows[1:]:
        d = r if isinstance(r, dict) else (r[-1] if isinstance(r, list) and r and isinstance(r[-1], dict) else None)
        if d:
            for k in GROUP_KEYS + RENAME_KEYS:
                if k in d:
                    d[k] = ren(d[k])
    return rows


ART_ORIGIN = {}
RESET = {'group': '', 'breakGroup': '', 'deformGroup': '', 'engineGroup': '', 'selfCollision': False,
         'collision': True, 'beamType': '|NORMAL', 'beamPrecompression': 1, 'beamLongBound': 1,
         'beamShortBound': 1, 'optional': False}


def reset_dict(rows):
    keys = set()
    for r in rows[1:]:
        if isinstance(r, dict):
            keys |= set(r.keys())
    return {k: RESET[k] for k in keys if k in RESET}


def station9_rows(rows):
    """Rigid rows between station 8 (kept) and station 9 (dropped from F), re-pointed to 'a'11."""
    header = rows[0]
    out = []
    for row in rows[1:]:
        if isinstance(row, dict):
            out.append(copy.deepcopy(row)); continue
        if not isinstance(row, list):
            continue
        refs = row_refs(header, row)
        names = [n for _, v in refs for n in (v if isinstance(v, list) else [v])]
        if not any(n in S9MAP for n in names) or opening_row(names, 'F'):
            continue
        new = copy.deepcopy(row)
        ok, mapped = True, []
        for i, v in refs:
            vv = v if isinstance(v, list) else [v]
            mm = []
            for n in vv:
                if n in S9MAP:
                    mm.append(S9MAP[n])
                elif n in NODEPOS and NODEPOS[n][1] < Y_F and copy_in(n, 'F') and copy_in(n, 'F')[1] == 0.0:
                    mm.append(copy_in(n, 'F')[0])
                else:
                    ok = False; break
            if not ok:
                break
            mapped += mm
            new[i] = mm if isinstance(v, list) else mm[0]
        if ok and len(set(mapped)) == len(mapped) and any(n not in S9MAP for n in names):
            out.append(new)
    return out if any(isinstance(x, list) for x in out) else []


SKIP_SECTIONS = {'information', 'slotType', 'slots', 'slots2', 'flexbodies', 'nodes'}


def split_part(pname):
    """F and R versions of every list section of a rigid part."""
    part = P[pname]
    res = {'F': {}, 'R': {}}
    if 'nodes' in part:
        for sec in 'FR':
            r = emit_nodes(part['nodes'], sec)
            if r:
                res[sec]['nodes'] = r
    for sname, rows in part.items():
        if sname in SKIP_SECTIONS or not isinstance(rows, list) or not rows or not is_header(rows[0]):
            continue
        has_refs = bool(ref_cols(rows[0])) or any(isinstance(x, dict) and any(k.endswith(':') for k in x) for x in rows[1:])
        secs = 'FR' if has_refs else 'F'
        if pname == 'mi5_o500u_sidedoor_L':
            secs = 'F'                  # its rear door becomes the clones L2 / L3
        for sec in secs:
            skip = (lambda row, names, sec=sec: opening_row(names, sec)) if sname in BEAM_SECTIONS else None
            r = emit_section(sname, rows, sec, skip=skip)
            if sec == 'F' and sname in BEAM_SECTIONS:
                add = station9_rows(rows)
                if add:
                    r = (r or [rows[0]]) + add
            if sec == 'R' and sname in ('beams', 'triangles'):
                add = closing_rows(rows)
                if add:
                    r = (r or [rows[0]]) + add
            if r:
                if sname == 'props':
                    shift_props(r, 0.0 if sec == 'F' else L.SHIFT_R)
                if sname.startswith('cameras'):
                    shift_cams(r, 0.0 if sec == 'F' else L.SHIFT_R)
                res[sec][sname] = r
    return res


# ------------------------------------------------------------------ assemble split parts
SPLIT_OUT = {p: split_part(p) for p in SPLIT if p in P}
DUP = REN.dup()
for p, res in SPLIT_OUT.items():
    for sname, rows in res['R'].items():
        rename_groups(rows, DUP)


def merge_sections(pname):
    """One art part body with F rows, then a reset, then R rows."""
    res = SPLIT_OUT[pname]
    out = {}
    for sname in list(res['F'].keys()) + [k for k in res['R'] if k not in res['F']]:
        f, r = res['F'].get(sname), res['R'].get(sname)
        rows = [f[0] if f else r[0]]
        if f:
            rows += f[1:]
        if r:
            rd = reset_dict(r)
            if f and rd:
                rows.append(rd)
            rows += r[1:]
        out[sname] = rows
    return out


# ------------------------------------------------------------------ helpers for new structure
NEWNODES = {}     # name -> (x,y,z)


def all_positions():
    pos = {}
    for p, res in SPLIT_OUT.items():
        for sec in 'FR':
            for r in res[sec].get('nodes', [])[1:]:
                if isinstance(r, list):
                    pos[r[0]] = (r[1], r[2], r[3])
    pos.update(NEWNODES)
    return pos


def copy_section(n):
    if n.startswith('pf'):
        return 'F'
    if n.startswith('pr'):
        return 'R'
    for p, res in SPLIT_OUT.items():
        for sec in 'FR':
            if n in NODESEC_CACHE.setdefault((p, sec), {r[0] for r in res[sec].get('nodes', [])[1:] if isinstance(r, list)}):
                return sec
    return None


NODESEC_CACHE = {}


def section_nodes(pos, sec, ylo, yhi, part_filter=None):
    out = []
    for n, (x, y, z) in pos.items():
        if ylo <= y <= yhi:
            out.append(n)
    return out


def nearest(pos, p, cands, k=3, side=True):
    x, y, z = p
    sc = []
    for n in cands:
        nx, ny, nz = pos[n]
        if side and nx * x < -0.05:
            continue
        sc.append(((nx - x) ** 2 + (ny - y) ** 2 + (nz - z) ** 2, n))
    sc.sort()
    return [n for _, n in sc[:k]]


def beam(a, b, **kw):
    return [a, b, kw] if kw else [a, b]


# end-frame ring profile (x, z): bottom right -> roof -> bottom left
RING = [('fmrr', -1.238, 0.505), ('fsrr', -1.238, 0.875), ('smrr', -1.238, 1.683), ('sprr', -1.238, 2.243),
        ('strr', -1.238, 2.865), ('ttrr', -1.141, 3.206), ('ttr', -0.413, 3.318), ('ttl', 0.413, 3.318),
        ('ttll', 1.141, 3.206), ('stll', 1.238, 2.865), ('spll', 1.238, 2.243), ('smll', 1.238, 1.683),
        ('fsll', 1.238, 0.875), ('fmll', 1.238, 0.505)]
RING_IN = [('fmr', -0.442, 0.514), ('fml', 0.442, 0.514)]


def ring_nodes(prefix, y):
    nodes = []
    for nm, x, z in RING + RING_IN:
        NEWNODES[prefix + nm] = (x, y, z)
        nodes.append(prefix + nm)
    return nodes


def ring_beams(prefix):
    names = [prefix + nm for nm, _, _ in RING]
    rows = []
    for i in range(len(names) - 1):
        rows.append(beam(names[i], names[i + 1]))
    fmr, fml = prefix + 'fmr', prefix + 'fml'
    rows += [beam(names[0], fmr), beam(fmr, fml), beam(fml, names[-1]),
             beam(fmr, names[1]), beam(fml, names[-2]), beam(fmr, names[-2]), beam(fml, names[1])]
    # cross bracing so the end frame keeps its shape (doorway in the middle stays open)
    for a, b in [('fsrr', 'smll'), ('fsll', 'smrr'), ('smrr', 'spll'), ('smll', 'sprr'), ('strr', 'ttr'),
                 ('stll', 'ttl'), ('sprr', 'ttr'), ('spll', 'ttl'), ('ttrr', 'ttl'), ('ttll', 'ttr'),
                 ('strr', 'stll'), ('fmrr', 'smrr'), ('fmll', 'smll'), ('smrr', 'strr'), ('smll', 'stll')]:
        rows.append(beam(prefix + a, prefix + b))
    return rows


def door_side_node(x, z):
    """End-frame column nodes facing a doorway (the rear frame has doors 3 and L2 right behind it)."""
    return abs(x) > 1.0 and 0.6 < z < 2.8


def connect_ring(prefix, pos, cands, k=3, doors=False):
    rows = []
    for nm, x, z in RING + RING_IN:
        if doors and door_side_node(x, z):
            continue
        n = prefix + nm
        for m in nearest(pos, pos[n], cands, k):
            rows.append(beam(n, m))
    return rows


def hull_tris(prefix, pos, cands, front, doors=False):
    """Collision skin between the end frame and the closest hull nodes."""
    rows = []
    hull = [prefix + nm for nm, _, _ in RING]
    near = [nearest(pos, pos[h], cands, 1)[0] for h in hull]
    for i in range(len(hull) - 1):
        if doors and (door_side_node(*[RING[i][1], RING[i][2]]) or door_side_node(RING[i + 1][1], RING[i + 1][2])):
            continue
        a, b, c, d = hull[i], hull[i + 1], near[i + 1], near[i]
        tri = [[a, b, c], [a, c, d]] if front else [[a, c, b], [a, d, c]]
        for t in tri:
            if len(set(t)) == 3:
                rows.append(t)
    return rows


# ------------------------------------------------------------------ end frames, joint, bellows
def build_joint():
    pos = all_positions()
    nodes, beams, tris, hydros = [], [], [], []
    front_cands = [n for n, (x, y, z) in pos.items() if 1.6 <= y <= PF_RING - 0.05 and not n.startswith(('pf', 'pr', 'j'))]
    rear_cands = [n for n, (x, y, z) in pos.items() if PR_RING + 0.05 <= y <= 7.0 and not n.startswith(('pf', 'pr', 'j'))]
    pf = ring_nodes('pf', PF_RING)
    pr = ring_nodes('pr', PR_RING)
    pos = all_positions()
    for n in pf:
        nodes.append(('F', n))
    for n in pr:
        nodes.append(('R', n))
    beams += ring_beams('pf') + ring_beams('pr')
    beams += connect_ring('pf', pos, front_cands) + connect_ring('pr', pos, rear_cands, doors=True)
    tris += hull_tris('pf', pos, front_cands, True) + hull_tris('pr', pos, rear_cands, False, doors=True)

    # turntable joint: front plate F - yaw axis - turntable T - pitch axis - rear frame R
    P0, z0 = L.PIVOT, L.JOINT_Z
    J = {
        'jfl': (0.48, P0 - 0.70, z0), 'jfr': (-0.48, P0 - 0.70, z0), 'jfcl': (0.30, P0 - 0.30, z0),
        'jfcr': (-0.30, P0 - 0.30, z0), 'jfu': (0.0, P0 - 0.55, 1.05), 'jfdl': (0.72, P0 - 0.55, z0 + 0.02),
        'jfdr': (-0.72, P0 - 0.55, z0 + 0.02),
        'ja0': (0.0, P0, z0), 'ja1': (0.0, P0, 1.12),
        'jtl': (0.55, P0, z0), 'jtr': (-0.55, P0, z0), 'jtb': (0.0, P0 + 0.42, z0), 'jtf': (0.0, P0 - 0.42, z0),
        'jtu': (0.0, P0 + 0.20, 0.95),
        'jrl': (0.48, P0 + 0.72, z0), 'jrr': (-0.48, P0 + 0.72, z0), 'jrul': (0.40, P0 + 0.62, 0.95),
        'jrur': (-0.40, P0 + 0.62, 0.95),
    }
    NEWNODES.update(J)
    pos = all_positions()
    for n in ('jfl', 'jfr', 'jfcl', 'jfcr', 'jfu', 'jfdl', 'jfdr', 'ja0', 'ja1'):
        nodes.append(('JF', n))
    for n in ('jtl', 'jtr', 'jtb', 'jtf', 'jtu'):
        nodes.append(('JT', n))
    for n in ('jrl', 'jrr', 'jrul', 'jrur'):
        nodes.append(('JR', n))
    jb = []
    ffr = [n for n, (x, y, z) in pos.items() if 2.0 <= y <= L.PIVOT - 0.15 and z < 1.0 and abs(x) < 0.9
           and copy_section(n) == 'F'] + ['pffmr', 'pffml', 'pffsrr', 'pffsll']
    F = ['jfl', 'jfr', 'jfcl', 'jfcr', 'jfu', 'jfdl', 'jfdr', 'ja0', 'ja1']
    for i, a in enumerate(F):
        for b in F[i + 1:]:
            jb.append(beam(a, b))
    for a in F:
        for m in nearest(pos, pos[a], ffr, 3, side=False):
            jb.append(beam(a, m))

    T = ['jtl', 'jtr', 'jtb', 'jtf', 'jtu']
    tb = []
    for i, a in enumerate(T):
        for b in T[i + 1:]:
            tb.append(beam(a, b))
    yaw = [beam(t, a) for t in T for a in ('ja0', 'ja1')]
    rfr = [n for n, (x, y, z) in pos.items() if L.PIVOT + 0.15 <= y <= 6.3 and z < 1.0 and abs(x) < 0.9
           and copy_section(n) == 'R'] + ['prfmr', 'prfml', 'prfsrr', 'prfsll']
    R = ['jrl', 'jrr', 'jrul', 'jrur']
    rb = []
    for i, a in enumerate(R):
        for b in R[i + 1:]:
            rb.append(beam(a, b))
    for a in R:
        for m in nearest(pos, pos[a], rfr, 3, side=False):
            rb.append(beam(a, m))
    # the rear section has doorways on both sides right behind its end frame: the joint plate is
    # tied straight to the frame rails behind them, like the real turntable sub-frame
    for a in R:
        for m in ('fm9r', 'fm9l'):
            if m in pos:
                rb.append(beam(a, m))
    # sub-frame truss of the rear end frame (separate from the joint break group)
    subframe = []
    near_ = [n for n in ('prfmr', 'prfml', 'prfsrr', 'prfsll', 'prfmrr', 'prfmll') if n in pos]
    far_ = [n for n in ('fm9r', 'fm9l', 'fm11r', 'fm11l', 'fs11r', 'fs11l', 'sb9rr', 'sb9ll', 'fm9rr', 'fm9ll') if n in pos]
    for a in near_:
        for m in far_:
            subframe.append(beam(a, m))
    pitch = [beam(r, t) for r in R for t in ('jtl', 'jtr')]

    def rot_yaw(p, a):
        x, y, z = p
        dy = y - P0
        return (x * math.cos(a) - dy * math.sin(a), P0 + x * math.sin(a) + dy * math.cos(a), z)

    def rot_pitch(p, a):
        x, y, z = p
        dy, dz = y - P0, z - z0
        return (x, P0 + dy * math.cos(a) - dz * math.sin(a), z0 + dy * math.sin(a) + dz * math.cos(a))

    def dist(a, b):
        return math.sqrt(sum((a[i] - b[i]) ** 2 for i in range(3)))

    def bounds(fixed, moving, rot, amax):
        l0 = dist(J[fixed], J[moving])
        ls = [dist(J[fixed], rot(J[moving], s * amax)) for s in (-1, 1)]
        return round(max(ls) / l0 - 1, 4), round(1 - min(ls) / l0, 4)
    # pitch stops (+-9 degrees) between the turntable top and the rear frame
    pstop = []
    for rn in ('jrul', 'jrur'):
        lb, sb = bounds('jtu', rn, rot_pitch, math.radians(9))
        pstop.append(beam('jtu', rn, beamLongBound=lb, beamShortBound=sb))
    # hydraulic dampers of the joint (yaw): front plate -> turntable sides, stops at +-50 degrees
    damp = []
    for fx, tn, side in (('jfdl', 'jtl', 'l'), ('jfdr', 'jtr', 'r')):
        lb, sb = bounds(fx, tn, rot_yaw, math.radians(50))
        damp.append(beam(fx, tn, tag='mi5a_hidr_' + side, name='mi5a_hidr_' + side, beamLongBound=lb, beamShortBound=sb))
    log('joint stops: pitch', pstop, 'yaw', damp)
    # bellows middle ring, carried by both end frames
    mids = []
    mb = []
    for nm, x, z in RING:
        n = 'sf' + nm
        sx = x * 0.96
        NEWNODES[n] = (round(sx, 4), L.PIVOT, z if z < 3.0 else z - 0.04)
        mids.append(n)
    for i, (nm, _, _) in enumerate(RING):
        n = 'sf' + nm
        mb.append(beam(n, 'pf' + nm)); mb.append(beam(n, 'pr' + nm))
        if i:
            mb.append(beam(n, 'sf' + RING[i - 1][0]))
    # On the inside of a turn the end frames close in, the two soft beams of each ring node go into
    # compression and the node buckled outward (0.55 m at 22 deg; the bellows folded out of the body
    # and the roof ring sagged 10-17 cm).  Tied to the yaw axis ja0-ja1 the ring keeps its radius and
    # height and only turns about the pivot, so it stays on the bisector at half the joint angle.
    rad = [beam('sf' + nm, a) for nm, _, _ in RING for a in ('ja0', 'ja1')]
    return dict(nodes=nodes, ring_beams=beams, tris=tris, joint_F=jb, joint_T=tb, yaw=yaw, joint_R=rb, pitch=pitch, subframe=subframe,
                pstop=pstop, damp=damp, mids=mids, mid_beams=mb, mid_axis=rad)


# ------------------------------------------------------------------ middle axle clones
def ren_wheel(s):
    if not isinstance(s, str):
        return s
    if s == 'rear':
        return 'mid'
    if s == 'rightRearKneeling':
        return 'rightMidKneeling'
    for a, b in (('_RL', '_ML'), ('_RR', '_MR'), ('RL1', 'ML1'), ('RR1', 'MR1'), ('RL2', 'ML2'), ('RR2', 'MR2'),
                 ('rearLeft', 'midLeft'), ('rearRight', 'midRight'), ('batente_', 'batente_M')):
        s = s.replace(a, b)
    return s


def mid_name(n):
    if NODEPART.get(n) in MID_SRC:
        return 'a' + n
    if NODEPART.get(n) in SPLIT:
        c = copy_in(n, 'F')
        return c[0] if c else None
    return n


def clone_mid(src, dst):
    part = copy.deepcopy(P[src])
    part['information'] = dict(part.get('information', {}), name=part.get('information', {}).get('name', src) + ' (eixo intermediario)')
    part['slotType'] = dst.replace('_steel', '')
    if 'slots2' in part:
        rows = [part['slots2'][0]]
        for row in part['slots2'][1:]:
            if not isinstance(row, list):
                continue
            t = row[1][0] if row[1] else ''
            if t in ('mi5_o500u_differential_R', 'brakepad_R'):
                continue
            mapped = {'mi5_o500u_brake_R': 'mi5_o500ua_brake_M', 'mi5_o500u_wheel_R': 'mi5_o500ua_wheel_M',
                      'mi5_o500u_wheeldata_R': 'mi5_o500ua_wheeldata_M', 'mi5_o500u_shock_R': 'mi5_o500ua_shock_M',
                      'mi5_o500u_airbag_R': 'mi5_o500ua_airbag_M'}.get(t, t)
            nd = 'mi5_o500ua_wheel_M_steel' if mapped == 'mi5_o500ua_wheel_M' else mapped
            new = [mapped, [mapped], [], nd if mapped != t else row[3], row[4].replace('Rear', 'Middle') if isinstance(row[4], str) else row[4]]
            if len(row) > 5 and isinstance(row[5], dict):
                new.append(row[5])
            rows.append(new)
        part['slots2'] = rows
    if src == 'mi5_o500u_wheeldata_R':
        # undriven axle, but the dual pairs must stay locked like the rigid's dually hubs: the shared
        # wheel mesh is bound to both wheels, and two free-rolling halves drift apart and tear it into spikes
        pt = [["type", "name", "inputName", "inputIndex"]]
        for s in ('L', 'R'):
            pt.append(["differential", "differential_M" + s, "dummy", 0,
                       {"diffType": "dually", "gearRatio": 1, "lockTorque": 2000000, "friction": 2, "dynamicFriction": 0.005,
                        "uiName": "Middle %s Dually Hub" % ('Left' if s == 'L' else 'Right'), "defaultVirtualInertia": 2}])
            for i in (1, 2):
                pt.append(["shaft", "wheelaxle_M%s%d" % (s, i), "differential_M" + s, i,
                           {"connectedWheel": "M%s%d" % (s, i), "breakTriggerBeam": "axle_M%s%d" % (s, i),
                            "uiName": "Middle %s Axle" % ('Left' if s == 'L' else 'Right'), "friction": 0.5}])
        part['powertrain'] = pt
    if src == 'mi5_o500u_brake_R':
        part['controller'] = [["fileName"], ["pneumatics/airbrakes", {"name": "airbrakes_M"}]]
        ab = part.pop('airbrakes_R')
        ab['brakedWheels'] = ['ML1', 'MR1']
        ab['soundNode:'] = ['aax3']
        part['airbrakes_M'] = ab

    def walk(x, key=None):
        if isinstance(x, dict):
            return {k: walk(v, k) for k, v in x.items()}
        if isinstance(x, list):
            return [walk(v, key) for v in x]
        if isinstance(x, str):
            if x in NODEPOS:
                m = mid_name(x)
                return m if m else x
            return ren_wheel(x)
        return x
    for sname in list(part.keys()):
        if sname in ('information', 'slotType', 'slots2'):
            continue
        if sname == 'flexbodies':
            # mesh names stay (the middle axle wears the rear wheel meshes); only the groups are renamed
            rows = [part[sname][0]]
            for r in part[sname][1:]:
                if isinstance(r, list) and r and r[0] != 'mesh':
                    r = [v if i == 0 else walk(v) for i, v in enumerate(r)]
                    # the wheel meshes sit on the rigid rear axle: move them onto the middle axle
                    while len(r) < 3:
                        r.append([])
                    opt = r[3] if len(r) > 3 and isinstance(r[3], dict) else {}
                    opt['pos'] = {"x": 0, "y": L.SHIFT_M, "z": 0}
                    r = r[:3] + [opt]
                rows.append(r)
            part[sname] = rows
            continue
        if sname == 'nodes':
            rows = [part['nodes'][0]]
            for r in part['nodes'][1:]:
                if isinstance(r, list) and len(r) >= 4 and isinstance(r[1], (int, float)):
                    rows.append(['a' + r[0], r[1], round(r[2] + L.SHIFT_M, 5), r[3]] + [walk(v) for v in r[4:]])
                else:
                    rows.append(walk(r))
            part['nodes'] = rows
        else:
            part[sname] = walk(part[sname])
    if src == 'mi5_o500u_shock_R':
        scale_damping(part, MID_DAMP)
    elif src == 'mi5_o500u_fueltank':
        part['information']['name'] = 'Tanque de combustivel (secao dianteira, entre os eixos)'
    return part


DAMP_KEYS = ('beamDamp', 'beamDampRebound', 'beamDampFast', 'beamDampReboundFast')


def scale_damping(part, k):
    """Shock absorber rows: every damping value (row options and section defaults) x k."""
    for r in part.get('beams', [])[1:]:
        d = r if isinstance(r, dict) else (r[-1] if isinstance(r, list) and r and isinstance(r[-1], dict) else None)
        if d:
            for key in DAMP_KEYS:
                if isinstance(d.get(key), (int, float)):
                    d[key] = round(d[key] * k, 1)


def node_weights(part):
    """[(row, effective nodeWeight)] for the node rows of a part (section defaults tracked)."""
    out, cur = [], 25
    for r in part.get('nodes', [])[1:]:
        if isinstance(r, dict):
            if isinstance(r.get('nodeWeight'), (int, float)):
                cur = r['nodeWeight']
            continue
        if isinstance(r, list) and len(r) >= 4 and isinstance(r[1], (int, float)):
            opt = r[4] if len(r) > 4 and isinstance(r[4], dict) else {}
            out.append((r, opt.get('nodeWeight', cur)))
    return out


def set_weight(r, w):
    if len(r) > 4 and isinstance(r[4], dict):
        r[4]['nodeWeight'] = round(w, 3)
    else:
        r.append({'nodeWeight': round(w, 3)})


def move_mass(src_parts, src_pred, k, dst_parts, dst_pred, extra=0.0, label=''):
    """Take k of the mass of the selected source nodes (plus 'extra' kg) and spread it evenly
    over the selected destination nodes."""
    moved = 0.0
    for p in src_parts:
        for r, w in node_weights(p):
            if isinstance(w, (int, float)) and src_pred(r):
                set_weight(r, w * (1 - k)); moved += w * k
    dst = [(r, w) for p in dst_parts for r, w in node_weights(p) if isinstance(w, (int, float)) and dst_pred(r)]
    add = (moved + extra) / max(1, len(dst))
    for r, w in dst:
        set_weight(r, w + add)
    log('mass %s: %.0f kg moved + %.0f kg added over %d nodes' % (label, moved, extra, len(dst)))


# ------------------------------------------------------------------ doors 2 and 3 (clones of pd2)
def clone_door(prefix, dy, sec, label, src_part='mi5_o500u_sidedoor_R', old='pd2', side='R', other=None):
    src = copy.deepcopy(P[src_part])
    pos = all_positions()
    own = {r[0] for r in node_rows(src) if r[0].startswith(old)}
    STRUCT = ('mi5_o500u_frame', 'mi5_o500u_body', 'mi5_o500u_roof', 'mi5_o500u_interior')
    ok = lambda n: ART_ORIGIN.get(n) in STRUCT or n.startswith(('pf', 'pr'))
    sgn = -1 if side == 'R' else 1
    if sec == 'F':
        cands = [n for n, (x, y, z) in pos.items() if x * sgn > 0.3 and -2.6 <= y <= 3.2 and ok(n) and not n.startswith('pr')]
    else:
        cands = [n for n, (x, y, z) in pos.items() if x * sgn > 0.3 and PR_RING - 0.1 <= y <= 11.5 and ok(n) and not n.startswith('pf')]

    def keep(row):
        txt = json.dumps(row)
        return not (other and other in txt)
    remap = {}

    def target(n):
        if n in own:
            return n.replace(old, prefix)
        if n in remap:
            return remap[n]
        x, y, z = NODEPOS[n]
        p = (x, y + dy, z)
        best, bd = None, 1e9
        for m in cands:
            mx, my, mz = pos[m]
            d = (abs(mx - p[0]) * 2.0) ** 2 + (my - p[1]) ** 2 + (abs(mz - p[2]) * 1.5) ** 2
            if d < bd:
                bd, best = d, m
        remap[n] = best
        return best

    def walk(x, key=None):
        if isinstance(x, dict):
            return {k: walk(v, k) for k, v in x.items()}
        if isinstance(x, list):
            return [walk(v, key) for v in x]
        if isinstance(x, str):
            if x in NODEPOS:
                return target(x)
            return x.replace(old, prefix)
        return x
    part = {'information': {'authors': 'conversao local Millenium V', 'name': label, 'value': 2200},
            'slotType': 'mi5_o500ua_' + prefix}
    for sname, rows in src.items():
        if sname in ('information', 'slotType', 'slots2'):
            continue
        if other and sname.startswith(other):
            continue
        if sname == 'nodes':
            out = [rows[0]]
            for r in rows[1:]:
                if isinstance(r, list) and len(r) >= 4 and isinstance(r[1], (int, float)):
                    if r[0] in own:
                        out.append([r[0].replace(old, prefix), r[1], round(r[2] + dy, 5), r[3]] + r[4:])
                elif keep(r):
                    out.append(walk(r))
            part['nodes'] = out
        elif isinstance(rows, list):
            kept = [rows[0]] + [r for r in rows[1:] if isinstance(r, dict) or keep(r)] if rows and is_header(rows[0]) else rows
            kept = walk(kept)
            if kept and is_header(kept[0]) and ref_cols(kept[0]):
                rc = ref_cols(kept[0])
                kept = [kept[0]] + [r for r in kept[1:] if not isinstance(r, list) or
                                    len({r[i] for i in rc if i < len(r) and isinstance(r[i], str)}) ==
                                    len([i for i in rc if i < len(r) and isinstance(r[i], str)])]
            part[sname] = shift_props(kept, dy) if sname == 'props' else kept
        else:
            part[sname] = walk(rows)
    ctl = part.get('controller')
    if ctl:
        for r in ctl[1:]:
            if isinstance(r, list) and len(r) > 1 and isinstance(r[1], dict) and 'name' in r[1]:
                r[1]['name'] = r[1]['name'].replace(old, prefix)
    for k in list(part.keys()):
        if k.startswith(old):
            part[k.replace(old, prefix)] = part.pop(k)
    log(label, 'external nodes:', remap)
    return part


# ------------------------------------------------------------------ light / recursos slots
def light_slots(body_slots):
    out = []
    for row in body_slots[1:]:
        if not isinstance(row, list):
            continue
        opts = row[5] if len(row) > 5 and isinstance(row[5], dict) else {}
        var = opts.get('variables', {})
        if '$nodeRef' not in var:
            continue
        nref = var['$nodeRef']
        for sec, nn, dy in COPY.get(nref, [('F', nref, 0.0)]):
            v = dict(var)
            ok = True
            for k in ('$nodeRef', '$nodeX', '$nodeY'):
                if k in v:
                    c = copy_in(v[k], sec)
                    if not c:
                        ok = False; break
                    v[k] = c[0]
            if not ok:
                continue
            v['$posY'] = round(var['$posY'] + dy, 6)
            if sec == 'R' and v.get('$deformGroup') in DUP:
                v['$deformGroup'] += '_t'
            name = row[0] + ('' if dy == 0 else ('_m' if dy < 0 else '_t'))
            if any(r[0] == name for r in out):
                continue
            out.append([name] + row[1:5] + [dict(opts, variables=v)])
    return out


# ------------------------------------------------------------------ OM 457 LA (engine of the O 500 UA 2836)
# net torque at the flywheel, same method as tools/gen_volvo_jbeam.py: base(rpm) * turbo coef(rpm)
# - friction - dynamicFriction * rad/s, with the turbo coefficients measured for the OM 926 turbo.
# Targets: 1.600 Nm from 1.100 to 1.400 rpm, 265 kW (360 cv) at 2.000 rpm.
OM457_TARGET = [(0, 0.0), (200, None), (400, None), (650, None), (800, None), (1000, 1480.0), (1100, 1600.0),
                (1400, 1600.0), (1600, 1530.0), (1800, 1410.0), (2000, 1265.0), (2200, 1090.0), (2400, 720.0),
                (2600, 300.0)]


def build_om457():
    import gen_volvo_jbeam as GV
    eng = copy.deepcopy(P['mi5_o500u_engine'])
    me = eng['mainEngine']
    base = [(r[0], r[1]) for r in me['torque'][1:] if isinstance(r, list)]

    def fr(rpm):
        return me['friction'] + me['dynamicFriction'] * rpm * math.pi / 30

    def coef(rpm):
        pts = GV.TURBO_COEFS
        if rpm <= pts[0][0]:
            return pts[0][1]
        if rpm >= pts[-1][0]:
            return pts[-1][1]
        return GV.interp(pts, rpm)
    torque = [["rpm", "torque"]]
    for rpm, tgt in OM457_TARGET:
        if tgt is None:
            tgt = (GV.interp(base, rpm) * coef(rpm) - fr(rpm)) * 1.45
        gross = tgt + fr(rpm) if rpm > 0 else 0.0
        torque.append([rpm, round(gross / coef(rpm), 1)])
    me['torque'] = torque
    me.update(uiName='OM 457 LA', idleRPM=600, inertia=3.2, maxTorqueRating=4200, maxOverTorqueDamage=1800)
    eng['information'] = dict(eng.get('information', {}), name='Mercedes-Benz OM 457 LA 12.0L - 360 cv (O 500 UA)', value=26000)
    # Som proprio: o OM 926 do rigido mudou para o diesel moderno em 01/11/2026, o articulado segue com o de antes
    eng.pop('variables', None)
    # o zumbido de aspirador (mi5_aspirador, 08/11/2026) e so do OM 926 do rigido
    eng.pop('controller', None)
    eng['soundConfig'].update(sampleName='I6D_bus_engine', mainGain=-2, lowShelfGain=0, lowShelfFreq=80,
                              highShelfGain=4, highShelfFreq=4500, eqLowGain=-3, eqHighGain=-8)
    eng['soundConfigExhaust'].update(sampleName='I6D_semi_exhaust', mainGain=-1, lowShelfGain=4,
                                     highShelfGain=6, eqFundamentalGain=2)
    log('OM 457 LA base torque', torque[1:])
    return eng


# ------------------------------------------------------------------ main assembly
def build():
    J = build_joint()
    art = {}
    rig_main = P['mi5_o500u']
    main = copy.deepcopy(rig_main)
    main['information'] = {'authors': 'BeamNG (estrutura base); conversao local Millenium V articulado',
                           'name': 'Caio Millenium V Articulado - Mercedes-Benz O 500 UA'}
    main['slots2'] = [["name", "allowTypes", "denyTypes", "default", "description"],
                      ["mi5_o500ua_frame", ["mi5_o500ua_frame"], [], "mi5_o500ua_frame", "Chassi articulado", {"coreSlot": True}],
                      ["mi5_o500ua_load", ["mi5_o500ua_load"], [], "", "Carga de passageiros"]]
    main['variables'] = copy.deepcopy(rig_main['variables']) + [
        ["$mi5a_atc", "range", "%", "Articulacao", 100, 30, 150, "Rigidez do controle da junta (ATC)",
         "Amortecimento hidraulico da articulacao em funcao da velocidade", {"stepDis": 5}],
        ["$mi5a_angulo", "range", "deg", "Articulacao", 50, 40, 53, "Angulo maximo da junta",
         "Batente mecanico da articulacao", {"stepDis": 1}]]
    main['controller'] = copy.deepcopy(rig_main['controller']) + [
        ["mi5_articulacao", {"atc": "$mi5a_atc", "anguloMax": "$mi5a_angulo",
                             "frontNodes": ["fm4r", "fm4l", "afm16r", "afm16l"],
                             "rearNodes": ["fm9r", "fm9l", "fm18r", "fm18l"],
                             "midLeft": "midLeft", "midRight": "midRight",
                             "rearLeft": "rearLeft", "rearRight": "rearRight",
                             "alarmNode": "jtb"}]]
    asd = main['airSuspensionData']
    asd += [["midLeft", "airbag_ML1", "midLeft"], ["midRight", "airbag_MR1", "midRight"]]
    main['airbagCrossFlow'] += [["mid", 0.008], ["rightMidKneeling", 0.008]]
    main['airbagBeamSoundData'] += [
        ["midLeft", "event:>Vehicle>Pneumatics>Suspension_Up", "event:>Vehicle>Pneumatics>Suspension_Down", 1, 1, "aab1l"],
        ["midRight", "event:>Vehicle>Pneumatics>Suspension_Up", "event:>Vehicle>Pneumatics>Suspension_Down", 1, 1, "aab1r"]]
    art['mi5_o500ua'] = main

    # -------- frame
    frame = {'information': {'authors': 'BeamNG (estrutura base); conversao local Millenium V articulado',
                             'name': 'Chassi articulado O 500 UA (junta giratoria com ATC)', 'value': 90000},
             'slotType': 'mi5_o500ua_frame'}
    rf = P['mi5_o500u_frame']
    def rear_slot(name, desc, opts=None):
        o = {'nodeMove': MOVE_R}
        o.update(opts or {})
        dflt = next((r[3] for r in rf['slots2'][1:] if isinstance(r, list) and r[0] == name), name)
        if name == 'mi5_o500u_engine':
            dflt = 'mi5_o500ua_engine_om457'
        return [name, [name], [], dflt, desc, o]
    frame['slots2'] = [["name", "allowTypes", "denyTypes", "default", "description"],
                       ["mi5_o500u_ABS", ["mi5_o500u_ABS"], [], "mi5_o500u_ABS", "ABS"],
                       ["mi5_o500u_safety", ["mi5_o500u_safety"], [], "mi5_o500u_safety", "Seguranca"],
                       ["mi5_o500u_axle_F", ["mi5_o500u_axle_F"], [], "mi5_o500u_axle_F", "Eixo dianteiro"],
                       ["mi5_o500ua_axle_M", ["mi5_o500ua_axle_M"], [], "mi5_o500ua_axle_M", "Eixo intermediario (ZF AVN 132)"],
                       rear_slot("mi5_o500u_axle_R", "Eixo traseiro de tracao"),
                       rear_slot("mi5_o500u_engine", "Motor"),
                       ["mi5_o500ua_body", ["mi5_o500ua_body"], [], "mi5_o500ua_body", "Carroceria articulada"],
                       ["mi5_o500u_bumper_F", ["mi5_o500u_bumper_F"], [], "mi5_o500u_bumper_F", "Para-choque dianteiro"],
                       rear_slot("mi5_o500u_bumper_R", "Para-choque traseiro"),
                       ["mi5_o500ua_fueltank", ["mi5_o500ua_fueltank"], [], "mi5_o500ua_fueltank",
                        "Tanque de combustivel (secao dianteira)"]]
    frame['refNodes'] = copy.deepcopy(rf['refNodes'])
    frame['cameraExternal'] = dict(rf.get('cameraExternal', {}), distance=21, distanceMin=6,
                                   offset={"x": 0.0, "y": 3.0, "z": 1.4})
    frame['cameraChase'] = dict(rf.get('cameraChase', {}), distance=17, distanceMin=9,
                                offset={"x": 0.0, "y": 2.6, "z": 2.0})
    body_f = merge_sections('mi5_o500u_frame')
    for k, v in body_f.items():
        frame[k] = v
    # joint nodes and beams live in the frame
    fn = frame['nodes']
    fn += [{"group": ""}, {"selfCollision": False}, {"collision": False}, {"frictionCoef": 0.5},
           {"nodeMaterial": "|NM_METAL"}, {"group": "mi5a_junta_F"}, {"nodeWeight": JOINT_W['F']}]
    pos = all_positions()
    for sec, n in J['nodes']:
        if sec == 'JF':
            fn.append([n] + [round(c, 5) for c in pos[n]])
    fn += [{"group": "mi5a_junta_T"}, {"nodeWeight": JOINT_W['T']}]
    for sec, n in J['nodes']:
        if sec == 'JT':
            fn.append([n] + [round(c, 5) for c in pos[n]])
    fn += [{"group": "mi5a_junta_R"}, {"nodeWeight": JOINT_W['R']}]
    for sec, n in J['nodes']:
        if sec == 'JR':
            fn.append([n] + [round(c, 5) for c in pos[n]])
    fn += [{"group": ""}, {"nodeWeight": 25}]
    fb = frame['beams']
    fb += [{"beamPrecompression": 1, "beamType": "|NORMAL", "beamLongBound": 1, "beamShortBound": 1},
           {"breakGroup": "mi5a_junta"}, {"deformGroup": ""},
           {"beamSpring": 26001000, "beamDamp": 3500}, {"beamDeform": 1800000, "beamStrength": 4500000}]
    fb += J['joint_F'] + J['joint_T'] + J['yaw'] + J['joint_R'] + J['pitch']
    fb += [{"beamSpring": PITCH_K, "beamDamp": PITCH_D, "beamType": "|BOUNDED", "beamLimitSpring": 9001000,
            "beamLimitDamp": 20000, "beamLongBound": 0.135, "beamShortBound": 0.135, "beamDeform": "FLT_MAX",
            "beamStrength": "FLT_MAX"}]
    fb += J['pstop']
    fb += [{"beamSpring": 0, "beamDamp": 20000, "beamType": "|BOUNDED", "beamLimitSpring": 15001000,
            "beamLimitDamp": 20000, "beamLongBound": 0.60, "beamShortBound": 0.55}]
    fb += J['damp']
    fb += [{"beamPrecompression": 1, "beamType": "|NORMAL", "beamLongBound": 1, "beamShortBound": 1,
            "breakGroup": "", "beamLimitSpring": 0, "beamLimitDamp": 0}]
    frame['flexbodies'] = [["mesh", "[group]:", "nonFlexMaterials"],
                           ["mi5a_chassi_F", FLEX_GROUPS + ["mi5a_junta_F"], []],
                           ["mi5a_chassi_R", [g + '_t' if g in DUP else g for g in FLEX_GROUPS] + ["mi5a_junta_R"], []],
                           # LC3D turntable plate: fixed to the front section, its round end turns under the rear
                           ["mi5a_giratorio_F", ["mi5a_junta_F"], []]]
    art['mi5_o500ua_frame'] = frame

    # -------- body
    rb = P['mi5_o500u_body']
    body = {'information': {'authors': 'BeamNG (estrutura base); conversao local Millenium V articulado',
                            'name': 'Carroceria Millenium V articulada (18,45 m)', 'value': 120000},
            'slotType': 'mi5_o500ua_body'}
    for k in ('sounds', 'soundscape', 'components', 'glowMap', 'mirrors'):
        if k in rb:
            body[k] = copy.deepcopy(rb[k])
    slots = [rb['slots2'][0]]
    rear_names = {'mi5_o500u_sidedoor_R', 'mi5_o500u_accessdoor_RR', 'mi5_o500u_accessdoor_RL',
                  'mi5_o500u_accessdoor_R', 'mi5_o500u_enginedoor', 'mi5_o500u_exhaust', 'mi5_o500u_airfilter',
                  'mi5_o500u_sign_R'}
    replaced = {'mi5_o500u_interior': 'mi5_o500ua_interior', 'mi5_o500u_roof': 'mi5_o500ua_roof',
                'mi5_o500u_sidedoor_L': 'mi5_o500ua_sidedoor_L', 'mi5_o500u_glass': 'mi5_o500ua_glass',
                'mi5_o500u_letreiro': 'mi5_o500ua_letreiro', 'mi5_o500u_cabine': 'mi5_o500ua_cabine'}
    for row in rb['slots2'][1:]:
        if not isinstance(row, list):
            continue
        name = row[0]
        opts = row[5] if len(row) > 5 and isinstance(row[5], dict) else None
        if opts and '$nodeRef' in opts.get('variables', {}):
            continue
        if name in ('mi5_o500u_sidedoor_R', 'mi5_o500u_accessdoor_RL'):
            continue
        if name in replaced:
            t = replaced[name]
            dflt = {'mi5_o500ua_letreiro': 'mi5_o500ua_letreiro_led', 'mi5_o500ua_cabine': 'mi5_o500ua_cabine_sptrans'}.get(t, t)
            slots.append([t, [t], [], dflt, row[4]] + ([opts] if opts else []))
            if name == 'mi5_o500u_sidedoor_R':
                pass
        elif name in rear_names:
            o = dict(opts or {}); o['nodeMove'] = MOVE_R
            desc = row[4] + (' (porta 4)' if name == 'mi5_o500u_sidedoor_R' else '')
            slots.append(row[:4] + [desc, o])
        else:
            slots.append(row)
        if name == 'mi5_o500u_sidedoor_F':
            slots.append(["mi5_o500ua_pd3", ["mi5_o500ua_pd3"], [], "mi5_o500ua_pd3", "Porta 2 (secao dianteira)"])
            slots.append(["mi5_o500ua_pd4", ["mi5_o500ua_pd4"], [], "mi5_o500ua_pd4", "Porta 3 (apos a articulacao)"])
            slots.append(["mi5_o500ua_pe3", ["mi5_o500ua_pe3"], [], "mi5_o500ua_pe3", "Porta BRT L2 (apos a articulacao)"])
            slots.append(["mi5_o500ua_pe4", ["mi5_o500ua_pe4"], [], "mi5_o500ua_pe4", "Porta BRT L3 (atras do eixo traseiro)"])
    slots += light_slots(rb['slots2'])
    body['slots2'] = slots
    bm = merge_sections('mi5_o500u_body')
    for k, v in bm.items():
        body[k] = v
    # end frames and bellows ring
    bn = body['nodes']
    gFR = 'mi5_o500u_frame'
    gRR = gFR + '_t' if gFR in DUP else gFR
    bn += [{"group": ""}, {"selfCollision": True}, {"collision": True}, {"frictionCoef": 0.5},
           {"nodeMaterial": "|NM_METAL"}, {"nodeWeight": 12}, {"group": [gFR, "mi5a_portal_F"]}]
    pos = all_positions()
    for sec, n in J['nodes']:
        if sec == 'F':
            bn.append([n] + [round(c, 5) for c in pos[n]])
    bn += [{"group": [gRR, "mi5a_portal_R"]}]
    for sec, n in J['nodes']:
        if sec == 'R':
            bn.append([n] + [round(c, 5) for c in pos[n]])
    bn += [{"group": "mi5a_sanfona"}, {"nodeWeight": 2.5}, {"selfCollision": False}, {"collision": False}]
    for n in J['mids']:
        bn.append([n] + [round(c, 5) for c in pos[n]])
    bn += [{"group": ""}, {"nodeWeight": 25}, {"selfCollision": False}, {"collision": True}]
    bb = body['beams']
    bb += [{"beamPrecompression": 1, "beamType": "|NORMAL", "beamLongBound": 1, "beamShortBound": 1},
           {"breakGroup": ""}, {"deformGroup": ""},
           {"beamSpring": 4001000, "beamDamp": 250}, {"beamDeform": 120000, "beamStrength": "FLT_MAX"}]
    bb += J['ring_beams']
    bb += [{"beamSpring": 12001000, "beamDamp": 600}, {"beamDeform": 700000, "beamStrength": "FLT_MAX"}]
    bb += J['subframe']
    bb += [{"beamSpring": 4001000, "beamDamp": 250}, {"beamDeform": 120000, "beamStrength": "FLT_MAX"}]
    # the bellows ring hangs between the end frames on soft beams: they must not resist the joint
    # (damped hard so the ring does not jiggle along its circle)
    bb += [{"beamSpring": 2500, "beamDamp": 150, "beamDeform": "FLT_MAX", "beamStrength": "FLT_MAX"}]
    bb += J['mid_beams']
    bb += [{"beamSpring": 200000, "beamDamp": 40}]
    bb += J['mid_axis']
    bb += [{"beamSpring": 4001000, "beamDamp": 250, "beamDeform": 120000}]
    bt = body.setdefault('triangles', [["id1:", "id2:", "id3:"]])
    bt += [{"triangleType": "NORMALTYPE", "groundModel": "metal", "dragCoef": 8}] + J['tris']
    gF = FLEX_GROUPS
    gR = [g + '_t' if g in DUP else g for g in FLEX_GROUPS]
    body['flexbodies'] = [["mesh", "[group]:", "nonFlexMaterials"],
                          ["mi5a_carroceria_F", gF, []], ["mi5a_vidros_F", gF, []],
                          ["mi5a_carroceria_R", gR, []], ["mi5a_vidros_R", gR, []],
                          ["mi5a_quadro_F", ["mi5a_portal_F"], []], ["mi5a_quadro_R", ["mi5a_portal_R"], []],
                          ["mi5a_sanfona", ["mi5a_portal_F", "mi5a_sanfona", "mi5a_portal_R"], []],
                          # passenger interior and joint lining from the LC3D articulated model
                          ["mi5a_interior_F", gF, []], ["mi5a_interior_R", gR, []],
                          ["mi5a_portal_int_F", ["mi5a_portal_F"], []], ["mi5a_portal_int_R", ["mi5a_portal_R"], []],
                          ["mi5a_sanfona_int", ["mi5a_portal_F", "mi5a_sanfona", "mi5a_portal_R"], []],
                          ["mi5a_alca_junta", ["mi5a_portal_F", "mi5a_sanfona", "mi5a_portal_R"], []],
                          ["mi5_sign_front", gF, []],
                          ["mi5a_letreiro_traseiro", gR, []],
                          ["mi5_reflexion0", gF, []], ["mi5_reflexion1", gF, []],
                          ["mi5_reflexion2", gF, []], ["mi5_espelho_salao", gF, []]]  # salao: foto fixa (espelho_salao/gen_espelho_salao.py)
    for k in ('props', 'camerasInternal'):
        if k in rb:
            body[k] = copy.deepcopy(rb[k])
    art['mi5_o500ua_body'] = body

    # -------- other split parts
    for src, dst, extra_slots in (('mi5_o500u_roof', 'mi5_o500ua_roof', None),
                                  ('mi5_o500u_interior', 'mi5_o500ua_interior', None),
                                  ('mi5_o500u_seats', 'mi5_o500ua_seats', None),
                                  ('mi5_o500u_stanchions', 'mi5_o500ua_stanchions', None),
                                  ('mi5_o500u_glass', 'mi5_o500ua_glass', None),
                                  ('mi5_o500u_load', 'mi5_o500ua_load', None),
                                  ('mi5_o500u_sidedoor_L', 'mi5_o500ua_sidedoor_L', None)):
        rp = P[src]
        p = {'information': dict(rp.get('information', {})), 'slotType': dst}
        for k, v in rp.items():
            if k in ('information', 'slotType') or k in SPLIT_OUT[src]['F'] or k in SPLIT_OUT[src]['R']:
                continue
            p[k] = copy.deepcopy(v)
        if 'slots2' in p:
            rows = [p['slots2'][0]]
            for row in p['slots2'][1:]:
                if not isinstance(row, list):
                    continue
                opts = row[5] if len(row) > 5 and isinstance(row[5], dict) else None
                if opts and '$nodeRef' in opts.get('variables', {}):
                    continue
                t = row[0]
                if t == 'mi5_o500u_seats':
                    rows.append(['mi5_o500ua_seats', ['mi5_o500ua_seats'], [], 'mi5_o500ua_seats', row[4]])
                elif t == 'mi5_o500u_stanchions':
                    rows.append(['mi5_o500ua_stanchions', ['mi5_o500ua_stanchions'], [], 'mi5_o500ua_stanchions', row[4]])
                else:
                    rows.append(row)
            rows += light_slots(rp['slots2'])
            p['slots2'] = rows
        for k, v in merge_sections(src).items():
            p[k] = v
        art[dst] = p
    art.update(build_loads(art))

    art['mi5_o500ua_engine_om457'] = build_om457()

    # -------- middle axle
    for s, d in MID_SRC.items():
        art[d] = clone_mid(s, d)

    # -------- doors 2 and 3
    art['mi5_o500ua_pd3'] = clone_door('pd3', L.DOOR2[0] - L.R_DOOR0, 'F', 'Porta 2 - folhas internas (secao dianteira)')
    art['mi5_o500ua_pd4'] = clone_door('pd4', L.DOOR3[0] - L.R_DOOR0, 'R', 'Porta 3 - folhas internas (apos a junta)')
    for pre, door in (('pe3', L.DOORL2), ('pe4', L.DOORL3)):
        art['mi5_o500ua_' + pre] = clone_door(pre, door[0] - L.L_W_L2, 'R', 'Porta BRT %s' % ('L2' if pre == 'pe3' else 'L3'),
                                              src_part='mi5_o500u_sidedoor_L', old='pe2', side='L', other='pe1')
    # the split left-door part keeps only door L1 (pe1)
    sl = art['mi5_o500ua_sidedoor_L']
    sl['information']['name'] = 'Porta BRT L1 (secao dianteira)'
    for k in list(sl.keys()):
        if k.startswith('pe2'):
            sl.pop(k)
        elif isinstance(sl[k], list) and sl[k] and is_header(sl[k][0]) and k != 'nodes':
            sl[k] = [sl[k][0]] + [r for r in sl[k][1:] if isinstance(r, dict) or 'pe2' not in json.dumps(r)]
    # its pe2 nodes too (copies ape2_* / pe2_*): with no beams left they fell to the road and were
    # dragged under the joint throwing sparks
    pe2_re = re.compile(r'^[ab]?pe2')
    gone = {r[0] for r in sl['nodes'][1:] if isinstance(r, list) and isinstance(r[0], str) and pe2_re.match(r[0])}
    sl['nodes'] = [r for r in sl['nodes'] if not (isinstance(r, list) and r[0] in gone)]
    for part in art.values():
        for sname in BEAM_SECTIONS:
            rows = part.get(sname)
            if isinstance(rows, list) and rows and is_header(rows[0]):
                part[sname] = [rows[0]] + [r for r in rows[1:] if not (isinstance(r, list) and gone & set(x for x in r if isinstance(x, str)))]
    log('sidedoor_L: %d orphan pe2 nodes dropped' % len(gone))

    # -------- recursos variants (rear LED sign, cabin lights over both sections)
    let = copy.deepcopy(P['mi5_o500u_letreiro_led'])
    let['slotType'] = 'mi5_o500ua_letreiro'
    let['information']['name'] += ' (articulado)'
    fbx = let['flexbodies']
    for r in fbx[1:]:
        if isinstance(r, list) and r[0] == 'mi5_led_tras':
            r[1] = gR
            if len(r) < 4:
                r.append({"pos": {"x": 0, "y": L.SHIFT_R, "z": 0}})
    art['mi5_o500ua_letreiro_led'] = let
    fixo = copy.deepcopy(P['mi5_o500u_letreiro_fixo']); fixo['slotType'] = 'mi5_o500ua_letreiro'
    art['mi5_o500ua_letreiro_fixo'] = fixo
    cab = copy.deepcopy(P['mi5_o500u_cabine_sptrans'])
    cab['slotType'] = 'mi5_o500ua_cabine'
    cab['information']['name'] += ' (articulado)'
    props = [cab['props'][0]]
    lights_F = [('mi5_salao1', -4.55), ('mi5_salao1', -3.25), ('mi5_salao2', -1.60), ('mi5_salao2', 0.10),
                ('mi5_salao3', 1.60), ('mi5_salao3', 3.00)]
    lights_R = [('mi5_salao1', 5.80), ('mi5_salao2', 7.20), ('mi5_salao2', 8.60), ('mi5_salao3', 10.00)]
    template = None
    for r in cab['props'][1:]:
        if isinstance(r, dict):
            props.append(r); continue
        if r[0].startswith('mi5_salao'):
            template = template or r
            continue
        props.append(r)
    idx = next(i for i, r in enumerate(props) if isinstance(r, dict) and 'lightBrightness' in r and 'lightRange' in r and r.get('lightRange') == 3.4) if any(isinstance(r, dict) and r.get('lightRange') == 3.4 for r in props) else 1
    sal = []
    for fn_, y in lights_F:
        r = copy.deepcopy(template); r[0] = fn_; r[-1]['baseTranslationGlobal']['y'] = y; sal.append(r)
    for fn_, y in lights_R:
        r = copy.deepcopy(template); r[0] = fn_; r[2:5] = ['fm16r', 'fm16l', 'fm17r']
        r[-1]['baseTranslationGlobal']['y'] = y; sal.append(r)
    props = props[:idx + 1] + sal + props[idx + 1:]
    cab['props'] = props
    for r in cab['controller'][1:]:
        if isinstance(r, list) and len(r) > 1 and isinstance(r[1], dict) and 'portaNodes' in r[1]:
            r[1]['portaNodes'] = ['sp3rr', 'asm11rr', 'prsmrr']
            r[1]['portaNodesL'] = ['sp7ll', 'prsmll', 'sm15ll']
    art['mi5_o500ua_cabine_sptrans'] = cab

    # -------- running gear of the articulated bus (selected in articulado.pc)
    st = copy.deepcopy(P['mi5_o500u_steering_F'])
    st['information'] = dict(st['information'], name='Direcao dianteira - articulado (esterco limitado pela junta)')
    for r in st['torsionHydros'][1:]:
        if isinstance(r, list) and isinstance(r[-1], dict) and 'factor' in r[-1]:
            r[-1]['factor'] = round(r[-1]['factor'] * STEER_FACTOR, 4)
            if STEER_STABILIZATION is not None:
                r[-1]['steeringAutocenterEnabled'] = STEER_STABILIZATION
    art['mi5_o500ua_steering_F'] = st
    sh = copy.deepcopy(P['mi5_o500u_shock_R'])
    sh['information'] = dict(sh['information'], name='Amortecedores traseiros - articulado (eixo de tracao)')
    scale_damping(sh, REAR_DAMP)
    art['mi5_o500ua_shock_R'] = sh
    # wheels of the LC3D model, a different rim on each axle (mi5a_roda_* in mi5_o500ua.dae, see lc3d_exterior.py)
    art['mi5_o500ua_wheel_F_steel'] = copy.deepcopy(P['mi5_o500u_wheel_F_steel'])
    art['mi5_o500ua_wheel_R_steel'] = copy.deepcopy(P['mi5_o500u_wheel_R_steel'])
    for pname, axle, rigid, name in (('mi5_o500ua_wheel_F_steel', 'F', 'F', 'Rodas dianteiras - articulado (roda dianteira LC3D)'),
                                     ('mi5_o500ua_wheel_M_steel', 'M', 'R', 'Rodas intermediarias - articulado (roda auxiliar LC3D)'),
                                     ('mi5_o500ua_wheel_R_steel', 'R', 'R', 'Rodas traseiras - articulado (roda de tracao LC3D)')):
        w = art[pname]
        w['information'] = dict(w['information'], name=name)
        for r in w['flexbodies'][1:]:
            if isinstance(r, list) and r and r[0] in ('mi5_wheel_%sL' % rigid, 'mi5_wheel_%sR' % rigid):
                r[0] = 'mi5a_roda_' + axle + r[0][-1]

    # -------- masses: second A/C on the rear roof; part of the rigid tail mass goes to the front of
    # the rear section (turntable sub-frame), so the joint does not lift the front section's tail
    move_mass([], None, 0, [art['mi5_o500ua_roof']], lambda r: 5.4 <= r[2] <= 7.6 and r[3] > 2.9,
              extra=AC_REAR_KG, label='A/C traseiro')
    move_mass([art['mi5_o500ua_frame'], art['mi5_o500ua_body']], lambda r: r[2] > 10.8, TAIL_MOVE,
              [art['mi5_o500ua_frame'], art['mi5_o500ua_body']], lambda r: 5.0 <= r[2] <= 6.6 and r[3] < 1.2,
              label='traseira -> frente da secao traseira')
    if BALLAST_R_KG:
        move_mass([], None, 0, [art['mi5_o500ua_frame']], lambda r: 5.0 <= r[2] <= 6.6 and r[3] < 1.2,
                  extra=BALLAST_R_KG, label='lastro da secao traseira')
    return art, J


def build_loads(art):
    """Passenger load parts: L/R nodes per row of PAX_ROWS, hung from the frame stations of their section."""
    frame = {r[0] for p in ('mi5_o500ua_frame', 'mi5_o500ua_body') for r in art[p]['nodes'][1:] if isinstance(r, list)}
    seats = sum(r[0] for r in PAX_ROWS)
    area = sum(r[3] for r in PAX_ROWS)
    out = {}
    for pname, total in PAX_LEVELS:
        density = (total - seats) / area
        nodes = [["id", "posX", "posY", "posZ"]]
        beams = [["id1:", "id2:"], {"beamSpring": 3000000, "beamDamp": 2500, "beamDeform": "FLT_MAX", "beamStrength": "FLT_MAX"}]
        group = None
        for i, (ns, ys, zs, ar, ya, za, stations) in enumerate(PAX_ROWS):
            nst = ar * density
            n = ns + nst
            if n < 1:
                continue
            y = round((ns * ys + nst * ya) / n, 2)
            z = round((ns * zs + nst * za) / n, 2)
            grp = 'mi5_passenger_load' if y < L.PIVOT else 'mi5_passenger_load_t'
            if grp != group:
                nodes.append({"collision": False, "selfCollision": False, "group": grp})
                group = grp
            for side, x, sufs in (('l', PAX_X, ('r', 'l', 'll')), ('r', -PAX_X, ('l', 'r', 'rr'))):
                nid = 'mi5load%d%s' % (i, side)
                nodes.append([nid, x, y, z, {"nodeWeight": round(n * PAX_KG / 2, 1)}])
                anchors = [st + s for st in stations for s in sufs if st + s in frame]
                if len(anchors) < 4:
                    raise ValueError('%s anchors %s' % (nid, anchors))
                beams += [[nid, a] for a in anchors]
        nodes.append({"group": "", "selfCollision": False, "collision": True})
        out[pname] = {'information': {'authors': 'Conversao local', 'value': 0,
                                      'name': '%d passageiros%s - lastro de %s kg' % (total, ' sentados' if total == seats else '', format(total * PAX_KG, ',d').replace(',', '.'))},
                      'slotType': 'mi5_o500ua_load', 'nodes': nodes, 'beams': beams}
        log('load %s: %d pax, %.1f pax/m2 standing, %d nodes, %d beams' % (pname, total, density, len([r for r in nodes if isinstance(r, list)]) - 1, len([r for r in beams if isinstance(r, list)]) - 1))
    return out


def dedupe(art):
    """Drop repeated plain beams (same node pair) created by the re-pointing passes."""
    seen = set()
    removed = 0
    for pname, p in art.items():
        rows = p.get('beams')
        # the load parts exclude each other: their equal beams are not duplicates
        if not rows or not is_header(rows[0]) or pname.startswith('mi5_o500ua_load'):
            continue
        out = [rows[0]]
        btype = '|NORMAL'
        for r in rows[1:]:
            if isinstance(r, dict):
                btype = r.get('beamType', btype)
                out.append(r); continue
            if not isinstance(r, list) or len(r) < 2:
                out.append(r); continue
            opts = r[2] if len(r) > 2 and isinstance(r[2], dict) else {}
            plain = btype in ('|NORMAL', None) and not ({'beamType', 'name', 'tag'} & set(opts))
            key = frozenset((r[0], r[1]))
            if plain and key in seen:
                removed += 1
                continue
            if plain:
                seen.add(key)
            out.append(r)
        p['beams'] = out
    log('duplicate beams removed', removed)


def validate(art):
    """Every node referenced by an art part must exist somewhere (art, rigid front/rear parts)."""
    defined = set()
    for p in art.values():
        for r in p.get('nodes', [])[1:]:
            if isinstance(r, list) and r and isinstance(r[0], str) and len(r) >= 4:
                defined.add(r[0])
    reused = set(NODEPOS) - {n for n in NODEPOS if NODEPART[n] in SPLIT}
    bad = {}
    for pname, p in art.items():
        for sname, rows in p.items():
            if not isinstance(rows, list) or not rows or not is_header(rows[0]) or sname in ('nodes', 'slots2', 'variables', 'flexbodies'):
                continue
            rc = ref_cols(rows[0])
            for r in rows[1:]:
                if not isinstance(r, list):
                    continue
                vals = [r[i] for i in rc if i < len(r)]
                if r and isinstance(r[-1], dict):
                    vals += [v for k, v in r[-1].items() if k.endswith(':')]
                for v in vals:
                    for n in (v if isinstance(v, list) else [v]):
                        if isinstance(n, str) and n not in defined and n not in reused:
                            bad.setdefault(pname + '/' + sname, set()).add(n)
    dup = {}
    seen = {}
    for pname, p in art.items():
        for r in p.get('nodes', [])[1:]:
            if isinstance(r, list) and r and isinstance(r[0], str) and len(r) >= 4:
                if r[0] in seen:
                    dup[r[0]] = (seen[r[0]], pname)
                seen[r[0]] = pname
    for n in seen:
        if n in reused and not (seen[n] in MID_SRC.values() or seen[n].startswith(('mi5_o500ua_pd', 'mi5_o500ua_pe', 'mi5_o500ua_engine', 'mi5_o500ua_steering'))):
            dup[n] = (seen[n], 'rigid ' + NODEPART[n])
    return bad, dup


def write(art):
    text = json.dumps(art, ensure_ascii=False, indent=1)
    head = '// GERADO por tools/articulado/gen_art_jbeam.py a partir de mi5_o500u*.jbeam - nao edite a mao\n'
    for o in OUTS:
        os.makedirs(o, exist_ok=True)
        with open(os.path.join(o, ART_FILE), 'w', encoding='utf-8', newline='\r\n') as f:
            f.write(head + text + '\n')
    log('wrote', ART_FILE, len(text) // 1024, 'KB')


if __name__ == '__main__':
    art, J = build()
    dedupe(art)
    bad, dup = validate(art)
    for k, v in bad.items():
        log('MISSING', k, sorted(v)[:20], len(v))
    for k, v in list(dup.items())[:30]:
        log('DUPLICATE', k, v)
    nn = sum(len([r for r in p.get('nodes', [])[1:] if isinstance(r, list)]) for p in art.values())
    nb = sum(len([r for r in p.get('beams', [])[1:] if isinstance(r, list)]) for p in art.values())
    log('parts', len(art), 'nodes', nn, 'beams', nb, 'dup groups', sorted(DUP))
    if '--check' not in sys.argv:
        write(art)
