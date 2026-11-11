"""Gera as texturas com emblemas Volvo e o volvo.materials.json da configuracao Volvo.

As texturas originais (Mercedes) nao mudam. O script cria copias editadas em
vehicles/mi5_o500u/textures/*_volvo.color.png:
  - Millennium_Base_volvo: troca a escrita traseira "Mercedes-Benz" por VOLVO, o selo
    "BLUETEC 5" por "B250RLE" e a plaquetinha "Mercedes-Benz do Brasil" por Volvo do Brasil;
  - Plaquetas_chassi_volvo: plaqueta do chassi da Volvo do Brasil (simbolos, endereco,
    modelo B250RLE e numero de chassi 9BV...).
O volvo.materials.json cria <material>.skin_marca.volvo para cada uma, esconde os letreiros
originais (mi5_mat_066.skin_marca.volvo) e define mi5_sign_volvo, o material dos letreiros
Volvo (malhas de gen_volvo_letreiro.py). A peca mi5_o500u_marca_volvo (slot "skin_marca",
em mi5_o500u_volvo.jbeam) liga essa troca. Tambem esconde o volante e o painel antigos e
define os materiais das pecas do Caio (mi5_volvo_caio.dae, ver gen_volvo_caio.py).

Para pintar as texturas a mao: edite os *_volvo.color.png. O script NAO sobrescreve um
_volvo que ja existe, a nao ser com --force.

Uso (Python com numpy, ffmpeg no PATH ou em FFMPEG; fontes do Windows):
  python gen_volvo_texturas.py [--force] [--crops <pasta>]
--crops grava recortes antes/depois das areas editadas, para conferir.
"""
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))  # .../mi_v2
OUTS = [
    os.path.join(ROOT, "vehicles", "mi5_o500u"),
    os.path.normpath(os.path.join(HERE, "..", "mod", "vehicles", "mi5_o500u")),
]
VEH = OUTS[0]
TEX = os.path.join(VEH, "textures")
FONTS = r"C:\Windows\Fonts"
SKIN = "skin_marca.volvo"

NAVY = (24, 44, 96)


def ffmpeg():
    exe = os.environ.get("FFMPEG") or shutil.which("ffmpeg")
    if not exe:
        sys.exit("ffmpeg nao encontrado (defina FFMPEG)")
    return exe


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24])


def load(path):
    w, h = png_size(path)
    raw = subprocess.run([ffmpeg(), "-v", "error", "-i", path, "-f", "rawvideo",
                          "-pix_fmt", "rgba", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, w, 4).astype(np.float64)


# ---------------------------------------------------------------- desenho (numpy)

def grid(img):
    h, w = img.shape[:2]
    return np.mgrid[0:h, 0:w].astype(np.float64)


def cover(sdf):
    """Cobertura anti-serrilhada a partir da distancia com sinal (negativo = dentro)."""
    return np.clip(0.5 - sdf, 0, 1)


def blend(img, mask, color):
    color = np.broadcast_to(np.asarray(color, dtype=np.float64), img.shape[:2] + (3,)) \
        if np.ndim(color) == 1 else color
    img[..., :3] = img[..., :3] * (1 - mask[..., None]) + color * mask[..., None]


def fill_rect(img, x0, y0, x1, y1, color, noise=0.0, seed=1):
    patch = np.empty((y1 - y0, x1 - x0, 3))
    patch[:] = color
    if noise:
        patch += np.random.default_rng(seed).normal(0, noise, patch.shape[:2])[..., None]
    img[y0:y1, x0:x1, :3] = np.clip(patch, 0, 255)


def median_color(img, x0, y0, x1, y1, max_lum=None):
    px = img[y0:y1, x0:x1, :3].reshape(-1, 3)
    if max_lum is not None:
        lum = px @ np.array([0.299, 0.587, 0.114])
        px = px[lum < max_lum]
    return np.median(px, axis=0)


def convex_sdf(yy, xx, pts):
    """Distancia com sinal (aprox.) para um poligono convexo em sentido anti-horario na tela."""
    d = np.full(xx.shape, -np.inf)
    n = len(pts)
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        ex, ey = x1 - x0, y1 - y0
        length = np.hypot(ex, ey)
        # normal para fora (poligono horario em coordenadas de imagem, y para baixo)
        nx, ny = ey / length, -ex / length
        d = np.maximum(d, (xx - x0) * nx + (yy - y0) * ny)
    return d


def iron_mark(img, cx, cy, r, thick, color, arrow=True):
    """Simbolo Volvo: circulo com seta saindo a 45 graus para cima/direita."""
    yy, xx = grid(img)
    sdf = np.abs(np.hypot(xx - cx, yy - cy) - r) - thick / 2
    if arrow:
        ux, uy = np.cos(np.pi / 4), -np.sin(np.pi / 4)  # 45 graus, y da imagem para baixo
        px, py = -uy, ux
        shaft = 0.30 * r
        head_l, head_w = 0.42 * r, 0.30 * r
        base = r
        s0 = (cx + ux * base, cy + uy * base)
        s1 = (cx + ux * (base + r * 0.05 + shaft), cy + uy * (base + r * 0.05 + shaft))
        hw = thick / 2
        shaft_pts = [(s0[0] - px * hw, s0[1] - py * hw), (s1[0] - px * hw, s1[1] - py * hw),
                     (s1[0] + px * hw, s1[1] + py * hw), (s0[0] + px * hw, s0[1] + py * hw)]
        tip = (s1[0] + ux * head_l, s1[1] + uy * head_l)
        head_pts = [(s1[0] - px * head_w, s1[1] - py * head_w), tip,
                    (s1[0] + px * head_w, s1[1] + py * head_w)]
        for pts in (shaft_pts, head_pts):
            # garante orientacao consistente para convex_sdf
            area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
                       for i in range(len(pts)))
            if area < 0:
                pts = pts[::-1]
            sdf = np.minimum(sdf, convex_sdf(yy, xx, pts))
    mask = cover(sdf)
    if callable(color):
        color = color(yy, xx)
    blend(img, mask, color)


# ---------------------------------------------------------------- texto (ffmpeg drawtext)

def text(txt, font, size, color, cx, cy, anchor="c"):
    return {"text": txt, "font": font, "size": size, "color": color, "x": cx, "y": cy,
            "anchor": anchor}


def spaced(txt, font, size, color, cx, cy, step):
    """Letras espacadas (logotipo): uma entrada por letra, centros igualmente espacados."""
    x0 = cx - step * (len(txt) - 1) / 2
    return [text(ch, font, size, color, x0 + i * step, cy) for i, ch in enumerate(txt)]


def save(img, path, texts):
    h, w = img.shape[:2]
    with tempfile.TemporaryDirectory() as tmp:
        raw = os.path.join(tmp, "in.raw")
        np.clip(np.round(img), 0, 255).astype(np.uint8).tofile(raw)
        filters = []
        for i, t in enumerate(texts):
            font = os.path.basename(t["font"])
            if not os.path.exists(os.path.join(tmp, font)):
                shutil.copy(os.path.join(FONTS, t["font"]), os.path.join(tmp, font))
            with open(os.path.join(tmp, "t%d.txt" % i), "w", encoding="utf-8") as f:
                f.write(t["text"])
            x = "%.1f-tw/2" % t["x"] if t["anchor"] == "c" else "%.1f" % t["x"]
            filters.append("drawtext=fontfile=%s:textfile=t%d.txt:expansion=none:fontsize=%d:"
                           "fontcolor=0x%02X%02X%02X:x=%s:y=%.1f-th/2"
                           % (font, i, t["size"], *t["color"], x, t["y"]))
        with open(os.path.join(tmp, "vf.txt"), "w", encoding="utf-8") as f:
            f.write(",".join(filters) if filters else "null")
        subprocess.run([ffmpeg(), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba",
                        "-s", "%dx%d" % (w, h), "-i", "in.raw", "-/vf", "vf.txt",
                        "-frames:v", "1", "-pix_fmt", "rgba", "out.png"], cwd=tmp, check=True)
        shutil.copy(os.path.join(tmp, "out.png"), path)


# ---------------------------------------------------------------- edicoes

def bright_bbox(img, x0, y0, x1, y1, min_lum):
    lum = img[y0:y1, x0:x1, :3] @ np.array([0.299, 0.587, 0.114])
    ys, xs = np.nonzero(lum > min_lum)
    return x0 + xs.min(), y0 + ys.min(), x0 + xs.max(), y0 + ys.max()


def edit_millennium_base(img):
    texts = []
    # Escrita traseira "Mercedes-Benz" (caixa escura, letras claras)
    box = median_color(img, 8, 887, 256, 926, max_lum=70)
    fill_rect(img, 6, 886, 257, 927, box, noise=2.0)
    texts += spaced("VOLVO", "georgiab.ttf", 40, (205, 205, 205), 131, 906.5, 40)
    # Selo "BLUETEC 5" -> "B250RLE" (moldura escura mantida)
    fill_rect(img, 511, 820, 786, 863, (244, 244, 246))
    texts.append(text("B250RLE", "arialbd.ttf", 34, NAVY, 648.5, 841.5))
    # Plaquinha "Mercedes-Benz do Brasil Ltda."
    plate = median_color(img, 670, 921, 870, 946, max_lum=60)
    fill_rect(img, 668, 919, 872, 948, plate)
    texts += [text("VOLVO DO BRASIL VEÍCULOS LTDA.", "arialbd.ttf", 9, (235, 235, 235), 770, 925),
              text("Av. Juscelino K. de Oliveira, 2600 - CIC", "arial.ttf", 7, (220, 220, 220), 770, 933.5),
              text("Curitiba - Paraná - Indústria Brasileira", "arial.ttf", 7, (220, 220, 220), 770, 941)]
    return texts, [(0, 860, 270, 80), (495, 805, 310, 75), (655, 910, 230, 45)]


def light_box(img, x0, y0, x1, y1, min_lum=170, frac=0.3):
    """Limites de uma caixa clara (campo da plaqueta) dentro da janela, por colunas/linhas."""
    lum = img[y0:y1, x0:x1, :3] @ np.array([0.299, 0.587, 0.114])
    light = lum > min_lum
    cols = np.nonzero(light.mean(axis=0) > frac)[0]
    rows = np.nonzero(light.mean(axis=1) > frac)[0]
    bx0, bx1, by0, by1 = x0 + cols.min(), x0 + cols.max() + 1, y0 + rows.min(), y0 + rows.max() + 1
    px = img[by0:by1, bx0:bx1, :3].reshape(-1, 3)
    color = np.percentile(px[(px @ np.array([0.299, 0.587, 0.114])) > min_lum], 60, axis=0)
    return bx0, by0, bx1, by1, color


def edit_plaquetas(img):
    texts = []
    # Cabecalho "Mercedes Benz do Brasil" (4 linhas) -> Volvo do Brasil (3 linhas)
    fill_rect(img, 262, 350, 768, 415, (0, 0, 0))
    texts += [text("VOLVO DO BRASIL VEÍCULOS LTDA.", "arialbd.ttf", 21, (240, 240, 240), 512, 362),
              text("Av. Juscelino K. de Oliveira, 2600 - CIC", "arialbd.ttf", 14, (235, 235, 235), 512, 383),
              text("Curitiba - Paraná - Indústria Brasileira", "arialbd.ttf", 14, (235, 235, 235), 512, 401)]
    # Estrelas -> simbolo Volvo
    for x0, x1 in ((140, 250), (775, 885)):
        bx0, by0, bx1, by1 = bright_bbox(img, x0, 352, x1, 402, 150)
        cx, cy, r = (bx0 + bx1) / 2, (by0 + by1) / 2, max(bx1 - bx0, by1 - by0) / 2
        yy, xx = grid(img)
        # so dentro da chapa (a moldura clara comeca logo acima de y 352)
        blend(img, cover(np.hypot(xx - cx, yy - cy) - (r + 3)) * (yy >= 353), (0, 0, 0))
        iron_mark(img, cx - 0.12 * r, cy + 0.12 * r, 0.62 * r, max(0.16 * r, 3), (238, 238, 238))
    # Campo Modelo "0-500U / 1826/4x2" e No de identificacao: caixas claras detectadas
    x0, y0, x1, y1, field = light_box(img, 62, 448, 340, 486)
    fill_rect(img, x0, y0, x1, y1, field)
    texts.append(text("B250RLE / 4x2", "arialbd.ttf", 19, (120, 120, 120), (x0 + x1) / 2, (y0 + y1) / 2))
    x0, y0, x1, y1, field = light_box(img, 480, 446, 940, 486)
    fill_rect(img, x0, y0, x1, y1, field)
    texts.append(text("9BVR2C2A0EE159678", "arialbd.ttf", 25, (10, 10, 10), (x0 + x1) / 2, (y0 + y1) / 2))
    return texts, [(0, 330, 1024, 180)]


EDITS = [
    ("mi5_mat_001", "Millennium_Base.color.png", "Millennium_Base_volvo.color.png", edit_millennium_base),
    ("mi5_mat_049", "Plaquetas_chassi.color.png", "Plaquetas_chassi_volvo.color.png", edit_plaquetas),
]

# Pecas do Caio Millennium V Volvo B250RLE (gen_volvo_caio.py): o que a skin Volvo esconde do
# painel antigo, as texturas em textures/caio/ e os materiais de luz do mostrador
CAIO_TEX = "/vehicles/mi5_o500u/textures/caio/"
HIDDEN = ["mi5_mat_019", "mi5_mat_054", "mi5_mat_051", "mi5_painel_instr", "mi5_mat_050", "mi5_mat_052",
          "mi5_mat_053", "mi5_mat_055", "mi5_mat_056", "mi5_alavanca_seta", "mi5_adesivo_painel"]
CAIO_SOLID = {"mi5v_alcoa": ("Alcoa_Volvo", 0.5, 1), "mi5v_volante": ("Interior_Volante", 0.67, 1),
              "mi5v_coluna": ("Interior_Base_Volante", 0.67, 1), "mi5v_botoes": ("botoes2", 0.55, 1),
              # a textura da moldura e clara demais ao lado do painel escuro da cabine
              "mi5v_caixa": ("Painel", 0.67, 0.4)}
CAIO_LIT = ["mi5v_ponteiro", "mi5v_ind_fundo", "mi5v_ind_aviso", "mi5v_ind_bateria", "mi5v_ind_alto", "mi5v_ind_freio",
            "mi5v_ind_pare", "mi5v_ind_setad", "mi5v_ind_setae", "mi5v_ind_porta1", "mi5v_ind_porta2"]


def caio_material(name, tex, rough, emissive=None, shade=1):
    stage = {"baseColorFactor": [shade, shade, shade, 1], "roughnessFactor": rough, "metallicFactor": 0, "useAnisotropic": True,
             "baseColorMap": CAIO_TEX + tex + ".color.png"}
    if emissive:
        stage.update(emissiveMap=CAIO_TEX + emissive + ".color.png", emissiveFactor=[1, 1, 1], emissiveIntensityNits=50)
    return {"name": name, "mapTo": name, "class": "Material", "Stages": [stage, {}, {}, {}], "doubleSided": True,
            "materialTag0": "beamng", "materialTag1": "vehicle", "version": 1.5, "dynamicCubemap": True}


def caio_materials(base):
    mats = {}
    # Faces antigas separadas por fix_volvo_alavanca_dae.py: iguais ao material de origem
    for new, old in (("mi5_alavanca_seta", "mi5_mat_002"), ("mi5_adesivo_painel", "mi5_mat_004")):
        copy = json.loads(json.dumps(base[old]))
        copy["name"] = copy["mapTo"] = new
        mats[new] = copy
    for mat in HIDDEN:
        src = base.get(mat) or mats[mat]
        hidden = {k: v for k, v in src.items() if k != "Stages"}
        hidden["name"] = hidden["mapTo"] = "%s.%s" % (mat, SKIN)
        hidden["Stages"] = [{"baseColorFactor": [1, 1, 1, 0], "opacityFactor": 0, "emissive": False,
                             "emissiveFactor": [0, 0, 0], "roughnessFactor": 0.67, "metallicFactor": 0}, {}, {}, {}]
        hidden.update(alphaTest=True, alphaRef=127, castShadows=False)
        mats[hidden["name"]] = hidden
    for name, (tex, rough, shade) in CAIO_SOLID.items():
        mats[name] = caio_material(name, tex, rough, shade=shade)
    # Borracha: fosca, sem reflexo do ambiente, com o relevo no mapa de normais (gen_volvo_caio.py)
    tyre = caio_material("mi5v_pneu", "Pneu_Volvo", 0.92)
    tyre["Stages"][0]["normalMap"] = CAIO_TEX + "Pneu_Volvo.normal.png"
    tyre["dynamicCubemap"] = False
    mats["mi5v_pneu"] = tyre
    for name in CAIO_LIT:
        mats[name] = caio_material(name, "indicadores3", 0.55)
        mats[name + "_on"] = caio_material(name + "_on", "indicadores3", 0.55, "indicadores3_on")
    fis = json.loads(json.dumps(base["mi5_mat_051"]))
    fis["name"] = fis["mapTo"] = "mi5v_fis"
    fis["Stages"][0].update(baseColorMap="@mi5DashVolvo", emissiveMap="@mi5DashVolvo")
    mats["mi5v_fis"] = fis
    return mats


def write_materials():
    with open(os.path.join(VEH, "main.materials.json"), encoding="utf-8-sig") as f:
        base = json.load(f)
    mats = {}
    for mat, src, dst, _ in EDITS:
        m = json.loads(json.dumps(base[mat]))
        name = "%s.%s" % (mat, SKIN)
        m["name"] = m["mapTo"] = name
        old = "/vehicles/mi5_o500u/textures/" + src
        for stage in m["Stages"]:
            for k, v in stage.items():
                if v == old:
                    stage[k] = "/vehicles/mi5_o500u/textures/" + dst
        mats[name] = m
    # Letreiros (ver gen_volvo_letreiro.py): esconde os originais, que so usam mi5_mat_066,
    # e cria o material das malhas novas
    sign = base["mi5_mat_066"]
    hidden = json.loads(json.dumps(sign))
    hidden["name"] = hidden["mapTo"] = "mi5_mat_066.%s" % SKIN
    hidden["Stages"][0].update(baseColorFactor=[1, 1, 1, 0], opacityFactor=0, emissive=False,
                               emissiveFactor=[0, 0, 0])
    hidden.update(alphaTest=True, alphaRef=127, castShadows=False)
    mats[hidden["name"]] = hidden
    new = json.loads(json.dumps(sign))
    new["name"] = new["mapTo"] = "mi5_sign_volvo"
    mats["mi5_sign_volvo"] = new
    mats.update(caio_materials(base))
    data =(json.dumps(mats, indent=2, ensure_ascii=False) + "\n").replace("\n", "\r\n").encode("utf-8")
    for out in OUTS:
        with open(os.path.join(out, "volvo.materials.json"), "wb") as f:
            f.write(data)
    print("materiais:", ", ".join(mats))


def crop(path, rect, out):
    x, y, w, h = (int(round(v)) for v in rect)
    subprocess.run([ffmpeg(), "-v", "error", "-y", "-i", path, "-vf",
                    "crop=%d:%d:%d:%d,scale=iw*2:-1:flags=neighbor" % (w, h, x, y), out], check=True)


def main():
    args = sys.argv[1:]
    force = "--force" in args
    crops = args[args.index("--crops") + 1] if "--crops" in args else None
    for mat, src, dst, edit in EDITS:
        out = os.path.join(TEX, dst)
        if os.path.exists(out) and not force:
            print("mantido (ja existe, use --force):", dst)
        else:
            img = load(os.path.join(TEX, src))
            texts, rects = edit(img)
            save(img, out, texts)
            print("gerado:", dst)
            if crops:
                os.makedirs(crops, exist_ok=True)
                for i, r in enumerate(rects):
                    stem = os.path.splitext(os.path.splitext(dst)[0])[0]
                    crop(os.path.join(TEX, src), r, os.path.join(crops, "%s_%d_antes.png" % (stem, i)))
                    crop(out, r, os.path.join(crops, "%s_%d_depois.png" % (stem, i)))
        mirror = os.path.join(OUTS[1], "textures", dst)
        shutil.copy(out, mirror)
    write_materials()


if __name__ == "__main__":
    main()
