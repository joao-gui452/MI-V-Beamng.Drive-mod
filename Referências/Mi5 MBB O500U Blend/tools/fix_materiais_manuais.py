"""Ajustes de material feitos a mao no main.materials.json, que o export_model.py nao gera (2026-11-11).

O export_model.py reescreve vehicles/mi5_o500u/main.materials.json do zero. Estes materiais foram afinados depois,
direto no jogo e no arquivo, e se perderiam no proximo export:
  mi5_mat_003     vidro das janelas: solido grosso, precisa ser single-sided (doubleSided false), cor e
                  rugosidade afinadas (memoria mi5-glass-material)
  mi5_mat_051     tela do painel (@mi5Dashboard) com emissiveMap, para acender a imagem em vez de uma mancha
  mirror_mi5_058  vidro dos retrovisores: rugosidade 0, emissivo, translucido (espelhos 2026-10-12)
Cada registro abaixo substitui inteiro o do export. Um ajuste manual novo no main.materials.json deve entrar aqui,
senao o proximo export o apaga. Roda pelo pos_export.py (passo "materiais"); rodar de novo nao muda nada.

Uso: python fix_materiais_manuais.py      (grava em vehicles/mi5_o500u e no espelho mod/vehicles/mi5_o500u)
"""
import json, os, sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
MODROOT = next(p for p in TOOLS.parents if (p / 'vehicles/mi5_o500u').is_dir())   # .../mi_v2
DIRS = [MODROOT / 'vehicles/mi5_o500u', TOOLS.parent / 'mod/vehicles/mi5_o500u']

true, false = True, False   # os registros abaixo sao copiados do JSON
MATERIAIS = {
    'mi5_mat_003': {"name": "mi5_mat_003", "mapTo": "mi5_mat_003", "class": "Material", "Stages": [{"baseColorFactor": [0.035, 0.045, 0.05, 1], "roughnessFactor": 0.03, "metallicFactor": 1, "useAnisotropic": true, "opacityFactor": 0.25, "pixelSpecular": true}, {}, {}, {}], "doubleSided": false, "materialTag0": "beamng", "materialTag1": "vehicle", "version": 1.5, "dynamicCubemap": true, "translucent": true, "translucentBlendOp": "PreMulAlpha", "translucentRecvShadows": true, "castShadows": false, "alphaRef": 0},
    'mi5_mat_051': {"name": "mi5_mat_051", "mapTo": "mi5_mat_051", "class": "Material", "Stages": [{"baseColorFactor": [1, 1, 1, 1], "roughnessFactor": 0.67, "metallicFactor": 0, "useAnisotropic": true, "baseColorMap": "@mi5Dashboard", "emissiveFactor": [0.8, 0.8, 0.8], "emissiveMap": "@mi5Dashboard"}, {}, {}, {}], "doubleSided": true, "materialTag0": "beamng", "materialTag1": "vehicle", "version": 1.5, "dynamicCubemap": false},
    'mirror_mi5_058': {"name": "mirror_mi5_058", "mapTo": "mirror_mi5_058", "class": "Material", "Stages": [{"emissive": true, "metallicFactor": 1, "pixelSpecular": true, "roughnessFactor": 0}, {}, {}, {}], "alphaRef": 0, "doubleSided": false, "translucent": true, "translucentBlendOp": "None", "materialTag0": "beamng", "materialTag1": "vehicle", "version": 1.5, "dynamicCubemap": true},
}


def main():
    for d in DIRS:
        f = d / 'main.materials.json'
        if not f.is_file():
            continue
        raw = f.read_bytes().decode('utf-8-sig')
        mats = json.loads(raw)
        missing = [k for k in MATERIAIS if k not in mats]
        if missing:
            sys.exit('%s: materiais ausentes (o export renumerou?): %s' % (f, missing))
        changed = [k for k, v in MATERIAIS.items() if mats[k] != v]
        if not changed:
            print(f, '| ja aplicado')
            continue
        mats.update(MATERIAIS)
        text = json.dumps(mats, indent=2, ensure_ascii=False)
        if '\r\n' in raw:
            text = text.replace('\n', '\r\n')
        tmp = f.with_suffix('.tmp')
        tmp.write_bytes(text.encode('utf-8'))
        os.replace(tmp, f)
        print(f, '| aplicado:', ', '.join(changed))


if __name__ == '__main__':
    main()
