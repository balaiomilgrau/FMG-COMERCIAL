# -*- coding: utf-8 -*-
"""
FMG Edicao Rapida de publi
Brutos do iPhone (fala pra camera) -> reel 9:16 no padrao Floripa Mil Grau.

Uso minimo:
  python fmg_edit.py --brutos "PASTA" --cliente "Nome do Cliente" --saida "PASTA_SAIDA"
Opcionais: --titulo "LINHA 1|LINHA 2" [--titulo-estilo azul|vermelha|amarela]  --alcool (+18 nos 5 s)  --sem-sfx  --sem-musica
           --logo PNG  --gancho "TEXTO" | --gancho-auto  --musica MP3  --vinheta MP4  --corrigir "errado=certo;..."
           --formal (sem pra/ta/to/ne)  --zoom 1.12 (punch-in; 1 desliga)  --sem-casar-produto  --nome PREFIXO

Etapas (cache em SAIDA/_trabalho, rodar de novo reaproveita):
 1. le os brutos, ordena pela data de gravacao, detecta HDR (HLG) e se o clipe tem fala
 2. transcreve com faster-whisper (palavra por palavra)
 3. plano de corte: tira respiracoes/pausas, takes repetidos e falsos comecos; corte sempre entre palavras
    (borda refinada pela energia do audio). Clipes sem fala viram B-roll por cima da narracao.
 4. renderiza (tone mapping HLG->BT.709 npl=600), legenda Bangers amarela, gancho, logo, trilha com ducking
 5. exporta NOME_MASTER 1440x2560 (~20 Mbps) e NOME_POST 1080x1920 (faststart) + NOME_plano_de_corte.txt,
    NOME_legenda.srt, NOME_relatorio.json (B-roll casado com o produto citado via fmg_produto.py)
Edite SAIDA/_trabalho/plano.json e rode com --reusar-plano pra refazer so a renderizacao.
"""
import argparse, json, os, re, subprocess, sys, time, unicodedata, wave, difflib, shutil
os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")  # o opencv 5 avisa a toa no terminal
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import numpy as np
import random
import fmg_produto
import fmg_titulo

AQUI = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(AQUI, "fonts")
FPS = 30
TITULO_SEG = 5.0   # título (barra azul) só na retenção: some aos 5 s. NUNCA o vídeo inteiro (regra do André)
W, H = 1440, 2560
VIDEO_EXT = (".mov", ".mp4", ".m4v")
TONEMAP = ("zscale=tin=arib-std-b67:min=bt2020nc:pin=bt2020:rin=tv:t=linear:npl=600,format=gbrpf32le,"
           "zscale=p=bt709,tonemap=mobius:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p")
PQ_TONEMAP = TONEMAP.replace("arib-std-b67", "smpte2084").replace("npl=600", "npl=300")
FILLERS = {"é", "e", "ã", "ãh", "ah", "eh", "hm", "hum", "uh", "vai", "valendo", "gravando", "pera",
           "ok", "beleza", "isso", "tá", "ta", "de", "novo", "pô", "po", "então", "né"}

T0 = time.time()
TEMPOS = {}


def log(*a):
    print(f"[{time.time()-T0:6.1f}s]", *a, flush=True)


_NVENC = None


def tem_nvenc():
    """True se o ffmpeg consegue usar a placa NVIDIA (h264_nvenc). Testa uma vez so."""
    global _NVENC
    if _NVENC is None and os.environ.get("FMG_CPU") == "1":  # teste: forca o caminho sem NVIDIA
        _NVENC = False
        print("AVISO: FMG_CPU=1, exportando pela CPU (libx264).", flush=True)
    if _NVENC is None:
        r = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=256x256:r=30", "-frames:v", "3",
                            "-c:v", "h264_nvenc", "-f", "null", "-"], capture_output=True)
        _NVENC = r.returncode == 0
        if not _NVENC:
            print("AVISO: sem placa NVIDIA (h264_nvenc); exportando pela CPU (libx264), mais lento.", flush=True)
    return _NVENC


def ajustar_encoder(cmd):
    """PC sem NVIDIA: troca h264_nvenc por libx264 com qualidade equivalente. Com NVIDIA, nao muda nada."""
    if not cmd or "ffmpeg" not in os.path.basename(str(cmd[0])).lower() or "h264_nvenc" not in cmd or tem_nvenc():
        return cmd
    out, i, crf = [], 0, False
    so_nvenc = {"-rc", "-multipass", "-tune:v"}
    while i < len(cmd):
        a = cmd[i]
        nxt = cmd[i + 1] if i + 1 < len(cmd) else None
        if a == "-c:v" and nxt == "h264_nvenc":
            out += ["-c:v", "libx264"]; i += 2; continue
        if a == "-preset" and nxt in ("p1", "p2", "p3", "p4", "p5", "p6", "p7"):
            out += ["-preset", "medium"]; i += 2; continue
        if a == "-cq":
            out += ["-crf", str(int(float(nxt)) + 3)]; crf = True; i += 2; continue
        if a in so_nvenc:
            i += 2; continue
        if a == "-b:v" and nxt == "0":
            i += 2; continue
        out.append(a); i += 1
    return out


def run(cmd, quiet=True):
    cmd = ajustar_encoder(cmd)
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print(" ".join(cmd)[:2000]); print(r.stderr[-3000:])
        raise RuntimeError("ffmpeg falhou")
    return r.stdout


def ffprobe_json(path):
    out = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", path])
    return json.loads(out)


# ---------------------------------------------------------------- 1. brutos
def ler_brutos(pasta):
    clips = []
    for nome in sorted(os.listdir(pasta)):
        if not nome.lower().endswith(VIDEO_EXT):
            continue
        p = os.path.join(pasta, nome)
        j = ffprobe_json(p)
        v = next(s for s in j["streams"] if s["codec_type"] == "video")
        a = next((s for s in j["streams"] if s["codec_type"] == "audio"), None)
        rot = 0
        for sd in v.get("side_data_list", []) or []:
            if "rotation" in sd:
                rot = int(sd["rotation"])
        w, h = int(v["width"]), int(v["height"])
        if abs(rot) in (90, 270):
            w, h = h, w
        tags = j["format"].get("tags", {})
        data = tags.get("com.apple.quicktime.creationdate") or tags.get("creation_time") or ""
        try:
            ts = datetime.fromisoformat(data.replace("Z", "+00:00")[:25].replace("-0300", "-03:00")).timestamp()
        except Exception:
            ts = os.path.getmtime(p)
        clips.append(dict(nome=nome, path=p, dur=float(j["format"]["duration"]), w=w, h=h,
                          trc=v.get("color_transfer", ""), tem_audio=a is not None, ts=ts, data=data))
    clips.sort(key=lambda c: (c["ts"], c["nome"]))
    return clips


def extrair_audio(c, trab):
    d = os.path.join(trab, "audio"); os.makedirs(d, exist_ok=True)
    base = os.path.splitext(c["nome"])[0]
    w16, w48 = os.path.join(d, base + "_16k.wav"), os.path.join(d, base + "_48k.wav")
    if not os.path.exists(w48):
        if c["tem_audio"]:
            run(["ffmpeg", "-v", "error", "-y", "-i", c["path"], "-vn", "-ac", "1", "-ar", "48000", w48])
        else:
            run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", str(c["dur"]), w48])
    if not os.path.exists(w16):
        run(["ffmpeg", "-v", "error", "-y", "-i", w48, "-ar", "16000", w16])
    c["w16"], c["w48"] = w16, w48


def ler_wav(p):
    with wave.open(p) as f:
        x = np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        return x, f.getframerate()


# ---------------------------------------------------------------- 2. transcricao
def transcrever(clips, trab, cliente, modelo):
    pend = [c for c in clips if not os.path.exists(os.path.join(trab, "transc", c["nome"] + ".json"))]
    os.makedirs(os.path.join(trab, "transc"), exist_ok=True)
    if pend:
        # DLLs CUDA dos pacotes pip nvidia-cublas-cu12 / nvidia-cudnn-cu12
        try:
            import nvidia
            for base in nvidia.__path__:
                for sub in ("cublas", "cudnn", "cuda_nvrtc"):
                    b = os.path.join(base, sub, "bin")
                    if os.path.isdir(b):
                        os.add_dll_directory(b); os.environ["PATH"] = b + os.pathsep + os.environ["PATH"]
        except Exception:
            pass
        from faster_whisper import WhisperModel
        # so nomes proprios: prompt longo faz o whisper "reescrever" a fala (testado: trocou "Então tu já sabe")
        prompt = f"{cliente}, Floripa Mil Grau."
        m, cpu = None, False
        try:
            m = WhisperModel(modelo, device="cuda", compute_type="float16")
        except Exception as e:
            log("GPU indisponivel:", e)
        for c in pend:
            words = None
            if m is not None:
                try:
                    words = _transc(m, c, prompt)
                except RuntimeError as e:
                    log("GPU falhou na transcricao:", e); m = None
            if words is None:
                if not cpu:
                    log("transcrevendo na CPU (mais lento)")
                    mc = WhisperModel(modelo, device="cpu", compute_type="int8"); cpu = True
                words = _transc(mc, c, prompt)
            json.dump(words, open(os.path.join(trab, "transc", c["nome"] + ".json"), "w", encoding="utf-8"),
                      ensure_ascii=False, indent=0)
            log("transcrito", c["nome"], len(words), "palavras")
    for c in clips:
        c["words"] = json.load(open(os.path.join(trab, "transc", c["nome"] + ".json"), encoding="utf-8"))


def _transc(m, c, prompt):
    segs, info = m.transcribe(c["w16"], language="pt", word_timestamps=True, beam_size=5,
                              condition_on_previous_text=False, initial_prompt=prompt,
                              vad_filter=False, no_speech_threshold=0.6)
    words = []
    for s in segs:
        if s.no_speech_prob > 0.8 and s.avg_logprob < -1.0:
            continue
        for w in s.words or []:
            t = w.word.strip()
            if t:
                words.append(dict(w=t, s=round(w.start, 3), e=round(w.end, 3), p=round(w.probability, 3)))
    return words


# ---------------------------------------------------------------- 3. plano
def norm(t):
    t = unicodedata.normalize("NFD", t.lower())
    t = "".join(ch for ch in t if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9 ]", "", t).strip()


def envelope(x, sr, hop=0.01):
    n = int(sr * hop)
    k = len(x) // n
    e = np.sqrt(np.mean(x[:k * n].reshape(k, n) ** 2, axis=1) + 1e-10)
    return 20 * np.log10(e)


def classificar(c):
    ws = c["words"]
    fala = sum(max(0, w["e"] - w["s"]) for w in ws)
    boas = [w for w in ws if w["p"] > 0.35]
    c["tipo"] = "fala" if (len(boas) >= 5 and fala / max(c["dur"], 0.1) > 0.18) else "broll"


def detectar_rosto(c, trab, amostras=6):
    """True se o apresentador aparece (rosto em >= metade das amostras). Sem rosto = take de produto."""
    import cv2
    cache = os.path.join(trab, "rostos.json")
    memo = json.load(open(cache, encoding="utf-8")) if os.path.exists(cache) else {}
    if c["nome"] in memo:
        c["rosto"] = memo[c["nome"]]; return
    modelo = os.path.join(AQUI, "modelos", "face_detection_yunet_2023mar.onnx")
    achou = 0
    det = None
    for k in range(amostras):
        t = c["dur"] * (k + 0.5) / amostras
        r = subprocess.run(["ffmpeg", "-v", "error", "-skip_frame", "nokey", "-noaccurate_seek", "-ss", f"{t:.2f}",
                            "-i", c["path"], "-frames:v", "1",
                            "-vf", "scale=720:-2,format=bgr24", "-f", "rawvideo", "-"], capture_output=True)
        w = 720; h = len(r.stdout) // (w * 3)
        if h <= 0:
            continue
        img = np.frombuffer(r.stdout[:w * h * 3], np.uint8).reshape(h, w, 3)
        if det is None:
            det = cv2.FaceDetectorYN.create(modelo, "", (w, h), 0.7, 0.3, 50)
        det.setInputSize((w, h))
        _, faces = det.detect(img)
        achou += faces is not None and len(faces) > 0
    c["rosto"] = bool(achou >= amostras / 2)


def nivel_db(c, ws):
    x, sr = ler_wav(c["w48"])
    seg = [x[int(w["s"] * sr):int(w["e"] * sr)] for w in ws if w["e"] > w["s"]]
    if not seg:
        return -90.0
    y = np.concatenate(seg)
    return float(20 * np.log10(np.sqrt(np.mean(y ** 2)) + 1e-9))


def frases(c, gap=0.45):
    """agrupa palavras em frases (pausa longa ou pontuacao final)"""
    out, cur = [], []
    for i, w in enumerate(c["words"]):
        if cur:
            g = w["s"] - cur[-1]["e"]
            if g > gap or (re.search(r"[.!?]$", cur[-1]["w"]) and g > 0.2):
                out.append(cur); cur = []
        cur.append(w)
    if cur:
        out.append(cur)
    return [dict(clip=c["nome"], words=f, txt=" ".join(x["w"] for x in f)) for f in out]


def parecido(a, b):
    A, B = norm(a).split(), norm(b).split()
    if not A or not B:
        return 0.0
    sm = difflib.SequenceMatcher(None, A, B)
    # cobertura da frase menor dentro da maior
    m = sum(bl.size for bl in sm.get_matching_blocks())
    return m / min(len(A), len(B)) if min(len(A), len(B)) >= 2 else (1.0 if A == B[:1] else 0.0)


def score_take(ws):
    """clareza da fala: probabilidade media das palavras, penaliza muletas"""
    if not ws:
        return 0.0
    mul = sum(norm(w["w"]) in ("po", "ah", "ahn", "eh", "hum", "tipo") for w in ws)
    return float(np.mean([w["p"] for w in ws])) - 0.03 * mul


def escolher_takes(clips):
    """1) limpa muleta, fala de fundo e comentario de bastidor no fim do clipe
       2) agrupa clipes que sao takes do mesmo texto e fica o take completo mais limpo
       3) dentro do que sobrou, tira falsos comecos/frases repetidas (fica a ultima)"""
    fala = [c for c in clips if c["tipo"] == "fala"]
    descartes = []
    fs_por = {}
    niveis = []
    for c in fala:
        fs = frases(c)
        for f in fs:
            f["nivel"] = nivel_db(c, f["words"])
            niveis.append(f["nivel"])
        fs_por[c["nome"]] = fs
    ref_nivel = float(np.median(niveis)) if niveis else -30
    for c in fala:
        ok = []
        fs = fs_por[c["nome"]]
        for i, f in enumerate(fs):
            toks = norm(f["txt"]).split()
            gap_antes = f["words"][0]["s"] - ok[-1]["words"][-1]["e"] if ok else 0
            if not toks or all(t in FILLERS for t in toks):
                descartes.append((f, "so muleta/ruido")); continue
            if np.mean([w["p"] for w in f["words"]]) < 0.45 and len(toks) <= 8:
                descartes.append((f, "fala pouco clara")); continue
            if f["nivel"] < ref_nivel - 9:
                descartes.append((f, "voz de fundo / fora do microfone")); continue
            # bastidor: frase curta depois de pausa longa, no fim do clipe ("ta", "esse aqui o...")
            resto = sum(len(norm(g["txt"]).split()) for g in fs[i:])
            if ok and gap_antes >= 1.5 and resto <= 8:
                descartes.append((f, "comentario de bastidor no fim do take")); continue
            ok.append(f)
        fs_por[c["nome"]] = ok
    # agrupamento de takes (clipes com o mesmo texto)
    nomes = [c["nome"] for c in fala if fs_por[c["nome"]]]
    txt = {n: " ".join(f["txt"] for f in fs_por[n]) for n in nomes}
    pai = {n: n for n in nomes}
    def raiz(n):
        while pai[n] != n:
            n = pai[n]
        return n
    for i, a in enumerate(nomes):
        for b in nomes[i + 1:i + 5]:
            if len(norm(txt[a]).split()) >= 4 and len(norm(txt[b]).split()) >= 4 and parecido(txt[a], txt[b]) >= 0.6:
                pai[raiz(b)] = raiz(a)
    grupos = {}
    for n in nomes:
        grupos.setdefault(raiz(n), []).append(n)
    vencedores = set()
    for g in grupos.values():
        if len(g) == 1:
            vencedores.add(g[0]); continue
        maxlen = max(len(norm(txt[n]).split()) for n in g)
        completos = [n for n in g if len(norm(txt[n]).split()) >= 0.75 * maxlen]
        ws = {n: [w for f in fs_por[n] for w in f["words"]] for n in g}
        best = max(completos, key=lambda n: score_take(ws[n]) + 0.015 * g.index(n))
        vencedores.add(best)
        for n in g:
            if n != best:
                for f in fs_por[n]:
                    descartes.append((f, f"take repetido; ficou {best} (fala mais limpa/completa)"))
    fs = [f for c in fala if c["nome"] in vencedores for f in fs_por[c["nome"]]]
    keep = [True] * len(fs)
    for i, f in enumerate(fs):
        A = norm(f["txt"]).split()
        for j in range(i + 1, min(i + 5, len(fs))):
            B = norm(fs[j]["txt"]).split()
            if len(A) >= 2 and parecido(f["txt"], fs[j]["txt"]) >= 0.7 and len(B) >= 0.6 * len(A) and A[:2] == B[:2]:
                keep[i] = False; descartes.append((f, f"falso comeco, refeito logo depois")); break
    return [f for f, k in zip(fs, keep) if k], descartes


def refinar_bordas(c, ws):
    """devolve lista de (ini, fim) de trechos no bruto, cortando entre palavras pela energia"""
    x, sr = ler_wav(c["w48"])
    env = envelope(x, sr)
    floor = np.percentile(env, 15); fala = np.percentile(env, 92)
    thr = floor + max(6.0, 0.30 * (fala - floor))
    idx = lambda t: int(np.clip(t / 0.01, 0, len(env) - 1))

    segs = []
    for k, w in enumerate(ws):
        prev_e = ws[k - 1]["e"] if k else 0.0
        nxt_s = ws[k + 1]["s"] if k + 1 < len(ws) else c["dur"]
        s, e = w["s"], w["e"]
        # inicio: recua enquanto ha energia (ataque da palavra), max 0.20s
        t = s
        while t > max(prev_e, s - 0.20) and env[idx(t - 0.01)] > thr:
            t -= 0.01
        # se whisper chutou cedo demais (silencio), avanca ate a voz, max 0.35s
        if env[idx(s)] <= thr:
            u = s
            while u < min(e - 0.05, s + 1.2) and env[idx(u)] <= thr:
                u += 0.01
            t = u
        s2 = max(t - 0.04, 0.0)
        # fim: avanca enquanto ha energia (cauda da palavra), max 0.30s
        u = e
        while u < min(nxt_s - 0.02, e + 0.30) and env[idx(u)] > thr:
            u += 0.01
        e2 = min(u + 0.07, c["dur"])
        segs.append([s2, e2, k])
    # junta palavras coladas (gap curto mantem a fala natural)
    out = []
    for s, e, k in segs:
        if out and s - out[-1][1] < 0.14 and ws[k]["s"] - ws[k - 1]["e"] < 0.30 and out[-1][3] == k - 1:
            out[-1][1] = max(out[-1][1], e); out[-1][3] = k
        else:
            if out and s < out[-1][1]:
                m = (s + out[-1][1]) / 2
                # ponto de corte no minimo de energia entre as duas palavras
                a, b = idx(ws[k - 1]["e"]), idx(ws[k]["s"])
                if b > a:
                    m = (a + int(np.argmin(env[a:b + 1]))) * 0.01
                out[-1][1] = m; s = m
            out.append([s, e, k, k])
    # respiracoes/pausas escondidas dentro do trecho (whisper cola as palavras): corta trechos sem voz >= 0.20s
    thr_pausa = max(thr, fala - 24)
    final = []
    for s, e, k0, k1 in out:
        a, b = idx(s), idx(e)
        baixo = env[a:b + 1] <= thr_pausa
        cortes, i = [], 0
        while i < len(baixo):
            if baixo[i]:
                j = i
                while j < len(baixo) and baixo[j]:
                    j += 1
                if j - i >= 20 and i > 3 and j < len(baixo) - 3:
                    cortes.append(((a + i) * 0.01 + 0.06, (a + j) * 0.01 - 0.04))
                i = j
            else:
                i += 1
        cur = s
        for c0, c1 in cortes:
            final.append([cur, c0, k0, k1]); cur = c1
        final.append([cur, e, k0, k1])
    final = [f for f in final if f[1] - f[0] >= 0.2]
    # cada palavra vai pro sub-trecho com maior sobreposicao; tempos presos dentro do trecho
    dono = {}
    for k in range(len(ws)):
        best, bo = None, 0.0
        for n, (s, e, k0, k1) in enumerate(final):
            if k0 <= k <= k1:
                o = min(e, ws[k]["e"]) - max(s, ws[k]["s"])
                if o > bo:
                    best, bo = n, o
        if best is None:  # palavra inteira dentro de um corte: vai pro trecho mais proximo
            best = min((n for n, f in enumerate(final) if f[2] <= k <= f[3]),
                       key=lambda n: abs(final[n][0] - ws[k]["s"]), default=None)
        if best is not None:
            dono.setdefault(best, []).append(k)
    res = []
    for n, (s, e, k0, k1) in enumerate(final):
        ks = dono.get(n, [])
        if not ks and e - s < 0.25:
            continue
        wl = [dict(ws[k], s=max(ws[k]["s"], s), e=min(ws[k]["e"], e)) for k in ks]
        res.append((s, e, wl))
    return res


def montar_plano(clips, trab):
    keep, descartes = escolher_takes(clips)
    por_clip = {}
    for f in keep:
        por_clip.setdefault(f["clip"], []).append(f)
    timeline = []  # trechos de fala em ordem
    for c in clips:
        if c["tipo"] != "fala" or c["nome"] not in por_clip:
            continue
        ws = [w for f in por_clip[c["nome"]] for w in f["words"]]
        for s, e, wl in refinar_bordas(c, ws):
            if e - s < 0.2:
                continue
            pw = [dict(w=w["w"], s=w["s"], e=w["e"]) for w in wl]
            if timeline and timeline[-1]["clip"] == c["nome"] and abs(timeline[-1]["fim"] - s) < 0.011:
                timeline[-1]["fim"] = round(e, 3); timeline[-1]["palavras"] += pw   # continuo: nao e corte
                continue
            timeline.append(dict(clip=c["nome"], ini=round(s, 3), fim=round(e, 3), palavras=pw))
    # B-roll: cada clipe sem fala cobre a narracao do clipe de fala gravado logo antes dele
    brolls = [c for c in clips if c["tipo"] == "broll"]
    fala_ord = [c for c in clips if c["tipo"] == "fala" and c["nome"] in por_clip]
    cob = []
    for b in brolls:
        antes = [c for c in fala_ord if c["ts"] <= b["ts"]]
        ancora = (antes[-1] if antes else fala_ord[0])["nome"] if fala_ord else None
        cob.append(dict(clip=b["nome"], ancora=ancora))
    plano = dict(fps=FPS, trechos=timeline, broll=cob,
                 descartes=[dict(clip=f["clip"], txt=f["txt"], motivo=m) for f, m in descartes])
    return plano


def linha_do_tempo(plano, clips, info=None, zoom=1.12):
    """quantiza em frames e calcula tempo de saida de cada trecho/palavra + pistas de video com B-roll"""
    byname = {c["nome"]: c for c in clips}
    t = 0.0
    for tr in plano["trechos"]:
        n = max(1, round((tr["fim"] - tr["ini"]) * FPS))
        tr["n"] = n; tr["t0"] = round(t, 4); tr["t1"] = round(t + n / FPS, 4)
        for w in tr["palavras"]:
            w["ts"] = round(tr["t0"] + (w["s"] - tr["ini"]), 3)
            w["te"] = round(min(tr["t1"], tr["t0"] + (w["e"] - tr["ini"])), 3)
        t += n / FPS
    total = t
    # regioes de B-roll
    video = [dict(src=tr["clip"], ini=tr["ini"], n=tr["n"], t0=tr["t0"]) for tr in plano["trechos"]]
    regioes = []
    usados = set()
    # (a) blocos de produto: narracao em takes sem rosto -> alterna entre TODOS os takes de produto
    #     gravados naquele momento (inclusive takes descartados e B-roll mudo), como no Atacado
    trs = plano["trechos"]
    rosto = lambda n: byname[n].get("rosto", True)
    faces_ts = sorted(c["ts"] for c in clips if c.get("rosto", True))
    i = 0
    while i < len(trs):
        if rosto(trs[i]["clip"]):
            i += 1; continue
        j = i
        while j < len(trs) and not rosto(trs[j]["clip"]):
            j += 1
        T0, T1 = trs[i]["t0"], trs[j - 1]["t1"]
        ts0, ts1 = byname[trs[i]["clip"]]["ts"], byname[trs[j - 1]["clip"]]["ts"]
        lo = max([t for t in faces_ts if t <= ts0], default=-1e18)
        hi = min([t for t in faces_ts if t >= ts1], default=1e18)
        pool = [c for c in clips if not c.get("rosto", True) and lo < c["ts"] < hi and c["dur"] > 2]
        n = min(len(pool), max(1, int((T1 - T0) / 2.2)))
        pal = [w for tr in trs[i:j] for w in tr["palavras"]]
        casado = fmg_produto.preencher(T0, T1, pool, pal, info) if info and len(pool) >= 2 else None
        if casado:
            regioes += casado; usados.update(r["src"] for r in casado)
        elif n >= 2:
            # duracao proporcional ao material de cada take
            pool = pool[:n] if len(pool) > n else pool
            pesos = np.array([min(c["dur"], 8.0) for c in pool]); pesos = pesos / pesos.sum()
            t = T0
            for c, pw in zip(pool, pesos):
                d = (T1 - T0) * pw
                d = min(d, c["dur"] - 0.5)
                ini = max(0.3, (c["dur"] - d) / 2)
                regioes.append(dict(src=c["nome"], ini=round(ini, 3), t0=round(t, 4), t1=round(t + d, 4)))
                usados.add(c["nome"]); t += d
            if t < T1 - 0.05:  # sobra (take curto): estica o ultimo e recua o ponto de entrada
                r = regioes[-1]; c = byname[r["src"]]
                r["t1"] = round(T1, 4)
                r["ini"] = round(max(0.05, min(r["ini"], c["dur"] - (r["t1"] - r["t0"]) - 0.05)), 3)
        i = j
    # (b) B-roll mudo que sobrou: cobre a narracao do clipe de fala gravado logo antes
    ancoras = {}
    for b in plano["broll"]:
        if b.get("ancora") and b["clip"] not in usados:
            ancoras.setdefault(b["ancora"], []).append(b["clip"])
    nomes_fala = [tr["clip"] for tr in plano["trechos"]]
    primeiro, ultimo = (nomes_fala[0], nomes_fala[-1]) if nomes_fala else (None, None)
    for anc, bs in ancoras.items():
        trs = [tr for tr in plano["trechos"] if tr["clip"] == anc]
        if not trs:
            continue
        r0, r1 = trs[0]["t0"], trs[-1]["t1"]
        if anc == primeiro:
            r0 = max(r0, 3.0)               # gancho sempre com o apresentador
        if anc == ultimo:
            r1 = r0 + 0.6 * (r1 - r0)       # CTA final com o apresentador
        if r1 - r0 < 1.2:
            continue
        # deixa o apresentador aparecer 1 trecho antes de cortar pro B-roll quando a regiao e longa
        if r1 - r0 > 8 and len(trs) > 2:
            r0 = max(r0, trs[1]["t0"])
        pal = [w for tr in trs for w in tr["palavras"] if r0 <= w["ts"] < r1]
        casado = fmg_produto.preencher(r0, r1, [byname[b] for b in bs], pal, info) if info else None
        if casado:
            regioes += casado
            continue
        fatia = (r1 - r0) / len(bs)
        t = r0
        for bn in bs:
            bc = byname[bn]
            d = min(fatia, bc["dur"] - 0.6)
            if d < 1.0:
                continue
            ini = max(0.4, (bc["dur"] - d) / 2)   # pega o meio do take (menos tremida)
            regioes.append(dict(src=bn, ini=round(ini, 3), t0=round(t, 4), t1=round(t + d, 4)))
            t += d
    # (c) B-roll manual casado com a fala (plano["broll_fixo"], editado a mao):
    #     {src, ini, trecho, de, trecho_fim?, ate}; de/ate em segundos do clipe de fala daquele trecho
    if plano.get("broll_fixo"):
        trs = plano["trechos"]
        em = lambda k, s: trs[k]["t0"] + (s - trs[k]["ini"])
        for b in plano["broll_fixo"]:
            t0 = em(b["trecho"], b["de"]); t1 = em(b.get("trecho_fim", b["trecho"]), b["ate"])
            dur_b = byname[b["src"]]["dur"]
            if t1 - t0 > dur_b - 0.15:   # B-roll mais curto que a fala: corta a regiao (senao o video encurta e dessincroniza)
                log(f"aviso: B-roll {b['src']} ({dur_b:.1f}s) menor que a regiao ({t1 - t0:.1f}s); encurtei a regiao")
                t1 = t0 + dur_b - 0.15
            ini = min(b["ini"], max(0.05, dur_b - (t1 - t0) - 0.05))
            regioes.append(dict(src=b["src"], ini=round(ini, 3), t0=round(t0, 4), t1=round(t1, 4)))
    # recorta as pistas de video
    if regioes:
        frames = []  # frame a frame: (src, tempo_no_src)
        for tr in plano["trechos"]:
            for i in range(tr["n"]):
                frames.append((tr["clip"], tr["ini"] + i / FPS, "fala"))
        for r in regioes:
            f0, f1 = round(r["t0"] * FPS), round(r["t1"] * FPS)
            for i in range(f0, min(f1, len(frames))):
                frames[i] = (r["src"], r["ini"] + (i - f0) / FPS, "broll")
        video = []
        for i, (src, ts, kind) in enumerate(frames):
            if video and video[-1]["src"] == src and abs(video[-1]["ini"] + video[-1]["n"] / FPS - ts) < 0.5 / FPS:
                video[-1]["n"] += 1
            else:
                video.append(dict(src=src, ini=round(ts, 4), n=1, t0=round(i / FPS, 4), tipo=kind))
    # punch-in leve: jump cut dentro do mesmo take do apresentador alterna 1.0 / zoom
    ant = None
    for p in video:
        p["zoom"] = 1.0
        if p.get("tipo", "fala") == "fala" and rosto(p["src"]) and ant and ant["src"] == p["src"]                 and ant.get("tipo", "fala") == "fala":
            p["zoom"] = zoom if ant["zoom"] == 1.0 else 1.0
        ant = p
    plano["video"] = video
    plano["regioes_broll"] = regioes
    plano["dur_fala"] = round(total, 3)
    return plano


# ---------------------------------------------------------------- 4. legenda / gancho
def ass_cor(hexrgb):
    hexrgb = hexrgb.lstrip("#")
    r, g, b = hexrgb[0:2], hexrgb[2:4], hexrgb[4:6]
    return f"&H00{b}{g}{r}".upper()


def fmt_ass(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def fmt_srt(t):
    ms = int(round(t * 1000)); return f"{ms//3600000:02d}:{ms//60000%60:02d}:{ms//1000%60:02d},{ms%1000:03d}"


# legenda fiel ao jeito que ele fala (padrao; --formal desliga)
COLOQUIAL = [("não é", "né"), ("para os", "pros"), ("para as", "pras"), ("para o", "pro"), ("para a", "pra"),
             ("para", "pra"), ("está", "tá"), ("estou", "tô"), ("estava", "tava"),
             ("estavam", "tavam"), ("estamos", "tamo"),
             # manezes do FMG: sempre com X (regra do Andre)
             ("disparar", "dixparar"), ("dispara", "dixpara"), ("espia", "ixpia")]


def aplicar_correcoes(txt, corr):
    def troca(b):
        return lambda m: (b[:1].upper() + b[1:]) if m.group(0)[:1].isupper() else b
    for a, b in corr:
        txt = re.sub(r"(?i)\b" + re.escape(a) + r"\b", troca(b), txt)
    return txt


def blocos_legenda(plano, corr, max_pal=3, max_chars=16):
    ws = [w for tr in plano["trechos"] for w in tr["palavras"]]
    blocos, cur = [], []
    for i, w in enumerate(ws):
        if cur:
            txt = " ".join(x["w"] for x in cur + [w])
            if len(cur) >= max_pal or len(txt) > max_chars or w["ts"] - cur[-1]["te"] > 0.35 \
                    or re.search(r"[.!?,:;]$", cur[-1]["w"]):
                blocos.append(cur); cur = []
        cur.append(w)
    if cur:
        blocos.append(cur)
    out = []
    for i, b in enumerate(blocos):
        s = b[0]["ts"]
        e = blocos[i + 1][0]["ts"] if i + 1 < len(blocos) else b[-1]["te"] + 0.4
        e = min(e, b[-1]["te"] + 0.6)
        txt = " ".join(x["w"] for x in b)
        txt = aplicar_correcoes(txt, corr)
        txt = re.sub(r"[,.;:]+(\s|$)", r"\1", txt).strip()
        out.append(dict(s=round(s, 3), e=round(e, 3), txt=txt))
    return out


def quebrar(txt, n):
    linhas, cur = [], ""
    for p in txt.split():
        if cur and len(cur) + 1 + len(p) > n:
            linhas.append(cur); cur = p
        else:
            cur = (cur + " " + p).strip()
    if cur:
        linhas.append(cur)
    return r"\N".join(linhas)


# area segura do Instagram: o feed corta ~5% de cada lado -> legenda com margem 170/1440 (12%)
AVISO_18 = "BEBA COM MODERAÇÃO. VENDA PROIBIDA\\NPARA MENORES DE 18 ANOS."


# REGRA DO ANDRÉ (inegociável): legenda NUNCA no meio da tela. Fica embaixo, na altura do peito/camiseta:
# centro em ~74% da altura (faixa aceita 70-78%). Base do texto a 23% do rodapé.
LEGENDA_CENTRO = 0.74
LEGENDA_BASE_MARGEM = 0.235


def escrever_ass(path, blocos, gancho, gancho_fim, fonte, alcool=False):
    amarelo = ass_cor("FFE500")
    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Fala,{fonte},128,{amarelo},{amarelo},&H00000000,&H64000000,0,0,0,0,100,100,2,0,1,7,3,2,170,170,{int(H * LEGENDA_BASE_MARGEM)},1
Style: Gancho,{fonte},140,{amarelo},{amarelo},&H00000000,&H64000000,0,0,0,0,100,100,3,0,1,9,4,8,170,170,330,1
Style: Aviso,Arial,40,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,1,0,0,0,100,100,1,0,1,3,0,2,200,200,280,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    if alcool:  # regra do André: aviso +18 só nos 5 primeiros segundos, no rodapé
        ev.append(f"Dialogue: 2,{fmt_ass(0)},{fmt_ass(5)},Aviso,,0,0,0,," + AVISO_18)
    if gancho:
        ev.append(f"Dialogue: 1,{fmt_ass(0)},{fmt_ass(gancho_fim)},Gancho,,0,0,0,,"
                  r"{\fad(0,150)\fscx85\fscy85\t(0,120,\fscx100\fscy100)}" + quebrar(gancho.upper(), 15))
    for b in blocos:
        ev.append(f"Dialogue: 0,{fmt_ass(b['s'])},{fmt_ass(b['e'])},Fala,,0,0,0,,"
                  r"{\fscx82\fscy82\t(0,90,\fscx100\fscy100)}" + quebrar(b["txt"].upper(), 18))
    open(path, "w", encoding="utf-8").write(hdr + "\n".join(ev) + "\n")


def escrever_srt(path, blocos):
    with open(path, "w", encoding="utf-8") as f:
        for i, b in enumerate(blocos, 1):
            f.write(f"{i}\n{fmt_srt(b['s'])} --> {fmt_srt(b['e'])}\n{b['txt']}\n\n")


ACERVO_CLIENTES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "FMG Acervo Clientes")
# logo fixa: overlay 1440x2560 recortado dos videos aprovados. NUNCA redesenhar nem mudar tamanho/posição.
LOGOS_FIXAS = {"atacado litoral": "atacado-litoral/logo_overlay_1440x2560.png"}
LOGO_FIXA_BASE_Y = 274  # base da tarja do Atacado em 1440x2560 (topo 154/157, x 681-1335)


def logo_fixa_cliente(cliente):
    chave = unicodedata.normalize("NFD", cliente or "").encode("ascii", "ignore").decode().lower().strip()
    rel = LOGOS_FIXAS.get(chave)
    p = os.path.join(ACERVO_CLIENTES, rel) if rel else None
    return p if p and os.path.exists(p) else None


def _eh_overlay_tela_cheia(p):
    from PIL import Image
    try:
        w, h = Image.open(p).size
        return abs(w / h - 9 / 16) < 0.01 and w >= 1080
    except Exception:
        return False


def preparar_logo(logo, trab, cliente="", altura=112, com_nome=True):
    """tarja branca arredondada (pilula) com o logo + nome do cliente, como no reel do Atacado.
    Se o logo ja for horizontal (largura > 2.2x altura) entra so o logo dentro da pilula."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.open(logo).convert("RGBA")
    if im.getextrema()[3][0] < 250:
        im = im.crop(im.getbbox())
    horizontal = im.width > 2.2 * im.height
    ih = int(altura * (0.62 if horizontal else 0.74))
    im = im.resize((max(1, int(im.width * ih / im.height)), ih), Image.LANCZOS)
    if im.getextrema()[3][0] >= 250:  # logo chapado (fundo cheio): vira circulo/arredondado
        m = Image.new("L", im.size, 0)
        if abs(im.width - im.height) < 4:
            ImageDraw.Draw(m).ellipse([0, 0, im.width - 1, im.height - 1], fill=255)
        else:
            ImageDraw.Draw(m).rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=ih // 5, fill=255)
        im.putalpha(m)
    pad = int(altura * 0.16)
    txt_w, font = 0, None
    if com_nome and cliente and not horizontal:
        for f in ("seguibli.ttf", "segoeuiz.ttf", "arialbi.ttf", "arialbd.ttf"):
            p = os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts", f)
            if os.path.exists(p):
                font = ImageFont.truetype(p, int(altura * 0.44)); break
        if font:
            txt_w = int(ImageDraw.Draw(Image.new("RGBA", (1, 1))).textlength(cliente, font=font)) + pad
    w = pad + im.width + (pad // 2 + txt_w if txt_w else pad)
    bg = Image.new("RGBA", (w, altura), (0, 0, 0, 0))
    d = ImageDraw.Draw(bg)
    d.rounded_rectangle([0, 0, w - 1, altura - 1], radius=altura // 2, fill=(255, 255, 255, 240))
    bg.alpha_composite(im, (pad, (altura - ih) // 2))
    if txt_w:
        d.text((pad + im.width + pad // 2, altura // 2), cliente, font=font, fill=(35, 35, 35, 255), anchor="lm")
    out = os.path.join(trab, "logo_tarja.png"); bg.save(out)
    return out


# ---------------------------------------------------------------- 5. render
def filtro_cor(c, zoom=1.0):
    vf = []
    if zoom and zoom > 1.001:   # punch-in seco: recorta o centro (um pouco acima, onde fica o rosto)
        vf.append(f"crop=trunc(iw/{zoom:.3f}/2)*2:trunc(ih/{zoom:.3f}/2)*2:(iw-ow)/2:(ih-oh)*0.42")
    if c["trc"] == "arib-std-b67":
        vf.append(f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}")
        vf.append(TONEMAP)
    elif c["trc"] == "smpte2084":
        vf.append(f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}")
        vf.append(PQ_TONEMAP)
    else:
        vf.append(f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},format=yuv420p")
    vf.append(f"fps={FPS},setsar=1,tpad=stop_mode=clone:stop_duration=3")  # nunca falta frame
    return ",".join(vf)


def render_pedaco(args):
    i, p, c, d = args
    out = os.path.join(d, f"v{i:04d}.mp4")
    if os.path.exists(out):
        return out
    tmp = out + ".tmp.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{p['ini']:.4f}", "-i", c["path"], "-an",
         "-vf", filtro_cor(c, p.get("zoom", 1.0)), "-frames:v", str(p["n"]),
         "-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "15", "-b:v", "0", "-g", "30",
         "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
         "-color_range", "tv", "-video_track_timescale", "30000", tmp])
    os.replace(tmp, out)
    return out


def render_video_base(plano, clips, trab):
    byname = {c["nome"]: c for c in clips}
    d = os.path.join(trab, "pedacos"); os.makedirs(d, exist_ok=True)
    assinatura = json.dumps(plano["video"])
    sig = os.path.join(d, "assinatura.json")
    if not os.path.exists(sig) or open(sig, encoding="utf-8").read() != assinatura:
        for f in os.listdir(d):
            os.remove(os.path.join(d, f))
        open(sig, "w", encoding="utf-8").write(assinatura)
    jobs = [(i, p, byname[p["src"]], d) for i, p in enumerate(plano["video"])]
    with ThreadPoolExecutor(4) as ex:
        outs = list(ex.map(render_pedaco, jobs))
    lst = os.path.join(d, "lista.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for o in outs:
            f.write("file '" + o.replace("\\", "/").replace("'", "'\\''") + "'\n")
    base = os.path.join(trab, "video_base.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", base])
    return base


def montar_voz(plano, clips, trab):
    byname = {c["nome"]: c for c in clips}
    sr = 48000
    partes = []
    cache = {}
    for tr in plano["trechos"]:
        c = byname[tr["clip"]]
        if c["nome"] not in cache:
            cache[c["nome"]] = ler_wav(c["w48"])[0]
        x = cache[c["nome"]]
        n = int(round(tr["n"] / FPS * sr))
        a = int(round(tr["ini"] * sr))
        seg = np.zeros(n, np.float32)
        piece = x[a:a + n]; seg[:len(piece)] = piece
        f = int(0.006 * sr)
        seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
        partes.append(seg)
    y = np.concatenate(partes) if partes else np.zeros(sr, np.float32)
    out = os.path.join(trab, "voz_bruta.wav")
    with wave.open(out, "w") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr)
        f.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes())
    return out


def medir_lufs(path, extra_af=None):
    af = (extra_af + "," if extra_af else "") + "loudnorm=print_format=json"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", af, "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    j = json.loads(r.stderr[r.stderr.rfind("{"):r.stderr.rfind("}") + 1])
    return j


MUS_VOL, MUS_DUCK = 0.22, 6


def plano_sfx(plano, titulo=False, t_vinheta=None, destaques=None):
    """SFX com o FEELING do André (fmg_sfx.py, raio-x de 649 projetos CapCut):
    gancho = pop + vine-boom em 0 | troca de cena = whoosh -0,2 s / pop na volta | punch-in e jump cut com pop/clique
    quando tem espaço (~50%) | preço = caixa registradora | palavra-chave = ding | CTA = whoosh + pop |
    nenhum buraco > 3,5 s sem SFX se houver corte ali (erro do Pureza)."""
    import fmg_sfx
    Ev = fmg_sfx.Ev
    dur = plano["dur_fala"]
    ev = [Ev(0.0, "gancho")] if titulo else [Ev(0.0, "corte")]
    ant = None
    for p in plano["video"]:
        if ant is not None and 0.3 < p["t0"] < dur - 0.4:
            tp, ta = p.get("tipo", "fala"), ant.get("tipo", "fala")
            if tp == "broll" and ta != "broll":
                ev.append(Ev(p["t0"], "broll_entra"))
            elif ta == "broll" and tp != "broll":
                ev.append(Ev(p["t0"], "broll_sai"))
            elif p.get("zoom", 1.0) != ant.get("zoom", 1.0):
                ev.append(Ev(p["t0"], "zoom"))
            elif p["src"] != ant["src"] and tp == "broll":
                ev.append(Ev(p["t0"], "foto"))          # B-roll em sequência = clique a cada imagem
            else:
                ev.append(Ev(p["t0"], "corte"))
        ant = p
    if t_vinheta is not None:
        ev.append(Ev(t_vinheta, "cta"))
    palavras = [(w["w"], w["ts"], w["te"]) for tr in plano["trechos"] for w in tr["palavras"]]
    return fmg_sfx.planejar(ev, dur + (2.0 if t_vinheta is not None else 0.0), palavras=palavras, destaques=destaques)


def escolher_trilha():
    pasta = os.path.join(AQUI, "trilhas")
    ts = [os.path.join(pasta, f) for f in os.listdir(pasta) if f.lower().endswith((".mp3", ".wav", ".m4a"))] if os.path.isdir(pasta) else []
    return random.choice(ts) if ts else None


def mixar_audio(voz, dur_total, trab, musica=None, vinheta=None, t_vinheta=None, alvo=-14.5, sfx=None):
    """voz tratada + trilha baixa com ducking + audio da vinheta + SFX; normaliza loudness em 2 passos"""
    out = os.path.join(trab, "mix_final.wav")
    voz_f = "highpass=f=75,lowpass=f=15000,acompressor=threshold=0.08:ratio=3:attack=8:release=120:makeup=1.6,alimiter=limit=0.95"
    ins = ["-i", voz]
    fc = [f"[0:a]{voz_f},apad,atrim=0:{dur_total:.3f},asplit=2[voz][sc]"]
    mixes = ["[voz]"]
    k = 1
    if musica:
        ins += ["-stream_loop", "-1", "-i", musica]
        fc.append(f"[{k}:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=0:{dur_total:.3f},"
                  f"volume={MUS_VOL},afade=t=in:d=0.4,afade=t=out:st={max(0, dur_total-1.2):.3f}:d=1.2[mus0]")
        fc.append("[sc]aformat=channel_layouts=stereo[sc2]")
        fc.append(f"[mus0][sc2]sidechaincompress=threshold=0.02:ratio={MUS_DUCK}:attack=25:release=350:makeup=1[mus]")
        mixes.append("[mus]"); k += 1
    else:
        fc.append("[sc]anullsink")
    if vinheta and t_vinheta is not None:
        ins += ["-i", vinheta]
        ms = int(t_vinheta * 1000)
        fc.append(f"[{k}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=0.9,adelay={ms}|{ms},"
                  f"atrim=0:{dur_total:.3f}[vin]")
        mixes.append("[vin]"); k += 1
    for item in (sfx or []):
        nome_s, t_s, vol_s = item[:3]
        dmax = item[3] if len(item) > 3 else 3.0
        arq = os.path.join(AQUI, "sfx", nome_s + ".mp3")
        if not os.path.exists(arq):
            continue
        ins += ["-i", arq]
        ms = int(t_s * 1000)
        fc.append(f"[{k}:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=0:{dmax:.3f},"
                  f"afade=t=out:st={max(0, dmax - 0.08):.3f}:d=0.08,volume={vol_s},adelay={ms}|{ms},"
                  f"apad,atrim=0:{dur_total:.3f}[sx{k}]")
        mixes.append(f"[sx{k}]"); k += 1
    fc.append(f"{''.join(mixes)}amix=inputs={len(mixes)}:normalize=0:duration=first,"
              f"aformat=sample_rates=48000:channel_layouts=stereo[pre]")
    pre = os.path.join(trab, "mix_pre.wav")
    run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", "[pre]",
         "-t", f"{dur_total:.3f}", "-c:a", "pcm_s16le", pre])
    m = medir_lufs(pre)
    ln = (f"loudnorm=I={alvo}:TP=-1.5:LRA=7:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    run(["ffmpeg", "-v", "error", "-y", "-i", pre, "-af", ln + ",aresample=48000", "-c:a", "pcm_s16le", out])
    return out


def render_final(base, ass, logo_png, vinheta, mix, dur_fala, saida, nome, trab, titulo_png=None):
    fontsdir = FONTS.replace("\\", "/").replace(":", "\\:")
    ass_e = ass.replace("\\", "/").replace(":", "\\:")
    ins = ["-i", base]
    fc = []
    cur = "[0:v]"
    k = 1
    if titulo_png:  # barra azul FMG no topo SÓ NA RETENÇÃO (regra do André: ~5 s e sai, nunca o vídeo todo)
        ins += ["-loop", "1", "-framerate", str(FPS), "-i", titulo_png]
        fc.append(f"[{k}:v]format=rgba,fade=t=out:st={TITULO_SEG - 0.25:.2f}:d=0.25:alpha=1[tt];"
                  f"{cur}[tt]overlay=0:0:shortest=1:format=auto:enable='lt(t,{TITULO_SEG + 0.05:.2f})'[vt]")
        cur = "[vt]"; k += 1
    if logo_png and logo_png.startswith("FIXA:"):  # overlay de tela cheia, posição exata dos aprovados
        ins += ["-loop", "1", "-i", logo_png[5:]]
        fc.append(f"[{k}:v]scale={W}:{H}:flags=lanczos[lf];{cur}[lf]overlay=0:0:shortest=1:format=auto[vl]")
        cur = "[vl]"; k += 1
    elif logo_png:
        ins += ["-loop", "1", "-i", logo_png]
        y_logo = int(fmg_titulo.base_titulo(titulo_png) + 24) if titulo_png else 130  # abaixo do título (qualquer estilo)
        fc.append(f"{cur}[{k}:v]overlay=x=W-w-160:y={y_logo}:shortest=1:format=auto[vl]"); cur = "[vl]"; k += 1
    fc.append(f"{cur}subtitles='{ass_e}':fontsdir='{fontsdir}',format=yuv420p[vs]"); cur = "[vs]"
    if vinheta:
        ins += ["-i", vinheta]
        fc.append(f"[{k}:v]scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},"
                  f"fps={FPS},setsar=1,format=yuv420p[vv]")
        fc.append(f"{cur}[vv]concat=n=2:v=1:a=0[vc]"); cur = "[vc]"; k += 1
    ins += ["-i", mix]
    amap = f"{k}:a"
    master = os.path.join(saida, f"{nome}_MASTER.mp4")
    post = os.path.join(saida, f"{nome}_POST.mp4")
    cor = ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv"]
    fc.append(f"{cur}split=2[m][p0]")
    fc.append("[p0]scale=1080:1920:flags=lanczos[p]")
    run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc),
         "-map", "[m]", "-map", amap, "-c:v", "h264_nvenc", "-preset", "p6", "-rc", "vbr", "-multipass", "qres",
         "-b:v", "19M", "-maxrate", "24M", "-bufsize", "30M", "-profile:v", "high", "-g", "60", *cor,
         "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-shortest", "-movflags", "+faststart", master,
         "-map", "[p]", "-map", amap, "-c:v", "h264_nvenc", "-preset", "p6", "-rc", "vbr", "-multipass", "qres",
         "-b:v", "8M", "-maxrate", "11M", "-bufsize", "16M", "-profile:v", "high", "-g", "60", *cor,
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", post])
    return master, post


# ---------------------------------------------------------------- relatorios
def escrever_plano_txt(path, plano, clips, blocos):
    L = ["PLANO DE CORTE (tempo na saida | bruto | trecho no bruto | fala)", ""]
    for tr in plano["trechos"]:
        txt = " ".join(w["w"] for w in tr["palavras"])
        L.append(f"{tr['t0']:6.2f}-{tr['t1']:6.2f} | {tr['clip']:<14} | {tr['ini']:6.2f}-{tr['fim']:6.2f} | {txt}")
    L += ["", "B-ROLL (cobre a narracao):"]
    for r in plano.get("regioes_broll", []):
        L.append(f"{r['t0']:6.2f}-{r['t1']:6.2f} | {r['src']} a partir de {r['ini']:.2f}s"
                 + (f" | {r['motivo']}" if r.get("motivo") else ""))
    zs = [p for p in plano.get("video", []) if p.get("zoom", 1.0) > 1.001]
    if zs:
        L += ["", "PUNCH-IN (zoom seco no jump cut):"]
        for p in zs:
            L.append(f"{p['t0']:6.2f}-{p['t0'] + p['n'] / FPS:6.2f} | {p['src']} zoom {p['zoom']:.2f}")
    L += ["", "DESCARTADO:"]
    for d in plano["descartes"]:
        L.append(f"- {d['clip']}: \"{d['txt']}\" -> {d['motivo']}")
    L += ["", "CLIPES:"]
    for c in clips:
        L.append(f"- {c['nome']} {c['dur']:.1f}s {c['tipo']} {c['trc']} {c['data']}")
    open(path, "w", encoding="utf-8").write("\n".join(L) + "\n")


def gancho_auto(plano):
    ws = [w["w"] for tr in plano["trechos"] for w in tr["palavras"]]
    if not ws:
        return ""
    frase = []
    for w in ws:
        frase.append(w)
        if re.search(r"[.!?]$", w) or len(frase) >= 8:
            break
    if not re.search(r"[.!?]$", frase[-1]):
        frase = frase[:5]
    t = re.sub(r"[,.;:]+$", "", " ".join(frase)).upper()
    return t + ("..." if not t.endswith(("!", "?")) else "")


def main():
    ap = argparse.ArgumentParser(description="FMG edicao rapida de publi")
    ap.add_argument("--brutos", required=True)
    ap.add_argument("--cliente", required=True)
    ap.add_argument("--destaques", default="", help="palavras-chave da fala que ganham ding (ex.: 'zero,promoção'); "
                    "o nome do cliente já entra sozinho")
    ap.add_argument("--saida", required=True)
    ap.add_argument("--logo"); ap.add_argument("--gancho"); ap.add_argument("--musica"); ap.add_argument("--vinheta")
    ap.add_argument("--sem-gancho", action="store_true", help="(padrao) nao coloca titulo de gancho")
    ap.add_argument("--gancho-auto", action="store_true", help="gera o gancho com a primeira frase da fala")
    ap.add_argument("--formal", action="store_true", help="legenda sem pra/ta/to/ne (escreve para/esta/estou)")
    ap.add_argument("--zoom", type=float, default=1.12, help="punch-in nos jump cuts do apresentador (1 = desliga)")
    ap.add_argument("--sem-casar-produto", action="store_true", help="B-roll em divisao simples, sem casar com a fala")
    ap.add_argument("--corrigir", default="", help='trocas na legenda: "errado=certo;outro=certo"')
    ap.add_argument("--modelo", default="large-v3-turbo")
    ap.add_argument("--gancho-seg", type=float, default=3.5)
    ap.add_argument("--reusar-plano", action="store_true")
    ap.add_argument("--so-plano", action="store_true", help="para depois do plano (sem renderizar)")
    ap.add_argument("--nome", help="nome base dos arquivos de saida")
    ap.add_argument("--musica-vol", type=float, default=0.22, help="volume da trilha (0.22 padrao)")
    ap.add_argument("--musica-duck", type=float, default=6, help="ratio do ducking da trilha sob a voz (6 padrao)")
    ap.add_argument("--titulo", help='titulo FMG no topo so nos primeiros 5 s (retencao): "LINHA 1|LINHA 2" (gancho, nao descricao)')
    ap.add_argument("--titulo-estilo", choices=fmg_titulo.ESTILOS, default="azul",
                    help="azul = barra azul (padrao) | vermelha = faixa vermelha Gotham italica (urgencia) | amarela = Bangers (meme/zoeira)")
    ap.add_argument("--alcool", action="store_true", help="bebida alcoolica: aviso +18 no rodape nos 5 primeiros segundos")
    ap.add_argument("--sem-sfx", action="store_true", help="desliga os SFX automaticos (pop/clique no corte, whoosh no B-roll)")
    ap.add_argument("--sem-musica", action="store_true", help="nao poe trilha (padrao: sorteia uma de trilhas/ se --musica faltar)")
    a = ap.parse_args()
    global MUS_VOL, MUS_DUCK
    MUS_VOL, MUS_DUCK = a.musica_vol, a.musica_duck

    os.makedirs(a.saida, exist_ok=True)
    trab = os.path.join(a.saida, "_trabalho"); os.makedirs(trab, exist_ok=True)
    nome = a.nome or re.sub(r"[^A-Za-z0-9_-]+", "_", unicodedata.normalize("NFD", a.cliente).encode("ascii", "ignore").decode()).strip("_").upper()
    corr = ([] if a.formal else list(COLOQUIAL)) + [tuple(x.split("=", 1)) for x in a.corrigir.split(";") if "=" in x]
    corr.append((a.cliente, a.cliente))

    t = time.time()
    clips = ler_brutos(a.brutos)
    if not clips:
        sys.exit("nenhum video na pasta de brutos")
    log(f"{len(clips)} brutos:", ", ".join(f"{c['nome']}({c['trc'] or 'sdr'})" for c in clips))
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda c: extrair_audio(c, trab), clips))
    TEMPOS["leitura_audio"] = time.time() - t

    t = time.time()
    transcrever(clips, trab, a.cliente, a.modelo)
    for c in clips:
        classificar(c)
    TEMPOS["transcricao"] = time.time() - t
    t = time.time()
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda c: detectar_rosto(c, trab), clips))
    json.dump({c["nome"]: c["rosto"] for c in clips}, open(os.path.join(trab, "rostos.json"), "w", encoding="utf-8"), indent=0)
    log("apresentador em:", ", ".join(c["nome"] for c in clips if c["rosto"]) or "nenhum",
        "| produto/B-roll:", ", ".join(c["nome"] for c in clips if not c["rosto"]) or "nenhum")
    info = {} if a.sem_casar_produto else fmg_produto.analisar_brolls(clips, trab)
    if info:
        log("produtos nos takes:", ", ".join(f"{k}={fmg_produto.categoria_do_take(v)[0]}" for k, v in info.items()))
    TEMPOS["rostos"] = time.time() - t

    t = time.time()
    pj = os.path.join(trab, "plano.json")
    if a.reusar_plano and os.path.exists(pj):
        plano = json.load(open(pj, encoding="utf-8"))
        log("plano reaproveitado (editado a mao)")
    else:
        plano = montar_plano(clips, trab)
    tipos = {c["nome"]: c["tipo"] for c in clips}
    for c in clips:
        c["tipo"] = tipos[c["nome"]]
    plano = linha_do_tempo(plano, clips, info, a.zoom)
    json.dump(plano, open(pj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    blocos = blocos_legenda(plano, corr)
    escrever_plano_txt(os.path.join(a.saida, f"{nome}_plano_de_corte.txt"), plano, clips, blocos)
    escrever_srt(os.path.join(a.saida, f"{nome}_legenda.srt"), blocos)
    TEMPOS["plano"] = time.time() - t
    log(f"plano: {len(plano['trechos'])} trechos de fala, {len(plano['regioes_broll'])} B-rolls, "
        f"{plano['dur_fala']:.1f}s de fala, {len(plano['descartes'])} frases descartadas")
    if a.so_plano:
        return

    t = time.time()
    gancho = "" if a.sem_gancho else (a.gancho or (gancho_auto(plano) if a.gancho_auto else ""))
    if a.titulo:
        gancho = ""  # a barra azul ja e o titulo no topo; nao empilhar outro texto
    ass = os.path.join(trab, "legenda.ass")
    escrever_ass(ass, blocos, gancho, a.gancho_seg, "Bangers", alcool=a.alcool)
    # logo fixa por cliente (regra do André: identica aos projetos aprovados, no topo, dentro das margens)
    fixa = logo_fixa_cliente(a.cliente) if not a.logo else None
    if a.logo and _eh_overlay_tela_cheia(a.logo):
        fixa = a.logo
    y_tit = 0.085
    if fixa and a.titulo:  # logo fica no lugar dela; a barra desce pra baixo da tarja
        y_tit = (LOGO_FIXA_BASE_Y + 56) / 2560  # folga pro boneco da barra não encostar na logo
    titulo_png = fmg_titulo.titulo_png(a.titulo, os.path.join(trab, "titulo.png"), W, H, y_frac=y_tit,
                                       estilo=a.titulo_estilo)[0] if a.titulo else None
    if fixa:
        logo_png = "FIXA:" + fixa
    else:
        logo_png = preparar_logo(a.logo, trab, a.cliente) if a.logo else None
    base = render_video_base(plano, clips, trab)
    TEMPOS["render_pedacos"] = time.time() - t

    t = time.time()
    dur_vin = float(ffprobe_json(a.vinheta)["format"]["duration"]) if a.vinheta else 0.0
    tem_aud_vin = a.vinheta and any(s["codec_type"] == "audio" for s in ffprobe_json(a.vinheta)["streams"])
    dur_total = plano["dur_fala"] + dur_vin
    voz = montar_voz(plano, clips, trab)
    if not a.musica and not a.sem_musica:
        a.musica = escolher_trilha()
        log("trilha sorteada:", a.musica)
    sfx = [] if a.sem_sfx else plano_sfx(plano, titulo=bool(a.titulo or gancho), t_vinheta=plano["dur_fala"] if a.vinheta else None,
                                          destaques=[d.strip() for d in a.destaques.split(",") if d.strip()]
                                          + [w for w in re.findall(r"\w{4,}", a.cliente.lower())][:1])
    json.dump(sfx, open(os.path.join(a.saida, f"{nome}_sfx.json"), "w", encoding="utf-8"))
    log(f"SFX: {len(sfx)} ({', '.join(sorted(set(x[0] for x in sfx)))})")
    mix = mixar_audio(voz, dur_total, trab, a.musica, a.vinheta if tem_aud_vin else None,
                      plano["dur_fala"] if a.vinheta else None, sfx=sfx)
    TEMPOS["audio"] = time.time() - t

    t = time.time()
    master, post = render_final(base, ass, logo_png, a.vinheta, mix, plano["dur_fala"], a.saida, nome, trab, titulo_png)
    TEMPOS["export"] = time.time() - t
    rel = dict(cliente=a.cliente, brutos=a.brutos, master=master, post=post, gancho=gancho,
               dur_total=round(dur_total, 2), dur_fala=plano["dur_fala"], cortes=len(plano["video"]),
               trechos=len(plano["trechos"]), broll=len(plano["regioes_broll"]),
               tempos_s={k: round(v, 1) for k, v in TEMPOS.items()}, tempo_total_s=round(time.time() - T0, 1),
               musica=a.musica, vinheta=a.vinheta, logo=a.logo, titulo=a.titulo, titulo_estilo=a.titulo_estilo, alcool=a.alcool, sfx=len(sfx))
    rel["nome"] = nome
    if titulo_png:  # confere a margem do título no vídeo exportado (regra: 10% de cada lado)
        q = os.path.join(trab, "conferir_titulo.png")
        run(["ffmpeg", "-v", "error", "-y", "-ss", "1", "-i", post, "-frames:v", "1", q])
        ok, esq, dir_ = fmg_titulo.conferir(q, estilo=a.titulo_estilo)
        rel["margem_titulo"] = dict(ok=bool(ok), esquerda_pct=round(float(esq) * 100, 1) if esq is not None else None,
                                    direita_pct=round(float(dir_) * 100, 1) if dir_ is not None else None)
        if not ok:
            print("ATENÇÃO: título fora da margem de 10% - corrigir antes de entregar")
    # FISCAL FMG: confere o POST inteiro (som, faststart, título, legenda, logo, SFX)
    try:
        import fmg_qc
        qc_json = os.path.join(a.saida, f"{nome}_qc.json")
        qargs = [post, "--json", qc_json, "--sfx", os.path.join(a.saida, f"{nome}_sfx.json")]
        if a.cliente:
            qargs += ["--cliente", a.cliente]
        if a.alcool:
            qargs += ["--alcool"]
        if not titulo_png:
            qargs += ["--sem-titulo"]
        else:
            qargs += ["--titulo-estilo", a.titulo_estilo]
        fmg_qc.main(qargs)
        rel["fiscal"] = json.load(open(qc_json, encoding="utf-8"))["veredito"]
    except Exception as e:
        rel["fiscal"] = f"não rodou: {e}"
    json.dump(rel, open(os.path.join(a.saida, f"{nome}_relatorio.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    log("PRONTO", master, post)
    print(json.dumps(rel, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
