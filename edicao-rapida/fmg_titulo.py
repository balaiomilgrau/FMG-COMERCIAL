# -*- coding: utf-8 -*-
"""Barra azul FMG com título (padrão aprovado pelo André, 11/12/2026).
Texto 100% branco, Integral CF Heavy, sem sombra, sem @floripamilgrau, no topo (8,5%).
Largura automática: 10% de margem de cada lado (área segura do Instagram), centralizada.

3 estilos (--estilo): azul (barra azul, padrão) | vermelha (faixa vermelha: caixa vermelha justa,
Gotham Black ITÁLICA branca, sem contorno, padrão do André 14/12/2026) | amarela (Bangers amarelo, contorno preto).

Uso:  python fmg_titulo.py "CRIAMOS UM NOVO|DRINK MANEZINHO" saida.png [--estilo vermelha] [--largura 1080 --altura 1920]
      python fmg_titulo.py --conferir quadro.png [azul|vermelha|amarela]
"|" separa as linhas (2 linhas curtas; máximo 3 se o texto pedido for longo). Sai um PNG transparente do tamanho do vídeo.
"""
import argparse, os
from PIL import Image, ImageDraw, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(AQUI, "assets", "barra_azul_src.png")
FONTE = os.path.join(AQUI, "fonts", "GothamBlack.otf")  # time FMG prefere Gotham (André, 14/12/2026); antes Integral CF Heavy


MARGEM_SEGURA = 0.10  # IG corta ~5% de cada lado; regra FMG: nada a menos de 8-12% da borda


def barra_png(texto, saida, W=1440, H=2560, y_frac=0.085, larg_frac=None, margem=MARGEM_SEGURA):
    """Margem esperta: a barra azul cabe sempre dentro de `margem` de cada lado (padrão 10%),
    centralizada. larg_frac só se quiser forçar outra largura (nunca maior que 1-2*margem)."""
    larg_frac = min(larg_frac or 1, 1 - 2 * margem)
    linhas = [l.strip().upper() for l in texto.split("|") if l.strip()][:3]  # 3 linhas só quando o André pede título longo
    src = Image.open(SRC).convert("RGBA").crop((20, 1188, 1062, 1532))
    k = (larg_frac * W) / (1052 - 27)
    bar = src.resize((round(src.width * k), round(src.height * k)), Image.LANCZOS)
    blue_top, blue_bot = round((1316 - 1188) * k), round((1520 - 1188) * k)
    blue_l, blue_r = round((27 - 20) * k), round((1052 - 20) * k)
    bh, bw = blue_bot - blue_top, blue_r - blue_l
    size = int(120 * W / 1440)
    while True:  # Gotham Black ITÁLICA branca (padrão do time, André 14/12/2026)
        txt = _italico(_bloco_texto(linhas, FONTE, size, (255, 255, 255), gap_frac=0.18))
        if (txt.width <= bw * 0.86 and txt.height <= bh * 0.74) or size <= 20:
            break
        size -= 2
    bar.paste(txt, (blue_l + (bw - txt.width) // 2, blue_top + (bh - txt.height) // 2), txt)
    if size < 0.04 * W:  # ~43 px em 1080: abaixo disso não lê no celular
        print(f"ATENÇÃO: título longo demais (fonte {size}px). Encurta o texto; a margem de 10% não muda.")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ov.paste(bar, ((W - bar.width) // 2, int(H * y_frac)), bar)
    ov.save(saida)
    return saida, size


FONTE_GOTHAM = os.path.join(AQUI, "fonts", "GothamBlack.otf")
FONTE_BANGERS = os.path.join(AQUI, "fonts", "Bangers-Regular.ttf")
VERMELHO = (250, 5, 3)
AMARELO = (255, 229, 0)
ESTILOS = ("azul", "vermelha", "amarela")


def _italico(img, inclina=0.21):
    """Gotham Black itálica (padrão CapCut do André): inclina ~12° pra direita."""
    from PIL import Image as _I
    extra = int(img.height * inclina)
    out = _I.new("RGBA", (img.width + extra, img.height), (0, 0, 0, 0))
    out.paste(img, (extra, 0), img)
    out = out.transform(out.size, _I.AFFINE, (1, inclina, 0, 0, 1, 0), resample=_I.BICUBIC)
    return out.crop(out.getchannel("A").getbbox())


def _bloco_texto(linhas, fonte, size, cor, contorno=0, gap_frac=0.12):
    f = ImageFont.truetype(fonte, size)
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    boxes = [tmp.textbbox((0, 0), l, font=f, stroke_width=contorno) for l in linhas]
    lw = [b[2] - b[0] for b in boxes]; lh = max(b[3] - b[1] for b in boxes); gap = int(size * gap_frac)
    hs = [b[3] - b[1] for b in boxes]
    im = Image.new("RGBA", (max(lw), sum(hs) + gap * (len(linhas) - 1)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); y = 0
    for l, b, w in zip(linhas, boxes, lw):
        d.text(((im.width - w) / 2 - b[0], y - b[1]), l, font=f, fill=cor + (255,),
               stroke_width=contorno, stroke_fill=(0, 0, 0, 255))
        y += (b[3] - b[1]) + gap
    return im


def faixa_vermelha_png(texto, saida, W=1440, H=2560, y_frac=0.085, margem=MARGEM_SEGURA):
    """Faixa vermelha FMG (padrão do André, 14/12/2026): faixa vermelha DE PAREDE A PAREDE
    (largura toda do vídeo), Gotham Black ITÁLICA branca, sem contorno, centralizada, 2 linhas.
    O TEXTO fica dentro de 10% de margem de cada lado; só o vermelho vai até a borda."""
    linhas = [l.strip().upper() for l in texto.split("|") if l.strip()][:3]
    maxw = (1 - 2 * margem) * W
    size = int(118 * W / 1440)
    while True:
        txt = _italico(_bloco_texto(linhas, FONTE_GOTHAM, size, (255, 255, 255), gap_frac=0.14))
        if txt.width <= maxw or size <= 20:
            break
        size -= 2
    pady = int(size * 0.30)
    caixa = Image.new("RGBA", (W, txt.height + 2 * pady), VERMELHO + (255,))
    caixa.paste(txt, ((W - txt.width) // 2, pady), txt)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ov.paste(caixa, (0, int(H * y_frac)), caixa)
    ov.save(saida)
    return saida, size


def bangers_amarela_png(texto, saida, W=1440, H=2560, y_frac=0.085, margem=MARGEM_SEGURA):
    """Título Bangers amarelo FMG com contorno preto, sem barra, no topo, dentro de 10% de cada lado."""
    linhas = [l.strip().upper() for l in texto.split("|") if l.strip()][:3]
    maxw = (1 - 2 * margem) * W
    size = int(170 * W / 1440)
    while True:
        txt = _bloco_texto(linhas, FONTE_BANGERS, size, AMARELO, contorno=max(4, int(size * 0.07)), gap_frac=0.04)
        if txt.width <= maxw or size <= 20:
            break
        size -= 2
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ov.paste(txt, ((W - txt.width) // 2, int(H * y_frac)), txt)
    ov.save(saida)
    return saida, size


def titulo_png(texto, saida, W=1440, H=2560, y_frac=0.085, estilo="azul", margem=MARGEM_SEGURA):
    """Porta única: estilo azul (barra azul, padrão) | vermelha (faixa vermelha) | amarela (Bangers)."""
    if estilo == "vermelha":
        return faixa_vermelha_png(texto, saida, W, H, y_frac, margem)
    if estilo == "amarela":
        return bangers_amarela_png(texto, saida, W, H, y_frac, margem)
    return barra_png(texto, saida, W, H, y_frac, margem=margem)


def base_titulo(png):
    """Linha (px) onde o título termina, pra logo/outros elementos ficarem abaixo."""
    bb = Image.open(png).getchannel("A").getbbox()
    return bb[3] if bb else 0


def mascara(im, estilo="azul"):
    r, g, b = im[:, :, 0], im[:, :, 1], im[:, :, 2]
    if estilo == "vermelha":
        return (r > 200) & (g < 70) & (b < 70)
    if estilo == "amarela":
        return (r > 225) & (g > 200) & (b < 90)
    return (b > 200) & (r < 60) & (g > 60) & (g < 140)


def margens(im, estilo="azul"):
    """(esq, dir) em fração da largura do título na metade de cima, ou None se não achou."""
    import numpy as np
    h, w = im.shape[:2]
    m = mascara(im[: int(h * 0.45)], estilo)
    lim = {"azul": 0.5, "vermelha": 0.2, "amarela": 0.03}[estilo]
    linhas = np.where(m.sum(axis=1) > lim * w)[0]
    if not len(linhas):
        return None
    if estilo == "vermelha":  # faixa vai de parede a parede: a margem que vale é a do TEXTO branco
        if m[linhas].sum(axis=1).max() < 0.5 * w:
            return None
        bloco = im[linhas.min(): linhas.max() + 1]
        branco = (bloco[:, :, 0] > 200) & (bloco[:, :, 1] > 200) & (bloco[:, :, 2] > 200)
        cols = np.where(branco.sum(axis=0) > 0)[0]
        if not len(cols):
            return None
        return cols.min() / w, (w - 1 - cols.max()) / w
    faixa = m[linhas]
    cols = np.where(faixa.sum(axis=0) > (0.5 if estilo != "amarela" else 0.02) * len(linhas))[0]
    if not len(cols):
        return None
    return cols.min() / w, (w - 1 - cols.max()) / w


def conferir(quadro, margem=MARGEM_SEGURA, estilo="azul"):
    """Mede o título FMG (barra azul, faixa vermelha ou Bangers amarela) num quadro exportado
    e diz se respeita a margem. Retorna (ok, esq%, dir%)."""
    import numpy as np
    im = np.asarray(Image.open(quadro).convert("RGB")).astype(int)
    mm = margens(im, estilo)
    if mm is None:
        print(f"título ({estilo}) não encontrado"); return None, None, None
    esq, dir_ = mm
    ok = esq >= margem - 0.005 and dir_ >= margem - 0.005
    print(f"margem esquerda {esq*100:.1f}% | direita {dir_*100:.1f}% | mínimo {margem*100:.0f}% -> {'OK' if ok else 'FORA DA MARGEM'}")
    return ok, esq, dir_


if __name__ == "__main__":
    import sys
    if len(sys.argv) >= 3 and sys.argv[1] == "--conferir":
        est = sys.argv[3] if len(sys.argv) > 3 else "azul"
        ok, *_ = conferir(sys.argv[2], estilo=est); sys.exit(0 if ok else 1)
    ap = argparse.ArgumentParser()
    ap.add_argument("texto"); ap.add_argument("saida")
    ap.add_argument("--largura", type=int, default=1440); ap.add_argument("--altura", type=int, default=2560)
    ap.add_argument("--estilo", choices=ESTILOS, default="azul", help="azul (barra azul) | vermelha (faixa vermelha) | amarela (Bangers)")
    a = ap.parse_args()
    print(titulo_png(a.texto, a.saida, a.largura, a.altura, estilo=a.estilo))
