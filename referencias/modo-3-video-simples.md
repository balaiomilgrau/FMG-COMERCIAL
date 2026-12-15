# Modo 3: vídeo simples (1 comando)

Quando: apresentador falando pra câmera + takes de produto, e a pessoa escolheu **simples**. Saída: reel 9:16 com cortes secos, legenda amarela, barra azul no topo, trilha, SFX, logo do cliente.

## Passo a passo
1. **Copiar** os brutos pra `01 BRUTOS` (ou apontar direto pro Downloads, que o script só lê).
2. **Escolher o título** (gancho, 2 linhas curtas). Ver `ganchos-e-legenda.md`. A barra sai sozinha com **10% de margem de cada lado**; se o script avisar "título longo demais", encurta o texto.
3. **Rodar** (pasta `OpenBot\Shared\FMG Edicao Rapida`):
```
python fmg_edit.py --brutos "<01 BRUTOS>" --cliente "<Cliente>" --saida "<02 PROJETO>" ^
  --titulo "LINHA 1|LINHA 2" [--titulo-estilo azul|vermelha|amarela] --logo "<logo oficial.png>" [--alcool] [--musica trilha.mp3]
```
   - Sem `--musica`, sorteia uma de `trilhas\` (Pixabay, uso comercial livre). Pra música própria (Dazaranha etc.), passar o arquivo.
   - SFX entram sozinhos pelo `fmg_sfx.py` (feeling do André: pop+vine-boom no gancho, whoosh na entrada de B-roll, pop/clique na volta e nos punch-ins, clique em cada B-roll novo, ding nas palavras de `--destaques "zero,promo"` + nome do cliente, caixa no preço, tapa-buraco). `--sem-sfx` desliga. Regras: `sfx-feeling.md`.
   - `--alcool` = aviso +18 nos 5 primeiros segundos.
   - `--vinheta final.mp4` cola cartela no fim. Padrão: `--vinheta "Shared\FMG Acervo Clientes\<cliente>\cta_final_motion_1080x1920.mp4"` (CTA animado do cliente; sem ele, criar no Higgsfield, ver `regras-fixas.md`).
4. **Ler** `<NOME>_plano_de_corte.txt`: o que entrou, o que saiu e por quê. Fala do público xingada, bastidor, falso começo: tem que estar em DESCARTADO.
5. **Conferir**: `python fmg_conferir.py --saida "<02 PROJETO>" --nome <NOME> [--ref edicao_aprovada.mp4]`. Gera transcrição do final, folha de contato e brilho contra a referência.
6. **Corrigir rápido** (reusa cache, ~30 s):
   - palavra errada: `--corrigir "errado=certo;Dispara=Dixpara"`
   - corte errado: editar `_trabalho\plano.json` e rodar com `--reusar-plano`
   - versão nova sem apagar a anterior: `--nome CLIENTE_V2`
7. **Entregar** o `_POST.mp4` (1080x1920, faststart) e guardar o `_MASTER.mp4`.

## O que o script já faz sozinho
HDR → SDR (npl=600), transcrição palavra a palavra, escolha do melhor take, corte entre palavras, punch-in 1,12 nos jump cuts, B-roll casado com o produto falado, legenda Bangers amarela centrada em ~74% da altura (peito; nunca no meio da tela), trilha com ducking, −14,5 LUFS, MASTER + POST.

## O que é com você
- Título bom (o script não inventa gancho).
- Olhar os quadros: título não cobre rosto, legenda não cobre produto, logo idêntica.
- Relatório: `margem_titulo.ok` tem que ser `true` e `fiscal` não pode ser `REPROVADO` (o script roda o `fmg_qc.py` sozinho no POST e grava `<NOME>_qc.json`). Reprovado = corrige e roda de novo com `--reusar-plano`. Aviso = olhar no olho.
- Ouvir o começo e o fim: fala cortada? silêncio no final?
- Melhorar o que estiver fraco e avisar em uma linha.

## Tempo
~3 min pra 13 clipes 4K (RTX 3060); ~30 s pra refazer com o mesmo corte.
