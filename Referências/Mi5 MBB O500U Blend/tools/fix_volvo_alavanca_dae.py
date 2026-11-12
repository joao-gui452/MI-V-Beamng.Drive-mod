"""Separa em mi5_o500u.dae as faces antigas que a configuracao Volvo precisa esconder.

Elas dividem material com outras pecas, entao a skin Volvo nao consegue esconde-las sozinhas. O
script passa as faces de cada caixa para um material proprio, sem mudar geometria: o material novo
(volvo.materials.json) e igual ao antigo nas outras configuracoes e a variante .skin_marca.volvo
e invisivel.
  - mi5_alavanca_seta: alavanca de seta antiga (o volante do Caio traz as proprias alavancas);
  - mi5_adesivo_painel: adesivo do painel esquerdo, onde ficam os interruptores do Caio.

Rode de novo depois de export_model.py e dos fix_*.py que reexportam o DAE. O que ja foi separado
nao muda.
Uso: python fix_volvo_alavanca_dae.py   (grava em vehicles/ e em mod/vehicles/)
"""
import os
import re
import shutil

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = HERE  # .../mi_v2: a primeira pasta acima de tools/ com vehicles/mi5_o500u (projeto em Referencias/ desde 2026-11-08)
while not os.path.isdir(os.path.join(ROOT, "vehicles", "mi5_o500u")) and os.path.dirname(ROOT) != ROOT:
    ROOT = os.path.dirname(ROOT)
OUTS = [os.path.join(ROOT, "vehicles", "mi5_o500u", "mi5_o500u.dae"),
        os.path.normpath(os.path.join(HERE, "..", "mod", "vehicles", "mi5_o500u", "mi5_o500u.dae"))]
# (malha, material antigo, material novo, caixa, faixa de triangulos esperada)
SPLITS = [
    (b"mi5_body", b"mi5_mat_002", b"mi5_alavanca_seta", ((0.77, -5.545, 1.63), (0.905, -5.485, 1.71)), (500, 6000)),
    (b"mi5_glass", b"mi5_mat_004", b"mi5_adesivo_painel", ((0.96, -5.66, 1.72), (1.065, -5.585, 1.78)), (2, 2)),
]


def split(dae, mesh, old, new, box, expected):
    g0 = dae.index(b'<geometry id="%s-mesh"' % mesh)
    g1 = dae.index(b"</geometry>", g0)
    geo = dae[g0:g1]

    m = re.search(rb'-positions-array" count="\d+">([^<]*)<', geo)
    pos = np.fromstring(m.group(1), dtype=np.float64, sep=" ").reshape(-1, 3)
    m = re.search(rb'(<triangles material="' + old + rb'-material" count=")(\d+)(">)(.*?<p>)([^<]*)(</p>\s*</triangles>)', geo, re.S)
    count = int(m.group(2))
    inputs = m.group(4)
    stride = max(int(o) for o in re.findall(rb'offset="(\d+)"', inputs)) + 1
    voff = int(re.search(rb'semantic="VERTEX"[^>]*offset="(\d+)"', inputs).group(1))
    p = np.fromstring(m.group(5), dtype=np.int64, sep=" ").reshape(count, 3, stride)

    verts = pos[p[:, :, voff]]
    sel = np.all((verts > np.array(box[0])) & (verts < np.array(box[1])), axis=(1, 2))
    print("%s/%s: %d triangulos, %d passam para %s" % (mesh.decode(), old.decode(), count, sel.sum(), new.decode()))
    if not expected[0] <= sel.sum() <= expected[1]:
        raise SystemExit("contagem inesperada; o DAE mudou?")
    co = verts[sel].reshape(-1, 3)
    print("caixa real:", co.min(0).round(3), co.max(0).round(3))

    def block(mat, tris):
        text = " ".join(map(str, tris.ravel().tolist())).encode()
        return (b'<triangles material="%s-material" count="%d">' % (mat, len(tris)) + inputs + text + m.group(6))

    geo = geo[:m.start()] + block(old, p[~sel]) + b"\n        " + block(new, p[sel]) + geo[m.end():]
    dae = dae[:g0] + geo + dae[g1:]

    # Material novo com o mesmo efeito, e o vinculo no no da malha
    tag = b"<library_materials>"
    dae = dae.replace(tag, tag + b'\n    <material id="%s-material" name="%s">\n      <instance_effect url="#%s-effect"/>\n    </material>'
                      % (new, new, old), 1)
    n0 = dae.index(b'<node id="%s"' % mesh)
    b0 = dae.index(b'<instance_material symbol="' + old + b'-material"', n0)
    b1 = dae.index(b"</instance_material>", b0) + len(b"</instance_material>")
    bind = dae[b0:b1]
    return dae[:b1] + b"\n              " + bind.replace(old, new) + dae[b1:]


def main():
    with open(OUTS[0], "rb") as f:
        dae = f.read()
    changed = False
    for mesh, old, new, box, expected in SPLITS:
        if new in dae:
            print("ja separado:", new.decode())
            continue
        dae = split(dae, mesh, old, new, box, expected)
        changed = True
    if not changed:
        return
    tmp = OUTS[0] + ".tmp"
    with open(tmp, "wb") as f:
        f.write(dae)
    os.replace(tmp, OUTS[0])
    shutil.copyfile(OUTS[0], OUTS[1])
    print("gravado:", OUTS[0], len(dae), "bytes, e copia em mod/")


if __name__ == "__main__":
    main()
