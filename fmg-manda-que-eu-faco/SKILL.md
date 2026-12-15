---
name: FMG manda que eu faço
description: Porta de entrada única do FMG. O André manda só o material (vídeos
  brutos, fotos, print do card, link) e o agente identifica o tipo de peça,
  sugere o estilo de título com o motivo, aplica a skill certa e entrega sem
  perguntar além do necessário. Use SEMPRE que o André mandar material do FMG
  sem instrução detalhada, ou disser "faz aí", "monta", "edita".
example-prompt: "[manda 6 vídeos do iPhone] publi do Bar do Zé"
---

# FMG: manda que eu faço

Objetivo: o André manda o material e recebe a peça pronta na primeira entrega, com o mínimo de alterações e de tokens.

## 1. Ler antes (barato, sempre)
1. `Documents\Obsidian Vault\FMG Feeling\15 - Aprendizados (correcoes do Andre).md`: as correções antigas valem como lei.
2. `13 - Regras fixas de legenda e titulo.md` (barra azul, área segura do IG).
3. Se for publi comercial: o card do Trello do job (só leitura). O texto do card é o roteiro.
Só abra o Manual FMG, o banco do PHL (`Acervo PHL\Banco de publis.md`) ou o raio-x do CapCut (`14 - ...`) quando precisar criar gancho, roteiro ou estilo do zero.

## 2. Identificar o tipo e rotear
| Material recebido | Peça | Skill a seguir |
|---|---|---|
| Vídeos de apresentador falando | publi/reel | `edic-a-o-ra-pida-de-publi-fmg` (pipeline `Shared\FMG Edicao Rapida\fmg_edit.py`), refino com `edic-a-o-de-vi-deo-de-boteco` |
| Takes de marca sem roteiro pronto | reel comercial | `edic-a-o-de-reels-comerciais` |
| Fotos/vídeos + notícia ou texto | carrossel/galeria | `galeria-fmg` (título: `carrosse-is-para-instagram`) |
| Card pedindo charge/tirinha | charge | `tirinha-fmg-em-quadrinhos` |
| Logo/texto de referência | overlay | `overlays-de-tela-verde` (cópia pixel a pixel, nunca redesenhar) |
| Ideia solta / meme | meme | gancho do banco do PHL e Manual FMG; 1 imagem 1080x1350 ou reel curto |
Cliente e job: deduzir pelo nome do arquivo, pelo card ou pela pasta. Só perguntar se for impossível deduzir.

## 3. Escolher o estilo de título (antes de produzir)
O André não quer escolher o estilo sem sugestão. Sempre sugira um, com o motivo:
- **Barra azul** (Gotham Black itálica, branca, 10% de margem): publi normal, novidade ou produto.
- **Faixa vermelha** (parede a parede, Gotham Black itálica branca, 10% de margem de cada lado): urgência, prazo ou alerta.
- **Bangers amarela**: meme ou trend.

**Toda pergunta vai em ENQUETE clicável** (ferramenta de pergunta com opções, AskUserQuestion), em sequência, nunca em lista de texto. Recomendada primeiro com "(Recomendado)"; cada pergunta cita o cliente.

**TODO vídeo, absolutamente todos** (bruto, reel, publi, conteúdo, criado do zero com IA): a enquete tem sempre 2 perguntas próprias, nunca escondidas na descrição de outra: **estilo do título** (azul / vermelha / amarela, com o texto sugerido e o motivo) e **estilo de edição** (simples / elaborada, e se tem referência). Se o formato vídeo só sair numa enquete, a próxima enquete traz essas duas antes de roteirizar.

Para pedido curto ("faça uma publi pro X"), não entregue de cara: enquete com material (tem ou cria do zero), formato e 2 ou 3 ideias pesquisadas em trend (recomendada primeiro). Se der vídeo, segue a enquete de título + edição.

Oferta, preço, data e endereço nunca são inventados; se faltarem, pergunte.

## 4. Produzir
- Produção pesada vai para os agentes FMG (Matuê edita, Ryu roteiriza). O Dan coordena e confere. Nunca gastar a conta do Davi Conrado.
- Escolher sozinho tudo que é trivial (trilha, take, ordem) e avisar numa linha.
- Melhorar por conta própria o que estiver fraco (ritmo, enquadramento, texto, som).
- Ritmo padrão do André (medido em 240 projetos CapCut, nota 14): texto/gancho no frame 0; o 1º take segura ~3,5 s; depois takes de 2–3 s (mais curtos em vídeo curto); pop/whoosh no corte; trilha a ~0,5 sob a voz; B-roll ou sticker em cima do que é falado; CTA em texto até o fim.
- Gerar imagens sempre pelo Higgsfield.
- Antes de gerar o título, confirme que o gerador dos 3 estilos está na versão atual da skill; se não estiver, avise o André antes de entregar.

## 5. Conferir antes de mostrar (checklist curto)
- [ ] Título nos 3s, no estilo escolhido: barra azul a ~86% da largura, texto 100% branco, sem sombra, sem @floripamilgrau; faixa vermelha de parede a parede.
- [ ] Margem de 10% de cada lado em todos os estilos de título.
- [ ] Nada a menos de 8–12% da borda, longe dos ícones da direita e do rodapé.
- [ ] Legenda fiel à fala; nomes locais e Dixpara/Ixpia com X.
- [ ] Jump cuts secos, sem corte no meio de palavra; B-roll casado com a fala.
- [ ] Logo do cliente idêntica ao arquivo oficial.
- [ ] Trilha audível até o fim do CTA; sem silêncio no fechamento.
- [ ] Olhar 3–4 frames (início, meio, CTA) e só então entregar.
- [ ] Toda regra da nota 15 aplicada.

## 6. Entregar
- POST (faststart, ≤ limite do IG) e MASTER na pasta do job `CLIENTES\<CLIENTE>\<AAAA-MM>\<JOB>`, mais uma cópia em `OpenBot\Shared\Entregas`, e anexar.
- Resposta de 1–3 linhas: o que foi feito e o que foi decidido sozinho.
- Nunca publicar, nem mandar para o cliente.

## 7. Aprender (obrigatório a cada correção)
Quando o André pedir alteração:
1. Corrigir.
2. Acrescentar uma linha na nota 15 (`data | tipo | erro | regra nova`), em forma de regra geral e não de caso.
3. Se a regra mudar o passo de uma skill, revisar essa skill (só aquele passo).
4. Quando o mesmo erro voltar 2 vezes, subir a regra para o checklist da seção 5.
Objetivo medido: número de rodadas de alteração por peça caindo com o tempo.
