"""Rear (rigid O 500 U) a bit stiffer + softer fast rebound, 2026-11-10.

User: "a dianteira absorve e faz o vai e vem muito mais suave que a traseira; deixa a traseira um pouco mais rigida
pra compensar o peso do motor".

Findings (200 Hz recorder over a 10 cm hump):
- The rear jolt is not in compression: it comes when the heavy rear axle drops back after the hump while the body is
  still rising. The fast rebound damping (15320 per beam above 0.1 m/s) then yanks the rear body down
  (-13 m/s^2 at 45 km/h, front 8). After that the rear stops dead instead of floating like the front.
- `lengthOffset` of the airbags does NOT change the spring rate: the physics core uses surface*length*volumeCoef,
  lengthOffset only enters the Lua air-flow bookkeeping (lua/vehicle/controller/pneumatics/actuators.lua).
  The real stiffener is a parallel linear spring on the 4 rear shock beams (the leveller absorbs the preload).

Changes in mi5_o500u_shock_R (4 rows ab1-ab3 / ab2-ab4):
  beamSpring 0 -> SPRING (N/m per beam), beamDampReboundFast 15320 -> 9190 (x0.6).
Usage: traseira_rigidez.py <mi5_o500u.jbeam>   (edits in place, refuses to run twice)
"""
import re, sys

SPRING = 60000
OLD_RBF, NEW_RBF = '15320.0', '9190.0'

def main(path):
    t = open(path, encoding='utf-8', newline='').read()
    i = t.index('"mi5_o500u_shock_R": {')
    j = t.index('\n  "', i + 10)
    part = t[i:j]
    assert '"beamSpring": %d' % SPRING not in part, 'ja aplicado'
    n1 = part.count('"beamDamp": 10620.0,')
    n2 = part.count('"beamDampReboundFast": %s' % OLD_RBF)
    assert n1 == 4 and n2 == 4, (n1, n2)
    part = re.sub(r'(\s*)"beamDamp": 10620\.0,', r'\1"beamSpring": %d,\1"beamDamp": 10620.0,' % SPRING, part)
    part = part.replace('"beamDampReboundFast": %s' % OLD_RBF, '"beamDampReboundFast": %s' % NEW_RBF)
    open(path, 'w', encoding='utf-8', newline='').write(t[:i] + part + t[j:])
    print('ok: 4 vigas com beamSpring %d e retorno rapido %s' % (SPRING, NEW_RBF))

if __name__ == '__main__':
    main(sys.argv[1])
