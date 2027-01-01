"""Cenas do ep. 03 (supermercado). Abertura limpa, um lugar só, legenda em grupos de palavras."""
import math
import chars as C, escola as E
from cenarios import R, T, INK
TOTAL, FIM, LEAD, MIN, CORTE = None, 3.0, .08, (1.3, 1.5), 9   # TOTAL None: soma das cenas
EXTRA = {"gancho": .1, "visor": .3, "garantia": .25, "prateleira": .55, "validade": .45, "caro": .5, "promo": .5, "carrinho": .2, "correndo": .3, "buscar": .55, "leite": 1.1, "dinheiro": .5, "bordao": .25}
GRUPO, TOPO = True, []
SOM = {"whoosh": ("garantia", "validade", "correndo", "leite"), "moeda": ("promo",), "ding": ("visor", "caro"), "flash": ("prateleira",)}
PERGUNTA = [("QUANTO VOCÊ", 300, 110, "#fff"), ("PAGARIA NO NICO?", 430, 98, "#ffe14d")]
CORES = ["#e35d4f", "#3f9e8f", "#ffd166", "#6f5bd6", "#ff8c2e", "#58b368", "#4a90d9", "#ff6fa8"]

def etiqueta(v="R$ 7", s=1, rot=-6, cor="#ffe14d"):
    return f'<g transform="rotate({rot}) scale({s})">' + R(-92, -44, 184, 88, cor, 12, 7) + T(v, 0, 20, 58 if len(v) < 6 else 40, INK) + '</g>'
def nico(ex, tk=0, bl=False, arms=("down", "down"), look=0, v="R$ 7", cor="#ffe14d"):
    return C.nico(ex, tk, bl, arms, look)[0] + (f'<g transform="translate(0,-598)">{etiqueta(v, .82, cor=cor)}</g>' if v else "")
def prod(i, x, y, h=150):
    c = CORES[(i*5) % 8]; k = i % 3
    if k == 0: return R(x, y-h, 86, h, c, 8, 6) + R(x+14, y-h*.7, 58, h*.34, "#fff", 6, 0)
    if k == 1: return R(x+22, y-h-22, 40, 34, "#fff", 6, 6) + R(x+4, y-h+6, 78, h-6, c, 26, 6) + f'<circle cx="{x+43}" cy="{y-h*.45}" r="22" fill="#fff"/>'
    return R(x+4, y-h*.72, 80, h*.72, c, 10, 6) + R(x+4, y-h*.5, 80, 30, "#fff", 0, 0)
def mercado(off=0, nome=True):
    s = R(-400, -400, 1900, 1900, "#fff3d6", 0, 0) + R(-400, 250, 1900, 110, "#2fa36b", 0) + (T("SUPERMERCADO", 540, 330, 74) if nome else "")
    o = off % 840; s += R(-400, 430, 1900, 1040, "#f3dfb4", 0)
    for r, y in enumerate((690, 950, 1210, 1450)):
        s += ''.join(prod(i % 8 + r, -500 + i*105 - o, y) for i in range(0, 28)) + R(-400, y, 1900, 26, "#c98650", 0, 6)
    return s + R(-400, 1470, 1900, 900, "#dfe6ea", 0) + ''.join(f'<path d="M{x-(off%300)} 1470 L{x-200-(off%300)} 2300" stroke="#c3ccd2" stroke-width="6"/>' for x in range(-300, 2200, 300)) + '<path d="M-400 1690 H1500" stroke="#c3ccd2" stroke-width="6"/>'
def caixa_moca(ex="neutral", tk=0, bl=False, arms=("down", "down"), look=0):
    topo = f'<path d="M-98 -500 Q-110 -622 0 -624 Q110 -622 98 -500 Q84 -572 -10 -570 Q-70 -560 -98 -500 Z" fill="#c0522a" stroke="{INK}" stroke-width="7"/>'
    av = f'<path d="M-50 -392 L50 -392 L62 -200 L-62 -200 Z" fill="#2fa36b" stroke="{INK}" stroke-width="6"/>' + R(-34, -330, 68, 34, "#fff", 5, 4)
    return E._pessoa("#f0c29c", "#fff", "#3b4a7a", "#2b1a12", ("", topo), ex, tk, bl, arms, look, av)[0]
def senhora(ex="neutral", tk=0, bl=False, arms=("down", "down"), look=0):
    topo = ''.join(f'<circle cx="{104*math.cos(a):.0f}" cy="{-545-70*math.sin(a):.0f}" r="40" fill="#f4f4f7" stroke="{INK}" stroke-width="6"/>' for a in [i*math.pi/6 for i in range(7)]) + f'<path d="M-90 -560 Q0 -610 90 -560 L80 -610 Q0 -650 -80 -610 Z" fill="#f4f4f7"/>'
    return E._pessoa("#e8b48a", "#4a90d9", "#8b5cf6", "#5a4636", ("", topo + E.oculos("#8b3a62")), ex, tk, bl, arms, look)
def balcao(y=1400): return R(300, y, 1100, 70, "#33353f", 10) + R(330, y+70, 1040, 700, "#2fa36b", 6) + R(330, y+170, 1040, 40, "#ffe14d", 0)
def ovos(x, y): return R(x, y-90, 210, 90, "#b9a58a", 14) + ''.join(f'<ellipse cx="{x+38+i*45}" cy="{y-92}" rx="24" ry="32" fill="#fff6e8" stroke="{INK}" stroke-width="6"/>' for i in range(4))
def arroz(x, y): return f'<path d="M{x} {y} Q{x-16} {y-130} {x+14} {y-250} H{x+176} Q{x+206} {y-130} {x+190} {y} Z" fill="#fff" stroke="{INK}" stroke-width="8"/>' + R(x+14, y-190, 162, 100, "#e35d4f", 10, 6) + T("ARROZ", x+95, y-124, 44)
def leite(s=1): return f'<g transform="scale({s})">' + f'<path d="M-62 -130 L-40 -190 H40 L62 -130 Z" fill="#dbeeff" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/>' + R(-62, -130, 124, 220, "#fff", 4, 8) + R(-62, -60, 124, 90, "#4a90d9", 0, 6) + T("LEITE", 0, 1, 40) + '</g>'
def carrinho(x, y, tras=""):
    """Carrinho com alguém dentro (tras = svg desenhado atrás da grade)."""
    g = C.limb(-360, -520, -290, -430, 16, "#d8322f") + C.limb(-430, -520, -350, -520, 20, "#d8322f") + C.limb(-240, -150, -200, -40, 14, "#9aa3ad") + C.limb(220, -150, 190, -40, 14, "#9aa3ad") + C.limb(-220, -60, 210, -60, 14, "#9aa3ad")
    g += ''.join(f'<circle cx="{c}" cy="-16" r="30" fill="#33353f" stroke="{INK}" stroke-width="7"/><circle cx="{c}" cy="-16" r="10" fill="#9aa3ad"/>' for c in (-190, 185))
    cesta = '<path d="M-310 -440 L320 -440 L250 -140 L-250 -140 Z" '
    return f'<g transform="translate({x:.1f},{y:.1f})">' + cesta + f'fill="#c3ccd2" stroke="{INK}" stroke-width="8"/>' + f'<clipPath id="cst"><rect x="-900" y="-1800" width="1800" height="1650"/></clipPath><g clip-path="url(#cst)">{tras}</g>' + cesta + 'fill="#e9eef1" opacity=".55"/>' + ''.join(f'<path d="M{-310+i*63} -440 L{-250+i*50} -140" stroke="#7d8791" stroke-width="9"/>' for i in range(11)) + ''.join(f'<path d="M{-310+j*20} {-440+j*100} H{320-j*23}" stroke="#7d8791" stroke-width="9"/>' for j in range(1, 3)) + cesta + f'fill="none" stroke="{INK}" stroke-width="12" stroke-linejoin="round"/>' + g + '</g>'

def cena(L, u, T0, tk, h):
    P, ease, pop = h["P"], h["ease"], h["pop"]; n = L["cena"]; dur = L["t1"] - L["t0"]; p = u/dur
    bl = ((T0 + 1.3) % 2.7) < .12; bob = math.sin(T0*7)*5; sh = math.sin(T0*42)*7; pl = abs(math.sin(T0*9))
    PROMO = dict(v="R$ 4,99", cor="#ff5a4f")
    def no_carro(ex, arms, y=0, s=1.3, look=0, t=0): return P(nico(ex, t, bl, arms, look, **PROMO), 0, 120 + y, s)
    if n == "gancho":
        return R(-400, -400, 1900, 2800, "#58c9a8", 0, 0) + f'<circle cx="540" cy="900" r="640" fill="#74dcbd"/>' + P(nico("shock", tk, False, ("hips", "hips")), 540 + sh*.3, 2330 + bob, 2.9), 1.0, 1.14, 540, 900
    if n == "visor":
        on = int(u*5) % 2 == 0 or u < .3
        s = R(-400, -400, 1900, 2800, "#2b6f8f", 0, 0) + R(110, 560, 860, 620, "#33353f", 30, 12) + R(160, 610, 760, 520, "#0e2b1c", 14, 6)
        s += T("COMPRA   412,00", 540, 730, 70, "#5fe36a") + T("PAGO   405,00", 540, 840, 70, "#5fe36a") + (T("FALTA 7,00", 540, 1040, 130, "#ff5a4f") if on else "")
        return s + P(nico("shock", tk, bl, ("head", "head"), 0, None), 540, 2560 + bob, 2.0), 1.0, 1.15, 540, 1000
    if n == "garantia":
        x = 360 + 250*ease((u-.25)/.5)
        s = mercado() + P(caixa_moca("shock" if u > .6 else "neutral", 0, bl, ("down", "down"), -1), 900, 1660, 1.45) + balcao()
        return s + P(nico("sad", 0, bl, ("down", "down"), -1, None), x, 1880, 1.45) + P(C.cida("neutral", tk, bl, ("hips", "point"), 1)[0], 215, 1880 + bob, 1.6), 1.0, 1.14, 480, 1030
    if n == "prateleira":
        s = R(-400, -400, 1900, 2800, "#f3dfb4", 0, 0) + ''.join(prod(i, -420 + i*125, 560, 190) for i in range(16)) + R(-400, 560, 1900, 50, "#c98650", 0) + ''.join(prod(i+3, -420 + i*125, 1990, 190) for i in range(16))
        s += ovos(40, 1500) + arroz(815, 1500) + P(nico("sad" if u > .7 else "shock", tk, bl, ("hold", "hold"), math.sin(u*3)), 540, 1500 + 26*(1-pop(u, 0, .2)), 1.45)
        return s + R(-400, 1500, 1900, 60, "#c98650", 0) + ''.join(R(x, 1512, 190, 92, "#fff", 8, 6) + T(t, x+95, 1578, 50, "#d8322f") for x, t in ((50, "R$ 12"), (445, "R$ 7"), (815, "R$ 29"))), 1.0, 1.22, 540, 1040
    if n == "validade":
        a = 180*ease((u-.25)/.45) + math.sin(u*12)*4*(u > .7)
        g, hh = senhora("neutral" if u < 1 else "shock", 0, bl, ("hips", "out"), 1)
        s = mercado() + P(g, 290, 1830 + bob, 1.75)
        return s + f'<g transform="translate(770,{1060+bob:.0f}) rotate({a:.1f}) translate(0,430) scale(1.3)">{nico("shock", tk, bl, ("up", "up"))}</g>', 1.0, 1.15, 560, 1030
    if n == "caro":
        return mercado() + P(nico("sad", 0, bl, ("down", "down"), 1), 235, 1800, 1.35) + P(C.valdir("smug", tk, bl, ("point" if tk > 0 else "hips", "hips"), -1)[0], 745, 1850 + bob, 1.85), 1.0, 1.18, 600, 950
    if n == "promo":
        z = pop(u, .25); nov = u > .25
        s = h["R"](-400, -400, 1900, 2800, "#ffd54a", 0, 0) + ''.join(f'<path d="M540 900 L{540+1900*math.cos(k+u*.6):.0f} {900+1900*math.sin(k+u*.6):.0f} L{540+1900*math.cos(k+.16+u*.6):.0f} {900+1900*math.sin(k+.16+u*.6):.0f} Z" fill="#ffb300"/>' for k in [i*.4 for i in range(16)])
        s += P(nico("angry", tk, bl, ("hips", "hips"), 0, None), 540, 2050 + bob, 2.3)
        return s + f'<g transform="translate(540,690)">{etiqueta("R$ 7", 1.9) if not nov else etiqueta("R$ 4,99", 2.3*max(.05, z), 5, "#ff5a4f")}</g>' + (f'<g transform="translate(540,455) rotate(-4) scale({max(.01, pop(u, .5)):.2f})">{R(-260, -62, 520, 124, "#d8322f", 20, 9)}{T("OFERTA", 0, 34, 100)}</g>' if nov else ""), 1.0, 1.14, 540, 930
    if n == "carrinho":
        v = C.valdir("happy", 0, bl, ("down", "point"), 1)[0]
        return mercado(u*520) + P(v, 200, 1830 - pl*14, 1.6) + carrinho(700, 1880 + math.sin(T0*30)*4, no_carro("shock", ("up", "up"), 0, 1.3, -1, tk)), 1.0, 1.12, 560, 1050
    if n == "correndo":
        x = 1500 - 950*ease(u/.75); rot = -16*(1 - ease((u-.7)/.35)) if u > .1 else -16
        ln = ''.join(f'<path d="M{x+230+j*30:.0f} {1000+j*130} h300" stroke="#fff" stroke-width="16" stroke-linecap="round"/>' for j in range(6)) if u < .9 else ''
        po = ''.join(f'<circle cx="{x+130+j*70:.0f}" cy="{1800-j%2*40}" r="{46-j*6}" fill="#fff" stroke="{INK}" stroke-width="5"/>' for j in range(4)) if .2 < u < 1.3 else ''
        return mercado() + ln + P(C.cida("shock", 0, bl, ("up", "fist"), -1)[0], x, 1810 - abs(math.sin(u*14))*34*(u < .7), 1.8, rot) + po, 1.0, 1.12, 540, 1000
    if n == "buscar":
        co = ''.join(f'<g transform="translate({560+j*120},{900-((u*.6+j/4)%1)*420:.0f}) scale(.9)" opacity="{1-((u*.6+j/4)%1):.2f}"><path d="M0 30 C-60 -20 -30 -60 0 -28 C30 -60 60 -20 0 30 Z" fill="#ff4f7b" stroke="{INK}" stroke-width="5"/></g>' for j in range(4))
        return mercado() + P(C.cida("happy", tk, bl, ("hips", "wave"), 1)[0], 250, 1850 + bob, 1.7) + carrinho(760, 1890, no_carro("happy", ("up", "up"), -pl*26, 1.3, -1)) + co, 1.0, 1.14, 560, 1030
    if n == "leite":
        g, hh = C.cida("happy", tk, bl, ("hips", "up"), 0); g += f'<g transform="translate({hh[1][0]:.0f},{hh[1][1]-40:.0f}) rotate({math.sin(u*9)*6:.1f})">{leite(.95*max(.05, pop(u, .02, .2)))}</g>'
        x = 430 if u < 1.35 else 430 - 900*ease((u-1.35)/.8)
        return mercado() + carrinho(840, 1890, no_carro("happy" if u < .55 else "shock" if u < 1.3 else "sad", ("up", "up") if u < .9 else ("down", "down"), 0, 1.3, -1)) + P(g, x, 1870 - pl*10, 1.95), 1.0, 1.1, 520, 1000
    if n == "dinheiro":
        g, hh = C.cida("happy", 0, bl, ("down", "up"), -1); g += f'<g transform="translate({hh[1][0]:.0f},{hh[1][1]-40:.0f})">{leite(.8)}</g>'
        return mercado() + P(g, 250 - 230*p, 1600 - pl*18, .95) + carrinho(640, 1890, no_carro("sad", ("down", "point" if u < .0 else "down"), 0, 1.3, -1, tk)), 1.0, 1.2, 600, 1120
    if n == "bordao": return R(-400, -400, 1900, 2800, "#58c9a8", 0, 0) + f'<circle cx="540" cy="900" r="640" fill="#74dcbd"/>' + P(nico("sad", tk, bl, ("down", "down"), 0, **PROMO), 540, 2260 + bob, 2.75), 1.0, 1.1, 540, 900
    if n == "fim":
        v = C.valdir("smug", tk, bl, ("hips", "wave" if u > .6 else "hips"), 1)[0]; x = -200 + 440*ease(u/.5)
        return mercado(0, False) + carrinho(750, 1890, no_carro("sad" if u < .7 else "angry", ("down", "down"), 0, 1.3, -1)) + P(v, x, 1870 + bob, 1.7), 1.0, 1.07, 540, 1020
    raise KeyError(n)
