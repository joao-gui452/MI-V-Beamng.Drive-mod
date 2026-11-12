# Millenium V O 500 U para BeamNG.drive

Mod do ônibus urbano **Caio Millenium V** com chassi **Mercedes-Benz O 500 U**, para o BeamNG.drive 0.39 ou mais novo. É uma conversão local e não oficial: o modelo 3D veio de terceiros, a física foi adaptada do Wentward (BeamNG) e o restante foi feito neste projeto.

No jogo, aparece em **Caio / Mercedes-Benz → Millenium V O 500 U**, com estas configurações:

| Config (`.pc`) | Nome no jogo | Resumo |
|---|---|---|
| `urbano.pc` | O 500 U - Urbano (A) | OM 926 LA, 286 cv / 1.100 Nm, ZF EcoLife 6 marchas, suspensão a ar, vazio |
| `lotado.pc` | O 500 U - 60 passageiros (A) | O mesmo ônibus com lastro de 60 passageiros |
| `volvo.pc` | Volvo B250RLE - D8C 250 cv (A) | Motor, som, rodas, volante e painel Volvo |
| `articulado.pc` | O 500 UA - Articulado 18,5 m (A) | OM 457 LA 360 cv (pusher), junta com anti-L, 3 eixos, portas BRT à esquerda |

Portas, ajoelhamento, retarder, ar-condicionado, limpadores, letreiro de LED, trava do diferencial e o painel clicável estão descritos no [LEIA-ME do projeto](Referências/Mi5%20MBB%20O500U%20Blend/LEIA-ME.md). Os comandos principais são **O** (portas da direita), **Shift+O** (portas da esquerda), **G / Shift+G / Alt+G** (suspensão) e **Alt+D** (trava do diferencial).

## O que tem neste repositório

```
mi_v2/                                  ← a raiz do repositório É a pasta do mod
├── vehicles/mi5_o500u/                 ← o que o jogo carrega
│   ├── mi5_o500u.jbeam                 rígido (editado À MÃO)
│   ├── mi5_o500ua.jbeam                articulado (GERADO)
│   ├── mi5_o500u_volvo.jbeam, mi5_o500u_recursos.jbeam   (GERADOS)
│   ├── *.pc, info_*.json               configurações
│   ├── *.dae, *.materials.json, textures/   modelo 3D e materiais
│   ├── lua/controller/                 bus.lua e controladores mi5_* (portas, A/C, retarder, junta…)
│   ├── sounds/, display/, letreiro/, inputmaps/
│   └── CREDITS.txt
├── Referências/Mi5 MBB O500U Blend/
│   ├── tools/                          geradores e validadores (Python; alguns rodam no Blender)
│   └── LEIA-ME.md                      histórico de cada mudança, com os números medidos
├── .gitattributes                      LFS para .dae, .png, .dds, .ogg…
└── .gitignore
```

**Fica fora do git**, só no disco de quem trabalha no mod: os `.blend` (100 a 160 MB), `Texturas_LFD/`, `MIV/`, `02. Vidros/`, as fontes de terceiros em `Referências/` (LC3D, Caio OMSI, Capsule), as pastas `backup_antes_*`, `build/`, `dist/` e `Referências/Mi5 MBB O500U Blend/mod/`, o espelho antigo de `vehicles/mi5_o500u`. Sem esses arquivos o mod roda normalmente. O que deixa de funcionar são só os geradores que leem o `.blend` ou as fontes externas.

## Instalar a partir do GitHub

Os arquivos grandes estão no **Git LFS**: os `.dae` passam de 100 MB, o limite do GitHub. Sem o LFS, o clone traz só arquivos-ponteiro de poucos bytes e o ônibus aparece sem malha.

```
git lfs install
cd "%LOCALAPPDATA%\BeamNG\BeamNG.drive\current\mods\unpacked"
git clone https://github.com/joao-gui452/MI-V-Beamng.Drive-mod.git mi_v2
```

Mantenha o nome `mi_v2`: alguns scripts de `tools/` têm esse caminho escrito no código. Abra o jogo e ative o mod no Gerenciador de Mods, se precisar.

## Como o mod é editado

### Arquivos à mão e arquivos gerados
| Arquivo | Como muda |
|---|---|
| `mi5_o500u.jbeam` | **À mão.** Nunca rode `tools/build_mod.py`, porque ele reescreve o jbeam do zero e apaga todas as correções. Alguns trechos são remendados por `gen_luzes.py`, `gen_painel_texture.py`, `gen_recursos.py` e `colisao/costelas_painel.py` |
| `mi5_o500ua.jbeam` | `tools/articulado/gen_art_jbeam.py`, a partir do rígido. Rode de novo depois de qualquer mudança no rígido |
| `mi5_o500ua.dae`, `articulado.materials.json`, `textures/lc3d/` | `tools/articulado/gen_art_3d.py` (Blender) |
| `mi5_o500u_volvo.jbeam`, `volvo.materials.json`, `mi5_volvo_caio.dae` | `gen_volvo_jbeam.py`, `gen_volvo_texturas.py`, `gen_volvo_caio.py` |
| `mi5_o500u_recursos.jbeam`, `recursos.materials.json`, `mi5_o500u.interaction.json` | `gen_recursos.py`, `fix_recursos_cabine.py` |
| `luzes.materials.json`, `textures/Lanternas_g.color.png` | `gen_luzes.py` |
| `mi5_o500u.dae`, `main.materials.json` | `export_model.py` (Blender) + as correções que ele não inclui. Rode tudo com `tools/pos_export.py --export`: ele faz o export, leva o resultado para `vehicles/` e roda os fixes na ordem certa (`fix_rodas_uv`, `fix_espelhos`, `fix_volante_uv`, `fix_recursos_cabine`, `fix_volante_botao`, `colisao/pecas_soltas_dae` com `fix_volvo_alavanca_dae`, `colisao/pecas_soltas_jbeam`, `fix_materiais_manuais`, `fix_banco_motorista`). Material afinado à mão no `main.materials.json` entra no `fix_materiais_manuais.py` |

Mudou um arquivo gerado? Mude o gerador e gere de novo. A próxima execução do gerador apaga qualquer edição feita à mão.

### Python
O `python` do Windows nesta máquina é um atalho da Microsoft Store. Use o Python do Blender: `"C:\Program Files\Blender Foundation\Blender 4.5\4.5\python\bin\python.exe"`. Os scripts que importam `bpy` rodam com `blender.exe -b --factory-startup --python <script>`.

### Pendência conhecida: caminhos dos geradores
Em 08/11/2026 a pasta `Mi5 MBB O500U Blend` foi movida para dentro de `Referências/`. Os geradores que calculam a pasta do mod subindo dois níveis (`gen_volvo_jbeam.py`, `gen_luzes.py`, `gen_b250rle_turbo.py`, `gen_volvo_texturas.py`, `gen_recursos.py`, `gen_painel_texture.py`, `articulado/gen_art_3d.py`, `articulado/lc3d_interior.py`) agora apontam para `Referências/` em vez de `mi_v2/`. Os fixes usados pelo `pos_export.py` já foram corrigidos (11/11/2026). Os que gravam em `ROOT/mod/vehicles` gravam no espelho antigo, que não está no git. Confira o caminho antes de rodar qualquer gerador.

### Validação
- `tools/validate_mod.py`: slots, malhas e texturas das configs.
- `tools/colisao/`: validadores de colisão, para mudanças nos nós do casco.
- No jogo: spawn em todas as configs afetadas sem vigas quebradas, e depois os testes de reta, curva, troca de faixa e freio da skill `beamng-mod`.
- Compare JBeam gerado pelo conteúdo, não pelos bytes: o `gen_art_jbeam.py` muda a ordem das chaves a cada execução.

## Trabalho com o Claude Code

O [`CLAUDE.md`](CLAUDE.md) da raiz traz as regras que o Claude Code lê em toda sessão: o que é gerado ou editado à mão, o `pos_export.py`, as armadilhas de caminho e as regras do git.

Várias sessões do Claude podem mexer no mod ao mesmo tempo. A skill `beamng-mod` organiza esse trabalho:

1. Cada tarefa ganha uma **branch `tarefa/<id>`** com um git worktree próprio em `C:\tmp\mt\<id>\current\mods\unpacked\mi_v2`, a partir do último commit do `main`. O worktree também serve de pasta de usuário para um jogo de teste isolado.
2. A sessão edita e testa só no worktree. Quando termina, faz o **commit na branch da tarefa**, com a mudança e a seção do `LEIA-ME.md` (números medidos antes e depois). Antes de entregar, ela mescla na branch o que você já aceitou no `main`, para o merge sair limpo.
3. **O Claude nunca commita no `main`, nunca mexe nesta pasta pelo git e nunca faz push.** Você revisa e aceita cada tarefa separadamente. No GitHub Desktop:
   - para ver a tarefa: em *Current worktree*, escolha o worktree dela (os commits aparecem em *History*);
   - para testar no jogo antes de aceitar: peça ao Claude "abre o jogo da tarefa <id>";
   - para aceitar: volte ao worktree `mi_v2` (`main`) e use *Branch → Merge into current branch → tarefa/<id>*;
   - para recusar: não mescle e peça ao Claude para descartar a tarefa.
   Pelo terminal: `git log main..tarefa/<id>`, `git diff main...tarefa/<id>` e `git merge tarefa/<id>`.
4. Depois do merge, a próxima sessão apaga o worktree e a branch (`mt.py limpar --mescladas`).

O `.gitattributes` mescla o `LEIA-ME.md` com `merge=union`, porque cada tarefa acrescenta uma seção a ele. Com isso, duas branches mexendo nele não dão conflito. O seu jogo normal só mostra uma mudança depois do merge (Ctrl+R no veículo, se o jogo estiver aberto).

## Git LFS e a cota do GitHub

A conta gratuita do GitHub inclui cerca de 1 GB de armazenamento LFS e 1 GB de download por mês. O primeiro envio do mod ocupa cerca de 390 MB, e **cada commit que altera um `.dae` envia o arquivo inteiro de novo** (~150 MB). Agrupe as mudanças de 3D num mesmo commit e confira o uso em *Settings → Billing* antes de enviar várias versões do modelo.

## Créditos

O detalhamento completo está em [`vehicles/mi5_o500u/CREDITS.txt`](vehicles/mi5_o500u/CREDITS.txt).

- **Modelo e texturas do Millenium V:** arquivo `Mi5O500UAtt.blend` fornecido pelo usuário. Os caminhos internos mencionam P3D Edits e LFD.
- **Física e controlador de ônibus:** adaptados do Wentward, BeamNG GmbH (BeamNG.drive 0.39.4). O `bus.lua` mantém o aviso da licença bCDDL 1.1.
- **Retarder e sistemas da cabine:** ideia e sons do mod Capsule, de CYCJoseph (aviso bCDDL 1.1 mantido).
- **Peças da config Volvo:** mod de OMSI "Caio Millennium V Volvo B250RLE". Volante, alavancas e coluna de Franklin Magalhães (FKN); painel de R. Kamargo (RKC); rodas Alcoa de Victor Ortega; conversão de Marcos Henrique (Zane).
- **Articulado:** proporções e partes do 3D do Millennium V articulado do LC3D.

O conteúdo de terceiros foi copiado para uso pessoal. Antes de deixar o repositório público ou distribuir o mod, confirme se os autores permitem.
