"""Rear suspension of the rigid mi5_o500u made to behave like the front (2026-11-08, user: "a traseira parece nao ser
muito macia ... talvez bata no fim de curso; claramente e diferente da dianteira").

Usage: python batente_traseiro_curso.py <mi5_o500u.jbeam>      (edits in place; refuses to run twice)

Measured in game (smallgrid, 10 cm hump, physics-rate recorder): bags, dampers and spring rates were already
equivalent front/rear (~1.0-1.1 Hz, fast compression ~35% of critical on both axles once the inclined front
dampers are projected at ride height). The difference was the travel: the rear had 3.5 cm of free travel to the
first rubber (front 5 cm) and the hard stop at 9.3 cm (front 11), and the rear axle pitches on impact, so the bag
pair BEHIND the axle (ab2-ab4) compresses ~20% more than the axle centre. At 45 km/h that pair used 7.9 of 9.3 cm
and the rubber took ~37 kN (front: 12 kN), giving 13.5 m/s2 body peaks over the rear axle against 8 over the front.

The 9.3 cm limit came from the inclined rear wall of the wheel well (frame triangles fs14ll/lll-fs15l/ll and the
mirror), the same kind of "ceiling" that was made NONCOLLIDABLE at the front on 2026-10-24. Without them the tyre
keeps >=1.4 cm from every other collision triangle up to 14 cm of travel; the 3D body is touched at ~11.8 cm on
the left (arch lip at x 1.18, y 2.71, z 1.17), so the new hard stop at 11 cm still clears it.

This script, keeping the ride height (rear axle +9 cm above the node positions):
  * makes those 4 triangles NONCOLLIDABLE;
  * moves the SUPPORT hard stop ax4-fs14 from +18.3 to +20.0 cm (11 cm of travel, as the front) and the BOUNDED
    airbag backup from +20 to +21.5 cm (12.5 cm, as the front);
  * puts the three rubber stages at the front's travel points (5 / 7.5 / 9.5 cm) with the front's rates scaled by
    the axle load ratio (x2.2): 550 / +1300 / +3300 kN/m per side;
  * adds a rear anti-roll bar (torsionbar fm13lb-ax3l-ax3r-fm13rb, 150 kNm/rad on the dihedral about the axle line).
    The early rear rubber (3.5 cm) had been the only thing holding steady roll: both axles' airbags cross-flow left
    to right, so the air gives no static roll stiffness and the per-side leveller even pumps the inner side up.
    With the rubber moved to 5 cm and no bar, a 16 m circle at 25 km/h rolled to 11 deg, unloaded the inner front
    wheel and dragged the bus to 7 km/h; with the bar it holds 25 km/h at 2.3 deg (before: 22 km/h, 4.9 deg).
    The bar only reacts to left/right differences, so symmetric bumps are unaffected; one-sided humps were measured
    equal to before.
Dampers and airbags are not touched. Heights are axle travel above the jbeam node positions; bounds are solved from
the node geometry like batentes_progressivos.py.
The file is edited with targeted text substitutions (never re-serialised): other sessions edit it too.
"""
import sys, math, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jbeam_utils import loads

REAR_STAGES = [(0.140, 550e3), (0.165, 1300e3), (0.185, 3300e3)]
REAR_HARD, REAR_BACKUP = 0.200, 0.215
RUBBER_DAMP = 0.02
ARB_SPRING, ARB_DAMP = 150000, 250      # rear anti-roll bar (torsionbar, N m/rad)
OLD = {'hard': '0.7427', 'backup': '0.8696', 's1': '0.5435'}      # values written by batentes_progressivos.py
CEIL_R = {('fs14rr', 'fs14rrr', 'fs15r'), ('fs15rr', 'fs15r', 'fs14rrr'),
          ('fs14lll', 'fs14ll', 'fs15l'), ('fs15l', 'fs15ll', 'fs14lll')}

SRC = sys.argv[1]
raw = open(SRC, 'rb').read().decode('utf8')
crlf = '\r\n' in raw
NL = '\r\n' if crlf else '\n'
d = loads(raw.replace('\r\n', '\n'))

nodes = {}
for p in d.values():
    for r in p.get('nodes', []):
        if isinstance(r, list) and len(r) >= 4 and isinstance(r[1], (int, float)):
            nodes[r[0]] = r[1:4]
AXLE = ('ab1', 'ab2', 'ax')
def length(a, b, dz):
    pa, pb = list(nodes[a]), list(nodes[b])
    if a.startswith(AXLE): pa[2] += dz
    if b.startswith(AXLE): pb[2] += dz
    return math.dist(pa, pb)
ratio = lambda a, b, dz: length(a, b, dz) / length(a, b, 0)
slope = lambda a, b, dz: (length(a, b, dz + 1e-4) - length(a, b, dz - 1e-4)) / 2e-4
r4 = lambda v: round(v, 4)

def rubber(a, b, h, kv):
    k = 0.5 * kv / slope(a, b, h) ** 2       # two bag/shock pairs per side
    return '%s' % r4(1 - ratio(a, b, h)), '%.1f' % round(k, -2), '%.1f' % round(k * RUBBER_DAMP, -1)

def part_span(name):
    i = raw.index('"%s": {' % name)
    j = raw.find(NL + '  "', i + 10)            # next top-level part
    return i, (j if j > 0 else len(raw))

def sub_in_part(part, pattern, repl, count):
    global raw
    i, j = part_span(part)
    seg, n = re.subn(pattern, repl, raw[i:j], flags=re.S)
    assert n == count, (part, pattern, n, count)
    raw = raw[:i] + seg + raw[j:]

# hard stop SUPPORT ax4-fs14
RS = [('ax4l', 'fs14l'), ('ax4r', 'fs14r')]
for a, b in RS:
    sub_in_part('mi5_o500u_axle_R', r'("%s",\s*"%s",\s*\{\s*"beamPrecompression": )%s\b' % (a, b, re.escape(OLD['hard'])),
                lambda m, v=r4(ratio(a, b, REAR_HARD)): m.group(1) + str(v), 1)

# airbag BOUNDED backup (the rows whose only option is beamShortBound)
SHOCK_R = [('ab1l', 'ab3l'), ('ab2l', 'ab4l'), ('ab1r', 'ab3r'), ('ab2r', 'ab4r')]
for a, b in SHOCK_R:
    sub_in_part('mi5_o500u_airbag_R', r'("%s",\s*"%s",\s*\{\s*"beamShortBound": )%s(\s*\})' % (a, b, re.escape(OLD['backup'])),
                lambda m, v=r4(1 - ratio(a, b, REAR_BACKUP)): m.group(1) + str(v) + m.group(2), 1)

# rubber: stage 1 sits on the shock beams themselves, stages 2-3 are the named batente_N rows
for a, b in SHOCK_R:
    s, k, c = rubber(a, b, *REAR_STAGES[0])
    sub_in_part('mi5_o500u_shock_R',
                r'("%s",\s*"%s",\s*\{[^{}]*?"beamShortBound": )%s(,\s*"beamLimitSpring": )[0-9.]+(,\s*"beamLimitDamp": )[0-9.]+'
                % (a, b, re.escape(OLD['s1'])),
                lambda m, s=s, k=k, c=c: m.group(1) + s + m.group(2) + k + m.group(3) + c, 1)
    for i in (2, 3):
        s, k, c = rubber(a, b, *REAR_STAGES[i - 1])
        sub_in_part('mi5_o500u_shock_R',
                    r'("beamShortBound": )[0-9.]+(,\s*"beamLimitSpring": )[0-9.]+(,\s*"beamLimitDamp": )[0-9.]+(,\s*"name": "batente_%d_%s_%s")'
                    % (i, a, b),
                    lambda m, s=s, k=k, c=c: m.group(1) + s + m.group(2) + k + m.group(3) + c + m.group(4), 1)

# wheel-well rear wall: wrap each triangle row in NONCOLLIDABLE / back to the type in force there
ttype, prev = 'NORMALTYPE', {}
for r in d['mi5_o500u_frame']['triangles'][1:]:
    if isinstance(r, dict) and 'triangleType' in r: ttype = r['triangleType']
    if isinstance(r, list) and tuple(r[:3]) in CEIL_R: prev[tuple(r[:3])] = ttype
assert len(prev) == len(CEIL_R), prev
assert all(t != 'NONCOLLIDABLE' for t in prev.values()), ('already patched', prev)
ind = ' ' * 6
for (a, b, c), tt in prev.items():
    pre = ind + '{' + NL + ind + '  "triangleType": "NONCOLLIDABLE"' + NL + ind + '},' + NL
    post = ',' + NL + ind + '{' + NL + ind + '  "triangleType": "%s"' % tt + NL + ind + '}'
    sub_in_part('mi5_o500u_frame', r'(?m)^( {6}\[\s*"%s",\s*"%s",\s*"%s"\s*\])' % (a, b, c),
                lambda m, pre=pre, post=post: pre + m.group(1) + post, 1)

# rear anti-roll bar, inserted as a torsionbars section of mi5_o500u_axle_R (just before its beams)
i, j = part_span('mi5_o500u_axle_R')
assert '"torsionbars"' not in raw[i:j]
k = raw.index(NL + '    "beams": [', i)
assert k < j
tb = ['    "torsionbars": [', '      [', '        "id1:",', '        "id2:",', '        "id3:",', '        "id4:"', '      ],',
      '      {', '        "spring": %.1f,' % ARB_SPRING, '        "damp": %d,' % ARB_DAMP, '        "deform": 400000,',
      '        "strength": 2500000', '      },', '      [', '        "fm13lb",', '        "ax3l",', '        "ax3r",',
      '        "fm13rb"', '      ]', '    ],']
raw = raw[:k] + NL + NL.join(tb) + raw[k:]

loads(raw.replace('\r\n', '\n'))                 # still valid
open(SRC, 'wb').write(raw.encode('utf8'))
print('hard', [r4(ratio(a, b, REAR_HARD)) for a, b in RS], 'backup', [r4(1 - ratio(a, b, REAR_BACKUP)) for a, b in SHOCK_R])
for i, st in enumerate(REAR_STAGES, 1):
    print('estagio', i, rubber('ab1l', 'ab3l', *st))
