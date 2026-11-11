"""Left (BRT) doors of mi5_o500u on their own control (2026-10-17).

Usage: python portas_esquerdas.py <in.jbeam> <out.jbeam>

Run it on the jbeam made by portas.py (backup: backup_antes_portas_esquerdas_2026-10-17). It is idempotent.
  * part mi5_o500u_sidedoor_L: the 4 leaf torsionHydros and the 4 leaf props follow electrics.doorLeverL
    (bus.lua toggleDoorsLeft, key Shift+O) instead of doorLever, so O only moves the right doors.
  * the pressured dummy beams door_pe1a/b and door_pe2a/b leave the rearDoors air group: they get the groups
    and cross-flow tags leftFrontDoors / leftRearDoors, so venting one side no longer drains the other's buffer.
  * main part: doorCrossFlow gets both new tags, doorBeamSoundData gets the hiss for each left door at the
    roof rail above it (st7ll, st9ll), like st3rr / st15rr on the right.
"""
import sys, json
sys.path.insert(0, r"C:/Users/lambo/AppData/Local/BeamNG/BeamNG.drive/current/mods/unpacked/mi_v2/Mi5 MBB O500U Blend/tools")
from jbeam_utils import loads

SRC, DST = sys.argv[1], sys.argv[2]
raw = open(SRC, 'rb').read().decode('utf8')
crlf = '\r\n' in raw
text = raw.replace('\r\n', '\n')
header = text.split('\n', 1)[0] if text.startswith('//') else ''
d = loads(text)

LEVER = 'doorLeverL'
GROUPS = {'door_pe1a': 'leftFrontDoors', 'door_pe1b': 'leftFrontDoors',
          'door_pe2a': 'leftRearDoors', 'door_pe2b': 'leftRearDoors'}
SOUND_NODES = {'leftFrontDoors': 'st7ll', 'leftRearDoors': 'st9ll'}

main = d['mi5_o500u']
left = d['mi5_o500u_sidedoor_L']
count = {'hydro': 0, 'prop': 0, 'beam': 0}

# torsionHydros: [id1, id2, id3, id4, {inputSource...}]
for r in left['torsionHydros'][1:]:
    if isinstance(r, list) and isinstance(r[-1], dict) and r[-1].get('inputSource') in ('doorLever', LEVER):
        r[-1]['inputSource'] = LEVER; count['hydro'] += 1

# props ride the leaf nodes with rotation 0; only the func name changes, for consistency
for r in left['props'][1:]:
    if isinstance(r, list) and r[0] in ('doorLever', LEVER) and str(r[1]).startswith('mi5_portae'):
        r[0] = LEVER; count['prop'] += 1

# doorBeamData: each beam row is preceded by a {"crossFlowTag": ...} modifier row
rows = left['doorBeamData']
for i, r in enumerate(rows):
    if isinstance(r, list) and r[0] in GROUPS:
        g = GROUPS[r[0]]
        r[1] = g
        assert isinstance(rows[i - 1], dict) and 'crossFlowTag' in rows[i - 1], r
        rows[i - 1]['crossFlowTag'] = g
        count['beam'] += 1

cf = main['doorCrossFlow']
have = {r[0] for r in cf[1:] if isinstance(r, list)}
for g in ('leftFrontDoors', 'leftRearDoors'):
    if g not in have:
        cf.append([g, 0.005])

snd = main['doorBeamSoundData']
have = {r[0] for r in snd[1:] if isinstance(r, list)}
for g in ('leftFrontDoors', 'leftRearDoors'):
    if g not in have:
        snd.append([g, "event:>Vehicle>Pneumatics>Door_Close", "event:>Vehicle>Pneumatics>Door_Open", 1, 1, SOUND_NODES[g]])

assert count == {'hydro': 4, 'prop': 4, 'beam': 4}, count
out = (header + '\n' if header else '') + json.dumps(d, ensure_ascii=False, indent=2)
if crlf:
    out = out.replace('\n', '\r\n')
open(DST, 'wb').write(out.encode('utf8'))
print('ok', count)
