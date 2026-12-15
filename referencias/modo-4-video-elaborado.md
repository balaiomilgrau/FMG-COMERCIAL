# Modo 4: vídeo bem elaborado

Quando: a pessoa escolheu **elaborada** (motion, chips, efeitos, ritmo trabalhado). **Cobertura de evento com entrevistas** (jogo, inauguração, festa, aniversário de clube): seguir também `cobertura-de-evento.md`. Exemplo de referência: Pureza "Sugar Daddy" (12/2026), `CLIENTES\PUREZA\2026-11\REELS SUGAR DADDY\02 PROJETO\TESTE ELABORADA\SUGAR_DADDY_ELABORADA_POST.mp4`.

## A receita do elaborado (o que soma em cima do simples)
| Camada | Como | Quando |
|---|---|---|
| **Teaser** | 1–1,5 s do momento mais gostoso (servir, morder, abrir) antes do gancho, acelerado 1,5x | sempre que tiver um "money shot" |
| **Inserts acelerados** | ação longa (abrir, servir, gelo) a 1,5x–3x com som natural baixo | toda ação que passa de 2 s |
| **Chips/checklist** | lista que vai montando na lateral (ingredientes, itens, passos) com pop a cada item | receita, combo, passo a passo |
| **Palavra de impacto** | texto grande pulando no momento da fala ("ZERO AÇÚCAR 😏", "PRONTO!") com ding, **sempre em cima, na área do título** (logo abaixo da logo/barra, y ~330–380 em 1080x1920), nunca no meio da imagem | **só se for muito boa**: 1 a 2 por vídeo (revelação e fechamento). Na dúvida, não põe (regra do André, 14/12/2026) |
| **Zoom no corte** | alterna 1,0 / 1,12 + punch-in rápido nos destaques, tremidinha e flash branco curto no clímax | clímax e revelação |
| **SFX de cena** | destampar no "tss", caixa registradora no dinheiro, riser + impacto grave na revelação | casar com a ação, não decorar |
| **SFX de ritmo** | `plano_sfx_elaborada()` no modelo → `fmg_sfx.py`: cada chip/sticker = pop, cada troca de cena = whoosh/pop, jump cut quando tem espaço, ding nas palavras-chave | sempre (ver `sfx-feeling.md`) |
| **J-cut / L-cut** | J: o som da próxima cena entra 0,3–1 s antes da imagem (ex.: grito "GOLAÇO" ou voz do entrevistado já rolando no fim do take anterior). L: a imagem troca e o som da cena anterior continua (fala segue por cima do b-roll). No ffmpeg: cortar o áudio com offset em relação ao vídeo e cruzar 80–150 ms. Ref.: reel @maykson.videomaker (12/2026) | trocas entre cena de ação e fala, entrada de entrevista, b-roll sobre fala. Não usar em jump cut da mesma pessoa (ali o corte é seco) |
| **Cartela final** | quadro congelado + desfoque + chamada real (Dixpara @cliente; "continua" só se o card prometer) com pop | sempre |
| **Camadas de takes** | a fala corre contínua e **por baixo passam vários takes de ~1–1,5 s**, exatamente os da coluna "Imagem" do roteiro, trocando na palavra ("papel" → take do papel, "saco de lixo" → take do saco). No motor: `"camadas": [{src, ini, ate}, {rosto:true, ate}]` no item de fala, `ate` = tempo da palavra na fonte do áudio | sempre que o roteiro listar takes pra cena. Roteiro com 6 itens = 6 takes, não 1 |
| **Trilha** | sobe nas ações sem fala e **fica bem abaixo da voz** (`musica_vol` ~0,11, `duck` ~0,65; nunca 0,20/0,55 de novo), ~0,42 no CTA, até o fim | sempre |

## Passo a passo
1. **Rodar o simples primeiro** com `fmg_edit.py --so-plano`: dá a transcrição palavra a palavra e o plano de corte de graça.
2. **Achar onde a atuação começa em cada take** (folha de quadros a cada 0,4 s com `folha_t.py`): o ponto de entrada é sempre **depois** que o personagem começa a atuar. Nunca mostrar ele parado esperando, voltando pra marca, empurrando o carrinho de volta ou se preparando. Vale pro b-roll também.
3. **Escrever a EDL** (lista de trechos do bruto): fala, ação e velocidade, nessa ordem de história: teaser → gancho → desenvolvimento → clímax → pergunta/CTA → cartela.
4. **Motor padrão (sem código): `Shared\FMG Edicao Rapida\modelo_edicao_camadas.py job.json`** (motor do Atacado V2). Copiar `exemplo_job_camadas.json` pra `02 PROJETO\_elaborada\job.json` e preencher: `srcs`, `edl` (fala/acao + `camadas` da coluna Imagem), `textos` (notif, chip, impacto em y ~350), `titulo`, `musica`, `corr`, `destaques`. Logo fixa e CTA animado saem sozinhos do acervo do cliente (`acervo` = pasta em `FMG Acervo Clientes`); sem CTA no acervo, usa `cartela.linhas` por `fim_dur` s. Ordem: `--so-plano` (confere cortes e camadas no terminal) → render completo → `--so-audio` se só o som mudou.
   **Modelo antigo (só se precisar de efeito que o motor novo não tem):** copiar `Shared\FMG Edicao Rapida\modelo_edicao_elaborada.py` pra `02 PROJETO\_elaborada\editar.py` e trocar:
   - `SRC` (bruto), `NOME`, `MUSICA`, `CORR` (correções de legenda), `TITULO` ("LINHA 1|LINHA 2", o gancho aprovado). O título já sai na barra azul pelo `fmg_titulo.py`, com **10% de margem de cada lado** e entrada sem passar do tamanho. **Não trocar por texto solto nem mexer na posição.**
   - `EDL` (os trechos)
   - em `eventos()`: as palavras-gatilho de cada efeito
   - em `plano_sfx_elaborada()`: quais eventos são texto, revelação e CTA, e as palavras de `destaques` (ding)
   - só o som mudou? `python editar.py --so-audio` refaz trilha+SFX em cima do vídeo já pronto (1 min)
   - em `compor()`: os textos dos chips e palavras de impacto e as alturas (y) pra não cobrir o rosto
5. **Rodar** e conferir: **`fmg_qc.py VIDEO_POST.mp4 [--cliente X] [--alcool]` sem REPROVA** (margem do título, som, legenda, logo, faststart), folha de contato (texto não cobre olho/boca), Whisper no corte final (nenhuma fala cortada nem xingamento ao público), −14,5 LUFS, último segundo com som.
6. **Entregar** MASTER + POST.

## Armadilhas já vistas
- Corte começando 0,1 s cedo deixa rabo de palavra ("pô"). Conferir o início de cada fala com o Whisper.
- Fala embolada com risada: corta, não legenda chutando.
- Texto de impacto no meio da imagem (y ~800–1060) foi reprovado (Atacado, 14/12): vai em cima, na área do título, y ~330–380 em 1080x1920.
- Take com o personagem se preparando antes de atuar (Atacado, 14/12): conferir quadro a quadro onde a ação começa e entrar depois.
- Cena do roteiro coberta com um take só (Atacado V1): cada item da "Imagem" do roteiro vira uma camada passando sob a fala.
- Vídeo elaborado passa fácil de 45 s. Mirar 30–40 s; oferecer versão curta.
- **Falta de SFX** (Pureza, correção do André 12/12): buracos de 8–13 s sem nada em cima de troca de cena e jump cut. Regra: toda troca de cena e todo texto leva SFX, nenhum buraco > 3,5 s com corte dentro. Empilhar só nos combos dele (riser→impacto, pop+vine-boom, whoosh+pop no CTA), nunca 4 sons no mesmo meio segundo.
- Selo/chip em cima do rosto ou da mão (ZERO AÇÚCAR na boca, PRONTO! nos olhos). **Um texto por vez** sobre a cena, fora de rosto, mão e produto.
- Selo que vira alegação ("ZERO AÇÚCAR" parecendo o drink todo): só se o card disser.
- Promessa inventada ("DIA 2 TEM MAIS"): proibido. Fechar na reação, não em gancho falso.
- Legenda com centro em ~74% da altura (peito/camiseta), NUNCA no meio da tela (57% e 65% já foram reprovados).
- Fala em manezês na legenda: "MÔ QUIRIDO", não "meu querido".
- Movimento com função: corte seco é a base; zoom só pra revelar detalhe; curva de velocidade só pra encurtar movimento.

## Próximo passo do motor
Feito em 14/12/2026: `modelo_edicao_camadas.py` roda por `job.json`. Falta no motor novo: teaser acelerado automático, chips/checklist laterais testados fora do Atacado e J/L-cut por item; até lá, o modelo antigo cobre.
