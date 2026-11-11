"""Stiffen the mi5_o500u door leaves and steady their props (2026-10-17, user: "as portas estao tremendo").

Usage: python portas_rigidez.py <in.jbeam> <out.jbeam> [spring] [damp]

Patches only the door parts made by portas.py (sidedoor_F/_R/_L), in place, idempotently:
  * torsionHydros option row: spring/damp/strength (6000/80/4000 let the leaves sway 0.2-0.6 deg
    with inertia and air drag, which reads as shaking, worst in the cockpit camera next to the front door);
  * leaf-to-hinge beam damping 60 -> 250 (they rang at ~46 Hz, zeta ~0.015);
  * props: frame idRef h0, idX h2 (hinge axis, body-fixed, 2.2 m long), idY f0 (leaf edge), so a few
    tenths of a mm of vertical play at the 0.47 m leaf edge no longer tilts the 2.4 m tall leaf mesh.
Leaves every other row (inputSource etc.) as it is, so it can run after other sessions' edits.
"""
import sys, json
sys.path.insert(0, r"C:/Users/lambo/AppData/Local/BeamNG/BeamNG.drive/current/mods/unpacked/mi_v2/Mi5 MBB O500U Blend/tools")
from jbeam_utils import loads
SRC, DST = sys.argv[1], sys.argv[2]
num = lambda v: int(float(v)) if float(v).is_integer() else float(v)
SPRING = num(sys.argv[3]) if len(sys.argv) > 3 else 120000
DAMP = num(sys.argv[4]) if len(sys.argv) > 4 else 500
raw = open(SRC, 'rb').read().decode('utf8'); crlf = '\r\n' in raw
text = raw.replace('\r\n', '\n'); header = text.split('\n', 1)[0] if text.startswith('//') else ''
d = loads(text)
n_t = n_p = n_b = 0
LEAF_DAMP = 250
for pn in ('mi5_o500u_sidedoor_F', 'mi5_o500u_sidedoor_R', 'mi5_o500u_sidedoor_L'):
    p = d.get(pn)
    if not p: continue
    for r in p.get('torsionHydros', [])[1:]:
        if isinstance(r, dict) and 'spring' in r:
            r.update(spring=SPRING, damp=DAMP, strength=30000); n_t += 1
    for r in p.get('beams', [])[1:]:
        # leaf-to-hinge beams rang at ~46 Hz with damp 60 (zeta ~0.015)
        if isinstance(r, dict) and r.get('beamSpring') == 1001000 and r.get('beamDamp') in (60, LEAF_DAMP):
            r['beamDamp'] = LEAF_DAMP; n_b += 1
    for r in p.get('props', [])[1:]:
        if isinstance(r, list) and isinstance(r[1], str) and r[1].startswith(('mi5_portad_', 'mi5_portae_')):
            if r[-1].get('translationUseMeters'): n_p += 1; continue   # already driven by portas_visual.py
            leaf = r[2].rsplit('_', 1)[0]            # e.g. pd1a
            r[2:5] = [leaf + '_h0', leaf + '_h2', leaf + '_f0']; n_p += 1
assert n_t >= 3 and n_p == 8 and n_b >= 8, (n_t, n_p, n_b)
out = (header + '\n' if header else '') + json.dumps(d, ensure_ascii=False, indent=2)
if crlf: out = out.replace('\n', '\r\n')
open(DST, 'wb').write(out.encode('utf8'))
print('torsion option rows', n_t, 'props', n_p, 'leaf beam rows', n_b, 'spring', SPRING, 'damp', DAMP)
