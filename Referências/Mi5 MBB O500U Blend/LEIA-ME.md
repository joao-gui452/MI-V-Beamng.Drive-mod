# Millenium V / Mercedes-Benz O 500 U — BeamNG.drive

## Instalação

1. Entre no usuário do Windows que tem acesso ao jogo.
2. Abra o launcher do BeamNG.drive e use **Manage User Folder / Gerenciar pasta do usuário → Open in Explorer / Abrir pasta**.
3. Coloque **MilleniumV_O500U_v0.1_beta.zip** na pasta **mods** dessa pasta de usuário. Mantenha o arquivo compactado.
4. Abra o jogo e verifique se o mod está ativado no Gerenciador de Mods.
5. No seletor de veículos, procure **Caio / Mercedes-Benz → Millenium V O 500 U**.
6. Escolha **O 500 U - Urbano (A)** ou **O 500 U - 60 passageiros (A)**.

Não instale em `SteamLibrary/steamapps/common/BeamNG.drive/content/vehicles`. O mod tem sua própria pasta `vehicles/mi5_o500u` e não substitui o Wentward.

## Controles

Use os controles normais do BeamNG para acelerar, frear, esterçar, selecionar marchas, ligar o motor, buzinar e acender as luzes. Para começar com facilidade, use a assistência de câmbio **Arcade**; no modo Realista, selecione **D** e solte o freio de estacionamento.

| Tecla | Função configurada |
|---|---|
| O | Abrir/fechar as portas do lado direito |
| Shift + O | Abrir/fechar as portas esquerdas (BRT) |
| G | Ajoelhar a suspensão |
| Shift + G | Elevar a suspensão |
| Alt + G | Voltar à altura normal |

Os comandos do ar-condicionado, das luzes, da campainha, do ventilador, dos limpadores e do letreiro estão na seção de 13/10/2026, mais abaixo; quase todos também podem ser clicados no próprio painel.

As portas têm intertravamento: feche-as e retorne a suspensão à altura normal antes de sair. Os atalhos podem ser alterados em **Opções → Controles → Específicos do veículo**. Para os retrovisores refletirem a cena, ligue **Espelhos detalhados** em **Opções → Gráficos**; o ângulo de cada espelho se ajusta no menu radial, em **Ajustar espelhos**.

## Conteúdo preparado

- Carroceria, interior, chassi, vidros, rodas e texturas do modelo fornecido, exportados para COLLADA.
- Estrutura JBeam adaptada do ônibus original instalado, com dimensões e eixos alinhados ao modelo.
- Curva de torque com alvo de 1.100 Nm e 286 cv, representando o OM 926 LA; seis marchas automáticas e diferencial urbano.
- Direção, rodas duplas traseiras, freios pneumáticos, ABS, suspensão a ar, combustível, arrefecimento, sons e aviso de ré.
- Câmeras externa e do motorista, volante e ponteiros animados, painel digital ligado aos dados do veículo, luzes e comandos de portas.
- Configuração sem passageiros e configuração com 4.200 kg de lastro distribuído, representando 60 passageiros. Não inclui passageiros visíveis.

## Estado desta versão

**Versão 0.1 beta — preparada para teste no jogo.** Os arquivos foram verificados: sintaxe, árvore de peças, referências de nós, conexões, malhas COLLADA, materiais, texturas e integridade do ZIP. A referência de física veio da instalação **BeamNG.drive 0.39.4**. Compatibilidade com versões anteriores não foi confirmada.

**Não foi possível realizar o teste de dirigibilidade nesta sessão:** o jogo pertence a outro usuário do Windows. Aceleração, frenagem, estabilidade, funcionamento das animações e aparência final dentro do BeamNG precisam ser confirmados nessa conta. A prévia incluída foi renderizada no Blender.

Limitações conhecidas:

- A estrutura de colisão/deformação é uma adaptação do Wentward, não uma reprodução estrutural exata do O 500 U. As quatro entradas possuem animação visual; a colisão das portas ainda segue a estrutura simplificada do veículo-base.
- Algumas texturas referenciadas no `.blend` não estavam no material fornecido. Foram usados arquivos semelhantes disponíveis ou materiais de cor sólida nesses detalhes. A carroceria principal e o interior usam as texturas presentes.
- O letreiro externo tem texto fixo. Limpadores, cortinas, catraca e botões decorativos não possuem toda a lógica do modelo de origem.
- A massa e o comportamento de colisão ainda requerem calibração no jogo.

## Alterações de 10/10/2026 — motor turbo e altura da suspensão

- **Motor turbo de verdade:** o OM 926 LA agora usa o turbocompressor do BeamNG (peça "Turbo + intercooler OM 926 LA", ~1,5 bar). Sem pressão o motor rende ~510 Nm; com o turbo cheio entrega a curva oficial: 1.100 Nm de 1.200 a 1.600 rpm e 210 kW (286 cv) de 2.000 a 2.200 rpm. Partindo da marcha lenta, a pressão leva ~1,7 s para chegar a 90%, com assobio de turbina.
- **Altura da suspensão:** a altura alvo era "aprendida" 1,5 s após o spawn, com as bolsas a 60 psi (força para ~12,6 t numa massa suspensa de ~9,5 t), e o ônibus ficava travado alto. Agora a altura alvo é fixa, igual à do modelo 3D, e a pressão inicial é de 43,5 psi na dianteira e 46,5 psi na traseira.
- **Nivelamento por eixo:** dianteira e traseira têm circuitos de ar e controles próprios, então o ônibus não empina com a distribuição de peso nem com os 60 passageiros. Ajoelhar abaixa o lado direito inteiro; elevar e voltar ao normal atuam nos dois eixos.
- **Ajuste fino:** Configuração do veículo → Tuning → Suspension → "Altura da suspensao" (−6 a +6 cm; 0 = altura do modelo).
- O pacote antigo `dist/MilleniumV_O500U_v0.1_beta.zip` foi renomeado para `.zip.old`. Ele ficava dentro da pasta de mods, era carregado como um segundo mod com os mesmos arquivos e podia sobrescrever as correções.
- Os arquivos anteriores estão em `backup_antes_turbo_suspensao_2026-10-10/`. O `tools/build_mod.py` ainda gera a versão antiga; não rode o script sem portar estas mudanças.

## Alterações de 11/10/2026 — suspensão mais baixa e retarder

- **Suspensão 4 cm mais baixa** que o modelo 3D (alvo das bolsas: 21,5 cm na dianteira e 19 cm na traseira). O batente traseiro desceu junto e manteve ~9 cm de curso de compressão; o pneu ainda fica a ~20 cm do topo do para-lamas. A pressão inicial passou para 36,4/37,2 psi, para o ônibus já assentar na altura nova ao spawnar. O ajuste "Altura da suspensao" agora tem 0 = esta altura nova.
- **Retarder hidrodinâmico (estilo ZF EcoLife)** na saída do câmbio: 5 estágios, até 3.000 Nm, limitado a 350 kW e perdendo força abaixo de ~15 km/h. Desliga ao acelerar, abaixo de 3 km/h ou com o ABS atuando, e acende a luz de freio nos estágios altos. O painel digital mostra "RETARDER n/5".
  - **Automático (padrão):** o primeiro terço do pedal de freio aciona o retarder em degraus; a alavanca também funciona.
  - **Manual:** só a alavanca.
  - O som característico e o conceito vieram do mod Capsule (CYCJoseph), copiados a seu pedido para uso pessoal.

| Tecla | Função |
|---|---|
| PageUp | Retarder + (segure para subir os estágios) |
| PageDown | Retarder − |
| Alt + H | Alternar modo automático/manual |

- Backup do estado anterior: `backup_antes_retarder_2026-10-11/`.

## Alterações de 11/10/2026 — painel de instrumentos

- **Painel com textura:** a face do painel (moldura, discos dos mostradores, janelas das luzes-espia e LCDs) usava a textura do OMSI `InstrumentalEuroVI_OFF.png`, que não veio nos arquivos. Ela caía num cinza liso compartilhado com outras ~24 mil faces. Agora tem material próprio (`mi5_painel_instr`) e uma textura nova, `textures/Painel_Instrumentos.color.png`, feita com os mostradores centrados nos pivôs dos ponteiros e escalas que batem com os coeficientes do JBeam: velocímetro 0–130 km/h, conta-giros 0–3.000 rpm (faixa verde 1.100–1.700, vermelha acima de 2.400), combustível 0–1 com reserva e pressão do ar 0–10 bar (vermelho abaixo de 5,5).
- **Iluminação noturna:** com farol baixo ou alto ligado, as marcações acendem (`Painel_Instrumentos_g.color.png`, mesmo esquema do `citybus_gauges_on`).
- **Ponteiros:** eram exportados com inclinação de 70° e o JBeam usava +70°, então em repouso apareciam girados (apontando para cima) e, ao se moverem, saíam do plano do mostrador. Agora giram em torno da normal do mostrador (62,166°, a rotação da face `zzzPainel_instrumentos`) e marcam zero em repouso.
- Textura gerada por `tools/gen_painel_texture.py` (roda no `Mi5O500UAtt_UVcorrigido.blend`); a correção do DAE foi aplicada por `tools/fix_painel_dae.py` no `build/MilleniumV_BeamNG.blend`. O `tools/export_model.py` já inclui as duas mudanças.
- Backup do estado anterior: `backup_antes_painel_2026-10-11/`.

## Alterações de 11/10/2026 — suspensão baixa e macia (substitui a altura de −4 cm acima)

Nenhum nó nem a malha 3D foram movidos.

- **Altura:** 10 cm abaixo do modelo 3D na dianteira e 9 cm na traseira (alvo das bolsas: 15,5 / 14 cm). O vão visual entre o pneu e o para-lamas fica em ~15 cm na frente e ~12 cm atrás.
- **Colisão:** 8 triângulos internos do chassi herdados do Wentward ficavam a 11–18 cm acima dos pneus, bem abaixo do para-lamas real. Eles viraram `NONCOLLIDABLE`; o arrasto aerodinâmico continua.
- **Batentes:** passaram para 20 cm de compressão na frente e 18 cm atrás, medidos a partir da altura de projeto. Isso dá ~10 cm de curso a partir da altura de rodagem, e o pneu chega no batente antes de qualquer triângulo com colisão.
- **Molas mais macias:** frequência de ~1,25–1,3 Hz para ~0,9 Hz. Cada bolsa ganhou volume interno de ar (`lengthOffset` ≈ −0,26 m). A pressão inicial ficou em 33,5 / 36,0 psi, para o ônibus assentar direto na altura nova.
- **Amortecedores:** recalculados para ~28% do crítico na compressão e ~60% no retorno. Antes passavam do crítico em baixa velocidade. Dianteira: 8.400/18.100 e 6.000/12.900 N·s/m; traseira: 5.100/11.000 N·s/m.
- **Ajuste "Altura da suspensao":** vai de −4 a +6 cm (0 = esta altura). Menos de −4 deixaria pouco curso até o batente.
- Backup do estado anterior: `backup_antes_suspensao_macia_2026-10-11/`.

## Alterações de 11/10/2026 — colisão ajustada ao modelo 3D

Os nós do JBeam eram os do Wentward, só esticados por `build_mod.py`, e não seguiam o casco do Millenium V. Havia 248 nós com colisão mais de 3 cm fora da malha, até 46 cm. Agora 289 nós foram levados para a superfície do 3D, com 1 cm para dentro. A malha não mudou: os flexbodies se reamarram aos nós ao spawnar.

- **Frente:** cantos arredondados em planta, em vez de quadrados que saíam ~20 cm. O letreiro, que era uma caixa 20–47 cm à frente, ficou rente acima do para-brisa, e a fileira dianteira do teto (`tt1`) recuou para cima do teto. O para-choque dianteiro virou uma faixa rente de 0,55 a 0,625 m, porque o 3D não tem para-choque saliente. O `fp0` subiu para 0,70 m.
- **Teto:** as bordas laterais (`tt*rr/ll`) desceram ~12 cm para a curva do teto. O centro desceu ~4 cm, e sobre o ar-condicionado (`tt7`, `tt9`) subiu 14 cm, para o ar-condicionado também colidir.
- **Traseira:** cantos arredondados e para-choque traseiro rente, antes 15–30 cm para fora. Tampa do motor e alçapão superior ficaram rentes, a no máximo ~3 cm do 3D.
- **Saia inferior:** a fileira externa do chassi (`fm*rr/ll`) subiu de 0,34 m para a borda da saia (~0,49–0,51 m). Os trilhos inferiores das portas subiram junto com os slidenodes. A borda do piso nos degraus e a base das folhas e barras das portas subiram 13 cm, mantendo o empilhamento original.
- **Retrovisores:** os nós foram para os espelhos do Millenium; os do Wentward estavam 15–60 cm fora do lugar.
- **Escapamento:** a chaminé do Wentward no teto, 30 cm acima do 3D, foi para a caixa do catalisador (traseira direita, embaixo). A saída `ex1` aponta para baixo e a fumaça e o som saem dali. As vigas foram reancoradas no chassi traseiro.
- **Painéis aparafusados** (tampa do motor, alçapões, painéis de acesso, para-choques): ficam ≥ 2,5 cm acima da carroceria embaixo deles, como no Wentward. Assim nó e triângulo da mesma carroceria não brigam pela auto-colisão. Por isso os painéis de acesso laterais traseiros e o dianteiro esquerdo ainda ficam ~4–5 cm para fora.
- **Fundo (2ª etapa):** o piso interno do Wentward (0,4345 m) subiu para o piso do 3D (0,5645 m). Os 22 triângulos dele viraram `NONCOLLIDABLE`: só importam dentro do ônibus, e o eixo dianteiro e a caixa de direção passam acima da altura antiga. As longarinas internas e a frente inferior (`fm1`, `fm2`, `fm6`–`fm9`, `fm17`, `fm2ll`/`fm3ll`) subiram de 0,34 m para o assoalho do 3D (~0,47–0,52 m), e a travessa traseira `fm18r/l` foi para 0,55 m. Três triângulos internos que ficariam encostados em `fc1` e na caixa de direção também viraram `NONCOLLIDABLE`. Backup da 1ª etapa: `backup_antes_colisao_2026-10-11/mi5_o500u_etapa1.jbeam`.
- **Não mexidos, de propósito:** nós de suspensão, direção e refNodes (`fm3r/l`, `fm4`, `fm5r/l`, `fm11r/l`, `fm13r/l`, `fm16r/l`, `fs13`–`fs18`), que ficam junto dos eixos. Também os arcos de roda e a parede lateral nos recuos das portas, onde os bancos do Wentward encostam.
- **Folga dos pneus:** checada da altura de rodagem atual até o batente, com esterço de ±40°. Nada piorou, exceto o piso logo à frente do eixo traseiro (`fm11`–`fm13`), que foi de 10,2 para 7,3 cm. Por isso `fm13rr/ll` subiu só até 0,42 m.
- **Ainda diferente do 3D:** a porta traseira direita física do JBeam (`sidedoor_R`) continua no meio do ônibus (y 0,4–1,5), herdada do Wentward. A porta animada do 3D fica atrás do eixo traseiro (y 4,0–5,1). Fechada, a parede colide igual nos dois lugares; aberta, a colisão da folha se move no lugar errado. *(Corrigido em 15/10/2026, veja a seção "portas e colisão das paredes".)*
- Scripts em `tools/colisao/` (`remap.py` e verificações). Backup do estado anterior: `backup_antes_colisao_2026-10-11/`.

## Alterações de 11/10/2026 — estabilidade da suspensão (substitui molas e amortecedores da seção "baixa e macia")

Com 0,9 Hz e amortecimento de 14% do crítico na faixa rápida (acima de 0,1 m/s, que é onde lombadas e buracos acontecem), o ônibus quicava e batia no batente duro. A calibração abaixo foi feita com um modelo de quarto de veículo por eixo que reproduz a bolsa de ar do BeamNG (P·V constante com `lengthOffset`), o amortecedor de duas faixas e os batentes. Foram testadas lombada de 10 cm a 20/30/45 km/h, buraco de 6 cm, junta de 5 cm e afundamento de 4 cm, vazio e lotado. A altura não mudou.

- **Molas:** 1,0 Hz, ainda mais macias que as originais (1,25–1,3 Hz). `lengthOffset` −0,177 (dianteira) / −0,188 (traseira); pressão inicial 32,0 / 34,3 psi.
- **Amortecedores:** faixa rápida com 40% do crítico na compressão e 75% no retorno; faixa lenta 30% acima disso, para segurar rolagem e arfagem. Dianteira por barra: 17.390/32.610 (lenta) e 13.380/25.090 (rápida) nas barras `fs17`; 12.470/23.380 e 9.590/17.990 nas `fs18`. Traseira: 10.620/19.910 e 8.170/15.320 N·s/m.
- **Batente de borracha progressivo** nos amortecedores: entra 4,5 cm antes do batente duro (5,5 cm de curso na frente e 4,5 cm atrás, a partir da altura de rodagem). Rigidez de 800 kN/m por eixo, com amortecimento. Os amortecedores foram reforçados (`beamDeform` 120 kN) para não entortar com essa carga.
- **Resultado no modelo:** nenhuma batida no batente duro em lombada de 10 cm até 30 km/h, buracos e juntas, vazio ou lotado; o ônibus para de oscilar depois do primeiro ciclo. O pico de aceleração na lombada a 30 km/h caiu de ~125–190 m/s² (pancada no fim de curso) para ~16–23 m/s². Mesmo a lombada de 10 cm a 45 km/h só encosta na borracha.
- Backup do estado anterior: `backup_antes_estabilidade_2026-10-11/`.

## Alterações de 12/10/2026 — alinhamento da direção e altura ao nascer

Sintoma: o ônibus puxava para a direita; depois de corrigir no tuning ("Toe Left/Right Trim" em −6%), voltava a puxar depois de um tempo.

- **Altura ao nascer:** o controle de nivelamento do BeamNG (`autoLevelSuspension.reset`) troca o alvo do JBeam pelo comprimento das bolsas no spawn. Por isso o ônibus nascia ~10 cm acima da altura documentada e só descia para ela depois de ajoelhar ou de usar Alt+G. O `bus.lua` agora reaplica o alvo do JBeam (15,5 / 14 cm) no primeiro segundo após o spawn ou reset. O ônibus nasce e volta sempre à mesma altura, e o ajuste "Altura da suspensao" passa a valer desde o spawn.
- **Geometria da barra de direção:** nessa altura, o eixo dianteiro trabalha 10 cm acima da posição de projeto. Ali a barra de direção esterçava as rodas ~1° para a direita, e mais ainda ao frear, porque a frente mergulha. O pivô da barra no braço Pitman (`fax9l`, com `fax19l`) desceu 7 cm. Com isso o esterço induzido pela suspensão fica em zero na altura de rodagem e cai de 1,39° para 0,28° com 6 cm de mergulho; o "roll steer" cai pela metade.
- **Centro da direção:** a constante da barra de direção passou de −0,0020 para −0,0002. Com o "Toe Left/Right Trim" em 0, as rodas ficam a ~0,00° a 40 km/h. **Volte o trim para 0%.**
- **Medido no jogo** (smallgrid, volante em zero): raio de ~11 km a 40 km/h e praticamente reto a 60 km/h, igual ao citybus original. Antes: raio de ~3 km para a direita, e ~370 m depois de ajoelhar. Na frenagem, as rodas vão a 0,04° (antes 0,45–0,64° para a direita). Ajoelhar e voltar não muda mais a trajetória. Esterço total de 47° nos dois lados, sem barras quebradas.
- **Controle de Xbox:** o assistente de estabilização do BeamNG para gamepad amplificava o puxão em cerca de 2× (o nó de referência fica à frente do eixo dianteiro). Com o ônibus alinhado, ele quase não age mais: 0,0003 de entrada a 40 km/h.
- Backup do estado anterior: `backup_antes_alinhamento_2026-10-12/`.

## Alterações de 12/10/2026 — mapeamento das rodas

- **Aro:** o aro de alumínio ("Alcoa" no blend original) tinha UVs feitas para a `bake_rodas.png` do OMSI, que não está neste PC. O export troca essa textura pela `RodasAco`, então o aro pegava pedaços aleatórios do atlas e aparecia preto com reflexos cromados no jogo. Agora ele é projetado de frente sobre o desenho do aro de aço de 10 porcas (canto superior esquerdo da `RodasAco`), com as porcas e os furos de ventilação pintados embaixo dos modelados.
- **Cubos:** estavam todos mapeados num único texel preto. O dianteiro agora usa a tampa com estrela e 10 porcas em raios, e o traseiro usa a tampa abaulada com 10 parafusos e 5 suportes, as duas alinhadas com a geometria. A estrela pintada é girada à parte para coincidir com a modelada.
- Correção aplicada por `tools/fix_rodas_uv.py` no `build/MilleniumV_BeamNG.blend` (prévia sem exportar: `-- --dry <pasta>`). **O `tools/export_model.py` não inclui essa mudança:** se ele for rodado de novo, rode o `fix_rodas_uv.py` depois.
- Backup do estado anterior: `backup_antes_rodas_uv_2026-10-12/`.

## Alterações de 12/10/2026 — retrovisores

Sintoma: com "Espelhos detalhados" ligado, nenhum espelho refletia a cena. Os laterais mostravam um degradê cinza e o interno ficava preto.

- **Material do vidro** (`mirror_mi5_058`): tinha rugosidade 0,15. O BeamNG lê a imagem do espelho num nível de mipmap que depende da rugosidade, e 0,15 já borrava tudo numa cor lisa. Agora o material segue o `mirror_F` do jogo: metálico, rugosidade 0, cor branca, translúcido sem mistura (`translucentBlendOp: None`) e de face única.
- **Mira:** no 0.39 a direção do reflexo vem das normais da malha do vidro, e as do OMSI eram planas, feitas para uma textura de reflexo falsa. O espelho esquerdo olhava para o chão, 19–31° para fora, e o direito olhava para dentro do ônibus. As normais foram refeitas como espelhos convexos, apontados a partir do olho do motorista (câmera "dash", 0,69 / −4,88 / 2,17):

| Vidro | Centro da vista | Raio convexo |
|---|---|---|
| Esquerdo principal | 9° para fora, 5° para baixo | 1,5 m |
| Esquerdo inferior (grande-angular) | 18° para fora, 15° para baixo | 0,5 m |
| Direito principal | 8° para fora, 4° para baixo | 1,0 m |
| Direito inferior (grande-angular) | 20° para fora, 18° para baixo | 0,5 m |
| Interno | 2° para a esquerda, 8° para baixo | 1,2 m |
| Salão (no teto, perto da porta) | 2,5° para a esquerda, 15° para baixo | 0,8 m |

- **Câmeras:** o espelho interno e o do salão eram uma malha só, com a câmera no meio dos dois, e parte da imagem saía da área capturada e ficava preta. O do salão virou a malha `mi5_reflexion3`, com câmera própria, e agora são 4 câmeras (eram 3): esquerda, direita, interno e salão. Em cada lado, o vidro principal e o inferior dividem a câmera, porque ficam a 17 cm um do outro. Cada câmera fica 2 cm à frente do vidro e acompanha os nós da carroceria junto do espelho (`sp1ll`, `sp1rr`, `fp4`, `fp4r`), em vez do chassi perto do eixo dianteiro (`fm3r`). Com isso, o "Ajustar espelhos" também vira a cabeça do motorista para o espelho certo.
- **Desempenho:** cada câmera de espelho renderiza a cena de novo, ~0,7 ms por quadro com textura de 512 px no smallgrid, e mais numa cidade. Se o FPS cair, reduza a distância, o detalhe ou a textura dos espelhos nas opções gráficas, ou remova o espelho do salão (a entrada `mi5_reflexion3` da seção `mirrors` da peça `mi5_o500u_body`).
- **Testado no jogo** (0.39.4, smallgrid com uma picape, um sedã e um hatch atrás, e West Coast USA): os quatro espelhos refletem a cena. Nos laterais, a lateral do ônibus aparece na borda interna; nos internos aparece o salão. Nenhuma área preta.
- A malha foi corrigida por `tools/fix_espelhos.py` no `build/MilleniumV_BeamNG.blend`, que também atualiza o `build/model_manifest.json` (teste sem salvar: `-- --out <pasta>`). **O `tools/export_model.py` não inclui essa mudança:** se ele for rodado de novo, rode o `fix_espelhos.py` depois. No JBeam mudaram as seções `flexbodies` e `mirrors` da peça `mi5_o500u_body`; o script imprime a posição da câmera e o `baseRotationGlobal` de cada espelho.
- Backup do estado anterior: `backup_antes_espelhos_2026-10-12/`.

## Alterações de 12–13/10/2026 — configuração Volvo (D7E, som de "aspirador", emblemas)

> **Substituída em 24/10/2026** pela Volvo B250RLE (motor D8C e som novo; ver a seção de 24/10). O motor D7E, o controlador `mi5_turbo_aspirador.lua`, o `volvo_turbo_aspirador.ogg` e o `gen_aspirador_sound.py` saíram do mod (cópias em `backup_antes_b250rle_2026-10-24/`). Os emblemas continuam como descritos aqui, com "B250RLE" no lugar de "B290R".

- **Configuração "Volvo B290R - D7E 290 cv (A)"** (`volvo.pc`): igual à Urbano (A), mas com motor, turbo e emblemas Volvo. As outras configurações não mudaram.
- **Motor Volvo D7E 7,1 L** (`mi5_o500u_engine_volvo_d7e`):
  - Medido no jogo: 1.206 Nm entre 1.100 e 1.650 rpm e 287 hp (213 kW, 290 cv) a 2.155 rpm.
  - Os valores de fábrica do B7R/B290R são 1.200 Nm de 1.050 a 1.650 rpm e 213 kW a 2.100 rpm. O OM 926 entrega 1.106 Nm e 286 hp.
  - O bloco do motor (nós e vigas) e a física do turbo são os mesmos do OM 926.
  - O som do motor é o mesmo áudio de ônibus I6 diesel, porém mais seco e menos grave.
- **Som de aspirador** (controlador `lua/controller/mi5_turbo_aspirador.lua`, no turbo `mi5_o500u_turbo_volvo_d7e`):
  - Toca `sounds/volvo_turbo_aspirador.ogg` na tomada de ar (nó `in0`). O som é principalmente sopro de ar (ruído de 250 Hz a 7 kHz com ressonâncias de duto), com um assobio suave em 2,8 kHz por cima.
  - **Acompanha a rotação do motor**: o tom sobe em cada marcha e cai a cada troca. O volume é baixo em marcha lenta e cresce com a rotação e a carga. Ao desligar o motor, some.
  - O assobio de turbo do jogo é o mesmo de ônibus do OM 926, só que bem baixo.
- **Histórico do som:** a primeira versão (12/10) seguia a rotação da turbina. Ela ficava cheia e parada durante toda a aceleração, então o som soava constante, e a série harmônica de 400 Hz dava cara de furadeira.
- **Volume:** Configuração do veículo → Tuning → Engine → "Som de aspirador (Volvo)", de 0 a 200%.
- **Emblemas Volvo** (peça `mi5_o500u_marca_volvo`, slot "Emblemas e volante", dentro do motor Volvo). Usa o sistema de skins do BeamNG: os materiais `<material>.skin_marca.volvo` de `volvo.materials.json` substituem os originais só nessa configuração. O que muda:
  - **Volante:** a estrela do cubo vira o símbolo Volvo com "VOLVO" (`textures/volante_mi5_volvo.color.png`).
  - **Traseira:** "Mercedes-Benz" vira "VOLVO" e o selo "BLUETEC 5" vira "B290R". A plaquinha "Mercedes-Benz do Brasil" vira Volvo do Brasil (`textures/Millennium_Base_volvo.color.png`).
  - **Plaqueta do chassi:** passa a ser da Volvo do Brasil, com Curitiba, modelo B290R / 4x2 e chassi 9BV… (`textures/Plaquetas_chassi_volvo.color.png`).
  - **Letreiro traseiro:** "O 500 U" vira "B290R". Os letreiros originais (material `mi5_mat_066`) ficam invisíveis, e a peça de emblemas mostra as malhas de `mi5_volvo_letreiro.dae`. A da frente continua "MILLENIUM V".
  - **Miniatura:** `volvo.png` é uma captura do jogo.
- **Para repintar à mão:** edite os três `textures/*_volvo.color.png`. As originais da Mercedes não mudam. O `gen_volvo_texturas.py` só sobrescreve esses arquivos com `--force`.
- **Scripts** (em `tools/`; todos gravam em `vehicles/` e em `mod/`):
  - `gen_volvo_jbeam.py` gera `mi5_o500u_volvo.jbeam`, copiando o motor e o turbo do `mi5_o500u.jbeam`. Rode de novo se o motor, o turbo ou os letreiros do OM 926 forem editados. O `mi5_o500u.jbeam` principal não foi alterado.
  - `gen_aspirador_sound.py` gera o som. Precisa do Python com numpy (o do Blender serve) e do ffmpeg. Com `--preview`, grava `build/previa_aspirador_volvo.wav`: 25 s de marcha lenta, arrancada com trocas, alívio e desligamento.
  - `gen_volvo_texturas.py` gera as texturas e o `volvo.materials.json`. Precisa de numpy, ffmpeg e das fontes do Windows.
  - `gen_volvo_letreiro.py` gera `mi5_volvo_letreiro.dae`. Roda no Blender 4.5, porque o exportador COLLADA saiu do Blender 5.
- **Testado no jogo** (0.39.4, smallgrid): motor, turbo e som rodando (arrancada com três trocas, sem erros no log). O volante, a traseira e os letreiros foram conferidos em capturas de tela. A plaqueta do chassi foi conferida só na textura, não no jogo. A Urbano (A) continua com volante, escrita e letreiro Mercedes.

## Alterações de 13/10/2026 — sistemas estilo Capsule (ar-condicionado, limpadores, letreiro de LED, cabine)

Inspirado no mod Capsule (CYCJoseph), mas feito em cima do que o 3D do Millenium V já tinha: o painel Valeo do ar no teto, os limpadores pantográficos, o Mobitec ICU402, os LEDs do multiplex, as faixas "PARADA SOLICITADA", as três seções de luz do salão, as luzes sobre as portas e o ventilador do motorista. Quatro peças novas aparecem na carroceria. Todas já vêm instaladas nas três configurações e podem ser trocadas ou removidas no seletor de peças.

- **Ar-condicionado Valeo** (peça "Ar-condicionado"):
  - Painel no teto sobre o motorista com display próprio: temperatura desejada (17 a 27 °C), ventilação AUTO ou 1 a 4, "Gelar" (compressor) e recirculação. As escolhas ficam salvas entre as sessões, como no Capsule.
  - A temperatura da cabine é simulada: entra calor pela carroceria, pelas portas abertas, pelo sol e pelos passageiros, e o evaporador tira. O ônibus nasce "abafado" (temperatura externa + 6 °C).
  - O compressor liga e desliga por termostato, com tempo mínimo ligado e desligado. Faz o clique da embreagem, **tira ~50–70 N·m do motor** e sobe a marcha lenta para 720 rpm. Medido no jogo: atrito do motor de 30 para 96 N·m com o compressor acoplado; a cabine esfria ~1,7 °C/min em marcha lenta.
  - Som da unidade de teto do lado de fora e do ar saindo nas grelhas do lado de dentro.
  - Tuning → Ar-condicionado: capacidade (kW), carga do compressor (N·m) e **temperatura externa** (0 = a do mapa; por exemplo 33 para simular verão em São Paulo num mapa frio).
- **Limpadores pantográficos** (peça "Limpadores de para-brisa"): os braços e palhetas originais do modelo agora se movem. Cada par de braços gira no próprio eixo e a palheta desce e sobe em arco sem girar, como num pantográfico de verdade. Modos desligado, intermitente, baixa e alta; segurando a tecla de passada ele limpa enquanto ela estiver apertada.
- **Letreiro de LED Mobitec** (peça "Letreiro de destino"):
  - Frente com 160 × 20 pontos âmbar: número da linha em tamanho duplo e destino, alternando com as mensagens "via" a cada 3,5 s. Traseira com o número da linha grande. À noite os LEDs brilham sem estourar.
  - O controlador ICU402 sobre o motorista mostra a linha atual e, ao navegar, a linha escolhida ("OK = CONFIRMA"). A linha é aplicada no OK ou depois de 2 s sem mexer.
  - As linhas ficam em `vehicles/mi5_o500u/letreiro/linhas.json` (número, destino, mensagens e cor: âmbar, branco, verde ou vermelho). Para editar sem mexer no mod, copie o arquivo para `settings/mi5_o500u/linhas.json` na pasta do usuário; essa cópia tem prioridade.
  - As rotas de ônibus do próprio jogo também aparecem no letreiro ("ROTA DO JOGO" no ICU).
  - A opção "Letreiro fixo" na mesma peça volta aos textos antigos (MILLENIUM V / O 500 U, ou B250RLE na Volvo).
- **Comandos e iluminação da cabine** (peça "Comandos e iluminacao da cabine"):
  - Luz do salão em três circuitos (frente, meio e fundo), com a piscada das lâmpadas fluorescentes ao acender e luz de verdade dentro do ônibus. A luz do motorista é separada. As lâmpadas sobre as portas acendem com as portas abertas.
  - Parada solicitada: campainha "plim-plom", as faixas "PARADA SOLICITADA" do teto acendem em LED vermelho, junto com o LED do multiplex. Abrir as portas atende o pedido. Com a carga de passageiros (configuração com lastro), eles pedem parada sozinhos de vez em quando. Tuning → Cabine permite "nunca" ou "sempre".
  - Bip de fechamento de portas.
  - Ventilador do motorista com a hélice girando, em duas velocidades.
  - LEDs do multiplex: parada (vermelho), alerta (pisca-alerta), letreiro e ar ligados (verdes), desembarque (portas abertas) e cadeirante (ajoelhamento).
  - O monitor branco sobre o painel virou um **monitor de bordo**: linha, destino, velocidade, portas, parada solicitada, ar, diesel, bateria e mensagens da "central". A telinha do multiplex mostra bateria, horário, portas, luzes e temperatura interna.
  - Limitador de velocidade opcional (Tuning → Cabine; 0 = desligado).
- **Painel digital (FIS) refeito:** tela de partida com a marca (Mercedes-Benz / O 500 U ou Volvo / B250RLE), relógio, temperatura externa, velocidade, marcha, estágio do retarder, ar-condicionado, linha e avisos por prioridade (portas abertas, freio de estacionamento, pressão de ar baixa, reserva, parada solicitada, ajoelhamento), alternando com hodômetro e viagem.
- **Botões clicáveis** (modo de interação do BeamNG, como no Capsule): os botões do painel Valeo, a tela do ar (liga/desliga), as teclas do multiplex (luzes do salão, luz do motorista, limpador, letreiro, ventilador, cancelar parada), o pisca-alerta, os botões de suspensão e de portas, as setas/OK/X do ICU402, o próprio ventilador e os 13 botões de parada nos balaústres.
- **Menu radial** (Funções do veículo): ar-condicionado, luz do salão, limpador, parada solicitada, ventilador e próxima linha.

| Tecla (nome no BeamNG) | Em teclado ABNT2 | Função |
|---|---|---|
| Shift + ; | Shift + Ç | Liga/desliga o ar-condicionado |
| ; e ' | Ç e ~ | Ventilação − e + |
| Ctrl + ; e Ctrl + ' | Ctrl + Ç e Ctrl + ~ | Temperatura − e + |
| Alt + ; | Alt + Ç | Gelar (compressor) |
| Alt + ' | Alt + ~ | Recirculação |
| Y | Y | Luz do salão (todas) |
| Shift + Y | Shift + Y | Luz do motorista |
| U | U | Parada solicitada (campainha) |
| Shift + U | Shift + U | Cancelar parada |
| I | I | Ventilador do motorista |
| Shift + \ | Shift + ] | Limpador: próximo modo |
| \ (segurar) | ] (segurar) | Limpador: passada |
| ] e [ | [ e ´ | Próxima e anterior linha do letreiro |
| Shift + ] | Shift + [ | Liga/desliga o letreiro |

As teclas seguem a posição física do teclado americano. Se alguma não cair bem, troque em **Opções → Controles → Específicos do veículo**.

- **Como foi feito:**
  - `tools/fix_recursos_cabine.py` (Blender 4.5, no `build/MilleniumV_BeamNG.blend`) separa do `mi5_body` os braços e palhetas dos limpadores e a hélice do ventilador como props, cria as telas (letreiros, ICU402, display do ar, monitor, multiplex) e dá material próprio às luzes, LEDs e faixas de parada. O `mi5_body` não perde nem ganha faces: as peças que agora se movem ficam com o material invisível `mi5_invisivel`, como no letreiro da Volvo, e as normais do casco não mudam. Rodar de novo dá o mesmo DAE. O script grava o DAE em `vehicles/` e `mod/` e os pivôs e posições em `build/recursos_cabine.json`. **O `tools/export_model.py` não inclui essa mudança:** depois dele, rode `fix_rodas_uv.py`, `fix_espelhos.py`, `fix_volante_uv.py` e este.
  - `tools/gen_recursos.py` (Python com numpy e ffmpeg) gera `mi5_o500u_recursos.jbeam`, `recursos.materials.json`, a textura `parada_solicitada.color.png` e os sons sintetizados. Na primeira execução precisou de `--capsule <pasta vehicles/capsule>` para copiar os sons do Capsule; os arquivos já estão no mod, então o Capsule não precisa estar instalado.
  - Controladores novos em `lua/controller/`: `mi5_arcondicionado.lua`, `mi5_limpadores.lua`, `mi5_letreiro.lua` e `mi5_cabine.lua`; `mi5_instruments.lua` ganhou o FIS. As telas são páginas HTML em `display/`.
  - Detalhes medidos no jogo que valem para outros mods: a translação de um prop é aplicada no sistema dos nós `idRef/idX/idY` (Z = Y × X, que aqui aponta para baixo), mesmo com `baseRotationGlobal`; um prop sem `baseRotationGlobal` herda a orientação desses nós; material emissivo sem `emissiveMap` brilha como um painel branco à noite; com botões clicáveis o jogo só mantém os atalhos listados em `actionsEnabled`, por isso todas as ações do ônibus estão listadas nas peças novas.
- **Testado no jogo** (0.39.4, smallgrid, de dia e de noite):
  - As três configurações nascem sem erros e estáveis.
  - Letreiros, ICU402, display do ar, monitor, multiplex e FIS (Mercedes e Volvo) conferidos em capturas.
  - Limpadores conferidos parados a 0°, 34° e 45° e em movimento.
  - Compressor, carga no motor e marcha lenta medidos.
  - Troca de linha, portas, parada solicitada (manual e dos passageiros, com o ônibus lotado a 80 km/h) e os 32 atalhos do ônibus funcionando.
  - Os sons foram verificados só no log (sem erros), não ouvidos.
- O `tools/validate_mod.py` agora lê todos os `*.jbeam` e `*.materials.json` da pasta, como o jogo faz.
- Backup do estado anterior: `backup_antes_recursos_capsule_2026-10-13/`.

## Alterações de 15/10/2026 — portas e colisão das paredes

As portas físicas eram as do Wentward, do tipo "plug" (folha que sai para fora e desliza). A traseira direita ficava no meio do ônibus (y 0,4–1,5), entre janelas do 3D. A porta traseira do 3D, atrás do eixo, e as duas portas esquerdas (BRT) eram parede sólida. As folhas 3D eram props girando presos ao chassi dianteiro, sem colisão. O sinal do giro estava trocado, porque o eixo Z local dos props aponta para baixo, então elas abriam 90° **para fora** e pareciam voar para longe do ônibus.

- **Portas de coluna giratória, como as do Millenium:** cada folha gira 90° **para dentro** em torno do pivô do modelo OMSI (6 cm para dentro do batente). Elas estão nas 4 posições do 3D: dianteira direita, traseira direita (atrás do eixo) e as duas esquerdas (nova peça "Left Side Doors (BRT)", que pode ser removida no menu de peças). Cada folha tem nós e triângulos de colisão próprios e é girada por um `torsionHydro` ligado ao `doorLever`.
- **Folhas 3D presas às físicas:** os props das folhas agora usam os nós da própria folha como referência. Abrem e fecham junto com a colisão e não saem mais voando. Se uma folha for arrancada numa batida, a malha dela vai junto.
- **Paredes:** o vão antigo do Wentward no lado direito foi fechado com parede e janela, espelhando o lado esquerdo. Foram abertos os vãos da porta traseira direita e das duas esquerdas. As colunas da parede foram para os batentes do 3D, e faixas de batente fecham a fresta entre a parede e as folhas. As vigas estruturais que atravessam os vãos foram mantidas, então a rigidez da carroceria não mudou.
- **Obstáculos invisíveis removidos:** bancos do Wentward que ficavam dentro dos vãos (`se1l`, `se2l`, `se5l`, `se8r`), sem malha no 3D, e a divisória `stc8l`. Os bancos `se3l` e `se6l` andaram 12 e 15 cm. A tampa de acesso do motor do lado direito (`accessdoor_RR`) agora começa atrás da porta traseira, onde fica a grade no 3D.
- **Tempo e intertravamento:** as portas levam ~1,3 s para abrir ou fechar (antes 0,5 s). O intertravamento (freio e acelerador limitado) só libera com as folhas totalmente fechadas. O chiado pneumático, o consumo de ar e o "toc" de fim de curso foram mantidos.
- **Testado no jogo:** as 8 folhas abrem exatamente 90° para dentro e voltam ao lugar. Foram 9 ciclos de abrir/fechar, aceleração, curva fechada e frenagem forte sem nenhuma viga quebrada nem instabilidade. Uma picape lançada em baixa velocidade contra a porta traseira parou nela, e as folhas continuaram fixas.
- **Ainda simplificado:** as quatro portas abrem juntas, com a mesma tecla. As folhas físicas começam 6–14 cm acima da soleira, para não varrer o degrau e o tanque. O degrau 3D da porta traseira atravessa a parte de baixo da folha 3D no giro, porque é só visual.
- Script reproduzível: `tools/colisao/portas.py`, que deve rodar sobre o JBeam anterior. Backup: `backup_antes_portas_2026-10-15/` (`mi5_o500u.jbeam` e `bus.lua`).

## Alterações de 17/10/2026 — portas sem tremer

As folhas das portas tremiam. Abertas, ficavam balançando sem parar cerca de ±0,6° (uns 8 mm na borda). Fechadas, cediam com a vibração do motor e da rua. A mola que segura cada folha no eixo (`torsionHydro`) era mole demais (6000 Nm/rad) e quase sem amortecimento. Além disso, a folha 3D usava a borda da folha como referência, então qualquer vibração vertical da borda balançava o topo da porta.

- Mola do eixo 20× mais rígida (120.000 Nm/rad), com amortecimento proporcional (500). As vigas da folha também ganharam amortecimento (60 → 250).
- A folha 3D agora se orienta pelo eixo da dobradiça, que é longo e preso à carroceria, e não pela borda da folha.
- Medido no jogo, em marcha lenta:
  - portas abertas: antes oscilavam de 89,4° a 90,6° sem parar, agora ficam paradas em 90° ±0,015°;
  - abertura: suave e linear, sem passar do ponto;
  - fechadas, andando, em curva e em frenagem forte: no máximo 0,05° de folga.
- Testado junto com o comando separado das portas esquerdas. Script: `tools/colisao/portas_rigidez.py`, que só mexe nas peças de porta e pode rodar de novo. Backup: `backup_antes_portas_rigidez_2026-10-17/`.

- **Atualização (17/10, depois):** as folhas 3D ainda balançavam visivelmente ao abrir e com o ônibus em movimento. Agora elas não seguem mais os nós da folha física: giram presas aos nós fixos do batente, comandadas pela alavanca suavizada (`doorLever` ou `doorLeverL`), então não herdam nenhuma vibração. A folha física acompanha a mesma alavanca e continua alinhada com a malha. A pedido, as portas agora abrem **para fora**, como no ônibus real. Script: `tools/colisao/portas_visual.py`. Backup: `backup_antes_portas_visual_2026-10-17/`. Se uma folha for arrancada numa batida, a malha dela continua no lugar.

## Alterações de 17/10/2026 — portas esquerdas (BRT) com comando próprio

Antes, as quatro portas abriam juntas na tecla O. Num ônibus urbano, as portas do lado esquerdo só são usadas nas estações de corredor BRT, no canteiro central. Agora cada lado tem o seu comando.

- **O** abre e fecha só as duas portas do lado direito. **Shift + O** abre e fecha só as duas portas esquerdas. Os dois atalhos podem ser trocados em **Opções → Controles → Específicos do veículo** ("Abrir/fechar portas esquerdas (BRT)"). O menu radial também ganhou o item **Portas esquerdas (BRT)**.
- **Circuito de ar próprio:** as portas esquerdas têm seus próprios grupos pneumáticos (`leftFrontDoors` e `leftRearDoors`). Abrir um lado não descarrega o ar do outro, e o chiado sai em cima de cada porta esquerda.
- **Intertravamento:** o freio fica aplicado e o acelerador limitado enquanto qualquer porta, de qualquer lado, estiver aberta ou ainda fechando. Com o ônibus andando acima de ~7 km/h, as duas teclas são ignoradas.
- **Cigarra de fechamento:** ao fechar as portas esquerdas, o bip toca junto delas.
- **Botão no painel:** o seletor de portas do modelo OMSI, à esquerda do motorista, virou o botão clicável "Portas esquerdas (BRT)", e os dois botões de porta do painel agora dizem "Portas (lado direito)". Atenção: na versão 0.39.4 do jogo, os botões clicáveis do painel que chamam comandos do próprio ônibus (portas, luzes, ventilador, ar-condicionado…) registram "input action not found" e não fazem nada. O jogo só encontra esses comandos num arquivo `*.interaction.json` do veículo, e o mod ainda não tem um (resolvido em 24/10/2026, veja abaixo). O pisca-alerta funciona porque é um comando comum do jogo. As teclas e o menu radial funcionam normalmente.
- **Sem as portas esquerdas:** se a peça "Left Side Doors (BRT)" for removida no menu de peças, o Shift + O não faz nada e não trava o ônibus.
- **Testado no jogo (0.39.4):**
  - O e Shift + O abrem cada lado sozinho, e as 4 folhas de cada lado giram 90° para dentro e voltam a 0°.
  - O intertravamento segurou o ônibus com só o lado esquerdo aberto e enquanto o outro lado fechava, e soltou só com as 8 folhas fechadas.
  - Teclas ignoradas a 36 km/h.
  - Reset do veículo com as portas abertas: as folhas não abrem de novo sozinhas.
  - 5 ciclos seguidos, curvas e frenagem forte: nenhuma viga quebrada e nenhuma instabilidade.
- Arquivos: `bus.lua` (`toggleDoorsLeft`, alavanca `doorLeverL`), `mi5_cabine.lua` (cigarra da esquerda), `input_actions.json`, `inputmaps/keyboard.json` e `tools/gen_recursos.py` (botão e `actionsEnabled`). Para o JBeam, o script `tools/colisao/portas_esquerdas.py` muda as entradas dos `torsionHydros` e props das folhas esquerdas e os grupos de ar. Ele pode rodar de novo. Backup: `backup_antes_portas_esquerdas_2026-10-17/`.

## Alterações de 17–18/10/2026 — versão articulada (O 500 UA)

Nova configuração **O 500 UA - Articulado 18,5 m (A)**, no mesmo veículo. Ela não muda nada nas configurações do rígido.

- **Proporções:** seguem o Millennium V articulado do arquivo de edição do LC3D.
  - Eixo intermediário a 5,58 m do dianteiro e eixo traseiro a 6,23 m do intermediário.
  - Junta giratória a 2,32 m atrás do eixo intermediário.
  - 18,3 m de comprimento total.
- **Portas:**
  - Direita: 3 portas — a dianteira, a 2 antes do eixo intermediário e a 3 logo depois da articulação.
  - Esquerda: 3 portas BRT — L1, L2 logo depois da articulação e L3 atrás do eixo traseiro.
  - O abre as portas da direita e Shift + O as da esquerda, como no rígido.
- **Carroceria:** feita com os próprios painéis do Millenium V rígido, com as mesmas texturas e sistemas (painel, letreiros de LED, ar-condicionado, limpadores, cabine).
  - As emendas ficam nos montantes ou no meio das janelas.
  - A faixa das janelas e a parede de baixo são montadas separadamente, para as janelas seguirem o desenho do articulado sem tirar as caixas de roda do lugar.
  - Os quadros das extremidades são peças novas; o fole e o piso giratório vêm do LC3D desde 21/10 (ver abaixo).
  - A traseira tem o letreiro "O 500 UA" e um segundo ar-condicionado.
- **Junta:**
  - Gira até ±50° e inclina ±9°.
  - Tem dois amortecedores hidráulicos controlados pelo ATC (`lua/controller/mi5_articulacao.lua`). O ATC amortece a junta conforme a velocidade e perto do batente e corta o acelerador, com bip, quando o motor traseiro (pusher) empurraria a junta além do limite.
  - Ajustes em Tuning → Articulacao.
- **Motor:** OM 457 LA, com 1.616 Nm a 1.233 rpm e 358 cv. É uma peça nova, que também aparece como opção no rígido.
- **Eixo intermediário:** cópia do eixo traseiro sem tração, com rodas duplas. A suspensão a ar dele acompanha a traseira: altura, ajoelhar e elevar.
- **Testado no jogo (0.39.4):**
  - Massa vazia de 16,8 t.
  - 0–50 km/h em 10,3 s.
  - Curvas fortes a 48 km/h e esterço total para os dois lados (junta até 52°).
  - Troca de faixa a 27 km/h sem a traseira chicotear.
  - Frenagem forte e ré a 18 km/h.
  - As 6 portas abrem e fecham.
  - Nenhuma viga quebrada e nenhuma instabilidade.
- **Desvio em reta (raio de ~3,5 km em 18/10): corrigido em 01/11/2026 para quem dirige com gamepad ou teclado.**
  - **Causa:** não era a junta nem os eixos clonados, que estão simétricos. Era a assistência do jogo (estabilização da direção, em `lua/vehicle/input.lua`), que só age em gamepad e teclado. Ela esterça conforme a velocidade lateral medida nos nós de referência, logo atrás do para-choque dianteiro.
    - O nivelamento das bolsas tem zona morta de 5 mm e deixa ~3 mm de diferença entre os lados. Isso inclina o ônibus ~0,07°, e essa inclinação faz os eixos esterçarem um pouco.
    - Com outros vieses pequenos, isso dá ~0,1° de ângulo de deriva. A assistência lê esse ângulo como derrapagem e esterça para o mesmo lado, multiplicando o efeito por 1,5.
    - O JBeam de 21/10, medido hoje com o filtro de gamepad, dá 3,4 km, o que confere com os 3,5 km de 18/10.
  - **Correção:** `STEER_STABILIZATION = False` em `tools/articulado/gen_art_jbeam.py` grava `steeringAutocenterEnabled: false` na direção do articulado e desliga essa assistência só neste veículo. O rígido não mudou.
  - **Resultado em reta com gamepad (smallgrid):**

    | Teste | Antes | Depois |
    |---|---|---|
    | 40 km/h, vazio | – | 29 km |
    | 50 km/h, vazio | 4,7 km (sempre para a direita) | 23 km |
    | 60 km/h, vazio | – | 108 km |
    | 50 km/h, 90 passageiros | – | 323 km |
    | 50 km/h, 140 passageiros | – | 17 km |
    | Largada com acelerador todo, desvio em 600 m | – | 6 m |

    Em entrada direta (volante), o raio já ficava em 27–41 km e continua igual.
  - **Efeito no comando:** no gamepad, a mesma posição do direcional agora vira menos a 50 km/h. Na curva de teste, a velocidade de guinada caiu de 0,112 para 0,072 rad/s (−36%). Em baixa velocidade quase não muda. A troca de faixa a 40 km/h ficou mais calma (junta com pico de 5,0° em vez de 7,2°). No teclado, o volante agora também volta ao centro com o ônibus parado. Para voltar ao comportamento anterior, use `STEER_STABILIZATION = None` e rode o gerador de novo.
  - **Conferido depois da correção:** círculo a 25 km/h (junta a 18,8°), esterço total a 12 km/h para os dois lados (junta a 44,3° e 45,9°, abaixo dos 46° do alarme), troca de faixa a 40 km/h e as 6 portas (as 12 folhas abrem a 90° e fecham). Nenhuma viga quebrada.
- **A conferir:**
  - Depois de uma curva, com o direcional já solto, sobra um desvio pequeno para o lado contrário: raio de ~4,7 km por pelo menos 48 s, ou ~10 m de lado em 300 m, até o motorista corrigir. Antes da correção eram 8,2 km depois de curva à direita e 2,6 km depois de curva à esquerda. As rodas dianteiras ficam ±0,05° fora do centro com o comando em zero. O rígido faz o mesmo em escala menor (~10 km). A causa ainda não foi identificada.
  - Os botões clicáveis do painel continuam com a limitação do jogo descrita acima.
- **Arquivos gerados** (não edite à mão; rode de novo depois de mexer no rígido):
  - `vehicles/mi5_o500u/mi5_o500ua.dae`, `articulado.materials.json` e `textures/lc3d/` vêm de `tools/articulado/gen_art_3d.py` (com `lc3d_interior.py`), no Blender 4.5. `-- --dry <pasta>` só renderiza prévias, inclusive vistas de dentro do salão.
  - `vehicles/mi5_o500u/mi5_o500ua.jbeam` vem de `tools/articulado/gen_art_jbeam.py`.
  - As medidas ficam em `tools/articulado/art_layout.py`.

## Alterações de 21/10/2026 — articulado: interior do LC3D, junta, suspensão e direção

- **Interior:** o salão de passageiros agora é o do Millennium V articulado do LC3D (arquivo de edição na pasta do mod).
  - Vêm do LC3D: piso de madeira, caixas de roda, bancos (vermelhos e preferenciais amarelos), balaústres, catraca com cobrador, divisórias de vidro e, na articulação, o piso giratório, o fole externo e interno, os quadros internos e o balaústre do giro.
  - Continuam do rígido: carroceria externa, paredes com revestimento, teto (com as luzes do salão e os letreiros internos do sistema da cabine), cabine do motorista e área da porta dianteira. O piso da porta dianteira passou a usar a mesma madeira.
  - O modelo do LC3D estava 16,5 cm mais baixo que a carroceria; foi elevado para piso e teto coincidirem.
  - O tanque de combustível do rígido aparecia dentro do degrau da porta 3. Ele e as peças de chassi que atravessavam o piso baixo saíram do visual.
  - Texturas em `textures/lc3d/`, convertidas para tamanhos potência de 2 (o jogo recusa as outras).
- **Massa e eixo intermediário:** a seção traseira tinha o centro de massa atrás do eixo traseiro e a junta levantava a traseira da seção dianteira; o eixo intermediário ficava com 2,0 t e as rodas dele saíam do chão nas manobras.
  - Tanque de combustível na seção dianteira, segundo ar-condicionado no teto traseiro (300 kg), estrutura da junta mais pesada e 20% da massa da traseira (atrás de 10,8 m) levada para a frente da seção traseira.
  - Cargas por eixo vazio: 5,2 / 3,2 / 9,0 t (antes 5,4 / 2,0 / 9,3 t). Altura de rodagem igual à do rígido nos três eixos, sem inclinação lateral.
  - Amortecedores do eixo intermediário a 0,5× dos do eixo de tração (eram cópias deles, para ~7 t); traseiros a 1,5× (o eixo carrega ~9 t).
  - Não reduza o peso dos nós do eixo intermediário: as vigas dele (40–100 MN/m) ficam instáveis e o eixo se solta das rodas ao nascer.
- **Direção:** peça própria do articulado (`mi5_o500ua_steering_F`, selecionada em `articulado.pc`) com 82% do esterço do rígido. Com o entre-eixos de 5,58 m, o esterço total pedia mais de 51° na junta: ela ficava no batente, apitava e cortava o acelerador. Agora a junta assenta em ~44,5° no esterço total, sem alarme (raio externo ~12,7 m).
- **ATC:** sem mola de centragem (a junta real só amortece). Amortecimento de 25.000 + 9.000·v N·s/m por amortecedor (até 25 m/s), crescendo nos últimos 8° antes do batente, onde entra uma mola progressiva de amortecimento de batente.
- **Testado no jogo (0.39, smallgrid, vazio):**
  - Esterço total a 8 km/h: junta 44,6°, sem alarme (antes 51,2° no batente, com corte de aceleração).
  - Curva a 20 km/h com meio esterço: rolagem 1,8° (antes 2,0°).
  - Troca de faixa a 40 e a 60 km/h: junta volta ao centro em ~4 s, sem chicotear.
  - Pulso vertical: dianteira 1,15 Hz (ζ 0,30), traseira 0,72 Hz (ζ 0,21).
  - Frenagem forte de 50 km/h, reta a 50 km/h (desvio desprezível), portas abrindo e fechando, nenhuma viga quebrada.
- **A conferir:** arrancando com o acelerador todo, as rodas do eixo intermediário ainda saltam por ~1 s. É a rolagem causada pelo torque da caixa, passada pela junta, que é rígida em rolagem.

## Alterações de 24/10/2026 — articulado: traseira do vagão de trás e rodas de tração

- **Porta ausente:** o painel que fecha o lugar da porta traseira do rígido ainda tinha os batentes dela, e o contorno de porta ia do teto ao chão. Os batentes saíram.
- **Faixa preta sobre as caixas de roda (lado esquerdo):** a "lombada" branca sobre cada roda era cortada pela emenda entre a faixa das janelas e a parede de baixo e deixava cunhas brancas. Essa emenda agora acompanha a parede de baixo sobre as rodas.
- **Traseira direita, atrás do eixo de tração:** passou a ser a do Millennium V articulado do LC3D. Tem tampa de serviço no meio, tampa do motor no canto, lanternas laterais e a borda inferior subindo até a traseira, no lugar da grade do radiador e dos dois bagageiros do rígido.
  - Usa a pintura do próprio LC3D, recortada de `base mi5_o500ua.png` para `textures/lc3d/skin_traseira.png`, com o branco igualado ao da carroceria. O arquivo fica sem `.color` no nome, como o `Base_mi5_LFD.png` da carroceria; com `.color` o jogo o mostrava cinza ao lado dela.
  - A faixa preta, as janelas e a quina traseira continuam do rígido.
- **Rodas:** os três eixos do articulado usam as rodas do LC3D (pneus 295/80), cada um com seu aro: "roda dianteira" (`mi5_o500ua_wheel_F_steel`, selecionada em `articulado.pc`), "roda auxiliar" no eixo intermediário (`mi5_o500ua_wheel_M_steel`) e "roda de tração" (`mi5_o500ua_wheel_R_steel`, selecionada em `articulado.pc`).
- Gerado por `tools/articulado/gen_art_3d.py` (com o novo `lc3d_exterior.py`) e `gen_art_jbeam.py`. Conferido em renders do Blender, ainda não no jogo.
- Backup: `backup_antes_articulado_porta_skin_2026-10-24/` e `backup_antes_articulado_traseira_lc3d_2026-10-24/`.

## Alterações de 24/10/2026 — botões clicáveis do painel funcionando

- **O problema:** os botões clicáveis que chamam comandos do próprio ônibus (portas, ajoelhar, suspensão, luzes do salão e do motorista, ventilador, ar-condicionado, limpador, letreiro) não faziam nada e registravam "input action not found". O jogo só procura o comando de um botão em arquivos `*.interaction.json` do veículo, e o mod só tinha o `input_actions.json`.
- **A correção:** os 31 comandos do ônibus passaram para `vehicles/mi5_o500u/mi5_o500u.interaction.json` (formato `fileversion 2`), e o `input_actions.json` saiu do veículo. Se os dois arquivos tivessem os mesmos comandos, o jogo acusaria "Detected duplication of action". As teclas e o menu radial leem o arquivo novo do mesmo jeito.
- **Para mudar ou acrescentar um comando:** edite `tools/acoes_veiculo.json` e as listas `ACOES_ANTIGAS` / `ACOES_NOVAS` do `tools/gen_recursos.py`. Depois rode só `gen_recursos.jbeam()` e `gen_recursos.interacao()`, para não recodificar os sons. O script para com erro se a lista e o arquivo não baterem. Ele grava nas duas cópias, `vehicles/` e `mod/vehicles/`.
- **Conferido no jogo (0.40.3, instância de teste):**
  - os botões das portas direitas, das portas esquerdas (BRT), de ajoelhar, da luz do salão (frente) e do ventilador do motorista ligam e desligam;
  - a porta também abre pelo botão no articulado;
  - o "O" e o "Shift+O" continuam abrindo e fechando as portas;
  - todas as teclas do ônibus aparecem como utilizáveis;
  - no log não aparece mais "input action not found" nem "duplication".
- O clique foi simulado pela mesma função do jogo que o mouse chama (`core_vehicleTriggers.triggerEvent`), sem mirar a câmera no botão.
- `tools/package_mod.py` agora confere o `mi5_o500u.interaction.json` no zip, no lugar do `input_actions.json`.
- Backup: `backup_antes_interaction_2026-10-24/`.

## Alterações de 24/10/2026 — Volvo B250RLE (motor D8C 250; o som foi refeito em 25/10)

- **A configuração Volvo agora é a "Volvo B250RLE - D8C 250 cv (A)"** (`volvo.pc`, mesmo arquivo). Substitui a B290R/D7E.
- **Motor Volvo D8C 7,7 L** (`mi5_o500u_engine_volvo_d8c`, turbo `mi5_o500u_turbo_volvo_d8c`), pela ficha da Volvo (B8R/B250R Euro 5, common rail + SCR):
  - 950 Nm de 1.000 a 1.800 rpm e 184 kW (250 cv) de 1.900 a 2.200 rpm. O gerador calcula a curva no volante do mesmo jeito que antes; abaixo de 1.000 rpm segue a forma do OM 926 × 0,88.
  - Bloco, turbo (física), câmbio ZF EcoLife e retarder são os mesmos da Urbano.
- **Som (24/10):** zumbido sintético tocado por um controlador próprio. **Substituído em 25/10** (ver abaixo): soava alto e sem cara de motor. Cópia em `backup_antes_som_real_2026-10-25/`.
- **Emblemas:** o selo traseiro, a plaqueta do chassi, o letreiro traseiro fixo e a tela de partida do painel (FIS) dizem "B250RLE". O volante Volvo não mudou.
- **Scripts:**
  - `tools/gen_volvo_jbeam.py` gera o `mi5_o500u_volvo.jbeam` com o D8C.
  - `gen_volvo_texturas.py --force` e `gen_volvo_letreiro.py` (Blender 4.5) foram rodados de novo para o texto "B250RLE".
- Configs salvas por você com as peças `..._volvo_d7e` não acham mais o motor e caem no padrão; escolha o motor Volvo D8C de novo.
- Backup: `backup_antes_b250rle_2026-10-24/`.

## Alterações de 24/10/2026 — batentes progressivos e mais curso (altura mantida)

Sintoma: na altura normal o ônibus "batia seco" com facilidade. A altura de rodagem continua 10 cm (frente) e 9 cm (traseira) abaixo do modelo 3D, mas os batentes tinham ficado calculados para a altura de projeto. Sobravam 5,5 cm (frente) e 4,5 cm (traseira) de curso livre até uma única borracha rígida, e o batente duro vinha com 8,4 e 7,3 cm. A borracha traseira segurava só ~11 kN antes do batente duro de 20 MN/m, contra ~52 kN de carga estática por lado com o ônibus lotado.

- **Caixa de roda dianteira:** o "teto" de colisão (`fs17ll-fs17l-fs18l` e o espelhado) ficava 7 cm abaixo do para-lama 3D e era a primeira coisa que o pneu tocava. Ele virou `NONCOLLIDABLE`. As paredes da caixa de roda continuam colidindo.
- **Batente duro mais longe:** na frente passou de 8,4 para 11 cm a partir da altura de rodagem (o batente de reserva de 50 MN/m vai a 12,5 cm). Atrás passou de 7,3 para 9,3 cm (reserva a 11 cm). Nesse ponto o pneu ainda fica a ~1 cm das paredes de colisão.
- **Borracha progressiva em 3 estágios** (rigidez vertical somada por lado):

| | Entra a | 1º estágio | 2º estágio | 3º estágio | Batente duro |
|---|---|---|---|---|---|
| Frente | 5 cm | 250 kN/m | +600 a 7,5 cm | +1.500 a 9,5 cm | 11 cm |
| Traseira | 3,5 cm | 400 kN/m | +1.000 a 6 cm | +2.500 a 8 cm | 9,3 cm |

  Antes do batente duro, a borracha agora aguenta ~58 kN na frente e ~89 kN atrás. Isso é 4 a 9 vezes mais energia que a borracha antiga.
- **Medido no jogo** (smallgrid, lombadas de 15 cm, uma inteira e longa e outra curta só de um lado, a 30/45/60 km/h; quedas de 20 a 90 cm; ônibus lotado):
  - A frente nunca chegou nem no 1º estágio. A pancada que se sente quando a roda dianteira sobe na lombada é o pneu batendo na borda: com o amortecimento rápido pela metade, o pico ficou igual.
  - A traseira entra na borracha nas lombadas e sobra ~3 cm até o batente duro novo.
  - Na queda de 90 cm, o batente duro traseiro antigo segurava ~60 kN (é a batida seca); o novo não chega a encostar.
  - Spawn das 4 configs sem erro e sem instabilidade.
- Amortecedores e molas não mudaram.
- **Articulado** (regenerado em 25/10 com `tools/articulado/gen_art_jbeam.py`): recebeu tudo isso. O eixo do meio (clonado do traseiro) também, com as borrachas chamadas `batente_M*`. Antes de regenerar, conferi que o gerador reproduzia exatamente o articulado que estava no mod. Nos eixos do meio e de trás, o pneu fica a 1,1 cm da colisão no batente duro, como no rígido. Spawn ok; na queda de 90 cm nenhum batente duro encostou e nenhuma viga quebrou. Backup do articulado anterior: `backup_antes_batentes_2026-10-24/mi5_o500ua.jbeam`.
- Script: `tools/batentes_progressivos.py <backup> <saída>`. Ele calcula os batentes pela geometria dos nós; rode a partir do backup. Backup: `backup_antes_batentes_2026-10-24/`.

**25/10/2026 — a causa real do bate-seco na frente.** A frente continuava batendo seco, mais no articulado. O nó do centro do eixo dianteiro (`fax4`) fica 3–4 cm abaixo da "barriga" de colisão do chassi entre as longarinas, que forma um telhado de 4 triângulos com o pico em `fm4` (z 0,40). Isso vem da altura de rodagem baixa. Com ~4 cm de curso o eixo batia nesses triângulos, então as bolsas e as borrachas nunca chegavam a trabalhar. Por isso a frente não passava de 2–4 cm de compressão nem soltando o ônibus de 90 cm. No articulado, que roda ~0,5 cm mais baixo na frente, eram só 2–3 cm.
- Os 4 triângulos (`fm3l-fm3r-fm4r`, `fm4r-fm4l-fm3l`, `fm4l-fm4r-fm5r`, `fm5r-fm5l-fm4l`) viraram `NONCOLLIDABLE`. Com isso nenhum nó do eixo dianteiro encosta em triângulo nenhum até o batente duro, inclinando ±4°. O eixo traseiro já não encostava em nada.
- Medido no jogo (lotado e articulado; lombadas de 15 cm a 30/45 km/h; queda de 60 cm):

| | Curso usado na frente | Pico de aceleração na lombada longa |
|---|---|---|
| Antes | 2–4 cm (parando no chassi) | 25–30 m/s² |
| Agora | 6–9 cm (na borracha progressiva) | 19–23 m/s² |

  Ainda sobra 1,6 cm até o batente duro no pior caso (15 cm a 45 km/h, lotado). Nenhuma viga quebrou e as 4 configs dão spawn sem erro.
- Está no mesmo `tools/batentes_progressivos.py`. O articulado foi regenerado pelo `gen_art_jbeam.py`. Backup: `backup_antes_barriga_eixo_2026-10-25/`.

## Alterações de 25/10/2026 — B250RLE: som de motor de verdade e assobio do turbo

O som sintético de 24/10 ficou alto e sem cara de motor, sem o estouro do diesel e sem o turbo. Agora:

- **Motor:** voltou a ser som gravado do próprio jogo, escolhido por medição. Gravei no jogo, pela cabine, 7 sons de diesel de 6 cilindros e algumas misturas, medindo o nível com ponderação A (como o ouvido) e o "estouro", que é a pulsação de 0,8–5 kHz a cada explosão, em dB do total:
  - `I6D_bus_engine` (o som original do Volvo e da Urbano): estouro −13 dB em marcha lenta, timbre de motor antigo.
  - `i6dt_12800cc_stock_2014_01_mn` (diesel moderno 2014): −29 dB, praticamente sem estouro.
  - **Escolhido:** `I6D_3_engine` no motor + `i6dt_12800cc_stock_2014_01_mn_exh` (diesel moderno) no escape. Estouro de −24 dB em marcha lenta: ~10 dB abaixo do original, mas presente. As ordens 3, 4,5 e 6 do motor dominam; a 6 fica mais forte que no original.
- **Assobios** (controlador `lua/controller/mi5_turbo_d8c.lua`, loop `sounds/b250rle/turbo_assobio.ogg`, tom de 4,4 kHz no pitch 1):
  - Na gravação real aparecem tons de ~4,4 e ~7,4 kHz. O celular corta muito essa faixa; por isso eles tinham passado despercebidos na primeira análise.
  - O assobio de turbo do jogo foi desligado. O controlador toca dois assobios com o mesmo loop:
  - **Marcha lenta:** o tom segue a rotação do motor (~2,2 kHz a 600 rpm) e só aparece perto da marcha lenta. Ele some entre 100 e 400 rpm acima dela, e lembra o assobio do câmbio.
  - **Turbo:** o tom segue a rotação da turbina (4,4 kHz com a turbina cheia) e o volume segue o enchimento e o acelerador. Na arrancada o tom sobe enquanto a turbina enche e fica parado enquanto ela está na válvula de alívio. Ao aliviar, ele desce junto com a turbina.
  - **Histórico:** na primeira versão (25/10) um único assobio seguia a rotação do motor também acelerando; ficou alto e ruim.
  - Os sons de motor do jogo são abafados de jeito diferente dentro e fora do ônibus; uma fonte de som comum não. Por isso o controlador vê se a câmera está dentro da caixa do ônibus. Fora dela, os dois assobios tocam a 40 %. Dentro da cabine, o turbo cai a 22 % (−13 dB) e fica quase imperceptível, como no ônibus de verdade.
- **Medido no jogo** (smallgrid, arrancada da 1ª à 5ª):
  - Motor sem os assobios, comparado com a Urbano de fábrica: por fora, 0,6 dB abaixo em carga e 1,7 dB abaixo em marcha lenta; na cabine, ~4,6 dB abaixo em carga e ~2 dB abaixo em marcha lenta.
  - Assobio do turbo com a turbina cheia, nos padrões novos: ~35 dB abaixo do total na cabine e ~25 dB por fora.
  - Assobio de marcha lenta a 180 %: ~18 dB abaixo do total na cabine e ~21 dB por fora.
  - Nenhum erro no log.
- **Ajustes** (Configuração do veículo → Tuning → Engine):
  - "Volume do motor (Volvo D8C)": dB, de −15 a 0; padrão −5.
  - "Estouro do diesel (Volvo D8C)": ganho dos agudos do motor acima de 2,5 kHz, de −12 a +9 dB; padrão +3. Cada 1 dB a mais deixa o estouro 1 dB mais aparente.
  - "Assobio do turbo (Volvo D8C)": de 0 a 300 %; padrão 40 %.
  - "Assobio em marcha lenta (Volvo D8C)": de 0 a 300 %; padrão 180 %.
  - Esses dois padrões são os valores que você ajustou de ouvido no jogo.
- **Scripts:**
  - `tools/gen_volvo_jbeam.py` define os sons (`ENGINE_SAMPLE`, `EXHAUST_SAMPLE`), os padrões dos ajustes e o controlador do turbo.
  - `tools/gen_b250rle_turbo.py` gera o loop dos assobios.
  - `tools/som_teste/`: `cap.cs` grava só o áudio do processo do jogo; `mi5som.lua` faz o percurso automático e registra rpm, carga, marcha, turbo e relógio; `run.sh` é o roteiro; `metrics.py` mede nível A, estouro e ordens; `turbo.py` mede os assobios. A instância de teste precisa de `"AudioMuteOnWindowLoseFocus": false` no `settings.json`, senão fica muda atrás de outra janela.
- Saíram o `mi5_som_d8c.lua`, os 22 loops `d8c_*.ogg` e o `gen_b250rle_sound.py`. Cópias em `backup_antes_som_real_2026-10-25/`.

## Alterações de 01/11/2026 — quantidade e distribuição dos passageiros do articulado

A peça herdada do rígido dizia "60 passageiros - 4.200 kg", mas tinha 5.600 kg em 8 nós de 700 kg, todos no eixo central, a 1,15 m de altura, entre y −2,2 e 8,1. Não havia carga na frente, na junta nem atrás do eixo de tração. Continua sendo só massa, sem passageiros visíveis.

- **Lotação:** medida no interior do LC3D: 43 assentos e 17,8 m² de piso livre (a junta conta pela metade). A 6 pessoas/m², cabem 150.
- **Opções** (Configuração do veículo → Carga de passageiros). Os assentos enchem primeiro e o restante fica em pé, por igual:

| Peça | Passageiros | Lastro | Em pé | Eixos medidos no jogo (dianteiro / intermediário / tração) |
|---|---|---|---|---|
| (vazio) | 0 | 0 | — | 4,6 / 4,8 / 9,3 t |
| `mi5_o500ua_load_sentados` | 43 | 3.010 kg | 0 | 5,2 / 5,6 / 11,0 t |
| `mi5_o500ua_load` | 90 | 6.300 kg | 2,6/m² | 6,0 / 7,3 / 11,8 t |
| `mi5_o500ua_load_lotado` | 140 | 9.800 kg | 5,5/m² | 6,8 / 9,1 / 12,7 t |

- **Limite:** os eixos são de 7 / 10 / 12,5 t. Com 140, o eixo de tração fica 1% acima; com 150, ficaria em 12,8 t, por isso o máximo é 140.
- **Distribuição:** 15 fileiras, de logo atrás do motorista até o banco traseiro, cada uma com um nó à esquerda e outro à direita (x ±0,55). A altura segue o centro de massa de quem está sentado ou em pé, de 1,3 a 2,4 m, porque a plataforma traseira é alta. A massa da junta é dividida entre as duas seções.
- **Ar-condicionado:** o calor dos passageiros agora vem da massa do lastro (70 kg por pessoa), em qualquer peça de carga. O rígido continua contando 60.
- **Medido no jogo, com 140 passageiros, comparado com o vazio:**
  - A altura muda no máximo 1,3 cm: o nivelamento a ar segura a carga.
  - Lombada de 10 cm a 30/45 km/h: ponto mais baixo a 18,0/19,1 cm do chão (vazio: 19,2/19,1 cm). Nada raspa.
  - Troca de faixa a 40 km/h: rolagem de 5,5° (vazio: 4,0°); a junta volta a 0°.
  - Esterço total: junta em 45,3°, sem alarme do ATC, igual ao vazio.
  - Reta: sem puxar (raio acima de 30 km).
  - Freada total a 50 km/h: 19,9 m (vazio: 15,6 m).
- **Efeito de regenerar:** o `gen_art_jbeam.py` não rodava desde 25/10, então o articulado também recebeu o botão da trava do diferencial no teclado Multiplex (`mi5_bt_trava_dif`), criado no rígido em 31/10.
- Constantes `PAX_LEVELS` e `PAX_ROWS` em `tools/articulado/gen_art_jbeam.py`. Backup: `backup_antes_passageiros_articulado_2026-11-01/`.

## Alterações de 01/11/2026 — Volvo: rodas, volante e painel do Caio Millennium V Volvo B250RLE

Só a configuração Volvo muda; Urbano, Lotado e articulado continuam iguais. As peças vêm do mod de OMSI em `Caio Millennium V Volvo B250RLE/` (`BLENDER/Mill_V.blend`); os autores estão em `CREDITS.txt`.

- **Rodas:** peças `mi5_o500u_wheel_F_alcoa` e `mi5_o500u_wheel_R_alcoa`, cópias das de aço com as malhas Alcoa. A física e o raio do pneu não mudam.
- **Borracha:** a textura original traz luz pintada e dividia o material com o aro, então o pneu parecia pintado. Agora tem material fosco próprio (`mi5v_pneu`), cor sem a luz pintada e letras e sulcos em relevo (`Pneu_Volvo.color.png` e `.normal.png`). Ajustes: constantes `RUBBER`, `DETAIL_DEAD`, `DETAIL_GAIN` e `RELIEF` em `gen_volvo_caio.py`.
- **Volante e coluna:** ficam sobre o centro do volante antigo, com a inclinação do Caio (27°).
- **Mostrador:** no plano do mostrador antigo, com escala de 0,93. Na posição original, o relevo da cabine escondia a fileira de cima.
- **Ponteiros:** velocidade, rpm, turbo, temperatura, diesel e ar funcionam, e as luzes de aviso acendem.
- **Tela central:** `display/dashboard_volvo.html`, com os mesmos dados da anterior.
- **Interruptores:** decorativos, na face do painel esquerdo.
- **Mantidos do mi5:** pedais, manete e demais comandos.
- **Escondidos só no Volvo:** volante, ponteiros, mostrador e luzes antigos, a alavanca de seta e o adesivo do painel esquerdo, que ficaria atrás dos interruptores.

Regenerar, nesta ordem:

1. `blender -b --factory-startup --python tools/gen_volvo_caio.py` (com `-- --preview <pasta>`, só renderiza).
2. `python tools/fix_volvo_alavanca_dae.py`: rode de novo depois de `export_model.py`.
3. `python tools/gen_volvo_texturas.py`
4. `python tools/gen_volvo_jbeam.py`

Backup: `backup_antes_volvo_caio_2026-11-01/`. As peças de terceiros são para uso pessoal: para publicar o mod, é preciso pedir autorização aos autores.

## Alterações de 08/11/2026 — conversor de torque do rígido: giro sobe mais na saída

- No `mi5_o500u.jbeam`, a peça `mi5_o500u_converter` (rígido: Urbano, Lotado e Volvo) teve o `converterDiameter` reduzido de 0,44 para 0,41. No conversor do BeamNG, o torque que o rotor absorve é proporcional a D⁵·ω². Com um diâmetro menor, o motor precisa girar cerca de 19% mais para empurrar o mesmo torque. Multiplicação de torque, lockup e inércia não mudaram.
- O articulado continua igual: ganhou a peça `mi5_o500u_converter_ua` (valores antigos, diâmetro 0,44), escolhida no `articulado.pc`.
- Medido no smallgrid com acelerador no fundo saindo do zero, em rpm do motor:

| Config | Antes (≈1 s / 1,5 s) | Depois | 0–20 km/h antes → depois |
|---|---|---|---|
| Urbano | 1225 / 1276 | 1327 / 1460 | 3,19 s → 3,03 s |
| Lotado | — | 1328 / 1465 | 3,43 s |
| Volvo | — | 1242 / 1353 | 3,36 s |

- `parado` nas 4 configs: 0 vigas quebradas, nenhuma instabilidade.

## Alterações de 08/11/2026 — peças que se soltam junto com o 3D (retrovisores, portas, faróis, para-choques, vidros)

Antes, todo o 3D externo era uma malha só (`mi5_body`) presa aos nós da carroceria. As peças físicas que se soltam (retrovisores, para-choques) não tinham 3D próprio. Por isso, numa batida, só os pontos de colisão caíam. As portas tinham outro problema: quando a dobradiça quebrava, só a borda da folha caía e o 3D (que se apoia na coluna) ficava no lugar. Quando o quadro quebrava, a porta se desmanchava numa pilha de nós e o 3D sumia.

- **Retrovisores:** carcaça, braço e espelho de cada lado agora caem com a peça `mirror_L`/`mirror_R`. A câmera do espelho continua no lugar.
- **Para-choques:** o dianteiro (com placa e batentes) e o traseiro (com lanternas e refletores) caem com `bumper_F`/`bumper_R`.
- **Faróis:** carcaça, lente, DRL e moldura ficam presos ao para-choque dianteiro, que no Millennium V abraça os faróis, e caem junto com ele.
- **Portas (as 4 do rígido e as do articulado):** quebrar uma dobradiça solta o conjunto inteiro da porta (coluna, soleira e as duas folhas), que cai inteiro com o 3D. As vigas internas da porta saíram do grupo de quebra do quadro.
- **Vidros:** cada janela, o para-brisa (metades E/D) e os letreiros viraram malhas próprias. Quando as vigas daquela janela deformam, o vidro troca para o material trincado (`mi5_vidro_quebrado`, textura de vidro quebrado do citybus do jogo) e os adesivos daquela janela somem. Estoura só a janela atingida.

Testado no jogo isolado (smallgrid), quebrando as peças por comando:
- os retrovisores foram para o chão com o espelho;
- os para-choques caíram e o dianteiro levou os faróis;
- quebrar uma viga de dobradiça soltou 91/91 vigas do quadro da porta e a porta caiu inteira (distâncias internas preservadas: 2,47 m e 2,28 m);
- o para-brisa ficou trincado;
- urbano, lotado, Volvo e articulado nascem com 0 vigas quebradas e sem erro no log.

Ainda não testado: uma batida de verdade dirigindo, e o visual do vidro trincado à noite. A porta solta atravessa o piso do ônibus, porque os nós dela não têm colisão com a própria carroceria; isso já era assim antes, por causa do tremor das portas.

Arquivos e scripts:
- `tools/colisao/pecas_soltas_dae.py` (Blender, sobre `build/MilleniumV_BeamNG.blend`, que **não** é salvo) separa as malhas no `mi5_o500u.dae` e chama `fix_volvo_alavanca_dae.py`.
- `tools/colisao/pecas_soltas_jbeam.py` liga as malhas no `mi5_o500u.jbeam`. É idempotente.
- `colisao.materials.json` traz o vidro trincado.
- **Rode `pecas_soltas_dae.py` de novo depois de `export_model.py` ou de qualquer `fix_*.py` que reexporte o DAE.** Sem isso, as malhas novas somem e o jogo reclama dos flexbodies.
- O articulado foi regenerado (`gen_art_jbeam.py`). O caminho do mod nesse gerador foi corrigido depois que a pasta foi movida para `Referências/`.
- Backup: `backup_antes_pecas_soltas_2026-11-08/`.

## Alterações de 08/11/2026 — som do O 500 U rígido: novos padrões e zumbido de "aspirador"

- **Novos padrões no Tuning (ajustados de ouvido pelo usuário):** "Volume do motor (OM 926)" passou de −6 para **−3 dB** e "Estouro do diesel (OM 926)" de −6 para **−4 dB**. O motor continua sendo o diesel moderno do jogo (`i6dt_12800cc_stock_2014_01_mn`).
- **Zumbido de aspirador:** é uma camada nova por cima do motor, imitando o ronco de ar do turbo e da admissão do OM 926 real. O som é um tom de rotor (1,1 kHz no pitch 1, com harmônicos 0,5×, 2× e 3×) com bastante sopro de ar entre 300 Hz e 8 kHz.
  - Loop: `sounds/om926/aspirador.ogg`, gerado por `tools/gen_om926_aspirador.py`.
  - Quem toca é o controlador `lua/controller/mi5_aspirador.lua`, na peça do motor do rígido (`mi5_o500u_engine`, editada à mão).
  - O pitch sobe de 0,62 (~680 Hz em marcha lenta) até 1,45, seguindo 45% a rotação e 55% a turbina. Por isso ele "enche" depois do pé e desce assobiando quando se tira o pé.
  - O volume é baixo em marcha lenta e sobe com rotação, turbina e acelerador. Dentro da cabine fica em 0,63 e fora em 0,4, porque uma fonte de som comum não é abafada como o som do motor do jogo.
  - Novo slider "Zumbido de aspirador (OM 926)", de 0 a 300%, padrão 100%.
- **Medido no jogo** (smallgrid, urbano, percurso longo de som; nível A do zumbido em relação ao total):
  - Cabine: cerca de −11 dB em marcha lenta.
  - Fora: cerca de −13 dB em marcha lenta e −13 dB acelerando.
  - Acelerando, os tons do zumbido (2,8–3,1 kHz) ficam 7–8 dB acima do motor nessas frequências.
  - Essas medidas variam uns ±2 dB de uma passagem para outra.
- O articulado (OM 457) e o Volvo **não** recebem o zumbido: `gen_art_jbeam.py` e `gen_volvo_jbeam.py` removem o `controller` ao copiar a peça do motor.
- Backup: `backup_antes_som_aspirador_2026-11-08/`.

## Alterações de 08/11/2026 — suspensão traseira do rígido igual à dianteira (mais curso + barra estabilizadora)

Sintoma: na altura normal, a traseira não era macia como a frente e parecia bater no fim de curso.

**O que foi medido** (smallgrid, lombada de 10 cm a 30 e 45 km/h e de 4 cm a 40 km/h, urbano e lotado, gravando na frequência da física):
- Molas e amortecedores já eram equivalentes nos dois eixos: ~1,0–1,1 Hz e ~35% do crítico na compressão rápida (a 36% da frente já considera a inclinação dos amortecedores na altura de rodagem). A traseira carrega 2,2× o peso da frente (40 contra 18,6 kN por lado, urbano).
- A diferença era o curso. Atrás, a borracha entrava com 3,5 cm (frente: 5) e o batente duro com 9,3 cm (frente: 11). Além disso, o eixo traseiro gira um pouco no impacto, e o par de bolsas atrás do eixo comprime ~20% mais. A 45 km/h esse par usava 7,9 dos 9,3 cm, a borracha chegava a ~37 kN (frente: 12 kN) e a carroceria sobre o eixo traseiro tinha pico de 13,5 m/s² (frente: 8).
- O limite de 9,3 cm vinha da parede inclinada do fundo da caixa de roda traseira (triângulos `fs14ll/lll–fs15l/ll` e o espelhado), o mesmo tipo de "teto" liberado na frente em 24/10.

**O que mudou** (`tools/batente_traseiro_curso.py`, edições pontuais no jbeam; a altura não mudou):
- Esses 4 triângulos viraram `NONCOLLIDABLE`. Sem eles, o pneu fica a ≥1,4 cm de qualquer outra colisão até 14 cm de curso. A malha 3D só seria tocada com ~11,8 cm, na borda do arco do lado esquerdo.
- Batente duro traseiro de 9,3 para **11 cm**; batente de reserva de 11 para 12,5 cm (os mesmos da frente).
- Borracha traseira nos mesmos pontos da frente, com a rigidez da frente × 2,2 (a razão de carga):

| | 1º estágio | 2º estágio | 3º estágio | Batente duro |
|---|---|---|---|---|
| Frente (sem mudança) | 5 cm, 250 kN/m | 7,5 cm, +600 | 9,5 cm, +1.500 | 11 cm |
| Traseira antes | 3,5 cm, 400 | 6 cm, +1.000 | 8 cm, +2.500 | 9,3 cm |
| Traseira agora | 5 cm, 550 | 7,5 cm, +1.300 | 9,5 cm, +3.300 | 11 cm |

- **Barra estabilizadora traseira** nova (`torsionbars` em `mi5_o500u_axle_R`: `fm13lb–ax3l–ax3r–fm13rb`, 150 kN·m/rad). Ela só age quando um lado sobe e o outro desce. Sem ela a mudança acima era perigosa: as bolsas trocam ar entre esquerda e direita, então não seguram rolagem parada, e o nivelamento por lado ainda enche o lado de dentro. Quem segurava a traseira nas curvas era a borracha que entrava cedo. Com a borracha a 5 cm e sem barra, o círculo de 16 m a 25 km/h rolou até 11°, a roda dianteira de dentro ficou quase sem carga e o ônibus arrastou a 7 km/h.
- Amortecedores e bolsas não mudaram. Testei compressão 25% mais macia atrás: quase não muda o pico e aumenta o curso, então ficou de fora.

**Antes → depois** (eixo traseiro, lombada de 10 cm):

| | Urbano 45 km/h | Lotado 45 km/h | Urbano 30 km/h | Lotado 30 km/h |
|---|---|---|---|---|
| Força na borracha | 37 → 28 kN | 12,5 → 12,8 kN | 13 → 8 kN | 5,9 → 6,2 kN |
| Folga até o batente duro | 1,4 → 2,7 cm | 3,1 → 3,7 cm | 3,1 → 4,5 cm | 4,3 → 4,9 cm |
| "Tranco" (jerk) | 430–720 → 510–550 | 400 → 270 | 310–380 → 310 | 330 → 370 |
| Pico de aceleração | 13,5 → 13,5 m/s² | 8,5 → 7,8 | 10 → 9,9 | 8,6 → 8,6 |

O pico de aceleração atrás continua maior que na frente (13,5 contra 8,5 m/s² a 45 km/h). Por massa, a borracha traseira agora trabalha igual à da frente; o resto vem do eixo mais pesado e do giro do eixo no impacto. Lombada de um lado só (30/45 km/h): pico igual ao de antes (3,4–3,9 contra 3,5–4,1 m/s²) e menos rolagem (0,8° contra 1,1°). Lombada de 4 cm: igual.

**Curvas e o resto** (urbano, salvo indicação):

| Teste | Antes | Depois |
|---|---|---|
| Círculo de 16 m, alvo 25 km/h | 22,4 km/h, rolagem 4,9° | **25 km/h, 2,3°** |
| Círculo, lotado | 19,2 km/h | **24,7 km/h** |
| Esterço total a 12 km/h, direita/esquerda | raio 7,4 / 7,3 m | 7,3 / 7,3 m |
| Troca de faixa 40 km/h / lotado 50 km/h (pico de guinada) | 0,183 / 0,224 | 0,166 / 0,253 (volta reto) |
| Freio 50→0 | 15,7 m | 15,7 m |
| Reta 50 km/h com controle / direto (raio) | 3,6 / 230 km | 5,1 / 25 km |
| Parado: urbano, lotado, Volvo, articulado | ok | ok (0 vigas quebradas) |

- **Articulado não mudou.** O eixo traseiro e o do meio dele são clonados dessas peças, mas têm outras cargas e outro ajuste. `gen_art_jbeam.py` agora carrega as peças antigas de `tools/articulado/eixo_traseiro_ate_2026-11-08.json` (`pin_rear_axle()`), e regenerar dá um articulado idêntico ao atual (conferido). Para levar a mudança ao articulado, tire o pin e ajuste e teste lá.
- Não testado: dirigir em mapa de verdade, com controle ou volante; só smallgrid com entrada scriptada.
- Backup: `backup_antes_suspensao_traseira_2026-11-08/`.

## Alterações de 10/11/2026 — zumbido de aspirador mais grave

- O usuário achou o zumbido de 08/11 agudo demais. Ele pediu um som "mais grave, parecendo um aspirador de pó".
- **Loop novo** (`tools/gen_om926_aspirador.py`):

  | | Antes | Agora |
  |---|---|---|
  | Tom do rotor | 1,1 kHz | 420 Hz |
  | Ronco de motor de aspirador (0,5×) | 550 Hz, −10 dB | 210 Hz, −5 dB |
  | Harmônicos 2× / 3× | −7 / −14 dB | −11 / −20 dB |
  | Sopro de ar | 300 Hz–8 kHz, pico em 1,6 kHz | 120 Hz–3 kHz, pico em 700 Hz, no mesmo nível dos tons |

- **Pitch:** antes ia de 0,62 a 1,45. Agora vai de 0,75 a 1,35.
  - Em marcha lenta: tons em ~160/315/630 Hz. Antes eram ~340/680/1.360 Hz.
  - Acelerando: ~270/550/1.100 Hz. Antes iam até 4,8 kHz.
- **Volumes:** o som grave é menos audível que o agudo, então o volume base subiu de 0,75 para 1,5. A cabine ficou em 0,28 (era 0,63) e o lado de fora em 0,32 (era 0,4).
- **Medido no jogo** (smallgrid, urbano, nível A do zumbido em relação ao total, ±2 dB entre passagens):
  - Cabine: cerca de −14 dB em marcha lenta e −9 dB acelerando.
  - Fora: cerca de −12 dB acelerando e −10 dB na desaceleração.
  - Ficou na mesma faixa de antes, só que mais grave. Os tons medidos no áudio do jogo batem com o loop novo.
- O slider "Zumbido de aspirador (OM 926)" continua de 0 a 300%, padrão 100%.

## Alterações de 10/11/2026 — mais peças que se soltam com o 3D (tampas do motor, painel da frente, faróis e lanternas quebrando)

Continuação da mudança de 08/11. Cada tampa abaixo já era uma peça física no jbeam (com dobradiças que quebram), mas o 3D dela fazia parte da carroceria. Agora cada uma tem malha própria e cai, ou fica pendurada, junto com os seus nós:

| Peça no 3D | Peça física | Onde fica |
|---|---|---|
| `mi5_tampa_motor` | `enginedoor` | tampa traseira do motor, com a grade e o filete do 3º freio |
| `mi5_tampa_RL` / `mi5_tampa_RR` | `accessdoor_RL` / `accessdoor_RR` | grades dos dois lados do motor |
| `mi5_tampa_FL` | `accessdoor_FL` | bagageiro dianteiro esquerdo, com a seta lateral e o puxador |
| `mi5_capo_F` | `accessdoor_F` | painel da estrela, entre os faróis |

- **Faróis e lanternas:** cada farol e cada lanterna traseira virou uma malha por material. Quando as vigas do farol ou da lanterna deformam (`headlightglass_L/R_break`, `taillight_glass_L/R_break`, os mesmos grupos que já apagavam a luz), a lente troca para `mi5_lente_quebrada`: a textura das lanternas escurecida, com o relevo de vidro quebrado dos faróis do jogo, e sem brilho. Quebra só o lado atingido. Os faróis continuam presos ao para-choque dianteiro.
- As lentes das setas traseiras saíram do para-choque traseiro e foram para as lanternas, que ficam na carroceria.
- **Não separados:** a tampa superior traseira (`accessdoor_R`, a do ar-condicionado) e o letreiro dianteiro não têm peça própria no 3D; o letreiro é parte da cabeça da carroceria. Continuam na carroceria; o vidro do letreiro já trinca desde 08/11.

As tampas são peças próprias da malha, só encostadas na casca. O script as acha pelas ilhas da topologia (sem soldar vértices) dentro de uma caixa medida no 3D, e o recorte segue exatamente o contorno modelado.

Testado no jogo isolado (smallgrid):
- urbano, lotado, Volvo e articulado nascem com 0 vigas quebradas. O tremor parado ficou em 0,09–0,11 m/s no rígido e 0,36 m/s no articulado (0,37 em 08/11).
- Quebrando por comando as dobradiças, a tampa do motor e as duas grades laterais caíram no chão com o 3D. O painel da estrela e o bagageiro ficaram pendurados na trava, como deve ser.
- Com o farol e a lanterna esquerdos quebrados, à noite, os do lado esquerdo apagaram e ficaram escuros. Os do lado direito continuaram acesos.
- Sem erro de material ou textura no log.

Ainda não testado: uma batida de verdade dirigindo, a tampa que cai atravessando o chão ou o ônibus, e o articulado. O articulado usa o 3D do LC3D e não ganhou estas peças; o jbeam dele não mudou.

Arquivos e scripts:
- `tools/colisao/pecas_soltas_dae.py`, `tools/colisao/pecas_soltas_jbeam.py`: os mesmos de 08/11, ampliados. O `pecas_soltas_jbeam.py` agora refaz todas as linhas geradas das flexbodies do body a cada execução, em vez de só acrescentar.
- `mi5_o500u.dae` regenerado.
- `colisao.materials.json` ganhou `mi5_lente_quebrada`.
- Continua valendo: **rode `pecas_soltas_dae.py` e depois `pecas_soltas_jbeam.py` depois de `export_model.py` ou de qualquer `fix_*.py` que reexporte o DAE.**

## Alterações de 10/11/2026 — banco do motorista e acrílicos internos do articulado

- **Banco do motorista (rígido e articulado, mesmo material `mi5_mat_011`):** aparecia branco com manchas pretas ("vaca"). O UV do banco foi feito para a textura `banco_caio_motora_new.png`, que não existe em nenhuma das fontes, e o `export_model.py` a troca por `BancoMotora.dds`, que tem outro layout (ilhas pretas sobre fundo branco). O novo `tools/fix_banco_motorista.py` gera `textures/banco_motorista.color.png` (1024², tecido grafite com trama fina, sem depender do UV) e aponta o `mi5_mat_011` para ela no `main.materials.json`. **Rode-o de novo depois do `export_model.py`.**
- **Acrílicos do articulado:** as divisórias transparentes do LC3D (`mi5a_lc_vidroclaro`) tinham pontos pretos. Elas são sólidos fechados de ~5 mm, e as duas faces translúcidas empilhadas (`doubleSided`) faziam esses pontos, o mesmo problema que o vidro das janelas do rígido teve. Agora elas são `doubleSided: false`. As divisórias foscas (`mi5a_lc_vidro_fosco`) continuam com as duas faces: são as duas camadas que as deixam brancas, e nelas não havia pontos. A mudança está em `tools/articulado/lc3d_interior.py` (`material_json`) e no `articulado.materials.json`. O DAE não foi regenerado.

Testado no jogo isolado (smallgrid): articulado e urbano nascem com 0 vigas quebradas; capturas do banco e do salão do articulado antes e depois; sem erro de textura no log. Não testado: à noite, com as luzes do salão, e a config Volvo.

Pendente (não pedido): as almofadas vermelhas com bolinhas brancas dos bancos de passageiro do articulado (`bancomi5`) e as fitas listradas vermelhas e brancas são da versão de Natal ("Natalino") do LC3D.

## Alterações de 10/11/2026 — traseira do rígido um pouco mais firme e com retorno mais macio

Pedido: a frente absorve a lombada e faz um "vai e vem" suave; a traseira dá um tranco e para seca. Deixar a traseira um pouco mais rígida para compensar o peso do motor.

O que o gravador a 200 Hz mostrou (lombada de 10 cm):
- O tranco da traseira não vem na compressão. Vem logo depois: o eixo traseiro, pesado, desce de volta enquanto a carroceria ainda sobe, e o amortecimento de retorno rápido (15320 por viga acima de 0,1 m/s) puxa a traseira para baixo de uma vez. Depois disso ela para morta, sem o "vai e vem".
- O `lengthOffset` das bolsas de ar não muda a rigidez: a física usa superfície × comprimento real da bolsa; o `lengthOffset` só entra na conta de vazão de ar do Lua. Testei −0,13 e −0,09 e nada mudou.

O que mudou (só `mi5_o500u_shock_R`, as 4 vigas ab1-ab3/ab2-ab4), por `tools/traseira_rigidez.py`:
- Mola linear em paralelo: `beamSpring` 0 → 60000 N/m por viga (o nivelador compensa a carga, a altura não muda).
- Retorno rápido: `beamDampReboundFast` 15320 → 9190 (×0,6). Compressão e retorno lento não mudaram.

| Lombada 10 cm (pico de aceleração da carroceria, m/s²) | Antes F / T | Depois F / T |
|---|---|---|
| Urbano 30 km/h | 7,8 / 9,9 | 7,9 / **8,0** |
| Urbano 45 km/h | 8,1 / 13,4 | 8,1 / **9,3** |
| Lotado 45 km/h | 6,6 / 7,8 | 6,3 / 7,4 |

A extensão máxima da bolsa traseira subiu de 8,0 para 9,1 cm (30 km/h), sem batida no fim da extensão. Testado e rejeitado: mola de 120000 (pico 9,8 a 45 e RMS pior a 30) e retorno ainda mais macio (estende 9–10 cm). Curva, troca de faixa, reta e parado (urbano, lotado, volvo): iguais; frenagem de 50 km/h 15,7 → 14,8 m. O articulado não muda (o `gen_art_jbeam.py` fixa o shock_R antigo). Não testado: dirigir de verdade com controle/volante e mapas reais.

## Alterações de 11/11/2026 — `pos_export.py`: todas as correções depois do export, num comando

Nada muda no jogo. Esta mudança é só de ferramentas.

- **`tools/pos_export.py`** roda, na ordem certa, as correções que o `export_model.py` não inclui: `fix_rodas_uv` → `fix_espelhos` → `fix_volante_uv` → `fix_recursos_cabine` → `fix_volante_botao` → `colisao/pecas_soltas_dae` (com `fix_volvo_alavanca_dae`) → `colisao/pecas_soltas_jbeam` → `fix_materiais_manuais` → `fix_banco_motorista`. Ele para no primeiro erro e grava o log de cada passo em `build/pos_export/`. Antes de começar, copia o build blend para `build/MilleniumV_BeamNG.antes_pos_export.blend`.
  - `pos_export.py --export`: roda o `export_model.py` no `Mi5O500UAtt_UVcorrigido.blend`, guarda o build blend recém-exportado em `build/MilleniumV_BeamNG.exportado.blend` e leva o `main.materials.json` e o DAE do espelho `mod/` para `vehicles/`. Se o export renumerar os `mi5_mat_*`, roda o `remap_glowmap.py` nos jbeams e `*.materials.json`. Depois roda as correções.
  - `pos_export.py` (sem `--export`): parte de novo do `exportado.blend` e refaz as correções, sem gastar o tempo do export. `--a-partir <passo>` / `--so <passo>` retomam sobre o build blend atual. `--listar` e `--seco` mostram os passos e os comandos.
- **Os fixes não podem rodar duas vezes sobre o mesmo build blend.** O `fix_recursos_cabine.py` guarda os materiais originais por índice de face, e o `fix_volante_botao.py` apaga 448 faces do `mi5_body` depois dele: na segunda vez dá `KeyError`. Foi por isso que o `pos_export.py` passou a partir sempre do `exportado.blend`. O `fix_volante_botao.py` também passou a aceitar o botão já movido e o bloco do articulado já cortado.
- **Novo `tools/fix_materiais_manuais.py`:** três materiais tinham sido afinados à mão no `main.materials.json` e **se perderiam** no próximo export: o vidro das janelas `mi5_mat_003` (single-sided, cor e rugosidade), a tela do painel `mi5_mat_051` (`emissiveMap`) e o vidro dos retrovisores `mirror_mi5_058` (rugosidade 0, emissivo). O script grava os registros atuais por cima dos do export. **Ajuste manual novo de material entra nele, não só no JSON.**
- **Caminhos:** `fix_rodas_uv`, `fix_espelhos`, `fix_volante_uv`, `fix_volante_botao`, `fix_recursos_cabine`, `fix_painel_dae` e `fix_volvo_alavanca_dae` procuravam `vehicles/mi5_o500u` em `Referências/`, desde que o projeto foi movido. Agora sobem as pastas até achar. Os outros geradores da lista do `README.md` continuam com o caminho antigo.
- **Teste (worktree isolado, `--export` completo, ~1 min):** comparado com o mod atual, as 99 malhas do `mi5_o500u.dae` têm as mesmas contagens de triângulos e as mesmas posições. Os nós, as transformações e os materiais vinculados são iguais. `mi5_o500ua.dae`, todos os `.jbeam` e os `*.materials.json` são idênticos (no `main.materials.json`, só a formatação muda). Sobram só 40 entradas `<image>` com o caminho das texturas de origem (o jogo não as usa) e um ruído de 6×10⁻⁸ m nos 4 ponteiros do painel. Rodar de novo sem `--export` deu o mesmo resultado. O DAE regenerado no teste **não** foi aplicado ao mod.
- O `export_model.py` continua gravando só no espelho `mod/`. Não há `exportado.blend` no `build/` do mod ainda: a primeira execução precisa ser com `--export`.

## Alterações de 11/11/2026 — traseira do rígido não fica mais presa embaixo depois de obstáculo grande

Pedido: depois de um obstáculo grande a suspensão traseira "trava lá embaixo" (rodas traseiras enfiadas no para-lama, ônibus fica baixo atrás).

Causa: em 08/11 as 4 paredes da caixa de roda traseira (triângulos fs14–fs15) ficaram sem colisão para o eixo usar 11 cm de curso. Num impacto violento (lombada de ~27 cm a 45 km/h), o pneu passa por essas paredes, entra na caixa de roda e fica apoiado do lado errado dos triângulos da frente (fm13–fs13). A bolsa da frente do eixo fica em ~8 cm em vez de 14 e a traseira não volta. Tirar a colisão desses também não resolve: o pneu prende no seguinte (fs11–fs13).

O que mudou, por `tools/caixa_roda_traseira_colidivel.py`: as 4 paredes voltaram a colidir. Curso, borrachas, batente duro, barra estabilizadora (08/11) e a mola/retorno (10/11) não mudaram.

| Obstáculo | Antes (bolsa dianteira do eixo traseiro no fim, cm; normal ≈ 14) | Depois |
|---|---|---|
| ~20 cm a 30 e 45 km/h | volta (14,5) | volta |
| ~27 cm a 45 km/h, urbano | **presa** (9,4 / 9,9) | volta (15,1 / 14,8) |
| ~27 cm a 45 km/h, lotado | **presa** (8,1 / 9,7) | volta (15,2 / 14,8) |
| ~30 cm a 45 km/h | **presa** (8,4 / 8,8) | volta (14,8 / 13,9) |

Efeito colateral: na lombada de 10 cm o pneu às vezes encosta na parede no fim do curso. Pico traseiro urbano 30 km/h 8,0 → 8,7 m/s², 45 km/h 9,3 → 10,4 (antes de 08/11 era 13,4); lotado igual. Nos obstáculos grandes o pico traseiro caiu (45 km/h, ~30 cm: 74 → 50 m/s²). O articulado não muda. Não testado: dirigir de verdade com controle/volante e mapas reais.

## Alterações de 15/11/2026 — espelho do salão vira foto fixa

Pedido: tirar o espelho do meio (o do salão, em cima, do lado da porta), que travava muito, e pôr só uma foto no lugar.

Cada espelho dinâmico renderiza a cena de novo a cada quadro. O do salão era o quarto (`mi5_reflexion3`). O que mudou:
- O jbeam (rígido e articulado) não tem mais a entrada `mirrors` do salão. Sobram 3 espelhos dinâmicos: esquerdo, direito e o interno do motorista. No menu "Ajustar espelhos" o "Espelho do salao" some.
- O vidro passou a ser a malha `mi5_espelho_salao`, num DAE próprio e pequeno (`mi5_espelho_salao.dae`, 29 × 14 cm). A foto do salão foi tirada no jogo, do lugar do espelho, olhando para trás, e espelhada na horizontal (`textures/espelho_salao.color.png`, 512×256). O material `mi5_espelho_salao` tem brilho de vidro por cima (`espelho_salao.materials.json`).
- Tudo sai de `tools/espelho_salao/gen_espelho_salao.py` (Blender, lê o `build/MilleniumV_BeamNG.blend`), a partir de `tools/espelho_salao/foto_salao.png`. Para trocar a foto, substitua o PNG e rode de novo. A malha `mi5_reflexion3` continua no `mi5_o500u.dae`, só não é mais usada: o DAE grande não foi regenerado.
- `articulado/gen_art_jbeam.py` usa a malha nova no lugar de `mi5_reflexion3`.

Teste no jogo isolado (smallgrid): urbano, lotado, Volvo e articulado nascem com 0 vigas quebradas; a foto aparece no vidro, vista do banco do motorista. Não medi o FPS. A foto é fixa: não mostra passageiros nem muda com a luz de fora, e à noite fica escura como o resto do interior.

## Arquivos do projeto

- `dist/MilleniumV_O500U_v0.1_beta.zip`: pacote instalável.
- `mod/vehicles/mi5_o500u`: fontes do mod sem compactação.
- `build/MilleniumV_BeamNG.blend`: cena convertida editável.
- `build/validation_report.json`: resultado da verificação estática.
- `build/model_manifest.json`: inventário da exportação e referências de texturas ausentes.
- `tools`: scripts de conversão, montagem e verificação.

O arquivo `Mi5O500UAtt.blend` original foi preservado.

## Primeiro teste

Carregue um mapa plano, selecione Urbano (A), aguarde a suspensão estabilizar e confira rodas, câmera e texturas. Teste aceleração, freio, ré e curvas lentas. Com o veículo parado, confira portas e suspensão. Depois experimente a versão com lastro. Se houver erro, o `beamng.log` da pasta de usuário permite identificar a peça, malha ou controlador envolvido.

## Créditos e referências

Modelo e texturas: arquivos fornecidos pelo usuário. Os caminhos internos do arquivo de origem mencionam P3D Edits e LFD; as marcas e os elementos do modelo foram preservados.

Estrutura física e controlador de ônibus: adaptados dos arquivos locais do Wentward, BeamNG GmbH. O controlador mantém seu aviso de licença bCDDL 1.1. Conversão, integração e scripts: produzidos nesta sessão.

- [Documentação de veículos do BeamNG](https://documentation.beamng.com/modding/vehicle/)
- [Especificação de flexbodies](https://documentation.beamng.com/modding/vehicle/sections/flexbodies/)
- [Especificação de props](https://docs.beamng.com/modding/vehicle/sections/props/)
- [Mercedes-Benz: linha Euro 6, O 500 U 1928 com OM 926 LA, 286 cv e 1.100 Nm](https://www.mercedes-benz-trucks.com.br/imprensa/releases/mercedes-benz-lanca-linha-de-onibus-2023-com-motores-euro-6-285)
