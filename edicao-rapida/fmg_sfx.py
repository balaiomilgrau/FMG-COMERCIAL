"""FMG SFX - posiciona SFX com o FEELING do André.

Aprendido no raio-x de 649 projetos verticais do CapCut dele (12/12/2026, 1.035 SFX; 60 projetos "ricos" em SFX):
  - Nos vídeos de apresentador/publi ele usa ~12-23 SFX/min (mediana 16,7), intervalo típico 1,8 s entre eles.
  - Cobertura: texto que entra 74-78% | transição/troca de cena 72-76% | zoom 52% | foto/overlay 49% |
    início 55% | jump cut 48% | CTA 38% | legenda falada comum 27% (legenda NÃO leva SFX por padrão).
  - Offsets: whoosh -0,23 s ANTES da transição | pop/clique NO corte (0 a -0,07) | texto/overlay em 0 |
    zoom -0,10 | Sudawn/riser -0,37 a -0,43 antes da revelação | Ding solto na fala (punchline), vol ~0,45.
  - Mais usados: swish_whoosh (218), pop boca (166), clique câmera (147), Ding (90), Glitch (41), Shudon (20),
    caixa registradora (18), Sudawn (17), flash (15), vine-boom (4, recente).
  - Combos: clique+clique a 0,1-0,4 s (fotos em sequência), Sudawn -> Glitch -> corte, pop+vine-boom no gancho,
    Glitch+Ding na revelação, dinheiro no preço.
  - O erro do Pureza: buracos de 8-13 s sem nenhum SFX mesmo com troca de cena e jump cut ali. Regra nova:
    TODA troca de cena e TODO texto/sticker leva SFX, e nenhum buraco > 3,5 s se existir corte nele.

Uso como módulo:
    import fmg_sfx
    ev = [fmg_sfx.Ev(0, "gancho"), fmg_sfx.Ev(6.4, "corte"), fmg_sfx.Ev(15.0, "broll_entra"), ...]
    plano = fmg_sfx.planejar(ev, dur, palavras=[(txt, ts, te), ...], destaques=["zero", "sugar"])
    -> lista [nome, t, vol, dur_max, motivo]  (nome = arquivo em sfx/ sem .mp3)
Uso CLI (auditar um _sfx.json):  python fmg_sfx.py --auditar NOME_sfx.json --dur 48
"""
import json, os, re, sys
from collections import namedtuple

AQUI = os.path.dirname(os.path.abspath(__file__))
PASTA_SFX = os.path.join(AQUI, "sfx")

# papel -> (arquivo em sfx/, volume, duração máx em s). Todos copiados do cache do CapCut do André.
LIB = {
    "whoosh":    ("whoosh", 0.50, 0.80),            # swish_whoosh (large) - o mais usado
    "whoosh2":   ("capcut/short_whoosh_2", 0.45, 0.9),
    "pop":       ("pop_boca", 0.55, 0.40),          # pop! (tapping the mouth with a hand)
    "pop2":      ("capcut/pop_sound_to_open_the_lid_stopper_cap_hi", 0.50, 0.20),
    "click":     ("click_camera", 0.55, 0.30),      # click (camera shutter) - campeão dos recentes
    "ding":      ("ding", 0.45, 1.60),
    "glitch":    ("glitch_logo", 0.50, 0.65),
    "riser":     ("titulo_destaque", 0.50, 2.30),   # Sudawn! SFX that makes the title stand out
    "impacto":   ("impacto_grave", 0.60, 2.00),     # (Bass impact) Shudon
    "boom":      ("capcut/vine_boom_mp3", 0.40, 1.30),
    "dinheiro":  ("caixa_registradora", 0.55, 0.90),
    "flash":     ("flash_camera", 0.50, 1.20),
    "destampar": ("destampar", 0.90, 0.20),
    "certo":     ("capcut/correct_sound_pirone_standard", 0.55, 1.20),
    "errado":    ("capcut/resposta_errada", 0.60, 0.50),
}

Ev = namedtuple("Ev", "t tipo forca", defaults=(1.0,))
# tipos de evento: gancho, titulo, broll_entra, broll_sai, transicao, texto, foto, zoom, corte, revelacao,
#                  preco, destaque, cta, logo, acao (som do próprio produto, ex. tampa) -> sem SFX extra

# regra de cada evento: [(papel, offset, obrigatório?)]  obrigatório = sempre entra; senão só se houver espaço
REGRAS = {
    "gancho":      [("pop", 0.0, True), ("boom", 0.02, True)],
    "titulo":      [("riser", 0.0, True)],
    "broll_entra": [("whoosh", -0.20, True)],
    "transicao":   [("whoosh", -0.23, True)],
    "broll_sai":   [("pop", -0.03, True)],
    "texto":       [("pop", 0.0, True)],
    "foto":        [("click", -0.03, True)],
    "zoom":        [("click", -0.05, False)],
    "corte":       [("pop", -0.03, False)],
    "revelacao":   [("riser", -0.40, True), ("impacto", 0.0, True)],
    "preco":       [("dinheiro", 0.0, True)],
    "destaque":    [("ding", 0.0, True)],
    "cta":         [("whoosh", -0.20, True), ("pop", 0.02, True)],
    "logo":        [("glitch", 0.0, True)],
}
MIN_ESPACO = 0.22      # dois SFX diferentes não colam mais que isso (exceto combos da mesma regra)
ESPACO_OPCIONAL = 1.6  # zoom/corte só ganham SFX se o último estiver a >= 1,6 s (dá ~50% como o André)
MAX_BURACO = 3.5       # buraco maior que isso com corte dentro = SFX no corte
TETO_POR_MIN = 30     # q3 do André ~23/min; publi cheia de chips passa disso, tapa-buraco nunca sai

RE_PRECO = re.compile(r"(?i)^(r\$|reais?|conto|contos|pila|promo\w*|desconto\w*|grátis|gratis|barato\w*|\d+[.,]\d{2})[.,!?]*$")


def _alterna_pop_click(n):
    return "pop" if n % 2 == 0 else "click"


def planejar(eventos, dur, palavras=None, destaques=None, max_destaques_min=6):
    """eventos: lista de Ev(t, tipo). palavras: [(txt, ts, te)] na linha do tempo FINAL.
    destaques: palavras-chave da fala que ganham ding (nome do produto, 'zero', punchline)."""
    ev = [Ev(*e) if not isinstance(e, Ev) else e for e in eventos]
    # palavras -> eventos de preço e destaque
    if palavras:
        dest = [d.lower() for d in (destaques or [])]
        ult_d = -99
        for txt, ts, te in palavras:
            w = txt.lower().strip()
            if RE_PRECO.match(w):
                ev.append(Ev(ts, "preco"))
            elif dest and any(d in w for d in dest) and ts - ult_d > 60 / max_destaques_min:
                ev.append(Ev(ts, "destaque")); ult_d = ts
    ev.sort(key=lambda e: e.t)
    plano = []

    def livre(t, tol=MIN_ESPACO):
        return all(abs(t - p[1]) >= tol for p in plano)

    def por(papel, t, motivo):
        arq, vol, dm = LIB[papel]
        plano.append([arq, round(max(0.0, min(t, dur - 0.05)), 3), vol, dm, motivo])

    # 1) obrigatórios (troca de cena, texto, foto, gancho, revelação, preço, destaque, CTA)
    n_alt = 0
    for e in ev:
        for papel, off, obrig in REGRAS.get(e.tipo, []):
            if not obrig:
                continue
            t = e.t + off
            if e.tipo in ("texto", "foto") and not livre(t, 0.09):   # fotos em sequência: clique a cada 0,1-0,4 s ok
                continue
            if e.tipo not in ("texto", "foto", "gancho", "revelacao", "cta") and not livre(t):
                continue
            if papel == "pop" and e.tipo in ("texto", "broll_sai"):
                papel = _alterna_pop_click(n_alt) if e.tipo == "broll_sai" else "pop"; n_alt += 1
            por(papel, t, e.tipo)
    # 2) opcionais (zoom, jump cut) com espaço mínimo
    for e in ev:
        for papel, off, obrig in REGRAS.get(e.tipo, []):
            if obrig:
                continue
            t = e.t + off
            if all(abs(t - p[1]) >= ESPACO_OPCIONAL - 1e-6 for p in plano):
                por(_alterna_pop_click(n_alt) if papel == "pop" else papel, t, e.tipo); n_alt += 1
    # 3) tapa-buraco: nenhum trecho > MAX_BURACO sem SFX se houver corte/zoom/legenda nova dentro
    candidatos = sorted(e.t for e in ev if e.tipo in ("corte", "zoom", "broll_sai", "texto"))
    # plano B pra take longo sem corte: início de frase nova (depois de . ! ?) vira pop, só em buraco > 5 s
    frases = []
    if palavras:
        for (w0, _a, _b), (w1, ts1, _c) in zip(palavras, palavras[1:]):
            if re.search(r"[.!?]$", w0.strip()):
                frases.append(ts1)
    for _ in range(40):
        ts = sorted([0.0] + [p[1] for p in plano] + [dur])
        buracos = [(a, b) for a, b in zip(ts, ts[1:]) if b - a > MAX_BURACO]
        feito = False
        for a, b in buracos:
            dentro = [c for c in candidatos if a + 0.8 < c < b - 0.8]
            if not dentro and b - a > 5.0:
                dentro = [c for c in frases if a + 1.2 < c < b - 1.2]
            if dentro:
                meio = (a + b) / 2
                c = min(dentro, key=lambda x: abs(x - meio))
                por(_alterna_pop_click(n_alt), c - 0.03, "buraco"); n_alt += 1; feito = True
                break
        if not feito:
            break
    plano.sort(key=lambda p: p[1])
    # teto de densidade: tira opcionais (jump cut/zoom) primeiro, mas NUNCA se abrir buraco > MAX_BURACO
    teto = int(TETO_POR_MIN * dur / 60) + 1
    for mot in ("corte", "zoom"):
        for p in [q for q in plano if q[4] == mot]:
            if len(plano) <= teto:
                break
            i = plano.index(p)
            a = plano[i - 1][1] if i > 0 else 0.0
            b = plano[i + 1][1] if i + 1 < len(plano) else dur
            if b - a <= MAX_BURACO:
                plano.remove(p)
    return plano


def auditar(plano, dur):
    ts = sorted(p[1] for p in plano)
    pm = len(ts) / (dur / 60) if dur else 0
    gaps = [b - a for a, b in zip([0.0] + ts, ts + [dur])]
    return dict(n=len(ts), por_min=round(pm, 1), maior_buraco=round(max(gaps), 2) if gaps else dur,
                buracos_maiores_que_5s=[(round(a, 1), round(b, 1)) for a, b in zip([0.0] + ts, ts + [dur]) if b - a > 5])


def caminho(nome):
    return os.path.join(PASTA_SFX, nome + ".mp3")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--auditar" in sys.argv:
        f = sys.argv[sys.argv.index("--auditar") + 1]
        dur = float(sys.argv[sys.argv.index("--dur") + 1])
        print(json.dumps(auditar(json.load(open(f, encoding="utf-8")), dur), ensure_ascii=False))
    else:
        print(__doc__)
