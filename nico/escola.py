"""Turma da escola (aluno, professor, diretora), cenários da escola e a foto do Nico bebê."""
import math
from chars import *
from chars import INK, OW
from cenarios import R, T

def _pessoa(sk, camisa, calca, sapato, cabelo, expr, talk, blink, arms, look, extra=""):
    s = legs(-205, 34, calca, None, sk, sapato) + f'<rect x="-14" y="-415" width="28" height="40" fill="{sk}" stroke="{INK}" stroke-width="{OW}"/>' + torso(-396, -195, 92, 86, camisa) + extra
    a1, h1 = arm(-84, -372, arms[0], -1, camisa, sk); a2, h2 = arm(84, -372, arms[1], 1, camisa, sk)
    tras, frente = cabelo
    s += tras + head_base(0, -508, 104, sk) + face(0, -508, 104, expr, talk, blink, look=look) + frente + a1 + a2
    return f'<g>{s}</g>', (h1, h2)

def aluno(expr="happy", talk=0, blink=False, arms=("down", "down"), look=0, v=0):
    """v troca a cor da roupa/cabelo para os figurantes da fila."""
    sk, cam, cab = [("#a86b42", "#38a169", "#2b1a12"), ("#f0c29c", "#f6883b", "#c0522a"), ("#d9a27a", "#8b5cf6", "#3b2418"), ("#7a4a2c", "#e8c22e", "#1c1a22")][v % 4]
    cachos = ''.join(f'<circle cx="{104*math.cos(a):.0f}" cy="{-528-92*math.sin(a):.0f}" r="34" fill="{cab}" stroke="{INK}" stroke-width="6"/>' for a in [i*math.pi/7 for i in range(8)])
    topo = f'<path d="M-92 -545 Q-60 -625 0 -622 Q60 -625 92 -545 Q50 -578 0 -574 Q-50 -578 -92 -545 Z" fill="{cab}" stroke="{INK}" stroke-width="6"/>'
    return _pessoa(sk, cam, "#3b4a7a", "#fff", (cachos if v % 2 == 0 else "", topo), expr, talk, blink, arms, look)

def oculos(cor=INK): return ''.join(f'<circle cx="{x}" cy="-516" r="32" fill="none" stroke="{cor}" stroke-width="7"/>' for x in (-40, 40)) + f'<path d="M-10 -518 H10" stroke="{cor}" stroke-width="7"/>'

def professor(expr="shame", talk=0, blink=False, arms=("down", "wave"), look=0):
    lado = ''.join(f'<path d="M{d*94} -470 Q{d*106} -545 {d*74} -580 Q{d*72} -530 {d*80} -470 Z" fill="#6b4a32" stroke="{INK}" stroke-width="5"/>' for d in (-1, 1))
    grav = f'<path d="M-14 -392 H14 L22 -270 L0 -240 L-22 -270 Z" fill="#c0392b" stroke="{INK}" stroke-width="5"/>'
    return _pessoa("#e8b48a", "#dfe9f5", "#5b4636", "#2b1a12", ("", lado + oculos()), expr, talk, blink, arms, look, grav)

def diretora(expr="neutral", talk=0, blink=False, arms=("down", "down"), look=0):
    tras = f'<circle cx="0" cy="-622" r="46" fill="#9a9aa5" stroke="{INK}" stroke-width="7"/>'
    topo = f'<path d="M-98 -505 Q-108 -615 0 -618 Q108 -615 98 -505 Q80 -572 0 -574 Q-80 -572 -98 -505 Z" fill="#9a9aa5" stroke="{INK}" stroke-width="7"/>'
    bl = f'<path d="M-34 -396 L0 -300 L34 -396 Z" fill="#fff" stroke="{INK}" stroke-width="5"/><circle cx="0" cy="-262" r="8" fill="#ffd23f"/>'
    return _pessoa("#f0c29c", "#7b2d5e", "#4a1c3a", "#2b1a12", (tras, topo + oculos("#b5221f")), expr, talk, blink, arms, look, bl)

def bebe():
    """Nico bebê vestido de abacaxi, centro em 0,0, uns 420 px de altura."""
    x = ''.join(f'<path d="M{-170+i*56} 190 L{-10+i*56} -20 M{-170+i*56} -20 L{-10+i*56} 190" stroke="#c98a12" stroke-width="7"/>' for i in range(-1, 6))
    fol = ''.join(f'<path d="M{b-20} -118 Q{b+c-10} {-t+40} {b+c} {-t} Q{b+c+22} {-t+50} {b+22} -118 Z" fill="{f}" stroke="{INK}" stroke-width="6"/>' for b, c, t, f in ((-46, -70, 190, "#3fa34d"), (46, 70, 190, "#3fa34d"), (-24, -30, 235, "#57c265"), (24, 30, 235, "#57c265"), (0, 0, 260, "#3fa34d")))
    s = fol + ''.join(f'<ellipse cx="{d*70}" cy="205" rx="44" ry="26" fill="{SKIN["nico"]}" stroke="{INK}" stroke-width="7"/>' for d in (-1, 1))
    s += f'<clipPath id="abx"><ellipse cx="0" cy="80" rx="142" ry="122"/></clipPath><ellipse cx="0" cy="80" rx="142" ry="122" fill="#ffc928" stroke="{INK}" stroke-width="8"/><g clip-path="url(#abx)">{x}</g>'
    s += limb(-128, 60, -176, 20, 32, SKIN["nico"]) + limb(128, 60, 176, 20, 32, SKIN["nico"])
    s += f'<circle cx="0" cy="-40" r="96" fill="{SKIN["nico"]}" stroke="{INK}" stroke-width="8"/><path d="M-22 -128 L-8 -100 L2 -134 L12 -102 L28 -126" fill="none" stroke="#1c1a22" stroke-width="10" stroke-linejoin="round"/>'
    for d in (-1, 1): s += f'<ellipse cx="{d*36}" cy="-44" rx="19" ry="23" fill="#fff" stroke="{INK}" stroke-width="5"/><circle cx="{d*34}" cy="-40" r="11" fill="{INK}"/><circle cx="{d*34+4}" cy="-45" r="4" fill="#fff"/><ellipse cx="{d*62}" cy="-6" rx="16" ry="9" fill="#ff8a8a" opacity=".7"/>'
    s += f'<path d="M-24 6 Q0 40 24 6 Z" fill="#7a2a33" stroke="{INK}" stroke-width="5"/><rect x="-7" y="5" width="14" height="11" fill="#fff"/>'
    return s

def foto(tarja=0.0, sel="R$ 2"):
    """Foto instantânea 440x540 centrada; tarja 0 = foto à mostra, 1 = coberta."""
    s = R(-220, -270, 440, 540, "#fff", 8, 8) + R(-190, -240, 380, 400, "#8fdcff", 0, 5) + f'<g transform="translate(0,-10) scale(.72)">{bebe()}</g>' + T("nico, 1 aninho", 0, 228, 44, INK)
    if tarja > 0:
        rot, dy = (1-tarja)*38, (1-tarja)*150
        s += f'<g transform="rotate({rot:.1f} -200 -250) translate(0,{dy:.0f})">{R(-200, -250, 400, 420, "#33323e", 4, 7)}{T(sel, 0, -10, 130, "#ffe14d")}{T("PRA VER", 0, 70, 58)}</g>'
    return s

def nota(v="2", cor="#7fb8e6"): return R(-90, -46, 180, 92, cor, 8, 6) + f'<circle r="30" fill="#fff" opacity=".5"/>' + T(v, 0, 17, 48, INK)
def moeda(r=30): return f'<circle r="{r}" fill="#ffc928" stroke="{INK}" stroke-width="6"/><circle r="{r*.6:.0f}" fill="none" stroke="#c98a12" stroke-width="5"/>'

def patio():
    s = R(-400, -400, 1900, 1900, "#bfe9ff", 0, 0) + R(-400, 380, 1900, 1080, "#ffe7bd", 0) + R(-400, 1130, 1900, 330, "#e8743b", 0)
    for x in (-260, 60, 760, 1080): s += R(x, 620, 250, 300, "#7cc8ee", 6, 12, "#fff") + f'<path d="M{x+125} 620 V920 M{x} 770 H{x+250}" stroke="#fff" stroke-width="10"/>'
    s += R(330, 430, 420, 120, "#2f6fb5", 12) + T("ESCOLA", 540, 518, 84)
    s += R(400, 640, 280, 820, "#7a4b30", 6) + '<path d="M540 640 V1460" stroke="#2a2230" stroke-width="7"/>'
    s += ''.join(f'<path d="M{x} 330 L{x+80} 330 L{x+40} 400 Z" fill="{c}" stroke="{INK}" stroke-width="5"/>' for x, c in zip(range(-300, 1400, 100), ["#ff6fa8", "#ffd23f", "#57c265", "#6f5bd6"]*5)) + f'<path d="M-400 330 H1500" stroke="{INK}" stroke-width="6"/>'
    return s + R(-400, 1460, 1900, 900, "#cfc8bd", 0) + ''.join(f'<path d="M-400 {y} H1500" stroke="#b5afa6" stroke-width="6"/>' for y in (1580, 1740, 1920))

def corredor(off=0):
    s = R(-600, -400, 2400, 1900, "#d9efe0", 0, 0) + R(-600, 1470, 2400, 900, "#c9b18a", 0)
    o = off % 560
    for x in range(-1100, 2400, 140):
        i = ((x + 1100)//140) % 4; s += R(x-o, 560, 130, 900, ["#4a90d9", "#ef7f45", "#4a90d9", "#f2c230"][i], 6) + ''.join(f'<path d="M{x-o+30} {y} H{x-o+100}" stroke="{INK}" stroke-width="5"/>' for y in (640, 665, 690)) + f'<circle cx="{x-o+106}" cy="1010" r="9" fill="{INK}"/>'
    return s

def mesa(y=1330, placa=True):
    s = R(120, y, 840, 60, "#a4683a", 10) + R(160, y+60, 760, 640, "#c98650", 6)
    if placa: s += R(270, y+110, 540, 220, "#fff", 8) + T("FOTO DO NICO", 540, y+190, 66, "#d8322f") + T("SÓ R$ 2", 540, y+290, 86, INK)
    return s

def caixinha(x, y): return f'<g transform="translate({x},{y})">' + R(-85, -100, 170, 100, "#d9a35c", 6) + R(-45, -92, 90, 14, INK, 6, 0) + T("R$", 0, -20, 50, INK) + '</g>'
