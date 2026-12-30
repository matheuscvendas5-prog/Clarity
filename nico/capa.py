"""Capa do Facebook 1640x720 (exportada em 2x). Pensada para o corte do celular."""
import cairosvg, chars as C
from cenarios import R, console
def P(g, x, y, s): return f'<g transform="translate({x},{y}) scale({s})">{g}</g>'
def txt(t, x, y, s, f):
    a = f'x="{x}" y="{y}" font-family="Inter" font-weight="900" font-size="{s}" text-anchor="middle"'
    return f'<text {a} fill="#000" stroke="#000" stroke-width="18" stroke-linejoin="round">{t}</text><text {a} fill="{f}">{t}</text>'
s = R(-20, -20, 1700, 800, "#ffd98a", 0, 0) + ''.join(f'<rect x="{x}" y="0" width="46" height="720" fill="#ffcf70"/>' for x in range(0, 1640, 150))
# No celular só aparece x 227..1413; os botões cobrem y<130 e a foto de perfil cobre x 560..1080 abaixo de y 335.
s += R(-20, 560, 1700, 200, "#c98650", 0) + R(-20, 540, 1700, 22, "#fff4dc", 0) + R(560, 420, 520, 220, "#3f9e8f", 50)
n, _ = C.nico("shock", arms=("hug", "hug")); n += console(0, -290, .8) + ''.join(f'<circle cx="{d*76}" cy="-290" r="24" fill="{C.SKIN["nico"]}" stroke="{C.INK}" stroke-width="6"/>' for d in (-1, 1))
s += P(C.cida("angry", arms=("down", "down"))[0], 322, 706, .62) + P(C.jorge("smug", arms=("down", "down"))[0], 490, 706, .62)
s += P(C.bia("happy")[0], 1320, 706, .66) + P(n, 1160, 706, .62)
s += txt("HISTORINHAS DO NICO", 820, 240, 88, "#ffe14d")
cairosvg.svg2png(bytestring=f'<svg xmlns="http://www.w3.org/2000/svg" width="1640" height="720" viewBox="0 0 1640 720">{s}</svg>'.encode(), write_to="ep01/capa_facebook.png", output_width=3280, output_height=1440)
