import bpy, json, os
from mathutils import Vector
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = os.path.join(root, 'build')
os.makedirs(out, exist_ok=True)
report = {'version': bpy.app.version_string, 'objects': [], 'materials': [], 'images': []}
for obj in bpy.data.objects:
    item = {'name': obj.name, 'type': obj.type, 'location': list(obj.location), 'rotation': list(obj.rotation_euler), 'scale': list(obj.scale), 'hidden': obj.hide_render, 'collections': [c.name for c in obj.users_collection]}
    if obj.type == 'MESH':
        pts = [obj.matrix_world @ Vector(v) for v in obj.bound_box]
        item.update(vertices=len(obj.data.vertices), polygons=len(obj.data.polygons), bounds=[[min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]], materials=[m.name if m else None for m in obj.data.materials])
    report['objects'].append(item)
for mat in bpy.data.materials:
    item = {'name': mat.name, 'color': list(mat.diffuse_color), 'nodes': []}
    if mat.use_nodes:
        for n in mat.node_tree.nodes:
            ni = {'type': n.type, 'name': n.name}
            if n.type == 'TEX_IMAGE': ni['image'] = n.image.name if n.image else None
            if n.type == 'BSDF_PRINCIPLED': ni['inputs'] = {i.name: (list(i.default_value) if hasattr(i.default_value, '__len__') else i.default_value) for i in n.inputs if hasattr(i, 'default_value') and i.type in ('VALUE','RGBA','VECTOR')}
            item['nodes'].append(ni)
    report['materials'].append(item)
for im in bpy.data.images:
    report['images'].append({'name': im.name, 'path': im.filepath, 'size': list(im.size), 'packed': bool(im.packed_file)})
with open(os.path.join(out, 'blend_inventory.json'), 'w', encoding='utf-8') as f: json.dump(report, f, ensure_ascii=False, indent=2)
print('INVENTORY', len(report['objects']), 'objects;', len(report['materials']), 'materials;', len(report['images']), 'images')
print('COLLADA_AVAILABLE', hasattr(bpy.ops.wm, 'collada_export'))
