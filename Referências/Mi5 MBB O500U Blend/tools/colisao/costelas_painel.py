"""Wall ribs of mi5_o500u that yielded by themselves while driving (2026-11-01).

Usage: python costelas_painel.py <in.jbeam> <out.jbeam>

Measured in game: normal cornering on road flexes the frame enough to yield the weak diagonals that
tie the lower side wall to the frame (fmNl/r-sbNll/rr, sbl/sbr-sb*, sc1-sb*, beamDeform 3500-9000).
Each yield shortens them for good, so the wheel-arch panels get pulled in a little more every time.
The cabin shell beams at the wall edge (msNll/rr, fsNll/rr, interior part, beamDeform 10000) ratchet the
same way, ms3ll-fs17ll lost 4.6% in two minutes of driving.
They get RIB_DEFORM, in the range of the wall's own beams (30000), as an inline option on each row.
Idempotent and pattern-based, so it is safe on top of other sessions' edits. Works on the rigid and
the articulated jbeam.
"""
import sys, json, re
sys.path.insert(0, r"C:/Users/lambo/AppData/Local/BeamNG/BeamNG.drive/current/mods/unpacked/mi_v2/Mi5 MBB O500U Blend/tools")
from jbeam_utils import loads

SRC, DST = sys.argv[1], sys.argv[2]
RIB_DEFORM = 40000
WALL = re.compile(r'^sb\d+(ll|rr)(_mid)?$')
TIE = re.compile(r'^(fm\d+[lr]|sbl|sbr|sc\d+)(_mid)?$')
SHELL = re.compile(r'^(ms|fs)\d+(ll|rr)(_mid)?$')
SHELL_TIE = re.compile(r'^(ms|fs|fm)\d+(ll|rr|l|r)(_mid)?$')

raw = open(SRC, 'rb').read().decode('utf8')
crlf = '\r\n' in raw
text = raw.replace('\r\n', '\n')
header = text.split('\n', 1)[0] if text.startswith('//') else ''
d = loads(text)

n = 0
for pname, p in d.items():
    if 'beams' not in p: continue
    deform = None
    for r in p['beams'][1:]:
        if isinstance(r, dict):
            deform = r.get('beamDeform', deform)
            continue
        if not isinstance(r, list): continue
        a, b = r[0], r[1]
        rib = (WALL.match(a) and TIE.match(b)) or (WALL.match(b) and TIE.match(a))
        shell = 'interior' in pname and ((SHELL.match(a) and SHELL_TIE.match(b)) or (SHELL.match(b) and SHELL_TIE.match(a)))
        if not (rib or shell): continue
        opt = r[2] if len(r) > 2 and isinstance(r[2], dict) else None
        cur = (opt or {}).get('beamDeform', deform)
        if cur == 'FLT_MAX' or (isinstance(cur, (int, float)) and cur >= RIB_DEFORM): continue
        if opt is None:
            r.append({'beamDeform': RIB_DEFORM})
        else:
            opt['beamDeform'] = RIB_DEFORM
        print(pname, a, b, cur, '->', RIB_DEFORM)
        n += 1
print('ribs changed:', n)

out = (header + '\n' if header else '') + json.dumps(d, ensure_ascii=False, indent=2)
if crlf: out = out.replace('\n', '\r\n')
open(DST, 'wb').write(out.encode('utf8'))
