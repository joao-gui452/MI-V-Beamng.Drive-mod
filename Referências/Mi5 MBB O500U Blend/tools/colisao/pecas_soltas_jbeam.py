"""Liga as pecas separadas por pecas_soltas_dae.py aos nos das pecas fisicas (2026-11-08).

  python pecas_soltas_jbeam.py [--veh <pasta do veiculo>]     (padrao: vehicles/mi5_o500u e o espelho em mod/)

mi5_o500u.jbeam (rigido):
  * mi5_o500u_body/flexbodies: retrovisores e espelhos -> mirror_L/R; para-choques e farois -> bumper_F/R;
    vidros com deformGroup da janela (vidro vira mi5_vidro_quebrado, adesivo some). Ficam no body do rigido
    (o articulado tem o proprio body e reaproveita as pecas mirror/bumper do rigido; la o 3D e outro).
  * portas (sidedoor_F/R/L): quebrar a dobradica de uma folha agora quebra o quadro da porta inteiro
    (breakGroup [pdXy_hinge, pdX_frame]). Os props das folhas se apoiam nos nos da coluna e da soleira; antes,
    so a borda da folha (f0..f2) caia e o 3D ficava parado no onibus.
Idempotente: entradas ja presentes nao se repetem. Edita o texto so nesses pontos (o arquivo nao faz mais o
round-trip byte a byte com json.dumps: ha secoes formatadas a mao).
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
PECAS = [("mi5_retrovisor_L", ["mi5_o500u_mirror_L"]), ("mi5_retrovisor_R", ["mi5_o500u_mirror_R"]),
         ("mi5_parachoque_F", ["mi5_o500u_bumper_F"]), ("mi5_farol_L", ["mi5_o500u_bumper_F"]),
         ("mi5_farol_R", ["mi5_o500u_bumper_F"]), ("mi5_parachoque_R", ["mi5_o500u_bumper_R"])]
ESPELHOS = {"mi5_reflexion0": ["mi5_o500u_mirror_L"], "mi5_reflexion1": ["mi5_o500u_mirror_R"]}
QUEBRADO = {"mi5_mat_003": "mi5_vidro_quebrado", "mi5_mat_004": "invis"}
SOM = {"windshield": ("event:>Destruction>Vehicle>Glass>impact_glass_windscreen_01", 0.7)}
SOM_PADRAO = ("event:>Destruction>Vehicle>Glass>glassbreaksound1", 0.5)
PORTAS = {"mi5_o500u_sidedoor_F": ["pd1"], "mi5_o500u_sidedoor_R": ["pd2"], "mi5_o500u_sidedoor_L": ["pe1", "pe2"]}


def rows(vidros, names):
    add = [[n, g, []] for n, g in PECAS if n not in names]
    for n, v in sorted(vidros.items()):
        if n in names: continue
        dmg = QUEBRADO.get(v["material"])
        if dmg is None:            # trincos e restos de outros materiais so acompanham a carroceria
            add.append([n, BODY, []]); continue
        snd, vol = next((s for k, s in SOM.items() if k in v["deformGroup"]), SOM_PADRAO)
        add += [{"deformGroup": v["deformGroup"], "deformMaterialBase": v["material"], "deformMaterialDamaged": dmg},
                [n, BODY, [], {"deformSound": snd, "deformVolume": vol}]]
    if add:
        add.append({"deformGroup": "", "deformMaterialBase": "", "deformMaterialDamaged": ""})
    return add


def dumps_rows(add, indent):
    out = []
    for r in add:
        t = json.dumps(r, ensure_ascii=False, indent=2)
        out.append(NL.join(indent + l for l in t.split(NL)) + ",")
    return NL.join(out)


def patch_text(t, vidros):
    """Edicao pontual (o resto do arquivo nao e reformatado: outras sessoes editam outras partes)."""
    d = jbeam_utils.loads(t.split(NL, 1)[1])
    names = {r[0] for r in d["mi5_o500u_body"]["flexbodies"] if isinstance(r, list)}
    p0 = t.index(NL + '  "mi5_o500u_body": {')
    f0 = t.index('"flexbodies": [', p0)
    f1 = t.index(NL + '    ]', f0)                 # fim da secao flexbodies do body
    sec = t[f0:f1]
    for mesh, grp in ESPELHOS.items():
        k = sec.index('"%s",' % mesh)
        a = sec.index("[", k + len(mesh) + 3); b = sec.index("]", a) + 1
        sec = sec[:a] + json.dumps(grp) + sec[b:]
    add = rows(vidros, names)
    if add:
        g = sec.index('"mi5_glass",'); e = sec.index(NL + "      ],", g) + len(NL + "      ],")
        sec = sec[:e] + NL + dumps_rows(add, "      ") + sec[e:]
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
        t, nf, nb = patch_text(raw.replace(CRLF, NL), info["vidros"])
        jbeam_utils.loads(t.split(NL, 1)[1])          # continua valido
        if crlf: t = t.replace(NL, CRLF)
        tmp = fn.with_suffix(".tmp"); tmp.write_bytes(t.encode("utf-8")); os.replace(tmp, fn)
        print(fn, "flexbody rows +%d, hinge breakGroups %d" % (nf, nb))


if __name__ == "__main__":
    main()
