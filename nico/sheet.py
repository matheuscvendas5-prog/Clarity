import cairosvg, chars
W,H=2160,1500
def place(g,x,y,sc=1.0): return f'<g transform="translate({x},{y}) scale({sc})">{g}</g>'
def label(t,x,y,sub): return (f'<text x="{x}" y="{y}" font-family="Inter" font-weight="900" font-size="46" fill="#2a2230" text-anchor="middle">{t}</text>'
    f'<text x="{x}" y="{y+42}" font-family="Inter" font-weight="600" font-size="26" fill="#6a5f70" text-anchor="middle">{sub}</text>')
s=f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}"><rect width="{W}" height="{H}" fill="#fff8ec"/>'
s+=f'<text x="{W/2}" y="80" font-family="Inter" font-weight="900" font-size="60" fill="#2a2230" text-anchor="middle">Folha de personagens</text>'
row=[("NICO","17 anos",chars.nico("happy",arms=("down","wave"))[0]),("DONA CIDA","mãe",chars.cida("neutral",arms=("hips","down"))[0]),
     ("SEU JORGE","pai",chars.jorge("smug",arms=("down","hips"))[0]),("BIA","12 anos",chars.bia("neutral")[0]),("SEU VALDIR","vizinho",chars.valdir("smug")[0])]
for i,(n,sub,g) in enumerate(row):
    x=230+i*425; s+=place(g,x,830,1.0)+label(n,x,890,sub)
s+=f'<text x="60" y="1035" font-family="Inter" font-weight="900" font-size="36" fill="#2a2230">Expressões do Nico</text>'
ex=[("neutro","neutral",0,("down","down")),("feliz","happy",0,("up","up")),("choque","shock",0,("head","head")),("bravo","angry",0.6,("fist","fist")),("triste","sad",0,("down","down")),("falando","neutral",0.8,("point","down"))]
for i,(t,e,tk,ar) in enumerate(ex):
    x=200+i*355; g=chars.nico(e,talk=tk,arms=ar)[0]
    s+=place(g,x,1440,0.6)+f'<text x="{x}" y="1490" font-family="Inter" font-weight="700" font-size="28" fill="#6a5f70" text-anchor="middle">{t}</text>'
s+='</svg>'
open('sheet.svg','w').write(s); cairosvg.svg2png(bytestring=s.encode(),write_to='folha_personagens.png')
