"""MODELO DE EDICAO BEM ELABORADA COM CAMADAS (motor do Atacado Litoral V2, 14/12/2026, generico).
Uso:  python modelo_edicao_camadas.py job.json [--so-plano] [--so-audio] [--transcrever]
job.json:
  nome, cliente, titulo "L1|L2", musica, musica_vol (0.20; cobertura 0.12), srcs {chave: caminho},
  corr {errado: certo}, destaques [..], fim_dur, cartela {linhas:[..], emoji},
  edl: [ {k:"fala", src, ini, fim, tag, cobrir:{src, ini, vel?}?, fora:[palavras]?},
         {k:"acao", src, ini, fim, vel, tag, vol} ]
  textos: [ {tipo:"chip", tag, nome, sub, dur?},
            {tipo:"impacto", tag, chave, txt, emoji?, y?, cor?, dur?, revelacao?, rot?} ]
Cliente: "acervo" (pasta em FMG Acervo Clientes; padrao = cliente sem acento, com hifen). Se a pasta tiver
  logo_overlay_1440x2560.png -> logo fixa no video todo; cta_final_motion_1080x1920.mp4 -> CTA animado no fim.
  Sem CTA -> cartela de texto (cartela.linhas) por fim_dur s. Pode forcar com "logo"/"cta_motion" (caminho ou "").
Camadas: item fala aceita "camadas": [{src, ini, vel?, ate?} | {rosto:true, ate?}] (takes da coluna Imagem do roteiro).
Gera em <pasta do job.json>/..: NOME_MASTER.mp4, NOME_POST.mp4, NOME_sfx.json, NOME_qc.json
"""
import json, os, subprocess, sys, math, wave, unicodedata, re
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from concurrent.futures import ThreadPoolExecutor

FMG = os.environ.get("FMG_MOTOR") or os.path.join(os.path.expanduser("~"), "FMG Comercial", "FMG Edicao Rapida")
sys.path.insert(0, FMG)
import fmg_edit as F

JOB = os.path.abspath(sys.argv[1])
CFG = json.load(open(JOB, encoding="utf-8-sig"))
AQUI = os.path.dirname(JOB)
PROJ = os.path.dirname(AQUI)
TRAB = os.path.join(AQUI, "_trabalho"); os.makedirs(TRAB, exist_ok=True)
PED = os.path.join(AQUI, "pedacos"); os.makedirs(PED, exist_ok=True)
SFX = os.path.join(FMG, "sfx")
FONT_B = os.path.join(FMG, "fonts", "Bangers-Regular.ttf")
FONT_I = os.path.join(FMG, "fonts", "Integral-CF-Heavy.otf")
FONT_E = "C:/Windows/Fonts/seguiemj.ttf"
FPS, BW, BH, OW, OH, SR = 30, 1440, 2560, 1080, 1920, 48000
NOME = CFG["nome"]
def _slug(t):
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


ACERVO = os.path.join(os.path.dirname(FMG), "FMG Acervo Clientes", CFG.get("acervo") or _slug(CFG.get("cliente", "")))


def _do_acervo(chave, arq):
    if chave in CFG:
        return CFG[chave] or None
    p = os.path.join(ACERVO, arq)
    return p if os.path.exists(p) else None


LOGO = _do_acervo("logo", "logo_overlay_1440x2560.png")         # logo fixa do cliente (identica aos aprovados)
CTA = _do_acervo("cta_motion", "cta_final_motion_1080x1920.mp4")  # CTA animado oficial do cliente
if CTA:
    CTA_N = int(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                                "stream=nb_read_frames", "-of", "csv=p=0", CTA], capture_output=True, text=True).stdout.strip())
    FIM_DUR = CTA_N / FPS
else:
    FIM_DUR = float(CFG.get("fim_dur", 3.0))   # cartela de texto sobre o ultimo quadro
print(f"acervo: {ACERVO} | logo: {bool(LOGO)} | cta animado: {bool(CTA)}")
CORR = CFG.get("corr", {})
AMARELO = (255, 229, 0)


def run(cmd):
    r = subprocess.run(F.ajustar_encoder(cmd), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise SystemExit("ERRO: " + " ".join(cmd[:6]) + "\n" + r.stderr[-1500:])
    return r


# ------------------------------------------------------------------ 0. brutos + transcricao
def carregar_clips():
    clips = {}
    for k, p in CFG["srcs"].items():
        j = F.ffprobe_json(p)
        v = next(s for s in j["streams"] if s["codec_type"] == "video")
        a = next((s for s in j["streams"] if s["codec_type"] == "audio"), None)
        c = dict(nome=os.path.basename(p), path=p, dur=float(j["format"]["duration"]),
                 trc=v.get("color_transfer", ""), tem_audio=a is not None)
        F.extrair_audio(c, TRAB)
        clips[k] = c
    precisa = CFG.get("transcrever") or sorted({it["src"] for it in CFG["edl"] if it["k"] == "fala"})
    F.transcrever([clips[k] for k in precisa], TRAB, CFG["cliente"], "large-v3-turbo")
    return clips


# ------------------------------------------------------------------ 1. plano
def montar_plano(clips):
    pecas, t = [], 0
    for it in CFG["edl"]:
        c = clips[it["src"]]
        if it["k"] == "fala":
            a, b = it["ini"], it["fim"]
            fora = {x.lower() for x in it.get("fora", [])}
            ws = [w for w in c["words"] if a <= w["s"] < b and w["w"].strip(" .,?!").lower() not in fora]
            cob = it.get("cobrir")
            for k, (s, e, wl) in enumerate(F.refinar_bordas(c, ws)):
                # corte nunca no meio da palavra: se o 'fim' do EDL cai dentro da ultima palavra, estica ate o fim dela
                lim_b = max(b, max(w["e"] for w in wl) + 0.04) if wl else b
                s, e = max(s, a), min(e, lim_b)
                n = max(1, round((e - s) * FPS))
                ow = [(CORR.get(w["w"].strip(), w["w"].strip()), t / FPS + (w["s"] - s), t / FPS + (w["e"] - s)) for w in wl]
                p = dict(src=it["src"], src_a=s, n=n, speed=1.0, tag=it["tag"], kind="fala", sub=k, words=ow,
                         vol=1.0, t0=t / FPS, vsrc=it["src"], vsrc_a=s, vspeed=1.0)
                if cob:   # take geral por cima da fala (audio segue da entrevista)
                    p["vsrc"] = cob["src"]; p["vspeed"] = cob.get("vel", 1.0)
                    p["vsrc_a"] = cob["ini"] + (t / FPS - (pecas_tag_t0(pecas, it["tag"]) or t / FPS)) * p["vspeed"]
                    p["coberto"] = True
                pecas.append(p)
                t += n
        else:
            a, b, sp = it["ini"], it["fim"], it.get("vel", 1.0)
            n = max(1, round((b - a) / sp * FPS))
            pecas.append(dict(src=it["src"], src_a=a, n=n, speed=sp, tag=it["tag"], kind="acao", sub=0, words=[],
                              vol=it.get("vol", 0.0), t0=t / FPS, vsrc=it["src"], vsrc_a=a, vspeed=sp))
            t += n
    return pecas, t


def montar_video(pecas):
    """CAMADAS: varios takes passando por cima da mesma fala (o audio segue continuo).
    EDL fala: "camadas": [{src, ini, vel?, ate?} | {rosto:true, ate?}]; 'ate' = tempo NA FONTE DO AUDIO
    onde a camada termina (ancora em palavra); a ultima vai ate o fim do trecho."""
    vp = []
    for it in CFG["edl"]:
        ps = [p for p in pecas if p["tag"] == it["tag"]]
        if not ps:
            continue
        fr = [(round(p["t0"] * FPS), p) for p in ps]
        F0, F1 = fr[0][0], fr[-1][0] + fr[-1][1]["n"]
        cams = it.get("camadas")
        if not cams:
            vp += [dict(p) for p in ps]
            continue

        def frame_de(x):   # tempo da fonte do audio -> frame da timeline
            for f, p in fr:
                if x < p["src_a"]:
                    return f
                if x < p["src_a"] + p["n"] / FPS:
                    return f + round((x - p["src_a"]) * FPS)
            return F1
        cur = F0
        for j, c in enumerate(cams):
            fim = F1 if (j == len(cams) - 1 or "ate" not in c) else min(F1, frame_de(c["ate"]))
            if fim - cur < 6:
                continue
            if c.get("rosto"):
                for f, p in fr:
                    a, b = max(cur, f), min(fim, f + p["n"])
                    if b - a >= 1:
                        vp.append(dict(p, t0=a / FPS, n=b - a, vsrc=p["src"], vsrc_a=p["src_a"] + (a - f) / FPS,
                                       vspeed=1.0, coberto=False))
            else:
                vp.append(dict(ps[0], t0=cur / FPS, n=fim - cur, vsrc=c["src"], vsrc_a=c["ini"],
                               vspeed=c.get("vel", 1.0), coberto=True, words=[]))
            cur = fim
    return vp


def pecas_tag_t0(pecas, tag):
    for p in pecas:
        if p["tag"] == tag:
            return p["t0"]
    return None


# ------------------------------------------------------------------ 2. video base
def render_peca(args):
    i, p, clips = args
    c = clips[p["vsrc"]]
    out = os.path.join(PED, f"p{i:03d}_{p['vsrc']}_{p['vsrc_a']:.3f}_{p['vspeed']}_{p['n']}.mp4")
    if os.path.exists(out):
        return out
    cor = F.filtro_cor(c)   # HLG/PQ -> tone mapping npl=600; SDR -> so escala
    vf = f"setpts=(PTS-STARTPTS)/{p['vspeed']}," + cor
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{p['vsrc_a']:.4f}", "-i", c["path"], "-an", "-vf", vf,
         "-frames:v", str(p["n"]), "-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "14", "-b:v", "0",
         "-g", "30", "-pix_fmt", "yuv420p", "-video_track_timescale", "30000", out + ".tmp.mp4"])
    os.replace(out + ".tmp.mp4", out)
    return out


def render_base(pecas, clips):
    with ThreadPoolExecutor(3) as ex:
        outs = list(ex.map(render_peca, [(i, p, clips) for i, p in enumerate(pecas)]))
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


def texto_rgba(partes, stroke=8, fill=(255, 255, 255), pad=24, bg=None, bg_pad=(34, 18), raio=28, rot=0):
    pecas = []
    for kind, txt, sz in partes:
        if kind == "E":
            f = fonte(FONT_E, 109)
            im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((8, 8), txt, font=f, embedded_color=True)
            im = im.crop(im.getbbox())
            k = sz / im.height
            pecas.append(im.resize((max(1, int(im.width * k)), sz), Image.LANCZOS))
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


def limitar_largura(img, maxw):
    if img.shape[1] <= maxw:
        return img
    k = maxw / img.shape[1]
    return cv2.resize(img, (int(img.shape[1] * k), int(img.shape[0] * k)), interpolation=cv2.INTER_AREA)


def empilha(linhas, gap=0):
    w = max(l.shape[1] for l in linhas); h = sum(l.shape[0] for l in linhas) + gap * (len(linhas) - 1)
    out = np.zeros((h, w, 4), np.uint8); y = 0
    for l in linhas:
        x = (w - l.shape[1]) // 2
        reg = out[y:y + l.shape[0], x:x + l.shape[1]]
        a = l[..., 3:4] / 255.0
        reg[:] = (reg * (1 - a) + l * a).astype(np.uint8)
        y += l.shape[0] + gap
    return out


def chip_nome(nome, sub):
    """lower-third amarelo, italico (cobertura-de-evento.md regra 7/12)"""
    l1 = texto_rgba([(FONT_I, nome, 50)], stroke=0, fill=(20, 20, 20), bg=AMARELO + (255,), bg_pad=(30, 14), raio=14, pad=0)
    l2 = texto_rgba([(FONT_I, sub, 30)], stroke=0, fill=(255, 255, 255), bg=(28, 83, 182, 255), bg_pad=(22, 10), raio=12, pad=0)
    w = max(l1.shape[1], l2.shape[1]) + 30
    h = l1.shape[0] + l2.shape[0] - 6
    out = np.zeros((h, w, 4), np.uint8)
    out[:l1.shape[0], :l1.shape[1]] = l1
    y = l1.shape[0] - 6
    reg = out[y:y + l2.shape[0], 24:24 + l2.shape[1]]
    a = l2[..., 3:4] / 255.0
    reg[:] = (reg * (1 - a) + l2 * a).astype(np.uint8)
    # italico: cisalhamento
    M = np.float32([[1, -0.18, 0.18 * h], [0, 1, 0]])
    out = cv2.warpAffine(out, M, (w + int(0.18 * h) + 4, h))
    return out


def card_notif(remetente, msg, emoji):
    """notificacao de celular (ficticia, do roteiro): card branco arredondado, icone + remetente + mensagem (ate 2 linhas)"""
    W = int(OW * 0.80)
    fr_ = fonte(FONT_I, 28); fm = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 40)
    dd = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    linhas, cur = [], ""
    for pal in msg.split():
        tst = (cur + " " + pal).strip()
        if dd.textlength(tst, font=fm) > W - 190 and cur:
            linhas.append(cur); cur = pal
        else:
            cur = tst
    linhas.append(cur)
    H = 96 + 50 * len(linhas)
    im = Image.new("RGBA", (W + 16, H + 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((8, 12, W + 8, H + 10), 38, fill=(0, 0, 0, 90))
    d.rounded_rectangle((2, 2, W + 2, H), 38, fill=(250, 250, 250, 248))
    cy = H // 2
    d.rounded_rectangle((28, cy - 52, 132, cy + 52), 26, fill=(37, 190, 90, 255))
    e = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(e).text((8, 8), emoji, font=fonte(FONT_E, 109), embedded_color=True)
    e = e.crop(e.getbbox()); e = e.resize((64, int(64 * e.height / e.width)), Image.LANCZOS)
    im.alpha_composite(e, (80 - e.width // 2, cy - e.height // 2))
    d.text((156, 26), remetente.upper(), font=fr_, fill=(110, 110, 110))
    d.text((W - 100, 28), "agora", font=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 28), fill=(140, 140, 140))
    for i, l in enumerate(linhas):
        d.text((156, 70 + 50 * i), l, font=fm, fill=(20, 20, 20))
    return np.array(im)


def blend(frame, rgba, cx, cy, escala=1.0, alpha=1.0, ancora="c"):
    if alpha <= 0.01 or escala <= 0.02:
        return
    im = rgba
    if abs(escala - 1) > 0.005:
        im = cv2.resize(rgba, (max(1, int(rgba.shape[1] * escala)), max(1, int(rgba.shape[0] * escala))),
                        interpolation=cv2.INTER_LINEAR if escala > 1 else cv2.INTER_AREA)
    h, w = im.shape[:2]
    x0 = int(cx - w / 2) if ancora == "c" else int(cx)
    y0 = int(cy - h / 2)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(OW, x0 + w), min(OH, y0 + h)
    if xa >= xb or ya >= yb:
        return
    sub = im[ya - y0:yb - y0, xa - x0:xb - x0].astype(np.float32)
    a = sub[..., 3:4] / 255.0 * alpha
    reg = frame[ya:yb, xa:xb].astype(np.float32)
    frame[ya:yb, xa:xb] = (reg * (1 - a) + sub[..., :3] * a).astype(np.uint8)


def pop(t, t0, dur=0.22, over=1.18):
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
    ws = [[txt, s, e, p["tag"]] for p in pecas for txt, s, e in p["words"]]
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
        fim = b[-1][2] + 0.25
        if i + 1 < len(blocos):
            fim = min(fim, blocos[i + 1][0][1])
        txt = " ".join(x[0] for x in b).rstrip(".,").upper()
        out.append(dict(ini=b[0][1], fim=fim, txt=txt, tag=b[0][3]))
    return out


# ------------------------------------------------------------------ 5. eventos (textos ancorados em palavras)
def achar_palavra(pecas, tag, chave):
    for p in pecas:
        if p["tag"] == tag:
            for txt, s, e in p["words"]:
                if chave.lower() in txt.lower():
                    return s
    raise SystemExit(f"palavra '{chave}' nao achada no trecho '{tag}'")


def eventos_texto(pecas, total):
    evs = []
    for x in CFG.get("textos", []):
        if x["tipo"] == "chip":
            t0 = pecas_tag_t0(pecas, x["tag"]) + x.get("atraso", 0.15)
            evs.append(dict(x, t0=t0, t1=t0 + x.get("dur", 2.6),
                            img=chip_nome(x["nome"], x["sub"])))
        elif x["tipo"] == "notif":
            evs.append(dict(x, t0=x["t"], t1=x["t_sai"], img=card_notif(x["de"], x["msg"], x.get("emoji", "💬"))))
        else:
            t0 = achar_palavra(pecas, x["tag"], x["chave"]) - 0.05
            partes = [(FONT_I if x.get("fonte") != "B" else FONT_B, x["txt"], x.get("tam", 96))]
            if x.get("emoji"):
                partes.append(("E", x["emoji"], int(x.get("tam", 96) * 1.05)))
            cor = AMARELO if x.get("cor", "amarelo") == "amarelo" else (255, 255, 255)
            if x.get("caixa"):
                img = texto_rgba(partes, stroke=0, fill=(20, 20, 20) if cor == AMARELO else (255, 255, 255),
                                 bg=(cor + (255,)) if cor == AMARELO else (28, 83, 182, 255), raio=24, rot=x.get("rot", -4))
            else:
                img = texto_rgba(partes, stroke=10, fill=cor, rot=x.get("rot", -4))
            img = limitar_largura(img, int(OW * 0.80))
            evs.append(dict(x, t0=t0, t1=min(t0 + x.get("dur", 1.5), total / FPS), img=img))
    return evs


# ------------------------------------------------------------------ 6. compositor
def zoom_em(t, pecas, total, evs):
    p = None
    for q in pecas:
        if q["t0"] <= t:
            p = q
        else:
            break
    if p is None or t >= total / FPS:
        return 1.0, (0.5, 0.42)
    u = (t - p["t0"]) / (p["n"] / FPS)
    if p["kind"] == "acao" or p.get("coberto"):
        if p["tag"] == "teaser":
            return 1.22 - 0.16 * ease(u), (0.5, 0.5)
        return 1.03 + 0.08 * u, (0.5, 0.5)
    idx = sum(1 for q in pecas if q["kind"] == "fala" and not q.get("coberto") and q["t0"] < p["t0"] and q["tag"] == p["tag"])
    z = 1.0 if idx % 2 == 0 else 1.12
    for e in evs:
        if e.get("punch") and e["t0"] <= t < e["t0"] + 1.4 and p["t0"] <= e["t0"]:
            z += 0.12 * ease((t - e["t0"] + 0.05) / 0.14)
    return z, (0.5, 0.40)


def compor(base, pecas, total, evs, legs, saida):
    n_fim = int(FIM_DUR * FPS)
    N = total + n_fim
    import fmg_titulo
    p_tit = os.path.join(TRAB, "titulo_barra.png")
    if LOGO:   # barra desce pra baixo da logo
        fmg_titulo.barra_png(CFG["titulo"], p_tit, OW, OH, y_frac=(F.LOGO_FIXA_BASE_Y + 56) / 2560)
        logo = np.asarray(Image.open(LOGO).convert("RGBA").resize((OW, OH), Image.LANCZOS))
        ys_l, xs_l = np.where(logo[:, :, 3] > 0)
        logo_c = np.ascontiguousarray(logo[ys_l.min():ys_l.max() + 1, xs_l.min():xs_l.max() + 1])
        logo_cx, logo_cy = (xs_l.min() + xs_l.max() + 1) / 2, (ys_l.min() + ys_l.max() + 1) / 2
    else:
        fmg_titulo.barra_png(CFG["titulo"], p_tit, OW, OH)
        logo_c = None
    cta_dec = None
    tit_full = np.asarray(Image.open(p_tit).convert("RGBA"))
    ys_t, xs_t = np.where(tit_full[:, :, 3] > 0)
    titulo = np.ascontiguousarray(tit_full[ys_t.min():ys_t.max() + 1, xs_t.min():xs_t.max() + 1])
    tit_cx, tit_cy = (xs_t.min() + xs_t.max() + 1) / 2, (ys_t.min() + ys_t.max() + 1) / 2
    cart = CFG.get("cartela", {})
    linhas = [texto_rgba([(FONT_I, l, cart.get("tam", 88))], stroke=10, fill=AMARELO if i == 0 else (255, 255, 255))
              for i, l in enumerate(cart.get("linhas", []))]
    if cart.get("emoji"):
        linhas.append(texto_rgba([("E", cart["emoji"], 130)], stroke=0))
    cartela = limitar_largura(empilha(linhas, gap=-30), int(OW * 0.80)) if linhas else None
    leg_cache = {}

    def leg_img(txt):
        if txt not in leg_cache:
            leg_cache[txt] = limitar_largura(texto_rgba([(FONT_B, txt, 112)], stroke=7, fill=AMARELO), int(OW * 0.80))
        return leg_cache[txt]

    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", base, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                           stdout=subprocess.PIPE, bufsize=BW * BH * 3 * 2)
    enc = subprocess.Popen(F.ajustar_encoder(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OW}x{OH}",
                            "-r", str(FPS), "-i", "-", "-c:v", "h264_nvenc", "-preset", "p6", "-rc", "vbr", "-cq", "15",
                            "-b:v", "0", "-maxrate", "40M", "-bufsize", "80M", "-pix_fmt", "yuv420p", "-g", "60",
                            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", saida]),
                           stdin=subprocess.PIPE)
    rng = np.random.default_rng(3)
    fim = total / FPS
    revs = [e["t0"] for e in evs if e.get("revelacao")]
    last = None
    for fi in range(N):
        t = fi / FPS
        if fi >= total and CTA:   # CTA animado oficial: corte seco com flash, sem logo fixa nem legenda por cima
            if cta_dec is None:
                cta_dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", CTA, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                                           stdout=subprocess.PIPE, bufsize=OW * OH * 3 * 2)
            raw = cta_dec.stdout.read(OW * OH * 3)
            if len(raw) == OW * OH * 3:
                cta_last = raw
            fr = np.frombuffer(cta_last, np.uint8).reshape(OH, OW, 3).copy()
            if t < fim + 0.12:
                a = 0.85 * (1 - (t - fim) / 0.12)
                fr[:] = (fr * (1 - a) + 255 * a).astype(np.uint8)
            enc.stdin.write(fr.tobytes())
            continue
        if fi < total:
            raw = dec.stdout.read(BW * BH * 3)
            if len(raw) < BW * BH * 3:
                raw = last
            last = raw
        else:
            raw = last
        src = np.frombuffer(raw, np.uint8).reshape(BH, BW, 3)
        z, (fx, fy) = zoom_em(t, pecas, total, evs)
        sx = sy = 0
        for tr in revs:
            if tr <= t < tr + 0.35:
                k = 1 - (t - tr) / 0.35
                sx, sy = rng.normal(0, 16 * k), rng.normal(0, 16 * k); z = max(z, 1.06)
        cw, ch = BW / z, BH / z
        x0 = min(max(fx * BW - cw / 2 + sx, 0), BW - cw)
        y0 = min(max(fy * BH - ch / 2 + sy, 0), BH - ch)
        M = np.array([[OW / cw, 0, -x0 * OW / cw], [0, OH / ch, -y0 * OH / ch]], np.float32)
        fr = cv2.warpAffine(src, M, (OW, OH), flags=cv2.INTER_AREA if z < 1.33 else cv2.INTER_LINEAR,
                            borderMode=cv2.BORDER_REFLECT)
        if t >= fim:
            u = ease((t - fim) / 0.25)
            bl = cv2.GaussianBlur(fr, (0, 0), 18)
            fr = (fr * (1 - u) + (bl * 0.45) * u).astype(np.uint8)
        fr = np.ascontiguousarray(fr)
        for tf, d in [(0.0, 0.16)] + [(r, 0.14) for r in revs] + [(fim, 0.12)]:
            if tf <= t < tf + d:
                a = 0.8 * (1 - (t - tf) / d)
                fr[:] = (fr * (1 - a) + 255 * a).astype(np.uint8)
        # titulo SO NA RETENCAO (0 a ~5 s), posicao exata do fmg_titulo (10% de margem)
        if t < F.TITULO_SEG:
            blend(fr, titulo, tit_cx, tit_cy, escala=pop(t, 0.02, 0.28, 1.0), alpha=min(1.0, (F.TITULO_SEG - t) / 0.25))
        tem_impacto = False
        for e in evs:
            if e["t0"] <= t < e["t1"] and t < fim:
                sai = 1 - ease((t - (e["t1"] - 0.15)) / 0.15)
                if e["tipo"] == "chip":
                    xx = 110 - (1 - ease((t - e["t0"]) / 0.22)) * 500
                    blend(fr, e["img"], xx, e.get("y", 1210), alpha=sai, ancora="l")
                elif e["tipo"] == "notif":
                    ent = ease((t - e["t0"]) / 0.22)
                    sai2 = ease((t - (e["t1"] - 0.22)) / 0.22)
                    yy = e["y"] - 160 * (1 - ent) - 120 * sai2
                    blend(fr, e["img"], OW / 2, yy, escala=0.92 + 0.08 * ent, alpha=min(ent * 1.4, 1.0) * (1 - sai2))
                else:
                    tem_impacto = True
                    blend(fr, e["img"], OW / 2 + e.get("dx", 0), e.get("y", 1000), escala=pop(t, e["t0"], 0.24, 1.25) * sai)
        if t >= fim and cartela is not None:   # sem CTA animado: cartela de texto
            blend(fr, cartela, OW / 2, int(OH * 0.45), escala=pop(t, fim, 0.25, 1.15))
        if t < fim:
            for L in legs:
                if L["ini"] <= t < L["fim"]:
                    if not (tem_impacto and CFG.get("esconde_legenda_no_impacto")):
                        blend(fr, leg_img(L["txt"]), OW / 2, int(OH * F.LEGENDA_CENTRO), escala=pop(t, L["ini"], 0.12, 1.12))
                    break
        if logo_c is not None:
            blend(fr, logo_c, logo_cx, logo_cy)   # logo fixa do cliente, identica aos aprovados, video todo
        enc.stdin.write(fr.tobytes())
        if fi % 300 == 0:
            print(f"  frame {fi}/{N}", flush=True)
    enc.stdin.close(); enc.wait(); dec.stdout.close(); dec.wait()
    if cta_dec:
        cta_dec.stdout.close(); cta_dec.wait()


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


def plano_sfx(vpecas, pecas, total, evs):
    import fmg_sfx
    Ev = fmg_sfx.Ev
    ev = [Ev(0.0, "gancho"), Ev(0.0, "titulo")]
    ant = None
    for p in vpecas:
        if ant is not None and p["t0"] > 0.3:
            vis_ant = "geral" if (ant["kind"] == "acao" or ant.get("coberto")) else "rosto"
            vis = "geral" if (p["kind"] == "acao" or p.get("coberto")) else "rosto"
            if vis != vis_ant:
                ev.append(Ev(p["t0"], "broll_entra" if vis == "geral" else "broll_sai"))
            elif p["tag"] != ant["tag"]:
                ev.append(Ev(p["t0"], "transicao"))
            else:
                ev.append(Ev(p["t0"], "corte"))
        ant = p
    for e in evs:
        if e["tipo"] == "notif":
            continue
        if e.get("revelacao"):
            ev.append(Ev(e["t0"], "revelacao"))
        else:
            ev.append(Ev(e["t0"], "texto"))
    ev.append(Ev(total / FPS, "cta"))
    palavras = [(w[0], w[1], w[2]) for p in pecas for w in p["words"]]
    plano = fmg_sfx.planejar(ev, total / FPS + FIM_DUR, palavras=palavras, destaques=CFG.get("destaques", []))
    for e in evs:   # plim de mensagem chegando no celular
        if e["tipo"] == "notif":
            plano.append(["capcut/notificacao_de_curtida_seguimento_ding", e["t0"], 0.50, 1.0, "notificacao"])
    fim = total / FPS   # CTA animado: whoosh nos momentos do motion (padrao = CTA do Atacado)
    if CTA:
        for t_, som, vol in CFG.get("cta_sfx", [[1.70, "capcut/short_whoosh_2", 0.9], [4.05, "whoosh", 0.8]]):
            plano.append([som, fim + t_, 0.40, vol, "cta"])
    plano.sort(key=lambda p: p[1])
    return plano


def mix(pecas, vpecas, total, evs, clips):
    N = int(round((total / FPS + FIM_DUR) * SR))
    xs = {k: F.ler_wav(c["w48"])[0] for k, c in clips.items()}
    voz = np.zeros(N, np.float32); nat = np.zeros(N, np.float32)
    fd = int(0.006 * SR)
    for p in pecas:
        x = xs[p["src"]]
        o = int(round(p["t0"] * SR)); n = int(round(p["n"] / FPS * SR))
        a = int(round(p["src_a"] * SR))
        if p["kind"] == "fala":
            seg = x[a:a + n].copy()
        else:
            if p["vol"] <= 0:
                continue
            m = int(n * p["speed"])
            raw = x[a:a + m]
            if len(raw) < 2:
                continue
            seg = np.interp(np.linspace(0, len(raw) - 1, n), np.arange(len(raw)), raw).astype(np.float32) * p["vol"]
        seg = seg[:n]
        if len(seg) > 2 * fd:
            seg[:fd] *= np.linspace(0, 1, fd); seg[-fd:] *= np.linspace(1, 0, fd)
        (voz if p["kind"] == "fala" else nat)[o:o + len(seg)] += seg
    tmpv = os.path.join(AQUI, "voz.wav"); salvar(tmpv, np.stack([voz, voz], 1))
    tmpv2 = os.path.join(AQUI, "voz_f.wav")
    run(["ffmpeg", "-v", "error", "-y", "-i", tmpv, "-af",
         "highpass=f=80,lowpass=f=14000,afftdn=nf=-25,acompressor=threshold=0.08:ratio=3:attack=8:release=120:makeup=1.6,alimiter=limit=0.95",
         tmpv2])
    vz = carregar(tmpv2)[:N]
    vz = np.pad(vz, ((0, N - len(vz)), (0, 0)))
    nt = np.stack([nat, nat], 1) * 0.8
    mu = carregar(CFG["musica"])
    off = int(CFG.get("musica_ini", 2.0) * SR)
    mu = np.tile(mu, (int(np.ceil((N + off) / len(mu))) + 1, 1))[off:off + N]
    env = np.convolve(np.abs(voz), np.ones(int(0.03 * SR)) / int(0.03 * SR), mode="same")
    ativo = (env > 0.012).astype(np.float32)
    g = np.zeros(N, np.float32); cur = 0.0
    at, rl = 1 - math.exp(-1 / (0.03 * SR)), 1 - math.exp(-1 / (0.35 * SR))
    for i in range(0, N, 48):
        tgt = ativo[i:i + 48].max()
        coef = at if tgt > cur else rl
        cur += (tgt - cur) * (1 - (1 - coef) ** 48)
        g[i:i + 48] = cur
    tt = np.arange(N) / SR
    mv = CFG.get("musica_vol", 0.20)
    vol = (mv + 0.5 * mv * (tt / (N / SR))) * (1 - CFG.get("duck", 0.55) * g)
    vol = np.where(tt >= total / FPS - 0.15, CFG.get("musica_cta", 0.55), vol)
    vol *= np.clip((N / SR - tt) / 0.35, 0, 1) * np.clip(tt / 0.15, 0, 1)
    mu = mu * vol[:, None]
    plano = plano_sfx(vpecas, pecas, total, evs)
    fx = np.zeros((N, 2), np.float32)
    for nome, t, v, dmax, _mot in plano:
        s = carregar(os.path.join(SFX, nome + ".mp3"))[:int(dmax * SR)] * v
        f2 = min(len(s), int(0.08 * SR))
        if f2 > 1:
            s[-f2:] *= np.linspace(1, 0, f2)[:, None]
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
    clips = carregar_clips()
    if "--transcrever" in sys.argv:
        for k, c in clips.items():
            jp = os.path.join(TRAB, "transc", c["nome"] + ".json")
            if os.path.exists(jp):
                ws = json.load(open(jp, encoding="utf-8"))
                print(f"=== {k} {c['nome']} ({c['dur']:.1f}s)")
                linha, t0 = [], None
                for w in ws:
                    if t0 is None:
                        t0 = w["s"]
                    linha.append(w["w"].strip())
                    if w["w"].strip()[-1:] in ".?!" or len(linha) > 14:
                        print(f"  {t0:7.2f}-{w['e']:7.2f} {' '.join(linha)}"); linha, t0 = [], None
                if linha:
                    print(f"  {t0:7.2f}-{ws[-1]['e']:7.2f} {' '.join(linha)}")
        return
    for k, c in clips.items():
        jp = os.path.join(TRAB, "transc", c["nome"] + ".json")
        c["words"] = json.load(open(jp, encoding="utf-8")) if os.path.exists(jp) else []
    pecas, total = montar_plano(clips)
    vpecas = montar_video(pecas)
    assert sum(p["n"] for p in vpecas) == total, "video e audio fora de sincronia"
    evs = eventos_texto(pecas, total)
    legs = blocos_legenda(pecas)
    for p in vpecas:
        print(f"  V {p['t0']:6.2f} +{p['n'] / FPS:4.2f}s [{p['tag']}] {p['vsrc']} @{p['vsrc_a']:.2f}{' (cobre)' if p.get('coberto') else ''}")
    json.dump(dict(pecas=pecas, vpecas=vpecas, legendas=legs, total=total,
                   textos=[{k: v for k, v in e.items() if k != "img"} for e in evs]),
              open(os.path.join(AQUI, "plano.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(pecas)} pecas, {total / FPS:.2f}s + cartela {FIM_DUR}s")
    for L in legs:
        print(f"  {L['ini']:6.2f}-{L['fim']:6.2f} [{L['tag']}] {L['txt']}")
    for e in evs:
        print(f"  TEXTO {e['t0']:6.2f}-{e['t1']:6.2f} {e['tipo']} {e.get('txt', e.get('nome'))}")
    if "--so-plano" in sys.argv:
        return
    master = os.path.join(PROJ, NOME + "_MASTER.mp4")
    post = os.path.join(PROJ, NOME + "_POST.mp4")
    audio, plano_s = mix(pecas, vpecas, total, evs, clips)
    json.dump(plano_s, open(os.path.join(PROJ, NOME + "_sfx.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("audio ok", len(plano_s), "sfx")
    if "--so-audio" not in sys.argv or not os.path.exists(os.path.join(AQUI, "video_comp.mp4")):
        base = render_base(vpecas, clips)
        print("base ok")
        compor(base, vpecas, total, evs, legs, os.path.join(AQUI, "video_comp.mp4"))
        print("comp ok")
    vid = os.path.join(AQUI, "video_comp.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", audio, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
         "-c:a", "aac", "-b:a", "320k", "-shortest", "-movflags", "+faststart", master])
    run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", audio, "-map", "0:v", "-map", "1:a", "-c:v", "libx264",
         "-preset", "slow", "-b:v", "8M", "-maxrate", "9M", "-bufsize", "16M", "-pix_fmt", "yuv420p",
         "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
         "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", post])
    print("OK", master, post)


if __name__ == "__main__":
    main()
