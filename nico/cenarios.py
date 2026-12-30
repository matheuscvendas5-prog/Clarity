"""Cenários fixos (sala, cozinha, rua, portão do Valdir, celular) e objetos, em SVG 1080x1920 com sobra nas bordas."""
from chars import INK

def R(x, y, w, h, f, r=0, sw=7, st=INK): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{f}" stroke="{st}" stroke-width="{sw}"/>'
def T(t, x, y, s, f="#fff", a="middle", w=900): return f'<text x="{x}" y="{y}" font-family="Inter" font-weight="{w}" font-size="{s}" fill="{f}" text-anchor="{a}">{t}</text>'

def console(x, y, s=1.0):
    """Videogame genérico: caixa preta, luz verde e controle."""
    return (f'<g transform="translate({x},{y}) scale({s})">' + R(-110, -70, 220, 140, "#25262e", 14) + R(-92, -52, 184, 12, "#3b3d49", 5, 0)
            + '<circle cx="78" cy="36" r="13" fill="#5fe36a"/>' + R(-88, 26, 90, 12, "#0f1014", 4, 0) + '</g>')

def tv(x, y, w=460, h=280):
    return R(x, y, w, h, "#1d1f2b", 14) + f'<path d="M{x+30} {y+30} L{x+130} {y+30} L{x+40} {y+190} Z" fill="#fff" opacity=".08"/>' + R(x+w/2-50, y+h, 100, 22, "#33353f", 0)

def sala(xbox=False, sofa=False, tvon=True):
    s = R(-400, -400, 1900, 1850, "#ffd98a", 0, 0) + ''.join(f'<rect x="{x}" y="-400" width="46" height="1850" fill="#ffcf70"/>' for x in range(-400, 1500, 150))
    s += R(-400, 1450, 1900, 900, "#c98650", 0) + ''.join(f'<path d="M-400 {y} H1500" stroke="#a96c3c" stroke-width="6"/>' for y in (1530, 1640, 1780))
    s += R(-400, 1425, 1900, 28, "#fff4dc", 0)
    s += R(40, 420, 270, 330, "#8fdcff", 6, 16, "#fff") + '<path d="M175 420 V750 M40 585 H310" stroke="#fff" stroke-width="12"/>'
    s += R(430, 470, 170, 130, "#fff", 4, 10, "#9a5a2e") + '<circle cx="515" cy="525" r="26" fill="#ff8f6b"/><path d="M470 590 Q515 545 560 590" fill="#58b368"/>'
    if tvon:
        s += R(600, 1180, 560, 245, "#9a5a2e", 10) + R(640, 1290, 480, 100, "#5b3218", 6) + tv(650, 868)
        if xbox: s += console(880, 1340, .62)
        else: s += '<path d="M700 1385 Q760 1310 820 1380 T960 1365" stroke="#111" stroke-width="9" fill="none"/><path d="M1010 1385 Q990 1330 1060 1340" stroke="#111" stroke-width="9" fill="none"/>'
    if sofa: s += R(60, 1010, 960, 420, "#3f9e8f", 60) + R(110, 1050, 410, 300, "#4cb5a4", 40) + R(560, 1050, 410, 300, "#4cb5a4", 40)
    return s

def sofa_frente(): return R(80, 1400, 920, 620, "#4cb5a4", 40) + R(-10, 1230, 150, 790, "#3f9e8f", 55) + R(940, 1230, 150, 790, "#3f9e8f", 55)

def cozinha():
    s = R(-400, -400, 1900, 1850, "#c9f0ea", 0, 0)
    s += ''.join(f'<path d="M{x} -400 V1450" stroke="#a9ddd5" stroke-width="5"/>' for x in range(-400, 1500, 120)) + ''.join(f'<path d="M-400 {y} H1500" stroke="#a9ddd5" stroke-width="5"/>' for y in range(-400, 1450, 120))
    s += R(-400, 1450, 1900, 900, "#e9e2d0", 0)
    s += R(-60, 640, 330, 830, "#f7f7f7", 24) + '<path d="M-60 960 H270" stroke="#2a2230" stroke-width="7"/>' + R(220, 740, 18, 130, "#999", 8, 4) + R(20, 720, 70, 70, "#ffe169", 4, 4)
    s += R(700, 1080, 500, 390, "#f2f2f2", 12) + R(740, 1190, 300, 220, "#33353f", 10) + R(690, 1060, 520, 28, "#555", 6)
    s += R(800, 940, 200, 120, "#e35d4f", 14) + R(785, 925, 230, 22, "#c44638", 8)
    s += R(620, 380, 520, 250, "#ffb45e", 10) + '<path d="M880 380 V630" stroke="#2a2230" stroke-width="6"/>'
    return s

def casa(x, y, w, h, cor, telha):
    return (R(x, y, w, h, cor, 0) + f'<path d="M{x-40} {y+5} L{x+w/2} {y-150} L{x+w+40} {y+5} Z" fill="{telha}" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>'
            + R(x+w*.12, y+90, w*.28, 130, "#8fdcff", 4) + R(x+w*.58, y+110, w*.26, h-110, "#8a4b2a", 4))

def rua(off=0):
    s = R(-600, -400, 2400, 1700, "#8bdcff", 0, 0) + '<circle cx="860" cy="330" r="95" fill="#ffe46b"/>'
    for cx, cy in ((180, 330), (640, 480)): s += f'<g fill="#fff" transform="translate({cx-off*.1},{cy})"><ellipse rx="110" ry="44"/><ellipse cx="60" cy="-30" rx="62" ry="46"/><ellipse cx="-44" cy="-24" rx="52" ry="36"/></g>'
    cores = [("#ff9f80", "#a84a32"), ("#b9e48c", "#8a4b2a"), ("#ffd166", "#a84a32"), ("#c7a6ff", "#7a4b9a")]
    s += f'<g transform="translate({-(off % 1840)},0)">'
    for k in range(8):
        c = cores[k % 4]; s += casa(-420 + k*460, 860, 400, 460, *c)
        s += f'<path d="M{-450+k*460} 560 V1320" stroke="#6b5a4e" stroke-width="20"/>' if k % 2 else ''
    s += '<path d="M-600 610 Q600 700 3600 600" stroke="#333" stroke-width="5" fill="none"/></g>'
    s += R(-600, 1310, 2400, 200, "#d5d0c8", 0) + R(-600, 1500, 2400, 40, "#b5afa6", 0) + R(-600, 1538, 2400, 800, "#5d606e", 0)
    s += ''.join(f'<rect x="{x-(off*1.0 % 360)}" y="1760" width="190" height="22" fill="#f6e27a"/>' for x in range(-600, 2000, 360))
    return s

def portao(estante=False):
    s = R(-400, -400, 1900, 1200, "#8bdcff", 0, 0) + R(-400, 560, 1900, 960, "#ffe0b8", 0)
    s += f'<path d="M-450 570 L540 300 L1550 570 Z" fill="#a84a32" stroke="{INK}" stroke-width="7"/>'
    s += R(60, 700, 300, 280, "#ffeaa0", 6, 14, "#fff") + R(430, 720, 420, 800, "#6d3b20", 8) + '<circle cx="800" cy="1150" r="16" fill="#f2c230"/>'
    s += R(900, 760, 110, 80, "#3a6ea5", 6) + T("27", 955, 820, 52)
    s += R(-400, 1510, 1900, 800, "#d5d0c8", 0) + ''.join(f'<path d="M{x} 1510 L{x-120} 2300" stroke="#b5afa6" stroke-width="6"/>' for x in range(-200, 1700, 220))
    return s

def grade():
    return ''.join(f'<path d="M{x} 1180 V1900" stroke="#2f6b4f" stroke-width="20"/>' for x in range(-80, 1200, 95)) + '<path d="M-300 1200 H1400 M-300 1800 H1400" stroke="#2f6b4f" stroke-width="26"/>'

def celular(conteudo, titulo="", dedo=True):
    """Tela de celular grande; conteudo em coordenadas 0..820 x 0..1500."""
    s = R(-400, -400, 1900, 2800, "#6f5bd6", 0, 0) + ''.join(f'<circle cx="{x}" cy="{y}" r="60" fill="#7c69e0"/>' for x in range(-300, 1500, 240) for y in range(-300, 2300, 240))
    s += R(100, 170, 880, 1580, "#1d1f2b", 90, 9)
    s += f'<clipPath id="tela"><rect x="130" y="210" width="820" height="1500" rx="56"/></clipPath><g clip-path="url(#tela)"><rect x="130" y="210" width="820" height="1500" fill="#ece5dd"/><g transform="translate(130,210)">{conteudo}</g></g>'
    return s + R(430, 228, 220, 34, "#1d1f2b", 17, 0)

def recibo(x, y, s=1.0, titulo="CONTA DE LUZ", carimbo="PAGO", cor="#2e9e4f"):
    g = R(-90, -260, 180, 270, "#fff", 4, 6) + T(titulo, 0, -222, 21, INK)
    g += ''.join(f'<path d="M-68 {yy} H{x2}" stroke="#b9b4c0" stroke-width="7"/>' for yy, x2 in ((-190, 60), (-168, 30), (-146, 64), (-124, 10)))
    g += f'<g transform="translate(0,-60) rotate(-12)"><rect x="-72" y="-32" width="144" height="58" rx="8" fill="none" stroke="{cor}" stroke-width="7"/>{T(carimbo, 0, 13, 38, cor)}</g>'
    return f'<g transform="translate({x},{y}) scale({s})">{g}</g>'
