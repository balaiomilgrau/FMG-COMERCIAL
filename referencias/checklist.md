# Checklist único (antes de mostrar qualquer coisa)

## Conteúdo
- [ ] Fiel ao card: nada inventado (fala, preço, data, endereço, promessa).
- [ ] Toda informação do card/takes está na peça (preços, itens, data, local, onde comprar).
- [ ] Título é gancho (dá vontade de ver), não descrição.
- [ ] Dixpara/Ixpia com X, "seu" (nunca "seo"), nada de "parça", ninguém xinga o espectador.
- [ ] Nomes próprios e de lugar conferidos.
- [ ] Máscara FMG = "o mascarado", NUNCA "anônimo"; texto com humor ou puxando a promo, sem narrar o óbvio ("o mascarado foi lá").
- [ ] Comparado com o exemplo do mesmo modo em `exemplos\` (folha de quadros): no mínimo no mesmo nível.

## Visual
- [ ] Título em cima desde o quadro 0; barra azul branca, sem sombra, sem @floripamilgrau.
- [ ] **Margem do título ≥ 10% de cada lado** (`fmg_titulo.py --conferir quadro.png` = OK, ou `margem_titulo.ok` no relatório do `fmg_edit`).
- [ ] Nada a menos de 8–12% da borda; longe dos ícones da direita e do rodapé.
- [ ] Texto não cobre olho, boca nem produto.
- [ ] Logo do cliente idêntica ao oficial (Atacado: mesma tarja, mesmo tamanho e posição dos aprovados).
- [ ] Atacado Litoral: vídeo fecha com o CTA animado oficial (`cta_final_motion_1080x1920.mp4`), sem logo fixa nem legenda por cima.
- [ ] Reel de qualquer cliente (galeria não precisa): fecha com CTA animado do acervo (`<cliente>\cta_final_motion_1080x1920.mp4`); sem CTA no acervo, criar no Higgsfield Vibe Motion e aprovar com o André (`regras-fixas.md`, "CTA animado em todo cliente").
- [ ] Um texto por vez sobre a cena; nada empilhado.
- [ ] Fotos nítidas, atuais, com crédito; nenhuma IA de pessoa/produto real.
- [ ] Tela limpa: só o essencial.

## Vídeo
- [ ] **Fiscal FMG** (`fmg_qc.py VIDEO_POST.mp4`) sem nenhum REPROVA; cada AVISO olhado no olho.
- [ ] **Legenda amarela NUNCA no meio da tela**: centro em ~74% da altura (peito/camiseta), aceito 70–78%.
- [ ] Jump cuts secos, nenhum corte no meio de palavra, nenhum rabo de palavra.
- [ ] B-roll casado com o que está sendo falado, e **todo take listado no roteiro aparece** (camadas sob a fala).
- [ ] **Nenhum take mostra o personagem se preparando** antes de atuar (folha de quadros no início de cada take).
- [ ] Frases de impacto: no máximo 1–2, só as muito boas, **em cima na área do título**, nunca no meio da imagem.
- [ ] Trilha claramente abaixo da voz (ouvir um trecho falado: a música não disputa).
- [ ] Legenda amarela com contorno, igual à fala (rodar Whisper no final).
- [ ] Trilha audível do começo ao fim; SFX em toda troca de cena e todo texto/foto que pula, nenhum buraco > 3,5 s com corte dentro (fiscal: maior buraco ≤ 6 s).
- [ ] Brilho perto de uma edição aprovada (HDR com npl=600).
- [ ] −14,5 LUFS (aceito −16 a −12, faixa dos aprovados do André), último segundo com som, nada indesejado no último quadro.
- [ ] Bebida: aviso +18 só nos 5 primeiros segundos.
- [ ] POST 1080x1920 com faststart + MASTER guardado.

## Carrossel
- [ ] Capa parada, sem emoji, manchete com promessa (9–15 palavras, 3 linhas, com verbo).
- [ ] Último slide mostra onde agir (print do perfil + seta, fachada ou app).
- [ ] Todo aviso do `relatorio.json` resolvido.
- [ ] Último slide com CTA + @cliente (+ "Beba com moderação" se for bebida).
- [ ] Legenda do post pronta em texto puro.

## Erros que já voltaram 2x (sobem pra cá)
- Título descritivo em vez de gancho.
- Vídeo sem trilha/SFX.
- Trilha alta disputando com a voz ("continua muito alta", Atacado 14/12).
