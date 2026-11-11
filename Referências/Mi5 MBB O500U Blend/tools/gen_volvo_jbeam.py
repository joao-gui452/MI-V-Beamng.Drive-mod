"""Gera vehicles/mi5_o500u/mi5_o500u_volvo.jbeam (Volvo B250RLE: motor D8C 250 + som proprio).

As pecas Volvo sao copias das pecas OM 926 LA do mi5_o500u.jbeam (que e editado a mao;
este script so le esse arquivo). Assim os nos/vigas do bloco do motor e a fisica do turbo
continuam iguais aos do OM 926, e so mudam a curva de torque, os nomes e os sons.
Rode de novo se o motor ou o turbo do mi5_o500u.jbeam forem editados.

Curva de torque: o torque que o jogo mostra (e entrega no volante) e
  curva_base(rpm) * coef_turbo(rpm) - friction - dynamicFriction * rad/s
(combustionEngine.lua getTorqueData). coef_turbo e o multiplicador de regime do turbo
(turbocharger.getTorqueCoefs); TURBO_COEFS foi medido no 0.39.4 com a fisica do turbo
OM 926, que o turbo Volvo copia. Os alvos sao os do D8C250 (ficha Volvo B8R Euro 5 /
B250R): 950 Nm de 1.000 a 1.800 rpm e 184 kW (250 cv); a potencia maxima fica de 1.900 a
2.200 rpm. Mesmo metodo da calibracao do OM 926 (1.100 Nm liquidos a 1.400 rpm).

Som (escolhido por medicao no jogo, 25/10/2026): motor = I6D_3_engine (estouro de diesel
presente, mas ~10 dB abaixo do I6D_bus_engine original), escape = i6dt_12800cc_stock_2014_01_mn_exh
(diesel moderno). Ajustes no Tuning: volume do motor (dB), estouro (ganho de agudos do
motor), volume do turbo e do assobio de marcha lenta. Os assobios sao do controlador
lua/controller/mi5_turbo_d8c.lua (loop de tools/gen_b250rle_turbo.py).

Uso: python gen_volvo_jbeam.py   (grava em vehicles/ e em mod/vehicles/)
"""
import copy
import json
import math
import os

from gen_b250rle_turbo import GAME_FILE as TURBO_SOUND

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))  # .../mi_v2
OUTS = [
    os.path.join(ROOT, "vehicles", "mi5_o500u"),
    os.path.join(HERE, "..", "mod", "vehicles", "mi5_o500u"),
]
SRC = os.path.join(OUTS[0], "mi5_o500u.jbeam")

# getTorqueCoefs() do turbo OM 926 no jogo (0.39.4, 12/10/2026), a cada 50 rpm ate maxRPM
TURBO_COEFS = [(r, c) for r, c in zip(range(50, 2401, 50), [
    1.0000, 1.0043, 1.0228, 1.0525, 1.0907, 1.1350, 1.1823, 1.2313, 1.2804, 1.3269,
    1.3722, 1.4186, 1.4712, 1.5347, 1.6097, 1.6939, 1.7798, 1.8635, 1.9430, 2.0058,
    2.0115, 2.0155, 2.0180, 2.0188, 2.0173, 2.0137, 2.0094, 2.0060, 2.0024, 1.9996,
    1.9967, 1.9931, 1.9906, 1.9879, 1.9845, 1.9802, 1.9765, 1.9730, 1.9667, 1.9547,
    1.9336, 1.9058, 1.8766, 1.8516, 1.8344, 1.8216, 1.8077, 1.7872])]

# Alvos do D8C250 no volante (Nm). None = curva liquida do OM 926 x LOW_RPM_SCALE
# (abaixo de 1.000 rpm o turbo ainda nao enche, entao so se mantem a forma da curva).
LOW_RPM_SCALE = 0.88
VOLVO_TARGET = [
    (0, 0.0), (200, None), (400, None), (650, None), (800, None),
    (1000, 950.0), (1100, 950.0), (1400, 950.0), (1800, 950.0), (1900, 925.0),
    (2000, 878.6), (2100, 836.7), (2200, 798.7), (2400, 560.0), (2600, 240.0),
]

ENGINE_PART = "mi5_o500u_engine_volvo_d8c"
TURBO_PART = "mi5_o500u_turbo_volvo_d8c"
ENGINE_SAMPLE = "I6D_3_engine"
EXHAUST_SAMPLE = "i6dt_12800cc_stock_2014_01_mn_exh"
ENGINE_GAIN_DB = -5  # padrao do Tuning "Volume do motor": ~2 dB abaixo do OM 926 de fabrica (medido)
KNOCK_DB = 3  # padrao do Tuning "Estouro do diesel": ganho acima de 2,5 kHz no motor
IDLE_WHINE_VOLUME = 0.013  # assobio da marcha lenta a 100 %
TURBO_VOLUME = 0.25  # assobio do turbo cheio a 100 %
# Padroes dos ajustes: o usuario afinou de ouvido no jogo em 25/10 (marcha lenta 180 %, turbo 40 %)
IDLE_WHINE_PERCENT = 180
TURBO_PERCENT = 40
# Dentro da cabine o turbo cai a 0,22 (-13 dB) do volume de antes; por fora fica a 0,4. Na vida
# real a cabine abafa o turbo, que fica quase imperceptivel (pedido do usuario em 25/10).
TURBO_CABIN_VOLUME = 0.22

# Painel do Caio. (eletrica, malha, graus por unidade, min, max); negativo = horario. Vel. e rpm:
# curvas cockpit_tacholinie e rpm_tacholinie do mod de OMSI (Script/cockpit_constfile.txt), com o
# inicio da escala ajustado na foto do jogo (57 km/h, 1700 rpm). Temp., turbo e ar: as mesmas curvas x 0,5 (model.cfg);
# turbo ate o wastegate. Combustivel: de E a F, medido no arco da textura.
CAIO_PROPS = os.path.join(HERE, "..", "build", "volvo_caio_props.json")
CAIO_INSTRUMENTS = [
    ("wheelspeed", "mi5v_pont_vel", -6.588, 2.69, 36.111),
    ("rpm", "mi5v_pont_rpm", -0.0665, 240, 3000),
    ("turboBoost", "mi5v_pont_turbo", -2.35, 0, 22),
    ("watertemp", "mi5v_pont_temp", -0.636, 70, 110),
    ("fuel", "mi5v_pont_comb", -77.6, 0, 1),
    ("airpressure", "mi5v_pont_ar", -0.111, 550, 1000),
    ("steering", "mi5v_volante", 1, -1000, 1000),
]
CAIO_LIGHTS = {"mi5v_ponteiro": "lowhighbeam", "mi5v_ind_fundo": "lowhighbeam", "mi5v_ind_aviso": "checkengine",
               "mi5v_ind_bateria": "battery", "mi5v_ind_alto": "highbeam", "mi5v_ind_freio": "parkingbrake",
               "mi5v_ind_pare": "brakelights", "mi5v_ind_setad": "signal_R", "mi5v_ind_setae": "signal_L",
               "mi5v_ind_porta1": "dooropen", "mi5v_ind_porta2": "dooropen"}
CAIO_GLOW = {m: {"simpleFunction": f, "off": m, "on": m + "_on"} for m, f in CAIO_LIGHTS.items()}
# As luzes do mostrador antigo ficam invisiveis acesas ou apagadas, como o resto dele
CAIO_GLOW.update({m: {"simpleFunction": f, "off": "mi5_invisivel", "on": "mi5_invisivel"} for m, f in (
    ("mi5_painel_instr", "lowhighbeam"), ("mi5_mat_052", "highbeam"), ("mi5_mat_053", "parkingbrake"),
    ("mi5_mat_055", "signal_R"), ("mi5_mat_056", "signal_L"))})
CAIO_WHEELS = [
    ("mi5_o500u_wheel_F_steel", "Rodas Alcoa Volvo (dianteiras)",
     {"mi5_wheel_FL": "mi5v_roda_FL", "mi5_wheel_FR": "mi5v_roda_FR"}),
    ("mi5_o500u_wheel_R_steel", "Rodas Alcoa Volvo (traseiras)",
     {"mi5_wheel_RL": "mi5v_roda_RL", "mi5_wheel_RR": "mi5v_roda_RR"}),
]


def load_jbeam(path):
    with open(path, encoding="utf-8-sig") as f:
        text = "".join(l for l in f if not l.lstrip().startswith("//"))
    return json.loads(text)


def table_rows(table):
    return [r for r in table[1:] if isinstance(r, list)]


def interp(points, x):
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return points[-1][1] if x > points[-1][0] else points[0][1]


def caio_props():
    """Volante e ponteiros do Caio, nos mesmos nos e convencoes de mi5_volante/mi5_pn_*."""
    with open(CAIO_PROPS, encoding="utf-8") as f:
        where = json.load(f)
    rows = [["func", "mesh", "idRef:", "idX:", "idY:", "baseRotation", "rotation", "translation",
             "min", "max", "offset", "multiplier"]]
    for func, mesh, per_unit, low, high in CAIO_INSTRUMENTS:
        p = where[mesh]
        rows.append([func, mesh, "fm3r", "fm3l", "fm5r", {"x": 0, "y": 0, "z": 0}, {"x": 0, "y": 0, "z": per_unit},
                     {"x": 0, "y": 0, "z": 0}, low, high, -low if func != "steering" else 0, 1, {
                         "baseTranslationGlobal": dict(zip("xyz", p["pos"])),
                         "baseRotationGlobal": {"x": round(p["tilt"], 3), "y": 0, "z": 0}}])
    return rows


def caio_wheels(src):
    """Copias das rodas de aco (mesma fisica) com as malhas Alcoa."""
    parts = {}
    for part, title, meshes in CAIO_WHEELS:
        new = copy.deepcopy(src[part])
        new["information"]["name"] = title
        new["information"]["authors"] += "; rodas do Caio Millennium V Volvo B250RLE (ver CREDITS.txt)"
        for row in table_rows(new["flexbodies"]):
            row[0] = meshes[row[0]]
        parts[part.replace("_steel", "_alcoa")] = new
    return parts


def build(src):
    engine = copy.deepcopy(src["mi5_o500u_engine"])
    engine.pop("controller", None)  # zumbido de aspirador (mi5_aspirador) e so do OM 926
    turbo = copy.deepcopy(src["mi5_o500u_turbo_om926"])

    me = engine["mainEngine"]
    base = [(r[0], r[1]) for r in table_rows(me["torque"])]

    def friction(rpm):
        return me["friction"] + me["dynamicFriction"] * rpm * math.pi / 30

    torque = [["rpm", "torque"]]
    for rpm, target in VOLVO_TARGET:
        coef = interp(TURBO_COEFS, rpm)
        if target is None:
            target = (interp(base, rpm) * coef - friction(rpm)) * LOW_RPM_SCALE
        gross = target + friction(rpm) if rpm > 0 else 0.0
        torque.append([rpm, round(gross / coef, 1)])

    engine["information"] = {
        "authors": "BeamNG (estrutura base); conversao local Millenium V; config Volvo",
        "name": "Volvo D8C 7.7L - 250 cv (B250RLE)",
        "value": 17500,
    }
    for slot in table_rows(engine["slots2"]):
        if slot[0] == "mi5_o500u_turbo":
            slot[3] = TURBO_PART
    me["torque"] = torque
    me["uiName"] = "Volvo D8C"
    # Sons do jogo (diesel com estouro moderado + escape de diesel moderno), EQ neutro fora o
    # ganho de agudos do motor, que controla o estouro
    neutral = {"lowShelfGain": 0, "highShelfGain": 0, "eqLowGain": 0, "eqHighGain": 0,
               "eqFundamentalGain": 0}
    engine["soundConfig"].update(neutral, sampleName=ENGINE_SAMPLE, mainGain="$somMotorVolvo",
                                 highShelfFreq=2500, highShelfGain="$somEstouro")
    engine["soundConfigExhaust"].update(neutral, sampleName=EXHAUST_SAMPLE, mainGain="$somMotorVolvo")
    engine["variables"] = [
        ["name", "type", "unit", "category", "default", "min", "max", "title", "description"],
        ["$somMotorVolvo", "range", "dB", "Engine", ENGINE_GAIN_DB, -15, 0, "Volume do motor (Volvo D8C)",
         "Volume do som do motor e do escape do B250RLE.", {"stepDis": 1}],
        ["$somEstouro", "range", "dB", "Engine", KNOCK_DB, -12, 9, "Estouro do diesel (Volvo D8C)",
         "Ganho dos agudos do motor, onde fica o estouro da combustao. Mais = estouro mais aparente.",
         {"stepDis": 1}],
    ]

    turbo["information"] = {
        "authors": "BeamNG (estrutura base); conversao local Millenium V; config Volvo",
        "name": "Turbo + intercooler Volvo D8C",
        "value": 4200,
    }
    # O assobio do turbo do jogo sai; o mi5_turbo_d8c toca dois assobios com o mesmo loop: um
    # que segue a rotacao do motor e so aparece em marcha lenta, e o do turbo, que segue a
    # rotacao da turbina (pedido do usuario em 25/10: o que seguia o motor ficava ruim acelerando)
    turbo["turbocharger"].update({
        "hissLoopEvent": "event:>Vehicle>Forced_Induction>turbo_bus_01>turbo_hiss",
        "whineLoopEvent": "event:>Vehicle>Forced_Induction>turbo_bus_01>turbo_spin",
        "hissVolumePerPSI": 0.0,
        "whineVolumePer10kRPM": 0.0,
        "whinePitchPer10kRPM": 0.074,
    })
    turbo["controller"] = [
        ["fileName"],
        ["mi5_turbo_d8c", {
            "soundFile": TURBO_SOUND,
            "soundNode": "en4l",
            "outsideVolume": 0.4,
            "idleWhineVolume": IDLE_WHINE_VOLUME,
            "idleWhinePercent": "$somCambio",
            "idleWhinePitch": 0.7,
            "idleWhineFadeStart": 100,
            "idleWhineFadeRange": 300,
            "turboVolume": TURBO_VOLUME,
            "turboPercent": "$somTurbo",
            "turboPitch": 1.0,
            "turboCabinVolume": TURBO_CABIN_VOLUME,
            "fullSpoolRatio": 0.25,
        }],
    ]
    turbo["variables"] = [
        ["name", "type", "unit", "category", "default", "min", "max", "title", "description"],
        ["$somTurbo", "range", "%", "Engine", TURBO_PERCENT, 0, 300, "Assobio do turbo (Volvo D8C)",
         "Volume do assobio do turbo, que segue a rotacao da turbina.", {"stepDis": 5}],
        ["$somCambio", "range", "%", "Engine", IDLE_WHINE_PERCENT, 0, 300, "Assobio em marcha lenta (Volvo D8C)",
         "Volume do assobio que aparece so em marcha lenta (lembra o cambio).", {"stepDis": 5}],
    ]

    # Emblemas: troca os materiais com logotipos Mercedes pelos <material>.skin_marca.volvo
    # de volvo.materials.json (volante, escrita/selo traseiros, plaqueta do chassi)
    engine["slots2"].append(["skin_marca", ["skin_marca"], [], "mi5_o500u_marca_volvo",
                             "Emblemas, volante e painel"])
    # Letreiros: a skin esconde mi5_mat_066 ("MILLENIUM V" / "O 500 U") e esta peca mostra
    # as malhas de mi5_volvo_letreiro.dae (tools/gen_volvo_letreiro.py), presas aos mesmos
    # grupos de nos dos letreiros originais da carroceria
    body_flex = {r[0]: r for r in table_rows(src["mi5_o500u_body"]["flexbodies"])}
    flex = [["mesh", "[group]:", "nonFlexMaterials"]]
    for side in ("front", "rear"):
        row = copy.deepcopy(body_flex["mi5_sign_" + side])
        row[0] = "mi5_sign_%s_volvo" % side
        flex.append(row)
    # Painel e volante do Caio Millennium V Volvo B250RLE (tools/gen_volvo_caio.py): a skin esconde
    # os antigos e esta peca mostra os novos, nos mesmos grupos de nos da carroceria
    for mesh in ("mi5v_painel",):
        row = copy.deepcopy(body_flex["mi5_body"])
        row[0] = mesh
        flex.append(row)
    marca = {
        "information": {
            "authors": "conversao local Millenium V; config Volvo; painel, volante e rodas do "
                       "Caio Millennium V Volvo B250RLE (ver CREDITS.txt)",
            "name": "Emblemas Volvo, volante e painel de instrumentos",
            "value": 300,
        },
        "slotType": "skin_marca",
        "skinName": "volvo",
        "flexbodies": flex,
        "props": caio_props(),
        "glowMap": CAIO_GLOW,
    }

    report = [(rpm, nm, nm * interp(TURBO_COEFS, rpm) - (friction(rpm) if rpm > 0 else 0))
              for rpm, nm in torque[1:]]
    parts = {ENGINE_PART: engine, TURBO_PART: turbo, "mi5_o500u_marca_volvo": marca}
    parts.update(caio_wheels(src))
    return parts, report


def main():
    parts, report = build(load_jbeam(SRC))
    print("  rpm   base  volante(Nm)  kW")
    for rpm, b, t in report:
        print("%5d %6.1f %8.0f %8.1f" % (rpm, b, t, t * rpm * math.pi / 30000))
    text = ("// Gerado por Mi5 MBB O500U Blend/tools/gen_volvo_jbeam.py a partir do mi5_o500u.jbeam.\n"
            + json.dumps(parts, indent=2, ensure_ascii=False) + "\n")
    data = text.replace("\n", "\r\n").encode("utf-8")
    for out in OUTS:
        path = os.path.normpath(os.path.join(out, "mi5_o500u_volvo.jbeam"))
        with open(path, "wb") as f:
            f.write(data)
        print("gravado:", path, len(data), "bytes")


if __name__ == "__main__":
    main()
