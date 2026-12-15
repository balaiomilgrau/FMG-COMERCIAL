# SFX com o feeling do André (raio-x do CapCut dele)

Fonte: 649 projetos verticais do CapCut do André (lidos só pra consulta, nunca alterados), 1.035 SFX, 12/12/2026.
O motor é o `Shared\FMG Edicao Rapida\fmg_sfx.py`: o `fmg_edit.py` (simples) e o `modelo_edicao_elaborada.py` (elaborado) já chamam ele.

## A biblioteca (tudo que ele já usou)
- `Shared\FMG Edicao Rapida\sfx\capcut\`: **114 SFX** copiados do cache do CapCut (cópia, nada movido). Catálogo com usos, volume, duração cortada e onde ele põe: `sfx\capcut\catalogo_sfx.json`.
- Os campeões (usos no total / nos últimos 120 dias):

| SFX | Usos | Onde ele põe | Volume |
|---|---|---|---|
| swish_whoosh (large) | 218 / 47 | troca de cena, transição, entrada de B-roll (−0,2 s) | 1,0 |
| pop! (tapping the mouth) | 166 / 29 | corte, overlay, texto que pula | 1,0 |
| click (camera shutter) | 147 / **100** | foto/overlay entrando, corte, punch-in. **O preferido de agora** | 1,0 |
| Ding | 90 / 18 | solto na fala: punchline, palavra-chave | ~0,5 |
| Glitch (sound logo) | 41 / 18 | transição, logo, revelação | 1,0 |
| Shudon (bass impact) | 20 / 13 | revelação, impacto | 1,0 |
| Caixa registradora | 18 / 7 | preço, dinheiro, promoção | ~0,6 |
| Sudawn! (título) | 17 / 17 | riser 0,4 s ANTES da revelação | 1,0 |
| Camera flash | 15 / 15 | corte de impacto, transição | 1,0 |
| vine-boom | 4 / 4 | gancho (junto com pop) | 1,0 |

## Onde colocar (o feeling)
1. **Toda troca de cena leva SFX.** Entrada de B-roll e transição: whoosh 0,2 s antes. Volta pro apresentador: pop ou clique no corte.
2. **Todo texto, chip, sticker ou foto que pula na tela leva SFX.** Pop no texto, clique de câmera na foto. Fotos em sequência: um clique em cada (ele faz clique-clique a 0,1–0,4 s).
3. **Punch-in e jump cut:** pop ou clique no corte (0 a −0,07 s) quando o último SFX já está a ~1,6 s. Na prática dá metade dos cortes, igual ao dele.
4. **Gancho (0 s):** pop junto com vine-boom ou riser.
5. **Revelação** (nome do produto, resultado, preço grande): Sudawn/riser −0,4 s, depois impacto ou Glitch no exato momento. Ding junto é ok.
6. **Fala:** ding na palavra-chave ou punchline (no máximo 1 a cada ~10 s). Caixa registradora quando falar preço ou promoção.
7. **CTA no fim:** whoosh e pop na entrada.
8. **Nunca buraco:** nenhum trecho maior que ~3,5 s sem SFX se tiver corte ali. Take longo sem corte: pop no início de frase nova. *Erro do Pureza: 8–13 s sem nada em cima de troca de cena e jump cut.*
9. **Legenda comum não leva SFX** (ele só põe em 27% delas). SFX é pra coisa que muda na tela ou pra palavra que importa.
10. **Densidade:** vídeo de apresentador com SFX fica entre 12 e 23 por minuto (mediana 17). Publi cheia de chips vai a ~30. O fiscal avisa fora de 8–32 momentos/min e buraco > 6 s.
11. **Empilhar só nos combos dele:** Sudawn→Glitch→corte; pop+vine-boom no gancho; Glitch+Ding na revelação; whoosh+pop no CTA. Fora disso, um SFX por momento.

## Texto e fonte no CapCut dele (recentes)
| Papel | Fontes | Cor | Detalhe |
|---|---|---|---|
| Título | Montserrat, Bangers, Integral CF Heavy | branco ou amarelo #f0ff00 | contorno preto fino; centro ~25% da altura |
| Legenda falada | Bangers, Montserrat, Impact, Integral | amarelo/branco | centro ~70–74% (peito/camiseta), às vezes fundo azul #1c53b6 |
| Texto pontual | Integral CF Heavy, Impact, Bangers | #f0ff00, branco, vermelho #ff001c | anima "Deslizar para cima" e sai com "Fade-out" |
