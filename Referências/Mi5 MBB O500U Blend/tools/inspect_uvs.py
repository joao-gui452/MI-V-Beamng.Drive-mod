import bpy, json
from pathlib import Path
root=Path(__file__).resolve().parent.parent
legacy=json.loads((root/'build/legacy_materials.json').read_text(encoding='utf8'))
for name in ('Carroceria_Frente_Tras','Carroceria_Lateral_Teto','Carroc_Mascaras','Equips_Externos','Vidros','Painel_Base','zzzPainel_instrumentos','Volante'):
    o=bpy.data.objects[name]
    print(name, 'modifiers',[(m.name,m.type) for m in o.modifiers],'UV',[(u.name,u.active_render) for u in o.data.uv_layers])
    for m in o.data.materials:
        print('  ',m.name,legacy.get(m.name,{}).get('textures'))
