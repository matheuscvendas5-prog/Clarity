"""Monta o vídeo: python3 render.py pasta_falas saida.mp4 [--folha]"""
import sys, json, math, os, re, wave, subprocess
from multiprocessing import Pool
import numpy as np, cairosvg
import chars as C
from cenarios import *
from importlib import import_module
EP = os.environ.get("EP", "01"); X = import_module(f"cenas_ep{EP}") if EP != "01" else None   # ep. 01 está neste arquivo
W, H, FPS, SR = 1080, 1920, 30, 44100
D = sys.argv[1]; TOTAL, FIM, LEAD, CORTE = (X.TOTAL, X.FIM, X.LEAD, X.CORTE) if X else (70.0, 3.0, .18, 3.05)

def load(i):
    with wave.open(f"{D}/l{i:02d}.wav") as f: return np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768
F = json.load(open(f"{D}/falas.json")); AUD = {}
for L in F:
    a = load(L["id"]); loud = np.where(np.abs(a) > .02)[0]
    a0, a1 = max(0, loud[0] - int(.04*SR)), min(len(a), loud[-1] + int(.08*SR))   # só tira silêncio das pontas, com folga
    AUD[L["id"]] = a[a0:a1]; L["off"] = a0 / SR; L["dur"] = (a1 - a0) / SR
G = F.pop() if F[-1]["cena"] == "fimfala" else None; G_T = .8   # fala por cima da cena final
need = []
for L in F: need.append(max((X.MIN[0] if sum(need) < 6 else X.MIN[1]) if X else 2.0, L["dur"] + LEAD + (.06 if X else .12)) + (getattr(X, "EXTRA", {}).get(L["cena"], 0) if X else 0))
if TOTAL is None: TOTAL = round((sum(need) + FIM)*FPS)/FPS
rest = TOTAL - FIM - sum(need); room = [max(0, 3.0 - n) if not X or sum(need[:i]) > 11 else 0 for i, n in enumerate(need)]
print("fala", round(sum(L["dur"] for L in F), 1), "folga", round(rest, 1)) if __name__ == "__main__" else None
if rest > 0: need = [n + rest * r / sum(room) for n, r in zip(need, room)]
t = 0
for L, n in zip(F, need): L["t0"] = round(t*FPS)/FPS; t += n; L["t1"] = round(t*FPS)/FPS
F[-1]["t1"] = TOTAL - FIM
env = {}
for L in F + ([G] if G else []):
    a = AUD[L["id"]]; h = SR // FPS; e = np.array([np.sqrt((a[k*h:(k+1)*h]**2).mean()) for k in range(len(a)//h)]); env[L["id"]] = np.clip(e / (np.percentile(e, 90) + 1e-6), 0, 1)

def P(g, x, y, s=1.7, rot=0): return f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot:.2f}) scale({s})">{g}</g>'
def ease(v): v = min(1, max(0, v)); return 1 - (1 - v)**3
def pop(u, t0, d=.25):
    v = (u - t0) / d
    return 0 if v <= 0 else 1 if v >= 1 else 1 + 1.6*(v-1)**3 + .6*(v-1)**2

def boca(L, a):
    k = int(a * FPS); e = env[L["id"]]; v = float(e[k]) if 0 <= k < len(e) else 0
    return v if v >= .2 else 0
def cena(L, u, T0):
    """u = segundos desde o início da cena. Devolve (svg, zoom0, zoom1, cx, cy)."""
    n, dur = L["cena"], L["t1"] - L["t0"]; p = u / dur
    k = int((u - LEAD) * FPS); e = env[L["id"]]; tk = float(e[k]) if 0 <= k < len(e) else 0
    if tk < .2: tk = 0
    if X: return X.cena(L, u, T0, tk, globals())
    bl = ((T0 + 1.3) % 2.7) < .12; bob = math.sin(T0 * 7) * 5; sh = math.sin(T0 * 42) * 7
    N = lambda ex, arms=("down", "down"), look=0, talk=True: C.nico(ex, tk if talk else 0, bl, arms, look)
    if n == "hook": return sala() + P(N("shock", ("head", "head"))[0], 470 + sh*.5, 1760 + bob, 1.85), 1.0, 1.18, 500, 960
    if n == "chega":
        x = -250 + 640 * ease(u / .8); g, _ = N("neutral" if u < 1.1 else "shock", ("hold", "down"), 1)
        moch = R(-150, -400, 90, 190, "#ff8c2e", 26)
        return sala() + P(moch + g, x, 1760 - abs(math.sin(u*11))*28*(u < .8), 1.7), 1.0, 1.12, 560, 1000
    if n == "rack":
        s = sala() + f'<g opacity="{.5+.5*math.sin(u*9):.2f}"><rect x="700" y="1296" width="340" height="88" rx="10" fill="none" stroke="#ff3b3b" stroke-width="9" stroke-dasharray="26 16"/></g>' + T("?", 880, 1270 - abs(math.sin(u*6))*30, 170, "#ff3b3b")
        return s, 1.5, 2.0, 870, 1240
    if n in ("recibo", "aponta", "boleto"):
        if n == "recibo":
            g, h = C.jorge("smug", tk, bl, ("down", "wave")); g += recibo(h[1][0], h[1][1] + 10, .95*max(.01, pop(u, .15)))
        elif n == "aponta":
            g, h = C.jorge("happy", tk, bl, ("point", "hips"), -1)
        else:
            g, h = C.jorge("shock" if u < 1 else "smug", 0, bl, ("down", "wave"), 1 if u < 1 else -1); g += recibo(h[1][0], h[1][1]+10, .95, "CONTA DE ÁGUA", "VENCE", "#d8322f")
        s = sala(sofa=True, tvon=False) + P(g, 540 if n == "aponta" else 400, 1900 + bob, 1.75) + sofa_frente()
        if n == "boleto":
            s += P(console(0, 0, 1.1), 790, 1340 + bob, 1)
        return s, 1.0, 1.15, 540, 980
    if n in ("surta", "metade"):
        g, _ = N("shock" if n == "surta" else "angry", ("head", "head") if n == "surta" else ("fist", "fist"))
        rays = ''.join(f'<path d="M540 900 L{540+1700*math.cos(a+u*.5):.0f} {900+1700*math.sin(a+u*.5):.0f} L{540+1700*math.cos(a+.16+u*.5):.0f} {900+1700*math.sin(a+.16+u*.5):.0f} Z" fill="#ffb300"/>' for a in np.arange(0, 6.28, .4))
        cor = "#ff7043" if n == "metade" else "#ffd54a"
        return R(-400, -400, 1900, 2800, cor, 0, 0) + rays + P(g, 540 + sh, 1820 + bob, 2.0), 1.0, 1.22, 540, 900
    if n in ("cida1", "cida2"):
        g, h = C.cida("neutral" if n == "cida1" else "happy", tk, bl, ("hips", "wave" if n == "cida1" else "down"))
        if n == "cida1":
            hx, hy = h[1]; g += f'<g transform="rotate({math.sin(u*6)*9:.1f} {hx} {hy})">' + C.limb(hx, hy, hx + 14, hy - 120, 9, "#c98a4b") + f'<ellipse cx="{hx+16}" cy="{hy-140}" rx="24" ry="32" fill="#c98a4b" stroke="{INK}" stroke-width="6"/></g>'
        x = 500 if n == "cida1" else 1150 - 640*ease(u/1.0)
        v = ''.join(f'<ellipse cx="{860+k*40}" cy="{880-((u*90+k*60)%200)}" rx="16" ry="26" fill="#fff" opacity=".5"/>' for k in range(3))
        return cozinha() + v + P(g, x, 1760 + bob, 1.75), 1.0, 1.14, 540, 980
    if n == "quem": return sala() + P(N("angry", ("hips", "hips"), math.sin(u*2))[0], 470, 1760 + bob, 1.8), 1.15, 1.3, 470, 880
    if n == "corre":
        g, _ = N("angry", ("fist", "hold"), 1, False); y = 1700 - abs(math.sin(u*13))*55
        ln = ''.join(f'<path d="M{(1200-(u*1900+j*330)%1700):.0f} {900+j*105} h-230" stroke="#fff" stroke-width="14" stroke-linecap="round" opacity=".85"/>' for j in range(7))
        return rua(u*1100) + ln + P(g, 380 + 260*p, y, 1.55, 8 + math.sin(u*13)*4), 1.0, 1.08, 540, 1000
    if n == "bate":
        b = abs(math.sin(u*10)); g, _ = N("shock", ("down", "up" if b > .5 else "fist"))
        s = portao() + P(g, 430, 1800, 1.55)
        for j in range(3): s += f'<g opacity="{b:.2f}">' + T("TOC", 760 + j*70, 640 - j*120 + 260, 84, "#ff3b3b") + '</g>'
        return s, 1.0, 1.12, 560, 1000
    if n == "revendi": return portao() + P(C.valdir("smug", tk, bl, ("hips", "hips"), math.sin(u*1.5))[0], 560, 1780 + bob, 1.75) + grade(), 1.0, 1.2, 560, 900
    if n == "meiofio":
        s = rua() + P(C.nico("sad", 0, bl, ("hold", "hold"))[0], 540, 1830 + math.sin(T0*3)*5, 1.6) + R(-600, 1490, 2400, 90, "#c9c3b9", 0) + R(-600, 1575, 2400, 800, "#5d606e", 0)
        for sd in (-1, 1): s += C.limb(540 + sd*60, 1500, 540 + sd*85, 1650, 62, C.SKIN["nico"]) + R(540 + sd*95 - 65, 1640, 130, 66, "#e04848", 28)
        y = (u*260) % 260; s += f'<path d="M598 {1035+y:.0f} q-16 30 0 38 q16 -8 0 -38" fill="#4db8ff" stroke="{INK}" stroke-width="4"/>'
        return s, 1.18, 1.0, 540, 1100
    if n in ("bia1", "posta"):
        x = 1250 - 700*ease(u/.45) if n == "bia1" else 540
        s = rua() + P(C.bia("smug" if n == "bia1" else "happy", tk, bl, ("hips" if n == "bia1" else "hold", "hold"))[0], x, 1780 + bob, 2.05)
        if n == "posta":
            for j in range(4):
                v = (u*.8 + j*.25) % 1; s += f'<g opacity="{1-v:.2f}">' + P(R(-46, -34, 92, 60, "#5fe36a", 18, 6) + '<path d="M-20 -4 H20" stroke="#fff" stroke-width="9"/>', 700 + j*70, 1050 - v*620, 1) + '</g>'
        return s, 1.0, 1.15, 540, 1000
    if n in ("video", "estante"):
        if n == "video":
            m = '<g transform="translate(-60,60) scale(.82)">' + sala(tvon=False) + '</g>'
            gj, h = C.jorge("happy", 0, bl, ("down", "point")); gv, _ = C.valdir("happy", abs(math.sin(u*12)), bl, ("hold", "down"))
            m += P(gj, 210, 1330 + bob, 1.2) + P(gv, 620, 1330 - bob, 1.2) + P(console(0, 0, .9), 430 + 60*p, 880, 1) + T("HA HA HA", 610, 440 + bob*2, 72, "#fff")
            z = (1.0, 1.12, 540, 960)
        else:
            m = R(-50, -50, 950, 1600, "#e8b7a0", 0, 0) + ''.join(R(90, y, 640, 34, "#8a4b2a", 4) for y in (520, 860, 1200)) + R(70, 220, 34, 1010, "#8a4b2a", 4) + R(716, 220, 34, 1010, "#8a4b2a", 4)
            m += ''.join(R(130 + j*62, 330 + (j % 3)*20, 52, 190 - (j % 3)*20, c, 4) for j, c in enumerate(("#e35d4f", "#3f9e8f", "#ffd166", "#6f5bd6"))) + f'<ellipse cx="560" cy="470" rx="60" ry="50" fill="#58b368" stroke="{INK}" stroke-width="7"/>'
            m += R(480, 1080, 130, 120, "#ffd166", 10) + console(400, 790, 1.15)
            r = 190 + 14*math.sin(u*9); m += f'<circle cx="400" cy="785" r="{r:.0f}" fill="none" stroke="#ff2d2d" stroke-width="{18*pop(u,.3):.1f}"/>'
            z = (1.0, 1.4, 530, 990)
        m += (f'<circle cx="70" cy="110" r="17" fill="#ff2d2d"/>' if u % 1 < .6 else '') + T("REC", 100, 126, 46, "#fff", "start")
        return (celular(m), *z)
    if n == "explode":
        msgs = [("Bia", "olhem esse vídeo", "#d9fdd3"), ("Dona Neide", "QUE VERGONHA, VALDIR", "#fff"), ("Zé da Padaria", "devolve pro menino!", "#fff"), ("Tia Lu", "tá na estante kkkkk", "#fff"), ("Síndico", "Valdir, explica isso", "#fff"), ("Marlene", "eu vi tudo hein", "#fff"), ("Dona Neide", "DEVOLVE!!!", "#fff")]
        m = ""
        for j, (q, tx, c) in enumerate(msgs):
            z = pop(u, .05 + j*.24)
            if z > 0: m += f'<g transform="translate({40 if j else 230},{190+j*172}) scale({z:.3f})">' + R(0, 0, 560, 148, c, 26, 5) + T(q, 28, 50, 32, "#0a8f6a", "start") + T(tx, 28, 108, 38, INK, "start", 700) + '</g>'
        m = m + R(-10, -10, 840, 170, "#0a7d62", 0, 0) + T("Grupo do Bairro", 60, 126, 54, "#fff", "start")
        z = pop(u, .3); c = min(47, int(u*30)); m += f'<g transform="translate(720,110) scale({z:.3f})"><circle r="56" fill="#ff2d2d"/>{T("+"+str(c), 0, 16, 44)}</g>'
        return celular(m), 1.0, 1.1, 540 + 0, 960
    if n in ("depois", "devolve"):
        g, h = C.valdir("shame", tk if n == "devolve" else 0, bl, ("hold", "hold"), -1); g += console(0, -300, .85)
        dx = 0 if n == "depois" else -90*ease(u/1.0); s = portao()
        if n == "devolve": s += P(C.nico("angry" if u < 1.2 else "happy", 0, bl, ("hips", "down"), 1)[0], 190, 1800 + bob, 1.45)
        s += P(g, (560 if n == "depois" else 800) + dx, 1780 + bob, 1.6)
        return (s, 1.0, 1.2, 560, 960) if n == "depois" else (s, 1.0, 1.12, 540, 980)
    if n in ("abraca", "bordao"):
        g, _ = N("happy" if n == "abraca" else "smug", ("hug", "hug") if n == "abraca" else ("hold", "point")); g += console(0, -290, .8)
        for sd in (-1, 1):
            if n == "abraca" or sd < 0: g += f'<circle cx="{sd*76}" cy="-290" r="24" fill="{C.SKIN["nico"]}" stroke="{INK}" stroke-width="6"/>'
        s = sala() + P(g, 480, 1770 + bob, 1.85, math.sin(T0*4)*2)
        if n == "abraca":
            for j in range(6):
                v = (u*.55 + j/6) % 1; s += f'<g transform="translate({160+j*150},{1250-v*900:.0f}) scale({.8+.5*(j%2)})" opacity="{1-v:.2f}"><path d="M0 30 C-60 -20 -30 -60 0 -28 C30 -60 60 -20 0 30 Z" fill="#ff4f7b" stroke="{INK}" stroke-width="5"/></g>'
        return s, 1.0, 1.2, 500, 920
    raise KeyError(n)

def txt(t, x, y, s, f="#fff", o=16):
    a = f'x="{x}" y="{y}" font-family="Inter" font-weight="900" font-size="{s}" text-anchor="middle"'
    return f'<text {a} fill="#000" stroke="#000" stroke-width="{o}" stroke-linejoin="round">{t}</text><text {a} fill="{f}">{t}</text>'

import cairocffi
_cx = cairocffi.Context(cairocffi.ImageSurface(cairocffi.FORMAT_A8, 8, 8)); _cx.select_font_face("Inter", cairocffi.FONT_SLANT_NORMAL, cairocffi.FONT_WEIGHT_BOLD)
def largura(t, s): _cx.set_font_size(100); return _cx.text_extents(t)[4] * s / 100
def legenda(L, u):
    """Uma palavra por vez, grande, no centro inferior."""
    a = u - LEAD + L["off"]; cur = None
    for i, w in enumerate(L["words"]):
        fim = L["words"][i+1]["s"] if i+1 < len(L["words"]) else w["e"] + .45
        if w["s"] - .03 <= a < fim - .03: cur = (w, a - w["s"])
    if not cur: return ""
    if X and getattr(X, "GRUPO", 0):    # até 3 palavras na tela, a falada em destaque
        gr, g = [], []
        for w in L["words"]:
            if g and (len(g) == 3 or len(" ".join(y["w"] for y in g + [w])) > 15 or g[-1]["w"][-1] in ".,!?"): gr.append(g); g = []
            g.append(w)
        g = next(q for q in gr + [g] if cur[0] in q); lim = lambda t: re.sub(r"[.,…]", "", t).upper(); cor = "#ffe14d" if L["who"] == "nico" else "#7cf0ff"
        ps = [lim(w["w"]) for w in g]; s = min(118, int(930/largura(" ".join(ps), 1))); esp = largura("A A", s) - 2*largura("A", s); tot = sum(largura(q, s) for q in ps) + esp*(len(ps)-1); px = -tot/2; fundo = frente = ""
        for w, q in zip(g, ps):
            lw = largura(q, s); at = f'x="{px+lw/2:.1f}" y="0" font-family="Inter" font-weight="900" font-size="{s}" text-anchor="middle"'; px += lw + esp
            fundo += f'<text {at} fill="#000" stroke="#000" stroke-width="22" stroke-linejoin="round">{q}</text>'; frente += f'<text {at} fill="{cor if w is cur[0] else "#fff"}">{q}</text>'
        return f'<g transform="translate(540,1470)">{fundo}{frente}</g>'
    w, d = cur; t = re.sub(r"[.,…]", "", w["w"]).upper(); s = 130 if len(t) <= 9 else 112; z = .85 + .15*ease((d+.03)/.1)
    return f'<g transform="translate(540,1470) scale({z:.3f})">{txt(t, 0, 0, s, "#ffe14d" if L["who"]=="nico" else "#7cf0ff", 22)}</g>'

def frame(fi):
    T0 = fi / FPS
    if X and T0 >= TOTAL - FIM:      # pergunta por cima da última piada, sem tela separada
        u = T0 - (TOTAL - FIM); L = dict(id=F[-1]["id"], cena="fim", t0=TOTAL-FIM, t1=TOTAL)
        s, z0, z1, cx, cy = X.cena(L, u, T0, boca(G, u - G_T) if G else 0, globals()); z = z0 + (z1-z0)*u/FIM
        g = f'<g transform="translate(540,960) scale({z:.4f}) translate({-cx},{-cy})">{s}</g>'
        for i, (t, y, sz, c) in enumerate(X.PERGUNTA): g += f'<g transform="translate(540,{y}) scale({max(.01, pop(u, .1+i*.22)):.3f})">{txt(t, 0, 0, sz, c, 22)}</g>'
        if G: g += legenda(G, u - G_T + LEAD)
    elif T0 >= TOTAL - FIM:
        u = T0 - (TOTAL - FIM); z = max(.01, pop(u, 0))
        g = R(-10, -10, 1100, 1940, "#2f7fe0", 0, 0) + ''.join(f'<circle cx="{(x+u*60)%1300-110:.0f}" cy="{y}" r="50" fill="#3f8df0"/>' for x in range(0, 1300, 260) for y in range(100, 1900, 260))
        g += P(C.nico("smug" if u < 1.6 else "happy", 0, ((T0 + 1.3) % 2.7) < .12, ("down", "wave" if int(u*5) % 2 else "up"))[0], 540, 1700 + math.sin(u*7)*6, 1.35)
        g += f'<g transform="translate(540,430) scale({z:.3f})">{txt("VOCÊ PERDOAVA", 0, 0, 108, "#ffe14d", 22)}{txt("SEU PAI?", 0, 125, 130, "#ffe14d", 22)}</g><g transform="translate(540,760) scale({max(.01, pop(u,.5)):.3f})">{txt("COMENTA AÍ", 0, 0, 92, "#fff", 20)}</g>'
    else:
        L = next(l for l in F if l["t0"] <= T0 < l["t1"] - 1e-6 or l is F[-1]); u = T0 - L["t0"]; dur = L["t1"] - L["t0"]
        s, z0, z1, cx, cy = cena(L, u, T0); p = u / dur; z = z0 + (z1 - z0)*p
        if dur > CORTE and p > .5: z *= 1.2; cy -= 90         # corte de câmera no meio das falas longas
        cx = min(max(cx, 540/z - 250), 1080 + 250 - 540/z)
        g = f'<g transform="translate(540,960) scale({z:.4f}) translate({-cx},{-cy})">{s}</g>' + legenda(L, u)
        if L["cena"] == "hook" and not X: g += f'<g transform="translate(540,330) scale({1+.02*math.sin(u*8):.3f})">{txt("MEU PAI VENDEU", 0, 0, 104, "#fff", 22)}{txt("MEU XBOX", 0, 130, 140, "#ffe14d", 24)}</g>'
        if X:
            for c0, c1, linhas in X.TOPO:
                if c0 <= L["id"] <= c1: g += ''.join(f'<g transform="translate(540,{y})">{txt(t, 0, 0, sz, c, 22)}</g>' for t, y, sz, c in linhas)
        elif L["cena"] == "bordao": g += f'<g transform="translate(540,330) scale({max(.01,pop(u,.1)):.3f})">{txt("ERA SÓ GUARDAR,", 0, 0, 100, "#fff", 22)}{txt("MÃE.", 0, 125, 130, "#ffe14d", 22)}</g>'
    return cairosvg.svg2png(bytestring=f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{g}</svg>'.encode())

def audio(path):
    x = np.zeros(int(TOTAL*SR), np.float32); rng = np.random.default_rng(1)
    def add(a, t, g=1.0):
        i = int(t*SR); a = a[:max(0, len(x)-i)]; x[i:i+len(a)] += a*g
    tt = lambda d: np.arange(int(d*SR))/SR
    ding = lambda f, d=.18: np.sin(2*np.pi*f*tt(d))*np.exp(-tt(d)*22)
    toc = lambda: (np.sin(2*np.pi*170*tt(.12)) + .4*rng.standard_normal(len(tt(.12))))*np.exp(-tt(.12)*45)
    def whoosh(d=.3):
        n = rng.standard_normal(int(d*SR)); n = np.convolve(n, np.ones(18)/18, "same"); return n*np.sin(np.pi*np.linspace(0, 1, len(n)))**2
    for L in F:
        a = AUD[L["id"]]; add(a * (.16 / (np.sqrt((a**2).mean()) + 1e-6)), L["t0"] + LEAD); s = L["t0"]
        if X:
            if L["cena"] in X.SOM["whoosh"]: add(whoosh(), s, .5)
            if L["cena"] in X.SOM["moeda"]: [add(ding(1500+j*260, .16), s + .12 + j*.13, .09) for j in range(3)]
            if L["cena"] in X.SOM["ding"]: add(ding(900), s + .3, .12)
            if L["cena"] in X.SOM["flash"]: add(whoosh(.09), s + .02, .7)
            continue
        if L["cena"] in ("chega", "corre", "bia1", "metade", "surta", "cida2"): add(whoosh(), s, .5)
        if L["cena"] == "bate": [add(toc(), s + LEAD + L["dur"] + .1 + j*.17, .3) for j in range(3)]
        if L["cena"] == "explode": [add(ding(1100 + 120*(j % 3)), s + .05 + j*.24, .10) for j in range(7)]
        if L["cena"] in ("posta", "recibo", "estante"): add(ding(900), s + .3, .12)
    if G: a = AUD[G["id"]]; add(a * (.16 / (np.sqrt((a**2).mean()) + 1e-6)), TOTAL - FIM + G_T)
    add(ding(700, .3), TOTAL-FIM, .14); add(ding(1050, .3), TOTAL-FIM+.12, .14)
    x = np.clip(x, -1, 1)
    with wave.open(path, "wb") as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((x*32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    from PIL import Image; import io, time
    if "--folha" in sys.argv:
        ts = [L["t0"] + (L["t1"]-L["t0"])*.55 for L in F] + [TOTAL-1.2]
        with Pool(4) as p: im = p.map(frame, [int(t*FPS) for t in ts])
        S = Image.new("RGB", (10*240, 3*427))
        for i, b in enumerate(im): S.paste(Image.open(io.BytesIO(b)).convert("RGB").resize((240, 427)), (i % 10*240, i//10*427))
        S.save(sys.argv[2]); print([(L["cena"], round(L["t1"]-L["t0"], 2)) for L in F]); sys.exit()
    audio(f"{D}/mix.wav"); t0 = time.time()
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "png", "-i", "-", "-i", f"{D}/mix.wav", "-af", "loudnorm=I=-14:TP=-1.5", "-ar", "44100",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", str(TOTAL), "-movflags", "+faststart", sys.argv[2]], stdin=subprocess.PIPE)
    with Pool(4) as p:
        for i, b in enumerate(p.imap(frame, range(int(TOTAL*FPS)), chunksize=8)):
            ff.stdin.write(b)
            if i % 300 == 0: print(i, round(time.time()-t0), "s", flush=True)
    ff.stdin.close(); ff.wait(); print("FIM", round(time.time()-t0), "s")
