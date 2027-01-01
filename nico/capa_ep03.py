"""Capa do ep. 03: EP=03 python3 capa_ep03.py <pasta_falas> capa.png"""
import sys, cairosvg
import render as r
L = dict(r.F[0]); s, *_ = r.X.cena(L, .5, .5, .9, vars(r))
g = f'<g transform="translate(540,1180) scale(.92) translate(-540,-960)">{s}</g>'
g += f'<g transform="translate(540,330)">{r.txt("MINHA MÃE ME", 0, 0, 112, "#fff", 22)}{r.txt("DEIXOU DE", 0, 125, 112, "#fff", 22)}{r.txt("GARANTIA", 0, 275, 164, "#ffe14d", 24)}</g>'
cairosvg.svg2png(bytestring=f'<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1920" viewBox="0 0 1080 1920"><rect width="1080" height="1920" fill="#58c9a8"/>{g}</svg>'.encode(), write_to=sys.argv[2])
