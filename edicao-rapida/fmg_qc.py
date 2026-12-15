# -*- coding: utf-8 -*-
"""FISCAL FMG: confere sozinho, num vídeo exportado, todas as regras do André que dá pra medir.

Uso:  python fmg_qc.py VIDEO_POST.mp4 [--cliente "Atacado Litoral"] [--alcool] [--sfx NOME_sfx.json] [--json saida.json]
Sai com código 0 se não tiver nenhuma REPROVA; 1 se tiver. AVISO = olhar no olho, não trava.

Confere: formato 1080x1920 + faststart | loudness -14,5 LUFS | último segundo com som | buracos de silêncio |
duração | título (barra azul) desde o início, com 10% de margem e SAINDO aos ~5 s (nunca o vídeo todo) | legenda amarela embaixo, ~74% da altura (NUNCA no meio) e
dentro da margem | texto amarelo em cima de rosto | logo fixa do cliente idêntica | SFX por minuto.
"""
import argparse, json, os, re, subprocess, sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")  # o opencv 5 avisa a toa no terminal

REPROVA, AVISO, OK = "REPROVA", "AVISO", "OK"


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def probe(v):
    r = sh(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration",
            "-of", "json", v])
    j = json.loads(r.stdout)
    vs = [s for s in j["streams"] if s["codec_type"] == "video"][0]
    has_a = any(s["codec_type"] == "audio" for s in j["streams"])
    return vs["width"], vs["height"], float(j["format"]["duration"]), has_a


def faststart(v):
    with open(v, "rb") as f:
        pos = 0
        size_total = os.path.getsize(v)
        while pos < size_total:
            f.seek(pos)
            h = f.read(16)
            if len(h) < 8:
                break
            sz = int.from_bytes(h[:4], "big"); typ = h[4:8].decode("latin1")
            if sz == 1:
                sz = int.from_bytes(h[8:16], "big")
            if typ == "moov":
                return True
            if typ == "mdat":
                return False
            if sz < 8:
                break
            pos += sz
    return False


def loudness(v):
    r = sh(["ffmpeg", "-hide_banner", "-nostats", "-i", v, "-af", "ebur128", "-f", "null", "-"])
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    return float(m[-1]) if m else None


def vol_final(v):
    r = sh(["ffmpeg", "-hide_banner", "-sseof", "-1", "-i", v, "-af", "volumedetect", "-vn", "-f", "null", "-"])
    m = re.search(r"mean_volume:\s+(-?[\d.]+) dB", r.stderr)
    return float(m.group(1)) if m else None


def silencios(v, dur):
    r = sh(["ffmpeg", "-hide_banner", "-i", v, "-af", "silencedetect=n=-45dB:d=0.8", "-vn", "-f", "null", "-"])
    ini = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", r.stderr)]
    fim = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    fim += [dur] * (len(ini) - len(fim))
    return [(round(a, 2), round(b, 2)) for a, b in zip(ini, fim)]


def quadros(v, tempos, w=540, h=960):
    out = []
    for t in tempos:
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", v, "-frames:v", "1", "-vf",
                            f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
        if len(r.stdout) == w * h * 3:
            out.append((t, np.frombuffer(r.stdout, np.uint8).reshape(h, w, 3).astype(int)))
    return out


ESTILO_TITULO = "azul"


def barra_azul(fr, margem=0.10):
    """Margens do título no estilo da peça (azul, vermelha ou amarela). Nome antigo mantido."""
    import fmg_titulo
    return fmg_titulo.margens(fr, ESTILO_TITULO)


def amarelo(fr):
    """máscara do amarelo da legenda/palavras de impacto (Bangers amarelo FMG)."""
    r, g, b = fr[:, :, 0], fr[:, :, 1], fr[:, :, 2]
    return (r > 225) & (g > 200) & (b < 90)


_YUNET = os.path.join(AQUI, "modelos", "face_detection_yunet_2023mar.onnx")


def rostos(fr):
    """Rostos no quadro (x, y, w, h). Usa o YuNet que vem com o motor: o OpenCV 5 nao traz mais o haarcascade."""
    try:
        import cv2
        img = cv2.cvtColor(fr.astype(np.uint8), cv2.COLOR_RGB2BGR)
        h, w = img.shape[:2]
        if os.path.exists(_YUNET):
            det = cv2.FaceDetectorYN.create(_YUNET, "", (w, h), 0.7, 0.3, 50)
            _, faces = det.detect(img)
            if faces is None:
                return []
            return [tuple(max(0, int(v)) for v in f[:4]) for f in faces if f[2] >= 50 and f[3] >= 50]
        casc = cv2.CascadeClassifier(os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml"))
        if casc.empty():
            return []
        g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        return casc.detectMultiScale(g, 1.15, 6, minSize=(50, 50))
    except Exception:
        return []


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("--cliente", default="")
    ap.add_argument("--alcool", action="store_true"); ap.add_argument("--sfx"); ap.add_argument("--json")
    ap.add_argument("--sem-titulo", action="store_true", help="peça que de propósito não tem título")
    ap.add_argument("--titulo-estilo", default="azul", choices=("azul", "vermelha", "amarela"))
    a = ap.parse_args(argv)
    global ESTILO_TITULO
    ESTILO_TITULO = a.titulo_estilo
    nome_tit = {"azul": "barra azul", "vermelha": "faixa vermelha", "amarela": "título Bangers"}[a.titulo_estilo]
    res = []

    def add(item, status, det):
        res.append(dict(item=item, status=status, detalhe=det))

    W, H, dur, has_a = probe(a.video)
    add("Formato", OK if (W, H) == (1080, 1920) else AVISO, f"{W}x{H}" + ("" if (W, H) == (1080, 1920) else " (POST deve ser 1080x1920)"))
    fs = faststart(a.video)
    add("Faststart", OK if fs else REPROVA, "moov no início" if fs else "sem faststart: refazer o POST com -movflags +faststart")
    add("Duração", OK if dur <= 45 else AVISO, f"{dur:.1f} s" + ("" if dur <= 45 else " (mirar 30-40 s; oferecer versão curta)"))

    if not has_a:
        add("Áudio", REPROVA, "vídeo sem áudio (todo vídeo leva trilha + SFX)")
    else:
        lu = loudness(a.video)
        if lu is None:
            add("Loudness", AVISO, "não consegui medir")
        else:
            # calibrado nos aprovados do André (CapCut sai entre -16 e -12)
            st = OK if -16.0 <= lu <= -12.0 else (AVISO if -18.0 <= lu <= -10.0 else REPROVA)
            add("Loudness", st, f"{lu:.1f} LUFS (alvo -14,5; ok -16 a -12)")
        vf = vol_final(a.video)
        add("Último segundo", OK if vf is not None and vf > -40 else REPROVA,
            f"{vf} dB" + ("" if vf is not None and vf > -40 else " (fechamento mudo: trilha tem que ir até o fim)"))
        sil = [s for s in silencios(a.video, dur) if s[0] > 0.3]
        add("Silêncio no meio", OK if not sil else AVISO,
            "nenhum" if not sil else "buracos em " + ", ".join(f"{x}-{y}s" for x, y in sil[:5]))

    # ---- quadros
    tempos = [0.5] + [t for t in np.arange(1.0, dur - 0.3, 1.0)]
    frs = quadros(a.video, tempos)
    fw = 540

    if not a.sem_titulo:
        b0 = barra_azul(frs[0][1]) if frs else None
        add("Título no início", OK if b0 else REPROVA, f"{nome_tit} em 0,5 s" if b0 else f"sem {nome_tit} em 0,5 s (título desde o quadro 0)")
        ruins, fica = [], []
        for t, fr in frs:
            m = barra_azul(fr)
            if t <= 5.0 and m and (m[0] < 0.095 or m[1] < 0.095):   # margem só enquanto o título está na tela
                ruins.append(f"{t:.1f}s ({m[0]*100:.1f}%/{m[1]*100:.1f}%)")
            if t >= 6.0 and m and m[0] >= 0.085 and m[1] >= 0.085:   # barra com margem = título que não saiu
                fica.append(t)
        add("Margem do título (10%)", OK if not ruins else REPROVA,
            "10% de cada lado nos quadros do título" if not ruins else "fora em " + ", ".join(ruins[:4]))
        depois = [t for t, _ in frs if t >= 6.0]
        if depois:   # regra do André: título só na retenção (~5 s) e sai; nunca o vídeo todo
            pc = len(fica) / len(depois)
            add("Título sai depois de ~5 s", OK if pc < 0.2 else REPROVA,
                "sai na retenção" if pc < 0.2 else f"{nome_tit} ainda na tela em {pc*100:.0f}% dos quadros depois de 6 s (tem que sair aos ~5 s)")

    # legenda amarela: altura e margem
    ys, fora, cobre = [], [], []
    for t, fr in frs:
        h = fr.shape[0]
        m = amarelo(fr)
        m[: int(h * 0.30)] = False  # topo é título
        if m.sum() < 150:
            continue
        yy, xx = np.where(m)
        ys.append(yy.mean() / h)
        if xx.min() / fw < 0.06 or (fw - 1 - xx.max()) / fw < 0.06:
            fora.append(f"{t:.0f}s")
        for (x, y, w_, h_) in rostos(fr):
            # olhos e boca = faixa central do rosto
            ins = m[y + int(h_ * 0.2): y + int(h_ * 0.9), x: x + w_]
            if ins.sum() > 120:
                cobre.append(f"{t:.0f}s")
                break
    if ys:
        med = float(np.median(ys))
        # regra do André: NUNCA no meio da tela; embaixo, na altura do peito (~74%). Fora disso REPROVA.
        add("Altura da legenda", OK if 0.70 <= med <= 0.78 else REPROVA,
            f"centro em {med*100:.0f}% da altura (regra: ~74%, aceito 70-78%)"
            + ("" if 0.70 <= med <= 0.78 else " - legenda fora da região do André, não entrega"))
        add("Legenda na margem", OK if not fora else AVISO, "dentro" if not fora else "encostando na borda em " + ", ".join(fora[:5]))
        add("Texto sobre rosto", OK if not cobre else AVISO,
            "nenhum" if not cobre else "amarelo em cima de olho/boca em " + ", ".join(cobre[:6]) + " (conferir no olho)")
    else:
        add("Legenda", AVISO, "não achei legenda amarela (vídeo com fala precisa de legenda)")

    # logo fixa
    try:
        import fmg_edit as F
        fixa = F.logo_fixa_cliente(a.cliente) if a.cliente else None
    except Exception:
        fixa = None
    if fixa:
        from PIL import Image
        ov = np.asarray(Image.open(fixa).convert("RGBA").resize((fw, 960), Image.LANCZOS)).astype(int)
        mk = ov[:, :, 3] > 250
        difs = [np.abs(fr[mk] - ov[:, :, :3][mk]).mean() for _, fr in frs[1:6]]
        d = float(np.median(difs)) if difs else 999
        add("Logo do cliente", OK if d < 14 else REPROVA,
            f"idêntica aos aprovados (dif {d:.1f})" if d < 14 else f"diferente da aprovada (dif {d:.1f}): usar o overlay do acervo")

    # SFX por minuto
    sfx = a.sfx or re.sub(r"_(POST|MASTER)\.mp4$", "_sfx.json", a.video)
    if os.path.exists(sfx):
        try:
            lst = json.load(open(sfx, encoding="utf-8"))
            n = len(lst)
            ts = sorted(float(x[1]) for x in lst)
            mom = [t for i, t in enumerate(ts) if i == 0 or t - ts[i - 1] > 0.5]   # SFX empilhados = 1 momento
            pm = len(mom) / (dur / 60)
            add("SFX por minuto", OK if 8 <= pm <= 32 else AVISO,
                f"{n} SFX em {len(mom)} momentos = {pm:.1f}/min (André em vídeo de apresentador: 12-23/min; publi cheia de texto vai a ~30)")
            gaps = [b - a for a, b in zip([0.0] + ts, ts + [dur])]
            mb = max(gaps) if gaps else dur
            add("Buraco sem SFX", OK if mb <= 6 else AVISO,
                f"maior trecho sem SFX {mb:.1f}s (regra: troca de cena/texto sempre com SFX; buraco > 6s = conferir)")
        except Exception:
            pass

    if a.alcool:
        add("Aviso +18", AVISO, "conferir no olho: só nos 5 primeiros segundos, texto completo")

    nrep = sum(r["status"] == REPROVA for r in res)
    nav = sum(r["status"] == AVISO for r in res)
    larg = max(len(r["item"]) for r in res)
    print(f"\nFISCAL FMG - {os.path.basename(a.video)}")
    for r in res:
        print(f"  {r['status']:8} {r['item']:<{larg}}  {r['detalhe']}")
    veredito = "REPROVADO" if nrep else ("APROVADO COM AVISOS" if nav else "APROVADO")
    print(f"\n  => {veredito}  ({nrep} reprova, {nav} aviso)\n")
    if a.json:
        json.dump(dict(video=a.video, veredito=veredito, itens=res), open(a.json, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
    return 1 if nrep else 0


if __name__ == "__main__":
    sys.exit(main())
