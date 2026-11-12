"""Liga as pecas separadas por pecas_soltas_dae.py aos nos das pecas fisicas (2026-11-08; 2026-11-10 tampas e luzes).

  python pecas_soltas_jbeam.py [--veh <pasta do veiculo>]     (padrao: vehicles/mi5_o500u e o espelho em mod/)

mi5_o500u.jbeam (rigido):
  * mi5_o500u_body/flexbodies: retrovisores e espelhos -> mirror_L/R; para-choques e farois -> bumper_F/R;
    painel da estrela -> accessdoor_F (frontpanel_door); tampa do motor -> enginedoor; tampas laterais ->
    accessdoor_RL/RR/FL; farois e lanternas: um mesh por material, a lente vira mi5_lente_quebrada no
    deformGroup do vidro do farol/lanterna (o mesmo que ja apaga a luz: headlightglass_*/taillight_glass_*);
    vidros com deformGroup da janela (vidro vira mi5_vidro_quebrado, adesivo some). Ficam no body do rigido
    (o articulado tem o proprio body e reaproveita as pecas mirror/bumper do rigido; la o 3D e outro).
  * portas (sidedoor_F/R/L): quebrar a dobradica de uma folha agora quebra o quadro da porta inteiro
    (breakGroup [pdXy_hinge, pdX_frame]). Os props das folhas se apoiam nos nos da coluna e da soleira; antes,
    so a borda da folha (f0..f2) caia e o 3D ficava parado no onibus.
Idempotente: as linhas geradas (mi5_retrovisor_*, mi5_parachoque_*, mi5_farol_*, mi5_lanterna_*, mi5_tampa_*,
mi5_capo_*, mi5_vidro_* e os dicts de deformGroup) sao refeitas a cada execucao a partir de build/pecas_soltas.json;
as outras linhas das flexbodies do body ficam como estao. Edita o texto so na secao flexbodies do body e nas portas
(o arquivo nao faz mais o round-trip byte a byte com json.dumps: ha secoes formatadas a mao).
"""
import json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
MODROOT = next(p for p in ROOT.parents if (p / 'vehicles' / 'mi5_o500u').is_dir())
sys.path.insert(0, str(HERE.parent))
import jbeam_utils

NL = chr(10)
CRLF = chr(13) + chr(10)
BODY = ["mi5_o500u_frame", "mi5_o500u_frame_upper", "mi5_o500u_side_L", "mi5_o500u_side_R",
        "mi5_o500u_frontpanel", "mi5_o500u_roof", "mi5_o500u_interior"]
PECAS = {"mi5_retrovisor_L": ["mi5_o500u_mirror_L"], "mi5_retrovisor_R": ["mi5_o500u_mirror_R"],
         "mi5_parachoque_F": ["mi5_o500u_bumper_F"], "mi5_parachoque_R": ["mi5_o500u_bumper_R"],
         "mi5_capo_F": ["mi5_o500u_frontpanel_door"], "mi5_tampa_motor": ["mi5_o500u_enginedoor"],
         "mi5_tampa_RL": ["mi5_o500u_accessdoor_RL"], "mi5_tampa_RR": ["mi5_o500u_accessdoor_RR"],
         "mi5_tampa_FL": ["mi5_o500u_accessdoor_FL"]}
# Luzes: (grupos, deformGroup). Os farois ficam no para-choque dianteiro; as lanternas, na carroceria.
LUZES = {"mi5_farol_L": (["mi5_o500u_bumper_F"], "headlightglass_L_break"),
         "mi5_farol_R": (["mi5_o500u_bumper_F"], "headlightglass_R_break"),
         "mi5_lanterna_L": (BODY, "taillight_glass_L_break"),
         "mi5_lanterna_R": (BODY, "taillight_glass_R_break")}
LENTE = "mi5_lente_quebrada"
LENTES = {"mi5_mat_014", "mi5_mat_016", "mi5_mat_026", "mi5_mat_028", "mi5_mat_029", "mi5_mat_037", "mi5_mat_038",
          "mi5_mat_057"}                       # materiais da textura Lanternas
GERADAS = ("mi5_retrovisor_", "mi5_parachoque_", "mi5_farol_", "mi5_lanterna_", "mi5_tampa_", "mi5_capo_",
           "mi5_vidro_")
ESPELHOS = {"mi5_reflexion0": ["mi5_o500u_mirror_L"], "mi5_reflexion1": ["mi5_o500u_mirror_R"]}
QUEBRADO = {"mi5_mat_003": "mi5_vidro_quebrado", "mi5_mat_004": "invis"}
SOM = {"windshield": ("event:>Destruction>Vehicle>Glass>impact_glass_windscreen_01", 0.7)}
SOM_PADRAO = ("event:>Destruction>Vehicle>Glass>glassbreaksound1", 0.5)
SOM_LUZ = ("event:>Destruction>Vehicle>Glass>glassbreaksound1", 0.35)
PORTAS = {"mi5_o500u_sidedoor_F": ["pd1"], "mi5_o500u_sidedoor_R": ["pd2"], "mi5_o500u_sidedoor_L": ["pe1", "pe2"]}


def rows(info):
    """Linhas geradas, na ordem: pecas, luzes, vidros, e o dict que zera o deformGroup."""
    add = []
    for n in sorted(info["pecas"]):
        if n in PECAS:
            add += [{"deformGroup": "", "deformMaterialBase": "", "deformMaterialDamaged": ""}, [n, PECAS[n], []]]; continue
        base = next((b for b in LUZES if n.startswith(b + "_m")), None)
        assert base, ("peca sem grupo", n)
        grp, dg = LUZES[base]
        m = "mi5_mat_" + n[len(base) + 2:]
        if m in LENTES:
            add += [{"deformGroup": dg, "deformMaterialBase": m, "deformMaterialDamaged": LENTE},
                    [n, grp, [], {"deformSound": SOM_LUZ[0], "deformVolume": SOM_LUZ[1]}]]
        else:
            add += [{"deformGroup": "", "deformMaterialBase": "", "deformMaterialDamaged": ""}, [n, grp, []]]
    for n, v in sorted(info["vidros"].items()):
        dmg = QUEBRADO.get(v["material"])
        if dmg is None:            # trincos e restos de outros materiais so acompanham a carroceria
            add += [{"deformGroup": "", "deformMaterialBase": "", "deformMaterialDamaged": ""}, [n, BODY, []]]; continue
        snd, vol = next((s for k, s in SOM.items() if k in v["deformGroup"]), SOM_PADRAO)
        add += [{"deformGroup": v["deformGroup"], "deformMaterialBase": v["material"], "deformMaterialDamaged": dmg},
                [n, BODY, [], {"deformSound": snd, "deformVolume": vol}]]
    add.append({"deformGroup": "", "deformMaterialBase": "", "deformMaterialDamaged": ""})
    # tira os dicts que nao mudam nada (reset sem deformGroup ativo, dict seguido de outro dict)
    out, ativo = [], ""
    for r in add:
        if isinstance(r, dict):
            if out and isinstance(out[-1], dict):
                out.pop()
                ativo = next((x["deformGroup"] for x in reversed(out) if isinstance(x, dict)), "")
            if r["deformGroup"] == "" and ativo == "": continue
            ativo = r["deformGroup"]
        out.append(r)
    return out


def dumps_rows(add, indent):
    out = []
    for r in add:
        t = json.dumps(r, ensure_ascii=False, indent=2)
        out.append(NL.join(indent + l for l in t.split(NL)) + ",")
    return NL.join(out)


def patch_text(t, info):
    """Edicao pontual (o resto do arquivo nao e reformatado: outras sessoes editam outras partes)."""
    d = jbeam_utils.loads(t.split(NL, 1)[1])
    fb = d["mi5_o500u_body"]["flexbodies"]
    keep = [r for r in fb if isinstance(r, list) and not r[0].startswith(GERADAS)]
    for r in keep:
        if r[0] in ESPELHOS: r[1] = ESPELHOS[r[0]]
    g = next(k for k, r in enumerate(keep) if r[0] == "mi5_glass") + 1
    add = rows(info)
    new = keep[:g] + add + keep[g:]
    p0 = t.index(NL + '  "mi5_o500u_body": {')
    f0 = t.index('"flexbodies": [', p0)
    f1 = t.index(NL + '    ]', f0) + len(NL + '    ]')                 # fim da secao flexbodies do body
    sec = '"flexbodies": [' + NL + dumps_rows(new, "      ")[:-1] + NL + '    ]'
    t = t[:f0] + sec + t[f1:]
    nb = 0
    # Vigas internas do conjunto da porta (coluna, soleira, travessa) estavam no breakGroup do quadro: ao soltar
    # o quadro, a porta se desmanchava numa pilha de nos no chao e o 3D sumia. Agora so as vigas porta->carroceria
    # quebram com o quadro; o conjunto cai inteiro.
    import re
    for part, doors in PORTAS.items():
        p0 = t.index(NL + '  "%s": {' % part)
        for p in doors:
            h0 = t.index('"breakGroup": "%s_frame"' % p, p0)
            h1 = t.index('"breakGroup": ', h0 + 10)
            blk = t[h0:h1]
            pat = re.compile(r'\[\s*"(%s[^"]*)",\s*"(%s[^"]*)"\s*\]' % (p, p))
            new, n = pat.subn(lambda m: '["%s", "%s", {"breakGroup": ""}]' % (m.group(1), m.group(2)), blk)
            t = t[:h0] + new + t[h1:]; nb += n
    for doors in PORTAS.values():
        for p in doors:
            for leaf in "ab":
                old = '"breakGroup": "%s%s_hinge"' % (p, leaf)
                n = t.count(old)
                assert n <= 1, (old, n)
                if n:
                    t = t.replace(old, '"breakGroup": ["%s%s_hinge", "%s_frame"]' % (p, leaf, p)); nb += 1
    return t, len(add), nb


def main():
    a = sys.argv[1:]
    vehs = [Path(a[a.index("--veh") + 1])] if "--veh" in a else [MODROOT / "vehicles/mi5_o500u",
                                                                   ROOT / "mod/vehicles/mi5_o500u"]
    info = json.loads((ROOT / "build/pecas_soltas.json").read_text(encoding="utf8"))
    for veh in vehs:
        fn = veh / "mi5_o500u.jbeam"
        raw = fn.read_bytes().decode("utf-8")
        crlf = CRLF in raw
        t, nf, nb = patch_text(raw.replace(CRLF, NL), info)
        jbeam_utils.loads(t.split(NL, 1)[1])          # continua valido
        if crlf: t = t.replace(NL, CRLF)
        tmp = fn.with_suffix(".tmp"); tmp.write_bytes(t.encode("utf-8")); os.replace(tmp, fn)
        print(fn, "linhas geradas %d, edicoes nas portas %d" % (nf, nb))


if __name__ == "__main__":
    main()
