"""Gera os materiais acesos das luzes externas e do painel (luzes.materials.json) e o brilho das
lanternas traseiras (textures/Lanternas_g.color.png).

Os *_on do export_model.py nao tem emissiveMap, entao toda luz acendia como uma mancha branca
lisa (setas sem laranja, freio sem vermelho). Alem disso, no modelo do OMSI so o objeto
Brakelight (filete de 66 cm sobre a grade, mi5_mat_016) acendia no freio: as lentes vermelhas
das lanternas ficam em mi5_mat_014, junto com todo o resto da textura Lanternas.

Materiais criados (o glowMap do mi5_o500u_body, em mi5_o500u.jbeam editado a mao, aponta para
eles; o gen_art_jbeam.py copia esse glowMap para o articulado):
  mi5_lanternas_on       mi5_mat_014 e 016  Lanternas_g (so a faixa vermelha das lentes)
                         014 = taillight_filament*0.02 + brakelight_filament*0.98, 016 = freio,
                         ambos com materialEmissiveScaling
  mi5_drl_on             mi5_mat_026 (DRL)        Lanternas, branco frio
  mi5_farol_baixo_on     mi5_mat_029              Lanternas, branco
  mi5_farol_alto_on      mi5_mat_028              Lanternas, branco
  mi5_seta_on            mi5_mat_037 e 038        Lanternas tingida de ambar
  mi5_re_on              mi5_mat_057              Lanternas, branco
  mi5_painel_*_on        mi5_mat_052/053/055/056  luzes-espia do painel (azul, vermelho, verde)
As luzes sao LED (pedido do usuario em 2026-11-03: "nao devem ser suaves"): acendem e apagam na
hora. Os bulbos do mi5_o500u_body sao led_modern_* e os eletricos *_filament das lanternas, freio,
re e setas nao tem smoother; so os farois halogenos (lowbeam/highbeam/lowhighbeam_filament)
mantem o fade. As luzes de posicao/marcadores usam taillight_filament, que nao tem smoother.

Lanternas_g: so a faixa vermelha das lanternas traseiras (u 0.395-0.452, v 0.05-0.56 da
Lanternas). Nenhuma outra face de mi5_mat_014 usa essa regiao (conferido no mi5_body em
2026-11-02), entao trocar o material inteiro acende so as lentes traseiras.

Intensidades medidas no jogo em 2026-11-02/03: 5000 nits mal aparece de dia contra a faixa
vermelha da carroceria; 100000 nits no freio aparece de dia, e os 2% da lanterna (2000 nits)
ficam um vermelho fraco a noite.

Uso (Python com numpy, ffmpeg no PATH ou em FFMPEG):
  python gen_luzes.py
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
TEX_PATH = "/vehicles/mi5_o500u/textures/"
SRC = "Lanternas.color.png"
GLOW = "Lanternas_g.color.png"
# Faixa vermelha das lanternas traseiras na Lanternas (UV do Blender, v para cima)
U0, U1, V0, V1 = 0.395, 0.452, 0.05, 0.56

# nome: (materiais do glowMap que usam este "on", emissiveMap, emissiveFactor, nits)
EXTERNAS = {
    "mi5_lanternas_on": (["mi5_mat_014", "mi5_mat_016"], GLOW, [1, 1, 1], 100000),
    # Farois e DRL fortes demais viram borroes brancos a noite; com estes valores o DRL ainda
    # aparece de dia como um filete de LED
    "mi5_drl_on": (["mi5_mat_026"], SRC, [0.9, 0.95, 1], 15000),
    "mi5_farol_baixo_on": (["mi5_mat_029"], SRC, [1, 0.97, 0.9], 8000),
    "mi5_farol_alto_on": (["mi5_mat_028"], SRC, [1, 0.97, 0.9], 15000),
    "mi5_seta_on": (["mi5_mat_037", "mi5_mat_038"], SRC, [1, 0.42, 0.03], 150000),
    "mi5_re_on": (["mi5_mat_057"], SRC, [1, 1, 1], 30000),
}
# Luzes-espia do painel Mercedes: quadradinhos sem textura. Emissivo acima de ~0.6 estoura para
# branco, entao a cor tambem vai no baseColorFactor. nome: (materiais, base, emissiveFactor)
PAINEL = {
    "mi5_painel_alto_on": (["mi5_mat_052"], [0.1, 0.25, 0.9, 1], [0.05, 0.15, 0.7]),
    "mi5_painel_freiomao_on": (["mi5_mat_053"], [0.9, 0.08, 0.05, 1], [0.7, 0.03, 0.02]),
    "mi5_painel_seta_on": (["mi5_mat_055", "mi5_mat_056"], [0.1, 0.8, 0.1, 1], [0.05, 0.6, 0.08]),
}


def ffmpeg():
    exe = os.environ.get("FFMPEG") or shutil.which("ffmpeg")
    if not exe:
        sys.exit("ffmpeg nao encontrado (defina FFMPEG)")
    return exe


def load(path):
    with open(path, "rb") as f:
        w, h = struct.unpack(">II", f.read(24)[16:24])
    raw = subprocess.run([ffmpeg(), "-v", "error", "-i", path, "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, w, 3).astype(np.float64)


def save(img, path):
    h, w = img.shape[:2]
    with tempfile.TemporaryDirectory() as tmp:
        raw = os.path.join(tmp, "in.raw")
        np.clip(np.round(img), 0, 255).astype(np.uint8).tofile(raw)
        subprocess.run([ffmpeg(), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                        "-s", "%dx%d" % (w, h), "-i", "in.raw", "-frames:v", "1",
                        "-pix_fmt", "rgb24", "out.png"], cwd=tmp, check=True)
        shutil.copy(os.path.join(tmp, "out.png"), path)


def glow_map():
    img = load(os.path.join(VEH, "textures", SRC))
    h, w = img.shape[:2]
    x0, x1 = int(U0 * w), int(np.ceil(U1 * w))
    y0, y1 = int((1 - V1) * h), int(np.ceil((1 - V0) * h))
    r, g, b = (img[y0:y1, x0:x1, i] for i in range(3))
    red = (r > 60) & (r > 1.6 * g) & (r > 1.6 * b)
    # Mantem o desenho dos LEDs (canal R) e satura para vermelho
    level = np.where(red, 0.55 + 0.45 * r / 255.0, 0.0)
    out = np.zeros_like(img)
    out[y0:y1, x0:x1, 0] = 255 * level
    out[y0:y1, x0:x1, 1] = 28 * level
    out[y0:y1, x0:x1, 2] = 18 * level
    print("brilho: %d pixels vermelhos em x %d-%d, y %d-%d" % (red.sum(), x0, x1, y0, y1))
    return out


def base_of(base, keys, name):
    """Copia o material apagado; os que dividem um "on" precisam ser iguais."""
    cores = []
    for k in keys:
        m = json.loads(json.dumps(base[k]))
        m.pop("name"); m.pop("mapTo")
        cores.append(m)
    if any(c != cores[0] for c in cores):
        sys.exit("%s: %s mudaram e nao sao mais iguais; revise o script" % (name, ", ".join(keys)))
    on = cores[0]
    on["name"] = on["mapTo"] = name
    return on


def materials():
    with open(os.path.join(VEH, "main.materials.json"), encoding="utf-8-sig") as f:
        base = json.load(f)
    mats = {}
    for name, (keys, tex, factor, nits) in EXTERNAS.items():
        on = base_of(base, keys, name)
        on["Stages"][0].update(emissiveMap=TEX_PATH + tex, emissiveFactor=factor, emissiveIntensityNits=nits)
        mats[name] = on
    for name, (keys, color, factor) in PAINEL.items():
        on = base_of(base, keys, name)
        on["Stages"][0].update(baseColorFactor=color, emissive=True, emissiveFactor=factor, glow=True)
        mats[name] = on
    return mats


def main():
    glow = glow_map()
    mats = materials()
    data = (json.dumps(mats, indent=2, ensure_ascii=False) + "\n").replace("\n", "\r\n").encode("utf-8")
    for out in OUTS:
        save(glow, os.path.join(out, "textures", GLOW))
        with open(os.path.join(out, "luzes.materials.json"), "wb") as f:
            f.write(data)
    print("ok:", GLOW, "+", len(mats), "materiais em luzes.materials.json em", len(OUTS), "pastas")


if __name__ == "__main__":
    main()
