"""Recorta (sem retocar) as fotos reais e gera um HTML por card. Depois: node shot.js"""
import os
from PIL import Image, ImageOps
U='/root/.claude/uploads/0a045871-5149-5750-a7de-99b25789df65/'
T='/tmp/claude-0/s/048360681891/scratchpad/obrigada/'; os.makedirs(T,exist_ok=True)
# (nome original, arquivo, giro, recorte x0,y0,largura; altura = largura*1.25)
J=[('75774','36d32631',-90,(300,0,768)),('75769','3d9940f5',0,(120,240,640)),('75781','7ff1e395',0,(170,440,640)),
   ('75783','557eb098',0,(150,0,684)),('75777','036106d0',0,(130,330,690)),('75767','b1f32715',0,(215,70,600)),
   ('75787','1e0c240a',0,(390,110,560)),('75772','5acc1870',0,(20,235,520)),('75789','b2893d60',0,(185,135,640)),('75784','382205eb',0,(450,340,450))]
CSS='''*{box-sizing:border-box;margin:0}body{width:1080px;height:1350px;background:#FFF6EE;color:#2B211C;font-family:Manrope,sans-serif;position:relative;overflow:hidden}
h1,.t{font-family:"Cormorant Garamond",serif;font-weight:700;letter-spacing:-.01em}img{display:block;object-fit:cover}'''
FO='<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@700&family=Manrope:wght@500;600&display=swap" rel="stylesheet">'
def pg(n,b):open(T+f'{n:02d}.html','w').write(f'<!doctype html><meta charset="utf-8">{FO}<style>{CSS}</style><body>{b}')
Image.open(U+'976ae94a-image.jpg').convert('RGB').crop((0,250,1033,1140)).save(T+'capa.jpg',quality=96)
pg(1,'<img src="capa.jpg" style="width:1080px;height:930px"><div style="position:absolute;left:0;right:0;top:930px;bottom:0;background:#C9521A;color:#FFF6EE;padding:62px 72px"><h1 style="font-size:124px;line-height:.95">Obrigada<br>por esse ano</h1><p style="font-size:34px;font-weight:600;margin-top:28px">Bruna lash design</p></div>')
for k,(nome,f,g,(x,y,w)) in enumerate(J,2):
    i=ImageOps.exif_transpose(Image.open(U+f+'-image.jpg')).convert('RGB')
    if g:i=i.rotate(g,expand=True)
    h=round(w*1.25); assert x+w<=i.width and y+h<=i.height,(nome,i.size,x+w,y+h)
    i.crop((x,y,x+w,y+h)).save(T+f'f{k}.jpg',quality=96)
    pg(k,f'<img src="f{k}.jpg" style="width:984px;height:1230px;margin:48px 48px 0"><p style="position:absolute;left:0;right:0;bottom:19px;text-align:center;font-size:24px;font-weight:600;color:#8A4A28">Bruna lash design</p>')
pg(len(J)+2,'<div style="position:absolute;inset:0;padding:0 96px;display:flex;flex-direction:column;justify-content:center"><p class="t" style="font-size:84px;line-height:1.06">Obrigada a cada cliente que confiou no meu trabalho esse ano.</p><p style="font-size:42px;line-height:1.45;margin-top:48px;color:#5C4436;font-weight:500">Que 2027 venha com muitos olhares lindos.</p><p style="font-size:42px;line-height:1.45;margin-top:48px;color:#C9521A;font-weight:600">Agenda aberta pelo link da bio.</p></div><p style="position:absolute;left:96px;bottom:72px;font-size:28px;font-weight:600;color:#8A4A28">Bruna lash design</p>')
