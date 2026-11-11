from pathlib import Path
import json
from jbeam_utils import loads
r=Path(__file__).resolve().parent.parent
parts={}
for f in (r/'build/reference/vehicles/citybus').glob('*.jbeam'):
    parts.update(loads(f.read_text()))
(r/'build/donor_parts.json').write_text(json.dumps(parts,indent=2))
print('Parts',len(parts))
for n in ('citybus_body','citybus_roof','citybus_sidedoor_F','citybus_sidedoor_R','citybus_interior','citybus_turbo_280','citybus_engine_ecu','citybus_converter'):
    p=parts[n]; print(n, 'sections',list(p))
    nodes=[x for x in p.get('nodes',[])[1:] if isinstance(x,list) and isinstance(x[1],(int,float))]
    if nodes: print('Bounds', [[round(f(x[i] for x in nodes),3) for i in (1,2,3)] for f in (min,max)])
    if 'turbocharger' in p: print(p['turbocharger'])
    if 'controller' in p: print('controller',p['controller'])
