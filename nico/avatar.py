"""Foto de perfil do canal (cabe no recorte redondo)."""
import math, cairosvg, chars as C
raios = ''.join(f'<path d="M540 540 L{540+900*math.cos(a):.0f} {540+900*math.sin(a):.0f} L{540+900*math.cos(a+.16):.0f} {540+900*math.sin(a+.16):.0f} Z" fill="#ffb300"/>' for a in [i*.3307 for i in range(19)])
g = C.nico("shock", arms=("head", "head"))[0]
s = f'<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1080"><rect width="1080" height="1080" fill="#ffd54a"/>{raios}<g transform="translate(540,1760) scale(2.35)">{g}</g></svg>'
cairosvg.svg2png(bytestring=s.encode(), write_to="ep01/avatar_nico.png")
