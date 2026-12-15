---
name: FMG Comercial
description: Guia mestre do comercial do Floripa Mil Grau. Do material recebido à peça pronta em 4 modos - carrossel de última hora, carrossel de novidade/lançamento, edição de vídeo simples e edição bem elaborada - com comandos prontos, regras fixas do André e checklist único. Use SEMPRE que alguém do FMG pedir publi, carrossel, galeria comercial, reel, edição de vídeo ou mandar material de cliente pra "montar", "editar" ou "fazer".
example-prompt: "Fechou venda com a Hamburgueria X pra hoje 18h, segue o card e 8 fotos. Monta o carrossel."
---

# FMG Comercial: o guia pra criar sem sofrer

Objetivo: o André (ou qualquer um da equipe) manda o material e recebe a peça **certa na primeira entrega**. Ordem fixa: **ler 3 coisas → escolher o modo → rodar a receita → checklist → entregar → aprender**.

> ⚠️ **TÍTULO DE VÍDEO SÓ NA RETENÇÃO:** entra no começo e SAI aos ~5 s. NUNCA o vídeo inteiro (André cobrou 2x). `fmg_edit.py` (`TITULO_SEG`) e o modelo elaborado já fazem; o fiscal reprova se a barra ficar depois de 6 s.
>
> ⚠️ **MARGEM DO TÍTULO: 10% de cada lado, sempre, em qualquer peça.** (1080 de largura = 108 px de cada lado; 1440 = 144 px.) Gerar a barra só pelo `fmg_titulo.py` / `--titulo`, nunca esticar na mão. Título não cabe? Encurta o texto, não a margem. Logo no topo? A barra desce, a margem fica. Antes de entregar: `fmg_titulo.py --conferir quadro.png` = **OK**. Detalhes em `referencias/regras-fixas.md`.

> 🔊 **SFX COM O FEELING DO ANDRÉ:** toda troca de cena e todo texto/foto que pula na tela leva SFX; nenhum buraco > 3,5 s se tiver corte ali; ding na palavra-chave, caixa no preço, riser+impacto na revelação. Biblioteca com os 114 SFX que ele já usou no CapCut e as regras em `referencias/sfx-feeling.md`; o motor `fmg_sfx.py` já aplica nos dois modos de vídeo.

> ⚠️ **LEGENDA FALADA: NUNCA NO MEIO DA TELA.** Fica embaixo, na altura do peito/camiseta de quem fala: **centro em ~74% da altura** (aceito 70–78%). Em 1080x1920 = centro em ~1420 px; em 1440x2560 = ~1895 px. O `fmg_edit.py` e o modelo elaborado já põem lá; o fiscal (`fmg_qc.py`) **reprova** fora dessa faixa. Erro já cometido (57%, "no queixo") e corrigido pelo André: não repetir.

## 1. Ler antes (2 minutos, sempre)
1. `referencias/regras-fixas.md`: tudo que nunca muda (barra azul, área segura, gírias, SFX, +18, fotos). Vídeo: também `referencias/sfx-feeling.md`.
2. `Documents\Obsidian Vault\FMG Feeling\15 - Aprendizados (correcoes do Andre).md`: correção antiga vale como lei.
3. **Reel / gancho / ideia:** `referencias/vault-aprendizados.md` (subformatos R1 a R5, o que rende de verdade e os ganchos já usados por cliente pra NÃO repetir). Humor no cenário do cliente é o reel que mais rende; oferta seca rende menos.
4. **Publi comercial:** o card do Trello do job (só leitura). **O texto do card é o roteiro**: só distribuir em slides ou cenas, sem inventar fala, piada ou personagem.

## 2. Escolher o modo
```
Tem vídeo gravado?
├─ NÃO → é carrossel
│   ├─ venda que caiu hoje / postar hoje / promo ............ MODO 1
│   └─ lançamento, produto novo, loja nova, campanha ......... MODO 2
└─ SIM → PERGUNTAR O ESTILO antes de tocar no vídeo
    ├─ "simples" (cortes, legenda, trilha, título) .......... MODO 3
    └─ "elaborada" (motion, chips, efeitos, ritmo trabalhado). MODO 4
```
- Vídeo: **sempre perguntar o estilo primeiro** (simples ou elaborada, e se tem referência) e, **na mesma mensagem, sugerir o tipo de título** já com o texto proposto e o porquê, pra pessoa só confirmar ou trocar (regra do André, 14/12/2026):
  - **Barra azul** (`--titulo-estilo azul`, padrão): publi/gancho normal, novidade, produto.
  - **Faixa vermelha** (`vermelha`): urgência, notícia, alerta, prazo ("ÚLTIMO DIA", "VAI VIAJAR? REVISE SUA CNH").
  - **Bangers amarela** (`amarela`): meme, zoeira, humor, trend.
  - Ex.: "Simples ou elaborada? Tem referência? Pro título sugiro **faixa vermelha**: 'VAI VIAJAR?|REVISE SUA CNH' (é alerta). Ou prefere barra azul / Bangers amarela?"
- **Pedido curto sem material** (ex.: "faça uma publi pro Koerich"): NÃO sair criando no escuro nem travar. Numa mensagem só, com opções prontas pra pessoa escolher (igual à pergunta simples/elaborada), perguntar (regra do André, 14/12/2026):
  1. **Material:** tem fotos, vídeos, card do Trello, logo, oferta/preço/data? Ou a gente cria do zero?
  2. **Formato:** carrossel, reel simples, reel elaborado ou meme/tirinha?
  3. **Caminho criativo:** pedido curto geralmente = "cria por conta". Já trazer 2 ou 3 ideias prontas a partir de pesquisa do que está em alta (novidades do cliente, memes e trends do momento, assunto quente em Floripa), adaptadas pra publi, e marcar a recomendada.
  - Ex.: "Bora! Tem foto/vídeo ou oferta do Koerich, ou crio do zero? Formato: carrossel, reel simples ou elaborado? Já garimpei: (A) trend X adaptada pro Koerich ⭐ recomendada, (B) meme Y, (C) novidade Z da loja. Qual vai?"
  - A pesquisa de trend/meme/novidade sai antes da pergunta (agente de pesquisa ou web), com fonte. Dado comercial (preço, data, endereço) nunca inventado: sem ele, a peça não sai.
- Carrossel: não pergunte o que dá pra deduzir (cliente pelo card/pasta, trilha, ordem, take). Pergunte só oferta, preço, data ou endereço que faltar. **Nunca inventar dado comercial.**

| Modo | Receita | Motor | Tempo-alvo |
|---|---|---|---|
| 1. Carrossel última hora | `referencias/modo-1-carrossel-ultima-hora.md` | skill `publi-carrossel-fmg` (`montar.py`) | prévia em 1 h |
| 2. Carrossel novidade | `referencias/modo-2-carrossel-novidade.md` | mesmo motor + recorte de produto | prévia em 2 h |
| 3. Vídeo simples | `referencias/modo-3-video-simples.md` | `Shared\FMG Edicao Rapida\fmg_edit.py` (1 comando) | 5 min de máquina |
| 4. Vídeo elaborado | `referencias/modo-4-video-elaborado.md` | `Shared\FMG Edicao Rapida\modelo_edicao_elaborada.py` | 1 a 2 h |

Outros pedidos: charge/tirinha → card manda "card de animação"; logo/overlay → skill `overlays-de-tela-verde` (cópia pixel a pixel, nunca redesenhar); roteiro → skill `roteiros-de-reels-comerciais`.

## 3. Pasta do job (sempre igual)
`Documents\MIL GRAU\CLIENTES\<CLIENTE>\<AAAA-MM>\<NOME DO JOB>\`
- `01 BRUTOS` (cópia do material; o Downloads é **só leitura**, nunca mover de lá)
- `02 PROJETO` (roteiro.json, scripts, versões)
- `03 ENTREGUE\FINAL` (nomes limpos: `01 - capa.jpg`, `02.mp4`, `REEL_POST.mp4`)

## 4. Gancho e legenda (todos os modos)
Ver `referencias/ganchos-e-legenda.md`. Resumo: título = **gancho que dá vontade de ver** (curiosidade, polêmica, piada), nunca descrição. Legenda do post: linha 1 em CAPS + emoji, fatos curtos, 📍, 👉, `Dixpara pra @cliente 🔥`, hashtags + `#publi`. Exceções do vault: R3/R4 (cobertura) e R5 (entrevista de rua) sem Dixpara na legenda (R5 põe o Dixpara na tela); vaga de emprego sem `#publi`. Variar a gíria do gancho entre posts; nunca nome de personagem (Medonho/Cartola).

## 5. Conferir (fiscal + checklist único)
**Vídeo: o FISCAL FMG é portão obrigatório.** `python "Shared\FMG Edicao Rapida\fmg_qc.py" VIDEO_POST.mp4 [--cliente "X"] [--alcool]` (o `fmg_edit.py` já roda sozinho e grava `NOME_qc.json` + `fiscal` no relatório). Mede: faststart, loudness, último segundo, buracos de silêncio, título desde 0,5 s e saindo aos ~5 s, margem de 10% enquanto ele aparece, altura da legenda (~74%, reprova fora de 70–78%), legenda na borda, logo fixa do cliente, SFX/min e maior buraco sem SFX. **REPROVADO = não entrega.** AVISO = olhar no olho e decidir. O fiscal é fraco em "texto sobre rosto": essa conferência continua sendo no olho.

Depois rodar `referencias/checklist.md` inteiro antes de mostrar. Olhar de verdade 3 a 4 quadros (início, meio, CTA) ou a prévia do carrossel. Achou fraco? Melhora sozinho e avisa em uma linha o que mudou.

## 6. Entregar
- Finais em `03 ENTREGUE\FINAL` + anexar na conversa.
- Resposta de 1 a 3 linhas: o que saiu e o que foi decidido sozinho.
- **Nunca publicar e nunca mandar pro cliente.** Quem posta é a equipe depois da aprovação.
- Aprovado: registrar no Obsidian (`clientes\<cliente>.md` e `roteiros-aprovados\<job>.md`).

## 7. Aprender (obrigatório a cada correção do André)
1. Corrigir a peça.
2. Uma linha na nota 15: `data | tipo | erro | regra nova` (regra geral, não caso).
3. Se mudar um passo desta skill, revisar **só aquele passo** do arquivo do modo.
4. Erro que voltou 2 vezes sobe pro `checklist.md`.
5. Job aprovado vira exemplo em `exemplos/` (o que foi pedido, o que saiu, o que o André corrigiu).

Estudos do PHL (`FMG Feeling\Estudos PHL\`) só entram aqui depois de testados num job real e melhorarem o resultado.
