"""Gera os arquivos das pecas "estilo Capsule" do Millenium V (2026-10-13).

Saidas (em vehicles/mi5_o500u e em mod/vehicles/mi5_o500u):
  mi5_o500u_recursos.jbeam   pecas: ar-condicionado Valeo, limpadores pantograficos, letreiro LED / fixo,
                             comandos e iluminacao da cabine (props, luzes, glowMap, botoes clicaveis)
  recursos.materials.json    materiais das telas HTML, luzes separadas, LEDs
  mi5_o500u.interaction.json comandos do onibus (fileversion 2), a partir de tools/acoes_veiculo.json. O jogo
                             (0.39.4) so acha os comandos dos botoes clicaveis nesse arquivo; as teclas tambem
                             leem dele. Por isso o input_actions.json foi removido (duplicaria as acoes)
  sounds/mi5_*.ogg           bip de porta, ventilador, bip do painel e embreagem do compressor sao
                             sintetizados aqui; unidade do A/C, ventilacao e limpador vem do Capsule (CYCJoseph),
                             convertidos para mono (som 3D)

Le build/recursos_cabine.json (gerado por tools/fix_recursos_cabine.py no Blender): pivos dos limpadores e do
ventilador, centros dos botoes do painel e das telas. Rode este script de novo depois do fix_recursos_cabine.py.

Uso (Python com numpy, ffmpeg no PATH ou em FFMPEG; o Python do Blender serve):
  python gen_recursos.py [--capsule <pasta vehicles/capsule>]
"""
import copy
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUTS = [ROOT.parent / 'vehicles/mi5_o500u', ROOT / 'mod/vehicles/mi5_o500u']
VEH = OUTS[0]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from jbeam_utils import loads  # noqa: E402

SR = 44100
FB_GROUPS = ["mi5_o500u_frame", "mi5_o500u_frame_upper", "mi5_o500u_side_L", "mi5_o500u_side_R",
             "mi5_o500u_frontpanel", "mi5_o500u_roof", "mi5_o500u_interior"]
PROP_REFS = ["fm3r", "fm3l", "fm5r"]
# Every vehicle action: with clickable triggers the game only keeps bindings listed in "actionsEnabled".
ACOES_ANTIGAS = ["max_rideHeight", "default_rideHeight", "toggle_kneel", "toggle_doors", "toggle_doors_left", "setGearR", "setGearD",
                 "retarder_up", "retarder_down", "toggle_retarder_mode"]


def ffmpeg():
    exe = os.environ.get("FFMPEG") or shutil.which("ffmpeg")
    if not exe:
        sys.exit("ffmpeg nao encontrado (defina FFMPEG)")
    return exe


# ---------------------------------------------------------------- 5x7 LED font (same table as display/mi5_led.js)
FONT = {
    ' ': [0, 0, 0, 0, 0, 0, 0], 'A': [14, 17, 17, 17, 31, 17, 17], 'C': [14, 17, 16, 16, 16, 17, 14],
    'D': [28, 18, 17, 17, 17, 18, 28], 'I': [14, 4, 4, 4, 4, 4, 14], 'L': [16, 16, 16, 16, 16, 16, 31],
    'O': [14, 17, 17, 17, 17, 17, 14], 'P': [30, 17, 17, 30, 16, 16, 16], 'R': [30, 17, 17, 30, 20, 18, 17],
    'S': [15, 16, 16, 14, 1, 1, 30], 'T': [31, 4, 4, 4, 4, 4, 4],
}


def glyph_cols(ch):
    rows = FONT[ch]
    if ch == ' ':
        return [[0] * 7] * 3
    cols = [[(rows[r] >> (4 - c)) & 1 for r in range(7)] for c in range(5)]
    while cols and not any(cols[0]): cols.pop(0)
    while cols and not any(cols[-1]): cols.pop()
    return cols


def text_dots(text):
    cols = []
    for i, ch in enumerate(text):
        if i: cols.append([0] * 7)
        cols.extend(glyph_cols(ch))
    return np.array(cols, dtype=np.uint8).T  # 7 x N


# ---------------------------------------------------------------- LED panel image (kept for reuse)
def led_panel(w, h, lines, color=(255, 40, 20)):
    """Black panel with the lines drawn as round LED dots, centred; returns an h x w x 3 uint8 image."""
    maps = [text_dots(t) for t in lines]
    rows = len(lines) * 7 + (len(lines) - 1) * 2
    cols = max(m.shape[1] for m in maps)
    pitch = min(w / (cols + 2), h / (rows + 2))
    grid = np.zeros((rows, cols), np.uint8)
    for i, m in enumerate(maps):
        x0 = (cols - m.shape[1]) // 2
        grid[i * 9:i * 9 + 7, x0:x0 + m.shape[1]] = m
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) + 0.5
    ox, oy = (w - cols * pitch) / 2, (h - rows * pitch) / 2
    gx, gy = (xx - ox) / pitch, (yy - oy) / pitch
    ix, iy = np.floor(gx).astype(int), np.floor(gy).astype(int)
    inside = (ix >= 0) & (ix < cols) & (iy >= 0) & (iy < rows)
    lit = np.zeros((h, w), bool)
    lit[inside] = grid[iy[inside], ix[inside]] > 0
    d = np.hypot(gx - ix - 0.5, gy - iy - 0.5)
    dot = np.clip((0.42 - d) / 0.08, 0, 1)           # anti-aliased round dot
    unlit = np.where(inside, dot * 0.10, 0)          # faint dark LEDs, like a real unlit panel
    a = np.where(lit, dot, unlit)
    img = np.zeros((h, w, 3), np.float32)
    for k in range(3):
        img[..., k] = a * color[k]
    return np.clip(img, 0, 255).astype(np.uint8)


def write_png(path, img):
    h, w, _ = img.shape
    subprocess.run([ffmpeg(), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (w, h),
                    "-i", "-", "-frames:v", "1", str(path)], input=img.tobytes(), check=True)


# ---------------------------------------------------------------- sounds
def write_ogg(name, x, mono=True):
    x = np.asarray(x, np.float64)
    x = x / max(np.max(np.abs(x)), 1e-9) * 0.89
    pcm = (x * 32767).astype('<i2')
    tmp = Path(tempfile.mkdtemp()) / (name + '.wav')
    with wave.open(str(tmp), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    encode(tmp, name + '.ogg')
    shutil.rmtree(tmp.parent)


def encode(src, dst_name, mono=False):
    # encode once and copy: every libvorbis run picks a new stream serial, and mod/ must stay byte-identical
    first = OUTS[0] / 'sounds' / dst_name
    first.parent.mkdir(exist_ok=True)
    subprocess.run([ffmpeg(), "-v", "error", "-y", "-i", str(src)] + (["-ac", "1"] if mono else []) +
                   ["-c:a", "libvorbis", "-q:a", "6", str(first)], check=True)
    for out in OUTS[1:]:
        (out / 'sounds').mkdir(exist_ok=True)
        shutil.copy2(first, out / 'sounds' / dst_name)


def t_axis(sec):
    return np.arange(int(SR * sec)) / SR


def som_bip_porta():
    """Door-closing buzzer: five 2.4 kHz beeps."""
    t = t_axis(1.62)
    gate = ((t % 0.32) < 0.17).astype(float)
    ramp = np.convolve(gate, np.ones(130) / 130, mode='same')
    tone = np.sin(2 * np.pi * 2400 * t) + 0.3 * np.sin(2 * np.pi * 7200 * t)
    return ramp * tone


def som_bip_painel():
    t = t_axis(0.075)
    env = np.minimum(1, np.minimum(t / 0.003, (0.075 - t) / 0.004))
    return env * (np.sin(2 * np.pi * 2730 * t) + 0.15 * np.sin(2 * np.pi * 5460 * t))


def som_embreagem():
    """Electromagnetic clutch of the A/C compressor: a dry metallic 'tchac' with a short low thump."""
    rng = np.random.default_rng(13)
    t = t_axis(0.16)
    noise = rng.standard_normal(len(t))
    spec = np.fft.rfft(noise); f = np.fft.rfftfreq(len(t), 1 / SR)
    spec *= np.exp(-((f - 3200) / 1800) ** 2)
    click = np.fft.irfft(spec, len(t)) * np.exp(-t / 0.012)
    ring = np.sin(2 * np.pi * 4100 * t) * np.exp(-t / 0.025) * 0.35
    thump = np.sin(2 * np.pi * 85 * t) * np.exp(-t / 0.03) * 0.6
    return click / np.max(np.abs(click)) + ring + thump


def som_ventilador():
    """Seamless 4 s loop of the small driver fan: airflow noise, blade-pass tone and motor hum (pitch 1 = full speed)."""
    T = 4.0; n = int(SR * T)
    rng = np.random.default_rng(7)
    f = np.fft.rfftfreq(n, 1 / SR)
    spec = (rng.standard_normal(len(f)) + 1j * rng.standard_normal(len(f)))
    shape = 1 / (1 + (f / 900) ** 2) * (f / (f + 120)) * 0.9
    spec *= shape
    out = np.fft.irfft(spec, n)
    out /= np.max(np.abs(out))
    t = np.arange(n) / SR
    bpf = 140.0   # 5 blades x 28 rev/s; a whole number of cycles in T keeps the loop seamless
    hum = sum(a * np.sin(2 * np.pi * bpf * k * t + k) for k, a in ((1, 0.22), (2, 0.08), (3, 0.04)))
    motor = 0.05 * np.sin(2 * np.pi * 600 * t)
    return out * 0.8 + hum + motor


def sons(capsule):
    write_ogg('mi5_porta_bip', som_bip_porta())
    write_ogg('mi5_ac_bip', som_bip_painel())
    write_ogg('mi5_ac_embreagem', som_embreagem())
    write_ogg('mi5_ventilador', som_ventilador())
    copias = {'capsule_ac.ogg': 'mi5_ac_unidade.ogg', 'capsule_vent.ogg': 'mi5_ac_ventilacao.ogg',
              'capsule_wiper_1.ogg': 'mi5_limpador_1.ogg', 'capsule_wiper_2.ogg': 'mi5_limpador_2.ogg'}
    for src, dst in copias.items():
        p = Path(capsule) / 'sounds' / src if capsule else None
        if p and p.exists():
            encode(p, dst, mono=True)
        elif not all((out / 'sounds' / dst).exists() for out in OUTS):
            sys.exit('falta %s: passe --capsule <pasta vehicles/capsule> na primeira execucao' % dst)


# ---------------------------------------------------------------- materials
def materiais():
    base = json.loads((VEH / 'main.materials.json').read_text())

    def rec(name, stage, **extra):
        r = {"name": name, "mapTo": name, "class": "Material", "Stages": [stage, {}, {}, {}], "doubleSided": True,
             "materialTag0": "beamng", "materialTag1": "vehicle", "version": 1.5, "dynamicCubemap": True}
        r.update(extra)
        return r

    def like(src, name, **stage):
        r = copy.deepcopy(base[src]); r['name'] = r['mapTo'] = name; r['Stages'][0].update(stage)
        return r

    m = {}
    m['mi5_invisivel'] = rec('mi5_invisivel', {"baseColorFactor": [1, 1, 1, 0], "opacityFactor": 0, "emissive": False},
                             alphaTest=True, alphaRef=127, castShadows=False)
    for i in (1, 2, 3):
        m['mi5_luz_salao%d' % i] = like('mi5_mat_036', 'mi5_luz_salao%d' % i)
        m['mi5_luz_salao%d_on' % i] = like('mi5_mat_036_on', 'mi5_luz_salao%d_on' % i)
    for n in ('mi5_luz_porta', 'mi5_luz_motorista'):
        m[n] = like('mi5_mat_014', n)
        m[n + '_on'] = like('mi5_mat_014', n + '_on', emissive=True, emissiveFactor=[2, 2, 2], glow=True)
    # the stop request was removed on 2026-10-17: its strips keep their faces (UVs made for the old text texture),
    # so they become a plain unlit smoked panel
    m['mi5_parada_solicitada'] = rec('mi5_parada_solicitada', {"baseColorFactor": [0.05, 0.05, 0.05, 1],
                                                               "roughnessFactor": 0.35, "metallicFactor": 0})
    leds = {'parada': (1, 0.08, 0.03), 'alerta': (1, 0.06, 0.02), 'letreiro': (0.15, 1, 0.2), 'desemb': (1, 0.55, 0.02),
            'exaustores': (0.15, 1, 0.2), 'cadeirante': (0.1, 0.35, 1)}
    for n, c in leds.items():
        k = 'mi5_led_' + n
        m[k] = rec(k, {"baseColorFactor": [c[0] * 0.12, c[1] * 0.12, c[2] * 0.12, 1], "roughnessFactor": 0.3, "metallicFactor": 0})
        m[k + '_on'] = rec(k + '_on', {"baseColorFactor": [c[0], c[1], c[2], 1], "roughnessFactor": 0.3, "metallicFactor": 0,
                                       "emissive": True, "emissiveFactor": [c[0] * 3, c[1] * 3, c[2] * 3], "glow": True})
    for mat, tex in (('mi5_led_frente', '@mi5_led_frente'), ('mi5_led_tras', '@mi5_led_tras'),
                     ('mi5_icu_tela', '@mi5_icu'), ('mi5_ac_tela', '@mi5_ac'), ('mi5_monitor_tela', '@mi5_monitor'),
                     ('mi5_multiplex_tela', '@mi5_multiplex')):
        # without emissiveMap the emissive factor glows as a flat white panel at night
        m[mat] = rec(mat, {"baseColorMap": tex, "baseColorFactor": [1, 1, 1, 1], "roughnessFactor": 0.25,
                           "metallicFactor": 0, "emissiveMap": tex, "emissiveFactor": [1, 1, 1]},
                     dynamicCubemap=False, doubleSided=False)
    text = json.dumps(m, indent=2).replace('\n', '\r\n')
    for out in OUTS:
        (out / 'recursos.materials.json').write_bytes(text.encode('utf-8'))


# ---------------------------------------------------------------- jbeam
def nodes_of_main():
    parts = loads((VEH / 'mi5_o500u.jbeam').read_text(encoding='utf8'))
    nodes = {}
    for part in parts.values():
        for r in part.get('nodes', [])[1:]:
            if isinstance(r, list): nodes[r[0]] = np.array(r[1:4], float)
    return nodes


class Frame:
    """Trigger frame from three nodes: X towards idX, Y towards idY (made orthogonal), Z = Y x X.
    (Z = Y x X is how the Capsule's triggers and lights resolve: ref on the left, X to the right, Y rearwards,
    positive Z is up.)"""
    def __init__(self, nodes, ref, idx, idy):
        self.names = [ref, idx, idy]
        o = nodes[ref]; x = nodes[idx] - o; x /= np.linalg.norm(x)
        y = nodes[idy] - o; y -= y.dot(x) * x; y /= np.linalg.norm(y)
        self.o, self.x, self.y, self.z = o, x, y, np.cross(y, x)

    def local(self, p):
        d = np.array(p, float) - self.o
        return {"x": round(float(d.dot(self.x)), 4), "y": round(float(d.dot(self.y)), 4), "z": round(float(d.dot(self.z)), 4)}


def trigger(frame, tid, pos, size, label, color=(0.2, 0.8, 1, 0.35)):
    s = size if isinstance(size, (int, float)) else {"x": size[0], "y": size[1], "z": size[2]}
    kind = "sphere" if isinstance(size, (int, float)) else "box"
    return [tid] + frame.names + [kind, s, {"x": 0, "y": 0, "z": 0}, {"x": 0, "y": 0, "z": 0}, {"x": 0, "y": 0, "z": 0},
                                  frame.local(pos), {"color": list(color), "label": label}]


def gt(p):
    return {"x": round(float(p[0]), 5), "y": round(float(p[1]), 5), "z": round(float(p[2]), 5)}


TRIG_HEADER = ["id", "idRef:", "idX:", "idY:", "type", "size", "baseRotation", "rotation", "translation", "baseTranslation"]
PROP_HEADER = ["func", "mesh", "idRef:", "idX:", "idY:", "baseRotation", "rotation", "translation", "min", "max", "offset", "multiplier"]
Z3 = {"x": 0, "y": 0, "z": 0}


def actions_enabled(extra):
    return [["id"]] + [[a] for a in ACOES_ANTIGAS + ACOES_NOVAS]


ACOES_NOVAS = ["mi5_ac_liga", "mi5_ac_vent_mais", "mi5_ac_vent_menos", "mi5_ac_vent_ciclo", "mi5_ac_temp_mais",
               "mi5_ac_temp_menos", "mi5_ac_gelar", "mi5_ac_recirc", "mi5_luz_salao", "mi5_luz_salao1",
               "mi5_luz_salao2", "mi5_luz_salao3", "mi5_luz_motorista",
               "mi5_ventilador", "mi5_limpador_ciclo", "mi5_limpador_borrifar", "mi5_letreiro_proximo",
               "mi5_letreiro_anterior", "mi5_letreiro_ok", "mi5_letreiro_cancelar", "mi5_letreiro_liga"]


def jbeam():
    rc = json.loads((ROOT / 'build/recursos_cabine.json').read_text())
    nodes = nodes_of_main()
    bt = {k: v['centre'] for k, v in rc['buttons'].items()}
    f_teto = Frame(nodes, 'tt1l', 'tt1r', 'tt2l')     # roof above the driver (Valeo panel)
    f_painel = Frame(nodes, 'sm1ll', 'sm1rr', 'sm2ll')  # front wall at belt height (dashboard)
    f_coluna = Frame(nodes, 'sp1ll', 'sp1rr', 'sp3ll')  # windscreen pillars (Mobitec, fan)
    
    parts = {}
    # ------------------------------------------------ Ar-condicionado
    trig = [TRIG_HEADER,
            trigger(f_teto, "mi5_ac_vent", bt['AC_bt_vent'], (0.016, 0.018, 0.016), "Ventilacao (auto/1-4)"),
            trigger(f_teto, "mi5_ac_gelar", bt['AC_Valeo_bt_Gelar'], (0.016, 0.018, 0.016), "Gelar (compressor)"),
            trigger(f_teto, "mi5_ac_recirc", bt['Painel_AC_Valeo_Recirc'], (0.016, 0.018, 0.016), "Recirculacao"),
            trigger(f_teto, "mi5_ac_tempdn", bt['Painel_AC_Valeo_TempDn'], (0.016, 0.018, 0.016), "Temperatura -"),
            trigger(f_teto, "mi5_ac_tempup", bt['Painel_AC_Valeo_TempUp'], (0.016, 0.018, 0.016), "Temperatura +"),
            trigger(f_teto, "mi5_ac_tela", rc['screens']['mi5_ac_tela']['centre'], (0.02, 0.036, 0.02), "Liga/desliga o ar")]
    parts["mi5_o500u_ac_valeo"] = {
        "information": {"authors": "conversao local Millenium V; ideia do Capsule (CYCJoseph)",
                        "name": "Ar-condicionado Valeo (unidade de teto)", "value": 42000},
        "slotType": "mi5_o500u_arcondicionado",
        "variables": [["name", "type", "unit", "category", "default", "min", "max", "title", "description"],
                      ["$mi5_ac_kw", "range", "kW", "Ar-condicionado", 32, 18, 45, "Capacidade de refrigeracao",
                       "Potencia frigorifica da unidade de teto (onibus urbano de 13 m: 30-35 kW)", {"stepDis": 1}],
                      ["$mi5_ac_torque", "range", "Nm", "Ar-condicionado", 70, 0, 120, "Carga do compressor",
                       "Torque que o compressor tira do motor quando a embreagem esta acoplada", {"stepDis": 5}],
                      ["$mi5_ac_clima", "range", "C", "Ar-condicionado", 0, 0, 42, "Temperatura externa",
                       "0 = a do mapa; outro valor fixa o clima (ex.: 33 = verao em Sao Paulo)", {"stepDis": 1}]],
        "controller": [["fileName"], ["mi5_arcondicionado", {
            "capacidadeKW": "$mi5_ac_kw", "torqueCompressor": "$mi5_ac_torque", "climaFixo": "$mi5_ac_clima",
            "marchaLentaAC": 720,
            "unidadeNode": "tt9l", "ventNode": "stc1l", "painelNode": "tt1l",
            "telaMaterial": "@mi5_ac", "telaHtml": "local://local/vehicles/mi5_o500u/display/ac_valeo.html",
            "somUnidade": "vehicles/mi5_o500u/sounds/mi5_ac_unidade.ogg",
            "somVent": "vehicles/mi5_o500u/sounds/mi5_ac_ventilacao.ogg",
            "somBip": "file:>vehicles>mi5_o500u>sounds>mi5_ac_bip.ogg",
            "somEmbreagem": "file:>vehicles>mi5_o500u>sounds>mi5_ac_embreagem.ogg"}]],
        "flexbodies": [["mesh", "[group]:", "nonFlexMaterials"], ["mi5_ac_tela", FB_GROUPS, []]],
        "triggers2": trig,
        "triggerEventLinks2": [["triggerId:triggers2", "triggerInput", "inputAction"],
                               ["mi5_ac_vent", "action0", "mi5_ac_vent_ciclo"], ["mi5_ac_gelar", "action0", "mi5_ac_gelar"],
                               ["mi5_ac_recirc", "action0", "mi5_ac_recirc"], ["mi5_ac_tempdn", "action0", "mi5_ac_temp_menos"],
                               ["mi5_ac_tempup", "action0", "mi5_ac_temp_mais"], ["mi5_ac_tela", "action0", "mi5_ac_liga"]],
        "actionsEnabled": actions_enabled([]),
    }

    # ------------------------------------------------ Limpadores
    props = [PROP_HEADER]
    lim = {}
    for tag, w in rc['wipers'].items():
        for role in ('arm1', 'arm2'):
            a = w[role]
            props.append(["mi5_limpador_ang", a['mesh']] + PROP_REFS + [Z3, {"x": 0, "y": w['sign'], "z": 0}, Z3, -360, 360, 0, 1,
                          {"baseTranslationGlobal": gt(a['baseTranslationGlobal']), "baseRotationGlobal": w['baseRotationGlobal']}])
        b = w['blade']
        props.append(["mi5_limpador_" + tag + "_palheta", b['mesh']] + PROP_REFS + [Z3, Z3, Z3, 0, 1, 0, 1,
                      {"baseTranslationGlobal": gt(b['baseTranslationGlobal']), "baseRotationGlobal": Z3}])
        lim[tag] = {"palheta": b['mesh'], "braco": w['arm'], "eixo": w['normal'], "sinal": w['sign']}
    parts["mi5_o500u_limpadores_pantograficos"] = {
        "information": {"authors": "conversao local Millenium V; modos do Capsule (CYCJoseph)",
                        "name": "Limpadores pantograficos", "value": 900},
        "slotType": "mi5_o500u_limpadores",
        "controller": [["fileName"], ["mi5_limpadores", {
            "anguloMax": 68, "periodoBaixa": 1.6, "periodoAlta": 1.05, "pausaIntermitente": 3.5,
            # prop translation is applied in the idRef/idX/idY frame: X to fm3l (+x), Y to fm5r (+y), Z = Y x X (down)
            "sinalTranslacao": [1, 1, -1],
            "limpadores": lim, "somNode": "fp4",
            "som1": "file:>vehicles>mi5_o500u>sounds>mi5_limpador_1.ogg",
            "som2": "file:>vehicles>mi5_o500u>sounds>mi5_limpador_2.ogg"}]],
        "props": props,
        "triggers2": [TRIG_HEADER, trigger(f_painel, "mi5_limpador", bt['bt_LimpadorLD'], (0.017, 0.012, 0.012), "Limpador (modo)")],
        "triggerEventLinks2": [["triggerId:triggers2", "triggerInput", "inputAction"], ["mi5_limpador", "action0", "mi5_limpador_ciclo"]],
        "actionsEnabled": actions_enabled([]),
    }

    # ------------------------------------------------ Letreiro
    icu = [TRIG_HEADER]
    for b_, act, lab in (('ICU402_up', 'mi5_letreiro_proximo', 'Linha seguinte'), ('ICU402_right', 'mi5_letreiro_proximo', 'Linha seguinte'),
                         ('ICU402_down', 'mi5_letreiro_anterior', 'Linha anterior'), ('ICU402_left', 'mi5_letreiro_anterior', 'Linha anterior'),
                         ('ICU402_ok', 'mi5_letreiro_ok', 'Confirmar linha'), ('ICU402_cancel', 'mi5_letreiro_cancelar', 'Cancelar')):
        icu.append(trigger(f_coluna, "mi5_" + b_.lower(), bt[b_], (0.014, 0.012, 0.012), lab, (1, 0.7, 0.1, 0.35)))
    icu.append(trigger(f_painel, "mi5_bt_letreiro", bt['bt_Letreiro'], (0.017, 0.012, 0.012), "Letreiro liga/desliga", (1, 0.7, 0.1, 0.35)))
    links = [["triggerId:triggers2", "triggerInput", "inputAction"]] + [[r[0], "action0", act] for r, act in zip(icu[1:], [
        'mi5_letreiro_proximo', 'mi5_letreiro_proximo', 'mi5_letreiro_anterior', 'mi5_letreiro_anterior', 'mi5_letreiro_ok',
        'mi5_letreiro_cancelar', 'mi5_letreiro_liga'])]
    parts["mi5_o500u_letreiro_led"] = {
        "information": {"authors": "conversao local Millenium V", "name": "Letreiro de LED Mobitec (linha e destino)", "value": 6500},
        "slotType": "mi5_o500u_letreiro",
        "controller": [["fileName"], ["mi5_letreiro", {
            "arquivoLinhas": "vehicles/mi5_o500u/letreiro/linhas.json",
            "frenteMaterial": "@mi5_led_frente", "frenteHtml": "local://local/vehicles/mi5_o500u/display/led_frente.html",
            "trasMaterial": "@mi5_led_tras", "trasHtml": "local://local/vehicles/mi5_o500u/display/led_tras.html",
            "icuMaterial": "@mi5_icu", "icuHtml": "local://local/vehicles/mi5_o500u/display/icu402.html",
            "somBip": "file:>vehicles>mi5_o500u>sounds>mi5_ac_bip.ogg", "bipNode": "sp1ll"}]],
        "flexbodies": [["mesh", "[group]:", "nonFlexMaterials"], ["mi5_led_frente", FB_GROUPS, []],
                       ["mi5_led_tras", FB_GROUPS, []], ["mi5_icu_tela", FB_GROUPS, []]],
        "triggers2": icu, "triggerEventLinks2": links, "actionsEnabled": actions_enabled([]),
    }
    parts["mi5_o500u_letreiro_fixo"] = {
        "information": {"authors": "conversao local Millenium V", "name": "Letreiro fixo (MILLENIUM V / modelo)", "value": 0},
        "slotType": "mi5_o500u_letreiro",
    }

    # ------------------------------------------------ Cabine: luzes, ventilador, portas
    luz = {"lightInnerAngle": 0, "lightOuterAngle": 150, "lightBrightness": 0.42, "lightRange": 3.4,
           "lightColor": {"r": 255, "g": 247, "b": 232, "a": 255}, "lightAttenuation": {"x": 0, "y": 1, "z": 1},
           "lightCastShadows": False, "flareName": "", "flareScale": 0, "cookieName": "", "texSize": 256, "shadowSoftness": 0.5}
    fan = rc['fan']
    props = [PROP_HEADER, luz]
    for circ, ys in (("mi5_salao1", (-4.55, -3.25)), ("mi5_salao2", (-0.95, 0.95)), ("mi5_salao3", (2.65, 4.3))):
        for y in ys:
            props.append([circ, "POINTLIGHT"] + PROP_REFS + [Z3, Z3, Z3, 0, 0, 0, 1, {"baseTranslationGlobal": {"x": 0, "y": y, "z": 2.95}}])
    props.append({"lightBrightness": 0.1, "lightRange": 1.3, "lightColor": {"r": 255, "g": 236, "b": 205, "a": 255}})
    props.append(["mi5_luz_motorista", "POINTLIGHT"] + PROP_REFS + [Z3, Z3, Z3, 0, 0, 0, 1, {"baseTranslationGlobal": {"x": 0.85, "y": -5.15, "z": 2.7}}])
    props.append(["mi5_ventilador_ang", fan['mesh']] + PROP_REFS + [Z3, {"x": 0, "y": 1, "z": 0}, Z3, -1, 361, 0, 1,
                  {"baseTranslationGlobal": gt(fan['baseTranslationGlobal']), "baseRotationGlobal": fan['baseRotationGlobal']}])
    cab = [TRIG_HEADER]
    cab_links = [["triggerId:triggers2", "triggerInput", "inputAction"]]

    def add(frame, tid, pos, size, label, action, color=(0.2, 0.8, 1, 0.35)):
        cab.append(trigger(frame, tid, pos, size, label, color)); cab_links.append([tid, "action0", action])
    small = (0.017, 0.012, 0.012)
    add(f_painel, "mi5_bt_salao1", bt['bt_LuzSalao1'], small, "Luz do salao (frente)", "mi5_luz_salao1")
    add(f_painel, "mi5_bt_salao2", bt['bt_LuzSalao2'], small, "Luz do salao (meio)", "mi5_luz_salao2")
    add(f_painel, "mi5_bt_salao3", bt['bt_LuzSalao3'], small, "Luz do salao (fundo)", "mi5_luz_salao3")
    add(f_painel, "mi5_bt_luzmot", bt['bt_LuzMot'], small, "Luz do motorista", "mi5_luz_motorista")
    add(f_painel, "mi5_bt_ventmot", bt['bt_VentiladorMot'], small, "Ventilador do motorista", "mi5_ventilador")
    add(f_painel, "mi5_bt_alerta", bt['Bt_Alerta'], 0.02, "Pisca-alerta", "common:toggle_hazard_signal", (1, 0.2, 0.1, 0.35))
    add(f_painel, "mi5_bt_suspup", bt['Bt_Susp_UP'], (0.03, 0.02, 0.012), "Elevar suspensao", "max_rideHeight")
    add(f_painel, "mi5_bt_suspdw", bt['Bt_Susp_DW'], (0.03, 0.02, 0.012), "Ajoelhar", "toggle_kneel")
    add(f_painel, "mi5_bt_porta1", bt['bt_Porta_P2D.001'], 0.016, "Portas (lado direito)", "toggle_doors")
    add(f_painel, "mi5_bt_porta2", bt['bt_Porta_P2D.003'], 0.016, "Portas (lado direito)", "toggle_doors")
    # the OMSI door-side selector, left of the driver: the left (BRT) doors have their own control since 2026-10-17
    add(f_painel, "mi5_bt_porta_esq", bt['Bt_Porta_Troca'], 0.016, "Portas esquerdas (BRT)", "toggle_doors_left")
    # the old stop-request reset rocker, free since 2026-10-17; the modes live in the rear differential (stock Alt+D action)
    add(f_painel, "mi5_bt_trava_dif", bt['bt_PSolicReset'], small, "Trava do diferencial", "common:toggleDiffMode", (1, 0.75, 0.1, 0.35))
    add(f_coluna, "mi5_ventilador", bt['Ventilador'], 0.07, "Ventilador do motorista", "mi5_ventilador")
    glow = {}
    for i in (1, 2, 3):
        glow['mi5_luz_salao%d' % i] = {"simpleFunction": "mi5_salao%d" % i, "off": "mi5_luz_salao%d" % i, "on": "mi5_luz_salao%d_on" % i}
    for mat, fn in (('mi5_luz_porta', 'mi5_luz_porta'), ('mi5_luz_motorista', 'mi5_luz_motorista'),
                    ('mi5_led_alerta', 'hazard'),
                    ('mi5_led_letreiro', 'mi5_letreiro'), ('mi5_led_desemb', 'mi5_led_desemb'),
                    ('mi5_led_exaustores', 'mi5_ac'), ('mi5_led_cadeirante', 'kneel')):
        glow[mat] = {"simpleFunction": fn, "off": mat, "on": mat + "_on"}
    parts["mi5_o500u_cabine_sptrans"] = {
        "information": {"authors": "conversao local Millenium V; ideias do Capsule (CYCJoseph)",
                        "name": "Comandos e iluminacao da cabine (padrao SPTrans)", "value": 2500},
        "slotType": "mi5_o500u_cabine",
        "variables": [["name", "type", "unit", "category", "default", "min", "max", "title", "description"],
                      ["$mi5_limitador", "range", "km/h", "Cabine", 0, 0, 90, "Limitador de velocidade",
                       "Corta o acelerador acima desta velocidade (0 = desligado)", {"stepDis": 5}]],
        "controller": [["fileName"], ["mi5_cabine", {
            "limitadorKmh": "$mi5_limitador",
            "portaNodes": ["sp3rr", "sm15rr"], "portaNodesL": ["sp7ll", "sp9ll"], "bipPorta": "file:>vehicles>mi5_o500u>sounds>mi5_porta_bip.ogg",
            "ventiladorNode": "sp1ll", "somVentilador": "vehicles/mi5_o500u/sounds/mi5_ventilador.ogg",
            "cliqueNode": "gp1r",
            "monitorMaterial": "@mi5_monitor", "monitorHtml": "local://local/vehicles/mi5_o500u/display/monitor.html",
            "multiplexMaterial": "@mi5_multiplex", "multiplexHtml": "local://local/vehicles/mi5_o500u/display/multiplex.html"}]],
        "flexbodies": [["mesh", "[group]:", "nonFlexMaterials"], ["mi5_monitor_tela", FB_GROUPS, []],
                       ["mi5_multiplex_tela", FB_GROUPS, []]],
        "props": props,
        "glowMap": glow,
        "triggers2": cab, "triggerEventLinks2": cab_links, "actionsEnabled": actions_enabled([]),
    }

    body = "// Gerado por tools/gen_recursos.py a partir de build/recursos_cabine.json. Nao edite: rode o script.\r\n"
    text = body + json.dumps(parts, indent=2, ensure_ascii=True).replace('\n', '\r\n') + '\r\n'
    for out in OUTS:
        (out / 'mi5_o500u_recursos.jbeam').write_bytes(text.encode('utf-8'))
    return parts


def interacao():
    """Escreve mi5_o500u.interaction.json com todas as acoes do onibus (2026-10-24).

    core_vehicleTriggers.executeLink procura o comando de um botao clicavel em vdata.inputActions, que
    jbeam/interaction.lua so preenche com *.interaction.json. core_input_actions junta esse arquivo com os
    input_actions*.json e acusa "Detected duplication of action" se a mesma acao estiver nos dois, entao o
    input_actions.json sai do veiculo e a fonte das acoes passa a ser tools/acoes_veiculo.json.
    """
    fonte = json.loads((Path(__file__).resolve().parent / 'acoes_veiculo.json').read_text(encoding='utf8'))
    nomes = ACOES_ANTIGAS + ACOES_NOVAS
    faltam = [a for a in nomes if a not in fonte]
    sobram = [a for a in fonte if a not in nomes]
    assert not faltam and not sobram, f'acoes_veiculo.json x ACOES_*: faltam {faltam}, sobram {sobram}'
    campos = ["order", "icon", "onDown", "onUp", "onChange", "title", "desc", "isBasic"]
    acoes = {a: {k: fonte[a][k] for k in campos if k in fonte[a]} for a in nomes}
    head = "// Gerado por tools/gen_recursos.py (interacao) a partir de tools/acoes_veiculo.json. Nao edite: rode o script.\r\n"
    text = head + json.dumps({"fileversion": 2, "actions": acoes}, indent=2, ensure_ascii=True).replace('\n', '\r\n') + '\r\n'
    for out in OUTS:
        (out / 'mi5_o500u.interaction.json').write_bytes(text.encode('utf-8'))
        velho = out / 'input_actions.json'
        if velho.exists():
            velho.unlink()
    return acoes


def main():
    args = sys.argv[1:]
    capsule = args[args.index('--capsule') + 1] if '--capsule' in args else None
    sons(capsule)
    materiais()
    jbeam()
    interacao()
    print('OK: mi5_o500u_recursos.jbeam, mi5_o500u.interaction.json, recursos.materials.json, sounds/mi5_*.ogg')


if __name__ == '__main__':
    main()
