"""Espelho do salao (o de cima, no meio) como foto fixa, sem camera de espelho.

O espelho dinamico mi5_reflexion3 custava uma renderizacao extra da cena por quadro
e travava o jogo. Este script gera uma malha separada com o mesmo vidro e uma foto
do salao (tirada no jogo, do lugar do espelho) espelhada na horizontal:

  vehicles/mi5_o500u/mi5_espelho_salao.dae          (malha mi5_espelho_salao)
  vehicles/mi5_o500u/espelho_salao.materials.json   (material mi5_espelho_salao)
  vehicles/mi5_o500u/textures/espelho_salao.color.png

A malha mi5_reflexion3 continua no mi5_o500u.dae (o fix_espelhos.py a cria), mas o
jbeam nao a usa mais. Nao salva o blend de entrada.

Rodar (Blender 4.5):
  blender.exe -b "<P>/build/MilleniumV_BeamNG.blend" --factory-startup --python gen_espelho_salao.py
"""
import json
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
VEH = next(p for p in HERE.parents if (p / 'vehicles/mi5_o500u').is_dir()) / 'vehicles/mi5_o500u'
FOTO = HERE / 'foto_salao.png'           # captura 1280x720 do jogo, camera no lugar do espelho olhando para tras
TEX_REL = 'textures/espelho_salao.color.png'
TEX_W, TEX_H = 512, 256                  # potencia de 2; o vidro tem ~25 x 14 cm
CROP_Y = (40, 680)                       # faixa da foto usada (proporcao 2:1)
SRC = 'mi5_reflexion3'
NOME = 'mi5_espelho_salao'

# --- textura: recorta, espelha na horizontal (e um espelho) e reduz ---
img = bpy.data.images.load(str(FOTO))
w, h = img.size
px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)      # linha 0 = baixo
y0, y1 = h - CROP_Y[1], h - CROP_Y[0]
crop = px[y0:y1, ::-1, :].copy()
crop[..., 3] = 1.0
out = bpy.data.images.new('espelho_salao', crop.shape[1], crop.shape[0], alpha=False)
out.pixels[:] = crop.ravel()
out.scale(TEX_W, TEX_H)
out.filepath_raw = str(VEH / TEX_REL)
out.file_format = 'PNG'
out.save()
print('TEXTURA', VEH / TEX_REL)

# --- malha: copia o vidro do espelho do salao, normais lisas, UV plana ---
src = bpy.data.objects[SRC]
me = src.data.copy()
me.transform(src.matrix_world)
ob = bpy.data.objects.new(NOME, me)
bpy.context.scene.collection.objects.link(ob)
if me.has_custom_normals:                          # o fix_espelhos.py deixa o vidro convexo pelas normais
    bpy.context.view_layer.objects.active = ob
    bpy.ops.mesh.customdata_custom_splitnormals_clear()

n = Vector()
for p in me.polygons:
    n += p.normal * p.area
n.normalize()                                      # aponta para quem olha o espelho
u = Vector((0, 0, 1)).cross(n).normalized()        # direita de quem olha
v = n.cross(u).normalized()                        # para cima
cs = [ob.matrix_world @ vt.co for vt in me.vertices]
us = [c.dot(u) for c in cs]
vs = [c.dot(v) for c in cs]
u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
while me.uv_layers:
    me.uv_layers.remove(me.uv_layers[0])
uvl = me.uv_layers.new(name='UVMap')
for loop in me.loops:
    c = cs[loop.vertex_index]
    uvl.data[loop.index].uv = ((c.dot(u) - u0) / (u1 - u0), (c.dot(v) - v0) / (v1 - v0))
print('VIDRO %.3f x %.3f m, normal %s' % (u1 - u0, v1 - v0, tuple(round(x, 3) for x in n)))

mat = bpy.data.materials.new(NOME)
me.materials.clear()
me.materials.append(mat)

bpy.ops.object.select_all(action='DESELECT')
ob.select_set(True)
bpy.context.view_layer.objects.active = ob
dae = VEH / (NOME + '.dae')
bpy.ops.wm.collada_export(filepath=str(dae), selected=True, apply_modifiers=True, triangulate=True,
                          use_texture_copies=False, include_children=False, include_armatures=False)
print('DAE', dae)

# --- material ---
mats = {
    NOME: {
        'name': NOME,
        'mapTo': NOME,
        'class': 'Material',
        'Stages': [
            {
                'baseColorMap': '/vehicles/mi5_o500u/' + TEX_REL,
                'baseColorFactor': [1, 1, 1, 1],
                'metallicFactor': 0,
                'roughnessFactor': 0.08,      # brilho de vidro por cima da foto
                'clearCoatFactor': 1,
                'clearCoatRoughnessFactor': 0.02,
            },
            {}, {}, {},
        ],
        'doubleSided': False,
        'materialTag0': 'beamng',
        'materialTag1': 'vehicle',
        'version': 1.5,
    }
}
(VEH / 'espelho_salao.materials.json').write_text(json.dumps(mats, indent=2), encoding='utf-8')
print('MATERIAIS', VEH / 'espelho_salao.materials.json')
