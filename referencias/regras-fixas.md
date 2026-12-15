# Regras fixas (nunca mudam)

Fonte: correções do André até 12/12/2026 (nota 15 do FMG Feeling). Se algo aqui brigar com o card do cliente, **o card manda no conteúdo**; estas regras mandam na forma.

## Princípio
Vídeo e carrossel **gostosos de consumir**: pouca informação na tela, só o essencial, foco em retenção. Gancho primeiro, produto depois.

## Título e barra azul
- Título **sempre em cima** (~8,5% do topo), desde o quadro 0, e **SÓ NA RETENÇÃO: sai aos ~5 s. NUNCA o vídeo inteiro** (regra do André, cobrada 2x em 12/2026; `TITULO_SEG` no `fmg_edit.py`).
- Barra azul FMG: texto **100% branco**, **Gotham Black ITÁLICA** (o time prefere Gotham; Integral CF saiu em 14/12/2026), **sem sombra**, centralizado, 2 linhas curtas em CAPS.
- **NUNCA o @floripamilgrau embaixo da barra.**
- Gerador pronto: `python "Shared\FMG Edicao Rapida\fmg_titulo.py" "LINHA 1|LINHA 2" saida.png` (ou `--titulo` no `fmg_edit.py`).
- **3 estilos de título de vídeo** (`--titulo-estilo` no `fmg_edit.py` ou `--estilo` no `fmg_titulo.py`); sugerir sempre um, com motivo, junto da pergunta do estilo de edição:
  - `azul` (padrão): barra azul acima.
  - `vermelha` (**padrão fixo do André, 14/12/2026, sempre assim**): faixa vermelha (#FA0503) **de parede a parede** (largura toda do vídeo), **Gotham Black ITÁLICA**, branca, **sem contorno e sem sombra**, CAPS, centralizada, 2 linhas, mesmo topo. Só o vermelho encosta na borda: o **texto** fica com 10% de margem de cada lado. Pra urgência/notícia/alerta. Nunca Impact.
  - `amarela`: Bangers amarelo (#FFE500) com contorno preto, sem barra. Pra meme/zoeira.
  - Os 3 saem só nos ~5 s de retenção; o `fmg_qc.py` confere margem e saída de qualquer um (`--titulo-estilo`).
- **NUNCA o @floripamilgrau embaixo da barra.**
- Gerador pronto: `python "Shared\FMG Edicao Rapida\fmg_titulo.py" "LINHA 1|LINHA 2" saida.png` (ou `--titulo` no `fmg_edit.py`).
- Título é gancho, não descrição. Fraco: "DRINK AUTÊNTICO MANEZINHO". Aprovado: "CRIAMOS UM NOVO DRINK MANEZINHO".

## ⚠️ MARGEM DO TÍTULO (regra do André, inegociável)
**Todo título, em qualquer peça, fica com no mínimo 10% de margem de cada lado.** Vale pra barra azul do vídeo, faixa de capa de carrossel e qualquer texto de título.

| Formato | Margem mínima de cada lado | Largura máxima do título | Topo do título |
|---|---|---|---|
| Reel 1080x1920 | 108 px | 864 px | ~163 px (8,5%) |
| Reel 1440x2560 | 144 px | 1152 px | ~218 px (8,5%) |
| Carrossel 1080x1440 | 108 px | 864 px | igual ao modelo do `montar.py` |

Como cumprir sem pensar:
1. **Gerar** a barra sempre pelo `fmg_titulo.py` (ou `--titulo` no `fmg_edit.py`). Ele já sai com 10% de cada lado, centralizado. **Nunca** esticar, redimensionar nem reposicionar a barra na mão ou no CapCut.
2. **Texto longo não alarga a barra:** a fonte diminui sozinha. Se ficou pequena demais pra ler, **encurta o título** (2 linhas curtas), não mexe na margem.
3. **Logo fixa no topo** (ex.: Atacado): a logo fica no lugar dela e a barra desce pra baixo, com folga (o boneco não encosta na logo). Nunca encolher a margem pra caber os dois.
4. **Conferir sempre** no vídeo exportado: `python "Shared\FMG Edicao Rapida\fmg_titulo.py" --conferir quadro.png` tem que dar **OK**. O `fmg_edit.py` já faz isso sozinho e grava `margem_titulo` no relatório; se der "FORA DA MARGEM", não entrega.
5. Barra feita por outro caminho (modo 4, carrossel, CapCut): exportar um quadro e medir do mesmo jeito. Faixa vermelha o conferidor não lê: medir no olho com guia (linha a 10% de cada lado).

## Área segura do Instagram
- IG corta ~5% de cada lado. Por isso a margem do título é 10% (folga em cima do corte).
- Legenda, logo, chips e selos: nada a menos de 8–12% da borda; longe da coluna de ícones (direita) e do rodapé (nome/descrição).

## Legenda falada (vídeo)
- ⚠️ **POSIÇÃO (regra do André, inegociável): NUNCA no meio da tela.** Embaixo, na altura do peito/camiseta de quem fala: **centro em ~74% da altura**, aceito 70–78% (1080x1920 ≈ 1420 px; 1440x2560 ≈ 1895 px). Gerar pelo `fmg_edit.py` (constante `LEGENDA_CENTRO`) e conferir com `fmg_qc.py`, que reprova fora da faixa.
- Bangers, **amarelo com contorno escuro**, 2–3 palavras por vez, escrita do jeito que ele fala (pra, tá, tô).
- Fiel à fala. Palavra duvidosa: conferir com o modelo maior; manezês na dúvida, perguntar.
- Não cobrir rosto nem produto (ajusta um pouco dentro da faixa 70–78%; nunca sobe pro meio).
- **Porcentagem sempre com símbolo**: "50%", "0%". Nunca "POR CENTO" (regra do André, 15/12/2026).

## Mascarado FMG (regra do André, pro resto da vida)
- A máscara é a **marca do FMG**. Quem usa é sempre **"o mascarado"**, **NUNCA "anônimo"** (título, texto, legenda, nome de arquivo).
- Nem narrar o óbvio ("o mascarado foi lá…", "o mascarado cansou do…"). O texto tem que ter **humor** ou **puxar a promoção/oferta** (ex.: "Teu óculos velho tá com os dias contados", "O difícil é escolher uma só").

## Gírias
- **Dixpara** e **Ixpia** sempre com X. Escrever **"seu"**, nunca "seo". **NUNCA "parça".**
- Só o manezês de `girias-manezes.md` + "raça".
- **Nunca ofender o espectador**: xingamento de brincadeira (istepô, tanso, mazanza) só pra personagem ou situação. Se a fala xinga o público, corta.

## Ritmo e som (vídeo)
- **Jump cuts secos** entre palavras, nunca no meio da palavra; tirar respiro e pausa.
- 1º take segura o gancho ~3,5 s; depois takes de 2–3 s.
- **Todo vídeo leva trilha e SFX.** Trilha **bem abaixo da voz** (no elaborado `musica_vol` ~0,11 + `duck` ~0,65; a voz tem que sobrar), **até o fim**, variar a música a cada vídeo.
- **Aproveitar TODAS as falas de atuação** dos brutos (só bastidor fica de fora). Trecho longo sem voz = falta fala (regra do André, 15/12/2026).
- **Bruto sem fala pra câmera** = take de gesticulação pra narração depois: o som do bruto (ambiente, conversa) **nunca entra**. Sem narração enviada, sai só trilha + SFX + texto.
- **Nunca mostrar o personagem se preparando**: todo take entra depois que a atuação começa (conferir quadro a quadro).
- **Takes do roteiro**: cada item da coluna "Imagem" do roteiro aparece, passando em camadas sob a fala (~1–1,5 s cada).
- **Frase na tela só se for muito boa** (1–2 por vídeo) e **sempre em cima, na área do título**, nunca no meio da imagem.
- SFX com o feeling do André (raio-x de 649 projetos CapCut, ver `sfx-feeling.md`): **toda troca de cena** (whoosh −0,2 s; pop/clique na volta) e **todo texto/foto que pula** (pop; clique de câmera na foto) levam SFX; jump cut/punch-in com pop/clique quando o último está a ~1,6 s; ding na palavra-chave; caixa no preço; riser −0,4 s + impacto na revelação. **Nenhum buraco > 3,5 s sem SFX se tiver corte ali.** Densidade dele: 12–23/min (publi cheia de chips até ~30). Biblioteca: `Shared\FMG Edicao Rapida\sfx` (+ `sfx\capcut\`, 114 SFX). Motor: `fmg_sfx.py`.
- Volume final −14,5 LUFS. Sem silêncio no fechamento.

## Cor
- iPhone vem em HDR (HLG). Sempre tone mapping com **npl=600** (já embutido nos scripts). Conferir brilho médio contra uma edição aprovada.

## Bebida alcoólica
- Aviso "BEBA COM MODERAÇÃO. VENDA PROIBIDA PARA MENORES DE 18 ANOS." **só nos 5 primeiros segundos**, no rodapé (vídeo: `--alcool`). Carrossel: no último slide e na legenda.

## Fotos e imagens
- Ver `regra-imagens.md`. Material de divulgação do próprio cliente: liberado, crédito "Foto: <cliente>/Divulgação".
- Foto com dono sem ligação com o cliente: não usar, **nunca recriar com IA**. Sem IA de figura pública ou de produto real.
- Pesquisa de foto/dado: delegar ao ZLATAN.
- **NUNCA take horizontal encaixado no vertical com borda/fundo borrado** (ex.: vídeo oficial da marca em 16:9 com blur em cima e embaixo). Regra do André, 15/12/2026, pro resto da vida. Cobrir com take REAL do produto (ex.: o carro na loja, do acervo), em vertical cheio. Se só existir material horizontal, cortar em 9:16 cheio ou pedir take ao André.
- Carrossel de confronto/jogo = pôster (recortes grandes, VS amarelo na faixa azul inclinada, pílula de data). Mapa = zoom no bairro com pino. Preço = card com ícones. Fotos nítidas, atuais, sem repetir a da capa.

## Cenas com IA (reel de retenção, aprendizado Koerich "O Natal chegou em Floripa", 15/12/2026)
- **Lugar real de Floripa, nunca genérico** (regra do André): ponto que o manezinho reconhece (Ponte Hercílio Luz, Beira-Mar Norte, Lagoa vista do Mirante, Joaquina...). Na cena da loja, usar a **fachada real do cliente** (foto do acervo) como referência.
- **Área do título livre** (regra do André): enquanto o título está na tela (~5 s), nada importante (personagem, trenó, produto) entra no terço de cima. Já pedir isso no prompt da imagem ("upper third only clean sky") e conferir os quadros do vídeo com uma guia em 25% da altura.
- Fluxo: imagem no Higgsfield Nano Banana Pro (9:16, 2K, 4 por vez) → André aprova → vídeo no Seedance 2.5 (5 s, 9:16, 1080p, áudio off), prompt em inglês "@Image 1 is the first frame...", 1 movimento de câmera, "one continuous take, no cuts" (skill `prompts-de-vi-deo-seedance`).
- Rodapé discreto: "imagens ilustrativas geradas por IA".
- Narração do comercial: o André grava. Abertura amarra a cena IA com a marca em manezês (ex.: "Se tem Natal em Floripa, o Papai Noel tem parada no Koerich, né, mô quirido!") e depois vem a oferta.

## Logo do cliente
- Cópia **pixel a pixel** do arquivo oficial. Nunca redesenhar.
- **Atacado Litoral** (regra do André, pra sempre): logo **absolutamente idêntica** aos projetos aprovados: tarja branca (logo vermelha + "Atacado Litoral"), **topo à direita dentro das margens**, o vídeo todo. Em 1440x2560: tarja x 681–1335, y 157–274. Arquivo: `Shared\FMG Acervo Clientes\atacado-litoral\logo_overlay_1440x2560.png` (tela cheia, sobrepõe em 0,0). O `fmg_edit.py --cliente "Atacado Litoral"` aplica sozinho; com `--titulo` a barra desce pra baixo da tarja.
- **Atacado Litoral, CTA final animado** (regra do André, 14/12/2026, todo vídeo): depois da última fala entra o motion oficial do cliente: fitas vermelhas, logo "Atacado Litoral", "+10mil itens para sua empresa ou casa", caminhão "Entrega rápida em toda Grande Florianópolis". São 7 s, 1080x1920, sem som próprio (a trilha continua por baixo, com SFX de whoosh na entrada e no caminhão). Arquivo: `Shared\FMG Acervo Clientes\atacado-litoral\cta_final_motion_1080x1920.mp4`. Corte seco ou flash da última cena pro CTA, **sem a logo fixa e sem legenda por cima**. Substitui a cartela de texto do modelo.
- **CTA animado em todo cliente** (regra do André, 14/12/2026): todo **reel** de publi fecha com um CTA animado do cliente, no padrão do Atacado Litoral (galeria/carrossel não precisa: lá o último slide é o CTA parado) (5–8 s, 1080x1920, logo + oferta fixa da marca + onde comprar, sem som próprio, whoosh+pop na entrada). Fluxo: (1) procurar `cta_final_motion_1080x1920.mp4` em `Shared\FMG Acervo Clientes\<cliente>\` e reusar; (2) não tem? criar uma vez: no PC, grátis, copiando `Shared\FMG Edicao Rapida\cta_motion_modelo.py` (fundo da marca com raios, logo vetor pulando num card, faixa Dixpara, chips de onde comprar, @ digitando; troca só cores, logo e textos), ou no Higgsfield (skill `higgsfield-vibe-motion` = Remotion com texto nítido, preferida; `higgsfield-motion-design` só se precisar de 3D/cena), com logo oficial pixel a pixel, textos só do card/site do cliente (nunca inventar oferta), Dixpara @cliente; (3) mostrar ao André, e só depois de aprovado salvar no acervo com esse nome, que o motor `modelo_edicao_camadas.py` cola sozinho. Gerações do Higgsfield: apagar só as minhas (hf_). Sem crédito ou sem aprovação: cartela de texto do modelo, e avisar.
- Cliente novo com logo fixa: recortar dos vídeos aprovados (mediana de vários quadros + máscara), salvar overlay de tela cheia no acervo e registrar em `LOGOS_FIXAS` no `fmg_edit.py`.

## Segurança
- Downloads: só ler ou copiar (projetos do CapCut apontam pra lá).
- Trello: só leitura. Instagram/Facebook: nunca na conta pessoal do André.
- Não publicar, não mandar pro cliente.
