"""Reel de agradecimento da Bruna: recorta as fotos, monta a página e grava quadro a quadro."""
import os,subprocess
from PIL import Image
U='/root/.claude/uploads/0a045871-5149-5750-a7de-99b25789df65/'
T='/tmp/claude-0/s/048360681891/scratchpad/reel-bruna/'; os.makedirs(T+'q',exist_ok=True)
# (arquivo, giro, x, y, largura) em 9:16
J=[('7ff1e395',0,215,480,448),('36d32631',-90,300,0,540),('557eb098',0,250,0,481),('036106d0',0,150,0,710),
   ('b1f32715',0,345,70,440),('1e0c240a',0,398,60,562),('5acc1870',0,0,60,591),('e67c8b62',-90,330,0,540)]
Image.open(U+'976ae94a-image.jpg').convert('RGB').crop((100,230,1033,1180)).save(T+'0.jpg',quality=96)
for k,(f,g,x,y,w) in enumerate(J,1):
    i=Image.open(U+f+'-image.jpg').convert('RGB'); i=i.rotate(g,expand=True) if g else i
    h=int(w*16/9); assert x+w<=i.width and y+h<=i.height,(f,i.size,w,h); i.crop((x,y,x+w,y+h)).save(T+f'{k}.jpg',quality=96)
n=len(J); cenas=''.join(f'<div class="c"><img src="{k}.jpg"></div>' for k in range(1,n+1))
open(T+'i.html','w').write('''<!doctype html><meta charset="utf-8"><link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@700&family=Manrope:wght@500;600&display=swap" rel="stylesheet">
<style>*{box-sizing:border-box;margin:0}body{width:1080px;height:1920px;overflow:hidden;background:#C9521A;color:#FFF6EE;font-family:Manrope}.c{position:absolute;inset:0;overflow:hidden}img{width:100%;height:100%;object-fit:cover;display:block}h1,.t{font-family:"Cormorant Garamond";font-weight:700;letter-spacing:-.01em}
#fim{background:#FFF6EE;color:#2B211C;padding:470px 200px 0 90px}#fim p{will-change:transform}</style>
<div class="c" style="background:#C9521A"><div style="height:960px;overflow:hidden"><img src="0.jpg"></div><div style="padding:64px 90px"><h1 style="font-size:138px;line-height:.93">Obrigada<br>por esse ano</h1><p style="font-size:40px;font-weight:600;margin-top:30px">Bruna lash design</p></div></div>'''+cenas+'''
<div class="c" id="fim"><p class="t" style="font-size:88px;line-height:1.06;text-wrap:balance">Obrigada a cada cliente que confiou no meu trabalho esse ano.</p><p style="font-size:42px;line-height:1.4;margin-top:50px;text-wrap:balance;color:#5C4436;font-weight:500">Que 2027 venha com muitos olhares lindos.</p><p style="font-size:44px;line-height:1.4;margin-top:50px;color:#C9521A;font-weight:600">Agenda aberta pelo link da bio.</p></div>
<script>const C=[...document.querySelectorAll('.c')],N=%d,A=2.4,D=1.25,I=k=>k?A+(k-1)*D:0,F=A+N*D,cl=x=>Math.max(0,Math.min(1,x)),ez=x=>1-Math.pow(1-x,3);
window.D=F+4.6;window.ir=t=>{C.forEach((c,k)=>{const s=I(k),v=t>=s&&(k==C.length-1||t<I(k+1)+.5);c.style.visibility=v?'visible':'hidden';if(!v)return;const o=k?ez(cl((t-s)/.42)):1;c.style.clipPath=o<1?`ellipse(${70+90*o}%% ${o*110}%% at 50%% 50%%)`:'none';const m=c.querySelector('img');if(m)m.style.transform=`scale(${1.09-.07*cl((t-s)/(k?D+.5:A+.5))})`});
document.querySelectorAll('#fim p').forEach((p,i)=>{const o=ez(cl((t-F-.15-i*.45)/.6));p.style.opacity=o;p.style.transform=`translateY(${(1-o)*30}px)`})}</script>'''%n)
