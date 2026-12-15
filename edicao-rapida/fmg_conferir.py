# -*- coding: utf-8 -*-
"""
Confere um reel gerado pelo fmg_edit.py (e compara com uma referencia aprovada, se houver).
  python fmg_conferir.py --saida "PASTA_SAIDA" [--nome PREFIXO] [--ref "video_aprovado.mp4"]
  (sem --nome usa o relatorio mais recente da pasta)
Checa: cortes no meio de palavra (energia no ponto de corte + retranscricao), legenda x fala,
brilho medio (YAVG), loudness (LUFS), duracao, ritmo (planos/min), formato. Gera conferencia.json e
folhas de contato (1 quadro/s) pra olhar.
"""
import argparse, json, os, re, subprocess, sys, glob
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import fmg_edit as fe  # noqa


def yavg(path, fps=2):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf",
                        f"fps={fps},scale=360:640,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-",
                        "-an", "-f", "null", "-"], capture_output=True, text=True)
    return [float(x) for x in re.findall(r"YAVG=([\d.]+)", r.stdout)]


def cenas(path, thr=0.30):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf",
                        f"scale=270:480,select='gt(scene,{thr})',metadata=print:file=-", "-an", "-f", "null", "-"],
                       capture_output=True, text=True)
    return [float(x) for x in re.findall(r"pts_time:([\d.]+)", r.stdout)]


def folha(path, out, cols=10):
    d = float(fe.ffprobe_json(path)["format"]["duration"])
    rows = int(np.ceil(d / cols))
    ff = "fontfile='C\\:/Windows/Fonts/arial.ttf'"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vf",
                    f"fps=1,scale=216:384,drawtext={ff}:text='%{{pts\\:hms}}':fontcolor=white:fontsize=18:box=1:boxcolor=black,"
                    f"tile={cols}x{rows}", "-frames:v", "1", out])


def info(path):
    j = fe.ffprobe_json(path)
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    return dict(dur=round(float(j["format"]["duration"]), 2), w=v["width"], h=v["height"],
                fps=v["r_frame_rate"], mb=round(os.path.getsize(path) / 1e6, 1),
                kbps=round(int(j["format"]["bit_rate"]) / 1000), trc=v.get("color_transfer"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", required=True)
    ap.add_argument("--ref")
    ap.add_argument("--nome")
    ap.add_argument("--modelo", default="large-v3-turbo")
    a = ap.parse_args()
    trab = os.path.join(a.saida, "_trabalho")
    if a.nome:
        rp = os.path.join(a.saida, f"{a.nome}_relatorio.json")
    else:
        rels = glob.glob(os.path.join(a.saida, "*relatorio.json"))
        rp = max(rels, key=os.path.getmtime)
    rel = json.load(open(rp, encoding="utf-8"))
    pre = (rel.get("nome") or a.nome or "") and (rel.get("nome") or a.nome) + "_"
    plano = json.load(open(os.path.join(trab, "plano.json"), encoding="utf-8"))
    master, post = rel["master"], rel["post"]
    R = dict(master=info(master), post=info(post))
    R["punch_in"] = sum(1 for p in plano.get("video", []) if p.get("zoom", 1.0) > 1.001)
    R["broll_casado"] = [dict(t=r["t0"], src=r["src"], motivo=r.get("motivo", "")) for r in plano.get("regioes_broll", [])]

    # 1) energia nos pontos de corte (no bruto): corte dentro de palavra = energia alta
    aud = os.path.join(trab, "audio")
    problemas = []
    for k, tr in enumerate(plano["trechos"]):
        x, sr = fe.ler_wav(os.path.join(aud, os.path.splitext(tr["clip"])[0] + "_48k.wav"))
        env = fe.envelope(x, sr)
        fala = np.percentile(env, 92)
        for lado, t in (("entrada", tr["ini"]), ("saida", tr["ini"] + tr["n"] / plano["fps"])):
            i = int(t / 0.01)
            w = env[max(0, i - 2):i + 3]
            if len(w) == 0:
                continue
            db = float(np.max(w) - fala)
            if db > -12:
                problemas.append(dict(trecho=k, clip=tr["clip"], lado=lado, t_bruto=round(t, 2),
                                      t_saida=tr["t0"] if lado == "entrada" else tr["t1"], db_vs_fala=round(db, 1)))
    R["cortes_com_voz"] = problemas

    # 2) retranscreve a voz montada e compara com o plano (palavra cortada some ou muda)
    from faster_whisper import WhisperModel
    try:
        import nvidia
        for b in nvidia.__path__:
            for s in ("cublas", "cudnn"):
                p = os.path.join(b, s, "bin")
                if os.path.isdir(p):
                    os.add_dll_directory(p); os.environ["PATH"] = p + os.pathsep + os.environ["PATH"]
    except Exception:
        pass
    try:
        m = WhisperModel(a.modelo, device="cuda", compute_type="float16")
        segs, _ = m.transcribe(os.path.join(trab, "voz_bruta.wav"), language="pt", word_timestamps=True,
                               condition_on_previous_text=False)
        segs = list(segs)
    except Exception:
        m = WhisperModel(a.modelo, device="cpu", compute_type="int8")
        segs, _ = m.transcribe(os.path.join(trab, "voz_bruta.wav"), language="pt", word_timestamps=True,
                               condition_on_previous_text=False)
        segs = list(segs)
    ouvidas = [dict(w=w.word.strip(), s=w.start, e=w.end) for s in segs for w in (s.words or [])]
    plan_w = [w for tr in plano["trechos"] for w in tr["palavras"]]
    # jeito falado (pra/ta/to) conta como a mesma palavra dos dois lados
    um = {fe.norm(x): fe.norm(y) for x, y in fe.COLOQUIAL if " " not in x}
    A = [um.get(fe.norm(w["w"]), fe.norm(w["w"])) for w in plan_w]
    B = [um.get(fe.norm(w["w"]), fe.norm(w["w"])) for w in ouvidas]
    import difflib
    sm = difflib.SequenceMatcher(None, A, B, autojunk=False)
    dif = []
    iguais = 0
    offs = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            iguais += i2 - i1
            for i, j in zip(range(i1, i2), range(j1, j2)):
                offs.append(ouvidas[j]["s"] - plan_w[i]["ts"])
        else:
            dif.append(dict(op=op, plano=" ".join(plan_w[i]["w"] for i in range(i1, i2)),
                            ouvido=" ".join(ouvidas[j]["w"] for j in range(j1, j2)),
                            t=round(plan_w[i1]["ts"] if i1 < len(plan_w) else 0, 2)))
    R["legenda_x_fala"] = dict(palavras_plano=len(A), palavras_ouvidas=len(B),
                               acerto_pct=round(100 * iguais / max(1, len(A)), 1),
                               atraso_medio_legenda_s=round(float(np.median(offs)), 3) if offs else None,
                               atraso_p90_s=round(float(np.percentile(np.abs(offs), 90)), 3) if offs else None,
                               diferencas=dif)

    # 3) brilho, loudness, ritmo
    y = yavg(master)
    R["brilho_yavg"] = dict(media=round(float(np.mean(y)), 1),
                            ate_fim_fala=round(float(np.mean(y[:int(plano["dur_fala"] * 2)])), 1))
    R["lufs"] = float(fe.medir_lufs(master)["input_i"])
    c = cenas(master)
    R["planos"] = dict(cortes_detectados=len(c), por_min=round(len(c) / (R["master"]["dur"] / 60), 1))
    folha(master, os.path.join(a.saida, f"{pre}folha_contato_teste.png"))
    if a.ref:
        yr = yavg(a.ref)
        n = min(len(y), len(yr))
        cr = cenas(a.ref)
        R["referencia"] = dict(info=info(a.ref), brilho_media=round(float(np.mean(yr)), 1),
                               brilho_ate_fim_fala=round(float(np.mean(yr[:int(plano["dur_fala"] * 2)])), 1),
                               lufs=float(fe.medir_lufs(a.ref)["input_i"]),
                               planos=dict(cortes_detectados=len(cr), por_min=round(len(cr) / (float(fe.ffprobe_json(a.ref)["format"]["duration"]) / 60), 1)),
                               brilho_por_5s=dict(teste=[round(float(np.mean(y[i:i + 10])), 1) for i in range(0, len(y), 10)],
                                                  ref=[round(float(np.mean(yr[i:i + 10])), 1) for i in range(0, len(yr), 10)]))
        folha(a.ref, os.path.join(a.saida, f"{pre}folha_contato_referencia.png"))
    json.dump(R, open(os.path.join(a.saida, f"{pre}conferencia.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(R, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
