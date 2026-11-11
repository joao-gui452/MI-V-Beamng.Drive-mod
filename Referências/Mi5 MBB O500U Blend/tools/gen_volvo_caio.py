# Gera vehicles/mi5_o500u/mi5_volvo_caio.dae e textures/caio/*: rodas Alcoa, volante, coluna e
# painel Volvo do mod de OMSI "Caio Millennium V Volvo B250RLE" (BLENDER/Mill_V.blend), so para a
# configuracao Volvo. Tambem grava build/volvo_caio_props.json, lido por gen_volvo_jbeam.py.
#   "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" -b --factory-startup --python tools/gen_volvo_caio.py
#   ... -- --preview <pasta>   renderiza a cabine (build/MilleniumV_BeamNG.blend) sem exportar
# Depois: gen_volvo_texturas.py (materiais) e gen_volvo_jbeam.py (pecas).
#
# Coordenadas: o Mill_V tem a frente em +Y e o mi5 em -Y, entao tudo gira 180 graus em Z (sem
# espelhar). Volante e coluna: sobre o centro do volante antigo (OFS). Mostrador: no plano do
# mostrador antigo (DIAL_*), porque na posicao original ele fica atras do relevo da cabine e so
# a fileira de baixo aparece. Interruptores: na face do painel esquerdo (PL_*), onde no Mill_V ha
# outra chapa. Rodas: centro no pneu antigo, face externa na mesma posicao.
# Pedais, manete e chaves do resto do painel continuam os do mi5.
import json
import math
import os
import struct
import sys
import zlib
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]  # .../mi_v2
CAIO = ROOT / "Caio Millennium V Volvo B250RLE" / "Caio Millennium V Volvo B250RLE"
SRC_BLEND = CAIO / "BLENDER" / "Mill_V.blend"
SRC_TEX = CAIO / "texture"
BUILD = ROOT / "Mi5 MBB O500U Blend" / "build"
OUTS = [ROOT / "vehicles" / "mi5_o500u", ROOT / "Mi5 MBB O500U Blend" / "mod" / "vehicles" / "mi5_o500u"]
DAE = "mi5_volvo_caio.dae"

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PREVIEW = ARGS[ARGS.index("--preview") + 1] if "--preview" in ARGS else None

R180 = Matrix.Rotation(math.pi, 4, "Z")
OFS = Vector((0.041, 0.279, 0.263))
XF = Matrix.Translation(OFS) @ R180

# Plano do mostrador antigo (ponteiros mi5_pn_*: normal inclinada 62,166 graus)
DIAL_TILT = 62.166
DIAL_N = Vector((0, math.sin(math.radians(DIAL_TILT)), math.cos(math.radians(DIAL_TILT))))
DIAL_C = Vector((0.665, -5.700, 1.695))
DIAL_SCALE = 0.93  # a moldura em tamanho original fura os cantos do relevo da cabine
# Face do painel esquerdo, medida com raio no mi5_body (mi5_mat_044)
PL_C = Vector((1.0443, -5.6103, 1.7588))
PL_N = Vector((-0.3777, 0.8164, 0.4368)).normalized()
PL_EMBED = 0.012  # a chapa dos interruptores entra isto no painel

# Caixas das rodas antigas (mi5_wheel_*): x da face externa, centro y, centro z
WHEELS = {
    "mi5v_roda_FL": ("Alcoa_Volvo_esq_fr", 1.2740, -3.5002, 0.5215),
    "mi5v_roda_FR": ("Alcoa_Volvo_dir_fr", -1.2740, -3.5002, 0.5215),
    "mi5v_roda_RL": ("Alcoa_Volvo_esq_tr_1", 1.2078, 2.9969, 0.5215),
    "mi5v_roda_RR": ("Alcoa_Volvo_dir_tr_1", -1.2078, 2.9968, 0.5215),
}
COLUMN = ["Interior_Base_volante", "Interior_Volante.000", "Interior_Volante.003", "Interior_Volante.005",
          "Interior_Volante.006", "Interior_Volante.007", "Interior_Volante.008"]
WHEEL = "Interior_Volante.001"
DIAL = "Painel-t_Volvo-t1-3p_ind"
HOUSING = "Painel_Base.001"
SWITCH_PLATE = "Painel-t_Volvo-t1_botao-simples"
SWITCHES = [SWITCH_PLATE, "Painel-t_Volvo-t1_botao_asr", "Painel-t_Volvo-t1_botao_chavegeral",
            "Painel-t_Volvo-t1_botao_freiomotor", "Painel-t_Volvo-t1_botao_retarder",
            "Painel-t_Volvo-t1_botao_sobe_desce", "Painel-t_Volvo-t1_chave_luz_rot"]
NEEDLES = {"mi5v_pont_vel": "Painel-t_Volvo-t1_pont_velocidade", "mi5v_pont_rpm": "Painel-t_Volvo-t1_pont_rpm",
           "mi5v_pont_turbo": "Painel-t_Volvo-t1_pont_turbo", "mi5v_pont_temp": "Painel-t_Volvo-t1_pont_temp",
           "mi5v_pont_comb": "Painel-t_Volvo-t1_pont_combustivel", "mi5v_pont_ar": "Painel-t_Volvo-t1_pont_pressaofreio"}
# Materiais do mostrador, na ordem dos slots do objeto (model.cfg: Principal, Avisos, bateria, ...)
DIAL_SLOTS = ["mi5v_ind_fundo", "mi5v_ind_aviso", "mi5v_ind_bateria", "mi5v_ind_alto", "mi5v_ind_freio",
              "mi5v_ind_pare", "mi5v_ind_setad", "mi5v_ind_setae", "mi5v_ind_porta1", "mi5v_ind_porta2", "mi5v_fis"]
# Regiao do pneu em Alcoa_Volvo.png (UV: lateral + banda). A textura traz a luz pintada e o aro e o
# pneu dividem o material; aqui a borracha ganha material e texturas proprios (make_tyre).
TYRE_U, TYRE_V = 0.685, 0.25
RUBBER = 0.145  # valor sRGB da borracha, sem a luz pintada
DETAIL_DEAD = 0.012  # abaixo disto o "desenho" e so manchas da textura, e a borracha fica lisa
DETAIL_GAIN = 0.5  # quanto do desenho (letras, sulcos) fica na cor; o resto vira relevo
RELIEF = 4.0  # forca do mapa de normais
# Saida -> (arquivo no mod do OMSI, usado pelos materiais de gen_volvo_texturas.py)
TEXTURES = {
    "Alcoa_Volvo.color.png": "Alcoa_Volvo.png",
    "Interior_Volante.color.png": "Interior_Volante.bmp",
    "Interior_Base_Volante.color.png": "Interior_Base_Volante.png",
    "indicadores3.color.png": "indicadores3.png",
    "indicadores3_on.color.png": "indicadores3_on.png",
    "Painel.color.png": "Painel.dds",
    "botoes2.color.png": "botoes2.png",
}
PREVIEW_TEX = {"mi5v_alcoa": "Alcoa_Volvo.png", "mi5v_pneu": "Alcoa_Volvo.png", "mi5v_volante": "Interior_Volante.bmp",
               "mi5v_coluna": "Interior_Base_Volante.png", "mi5v_caixa": "Painel.dds", "mi5v_botoes": "botoes2.png",
               "mi5v_ponteiro": "indicadores3.png"}


def load_sources():
    names = set(COLUMN + SWITCHES + list(NEEDLES.values()) + [WHEEL, DIAL, HOUSING]) | {w[0] for w in WHEELS.values()}
    with bpy.data.libraries.load(str(SRC_BLEND), link=False) as (src, dst):
        missing = names - set(src.objects)
        if missing:
            sys.exit("faltam objetos no Mill_V.blend: %s" % sorted(missing))
        dst.objects = sorted(names)
    for o in dst.objects:
        bpy.context.scene.collection.objects.link(o)
        o.hide_viewport = o.hide_render = False
    bpy.context.view_layer.update()
    return {o.name: o for o in dst.objects}


def source_bmesh(ob, xf):
    """Malha avaliada em coordenadas xf @ mundo, so com a camada UV ativa do objeto."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    keep = me.uv_layers.active.name
    ev.to_mesh_clear()
    for name in [l.name for l in bm.loops.layers.uv]:
        if name != keep:
            bm.loops.layers.uv.remove(bm.loops.layers.uv[name])
    bm.transform(xf @ ob.matrix_world)
    return bm


class Builder:
    """Junta malhas de varios objetos num so, com materiais por nome."""

    def __init__(self, name):
        self.name = name
        self.out = bmesh.new()
        self.slots = []

    def add(self, ob, xf, mat):
        """mat: nome do material, ou funcao(indice do slot) -> nome/None (None descarta a face)."""
        bm = source_bmesh(ob, xf)
        drop = []
        for f in bm.faces:
            m = mat(f.material_index) if callable(mat) else mat
            if m is None:
                drop.append(f)
                continue
            if m not in self.slots:
                self.slots.append(m)
            f.material_index = self.slots.index(m)
        bmesh.ops.delete(bm, geom=drop, context="FACES")
        tmp = bpy.data.meshes.new("tmp")
        bm.to_mesh(tmp)
        tmp.uv_layers[0].name = "UVMap"
        bm.free()
        self.out.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)

    def finish(self, origin=None):
        me = bpy.data.meshes.new(self.name)
        self.out.to_mesh(me)
        self.out.free()
        for s in self.slots:
            me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        if origin is not None:
            me.transform(origin.inverted())
            ob.matrix_world = origin
        return ob


def prop_origin(pos, tilt):
    """Mesma convencao de mi5_volante/mi5_pn_*: Z local = normal voltada ao motorista."""
    return Matrix.Translation(pos) @ Matrix.Rotation(math.radians(-tilt), 4, "X")


def dial_transform(src):
    """-> matriz que leva o mostrador (coord. do Mill_V) ao plano do mostrador antigo."""
    me = src[DIAL].data
    w = XF @ src[DIAL].matrix_world
    pts, area = [], Vector()
    for p in me.polygons:
        if p.material_index != 0:
            continue
        v = [w @ me.vertices[i].co for i in p.vertices]
        pts += v
        for a, b in zip(v[1:], v[2:]):
            area += (a - v[0]).cross(b - v[0])
    n = area.normalized()
    if n.y < 0:
        n = -n
    co = np.array([p[:] for p in pts])
    c = Vector((co.min(0) + co.max(0)) / 2)
    print("mostrador: normal %s (%.1f graus da vertical), centro %s, largura %.3f" % (
        tuple(round(x, 3) for x in n), math.degrees(math.atan2(n.z, n.y)), tuple(round(x, 3) for x in c),
        co[:, 0].max() - co[:, 0].min()))
    xs = Vector((-1, 0, 0))
    xs = (xs - xs.dot(n) * n).normalized()
    fs = Matrix((xs, n.cross(xs), n)).transposed().to_4x4()
    xt = Vector((-1, 0, 0))
    ft = Matrix((xt, DIAL_N.cross(xt), DIAL_N)).transposed().to_4x4()
    scale = Matrix.Scale(DIAL_SCALE, 4)
    return Matrix.Translation(DIAL_C) @ ft @ scale @ fs.inverted() @ Matrix.Translation(-c) @ XF


def switch_transform(src):
    """-> matriz que leva a chapa dos interruptores para a face do painel esquerdo."""
    plate = src[SWITCH_PLATE]
    rot = plate.matrix_world.to_3x3().normalized()
    ex, ey, ez = (rot @ Vector(a) for a in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
    out = -ey  # a chapa olha para -Y local
    co = np.array([v.co[:] for v in plate.data.vertices])
    lo, hi = co.min(0), co.max(0)
    scale = plate.matrix_world.to_scale()[1]
    c = plate.matrix_world @ Vector((lo + hi) / 2)
    back = (hi[1] - lo[1]) / 2 * scale
    print("interruptores: fora %s, centro %s, meia espessura %.3f" % (tuple(round(x, 3) for x in out),
                                                                     tuple(round(x, 3) for x in c), back))
    fs = Matrix((ex, out, ez)).transposed().to_4x4()
    zt = (Vector((0, 0, 1)) - Vector((0, 0, 1)).dot(PL_N) * PL_N).normalized()
    xt = zt.cross(PL_N)
    ft = Matrix((xt, PL_N, zt)).transposed().to_4x4()
    return Matrix.Translation(PL_C + PL_N * (back - PL_EMBED)) @ ft @ fs.inverted() @ Matrix.Translation(-c)


def normalize_fis_uv(ob):
    """O quadro central usava a regiao do display em indicadores3; agora recebe a tela inteira."""
    me = ob.data
    uv = me.uv_layers[0].data
    idx = [li for p in me.polygons if me.materials[p.material_index].name == "mi5v_fis" for li in p.loop_indices]
    us = np.array([uv[i].uv[:] for i in idx])
    lo, hi = us.min(0), us.max(0)
    print("FIS: %d faces, UV %s..%s" % (len(idx) // 3, lo.round(3), hi.round(3)))
    for i in idx:
        u, w = uv[i].uv
        uv[i].uv = ((u - lo[0]) / (hi[0] - lo[0]), (w - lo[1]) / (hi[1] - lo[1]))


def box_blur(img, radius):
    """Media movel em x e y, tres passadas (aproxima gaussiana)."""
    for _ in range(3):
        for axis in (0, 1):
            c = np.cumsum(np.insert(img, 0, 0, axis=axis), axis=axis)
            n = img.shape[axis]
            hi = np.minimum(np.arange(n) + radius + 1, n)
            lo = np.maximum(np.arange(n) - radius, 0)
            width = (hi - lo).reshape((-1, 1) if axis == 0 else (1, -1))
            img = (np.take(c, hi, axis=axis) - np.take(c, lo, axis=axis)) / width
    return img


def make_tyre(rgb):
    """-> (cor, normais) da borracha: tira a luz pintada, escurece e passa o desenho para relevo."""
    h, w = rgb.shape[:2]
    y0, x0 = int((1 - TYRE_V) * h), int(TYRE_U * w)
    lum = rgb[y0:, x0:].astype(np.float64).mean(axis=2) / 255
    mask = (lum > 0.012).astype(np.float64)
    low = box_blur(lum * mask, 14) / np.maximum(box_blur(mask, 14), 1e-3)
    detail = (lum - low) * mask
    detail = np.sign(detail) * np.maximum(np.abs(detail) - DETAIL_DEAD, 0)
    speck = box_blur(np.random.default_rng(5).normal(0, 1, lum.shape), 1)
    speck /= speck.std()
    value = RUBBER + np.clip(detail * DETAIL_GAIN, -0.07, 0.07) + speck * 0.003
    color = np.zeros_like(rgb)
    color[y0:, x0:] = np.round(np.clip(value, 0, 1) * 255)[..., None].astype(np.uint8)
    # Relevo: o desenho claro (letras, blocos da banda) fica saliente; grao fino de borracha
    height = box_blur(detail, 1) + speck * 0.0012
    gy, gx = np.gradient(height)
    nx, ny = -gx * RELIEF, gy * RELIEF
    nz = np.ones_like(nx)
    length = np.sqrt(nx * nx + ny * ny + nz * nz)
    normal = np.empty_like(rgb)
    normal[...] = (128, 128, 255)
    normal[y0:, x0:] = np.round((np.stack((nx, ny, nz), axis=2) / length[..., None] * 0.5 + 0.5) * 255).astype(np.uint8)
    return color, normal


def write_png(path, rgb):
    """rgb: uint8 (h, w, 3), primeira linha = topo da imagem."""
    h, w = rgb.shape[:2]
    raw = np.empty((h, w * 3 + 1), np.uint8)
    raw[:, 0] = 0
    raw[:, 1:] = rgb.reshape(h, -1)

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw.tobytes(), 6)) + chunk(b"IEND", b""))


def convert_textures():
    """Copias RGB em PNG (o jogo nao precisa do canal alfa e as .dds/.bmp do OMSI nao servem)."""
    for out in OUTS:
        (out / "textures" / "caio").mkdir(parents=True, exist_ok=True)
    for dst, src in TEXTURES.items():
        img = bpy.data.images.load(str(SRC_TEX / src))
        w, h = img.size
        if w & (w - 1) or h & (h - 1):
            sys.exit("%s: %dx%d nao e potencia de 2" % (src, w, h))
        px = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(px)
        rgb = np.round(px.reshape(h, w, 4)[::-1, :, :3] * 255).clip(0, 255).astype(np.uint8)
        outputs = {dst: rgb}
        if src == "Alcoa_Volvo.png":
            outputs["Pneu_Volvo.color.png"], outputs["Pneu_Volvo.normal.png"] = make_tyre(rgb)
        for name, data in outputs.items():
            path = OUTS[0] / "textures" / "caio" / name
            write_png(path, data)
            (OUTS[1] / "textures" / "caio" / name).write_bytes(path.read_bytes())
            print("textura", name, img.size[:], path.stat().st_size // 1024, "KB")
        bpy.data.images.remove(img)


def build(src):
    made = []
    # Rodas
    for name, (obj, outer, cy, cz) in WHEELS.items():
        b = Builder(name)
        b.add(src[obj], R180, "mi5v_alcoa")
        co = np.array([v.co[:] for v in b.out.verts])
        lo, hi = co.min(0), co.max(0)
        d = Vector((outer - (hi[0] if outer > 0 else lo[0]), cy - (lo[1] + hi[1]) / 2, cz - (lo[2] + hi[2]) / 2))
        for v in b.out.verts:
            v.co += d
        # Pneu e aro em materiais separados, pela regiao de UV
        b.slots.append("mi5v_pneu")
        uv = b.out.loops.layers.uv.active
        tyre = 0
        for f in b.out.faces:
            c = sum((l[uv].uv for l in f.loops), Vector((0, 0))) / len(f.loops)
            if c.x > TYRE_U and c.y < TYRE_V:
                f.material_index = 1
                tyre += 1
        print(name, "pneu: %d faces" % tyre)
        print(name, "%d faces, largura %.3f, diametro %.3f, movida %s" % (
            len(b.out.faces), hi[0] - lo[0], hi[2] - lo[2], tuple(round(x, 4) for x in d)))
        made.append(b.finish())

    # Volante (prop)
    wheel = src[WHEEL]
    centre = XF @ wheel.matrix_world.translation
    axis = (XF.to_3x3() @ wheel.matrix_world.to_3x3()).normalized() @ Vector((0, 1, 0))
    tilt = math.degrees(math.atan2(-axis.y, -axis.z))
    print("volante: centro %s, inclinacao %.2f" % (tuple(round(x, 4) for x in centre), tilt))
    b = Builder("mi5v_volante")
    b.add(wheel, XF, "mi5v_volante")
    made.append(b.finish(prop_origin(centre, tilt)))
    props = {"mi5v_volante": {"pos": list(centre), "tilt": tilt}}

    # Painel fixo: coluna, caixa do mostrador, mostrador, interruptores
    gd = dial_transform(src)
    gs = switch_transform(src)
    b = Builder("mi5v_painel")
    for n in COLUMN:
        # o .bmp e usado so nas chaves de seta; a capa da coluna usa Interior_Base_Volante
        slots = [s.material.name for s in src[n].material_slots]
        names = ["mi5v_coluna" if s.startswith("Interior_Base") else "mi5v_volante" for s in slots]
        b.add(src[n], XF, (lambda names: lambda i: names[i])(names))
    b.add(src[HOUSING], gd, "mi5v_caixa")
    b.add(src[DIAL], gd, lambda i: DIAL_SLOTS[i])
    for n in SWITCHES:
        b.add(src[n], gs, "mi5v_botoes")
    painel = b.finish()
    normalize_fis_uv(painel)
    made.append(painel)

    # Ponteiros (props)
    for name, obj in NEEDLES.items():
        pivot = gd @ src[obj].matrix_world.translation
        b = Builder(name)
        b.add(src[obj], gd, "mi5v_ponteiro")
        made.append(b.finish(prop_origin(pivot, DIAL_TILT)))
        props[name] = {"pos": list(pivot), "tilt": DIAL_TILT}
        print(name, "eixo", tuple(round(x, 4) for x in pivot))
    return made, props


def export(made, props):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in made:
        ob.data.name = ob.name
        ob.select_set(True)
    bpy.context.view_layer.objects.active = made[0]
    path = OUTS[0] / DAE
    bpy.ops.wm.collada_export(filepath=str(path), selected=True, apply_modifiers=True, triangulate=True,
                              use_texture_copies=False, include_children=False, include_armatures=False)
    (OUTS[1] / DAE).write_bytes(path.read_bytes())
    print("gravado:", path, path.stat().st_size // 1024, "KB")
    with open(BUILD / "volvo_caio_props.json", "w", encoding="utf-8") as f:
        json.dump(props, f, indent=2)


def preview(made):
    """Renders da cabine do mi5 com as pecas novas e sem o que a config Volvo esconde."""
    os.makedirs(PREVIEW, exist_ok=True)
    with bpy.data.libraries.load(str(BUILD / "MilleniumV_BeamNG.blend"), link=False) as (src, dst):
        dst.objects = ["mi5_body"]
    body = dst.objects[0]
    bpy.context.scene.collection.objects.link(body)
    hide = {"mi5_painel_instr", "mi5_mat_050", "mi5_mat_051", "mi5_mat_052", "mi5_mat_053", "mi5_mat_055", "mi5_mat_056"}
    bm = bmesh.new()
    bm.from_mesh(body.data)
    idx = {i for i, s in enumerate(body.material_slots) if s.material and s.material.name in hide}
    box = ((0.77, -5.545, 1.63), (0.905, -5.485, 1.71))
    mat002 = [i for i, s in enumerate(body.material_slots) if s.material and s.material.name == "mi5_mat_002"][0]

    def in_box(f):
        return f.material_index == mat002 and all(
            box[0][0] < v.co.x < box[1][0] and box[0][1] < v.co.y < box[1][1] and box[0][2] < v.co.z < box[1][2] for v in f.verts)

    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in idx or in_box(f)], context="FACES_ONLY")
    bm.to_mesh(body.data)
    bm.free()
    for ob in made:
        for m in ob.data.materials:
            fn = PREVIEW_TEX.get(m.name) or ("indicadores3.png" if m.name.startswith("mi5v_ind") else None)
            if fn and not m.use_nodes:
                m.use_nodes = True
                n = m.node_tree.nodes.new("ShaderNodeTexImage")
                n.image = bpy.data.images.load(str(SRC_TEX / fn), check_existing=True)
                m.node_tree.nodes.active = n
    scn = bpy.context.scene
    scn.render.engine = "BLENDER_WORKBENCH"
    scn.display.shading.light = "STUDIO"
    scn.display.shading.color_type = "TEXTURE"
    scn.display.shading.show_cavity = True
    scn.render.resolution_x, scn.render.resolution_y = 1100, 700
    cam = bpy.data.cameras.new("c")
    camo = bpy.data.objects.new("c", cam)
    scn.collection.objects.link(camo)
    scn.camera = camo

    def shot(name, eye, tgt, lens):
        eye, tgt = Vector(eye), Vector(tgt)
        camo.location = eye
        camo.rotation_euler = (tgt - eye).to_track_quat("-Z", "Y").to_euler()
        cam.lens, cam.clip_start = lens, 0.02
        scn.render.filepath = os.path.join(PREVIEW, name + ".png")
        bpy.ops.render.render(write_still=True)

    wheel = bpy.data.objects["mi5v_volante"]
    shot("motorista", (0.67, -4.88, 2.17), (0.66, -5.75, 1.55), 22)
    shot("painel_perto", (0.665, -5.25, 2.0), (0.665, -5.72, 1.70), 40)
    shot("interruptores", (0.62, -5.2, 2.0), (1.05, -5.62, 1.74), 35)
    wheel.hide_render = True
    shot("sem_volante", (0.67, -4.88, 2.17), (0.66, -5.75, 1.55), 22)
    wheel.hide_render = False
    for n, eye, tgt in (("roda_F", (2.6, -3.5, 0.7), (1.1, -3.5, 0.52)), ("roda_R", (2.6, 3.0, 0.7), (1.1, 3.0, 0.52))):
        shot(n, eye, tgt, 35)


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    src = load_sources()
    made, props = build(src)
    for o in src.values():
        bpy.data.objects.remove(o, do_unlink=True)
    if PREVIEW:
        preview(made)
    else:
        convert_textures()
        export(made, props)
    print("FIM")


main()
