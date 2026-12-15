"""Edicao BEM ELABORADA - Pureza Drink Manezinho (Sugar Daddy), teste da skill.
EDL manual -> pedacos HDR tone-mapped 1440x2560 -> compositor frame a frame (zoom, shake, flash,
titulo, checklist, stickers, legenda pop) -> mix voz+natural+SFX+trilha com ducking -> MASTER + POST."""
import json, os, subprocess, sys, math, wave
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from concurrent.futures import ThreadPoolExecutor

FMG = r"C:/Users/Floripa Mil Grau/OpenBot/Shared/FMG Edicao Rapida"
sys.path.insert(0, FMG)
import fmg_edit as F

AQUI = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(AQUI)
TRAB = os.path.join(PROJ, "_trabalho")
SRC = r"C:/Users/Floripa Mil Grau/Downloads/Photos-1-001 (7)/IMG_5655.MOV"
W48 = os.path.join(TRAB, "audio", "IMG_5655_48k.wav")
MUSICA = os.path.join(FMG, "trilhas", "funk_breakbeat_happy_cook_AlexGuz_pixabay.mp3")
SFX = os.path.join(FMG, "sfx")
FONT_B = os.path.join(FMG, "fonts", "Bangers-Regular.ttf")
FONT_I = os.path.join(FMG, "fonts", "Integral-CF-Heavy.otf")
FONT_E = "C:/Windows/Fonts/seguiemj.ttf"
FPS, BW, BH, OW, OH, SR = 30, 1440, 2560, 1080, 1920, 48000
PED = os.path.join(AQUI, "pedacos"); os.makedirs(PED, exist_ok=True)
NOME = "SUGAR_DADDY_ELABORADA"
# Título = gancho aprovado, na barra azul FMG (fmg_titulo.py: 10% de margem de cada lado, nunca mexer na mão)
TITULO = "CRIAMOS UM NOVO|DRINK MANEZINHO"

CORR = {"manézinho.": "manezinho.", "dá": "da", "creio?": "querido?", "Resolveu": "resolveu", "drink,": "drink,"}

# ------------------------------------------------------------------ EDL (segundos do bruto)
# fala: (tipo, ini, fim, tag)  acao: (tipo, ini, fim, velocidade, tag, vol_natural)
EDL = [
    ("acao", 143.30, 144.50, 1.5, "teaser", 0.5),
    ("fala", 11.30, 17.50, "gancho"),
    ("fala", 21.70, 27.80, "ingred"),
    ("fala", 40.70, 44.50, "copo"),
    ("acao", 107.00, 110.40, 1.7, "gelo", 0.6),
    ("fala", 53.10, 57.60, "maturidade"),
    ("fala", 63.50, 69.70, "jovialidade"),
    ("fala", 72.60, 74.30, "zero"),
    ("acao", 126.60, 129.70, 2.0, "licor", 0.5),
    ("fala", 129.70, 133.30, "medida"),
    ("acao", 135.60, 141.90, 3.0, "abre", 0.0),
    ("acao", 141.90, 144.90, 1.5, "serve", 0.6),
    ("fala", 144.90, 148.10, "pronto"),
    ("fala", 179.60, 183.70, "nome"),
    ("fala", 195.57, 197.80, "pergunta"),   # sem "Estepo" (nao ofende o telespectador)
    ("acao", 197.80, 199.85, 1.0, "gole", 0.8),   # fala de bastidor depois do gole sai (embolada, risada)
]
FIM_DUR = 1.7   # cartela final congelada


def run(cmd):
    r = subprocess.run(F.ajustar_encoder(cmd), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise SystemExit("ERRO: " + " ".join(cmd[:6]) + "\n" + r.stderr[-1500:])
    return r


# ------------------------------------------------------------------ 1. plano
def montar_plano():
    words = json.load(open(os.path.join(TRAB, "transc", "IMG_5655.MOV.json"), encoding="utf-8"))
    x48, _ = F.ler_wav(W48)
    dur = len(x48) / SR
    c = {"w48": W48, "dur": dur}
    pecas = []   # {src_a, n, speed, tag, kind, words:[(txt, out_s, out_e)], vol}
    t = 0
    for it in EDL:
        if it[0] == "fala":
            _, a, b, tag = it
            ws = [w for w in words if a <= w["s"] < b and w["w"].strip(" .,?!").lower() != "estepo"]
            for k, (s, e, wl) in enumerate(F.refinar_bordas(c, ws)):
                s, e = max(s, a), min(e, b)   # nunca vaza pra fora do trecho escolhido (ex.: rabo do "Estepo")
                n = max(1, round((e - s) * FPS))
                ow = [(CORR.get(w["w"], w["w"]), t / FPS + (w["s"] - s), t / FPS + (w["e"] - s)) for w in wl]
                pecas.append(dict(src_a=s, n=n, speed=1.0, tag=tag, kind="fala", sub=k, words=ow, vol=1.0, t0=t / FPS))
                t += n
        else:
            _, a, b, sp, tag, vol = it
            n = max(1, round((b - a) / sp * FPS))
            pecas.append(dict(src_a=a, n=n, speed=sp, tag=tag, kind="acao", sub=0, words=[], vol=vol, t0=t / FPS))
            t += n
    return pecas, t


# ------------------------------------------------------------------ 2. video base
def render_peca(args):
    i, p = args
    out = os.path.join(PED, f"p{i:03d}_{p['src_a']:.3f}_{p['speed']}_{p['n']}.mp4")
    if os.path.exists(out):
        return out
    vf = (f"setpts=(PTS-STARTPTS)/{p['speed']},scale={BW}:{BH}:force_original_aspect_ratio=increase:flags=lanczos,"
          f"crop={BW}:{BH},{F.TONEMAP},fps={FPS},setsar=1,tpad=stop_mode=clone:stop_duration=2")
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{p['src_a']:.4f}", "-i", SRC, "-an", "-vf", vf,
         "-frames:v", str(p["n"]), "-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "14", "-b:v", "0",
         "-g", "30", "-pix_fmt", "yuv420p", "-video_track_timescale", "30000", out + ".tmp.mp4"])
    os.replace(out + ".tmp.mp4", out)
    return out


def render_base(pecas):
    with ThreadPoolExecutor(3) as ex:
        outs = list(ex.map(render_peca, enumerate(pecas)))
    lst = os.path.join(PED, "lista.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for o in outs:
            f.write("file '" + o.replace("\\", "/") + "'\n")
    base = os.path.join(AQUI, "base.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", base])
    return base


# ------------------------------------------------------------------ 3. graficos
def fonte(p, s):
    return ImageFont.truetype(p, s)


def texto_rgba(partes, stroke=8, fill=(255, 255, 255), pad=24, sombra=False, bg=None, bg_pad=(34, 18), raio=28, rot=0):
    """partes: lista de (texto, fonte_path, tamanho) ou ('EMOJI', char, tamanho) numa linha"""
    pecas = []
    for kind, txt, sz in partes:
        if kind == "E":
            f = fonte(FONT_E, 109)
            im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((8, 8), txt, font=f, embedded_color=True)
            im = im.crop(im.getbbox())
            k = sz / im.height
            im = im.resize((max(1, int(im.width * k)), sz), Image.LANCZOS)
            pecas.append(im)
        else:
            f = fonte(kind, sz)
            bb = ImageDraw.Draw(Image.new("RGBA", (1, 1))).textbbox((0, 0), txt, font=f, stroke_width=stroke)
            im = Image.new("RGBA", (bb[2] - bb[0] + 4, bb[3] - bb[1] + 4), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((-bb[0] + 2, -bb[1] + 2), txt, font=f, fill=fill,
                                    stroke_width=stroke, stroke_fill=(10, 10, 10))
            pecas.append(im)
    gap = 18
    w = sum(p.width for p in pecas) + gap * (len(pecas) - 1)
    h = max(p.height for p in pecas)
    lin = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    x = 0
    for p in pecas:
        lin.alpha_composite(p, (x, (h - p.height) // 2)); x += p.width + gap
    if bg:
        bw, bh = lin.width + 2 * bg_pad[0], lin.height + 2 * bg_pad[1]
        card = Image.new("RGBA", (bw + 12, bh + 12), (0, 0, 0, 0))
        d = ImageDraw.Draw(card)
        d.rounded_rectangle((8, 10, bw + 8, bh + 10), raio, fill=(0, 0, 0, 120))
        d.rounded_rectangle((2, 2, bw + 2, bh + 2), raio, fill=bg)
        card.alpha_composite(lin, (bg_pad[0] + 2, bg_pad[1] + 2))
        lin = card
    if rot:
        lin = lin.rotate(rot, resample=Image.BICUBIC, expand=True)
    out = Image.new("RGBA", (lin.width + 2 * pad, lin.height + 2 * pad), (0, 0, 0, 0))
    out.alpha_composite(lin, (pad, pad))
    return np.array(out)


def empilha(linhas, gap=0):
    w = max(l.shape[1] for l in linhas); h = sum(l.shape[0] for l in linhas) + gap * (len(linhas) - 1)
    out = np.zeros((h, w, 4), np.uint8); y = 0
    for l in linhas:
        x = (w - l.shape[1]) // 2
        out[y:y + l.shape[0], x:x + l.shape[1]] = l; y += l.shape[0] + gap
    return out


def blend(frame, rgba, cx, cy, escala=1.0, alpha=1.0, ancora="c"):
    if alpha <= 0.01 or escala <= 0.02:
        return
    im = rgba
    if abs(escala - 1) > 0.005:
        im = cv2.resize(rgba, (max(1, int(rgba.shape[1] * escala)), max(1, int(rgba.shape[0] * escala))),
                        interpolation=cv2.INTER_LINEAR if escala > 1 else cv2.INTER_AREA)
    h, w = im.shape[:2]
    x0 = int(cx - w / 2) if ancora in ("c", "t") else int(cx)
    y0 = int(cy - h / 2) if ancora == "c" else int(cy)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(OW, x0 + w), min(OH, y0 + h)
    if xa >= xb or ya >= yb:
        return
    sub = im[ya - y0:yb - y0, xa - x0:xb - x0].astype(np.float32)
    a = sub[..., 3:4] / 255.0 * alpha
    reg = frame[ya:yb, xa:xb].astype(np.float32)
    frame[ya:yb, xa:xb] = (reg * (1 - a) + sub[..., :3] * a).astype(np.uint8)


def pop(t, t0, dur=0.22, over=1.18):
    """escala com overshoot: 0 -> over -> 1"""
    if t < t0:
        return 0.0
    u = (t - t0) / dur
    if u >= 1:
        return 1.0
    if u < 0.6:
        return over * (u / 0.6) ** 0.7
    return over + (1 - over) * ((u - 0.6) / 0.4)


def ease(u):
    u = min(max(u, 0), 1)
    return u * u * (3 - 2 * u)


# ------------------------------------------------------------------ 4. legenda
def blocos_legenda(pecas):
    ws = []
    for p in pecas:
        for txt, s, e in p["words"]:
            ws.append([txt, s, e, p["tag"]])
    blocos, cur = [], []
    for w in ws:
        txt = w[0].strip()
        if not txt:
            continue
        if cur:
            chars = sum(len(x[0]) for x in cur) + len(cur) + len(txt)
            fim_frase = cur[-1][0][-1] in ".?!,"
            if len(cur) >= 3 or chars > 17 or fim_frase or w[1] - cur[-1][2] > 0.35 or w[3] != cur[-1][3]:
                blocos.append(cur); cur = []
        cur.append([txt, w[1], w[2], w[3]])
    if cur:
        blocos.append(cur)
    out = []
    for i, b in enumerate(blocos):
        ini = b[0][1]
        fim = b[-1][2] + 0.25
        if i + 1 < len(blocos):
            fim = min(fim, blocos[i + 1][0][1])
        txt = " ".join(x[0] for x in b).rstrip(".,").upper()
        out.append(dict(ini=ini, fim=fim, txt=txt, tag=b[0][3]))
    return out


# ------------------------------------------------------------------ 5. eventos
def eventos(pecas, total):
    def peca(tag, sub=0):
        return next(p for p in pecas if p["tag"] == tag and p["sub"] == sub)

    def palavra(tag, chave):
        for p in pecas:
            if p["tag"] == tag:
                for txt, s, e in p["words"]:
                    if chave.lower() in txt.lower():
                        return s
        raise KeyError(chave)

    def src2out(tag, src_t):
        p = peca(tag)
        return p["t0"] + (src_t - p["src_a"]) / p["speed"]

    # tss da tampa: pico de energia agudo no trecho da abertura
    x, _ = F.ler_wav(W48)
    a, b = int(136.5 * SR), int(141.9 * SR)
    seg = np.abs(np.diff(x[a:b]))
    env = np.convolve(seg, np.ones(480) / 480, mode="same")
    t_tss_src = 136.5 + int(np.argmax(env)) / SR

    E = dict(
        cut_fala=peca("gancho")["t0"],
        licor43=palavra("ingred", "licor"),
        pureza=palavra("ingred", "purezinha"),
        copo=palavra("copo", "copinho"),
        gelo=palavra("copo", "gelo"),
        gelo_ins=peca("gelo")["t0"],
        zero=palavra("zero", "zero"),
        licor_ins=peca("licor")["t0"],
        abre=peca("abre")["t0"],
        tss=src2out("abre", t_tss_src),
        serve=peca("serve")["t0"],
        pronto=palavra("pronto", "pronto"),
        nome=peca("nome")["t0"],
        sugar=palavra("nome", "sugar"),
        gole=peca("gole")["t0"],
        pergunta=peca("pergunta")["t0"],
        fim=total / FPS,
    )
    E["gole_fim"] = E["gole"] + 1.9
    return E


# ------------------------------------------------------------------ 6. compositor
def zoom_em(t, pecas, E):
    """zoom base (alterna nos jump cuts), punch nas palavras-chave, push nas acoes"""
    p = None
    for q in pecas:
        if q["t0"] <= t:
            p = q
        else:
            break
    if p is None or t >= E["fim"]:
        return 1.0, (0.5, 0.42)
    u = (t - p["t0"]) / (p["n"] / FPS)
    if p["kind"] == "acao":
        if p["tag"] == "teaser":
            return 1.25 - 0.17 * ease(u), (0.5, 0.62)
        if p["tag"] == "abre":
            return 1.30, (0.55, 0.55)
        if p["tag"] == "gole":
            return 1.06 + 0.06 * u, (0.5, 0.40)
        return 1.04 + 0.10 * u, (0.5, 0.60)
    idx = sum(1 for q in pecas if q["kind"] == "fala" and q["t0"] < p["t0"])
    z = 1.0 if idx % 2 == 0 else 1.12
    for chave in ("zero", "sugar", "pronto"):
        if chave in E and E[chave] <= t < E[chave] + 1.6 and p["t0"] <= E[chave]:
            z += 0.14 * ease((t - E[chave] + 0.05) / 0.14)
    return z, (0.5, 0.40)


def compor(base, pecas, total, E, legs, saida):
    n_fim = int(FIM_DUR * FPS)
    N = total + n_fim
    # --- graficos fixos
    import fmg_titulo
    p_tit = os.path.join(TRAB, "titulo_barra.png")
    fmg_titulo.barra_png(TITULO, p_tit, OW, OH)
    tit_full = np.asarray(Image.open(p_tit).convert("RGBA"))
    ys_t, xs_t = np.where(tit_full[:, :, 3] > 0)
    titulo = np.ascontiguousarray(tit_full[ys_t.min():ys_t.max() + 1, xs_t.min():xs_t.max() + 1])
    tit_cx, tit_cy = (xs_t.min() + xs_t.max() + 1) / 2, (ys_t.min() + ys_t.max() + 1) / 2
    aviso = texto_rgba([(FONT_I, "BEBA COM MODERAÇÃO. PROIBIDO PARA MENORES DE 18 ANOS.", 24)], stroke=0,
                       bg=(0, 0, 0, 150), bg_pad=(22, 12), raio=18, pad=4)
    chips = [("licor43", texto_rgba([(FONT_I, "LICOR 43", 40)], stroke=0, fill=(20, 20, 20), bg=(255, 229, 0, 255), raio=22, rot=3)),
             ("pureza", texto_rgba([(FONT_I, "+ PUREZA ZERO", 40)], stroke=0, fill=(255, 255, 255), bg=(25, 135, 60, 255), raio=22, rot=-2)),
             ("copo", texto_rgba([(FONT_I, "+ COPO", 40)], stroke=0, fill=(20, 20, 20), bg=(255, 255, 255, 255), raio=22, rot=2)),
             ("gelo", texto_rgba([(FONT_I, "+ GELO", 40), ("E", "🧊", 52)], stroke=0, fill=(20, 20, 20), bg=(190, 235, 255, 255), raio=22, rot=-3))]
    zero = texto_rgba([(FONT_I, "ZERO AÇÚCAR", 52), ("E", "😏", 64)], stroke=0, fill=(255, 255, 255), bg=(25, 135, 60, 255), raio=26, rot=-5)
    tss = texto_rgba([(FONT_B, "PSSST!", 150)], stroke=9, fill=(255, 255, 255), rot=8)
    pronto = texto_rgba([(FONT_B, "PRONTO!", 130)], stroke=9, fill=(255, 229, 0), rot=-6)
    sugar = empilha([texto_rgba([(FONT_I, "SUGAR", 150)], stroke=12, fill=(255, 229, 0)),
                     texto_rgba([(FONT_I, "DADDY", 150), ("E", "💸", 140)], stroke=12, fill=(255, 229, 0))], gap=-50)
    ok = texto_rgba([("E", "👌", 170)], stroke=0)
    dia2 = empilha([texto_rgba([(FONT_I, "DIA 2", 120)], stroke=10, fill=(255, 229, 0)),
                    texto_rgba([(FONT_I, "TEM MAIS", 96), ("E", "👀", 100)], stroke=9)], gap=-36)
    leg_cache = {}

    def leg_img(txt):
        if txt not in leg_cache:
            leg_cache[txt] = texto_rgba([(FONT_B, txt, 112)], stroke=7, fill=(255, 229, 0))
        return leg_cache[txt]

    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", base, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                           stdout=subprocess.PIPE, bufsize=BW * BH * 3 * 2)
    enc = subprocess.Popen(F.ajustar_encoder(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OW}x{OH}",
                            "-r", str(FPS), "-i", "-", "-c:v", "h264_nvenc", "-preset", "p6", "-rc", "vbr", "-cq", "15",
                            "-b:v", "0", "-maxrate", "40M", "-bufsize", "80M", "-pix_fmt", "yuv420p", "-g", "60",
                            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", saida]),
                           stdin=subprocess.PIPE)
    rng = np.random.default_rng(3)
    last = None
    for fi in range(N):
        t = fi / FPS
        if fi < total:
            raw = dec.stdout.read(BW * BH * 3)
            if len(raw) < BW * BH * 3:
                raw = last
            last = raw
        else:
            raw = last
        src = np.frombuffer(raw, np.uint8).reshape(BH, BW, 3)
        z, (fx, fy) = zoom_em(t, pecas, E)
        # shake no impacto do SUGAR DADDY
        sx = sy = 0
        if E["sugar"] <= t < E["sugar"] + 0.4:
            k = 1 - (t - E["sugar"]) / 0.4
            sx, sy = rng.normal(0, 18 * k), rng.normal(0, 18 * k)
            z = max(z, 1.06)
        cw, ch = BW / z, BH / z
        x0 = min(max(fx * BW - cw / 2 + sx, 0), BW - cw)
        y0 = min(max(fy * BH - ch / 2 + sy, 0), BH - ch)
        M = np.array([[OW / cw, 0, -x0 * OW / cw], [0, OH / ch, -y0 * OH / ch]], np.float32)
        fr = cv2.warpAffine(src, M, (OW, OH), flags=cv2.INTER_AREA if z < 1.33 else cv2.INTER_LINEAR,
                            borderMode=cv2.BORDER_REFLECT)
        if t >= E["fim"]:   # cartela final: congela, desfoca e escurece
            u = ease((t - E["fim"]) / 0.25)
            bl = cv2.GaussianBlur(fr, (0, 0), 18)
            fr = (fr * (1 - u) + (bl * 0.45) * u).astype(np.uint8)
        fr = np.ascontiguousarray(fr)
        # flash
        for tf, d in ((0.0, 0.18), (E["sugar"], 0.16), (E["fim"], 0.12)):
            if tf <= t < tf + d:
                a = 0.85 * (1 - (t - tf) / d)
                fr[:] = (fr * (1 - a) + 255 * a).astype(np.uint8)

        # titulo sempre em cima
        # barra na posição exata do fmg_titulo (margem 10%); o pop só anima a entrada e termina em 1.0
        # titulo SO NA RETENCAO: entra em 0 e sai aos ~5 s (regra do André, nunca o vídeo todo)
        if t < F.TITULO_SEG:
            blend(fr, titulo, tit_cx, tit_cy, escala=pop(t, 0.02, 0.28, 1.0),  # sem overshoot: nunca passa da margem
                  alpha=min(1.0, (F.TITULO_SEG - t) / 0.25))
        # aviso +18 so nos 5 primeiros segundos
        if t < 5.0:
            blend(fr, aviso, OW / 2, 1470, alpha=min(1, t / 0.2, (5.0 - t) / 0.3))
        # checklist de ingredientes (esquerda, acumula)
        if E["licor43"] - 0.05 <= t < E["gelo_ins"] + 1.6:
            sai = ease((t - (E["gelo_ins"] + 1.3)) / 0.3)
            for k, (key, img) in enumerate(chips):
                s = pop(t, E[key] - 0.05, 0.22, 1.2)
                blend(fr, img, 70 + img.shape[1] / 2 - sai * 600, 560 + k * 92, escala=s)
        # ZERO acucar
        if E["zero"] - 0.05 <= t < E["licor_ins"] + 0.6:
            blend(fr, zero, OW / 2 + 170, 1060, escala=pop(t, E["zero"] - 0.05, 0.24, 1.25))
        # PSSST na tampa
        if E["tss"] - 0.03 <= t < E["serve"] + 0.15:
            blend(fr, tss, OW / 2 + 250, 960, escala=pop(t, E["tss"] - 0.03, 0.18, 1.3))
        # PRONTO
        if E["pronto"] <= t < E["nome"]:
            blend(fr, pronto, OW / 2 - 200, 1000, escala=pop(t, E["pronto"], 0.2, 1.25))
        # SUGAR DADDY
        if E["sugar"] <= t < E["pergunta"]:
            sai = 1 - ease((t - (E["pergunta"] - 0.15)) / 0.15)
            blend(fr, sugar, OW / 2, 1010, escala=pop(t, E["sugar"], 0.26, 1.3) * sai)
        # gole aprovado
        if E["gole_fim"] - 0.6 <= t < E["fim"]:
            blend(fr, ok, OW / 2 + 270, 980, escala=pop(t, E["gole_fim"] - 0.6, 0.2, 1.3))
        # legenda (some quando o SUGAR DADDY gigante esta na tela)
        if t < E["fim"]:
            for L in legs:
                if L["ini"] <= t < L["fim"]:
                    if L["tag"] == "nome" and t >= E["sugar"]:
                        break
                    blend(fr, leg_img(L["txt"]), OW / 2, int(OH * 0.74), escala=pop(t, L["ini"], 0.12, 1.12))
                    break
        # cartela final
        if t >= E["fim"]:
            blend(fr, dia2, OW / 2, 900, escala=pop(t, E["fim"] + 0.05, 0.26, 1.2))
        enc.stdin.write(fr.tobytes())
        if fi % 150 == 0:
            print(f"  frame {fi}/{N}", flush=True)
    enc.stdin.close(); enc.wait(); dec.stdout.close(); dec.wait()
    return N


# ------------------------------------------------------------------ 7. audio
def carregar(path, sr=SR):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(sr), "-"],
                       capture_output=True)
    return np.frombuffer(r.stdout, np.float32).reshape(-1, 2).copy()


def salvar(path, y):
    y = np.clip(y, -1, 1)
    with wave.open(path, "w") as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes((y * 32767).astype(np.int16).tobytes())


def plano_sfx_elaborada(pecas, total, E):
    """Eventos do vídeo -> fmg_sfx. AJUSTAR por job: quais chaves de E são texto/revelação/CTA."""
    sys.path.insert(0, FMG)
    import fmg_sfx
    Ev = fmg_sfx.Ev
    ev = [Ev(0.0, "gancho"), Ev(0.0, "titulo")]
    ant = None
    for p in pecas:                                     # troca de cena / jump cut
        if ant is not None and p["t0"] > 0.3:
            if p["kind"] != ant["kind"]:
                ev.append(Ev(p["t0"], "broll_entra" if p["kind"] == "acao" else "broll_sai"))
            elif p["kind"] == "acao" or p["tag"] != ant["tag"]:
                ev.append(Ev(p["t0"], "transicao" if p["kind"] == "acao" else "corte"))
            else:
                ev.append(Ev(p["t0"], "corte"))
        ant = p
    for k in ("licor43", "pureza", "copo", "gelo", "zero", "pronto"):   # chips / stickers que pulam na tela
        ev.append(Ev(E[k] - 0.05, "texto"))
    ev.append(Ev(E["gole_fim"] - 0.6, "texto"))
    ev.append(Ev(E["sugar"], "revelacao"))
    ev.append(Ev(E["fim"], "cta"))
    palavras = [(w[0], w[1], w[2]) for p in pecas for w in p["words"]]
    plano = fmg_sfx.planejar(ev, total / FPS + FIM_DUR, palavras=palavras, destaques=["manezinho", "querido"])
    plano.append(["destampar", round(E["tss"], 3), 1.0, 0.2, "acao"])     # som real da tampa
    plano.sort(key=lambda p: p[1])
    return plano


def mix(pecas, total, E):
    N = int(round((total / FPS + FIM_DUR) * SR))
    x, _ = F.ler_wav(W48)
    voz = np.zeros(N, np.float32); nat = np.zeros(N, np.float32)
    fd = int(0.006 * SR)
    for p in pecas:
        o = int(round(p["t0"] * SR)); n = int(round(p["n"] / FPS * SR))
        a = int(round(p["src_a"] * SR))
        if p["kind"] == "fala":
            seg = x[a:a + n].copy()
        else:
            m = int(n * p["speed"])
            raw = x[a:a + m]
            seg = np.interp(np.linspace(0, len(raw) - 1, n), np.arange(len(raw)), raw).astype(np.float32) * p["vol"]
        seg = seg[:n]
        if len(seg) > 2 * fd:
            seg[:fd] *= np.linspace(0, 1, fd); seg[-fd:] *= np.linspace(1, 0, fd)
        (voz if p["kind"] == "fala" else nat)[o:o + len(seg)] += seg
    tmpv = os.path.join(AQUI, "voz.wav"); salvar(tmpv, np.stack([voz, voz], 1))
    tmpv2 = os.path.join(AQUI, "voz_f.wav")
    run(["ffmpeg", "-v", "error", "-y", "-i", tmpv, "-af",
         "highpass=f=75,lowpass=f=15000,acompressor=threshold=0.08:ratio=3:attack=8:release=120:makeup=1.6,alimiter=limit=0.95",
         tmpv2])
    vz = carregar(tmpv2)[:N]
    vz = np.pad(vz, ((0, N - len(vz)), (0, 0)))
    nt = np.stack([nat, nat], 1) * 0.8

    # trilha: sobe ate o fim, duck sob a voz, mais alta nas acoes e no final
    mu = carregar(MUSICA)
    off = int(2.0 * SR)
    mu = np.tile(mu, (int(np.ceil((N + off) / len(mu))) + 1, 1))[off:off + N]
    env = np.abs(voz)
    k = int(0.03 * SR)
    env = np.convolve(env, np.ones(k) / k, mode="same")
    ativo = (env > 0.012).astype(np.float32)
    # attack rapido, release lento
    g = np.zeros(N, np.float32); cur = 0.0
    at, rl = 1 - math.exp(-1 / (0.03 * SR)), 1 - math.exp(-1 / (0.35 * SR))
    step = 48
    for i in range(0, N, step):
        tgt = ativo[i:i + step].max()
        coef = at if tgt > cur else rl
        cur += (tgt - cur) * (1 - (1 - coef) ** step)
        g[i:i + step] = cur
    tt = np.arange(N) / SR
    base_vol = 0.20 + 0.10 * (tt / (N / SR))         # sobe ao longo do video
    vol = base_vol * (1 - 0.55 * g)
    fim = E["fim"]
    vol = np.where(tt >= fim - 0.15, 0.55, vol)          # cartela final: musica em cima
    vol *= np.clip((N / SR - tt) / 0.35, 0, 1)           # fade curtinho no ultimo frame
    vol *= np.clip(tt / 0.15, 0, 1)
    mu = mu * vol[:, None]

    # SFX com o feeling do André (fmg_sfx.py: raio-x de 649 projetos CapCut). Toda troca de cena e todo
    # texto/sticker leva SFX; jump cut/zoom quando tem espaço; nenhum buraco > 3,5 s se houver corte ali.
    plano = plano_sfx_elaborada(pecas, total, E)
    fx = np.zeros((N, 2), np.float32)
    for nome, t, v, dmax, _mot in plano:
        s = carregar(os.path.join(SFX, nome + ".mp3"))[:int(dmax * SR)] * v
        fd = min(len(s), int(0.08 * SR))
        if fd > 1:
            s[-fd:] *= np.linspace(1, 0, fd)[:, None]       # corta com fade curto (igual ao CapCut dele)
        o = max(0, int(t * SR)); m = min(len(s), N - o)
        if m > 0:
            fx[o:o + m] += s[:m]
    pre = vz + nt + mu + fx
    prep = os.path.join(AQUI, "mix_pre.wav"); salvar(prep, pre)
    m = F.medir_lufs(prep)
    ln = (f"loudnorm=I=-14.5:TP=-1.5:LRA=9:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    out = os.path.join(AQUI, "mix_final.wav")
    run(["ffmpeg", "-v", "error", "-y", "-i", prep, "-af", ln + ",aresample=48000", "-c:a", "pcm_s16le", out])
    return out, plano


# ------------------------------------------------------------------ main
def main():
    pecas, total = montar_plano()
    E = eventos(pecas, total)
    legs = blocos_legenda(pecas)
    json.dump(dict(pecas=pecas, eventos=E, legendas=legs, total=total), open(os.path.join(AQUI, "plano.json"), "w",
              encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(pecas)} pecas, {total / FPS:.2f}s + cartela {FIM_DUR}s")
    for L in legs:
        print(f"  {L['ini']:6.2f}-{L['fim']:6.2f} {L['txt']}")
    if "--so-plano" in sys.argv:
        return
    master = os.path.join(PROJ, NOME + "_MASTER.mp4")
    post = os.path.join(PROJ, NOME + "_POST.mp4")
    if "--so-audio" in sys.argv:      # refaz só trilha+SFX e remonta em cima do vídeo já renderizado
        audio, plano_sfx = mix(pecas, total, E)
        json.dump(plano_sfx, open(os.path.join(PROJ, NOME + "_sfx.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        for src, dst, ca in ((master, master, "320k"), (post, post, "192k")):
            tmp = dst[:-4] + "_tmp.mp4"
            run(["ffmpeg", "-v", "error", "-y", "-i", src, "-i", audio, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                 "-c:a", "aac", "-b:a", ca, "-shortest", "-movflags", "+faststart", tmp])
            os.replace(tmp, dst)
        print("OK audio", master, post)
        return
    base = render_base(pecas)
    print("base ok")
    audio, plano_sfx = mix(pecas, total, E)
    json.dump(plano_sfx, open(os.path.join(PROJ, NOME + "_sfx.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("audio ok")
    vid = os.path.join(AQUI, "video_comp.mp4")
    compor(base, pecas, total, E, legs, vid)
    print("comp ok")
    master = os.path.join(PROJ, NOME + "_MASTER.mp4")
    post = os.path.join(PROJ, NOME + "_POST.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", audio, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
         "-c:a", "aac", "-b:a", "320k", "-shortest", "-movflags", "+faststart", master])
    run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", audio, "-map", "0:v", "-map", "1:a", "-c:v", "libx264",
         "-preset", "slow", "-b:v", "8M", "-maxrate", "9M", "-bufsize", "16M", "-pix_fmt", "yuv420p",
         "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
         "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", post])
    print("OK", master, post)


if __name__ == "__main__":
    main()
