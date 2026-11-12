"""Rear wheel-well walls of the rigid O 500 U collidable again, 2026-11-11.

User: after a big obstacle the rear "trava lá embaixo" (rear wheels sunk into the arches, bus stays low).

On 2026-11-08 batente_traseiro_curso.py wrapped the 4 wall triangles fs14-fs15 (fs14lll-fs14ll-fs15l,
fs15l-fs15ll-fs14lll, fs14rr-fs14rrr-fs15r, fs15rr-fs15r-fs14rrr) in NONCOLLIDABLE so the axle could use 11 cm.
On a violent hit (~27 cm hump at 45 km/h) the tyre then climbs past those walls into the wheel well and rests on the
wrong side of the collidable triangles ahead of it (fm13-fs13; made non-collidable too it catches fs11-fs13 next),
so the front bag pair stays at ~8 cm instead of 14 and the rear never comes back up.
With the 4 walls collidable the tyre cannot enter the well: every tested obstacle (20-30 cm, 30/45 km/h, urbano and
lotado) recovers to ride height. Travel, rubber stages, hard stop and anti-roll bar of 11-08 stay as they are.
Usage: caixa_roda_traseira_colidivel.py <mi5_o500u.jbeam>   (edits in place, refuses to run twice)
"""
import re, sys

TRIS = [('fs14lll', 'fs14ll', 'fs15l'), ('fs15l', 'fs15ll', 'fs14lll'),
        ('fs14rr', 'fs14rrr', 'fs15r'), ('fs15rr', 'fs15r', 'fs14rrr')]
PAT = re.compile(r'\{\s*"triangleType": "NONCOLLIDABLE"\s*\},(\s*\[\s*"([^"]+)",\s*"([^"]+)",\s*"([^"]+)"\s*\]),'
                 r'\s*\{\s*"triangleType": "NORMALTYPE"\s*\},')


def main(path):
    t = open(path, encoding='utf-8', newline='').read()
    hits = [m for m in PAT.finditer(t) if m.group(2, 3, 4) in TRIS]
    assert len(hits) == 4, 'esperava 4 triangulos embrulhados, achei %d (ja aplicado?)' % len(hits)
    for m in reversed(hits):
        t = t[:m.start()] + m.group(1).lstrip() + ',' + t[m.end():]
    open(path, 'w', encoding='utf-8', newline='').write(t)
    print('ok: 4 paredes da caixa de roda traseira colidiveis de novo')


if __name__ == '__main__':
    main(sys.argv[1])
