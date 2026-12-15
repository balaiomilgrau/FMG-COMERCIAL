"""
FMG - casamento de B-roll com o produto citado na fala.

1. Lexico PT -> categoria de produto (o que ele FALA).
2. CLIP (onnx, modelos/clip) classifica os quadros-chave de cada take de B-roll em categorias (o que APARECE).
3. preencher() divide uma regiao de narracao entre os takes de B-roll: cada palavra-chave puxa o take/janela
   que mais mostra aquele produto; o resto do tempo fica com takes nao usados (divisao padrao).
Sem palavra-chave ou sem modelo -> volta para a divisao padrao (retorna None).
"""
import json, os, re, subprocess, unicodedata
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
CLIP_DIR = os.path.join(AQUI, "modelos", "clip")

# categoria: (palavras/raizes em PT sem acento, descricoes em ingles para o CLIP)
CATEGORIAS = {
    "papel": (["papel", "higienic", "papel toalha", "guardanapo", "lenco", "rolo", "dupapel", "folha dupla"],
              ["toilet paper rolls packages", "paper towel rolls", "napkins and tissue packages"]),
    "descartaveis": (["descartave", "embalage", "marmit", "quentinha", "pote", "copo", "prato", "talher",
                      "isopor", "delivery", "sacola", "canudo", "bandeja", "louca"],
                     ["white styrofoam takeout food containers", "disposable plastic cups and plates", "aluminum food trays"]),
    "limpeza": (["limpeza", "limpo", "limpa", "limpinh", "brilhando", "cheiros", "detergente", "desinfetante",
                 "sabao", "amaciante", "sanitaria", "multiuso", "alvejante", "desengordurante", "faxina"],
                ["cleaning product gallons and detergent bottles", "bleach and disinfectant bottles"]),
    "bebidas": (["bebida", "cerveja", "refri", "refrigerante", "suco", "vinho", "agua mineral", "gelada", "drink", "energetico"],
                ["beverage bottles and cans in a store", "beer and soda cans on a shelf"]),
    "alimentos": (["comida", "alimento", "salgadinho", "biscoito", "bolacha", "chocolate", "doce", "arroz", "feijao",
                   "carne", "churrasco", "lanche", "petisco"],
                  ["food packages on a supermarket shelf", "snacks and cookies packages"]),
    "utilidades": (["cooler", "caixa termica", "gelo", "utensilio", "panela", "organizador", "balde", "vassoura", "rodo"],
                   ["plastic coolers and household utensils in a store", "buckets, brooms and plastic housewares"]),
    "higiene": (["shampoo", "sabonete", "creme dental", "pasta de dente", "desodorante", "fralda", "absorvente"],
                ["personal hygiene products like shampoo and soap", "toothpaste and deodorant on a shelf"]),
    "festa": (["decoracao", "balao", "bexiga", "vela", "enfeite", "natal", "panetone"],
              ["party decorations and balloons", "christmas decorations"]),
}
NEUTRO = ["a supermarket aisle"]


def sem_acento(t):
    return unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode()


def categorias_da_fala(palavras):
    """palavras: [{w, ts, te}] -> [(ts, categoria, palavra)] (ts em tempo de saida)"""
    out = []
    norm = [re.sub(r"[^a-z0-9 ]", "", sem_acento(w["w"])) for w in palavras]
    for i, w in enumerate(palavras):
        dupla = (norm[i] + " " + norm[i + 1]) if i + 1 < len(norm) else norm[i]
        for cat, (lex, _) in CATEGORIAS.items():
            hit = False
            for k in lex:
                if " " in k:
                    hit = dupla.startswith(k)
                else:
                    hit = norm[i].startswith(k)
                if hit:
                    break
            if hit:
                out.append((w["ts"], cat, w["w"])); break
    return out


class Clip:
    def __init__(self):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        prov = ["CPUExecutionProvider"]
        self.vis = ort.InferenceSession(os.path.join(CLIP_DIR, "vision_model_quantized.onnx"), providers=prov)
        self.txt = ort.InferenceSession(os.path.join(CLIP_DIR, "text_model_quantized.onnx"), providers=prov)
        self.tok = Tokenizer.from_file(os.path.join(CLIP_DIR, "tokenizer.json"))
        self.mean = np.array([0.48145466, 0.4578275, 0.40821073], np.float32)
        self.std = np.array([0.26862954, 0.26130258, 0.27577711], np.float32)

    def texto(self, frases):
        ids = [e.ids for e in self.tok.encode_batch(frases)]
        n = max(map(len, ids))
        eos = ids[0][-1]
        arr = np.array([x + [eos] * (n - len(x)) for x in ids], np.int64)
        e = self.txt.run(None, {"input_ids": arr})[0]
        return e / np.linalg.norm(e, axis=1, keepdims=True)

    def imagens(self, rgbs):
        """rgbs: lista de arrays HxWx3 uint8 (retrato). Media de 3 recortes quadrados (cima/meio/baixo)."""
        from PIL import Image
        crops = []
        for a in rgbs:
            im = Image.fromarray(a)
            s = 224 / min(im.size)
            im = im.resize((max(224, round(im.width * s)), max(224, round(im.height * s))), Image.BICUBIC)
            x = np.asarray(im, np.float32) / 255.0
            H, Wd = x.shape[:2]
            x0 = (Wd - 224) // 2
            for y0 in (0, (H - 224) // 2, H - 224):
                crops.append(((x[y0:y0 + 224, x0:x0 + 224] - self.mean) / self.std).transpose(2, 0, 1))
        e = []
        for i in range(0, len(crops), 24):
            e.append(self.vis.run(None, {"pixel_values": np.stack(crops[i:i + 24]).astype(np.float32)})[0])
        e = np.concatenate(e)
        e = e / np.linalg.norm(e, axis=1, keepdims=True)
        e = e.reshape(-1, 3, e.shape[1]).mean(1)
        return e / np.linalg.norm(e, axis=1, keepdims=True)


def quadros_chave(path, trc=None, largura=224):
    """quadros-chave (rapido, ~1/s no iPhone) ja rotacionados e com o tom corrigido + tempo de cada um"""
    vf = f"scale={largura}:-2"
    if trc in ("arib-std-b67", "smpte2084"):
        from fmg_edit import TONEMAP, PQ_TONEMAP
        vf += "," + (TONEMAP if trc == "arib-std-b67" else PQ_TONEMAP)
    r = subprocess.run(["ffmpeg", "-v", "info", "-hide_banner", "-skip_frame", "nokey", "-i", path,
                        "-vf", vf + ",showinfo", "-fps_mode", "passthrough",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    err = r.stderr.decode("utf-8", "replace")
    ts = [float(x) for x in re.findall(r"pts_time:([0-9.]+)", err)]
    m = re.search(r"Video:.*?(\d{2,5})x(\d{2,5})", err[err.find("Output #0"):])
    w, h = int(m.group(1)), int(m.group(2))
    raw = np.frombuffer(r.stdout, np.uint8)
    n = len(raw) // (w * h * 3)
    fr = raw[:n * w * h * 3].reshape(n, h, w, 3)
    return fr, ts[:n]


def analisar_brolls(clips, trab):
    """probabilidade de cada categoria por quadro-chave de cada take sem apresentador. Cache em _trabalho."""
    cache_p = os.path.join(trab, "produtos.json")
    cache = json.load(open(cache_p, encoding="utf-8")) if os.path.exists(cache_p) else {}
    alvo = [c for c in clips if not c.get("rosto", True) and c["dur"] > 2]
    falta = [c for c in alvo if c["nome"] not in cache]
    if falta:
        try:
            m = Clip()
        except Exception as e:  # sem modelo/onnxruntime: segue sem casamento
            print("[produto] CLIP indisponivel:", e)
            return {}
        cats = list(CATEGORIAS)
        frases, dono = [], []
        for i, k in enumerate(cats):
            for f in CATEGORIAS[k][1]:
                frases.append(f); dono.append(i)
        for f in NEUTRO:
            frases.append(f); dono.append(len(cats))
        T = m.texto(frases)
        for c in falta:
            fr, ts = quadros_chave(c["path"], c.get("trc"))
            if not len(fr):
                continue
            E = m.imagens(list(fr))
            logit = 100.0 * E @ T.T
            # agrega as descricoes de cada categoria (max) e faz softmax entre categorias + neutro
            K = len(cats) + 1
            agg = np.full((len(E), K), -1e9, np.float32)
            for j, d in enumerate(dono):
                agg[:, d] = np.maximum(agg[:, d], logit[:, j])
            p = np.exp(agg - agg.max(1, keepdims=True)); p /= p.sum(1, keepdims=True)
            cache[c["nome"]] = dict(ts=[round(t, 3) for t in ts],
                                    p={k: [round(float(x), 4) for x in p[:, i]] for i, k in enumerate(cats)})
        json.dump(cache, open(cache_p, "w", encoding="utf-8"), indent=0)
    return {k: v for k, v in cache.items() if k in {c["nome"] for c in alvo}}


def categoria_do_take(info):
    """categoria dominante do take inteiro (para o relatorio)"""
    med = {k: float(np.mean(v)) for k, v in info["p"].items()}
    k = max(med, key=med.get)
    return k, med[k]


def sobreposicao(ini, fim, usados):
    """fracao de [ini, fim] que ja foi usada (intervalos do mesmo take)"""
    o = sum(max(0.0, min(fim, b) - max(ini, a)) for a, b in usados)
    return min(1.0, o / max(1e-6, fim - ini))


def melhor_janela(info, cat, d, dur, usados=(), foco=2.0):
    """janela [ini, ini+d] do take que mais mostra a categoria nos primeiros `foco` s (onde a palavra cai),
    evitando repetir trecho ja usado"""
    ts = np.array(info["ts"]); p = np.array(info["p"][cat])
    if not len(ts):
        return None, 0.0
    f = min(d, foco)
    melhor, sc = None, -1.0
    for ini in np.arange(0.3, max(0.31, dur - d - 0.3) + 1e-6, 0.25):
        sel = (ts >= ini - 0.4) & (ts <= ini + f + 0.4)
        if not sel.any():
            continue
        s = float(p[sel].mean()) * (1 - 0.7 * sobreposicao(ini, ini + d, usados))
        if s > sc:
            melhor, sc = float(ini), s
    return melhor, sc


def preencher(T0, T1, pool, palavras, info, minimo=0.08, seg_max=4.0, seg_min=1.3):
    """divide [T0,T1] entre os takes de `pool` (dicts com nome/dur) casando a palavra-chave com o produto
    visto. Retorna lista de regioes {src, ini, t0, t1, motivo} ou None (sem par -> divisao padrao)."""
    if not info or not pool:
        return None
    ancoras = [(t, cat, w) for t, cat, w in categorias_da_fala([x for x in palavras if T0 - 0.05 <= x["ts"] < T1 - seg_min])]
    # so categorias que algum take realmente mostra
    # categoria valida = algum take mostra bem mais que o take que menos mostra (o CLIP da nota relativa:
    # o take de produto certo fica 3x+ acima dos outros mesmo quando a nota absoluta e baixa)
    def piso(cat):
        ms = [float(np.mean(info[c["nome"]]["p"][cat])) for c in pool if c["nome"] in info]
        return max(minimo, 3 * min(ms)) if ms else 1.0
    ok = []
    for t, cat, w in ancoras:
        cand = [melhor_janela(info[c["nome"]], cat, min(2.0, c["dur"] - 0.6), c["dur"])[1]
                for c in pool if c["nome"] in info and c["dur"] > 1.6]
        if cand and max(cand) >= piso(cat):
            if ok and ok[-1][1] == cat:
                continue
            ok.append((t, cat, w))
    if not ok:
        return None
    # segmentos: [inicio, fim, categoria|None, palavra]
    segs = []
    cur = T0
    for k, (t, cat, w) in enumerate(ok):
        ini = max(T0, t - 0.15)
        if ini - cur < seg_min:          # palavra logo no comeco: o segmento casado comeca no T0 / no anterior
            ini = cur if not segs or segs[-1][2] is None else ini
        if ini > cur + 1e-3:
            segs.append([cur, ini, None, ""])
        prox = ok[k + 1][0] - 0.15 if k + 1 < len(ok) else T1
        fim = min(prox, ini + seg_max, T1)
        if T1 - fim < seg_min:
            fim = T1
        if fim - ini < seg_min and segs:  # muito curto: anexa ao anterior
            continue
        segs.append([ini, fim, cat, w]); cur = fim
    if cur < T1 - 1e-3:
        if T1 - cur < seg_min and segs:
            segs[-1][1] = T1
        else:
            segs.append([cur, T1, None, ""])
    # quebra segmentos sem par muito longos
    out = []
    for s in segs:
        if s[2] is None and s[1] - s[0] > seg_max + 0.5:
            n = int(np.ceil((s[1] - s[0]) / seg_max))
            for i in range(n):
                out.append([s[0] + (s[1] - s[0]) * i / n, s[0] + (s[1] - s[0]) * (i + 1) / n, None, ""])
        else:
            out.append(s)
    segs = out
    uso = {c["nome"]: [] for c in pool}
    byn = {c["nome"]: c for c in pool}
    reg = [None] * len(segs)
    # 1) segmentos casados: take + janela que mais mostram o produto
    for i, (a, b, cat, w) in enumerate(segs):
        if cat is None:
            continue
        d = b - a
        best = None
        for c in pool:
            if c["nome"] not in info or c["dur"] - 0.6 < min(d, 1.0):
                continue
            dd = min(d, c["dur"] - 0.6)
            ini, sc = melhor_janela(info[c["nome"]], cat, dd, c["dur"], uso[c["nome"]])
            if ini is None:
                continue
            if best is None or sc > best[0]:
                best = (sc, c, ini, dd)
        if best and best[0] >= piso(cat):
            sc, c, ini, dd = best
            reg[i] = dict(src=c["nome"], ini=round(ini, 3), t0=round(a, 4), t1=round(a + dd, 4),
                          motivo=f'"{w}" -> {cat} ({sc:.2f})')
            uso[c["nome"]].append((ini, ini + dd))
            if dd < d - 1e-3:   # take mais curto que o segmento: o resto vira segmento livre
                segs.insert(i + 1, [a + dd, b, None, ""]); reg.insert(i + 1, None)
        else:
            segs[i][2] = None
    # 2) segmentos livres: takes menos usados, em ordem de gravacao, janela do meio (ou ainda nao usada)
    for i, (a, b, cat, w) in enumerate(segs):
        if reg[i] is not None:
            continue
        vizinhos = {reg[j]["src"] for j in (i - 1, i + 1) if 0 <= j < len(reg) and reg[j]}
        cands = []
        for c in pool:
            d = min(b - a, c["dur"] - 0.6)
            if d < 0.8:
                continue
            opcoes = [max(0.3, (c["dur"] - d) / 2), 0.3, max(0.3, c["dur"] - d - 0.3)]
            ini = min(opcoes, key=lambda x: sobreposicao(x, x + d, uso[c["nome"]]))
            ov = sobreposicao(ini, ini + d, uso[c["nome"]])
            cands.append(((round(ov, 1), c["nome"] in vizinhos, len(uso[c["nome"]]), -d, c["ts"]), c, ini, d))
        if not cands:
            continue
        _, c, ini, d = min(cands, key=lambda x: x[0])
        reg[i] = dict(src=c["nome"], ini=round(ini, 3), t0=round(a, 4), t1=round(a + d, 4), motivo="divisao padrao")
        uso[c["nome"]].append((ini, ini + d))
    # garante continuidade (take curto deixa buraco): estica o anterior recuando a entrada
    reg = [r for r in reg if r]
    for k in range(len(reg)):
        alvo_fim = reg[k + 1]["t0"] if k + 1 < len(reg) else T1
        if reg[k]["t1"] < alvo_fim - 1e-3:
            c = byn[reg[k]["src"]]
            reg[k]["t1"] = round(alvo_fim, 4)
            reg[k]["ini"] = round(max(0.05, min(reg[k]["ini"], c["dur"] - (reg[k]["t1"] - reg[k]["t0"]) - 0.05)), 3)
    return reg
