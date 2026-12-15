# Edição rápida de publi FMG

Turns a folder of raw iPhone clips (presenter talking to camera + product shots) into a finished 9:16 reel in the FMG standard.

## Usage

```
python fmg_edit.py --brutos "PASTA_BRUTOS" --cliente "Nome do Cliente" --saida "PASTA_SAIDA" ^
    [--logo logo.png] [--gancho "TÍTULO DO GANCHO" | --gancho-auto] [--musica trilha.mp3] ^
    [--vinheta vinheta_final.mp4] [--corrigir "errado=certo;..."] [--nome PREFIXO] [--reusar-plano] ^
    [--formal] [--zoom 1.12] [--sem-casar-produto] [--titulo "LINHA 1|LINHA 2"] [--alcool] [--sem-sfx] [--sem-musica]
python fmg_conferir.py --saida "PASTA_SAIDA" [--nome PREFIXO] [--ref video_aprovado.mp4]
```

Only `--brutos`, `--cliente` and `--saida` are required. The raw folder is only read, never changed.

## What it does
1. Reads the clips, sorts them by recording time, and converts iPhone HDR (HLG/PQ) to SDR bt709 (zscale + mobius, npl=600, like CapCut).
2. Transcribes with faster-whisper large-v3-turbo (GPU), word by word.
3. Classifies clips as speech or B-roll (speech + YuNet face detection).
4. Chooses the best take for repeated lines, drops false starts, filler, off-mic voices and behind-the-scenes remarks.
5. Hard jump cuts at the word edges (energy refined, never mid-word), and removes inner pauses.
6. Product narration without a face gets covered by the product B-roll shots, **synced to the product he names**: `fmg_produto.py` reads the keywords in the speech (limpeza/limpo, descartáveis/embalagem, papel, bebidas, ...) and a small CLIP model (`modelos/clip`) recognizes what each B-roll take shows. Each keyword pulls the take and the moment that best shows that product; without a match it falls back to the simple split. The reason for every choice goes into the cut plan.
7. Light punch-in (dry zoom 1.12, `--zoom`) alternating on consecutive jump cuts of the same presenter take.
8. Subtitles: Bangers, yellow with black outline, 2–3 words, bottom third, written the way he speaks (pra/pro/pros/tá/tô/né; `--formal` turns it off). No hook title by default; `--gancho "TEXTO"` or `--gancho-auto` adds one at the top for 3.5 s.
9. Logo tag (white pill + logo + client name) at the top right, when `--logo` is given.
10. Music at low volume with ducking under the voice, loudness -14.5 LUFS, end card (`--vinheta`) without silence.
11. Exports `NOME_MASTER.mp4` (1440x2560, ~19 Mbps) and `NOME_POST.mp4` (1080x1920, 8 Mbps, faststart).

### Added 12/12/2026 (FMG Comercial guide)
- `--titulo "LINHA 1|LINHA 2"`: FMG blue bar at the top for the whole video (white Integral CF Heavy, no shadow, no @). **Always 10% margin on each side** (80% width, centred), computed automatically; a long title shrinks the font and warns, it never widens the bar. Standalone: `python fmg_titulo.py "L1|L2" out.png`. Check any exported frame: `python fmg_titulo.py --conferir frame.png` (OK / FORA DA MARGEM). `fmg_edit.py` runs this check itself and writes `margem_titulo` to the report.
- Fixed client logos (`LOGOS_FIXAS` in `fmg_edit.py`): Atacado Litoral uses the full-frame overlay `FMG Acervo Clientes/atacado-litoral/logo_overlay_1440x2560.png`, identical to the approved jobs (top right). With `--titulo` the bar moves below the logo.
- `--alcool`: +18 notice at the bottom for the first 5 s only.
- SFX are automatic via `fmg_sfx.py` (André's feel, learned from 649 CapCut projects): pop + vine-boom on the hook, whoosh 0.2 s before B-roll, pop/click back to the presenter and on punch-ins, click on each new B-roll, ding on `--destaques` words + client name, cash register on prices, no gap > 3.5 s when a cut exists. Plan saved as `NOME_sfx.json` (`[file, t, vol, max_dur, reason]`). `--sem-sfx` turns it off.
- SFX library: `sfx/` (core) + `sfx/capcut/` (114 SFX André used in CapCut, copied from the CapCut cache; catalogue `sfx/capcut/catalogo_sfx.json`). Rules: skill fmg-comercial `referencias/sfx-feeling.md`.
- Without `--musica` a track from `trilhas/` is picked at random; `--sem-musica` turns it off.

## Outputs (in `--saida`)
- `*_MASTER.mp4`, `*_POST.mp4`
- `NOME_plano_de_corte.txt`: readable cut plan (what was kept and discarded and why, B-roll match reason, punch-ins)
- `NOME_legenda.srt`, `NOME_relatorio.json` (every version keeps its own files; use `--nome X_V2` for a new version)
- `_trabalho/`: cache (transcriptions, plan, rendered pieces). Rerunning reuses it.
- After `fmg_conferir.py`: `NOME_conferencia.json` + contact sheets.
- `NOME_qc.json`: FISCAL FMG verdict, written automatically by `fmg_edit.py` (also `fiscal` in the report).

## FISCAL FMG (`fmg_qc.py`): mandatory gate before delivery
`python fmg_qc.py VIDEO_POST.mp4 [--cliente "Atacado Litoral"] [--alcool] [--sfx NOME_sfx.json] [--json out.json] [--sem-titulo]`
Checks format, faststart, loudness (OK −16 to −12 LUFS, target −14.5, calibrated on André's approved videos), last second audible, silence gaps, blue title bar from 0.5 s, 10% title margin on every 1 s frame, yellow subtitle height (centre ~74%, FAIL outside 70-78%: André's rule, never in the middle of the screen) and edge distance, fixed client logo identical, SFX moments per minute (OK 8-32) and largest gap without SFX (AVISO > 6 s). Exit 1 = REPROVADO (do not deliver). AVISO = check by eye. Face-overlap detection is weak: still check text over eyes/mouth by eye.

## Adjusting
- Wrong word in the subtitle: `--corrigir "para=pra;Vais=Vai"` and rerun (fast, from cache).
- Edit `_trabalho/plano.json` by hand and rerun with `--reusar-plano` to keep the manual changes.

## Time
About 3–3.5 min for 13 4K clips → 60 s reel (RTX 3060); product recognition adds ~8 s. About 30 s for a rerun with the same cuts (subtitle fix); a new cut plan re-renders the pieces (~2 min).

## Dependencies
- ffmpeg with zscale/libass (Gyan build via winget)
- Python 3.12: `faster-whisper`, `nvidia-cublas-cu12`, `nvidia-cudnn-cu12`, `opencv-python`, `numpy`, `pillow`
- `onnxruntime`, `tokenizers` (CLIP product recognition)
- `fonts/Bangers-Regular.ttf` (OFL), `modelos/face_detection_yunet_2023mar.onnx`, `modelos/clip/` (Xenova/clip-vit-base-patch32, quantized ONNX)
- `trilhas/`: put royalty-free FMG tracks here (empty for now).
