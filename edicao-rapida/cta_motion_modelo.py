# CTA animado da Trimania (1080x1920, 7 s, 30 fps, sem som). Uso: python cta_motion_trimania.py LOGO_HD.png SAIDA.mp4
import sys, math, random, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter

LOGO, OUT = sys.argv[1], sys.argv[2]
W, H, FPS, DUR = 1080, 1920, 30, 7.0
M = 108  # margem 10%
GOTHAM = "C:/Users/Floripa Mil Grau/AppData/Local/Microsoft/Windows/Fonts/GOTHAM-BLACK.TTF"
VERM, VERM2, AMAR = (220, 20, 36), (120, 0, 14), (245, 208, 16)
CONF = [(245, 208, 16), (0, 166, 81), (122, 108, 180), (255, 255, 255)]

def font(s): return ImageFont.truetype(GOTHAM, s)
def clamp(x): return max(0.0, min(1.0, x))
def spring(t):  # 0..1 com sobra
    if t <= 0: return 0.0
    return 1 - math.exp(-7 * t) * math.cos(11 * t)
def ease_out(t): t = clamp(t); return 1 - (1 - t) ** 3

# fundo: gradiente radial
bg = Image.new("RGB", (W, H), VERM2)
g = Image.radial_gradient("L").resize((2400, 2400))
cor = Image.new("RGB", (2400, 2400), VERM2); claro = Image.new("RGB", (2400, 2400), VERM)
grad = Image.composite(cor, claro, g).crop((660, 300, 660 + W, 300 + H))
# raios
raios = Image.new("RGBA", (2600, 2600), (0, 0, 0, 0)); rd = ImageDraw.Draw(raios)
for i in range(18):
    a0 = i * 20; rd.pieslice([0, 0, 2599, 2599], a0, a0 + 9, fill=(255, 210, 40, 38))

# card com logo
logo = Image.open(LOGO).convert("RGBA"); lw = 780; logo = logo.resize((lw, round(logo.height * lw / logo.width)), Image.LANCZOS)
cw, ch = W - 2 * M, logo.height + 70
card = Image.new("RGBA", (cw + 60, ch + 60), (0, 0, 0, 0))
sh = Image.new("RGBA", card.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([30, 42, 30 + cw, 42 + ch], 48, fill=(0, 0, 0, 110))
card.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)))
ImageDraw.Draw(card).rounded_rectangle([30, 30, 30 + cw, 30 + ch], 48, fill="white")
card.alpha_composite(logo, (30 + (cw - lw) // 2, 30 + 35))
CARD_CY = 690

# faixa amarela
def faixa_img():
    t = "DIXPARA PRA TRIMANIA"; s = 120
    while font(s).getlength(t) > cw - 70: s -= 2
    f = font(s); im = Image.new("RGBA", (cw, 170), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, cw - 1, 169], 26, fill=AMAR)
    bb = d.textbbox((0, 0), t, font=f); d.text(((cw - bb[2] - bb[0]) / 2, (170 - (bb[3] + bb[1])) / 2), t, font=f, fill=(20, 20, 20))
    return im
faixa = faixa_img(); FAIXA_Y = 1000

def chip(t, s=66):
    f = font(s); tw = f.getlength(t); im = Image.new("RGBA", (int(tw) + 90, 120), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, im.width - 1, 119], 60, fill="white")
    bb = d.textbbox((0, 0), t, font=f); d.text((45, (120 - (bb[3] + bb[1])) / 2), t, font=f, fill=VERM); return im
c_app, c_site, c_ama = chip("APP"), chip("SITE"), chip("AMARELINHO DA SORTE", 58)
gap = 30; row1 = c_app.width + gap + c_site.width
CHIPS = [(c_app, (W - row1) // 2, 1225, 1.45), (c_site, (W - row1) // 2 + c_app.width + gap, 1225, 1.6), (c_ama, (W - c_ama.width) // 2, 1370, 1.75)]

HANDLE = "@trimaniasul"; fh = font(92)
SLOGAN = "SUA SORTE AJUDA QUEM PRECISA"; fs = font(44)

random.seed(7)
conf = [dict(x=random.uniform(0, W), y=random.uniform(-H, 0), v=random.uniform(4, 9), w=random.uniform(12, 22), h=random.uniform(24, 40),
             r=random.uniform(0, 360), vr=random.uniform(-8, 8), c=random.choice(CONF), sw=random.uniform(0, 6.28)) for _ in range(70)]

def paste_scaled(dst, im, cx, cy, s, alpha=1.0):
    if s <= 0.01: return
    w, h = max(1, int(im.width * s)), max(1, int(im.height * s)); r = im.resize((w, h), Image.BILINEAR)
    if alpha < 1: r.putalpha(r.getchannel("A").point(lambda a: int(a * alpha)))
    dst.alpha_composite(r, (int(cx - w / 2), int(cy - h / 2)))

ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                       "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
N = int(DUR * FPS)
for n in range(N):
    t = n / FPS
    fr = grad.copy().convert("RGBA")
    rr = raios.rotate(t * 12, resample=Image.BILINEAR); fr.alpha_composite(rr.crop((1300 - W // 2, 1300 - CARD_CY, 1300 + W // 2, 1300 - CARD_CY + H)))
    # confete
    cd = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for p in conf:
        y = p["y"] + p["v"] * n * 1.6
        if y < -60 or y > H + 60: continue
        x = p["x"] + math.sin(p["sw"] + n * 0.08) * 25
        pc = Image.new("RGBA", (int(p["w"]), int(p["h"])), p["c"] + (230,)).rotate(p["r"] + p["vr"] * n, expand=True)
        cd.alpha_composite(pc, (int(x), int(y)))
    fr.alpha_composite(cd)
    # card da logo: pula e depois flutua
    s = spring((t - 0.1) / 0.9) * (1 + 0.015 * math.sin(max(0, t - 1.2) * 3.2))
    paste_scaled(fr, card, W / 2, CARD_CY, s)
    # faixa entra da esquerda
    k = ease_out((t - 0.75) / 0.45)
    if k > 0:
        x = int(-W + (M + W) * k) if k < 1 else M
        fr.alpha_composite(faixa, (x, FAIXA_Y))
    # chips
    for im, x, y, t0 in CHIPS:
        sc = spring((t - t0) / 0.6)
        paste_scaled(fr, im, x + im.width / 2, y + im.height / 2, sc)
    # @ digitando
    d = ImageDraw.Draw(fr)
    nch = int(clamp((t - 2.3) / 0.9) * len(HANDLE))
    if t >= 2.3:
        txt = HANDLE[:nch]; full = fh.getlength(HANDLE); x0 = (W - full) / 2
        d.text((x0, 1535), txt, font=fh, fill="white")
        if (n // 8) % 2 == 0 or nch < len(HANDLE):
            cx = x0 + fh.getlength(txt) + 8; d.rectangle([cx, 1548, cx + 8, 1640], fill=AMAR)
    # slogan sobe
    a = ease_out((t - 3.3) / 0.6)
    if a > 0:
        lay = Image.new("RGBA", (W, 120), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        ld.text(((W - fs.getlength(SLOGAN)) / 2, 20), SLOGAN, font=fs, fill=AMAR + (int(255 * a),))
        fr.alpha_composite(lay, (0, int(1680 + 30 * (1 - a))))
    ff.stdin.write(fr.convert("RGB").tobytes())
ff.stdin.close(); ff.wait(); print("ok", OUT)
