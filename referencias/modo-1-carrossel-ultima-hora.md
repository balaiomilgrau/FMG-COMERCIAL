# Modo 1: carrossel de última hora

Quando: venda que caiu hoje, publi pra postar hoje ou no fim de semana, sem tempo de gravar. Saída: capa JPG parada + 4 a 7 slides MP4 animados + legenda, tudo 1080x1440. **Meta: prévia em 1 hora.**

Motor: skill `publi-carrossel-fmg` (scripts em `OpenBot\Agents\agent-47b63f5a-49a3-473d-9b3e-45b3b8e1b961\.claude\skills\publi-carrossel-fmg\scripts`). **Nunca desenhar slide à mão nem escrever layout novo**: o trabalho é escolher foto, escrever bem e conferir.

## Kit mínimo (pedir o que faltar numa pergunta só)
1. Card/briefing (Trello, print, áudio).
2. @ do cliente.
3. Oferta concreta: o quê, preço/condição, validade, endereço/link, horário.
4. 5 a 15 fotos/vídeos originais. Sem foto? Acervo `Shared\FMG Acervo Clientes\<cliente>` → material oficial do cliente → ZLATAN busca.
5. Horário de postagem.

## Passo a passo (cronometrado)
| Min | Passo |
|---|---|
| 0–5 | Pasta do job; `python scripts\verificar.py` na 1ª vez |
| 5–15 | Ler o card e separar: o que é **gancho**, **produto**, **oferta**, **onde/quando**, **CTA** |
| 15–25 | 3 manchetes de capa (gancho / oferta direta / situação manezinha). Sem emoji na capa. Card trouxe título? Ele vem primeiro, revisado |
| 25–40 | `roteiro.json` com a sequência abaixo |
| 40–50 | `python scripts\montar.py roteiro.json --previa` → resolver todo aviso do `relatorio.json` |
| 50–60 | Checklist + mostrar a `previa.jpg` |
| depois | Aprovou: `python scripts\montar.py roteiro.json` e copiar pra `03 ENTREGUE\FINAL` |

## Sequência que vende (adaptar ao card, não inventar)
1. **Capa**: promessa clara (modelo `azul`; `vermelha` só pra urgência real tipo "ÚLTIMO DIA"). Manchete com **9–15 palavras em 3 linhas, com verbo**, sem emoji; foto que **prova** a novidade/oferta (pessoa em primeiro plano funciona bem). Obs.: no top 50 do perfil, 22 de 26 capas são faixa vermelha; padrão azul x vermelho em decisão com o André.

Tamanho: mediana do perfil é **6 slides**. Oferta única pode fechar em 2 (capa + onde agir).
2. **Abertura**: situação ou desejo, não a marca seca.
3. **Produto/lugar**: foto forte com 2–4 destaques.
4. **Detalhes que vendem**: `como_funciona` ou fotos.
5. **Oferta**: `numero` (preço/desconto) ou `comparacao`.
6. **Onde e quando**: `mapa` com pino exato (`scripts\onde.py`) ou fachada com `local`.
7. **CTA**: o que fazer agora + `Dixpara pra @cliente` + validade. O último slide **mostra onde agir**: print do perfil + seta + "Dixpara pro @", ou a fachada/rua, ou a tela do app.

Formato dos campos: `publi-carrossel-fmg\referencias\roteiro.md`. Crédito de foto do cliente: `"Foto: <cliente>/Divulgação"`.

## Não esquecer
- Capa parada, texto na tela desde o 1º quadro.
- **Manchete/faixa da capa com 10% de margem de cada lado** (108 px em 1080). Conferir na `previa.jpg`; se encostar, encurta o texto.
- Bebida: +18 e "Beba com moderação" no último slide e na legenda.
- Entregar os arquivos que o script gerou, sem recomprimir.
