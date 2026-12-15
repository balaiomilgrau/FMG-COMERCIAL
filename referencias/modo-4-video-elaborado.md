# Modo 4: vídeo bem elaborado

Quando: a pessoa escolheu **elaborada** (motion, chips, efeitos, ritmo trabalhado). Exemplo de referência: Pureza "Sugar Daddy" (12/2026), `CLIENTES\PUREZA\2026-11\REELS SUGAR DADDY\02 PROJETO\TESTE ELABORADA\SUGAR_DADDY_ELABORADA_POST.mp4`.

## A receita do elaborado (o que soma em cima do simples)
| Camada | Como | Quando |
|---|---|---|
| **Teaser** | 1–1,5 s do momento mais gostoso (servir, morder, abrir) antes do gancho, acelerado 1,5x | sempre que tiver um "money shot" |
| **Inserts acelerados** | ação longa (abrir, servir, gelo) a 1,5x–3x com som natural baixo | toda ação que passa de 2 s |
| **Chips/checklist** | lista que vai montando na lateral (ingredientes, itens, passos) com pop a cada item | receita, combo, passo a passo |
| **Palavra de impacto** | texto grande pulando no momento da fala ("ZERO AÇÚCAR 😏", "PRONTO!") com ding | 3 a 5 vezes no vídeo, nunca em cima do rosto |
| **Zoom no corte** | alterna 1,0 / 1,12 + punch-in rápido nos destaques, tremidinha e flash branco curto no clímax | clímax e revelação |
| **SFX de cena** | destampar no "tss", caixa registradora no dinheiro, riser + impacto grave na revelação | casar com a ação, não decorar |
| **SFX de ritmo** | `plano_sfx_elaborada()` no modelo → `fmg_sfx.py`: cada chip/sticker = pop, cada troca de cena = whoosh/pop, jump cut quando tem espaço, ding nas palavras-chave | sempre (ver `sfx-feeling.md`) |
| **Cartela final** | quadro congelado + desfoque + chamada real (Dixpara @cliente; "continua" só se o card prometer) com pop | sempre |
| **Trilha** | sobe nas ações sem fala, desce sob a voz, ~0,55 na cartela, até o fim | sempre |

## Passo a passo
1. **Rodar o simples primeiro** com `fmg_edit.py --so-plano`: dá a transcrição palavra a palavra e o plano de corte de graça.
2. **Escrever a EDL** (lista de trechos do bruto): fala, ação e velocidade, nessa ordem de história: teaser → gancho → desenvolvimento → clímax → pergunta/CTA → cartela.
3. **Copiar o modelo** `Shared\FMG Edicao Rapida\modelo_edicao_elaborada.py` pra `02 PROJETO\_elaborada\editar.py` e trocar:
   - `SRC` (bruto), `NOME`, `MUSICA`, `CORR` (correções de legenda), `TITULO` ("LINHA 1|LINHA 2", o gancho aprovado). O título já sai pelo `fmg_titulo.py` no estilo combinado (barra azul padrão, faixa vermelha Gotham itálica ou Bangers amarela: `--estilo`), com **10% de margem de cada lado** e entrada sem passar do tamanho. **Não trocar por texto solto nem mexer na posição.**
   - `EDL` (os trechos)
   - em `eventos()`: as palavras-gatilho de cada efeito
   - em `plano_sfx_elaborada()`: quais eventos são texto, revelação e CTA, e as palavras de `destaques` (ding)
   - só o som mudou? `python editar.py --so-audio` refaz trilha+SFX em cima do vídeo já pronto (1 min)
   - em `compor()`: os textos dos chips e palavras de impacto e as alturas (y) pra não cobrir o rosto
4. **Rodar** e conferir: **`fmg_qc.py VIDEO_POST.mp4 [--cliente X] [--alcool]` sem REPROVA** (margem do título, som, legenda, logo, faststart), folha de contato (texto não cobre olho/boca), Whisper no corte final (nenhuma fala cortada nem xingamento ao público), −14,5 LUFS, último segundo com som.
5. **Entregar** MASTER + POST.

## Armadilhas já vistas
- Corte começando 0,1 s cedo deixa rabo de palavra ("pô"). Conferir o início de cada fala com o Whisper.
- Fala embolada com risada: corta, não legenda chutando.
- Texto de impacto na altura dos olhos: descer pra y ~960–1060 (em 1080x1920) ou subir acima da cabeça.
- Vídeo elaborado passa fácil de 45 s. Mirar 30–40 s; oferecer versão curta.
- **Falta de SFX** (Pureza, correção do André 12/12): buracos de 8–13 s sem nada em cima de troca de cena e jump cut. Regra: toda troca de cena e todo texto leva SFX, nenhum buraco > 3,5 s com corte dentro. Empilhar só nos combos dele (riser→impacto, pop+vine-boom, whoosh+pop no CTA), nunca 4 sons no mesmo meio segundo.
- Selo/chip em cima do rosto ou da mão (ZERO AÇÚCAR na boca, PRONTO! nos olhos). **Um texto por vez** sobre a cena, fora de rosto, mão e produto.
- Selo que vira alegação ("ZERO AÇÚCAR" parecendo o drink todo): só se o card disser.
- Promessa inventada ("DIA 2 TEM MAIS"): proibido. Fechar na reação, não em gancho falso.
- Legenda com centro em ~74% da altura (peito/camiseta), NUNCA no meio da tela (57% e 65% já foram reprovados).
- Fala em manezês na legenda: "MÔ QUIRIDO", não "meu querido".
- Movimento com função: corte seco é a base; zoom só pra revelar detalhe; curva de velocidade só pra encurtar movimento.

## Próximo passo do motor
O modelo ainda é código por vídeo. Meta: virar `fmg_elaborada.py --plano plano.json` (EDL + efeitos em JSON), igual ao carrossel.

## Passo 0: o bruto tem fala ou é só gesticulação?
Takes sem fala pra câmera (conversa solta, "3,2,1", ambiente) foram gravados pra narração depois. Som do bruto NUNCA entra. Sem narração: trilha + SFX + textos contando a história. Exemplo: Óticas Carol 12/2026 (V1 saiu com o som e o André reprovou).
