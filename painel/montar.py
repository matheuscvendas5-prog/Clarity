"""Monta posts.js e copia as mídias do painel. Uso: python3 montar.py"""
import json,re,shutil,os
from PIL import Image
C='../conteudo/'
def jpg(o,d,w): i=Image.open(o).convert('RGB'); i.resize((w,round(i.height*w/i.width)),Image.LANCZOS).save(d,quality=86)
leg=re.findall(r'\*\*Legenda:\*\*\n```\n(.*?)\n```',open(C+'semana-01.md').read(),re.S); assert len(leg)==7
def blocos(f): return [b.strip() for b in re.split(r'^.+\n-{5,}\n',open(f).read(),flags=re.M) if b.strip()]
car=blocos(C+'carrosseis-semana-01/legendas.txt'); mem=blocos(C+'memes/legendas.txt'); assert len(car)==3 and len(mem)==2
R=['03-antes-depois','04-demo-montando','05-dor-google','06-bastidor-lash','07-o-que-vem','08-erro-comum','09-chamada']
K=['a-cliente-procura','b-instagram-x-site','c-checklist']
P=[]
def reel(i,data,hora,t):
    d=R[i-1]; shutil.copy(f'{C}videos/{d}/reel-{d}.mp4',f'v/reel-{i}.mp4'); jpg(f'{C}capas-semana-01/capa-{i}.png',f'p/reel-{i}.jpg',540)
    P.append(dict(id=f'reel-{i}',data=data,hora=hora,tipo='Reel',titulo=t,capa=f'p/reel-{i}.jpg',video=f'v/reel-{i}.mp4',legenda=leg[i-1]))
def carr(i,data,hora,t):
    s=[]
    for n in range(1,7): f=f'c/carrossel-{i}-card-{n}.jpg'; jpg(f'{C}carrosseis-semana-01/{K[i-1]}/card-{n}.png',f,1080); s.append(f)
    P.append(dict(id=f'carrossel-{i}',data=data,hora=hora,tipo='Carrossel',titulo=t,capa=s[0],slides=s,legenda=car[i-1]))
def meme(i,data,hora,t):
    shutil.copy(f'{C}videos/meme-0{i}/meme-0{i}.mp4',f'v/meme-{i}.mp4')
    os.system(f'ffmpeg -y -loglevel error -sseof -1 -i v/meme-{i}.mp4 -frames:v 1 -vf scale=540:960 p/meme-{i}.jpg')
    P.append(dict(id=f'meme-{i}',data=data,hora=hora,tipo='Meme',titulo=t,capa=f'p/meme-{i}.jpg',video=f'v/meme-{i}.mp4',legenda=mem[i-1]))
reel(1,'2026-12-30','18:30','Antes e depois')
reel(4,'2027-01-04','12:00','Bastidor do catálogo da lash')
reel(3,'2027-01-05','12:00','Seu cliente não te achou')
carr(3,'2027-01-06','12:00','Seu comércio é fácil de achar?')
reel(5,'2027-01-07','12:00','O que vem num site de 1 página')
meme(1,'2027-01-11','12:00','Só atende no direct')
reel(6,'2027-01-12','12:00','O erro de quem só tem Instagram')
carr(2,'2027-01-13','12:00','Instagram ou site?')
reel(2,'2027-01-14','12:00','Site sendo montado')
reel(7,'2027-01-18','12:00','Quer um desse pro seu comércio?')
carr(1,'','','5 coisas que o cliente procura')
meme(2,'','','Temos site sim')
shutil.copy(C+'videos/02-gancho/reel-02-gancho.mp4','v/reel-gancho.mp4'); jpg(C+'videos/02-gancho/capa-reel-02.png','p/reel-gancho.jpg',540)
P.append(dict(id='antes-reel',antes=True,data='2026-12-29',tipo='Reel',titulo='Não sabe por onde começar seu site?',capa='p/reel-gancho.jpg',video='v/reel-gancho.mp4',legenda='''Tem um bom produto e não sabe nem por onde começar seu site?

Fica tranquilo. Isso a gente faz com você.

Essa cliente tinha Instagram, mas não tinha como agendar. Fizemos um catálogo de 1 página: cada técnica com foto e valor, e um botão que já abre o WhatsApp com a mensagem pronta.

Seu comércio só tem Instagram? Comenta SITE.

#sitenoar #comerciolocal #pequenosnegocios'''))
s=[]
for n in range(1,7): f=f'c/fixado-{n}.jpg'; jpg(f'{C}carrossel-fixado/card-{n}.png',f,1080); s.append(f)
P.append(dict(id='antes-carrossel',antes=True,data='2026-12-29',tipo='Carrossel',titulo='Seu comércio só tem Instagram? (fixado)',capa=s[0],slides=s,legenda=open(C+'carrossel-fixado/legenda.txt').read().strip()))
json.dump(P,open('posts.json','w'),ensure_ascii=False,indent=1)
open('posts.js','w').write('const POSTS='+json.dumps(P,ensure_ascii=False,indent=1)+';\nconst ABORDAGENS='+open('../prospeccao-sna/abordagens.json').read()+';\n')
print(len(P))
