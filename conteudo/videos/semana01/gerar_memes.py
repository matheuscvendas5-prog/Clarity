"""Gera os 2 memes em vídeo (1080x1920, só efeitos sonoros, sem voz)."""
import os
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSS='''.w{position:absolute;left:60px;top:75px;width:1080px;height:1920px;transform:scale(.8);transform-origin:0 0}*{box-sizing:border-box;margin:0;padding:0}html,body{width:1080px;height:1920px;overflow:hidden;background:#fff}
#root{position:relative;width:1080px;height:1920px;background:#fff;color:#111;font-family:Inter,sans-serif}
.cena{position:absolute;inset:0;background:#fff}
h1{position:absolute;left:90px;top:250px;width:860px;font-weight:700;font-size:60px;line-height:1.16;letter-spacing:-.02em}
.chat{position:absolute;left:90px;top:500px;width:820px;height:920px;background:#f0f2f6;border-radius:40px}
.d{position:absolute;left:0;width:820px;text-align:center;color:#555;font-size:30px;font-weight:600}
.b{position:absolute;font-size:44px;line-height:1.2;padding:20px 32px;border-radius:36px;white-space:nowrap}
.c{left:36px;background:#fff;border-bottom-left-radius:10px}.e{right:36px;background:#1f4fe0;color:#fff;border-bottom-right-radius:10px}
.pf{position:absolute;left:90px;top:510px;width:820px;height:850px;border:4px solid #d5d9e2;border-radius:40px}
.av{position:absolute;left:44px;top:44px;width:150px;height:150px;border-radius:50%;background:#1f4fe0;color:#fff;font-size:76px;font-weight:700;display:flex;align-items:center;justify-content:center}
.nm{position:absolute;left:226px;top:66px;font-size:46px;font-weight:700}.sb{position:absolute;left:226px;top:126px;font-size:34px;color:#555}
.li{position:absolute;left:44px;font-size:48px;white-space:nowrap}
.at{position:absolute;left:90px;top:1440px;font-size:32px;color:#555}'''
DUR={"pop":.72,"error":1.6,"whoosh-short":.57,"click":.36}
def monta(n,total,corpo,ev):
    js='';au=''
    for k,(sel,t,s,v) in enumerate(ev):
        js+=f'tl.fromTo("{sel}",{{opacity:0,y:26}},{{opacity:1,y:0,duration:.22,ease:"power3.out"}},{t});\n'
        if s: au+=f'<audio id="fx{k}" class="clip" src="assets/sfx/{s}.mp3" data-start="{t}" data-duration="{DUR[s]}" data-track-index="{2+k%4}" data-volume="{v}"></audio>\n'
    h=f'''<!doctype html><html lang="pt-BR"><head><meta charset="UTF-8"><meta name="viewport" content="width=1080, height=1920">
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script><style>{CSS}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{total}" data-width="1080" data-height="1920">
<div id="s1" class="cena clip" data-start="0" data-duration="{total}" data-track-index="0"><div class="w">{corpo}<div class="at">@sitenoar.oficial</div></div></div>
{au}</div><script>const tl=gsap.timeline({{paused:true}});
{js}window.__timelines=window.__timelines||{{}};window.__timelines["main"]=tl;</script></body></html>'''
    open(f'{B}/meme-0{n}/index.html','w').write(h)
monta(1,11.5,'''<h1>Cliente querendo comprar x comércio que só atende no direct:</h1><div class="chat">
<div class="d" style="top:34px">segunda, 09:12</div><div id="a1" class="b c" style="top:88px">Oi! Quanto custa?</div><div id="a2" class="b c" style="top:196px">Que horas vocês fecham?</div>
<div id="d2" class="d" style="top:320px">segunda, 17:48</div><div id="a3" class="b c" style="top:374px">Oi?</div>
<div id="d3" class="d" style="top:498px">terça, 10:03</div><div id="a4" class="b c" style="top:552px">Já fiz em outro lugar, valeu 🙏</div>
<div id="d4" class="d" style="top:676px">quinta, 22:41</div><div id="a5" class="b e" style="top:730px">Oii bom dia!<br>Em que posso ajudar? 😍</div></div>''',
[('#a1',.3,'pop',.5),('#a2',1.3,'pop',.5),('#d2',2.6,None,0),('#a3',2.9,'pop',.5),('#d3',4.2,None,0),('#a4',4.5,'pop',.5),('#d4',6.4,'whoosh-short',.4),('#a5',7.1,'error',.35)])
L=['💰 Valores no direct','⏰ Horário no direct','📍 Endereço no direct','📲 Lotou? Chama no Whats','❌ Whats só no direct','🔗 Link na bio: não tem']
monta(2,10.5,'''<h1>Cliente: “vocês têm site?”<br>Comércio: “temos sim!”<br>O site:</h1><div class="pf"><div class="av">C</div><div class="nm">Comércio do bairro</div><div class="sb">Loja local</div>'''+''.join(f'<div id="l{i}" class="li" style="top:{250+i*94}px">{t}</div>' for i,t in enumerate(L))+'</div>',
[('#l0',.6,'pop',.5),('#l1',1.6,'pop',.5),('#l2',2.6,'pop',.5),('#l3',3.7,'pop',.5),('#l4',5.2,'error',.35),('#l5',6.9,'click',.6)])
