"""Põe SFX num vídeo pronto (vídeo copiado, só o áudio é refeito).
Uso: python add_sfx.py entrada.mp4 saida.mp4 plano.json
plano.json = [["click_camera", 5.667, 0.6], ["whoosh", 21.53, 0.5], ...]  (nome do arquivo sem .mp3, segundo, volume)
Padrão do André (734 projetos CapCut): pop/click EXATAMENTE no corte; whoosh e glitch começam ~0,17-0,2 s ANTES do corte;
ding na entrada do texto/destaque; ~7-8 SFX por minuto."""
import json, subprocess, sys, os
src, out, plan = sys.argv[1], sys.argv[2], json.load(open(sys.argv[3], encoding="utf-8"))
here = os.path.dirname(os.path.abspath(__file__))
cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", src]
fc = []
for i, (n, t, v) in enumerate(plan, 1):
    cmd += ["-i", os.path.join(here, n + ".mp3")]
    ms = max(0, int(t * 1000))
    fc.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,volume={v},adelay={ms}|{ms}[s{i}]")
ins = "[0:a]" + "".join(f"[s{i}]" for i in range(1, len(plan) + 1))
fc.append(f"{ins}amix=inputs={len(plan)+1}:duration=first:normalize=0,alimiter=limit=0.95[a]")
cmd += ["-filter_complex", ";".join(fc), "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out]
subprocess.run(cmd, check=True); print("ok", out)
