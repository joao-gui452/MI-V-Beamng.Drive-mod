"""Roda, na ordem certa, todas as correcoes que o export_model.py nao inclui (2026-11-11).

O export_model.py gera o build/MilleniumV_BeamNG.blend a partir do Mi5O500UAtt_UVcorrigido.blend e grava o
mi5_o500u.dae e o main.materials.json SO no espelho antigo mod/vehicles/mi5_o500u. Varias correcoes foram feitas
depois, direto no build blend (fix_*.py), e se perdem a cada export. Este script refaz todas, em sequencia, e para
no primeiro erro.

Uso (Python do Blender, sem bpy; o Blender e chamado para cada passo):
  python tools/pos_export.py --export              # export_model.py + sincroniza vehicles/ + correcoes
  python tools/pos_export.py                       # so as correcoes, a partir do ultimo export guardado
  python tools/pos_export.py --listar              # mostra os passos e sai
  python tools/pos_export.py --a-partir espelhos   # recomeca de um passo (depois de um erro)
  python tools/pos_export.py --so banco            # um passo so
  python tools/pos_export.py --seco                # imprime os comandos sem rodar

Os fixes NAO podem rodar de novo sobre um build blend ja corrigido: o fix_recursos_cabine.py guarda os materiais
originais por indice de face, e o fix_volante_botao.py apaga 448 faces do mi5_body depois dele (KeyError na 2a vez).
Por isso o --export guarda o build blend recem-exportado em build/MilleniumV_BeamNG.exportado.blend, e cada execucao
sem --export comeca copiando esse arquivo por cima do build blend. Assim toda execucao equivale a um export novo,
sem gastar o tempo do export. --a-partir/--so continuam sobre o build blend atual (para retomar depois de um erro).

Ordem e por que:
  rodas_uv, espelhos, volante_uv, recursos, volante_botao: alteram o build blend, salvam e reexportam o DAE.
      volante_botao usa a projecao do volante_uv, por isso vem depois dele.
  pecas_soltas_dae: separa as pecas que se soltam e roda o fix_volvo_alavanca_dae.py no DAE. NAO salva o blend,
      entao precisa ser a ultima exportacao: qualquer fix depois dele apaga as pecas soltas do DAE.
  pecas_soltas_jbeam: liga as malhas novas aos nos (le build/pecas_soltas.json do passo anterior).
  materiais: vidro, tela do painel e espelhos afinados a mao no main.materials.json (o export reescreve esse
      arquivo). Ajuste manual novo de material entra no fix_materiais_manuais.py, nao no JSON.
  banco: textura do banco do motorista no main.materials.json.
O articulado (mi5_o500ua.dae) le o mi5_body do build blend: depois de um --export, gere-o de novo com
tools/articulado/gen_art_3d.py. Este script so avisa.

Antes de comecar, copia o build blend para build/MilleniumV_BeamNG.antes_pos_export.blend (o build/ nao esta no git).
O log de cada passo fica em build/pos_export/<passo>.log.
"""
import argparse, json, os, re, shutil, subprocess, sys, time
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
PROJ = TOOLS.parent                                                     # .../Referencias/Mi5 MBB O500U Blend
MODROOT = next(p for p in PROJ.parents if (p / 'vehicles/mi5_o500u').is_dir())   # .../mi_v2
ACTIVE = MODROOT / 'vehicles/mi5_o500u'
MIRROR = PROJ / 'mod/vehicles/mi5_o500u'
BUILD = PROJ / 'build'
BLEND = BUILD / 'MilleniumV_BeamNG.blend'
PRISTINE = BUILD / 'MilleniumV_BeamNG.exportado.blend'     # build blend logo depois do export_model.py, sem fixes
SOURCE = PROJ / 'Mi5O500UAtt_UVcorrigido.blend'
LOGS = BUILD / 'pos_export'
BLENDER = Path(os.environ.get('BLENDER', r'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe'))
PYTHON = Path(sys.executable)

# (nome, script relativo a tools/, roda no Blender sobre o build blend?)
STEPS = [
    ('rodas_uv', 'fix_rodas_uv.py', True),
    ('espelhos', 'fix_espelhos.py', True),
    ('volante_uv', 'fix_volante_uv.py', True),
    ('recursos', 'fix_recursos_cabine.py', True),
    ('volante_botao', 'fix_volante_botao.py', True),
    ('pecas_soltas_dae', 'colisao/pecas_soltas_dae.py', True),
    ('pecas_soltas_jbeam', 'colisao/pecas_soltas_jbeam.py', False),
    ('materiais', 'fix_materiais_manuais.py', False),
    ('banco', 'fix_banco_motorista.py', False),
]
# Saida que indica erro mesmo com codigo 0 (Blender antigo, script que so imprime)
ERRO = re.compile(r'^Traceback \(most recent call last\)', re.M)


def run(name, cmd, seco):
    print('\n== %s\n   %s' % (name, ' '.join('"%s"' % c if ' ' in str(c) else str(c) for c in cmd)), flush=True)
    if seco:
        return
    LOGS.mkdir(parents=True, exist_ok=True)
    log = LOGS / (name + '.log')
    t = time.time()
    p = subprocess.run([str(c) for c in cmd], cwd=str(PROJ), capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    out = p.stdout + p.stderr
    log.write_text(out, encoding='utf-8')
    tail = [l for l in out.splitlines() if l.strip()][-6:]
    for l in tail:
        print('   | ' + l[:200])
    if p.returncode != 0 or ERRO.search(out):
        raise SystemExit('FALHOU no passo %s (codigo %d). Log: %s\nDepois de corrigir: --a-partir %s'
                         % (name, p.returncode, log, name))
    print('   ok em %.0f s' % (time.time() - t), flush=True)


def blender(script_path, blend, extra=()):
    return [BLENDER, '-b', blend, '--factory-startup', '--python-exit-code', '1', '--python', script_path, '--', *extra]


def materiais_mi5(manifest):
    return json.loads(manifest.read_text(encoding='utf8')).get('materials', {}) if manifest.is_file() else {}


def do_export(seco):
    """export_model.py, remap dos mi5_mat_* se o export renumerou, e copia do espelho para vehicles/."""
    if not SOURCE.is_file():
        raise SystemExit('nao achei o blend de origem: %s' % SOURCE)
    before = BUILD / 'model_manifest.antes_export.json'
    if not seco and (BUILD / 'model_manifest.json').is_file():
        shutil.copy2(BUILD / 'model_manifest.json', before)
    run('export_model', blender(TOOLS / 'export_model.py', SOURCE), seco)
    if not seco:
        shutil.copy2(BLEND, PRISTINE)
        print('   build blend recem-exportado guardado em build/%s' % PRISTINE.name)
    if seco:
        print('\n== sincroniza espelho -> vehicles/ (main.materials.json e texturas que faltam)')
        return
    # O export numera os materiais mi5_mat_N na ordem em que os encontra. Se a numeracao mudou, os arquivos
    # feitos a mao (jbeam) apontam para o material errado: remap_glowmap.py renomeia pela origem/funcao/textura.
    old, new = materiais_mi5(before), materiais_mi5(BUILD / 'model_manifest.json')
    if old and new and old != new:
        key = lambda m: (m.get('source'), m.get('function'), m.get('texture') and Path(m['texture']).name)
        if any(key(old[n]) != key(new.get(n, {})) for n in old if n.startswith('mi5_mat_')):
            alvos = [str(f) for f in sorted(ACTIVE.glob('*.jbeam')) + sorted(ACTIVE.glob('*.materials.json'))
                     if f.name != 'main.materials.json' and re.search(rb'mi5_mat_\d+', f.read_bytes())]
            print('\n!! o export RENUMEROU materiais mi5_mat_*: remap_glowmap.py em %d arquivos' % len(alvos))
            run('remap_materiais', [PYTHON, TOOLS / 'remap_glowmap.py', before, *alvos], seco)
    # O export so grava no espelho. Leva para vehicles/ o main.materials.json, o DAE e as texturas que faltam;
    # texturas que existem nos dois lados e diferem sao so listadas (vehicles/ pode ter a versao corrigida).
    for f in ('main.materials.json', 'mi5_o500u.dae'):
        shutil.copy2(MIRROR / f, ACTIVE / f)
    novas, diferentes = [], []
    for t in sorted((MIRROR / 'textures').iterdir()):
        dst = ACTIVE / 'textures' / t.name
        if t.is_file() and not dst.exists():
            shutil.copy2(t, dst); novas.append(t.name)
        elif t.is_file() and t.stat().st_size != dst.stat().st_size:
            diferentes.append(t.name)
    print('\n== sincroniza espelho -> vehicles/: main.materials.json, mi5_o500u.dae, %d texturas novas %s'
          % (len(novas), novas[:10]))
    if diferentes:
        print('   texturas DIFERENTES entre espelho e vehicles/ (nao copiadas, confira): %s' % diferentes)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--export', action='store_true', help='roda o export_model.py antes (Mi5O500UAtt_UVcorrigido.blend)')
    ap.add_argument('--a-partir', metavar='PASSO', help='recomeca deste passo')
    ap.add_argument('--so', metavar='PASSO', help='roda so este passo')
    ap.add_argument('--listar', action='store_true')
    ap.add_argument('--seco', action='store_true', help='imprime os comandos sem rodar')
    a = ap.parse_args()
    names = [s[0] for s in STEPS]
    if a.listar:
        for n, s, b in STEPS:
            print('%-20s %-32s %s' % (n, s, 'Blender, build blend' if b else 'Python'))
        return
    for opt in (a.a_partir, a.so):
        if opt and opt not in names:
            raise SystemExit('passo desconhecido: %s (passos: %s)' % (opt, ', '.join(names)))
    steps = STEPS
    if a.so:
        steps = [s for s in STEPS if s[0] == a.so]
    elif a.a_partir:
        steps = STEPS[names.index(a.a_partir):]
    if not BLENDER.is_file():
        raise SystemExit('Blender 4.5 nao encontrado em %s (defina BLENDER=...)' % BLENDER)
    print('mod: %s\nbuild blend: %s' % (MODROOT, BLEND))
    if not MIRROR.is_dir():
        raise SystemExit('falta o espelho %s: os fix_*.py ainda gravam nele' % MIRROR)

    if a.export and (a.so or a.a_partir):
        raise SystemExit('--export roda tudo desde o comeco; nao combine com --so/--a-partir')
    if not a.seco and BLEND.is_file():
        shutil.copy2(BLEND, BUILD / 'MilleniumV_BeamNG.antes_pos_export.blend')
        print('copia de seguranca: build/MilleniumV_BeamNG.antes_pos_export.blend')
    if a.export:
        do_export(a.seco)
    elif not (a.so or a.a_partir):
        if not PRISTINE.is_file():
            raise SystemExit('nao existe build/%s (o build blend sem fixes). Rode uma vez com --export. '
                             'Os fixes nao podem rodar de novo sobre o build blend ja corrigido (veja o topo do script).'
                             % PRISTINE.name)
        print('build blend <- build/%s (export de %s)' % (PRISTINE.name, time.strftime('%d/%m/%Y %H:%M', time.localtime(PRISTINE.stat().st_mtime))))
        if not a.seco:
            shutil.copy2(PRISTINE, BLEND)
    if not a.seco and not BLEND.is_file():
        raise SystemExit('nao existe %s: rode com --export' % BLEND)

    t0 = time.time()
    for name, script, in_blender in steps:
        path = TOOLS / script
        run(name, blender(path, BLEND) if in_blender else [PYTHON, path], a.seco)

    if a.seco:
        return
    dae = (ACTIVE / 'mi5_o500u.dae').read_bytes()
    faltam = [g for g in ('mi5_retrovisor_L', 'mi5_parachoque_F', 'mi5_tampa_motor', 'mi5_reflexion3', 'mi5_limpador_d_palheta')
              if ('<geometry id="%s-mesh"' % g).encode() not in dae]
    print('\nPRONTO em %.0f min. DAE: %.1f MB%s' % ((time.time() - t0) / 60, len(dae) / 1e6,
          ('; FALTAM malhas: %s' % faltam) if faltam else ', malhas das correcoes presentes'))
    print('Depois: jbeam_check no mod, spawn das 4 configs no jogo isolado e, se rodou --export,\n'
          '        gere o articulado de novo (tools/articulado/gen_art_3d.py no build blend).')
    if faltam:
        sys.exit(1)


if __name__ == '__main__':
    main()
