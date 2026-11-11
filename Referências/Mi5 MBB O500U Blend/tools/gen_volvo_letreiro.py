# Gera vehicles/mi5_o500u/mi5_volvo_letreiro.dae: letreiros da configuracao Volvo.
#   "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" -b --factory-startup --python tools/gen_volvo_letreiro.py
# (precisa do exportador COLLADA, que saiu do Blender 5)
#
# Mesmo texto/fonte/posicao/tamanho do export_model.py ("Readable destination displays"),
# so que com material proprio (mi5_sign_volvo). Na config Volvo, a skin "skin_marca.volvo"
# esconde o material dos letreiros originais (mi5_mat_066) e a peca de emblemas mostra estes:
# frente "MILLENIUM V" (igual) e traseira "B250RLE" no lugar de "O 500 U".
import math
import shutil
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[2]  # .../mi_v2
OUT = ROOT / "vehicles" / "mi5_o500u" / "mi5_volvo_letreiro.dae"
MIRROR = ROOT / "Mi5 MBB O500U Blend" / "mod" / "vehicles" / "mi5_o500u" / OUT.name

SIGNS = [
    ("front", (0, -5.924, 2.94), (math.pi / 2, 0, 0), 0.132, "MILLENIUM V"),
    ("rear", (0, 6.571, 2.865), (math.pi / 2, 0, math.pi), 0.093, "B250RLE"),
]

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)

mat = bpy.data.materials.new("mi5_sign_volvo")
mat.diffuse_color = (1, 0.48, 0.04, 1)

for name, pos, rot, size, body in SIGNS:
    bpy.ops.object.text_add(location=pos, rotation=rot)
    o = bpy.context.object
    o.data.body = body
    o.data.align_x = "CENTER"
    o.data.size = size
    o.data.extrude = 0
    o.data.materials.append(mat)
    bpy.ops.object.convert(target="MESH")
    o = bpy.context.object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o.name = o.data.name = "mi5_sign_%s_volvo" % name
    print(o.name, len(o.data.vertices), "vertices")

bpy.ops.object.select_all(action="SELECT")
bpy.ops.wm.collada_export(filepath=str(OUT), selected=True, apply_modifiers=True, triangulate=True,
                          use_texture_copies=False, include_children=False, include_armatures=False)
shutil.copy(OUT, MIRROR)
print("gravado:", OUT, "e", MIRROR)
