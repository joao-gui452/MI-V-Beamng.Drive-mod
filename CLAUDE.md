# mi_v2: Millenium V O 500 U para BeamNG.drive

Instruções para o Claude Code neste repositório. O que o repo contém e como instalar está no [README.md](README.md). O histórico de cada mudança, com os números medidos, está em `Referências/Mi5 MBB O500U Blend/LEIA-ME.md`. Escreva sempre em português.

## Regras que não mudam
- **Toda alteração no mod passa pela skill `beamng-mod`**: uma branch `tarefa/<id>` com worktree em `C:\tmp\mt`, teste num jogo isolado e entrega como **commit nessa branch** (`mt.py entregar`). O usuário revisa cada branch e faz o merge no `main` ele mesmo. Várias sessões trabalham ao mesmo tempo, e o jogo do usuário costuma estar aberto usando esta pasta.
- **Git:** nesta pasta (o checkout do usuário, no `main`) não escreva nada no git. Nada de `commit`, `add`, `merge`, `push`, `pull`, `stash`, `reset`, `checkout`, `restore` ou `clean`, nem criar ou apagar branches. Ler (`status`, `diff`, `log`) pode. Commits só na sua `tarefa/<id>`, pelo `mt.py`. Push nunca: quem envia ao GitHub é o usuário.
- Como cada tarefa acrescenta uma seção ao `LEIA-ME.md`, o `.gitattributes` o mescla com `merge=union`. Um conflito em arquivo gerado (articulado, DAE, `*.materials.json`) se resolve gerando o arquivo de novo, nunca editando os marcadores.
- **Python:** o `python` do Windows é um atalho da Microsoft Store. Use `"C:\Program Files\Blender Foundation\Blender 4.5\4.5\python\bin\python.exe"`. Scripts com `bpy` rodam com `blender.exe -b <blend> --factory-startup --python <script>` (Blender 4.5: o 5 não tem COLLADA).
- **Nunca rode `tools/build_mod.py`.** Ele reescreve `mi5_o500u.jbeam` do zero e apaga todas as correções feitas à mão.
- Arquivo gerado se muda no gerador, nunca à mão. A próxima execução apaga a edição manual.
- Cada commit que altera um `.dae` envia ~150 MB para o Git LFS (cota grátis de 1 GB). Avise quando a tarefa regenerar um `.dae`.

## À mão ou gerado
`P = Referências/Mi5 MBB O500U Blend`, `V = vehicles/mi5_o500u`

| Arquivo | Como muda |
|---|---|
| `V/mi5_o500u.jbeam` (rígido) | **à mão**. Trechos remendados por `gen_luzes.py`, `gen_painel_texture.py`, `gen_recursos.py`, `colisao/costelas_painel.py`, `colisao/pecas_soltas_jbeam.py` |
| `V/*.pc`, `V/lua/controller/*.lua` | à mão |
| `V/mi5_o500ua.jbeam` (articulado) | `P/tools/articulado/gen_art_jbeam.py`, a partir do rígido. Rode de novo depois de qualquer mudança no rígido. Compare pelo conteúdo: ele reordena as chaves |
| `V/mi5_o500ua.dae`, `articulado.materials.json`, `textures/lc3d/` | `articulado/gen_art_3d.py` (Blender, lê o `mi5_body` do build blend) |
| `V/mi5_o500u_volvo.jbeam`, `volvo.materials.json`, `mi5_volvo_caio.dae` | `gen_volvo_jbeam.py`, `gen_volvo_texturas.py`, `gen_volvo_caio.py` |
| `V/mi5_o500u_recursos.jbeam`, `recursos.materials.json`, `mi5_o500u.interaction.json` | `gen_recursos.py`, `fix_recursos_cabine.py` |
| `V/luzes.materials.json`, `textures/Lanternas_g.color.png` | `gen_luzes.py` |
| `V/mi5_espelho_salao.dae`, `espelho_salao.materials.json`, `textures/espelho_salao.color.png` | `espelho_salao/gen_espelho_salao.py` (Blender, sobre o build blend; foto em `espelho_salao/foto_salao.png`). O espelho do salão é foto fixa: `mi5_reflexion3` fica no DAE sem uso e sem entrada em `mirrors` |
| `V/mi5_o500u.dae`, `V/main.materials.json` | `export_model.py` + **`pos_export.py`** (abaixo) |

## Depois de um `export_model.py`: `pos_export.py`
O `export_model.py` recria o `P/build/MilleniumV_BeamNG.blend` a partir do `P/Mi5O500UAtt_UVcorrigido.blend` e reescreve o `main.materials.json`, só no espelho `P/mod/`. As correções feitas depois (rodas, espelhos, volante, cabine, botão do volante, peças que se soltam, alavanca Volvo, materiais afinados à mão, banco) se perdem. Não rode os fixes um a um. Use:

```
python "P/tools/pos_export.py" --export     # export + sincroniza vehicles/ + todas as correções, na ordem
python "P/tools/pos_export.py"              # só as correções, partindo de build/MilleniumV_BeamNG.exportado.blend
python "P/tools/pos_export.py" --listar | --seco | --a-partir <passo> | --so <passo>
```
Ordem: `fix_rodas_uv` → `fix_espelhos` → `fix_volante_uv` → `fix_recursos_cabine` → `fix_volante_botao` → `colisao/pecas_soltas_dae` (inclui `fix_volvo_alavanca_dae`; não salva o blend, então é sempre a **última** exportação do DAE) → `colisao/pecas_soltas_jbeam` → `fix_materiais_manuais` → `fix_banco_motorista`.
- **Os fixes não rodam duas vezes sobre o mesmo build blend.** O `fix_recursos_cabine` guarda materiais por índice de face, e o `fix_volante_botao` apaga 448 faces depois dele. Por isso o `--export` guarda o build blend intacto (`build/MilleniumV_BeamNG.exportado.blend`), e cada execução normal parte dessa cópia. Só `--a-partir`/`--so` usam o build blend atual, para retomar depois de um erro.
- **Material ajustado à mão no `main.materials.json` precisa entrar no `fix_materiais_manuais.py`**, senão o próximo export o apaga. Hoje ele guarda o vidro `mi5_mat_003`, a tela do painel `mi5_mat_051` e o espelho `mirror_mi5_058`.
- Um script novo que altere o build blend ou o DAE entra na lista `STEPS` do `pos_export.py`, antes do `pecas_soltas_dae`. Depois de `--export`, gere o articulado de novo (`gen_art_3d.py`).
- Testado em 11/11/2026 num worktree: o `--export` reproduz o mod atual. As 99 malhas, os nós e os materiais vinculados são iguais, e jbeams e `*.materials.json` são idênticos. Sobram só 40 entradas `<image>` no DAE (o jogo não as usa) e um ruído de 6×10⁻⁸ m nos ponteiros. Leva ~1 min.

O `pos_export.py` precisa do build blend e do espelho `P/mod/` (fora do git). Num worktree, copie os dois. Se usar `--export`, copie também o `Mi5O500UAtt_UVcorrigido.blend`, `Texturas_LFD/` e `02. Vidros/`.

## Caminhos: armadilhas
- Desde 08/11/2026 a pasta do projeto fica dentro de `Referências/`. Um gerador que calcula o mod como "duas pastas acima de `tools/`" aponta para `Referências/` e grava num `Referências/vehicles/` errado. **Leia como o script acha os caminhos antes de rodar.** O padrão certo é subir até achar `vehicles/mi5_o500u`. Os fixes do `pos_export.py` já fazem isso. Ainda com o caminho antigo: `gen_volvo_jbeam.py`, `gen_volvo_texturas.py`, `gen_luzes.py`, `gen_b250rle_turbo.py`, `gen_recursos.py`, `gen_painel_texture.py`, `batentes_progressivos.py`, `articulado/gen_art_3d.py`, `articulado/lc3d_interior.py`.
- `P/mod/vehicles/mi5_o500u` é o espelho antigo (fora do git). O jogo carrega `vehicles/mi5_o500u`. Vários scripts ainda gravam nos dois, e o `export_model.py` e o `validate_mod.py` usam **só** o espelho.

## Validar
- `jbeam_check.py` da skill: um erro de sintaxe em qualquer `.jbeam` derruba as 4 configs (`urbano`, `lotado`, `volvo`, `articulado`).
- `P/tools/validate_mod.py` (lê o espelho) e os validadores de `P/tools/colisao/` se mexer em nós do casco.
- No jogo isolado: spawn sem vigas quebradas em todas as configs afetadas. Para física, use os testes da skill (reta com filtro pad e direto, círculo, faixa, freio), também com carga.

## Preferências do usuário
Originalidade do Millenium V e realismo. No articulado, os números de referência vêm do modelo do LC3D e das especificações do O 500 UA. Som com amostras reais do jogo, nunca sintético, medido no jogo com ponderação A. Joga com controle Xbox (filtro pad) e às vezes com volante. A cada mudança visível: registrar no LEIA-ME, no mesmo commit, e dizer o que ele ainda não viu no jogo. No relatório, informe a branch, os commits e como mesclar.

## Manter este arquivo
Atualize este arquivo na mesma tarefa em que mudar uma regra que vale para toda sessão: um arquivo que passou de editado à mão para gerado (ou o contrário), um gerador ou fix novo, um passo do `pos_export.py`, um caminho quebrado ou consertado, uma regra de git ou de teste. Corrija o que ficou velho em vez de só acrescentar. O que mudou e os números vão para o LEIA-ME. O histórico das sessões e o feedback do usuário vão para a memória do Claude. A skill `beamng-mod` só aponta para cá.
