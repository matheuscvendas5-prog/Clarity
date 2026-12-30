"""Personagens fixos do canal (Nico, Dona Cida, Seu Jorge, Bia, Seu Valdir) em SVG.
Cada função devolve um <g> com origem nos pés (0,0) e altura ~640px."""
import math

INK = "#2a2230"
SKIN = {"nico": "#e8b48a", "cida": "#d9a27a", "jorge": "#c98d62", "bia": "#e8b48a", "valdir": "#f0c29c"}
OW = 7  # espessura do contorno


def limb(x1, y1, x2, y2, w, col):
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{INK}" stroke-width="{w+OW*2}" stroke-linecap="round"/>'
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>')


def arm(sx, sy, pose, side, sleeve, skin, length=170, w=34, sleeve_len=0.45):
    """side=-1 esquerda da tela, +1 direita. pose define cotovelo e mão relativos ao ombro."""
    L = length / 170.0
    P = {  # (cotovelo, mão) em unidades para o lado 'side'
        "down":  ((14, 88), (22, 172)),
        "out":   ((70, 60), (130, 110)),
        "up":    ((50, -80), (70, -165)),
        "point": ((85, -10), (170, -30)),
        "hold":  ((40, 92), (-15, 70)),
        "hips":  ((72, 70), (28, 150)),
        "head":  ((90, -55), (35, -140)),
        "hug":   ((30, 95), (-70, 80)),
        "wave":  ((80, -20), (110, -110)),
        "fist":  ((60, -40), (40, -125)),
    }[pose]
    (ex, ey), (hx, hy) = P
    ex, ey = sx + side * ex * L, sy + ey * L
    hx, hy = sx + side * hx * L, sy + hy * L
    s = limb(sx, sy, ex, ey, w, skin) + limb(ex, ey, hx, hy, w, skin)
    if sleeve:
        mx, my = sx + (ex - sx) * sleeve_len * 2, sy + (ey - sy) * sleeve_len * 2
        s += limb(sx, sy, mx, my, w + 12, sleeve)
    s += f'<circle cx="{hx}" cy="{hy}" r="{w*0.72}" fill="{skin}" stroke="{INK}" stroke-width="{OW-1}"/>'
    return s, (hx, hy)


def face(cx, cy, r, expr="neutral", talk=0.0, blink=False, lashes=False, look=0):
    """talk: 0 fechada .. 1 aberta."""
    ex, ey, er = r * 0.38, cy - r * 0.08, r * 0.2
    s = ""
    for sd in (-1, 1):
        x = cx + sd * ex
        if blink or expr in ("happy",):
            s += f'<path d="M{x-er} {ey} Q{x} {ey-er*0.9} {x+er} {ey}" fill="none" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>'
        else:
            ry = er * (1.35 if expr == "shock" else 1.1)
            rx = er * (1.05 if expr == "shock" else 0.85)
            pr = er * (0.38 if expr == "shock" else 0.5)
            s += f'<ellipse cx="{x}" cy="{ey}" rx="{rx}" ry="{ry}" fill="#fff" stroke="{INK}" stroke-width="5"/>'
            s += f'<circle cx="{x+look*er*0.4}" cy="{ey+er*0.15}" r="{pr}" fill="{INK}"/>'
            s += f'<circle cx="{x+look*er*0.4+pr*0.35}" cy="{ey-pr*0.1}" r="{pr*0.3}" fill="#fff"/>'
            if expr in ("sad", "shame"):
                s += f'<path d="M{x-rx-2} {ey-ry*0.35} L{x+rx+2} {ey-ry*0.35}" stroke="{INK}" stroke-width="5"/>'
        if lashes and not blink:
            s += f'<path d="M{x+sd*er*0.6} {ey-er*1.0} l{sd*12} -10" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>'
        # sobrancelhas
        by = ey - er * 1.75
        tilt = {"neutral": 0, "happy": -4, "shock": -10, "angry": 14, "sad": -12, "smug": 6, "shame": -10}[expr]
        x1, x2 = x - er * 1.0, x + er * 1.0
        y_in, y_out = by + (tilt if sd == -1 else tilt), by
        if sd == -1:
            s += f'<path d="M{x1} {by} L{x2} {by+tilt}" stroke="{INK}" stroke-width="8" stroke-linecap="round"/>'
        else:
            s += f'<path d="M{x1} {by+tilt} L{x2} {by}" stroke="{INK}" stroke-width="8" stroke-linecap="round"/>'
    # boca
    my = cy + r * 0.45
    mw = r * 0.32
    o = max(talk, {"shock": 0.9, "angry": 0.5}.get(expr, 0))
    if o > 0.15:
        h = r * 0.32 * o
        s += (f'<path d="M{cx-mw} {my-h*0.2} Q{cx} {my-h*0.45} {cx+mw} {my-h*0.2} Q{cx+mw*0.7} {my+h} {cx} {my+h} '
              f'Q{cx-mw*0.7} {my+h} {cx-mw} {my-h*0.2} Z" fill="#7a2a33" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>')
        s += f'<ellipse cx="{cx}" cy="{my+h*0.65}" rx="{mw*0.45}" ry="{h*0.25}" fill="#e0707a"/>'
    else:
        if expr in ("happy", "smug"):
            s += f'<path d="M{cx-mw} {my-6} Q{cx} {my+r*0.25} {cx+mw} {my-6}" fill="none" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>'
        elif expr in ("sad", "shame"):
            s += f'<path d="M{cx-mw*0.8} {my+10} Q{cx} {my-r*0.12} {cx+mw*0.8} {my+10}" fill="none" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>'
        else:
            s += f'<path d="M{cx-mw*0.7} {my} Q{cx} {my+8} {cx+mw*0.7} {my}" fill="none" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>'
    if expr == "shame":
        for sd in (-1, 1):
            s += f'<ellipse cx="{cx+sd*r*0.55}" cy="{cy+r*0.25}" rx="{r*0.2}" ry="{r*0.1}" fill="#ff5a5a" opacity="0.55"/>'
    elif expr in ("happy",):
        for sd in (-1, 1):
            s += f'<ellipse cx="{cx+sd*r*0.55}" cy="{cy+r*0.25}" rx="{r*0.16}" ry="{r*0.08}" fill="#ff8a8a" opacity="0.5"/>'
    return s


def head_base(cx, cy, r, skin):
    s = ""
    for sd in (-1, 1):
        s += f'<ellipse cx="{cx+sd*r*0.92}" cy="{cy+r*0.08}" rx="{r*0.17}" ry="{r*0.22}" fill="{skin}" stroke="{INK}" stroke-width="{OW-1}"/>'
    s += f'<ellipse cx="{cx}" cy="{cy}" rx="{r*0.92}" ry="{r}" fill="{skin}" stroke="{INK}" stroke-width="{OW}"/>'
    s += f'<path d="M{cx-6} {cy+r*0.12} Q{cx} {cy+r*0.28} {cx+8} {cy+r*0.2}" fill="none" stroke="{INK}" stroke-width="5" stroke-linecap="round" opacity="0.7"/>'
    return s


def legs(hip_y, gap, lower_col, short_y, skin, shoe, foot_y=0, w=40, shoe_kind="sneaker"):
    s = ""
    for sd in (-1, 1):
        x = sd * gap
        if short_y is not None:
            s += limb(x, hip_y, x, foot_y - 30, w, skin)
        else:
            s += limb(x, hip_y, x, foot_y - 30, w + 8, lower_col)
        if shoe_kind == "flipflop":
            s += f'<ellipse cx="{x+sd*14}" cy="{foot_y-8}" rx="42" ry="12" fill="{shoe}" stroke="{INK}" stroke-width="{OW-1}"/>'
            s += f'<ellipse cx="{x+sd*12}" cy="{foot_y-20}" rx="26" ry="14" fill="{skin}" stroke="{INK}" stroke-width="{OW-2}"/>'
            s += f'<path d="M{x+sd*4} {foot_y-30} L{x+sd*14} {foot_y-12}" stroke="{shoe}" stroke-width="8"/>'
        else:
            bx = x + sd * 12
            s += f'<rect x="{bx-42}" y="{foot_y-40}" width="84" height="40" rx="18" fill="{shoe}" stroke="{INK}" stroke-width="{OW-1}"/>'
            s += f'<rect x="{bx-40}" y="{foot_y-13}" width="80" height="9" rx="4" fill="#ffffff"/>'
    if short_y is not None:
        s += (f'<path d="M{-gap-36} {hip_y-30} L{gap+36} {hip_y-30} L{gap+40} {short_y} L{6} {short_y} L0 {hip_y+20} '
              f'L{-6} {short_y} L{-gap-40} {short_y} Z" fill="{lower_col}" stroke="{INK}" stroke-width="{OW}" stroke-linejoin="round"/>')
    else:
        s += f'<path d="M{-gap-42} {hip_y-30} L{gap+42} {hip_y-30} L{gap+30} {hip_y+30} L{-gap-30} {hip_y+30} Z" fill="{lower_col}" stroke="{INK}" stroke-width="{OW}" stroke-linejoin="round"/>'
    return s


def torso(top, bottom, wt, wb, col, belly=0):
    return (f'<path d="M{-wt} {top+20} Q{-wt} {top} {-wt+30} {top} L{wt-30} {top} Q{wt} {top} {wt} {top+20} '
            f'Q{wb+belly} {(top+bottom)/2} {wb} {bottom} L{-wb} {bottom} Q{-wb-belly} {(top+bottom)/2} {-wt} {top+20} Z" '
            f'fill="{col}" stroke="{INK}" stroke-width="{OW}" stroke-linejoin="round"/>')


# ---------- personagens ----------

def nico(expr="neutral", talk=0, blink=False, arms=("down", "down"), look=0, holding=None):
    sk = SKIN["nico"]; cx, cy, r = 0, -505, 108
    s = legs(-215, 34, "#4a5a6a", -140, sk, "#e04848")
    s += f'<rect x="-14" y="-410" width="28" height="40" fill="{sk}" stroke="{INK}" stroke-width="{OW}"/>'
    s += torso(-392, -205, 92, 82, "#2f7fe0")
    s += f'<path d="M-30 -392 Q0 -360 30 -392" fill="none" stroke="{INK}" stroke-width="6"/>'
    a1, h1 = arm(-82, -370, arms[0], -1, "#2f7fe0", sk)
    a2, h2 = arm(82, -370, arms[1], 1, "#2f7fe0", sk)
    s += a1 + a2
    s += head_base(cx, cy, r, sk)
    # cabelo bagunçado
    s += (f'<path d="M-100 -500 Q-118 -585 -70 -618 L-78 -650 L-40 -628 L-30 -668 L0 -632 L22 -672 L40 -630 L78 -655 '
          f'L74 -612 Q118 -585 100 -500 Q92 -585 50 -588 L58 -560 L22 -590 L10 -562 L-18 -592 L-32 -560 L-48 -590 Q-92 -585 -100 -500 Z" '
          f'fill="#1c1a22" stroke="{INK}" stroke-width="{OW}" stroke-linejoin="round"/>')
    s += face(cx, cy, r, expr, talk, blink, look=look)
    return f'<g>{s}</g>', (h1, h2)


def cida(expr="neutral", talk=0, blink=False, arms=("down", "down"), look=0):
    sk = SKIN["cida"]; cx, cy, r = 0, -515, 100
    s = legs(-200, 30, "#9b4f8f", None, sk, "#3fae5a", shoe_kind="flipflop")
    # vestido até o joelho
    s += f'<path d="M-90 -260 L90 -260 L118 -110 L-118 -110 Z" fill="#9b4f8f" stroke="{INK}" stroke-width="{OW}" stroke-linejoin="round"/>'
    s += f'<rect x="-13" y="-420" width="26" height="40" fill="{sk}" stroke="{INK}" stroke-width="{OW}"/>'
    s += torso(-400, -250, 90, 88, "#9b4f8f")
    # avental
    s += (f'<path d="M-52 -380 L52 -380 L58 -270 L92 -130 L-92 -130 L-58 -270 Z" fill="#fff4d6" stroke="{INK}" stroke-width="{OW-1}" stroke-linejoin="round"/>'
          f'<rect x="-40" y="-230" width="80" height="50" rx="8" fill="#ffd36b" stroke="{INK}" stroke-width="5"/>'
          f'<path d="M-52 -380 L-30 -420 M52 -380 L30 -420" stroke="{INK}" stroke-width="5"/>'
          f'<path d="M-88 -270 L88 -270" stroke="#e0607a" stroke-width="10"/>')
    a1, h1 = arm(-80, -378, arms[0], -1, "#9b4f8f", sk, sleeve_len=0.3)
    a2, h2 = arm(80, -378, arms[1], 1, "#9b4f8f", sk, sleeve_len=0.3)
    s += a1 + a2
    # coque atrás
    s += f'<circle cx="0" cy="-622" r="42" fill="#5a3320" stroke="{INK}" stroke-width="{OW}"/>'
    s += head_base(cx, cy, r, sk)
    s += (f'<path d="M-96 -505 Q-104 -612 0 -618 Q104 -612 96 -505 Q90 -560 40 -570 Q0 -578 -40 -570 Q-90 -560 -96 -505 Z" '
          f'fill="#5a3320" stroke="{INK}" stroke-width="{OW}" stroke-linejoin="round"/>')
    s += f'<path d="M-30 -596 Q0 -606 30 -596" stroke="#7a4b30" stroke-width="5" fill="none"/>'
    s += face(cx, cy, r, expr, talk, blink, lashes=True, look=look)
    return f'<g>{s}</g>', (h1, h2)


def jorge(expr="neutral", talk=0, blink=False, arms=("down", "down"), look=0):
    sk = SKIN["jorge"]; cx, cy, r = 0, -520, 102
    s = legs(-200, 36, "#3b4a7a", None, sk, "#5a4636", shoe_kind="flipflop")
    s += f'<rect x="-15" y="-425" width="30" height="40" fill="{sk}" stroke="{INK}" stroke-width="{OW}"/>'
    s += torso(-405, -190, 100, 98, "#f4f4ef", belly=34)
    # regata: cavas mostrando ombro
    for sd in (-1, 1):
        s += f'<path d="M{sd*100} -385 Q{sd*62} -360 {sd*60} -405" fill="{sk}" stroke="{INK}" stroke-width="5"/>'
    s += f'<path d="M-36 -405 Q0 -350 36 -405" fill="{sk}" stroke="{INK}" stroke-width="5"/>'
    a1, h1 = arm(-92, -378, arms[0], -1, None, sk, w=40)
    a2, h2 = arm(92, -378, arms[1], 1, None, sk, w=40)
    s += a1 + a2
    s += head_base(cx, cy, r, sk)
    # boné vermelho
    s += (f'<path d="M-98 -556 Q-102 -652 0 -654 Q102 -652 98 -556 Z" fill="#d8322f" stroke="{INK}" stroke-width="{OW}" stroke-linejoin="round"/>'
          f'<path d="M-98 -560 Q-10 -574 150 -548 Q152 -530 120 -530 Q20 -548 -98 -540 Z" fill="#b5221f" stroke="{INK}" stroke-width="{OW}" stroke-linejoin="round"/>'
          f'<circle cx="0" cy="-652" r="8" fill="#b5221f" stroke="{INK}" stroke-width="4"/>')
    s += face(cx, cy + 6, r, expr, talk, blink, look=look)
    # bigode
    s += (f'<path d="M-52 -484 Q-30 -506 0 -492 Q30 -506 52 -484 Q40 -466 0 -478 Q-40 -466 -52 -484 Z" '
          f'fill="#2a1f1a" stroke="{INK}" stroke-width="4"/>')
    return f'<g>{s}</g>', (h1, h2)


def bia(expr="neutral", talk=0, blink=False, arms=("down", "hold"), look=0, phone=True):
    sk = SKIN["bia"]
    inner, (h1, h2) = _bia(expr, talk, blink, arms, look, phone)
    return f'<g transform="scale(0.84)">{inner}</g>', ((h1[0]*0.84, h1[1]*0.84), (h2[0]*0.84, h2[1]*0.84))


def _bia(expr, talk, blink, arms, look, phone):
    sk = SKIN["bia"]; cx, cy, r = 0, -505, 106
    s = legs(-215, 30, "#3a3a8a", None, sk, "#ffffff")
    s += f'<path d="M-82 -260 L82 -260 L104 -150 L-104 -150 Z" fill="#3a3a8a" stroke="{INK}" stroke-width="{OW}" stroke-linejoin="round"/>'
    s += f'<rect x="-13" y="-410" width="26" height="40" fill="{sk}" stroke="{INK}" stroke-width="{OW}"/>'
    s += torso(-392, -250, 82, 78, "#ff6fa8")
    s += f'<text x="0" y="-305" font-family="Inter" font-weight="900" font-size="44" fill="#fff" text-anchor="middle">★</text>'
    a1, h1 = arm(-74, -370, arms[0], -1, "#ff6fa8", sk, w=30, length=150)
    a2, h2 = arm(74, -370, arms[1], 1, "#ff6fa8", sk, w=30, length=150)
    # rabo de cavalo atrás
    s += (f'<path d="M70 -580 Q170 -600 150 -470 Q140 -420 110 -400 Q130 -470 90 -540 Z" fill="#3b2418" stroke="{INK}" stroke-width="{OW}" stroke-linejoin="round"/>')
    s += head_base(cx, cy, r, sk)
    s += (f'<path d="M-98 -500 Q-108 -615 0 -618 Q108 -615 98 -500 Q86 -566 20 -572 L0 -545 L-20 -572 Q-86 -566 -98 -500 Z" '
          f'fill="#3b2418" stroke="{INK}" stroke-width="{OW}" stroke-linejoin="round"/>')
    s += f'<circle cx="84" cy="-575" r="16" fill="#ffd23f" stroke="{INK}" stroke-width="5"/>'
    s += face(cx, cy, r, expr, talk, blink, lashes=True, look=look)
    s += a1 + a2
    if phone:
        px, py = h2
        s += (f'<rect x="{px-30}" y="{py-80}" width="60" height="104" rx="12" fill="#22222a" stroke="{INK}" stroke-width="5"/>'
              f'<rect x="{px-23}" y="{py-71}" width="46" height="84" rx="6" fill="#6fd3ff"/>'
              f'<circle cx="{px}" cy="{py+10}" r="22" fill="{sk}" stroke="{INK}" stroke-width="5"/>')
    return s, (h1, h2)


def valdir(expr="smug", talk=0, blink=False, arms=("hips", "hips"), look=0):
    sk = SKIN["valdir"]; cx, cy, r = 0, -520, 104
    s = legs(-200, 36, "#c9b48a", None, sk, "#6b3a1e")
    s += f'<rect x="-16" y="-425" width="32" height="40" fill="{sk}" stroke="{INK}" stroke-width="{OW}"/>'
    s += torso(-405, -190, 104, 102, "#ffb347", belly=40)
    # camisa aberta: peito à mostra + estampa
    s += f'<path d="M-40 -405 L0 -300 L40 -405 Z" fill="{sk}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
    s += f'<path d="M0 -300 L0 -195" stroke="{INK}" stroke-width="5"/>'
    for (fx, fy) in [(-70, -350), (-60, -260), (66, -340), (72, -250), (-30, -220), (36, -215)]:
        s += f'<circle cx="{fx}" cy="{fy}" r="11" fill="#e0483a"/><circle cx="{fx}" cy="{fy}" r="4" fill="#ffe27a"/>'
    s += f'<path d="M-44 -395 Q0 -320 44 -395" fill="none" stroke="#f2c230" stroke-width="9"/>'
    s += f'<circle cx="0" cy="-345" r="12" fill="#f2c230" stroke="{INK}" stroke-width="4"/>'
    a1, h1 = arm(-96, -378, arms[0], -1, "#ffb347", sk, w=40, sleeve_len=0.25)
    a2, h2 = arm(96, -378, arms[1], 1, "#ffb347", sk, w=40, sleeve_len=0.25)
    s += a1 + a2
    s += head_base(cx, cy, r, sk)
    # careca com brilho e cabelo nas laterais
    s += f'<ellipse cx="-30" cy="-596" rx="26" ry="12" fill="#ffffff" opacity="0.55"/>'
    for sd in (-1, 1):
        s += f'<path d="M{sd*92} -470 Q{sd*104} -540 {sd*76} -575 Q{sd*70} -530 {sd*78} -470 Z" fill="#8a8a8a" stroke="{INK}" stroke-width="5"/>'
    s += face(cx, cy, r, expr, talk, blink, look=look)
    s += f'<path d="M-22 -462 Q0 -452 22 -462" stroke="#8a8a8a" stroke-width="6" fill="none"/>'
    return f'<g>{s}</g>', (h1, h2)
