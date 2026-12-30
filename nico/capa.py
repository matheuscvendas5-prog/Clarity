"""Capa do Facebook 1640x720 (exportada em 2x). Área segura: 1280x624 no centro."""
import cairosvg, chars as C
from cenarios import R, console
def P(g, x, y, s): return f'<g transform="translate({x},{y}) scale({s})">{g}</g>'
def txt(t, x, y, s, f):
    a = f'x="{x}" y="{y}" font-family="Inter" font-weight="900" font-size="{s}" text-anchor="middle"'
    return f'<text {a} fill="#000" stroke="#000" stroke-width="18" stroke-linejoin="round">{t}</text><text {a} fill="{f}">{t}</text>'
s = R(-20, -20, 1700, 800, "#ffd98a", 0, 0) + ''.join(f'<rect x="{x}" y="0" width="46" height="720" fill="#ffcf70"/>' for x in range(0, 1640, 150))
s += R(40, 90, 200, 230, "#8fdcff", 6, 14, "#fff") + '<path d="M140 90 V320 M40 205 H240" stroke="#fff" stroke-width="11"/>'
s += R(1400, 110, 190, 150, "#fff", 4, 10, "#9a5a2e") + '<circle cx="1495" cy="170" r="28" fill="#ff8f6b"/><path d="M1445 246 Q1495 196 1545 246" fill="#58b368"/>'
s += R(210, 400, 1220, 420, "#3f9e8f", 60)
n, _ = C.nico("shock", arms=("hug", "hug")); n += console(0, -290, .8) + ''.join(f'<circle cx="{d*76}" cy="-290" r="24" fill="{C.SKIN["nico"]}" stroke="{C.INK}" stroke-width="6"/>' for d in (-1, 1))
s += P(C.cida("angry", arms=("hips", "hips"))[0], 400, 850, .97) + P(C.jorge("smug", arms=("down", "down"))[0], 1010, 850, .97)
s += P(C.bia("happy")[0], 1275, 850, 1.05) + P(n, 700, 850, 1.0)
s += txt("HISTORINHAS DO NICO", 820, 142, 96, "#ffe14d")
cairosvg.svg2png(bytestring=f'<svg xmlns="http://www.w3.org/2000/svg" width="1640" height="720" viewBox="0 0 1640 720">{s}</svg>'.encode(), write_to="ep01/capa_facebook.png", output_width=3280, output_height=1440)
