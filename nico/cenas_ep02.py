"""Cenas do ep. 02. cena(L, u, T0, tk, h) -> (svg, zoom0, zoom1, cx, cy); h traz P, ease, pop do render."""
import math, random
import chars as C, escola as E
from cenarios import R, T, sala, cozinha, INK
TOTAL, FIM, LEAD, MIN, CORTE = 61.5, 3.0, .10, (1.1, 1.3), 2.4   # MIN: primeiros 6 s, resto
SOM = {"whoosh": ("escola", "corri", "medaisso", "casa", "copia"), "moeda": ("venda", "duas", "paguei", "pagou"), "ding": ("mural", "cida2"), "flash": ("selfie", "pagou")}
TOPO = [(1, 3, [("MINHA IRMÃ COBROU", 300, 92, "#fff"), ("INGRESSO", 430, 140, "#ffe14d")]), (28, 28, [("ERA SÓ GUARDAR,", 330, 100, "#fff"), ("MÃE.", 455, 130, "#ffe14d")])]
PERGUNTA = [("O QUE VOCÊ FARIA", 300, 98, "#fff"), ("COM A BIA?", 430, 136, "#ffe14d"), ("COMENTA AÍ", 560, 88, "#fff")]
def raios(u, a, b, cx=540, cy=900):
    return R(-400, -400, 1900, 2800, a, 0, 0) + ''.join(f'<path d="M{cx} {cy} L{cx+1900*math.cos(k+u*.6):.0f} {cy+1900*math.sin(k+u*.6):.0f} L{cx+1900*math.cos(k+.16+u*.6):.0f} {cy+1900*math.sin(k+.16+u*.6):.0f} Z" fill="{b}"/>' for k in [i*.4 for i in range(16)])
def moedas(u, x=540, y=1250, n=9):
    r = random.Random(4); s = ""
    for i in range(n):
        vx, vy, t = r.uniform(-520, 520), r.uniform(900, 1500), (u + i*.13) % 1.1
        s += f'<g transform="translate({x+vx*t:.0f},{y-vy*t+1500*t*t:.0f}) scale({abs(math.cos(t*9+i))*.8+.2:.2f},1)">{E.moeda()}</g>'
    return s
def cena(L, u, T0, tk, h):
    P, ease, pop = h["P"], h["ease"], h["pop"]; n = L["cena"]; dur = L["t1"] - L["t0"]; p = u/dur
    bl = ((T0 + 1.3) % 2.7) < .12; bob = math.sin(T0*7)*5; sh = math.sin(T0*42)*7; pl = abs(math.sin(T0*9))
    nic = lambda ex, arms=("down", "down"), look=0, t=True: C.nico(ex, tk if t else 0, bl, arms, look)[0]
    fila = lambda y=2090, s=1.25, ex="happy": ''.join(P(E.aluno(ex, .7 if (i + int(T0*5)) % 2 else 0, False, ("up" if (i+int(T0*4)) % 2 else "wave", "up"), 0, i)[0], x, y - abs(math.sin(T0*9+i*1.3))*34, s) for i, x in enumerate((120, 410, 700, 970)))
    if n == "venda":
        b = abs(math.sin(u*9)); g, hh = C.bia("happy", max(tk, .3), False, ("up" if b > .5 else "fist", "hold"), 0, False)
        g += f'<g transform="translate({hh[1][0]:.0f},{hh[1][1]:.0f}) rotate(8) scale(.34)">{E.foto(1)}</g>'
        return E.patio() + P(g, 540, 1660 + bob, 2.0) + f'<g transform="translate(0,{b*10:.0f})">{E.mesa()}{E.caixinha(850, 1332)}</g>' + moedas(u + .35) + fila(2330, 1.3), 1.05, 1.22, 540, 1080
    if n in ("foto", "pior"):
        t = 1 if n == "foto" else 1 - .22*ease((p-.25)/.5) + .03*math.sin(u*25)
        mao = C.limb(760, 1900, 700, 1330, 70, C.SKIN["bia"]) + f'<circle cx="694" cy="1300" r="58" fill="{C.SKIN["bia"]}" stroke="{INK}" stroke-width="8"/>'
        s = raios(u, "#ff8fbd", "#ff6fa8") if n == "foto" else raios(u, "#6f5bd6", "#5a47bd")
        return s + f'<g transform="translate({540+sh*.6:.0f},980) rotate({math.sin(u*5)*4:.1f}) scale({1.45*max(.4, pop(u, -.12)):.3f})">{E.foto(t)}</g>' + mao, 1.0, 1.25 if n == "foto" else 1.5, 540, 960
    if n == "escola":
        x = -200 + 1180*ease(u/.5); rot = -44*ease((u-.4)/.25); y = 1760 - 120*math.sin(math.pi*min(1, max(0, (u-.4)/.35)))
        ln = ''.join(f'<path d="M{x-330-j*30:.0f} {1050+j*130} h-260" stroke="#fff" stroke-width="16" stroke-linecap="round"/>' for j in range(5)) if u < .55 else ''
        st = ''.join(f'<path d="M0 -34 L10 -10 L34 0 L10 10 L0 34 L-10 10 L-34 0 L-10 -10 Z" transform="translate({x-330+i*120:.0f},{1120+40*math.sin(u*9+i):.0f})" fill="#ffd23f" stroke="{INK}" stroke-width="5"/>' for i in range(3)) if u > .7 else ''
        return E.patio() + ln + P(nic("shock", ("up", "up"), 1), x, y, 1.65, rot) + st, 1.0, 1.15, 540, 1050
    if n == "selfie":
        fl = max(0, 1 - ((u*1.6) % 1)*4); g, hh = E.aluno("happy", .5, bl, ("hips", "point"), 0, 1); hx, hy = hh[1]
        g += R(hx-32, hy-90, 64, 116, "#22222a", 12, 5) + f'<circle cx="{hx}" cy="{hy-66}" r="9" fill="#fff"/>'
        b, _ = C.bia("smug", tk, bl, ("hips", "hold"), 0, False)
        return E.patio() + P(b, 870, 1700 + bob, 1.75) + P(g, 230, 1790 - pl*18, 1.7) + f'<g transform="translate(560,1360) rotate(-6) scale(.58)">{E.foto(1, "R$ 5")}</g><rect x="-400" y="-400" width="1900" height="2800" fill="#fff" opacity="{fl*.75:.2f}"/>', 1.05, 1.22, 560, 1000
    if n == "duas":
        g, hh = E.aluno("happy", max(tk, .2), bl, ("up", "up"), 0, 3)
        g += ''.join(f'<g transform="translate({a:.0f},{b-30:.0f}) rotate({r+math.sin(u*14)*8:.0f}) scale(.62)">{E.nota()}</g>' for (a, b), r in zip(hh, (-14, 14)))
        return E.patio() + P(E.aluno("happy", 0, bl, ("down", "up"), 0, 0)[0], 130, 1820 - pl*30, 1.5) + P(E.aluno("happy", 0, bl, ("up", "down"), 0, 2)[0], 960, 1820 - pl*24, 1.5) + P(g, 540, 1840 - abs(math.sin(u*10))*45, 1.8), 1.05, 1.2, 540, 950
    if n == "apelido":
        g = E.aluno("happy", max(tk, .35), False, ("hips", "point"), -1, 0)[0]
        return E.corredor(120) + P(nic("angry", ("hips", "hips"), 1, False), 930, 1800, 1.45) + P(g, 270, 1830 - pl*22, 1.85), 1.0, 1.2, 540, 960
    if n in ("revela", "coroa"):
        z = pop(u, .0, .3) if n == "revela" else 1
        s = raios(u, "#ffd54a", "#ffb300") + f'<g transform="translate(540,{960 if n == "revela" else 1080}) rotate({math.sin(u*4)*(5 if n=="revela" else 9):.1f}) scale({(1.55 if n=="revela" else 2.5)*max(.05, z):.3f})">{E.foto(0) if n=="revela" else E.bebe()}</g>'
        if n == "coroa": s += ''.join(f'<path d="M0 -40 L12 -12 L40 0 L12 12 L0 40 L-12 12 L-40 0 L-12 -12 Z" transform="translate({x},{y}) scale({.6+.7*abs(math.sin(u*6+i)):.2f})" fill="#fff" stroke="{INK}" stroke-width="5"/>' for i, (x, y) in enumerate(((230, 560), (860, 520), (180, 900), (910, 860))))
        return (s, 1.0, 1.22, 540, 980) if n == "revela" else (s, 1.0, 1.25, 540, 760)
    if n in ("medaisso", "nafila"):
        g = C.bia("smug" if n == "nafila" else "happy", tk if n == "nafila" else 0, bl or n == "nafila", ("hips" if n == "medaisso" else "point", "hold"))[0]
        s = E.patio() + P(g, 780 if n == "medaisso" else 600, 1660 + bob, 1.85 if n == "medaisso" else 2.05)
        if n == "medaisso": return s + E.mesa() + P(nic("angry", ("fist", "point"), 1), 40 + 260*ease(u/.35) + sh, 1860, 1.75), 1.0, 1.18, 480, 980
        return s + E.mesa() + f'<g transform="translate(200,760) rotate(-6)">{R(-150, -60, 300, 110, "#d8322f", 14)}{T("← FILA", 0, 18, 66)}</g>', 1.05, 1.25, 560, 960
    if n in ("entrei", "professor"):
        if n == "entrei":
            s = E.patio() + ''.join(P(E.aluno("happy", 0, bl, ("down", "down"), 1, i)[0], x, 1690 - abs(math.sin(T0*6+i))*14, 1.3) for i, x in ((1, 1010), (3, 800), (0, 590))) + P(nic("sad", ("hips", "down"), 1), 300, 1800 + bob, 1.7)
            return s, 1.25, 1.0, 440, 1000
        s = E.patio() + P(nic("shock", ("down", "down"), 1), 260, 1800 + bob, 1.6) + P(E.professor("shame", 0, bl, ("down", "wave" if int(u*5) % 2 else "up"), -1)[0], 740, 1800 + bob, 1.8)
        return s, 1.0, 1.25, 660, 960
    if n == "paguei":
        y = 760 + 900*min(1, ((u*1.1) % 1.0))**2; s = raios(u, "#57c265", "#46ad55", 540, 1300) + P(nic("sad", ("down", "hold")), 300, 1900, 1.7)
        return s + f'<g transform="translate(770,{min(y,1330):.0f}) scale({abs(math.cos(u*10))*.8+.2:.2f},1)">{E.moeda(62)}</g><g transform="translate(770,1620) scale(2.1)">{E.caixinha(0, 0)}</g>', 1.0, 1.12, 560, 1080
    if n == "corri":
        g, hh = C.nico("happy", 0, bl, ("fist", "up"), 1); g += f'<g transform="translate({hh[1][0]:.0f},{hh[1][1]-40:.0f}) rotate(14) scale(.36)">{E.foto(0)}</g>'
        ln = ''.join(f'<path d="M{(1300-(u*2100+j*330)%1800):.0f} {850+j*120} h-260" stroke="#fff" stroke-width="14" stroke-linecap="round" opacity=".9"/>' for j in range(7))
        return E.corredor(u*1300) + ln + P(g, 380 + 260*p, 1760 - abs(math.sin(u*13))*60, 1.6, 9 + math.sin(u*13)*4), 1.0, 1.08, 540, 1020
    if n == "rasguei":
        r = random.Random(7); s = E.corredor(300) + P(nic("happy", ("up", "up")), 540, 1800 - pl*20, 1.75)
        for i in range(46):
            x, y0, v = r.uniform(-40, 1120), r.uniform(-900, 700), r.uniform(420, 760)
            s += f'<rect x="-22" y="-16" width="44" height="32" fill="{r.choice(["#fff", "#ffc928", "#8fdcff", "#57c265"])}" stroke="{INK}" stroke-width="4" transform="translate({x+40*math.sin(u*4+i):.0f},{y0+v*u+300:.0f}) rotate({u*300+i*40:.0f})"/>'
        return s, 1.15, 1.0, 540, 940
    if n == "copia":
        g, hh = C.bia("happy", tk, bl, ("hips", "up"), 0, False); hx, hy = hh[1]
        s = E.corredor(60) + P(g, 420, 1800 + bob, 1.95)
        for i in range(5): s += f'<g transform="translate(700,1000) rotate({(-34+i*19)*ease(u/.35):.1f}) translate(0,-240) scale(.62)">{E.foto(0)}</g>'
        return s + f'<circle cx="700" cy="1010" r="42" fill="{C.SKIN["bia"]}" stroke="{INK}" stroke-width="7"/>' + C.limb(700, 1040, 560, 1230, 52, C.SKIN["bia"]), 1.0, 1.15, 560, 980
    if n == "diretora":
        k = ease((u-.35)/.4); s = E.corredor(200) + R(330, 500, 420, 980, "#fff6d8", 0, 14) + T("DIRETORIA", 540, 460, 74, INK) + P(E.diretora("angry", 0, bl, ("hips", "hips"))[0], 540, 1500 + 270*k, 1.25 + .55*k)
        return s + f'<rect x="-400" y="-400" width="1900" height="2800" fill="#1a1030" opacity="{.45*(1-k):.2f}"/>', 1.0, 1.2, 540, 950
    if n == "acabou": return E.corredor(420) + P(nic("smug", ("hips", "point" if u > .5 else "hips"), 1), 460, 1790 + bob, 1.9), 1.05, 1.28, 480, 900
    if n == "olhou":
        g, hh = E.diretora("neutral", 0, bl, ("hips", "hold"), math.sin(u*3)); s = E.corredor(200) + P(g, 470, 1800, 1.9)
        return s + f'<g transform="translate(690,1290) rotate(6) scale(.7)">{E.foto(0)}</g><circle cx="560" cy="1400" r="40" fill="#f0c29c" stroke="{INK}" stroke-width="7"/>', 1.0, 1.45, 500, 880
    if n == "pagou":
        g, hh = E.diretora("happy", .6, False, ("up", "up")); g += ''.join(f'<g transform="translate({a:.0f},{b-30:.0f}) rotate({math.sin(u*14)*10:.0f}) scale(.75)">{q}</g>' for (a, b), q in zip(hh, (E.nota("5", "#c9a6ff"), f'<g transform="scale(.42)">{E.foto(0)}</g>')))
        return raios(u, "#ff8fbd", "#ff6fa8") + P(g, 540, 1830 - abs(math.sin(u*9))*50, 1.85) + moedas(u, 540, 1500), 1.0, 1.18, 540, 940
    if n == "mural":
        s = E.corredor(90) + R(80, 480, 920, 860, "#d9a35c", 10, 22, "#7a4b30") + R(180, 540, 720, 120, "#2f6fb5", 10) + T("ALUNO DESTAQUE", 540, 624, 74)
        s += f'<g transform="translate(540,1000) rotate(-3) scale({1.05*pop(u,.1):.3f})">{E.foto(0)}</g><circle cx="540" cy="735" r="20" fill="#d8322f" stroke="{INK}" stroke-width="6"/>'
        return s + P(nic("shock", ("head", "head"), 0, False), 540, 2240 + bob, 1.6), 1.0, 1.2, 540, 1000
    if n == "casa": return sala(xbox=True) + P(nic("angry", ("fist", "fist"), 1), -250 + 720*ease(u/.45) + sh*.4, 1790 - abs(math.sin(u*12))*22*(u < .6), 1.8), 1.0, 1.2, 500, 980
    if n in ("quem", "trabalho"):
        ca = P(C.cida("neutral", 0, bl, ("hips", "down"), -1)[0], 830, 1700, 1.45)
        return cozinha() + ca + P(nic("angry" if n == "quem" else "shock", ("hips", "point") if n == "quem" else ("head", "head"), 1), 330 + sh*.4, 1830, 1.85), 1.0 if n == "quem" else 1.2, 1.18 if n == "quem" else 1.45, 480 if n == "quem" else 340, 960
    if n in ("cida1", "cida2"):
        g, hh = C.cida("happy" if n == "cida2" else "neutral", tk, bl, ("hips", "wave"), -1)
        g += (f'<g transform="translate({hh[1][0]:.0f},{hh[1][1]-90:.0f}) rotate(6) scale({pop(u,.3)*.9+.05:.2f})">' + R(-95, -120, 190, 230, "#fff", 4, 6) + T("TRABALHO", 0, -80, 30, INK) + T("10", 0, 50, 130, "#d8322f") + '</g>') if n == "cida2" else ''
        return cozinha() + P(g, 410, 1770 + bob, 1.8), 1.0, 1.14, 540, 960
    if n == "bordao": return cozinha() + P(nic("sad", ("down", "head")), 480, 1800 + bob, 1.95), 1.0, 1.22, 490, 930
    if n in ("album", "fim"):
        fim = n == "fim"; g, hh = C.bia("happy" if fim or u > 1 else "smug", tk, bl, ("hold", "hold"), 0, False)
        s = sala(xbox=True) + P(g, 285 if fim else 520, 1790 + bob, 1.9 if not fim else 1.6)
        ab = R(-330, -200, 320, 400, "#fff6d8", 10, 8) + R(10, -200, 320, 400, "#fff6d8", 10, 8) + ''.join(f'<g transform="translate({x},{y}) rotate({r}) scale(.3)">{E.foto(0)}</g>' for x, y, r in ((-245, -100, -5), (-95, -90, 6), (-170, 90, 3), (90, -100, 4), (245, -90, -6), (170, 90, -3)))
        s += f'<g transform="translate({285 if fim else 520},1330) scale({(.74 if fim else 1.15)*max(.05, pop(u, .0 if not fim else -.4)):.3f})">{ab}</g>'
        if fim:
            j, jh = C.jorge("happy", tk, bl, ("down", "fist"), -1); j += f'<g transform="translate({jh[1][0]:.0f},{jh[1][1]-20:.0f}) rotate({math.sin(u*9)*10:.0f}) scale(.8)">{E.nota()}</g>'
            s += P(j, 1500 - 740*ease(u/.7), 1830 - pl*14, 1.55)
        return s, 1.0, 1.08 if fim else 1.18, 540, 980
    raise KeyError(n)
