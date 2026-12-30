"""Gera os 3 carrosséis da semana 01 (1080x1350) a partir de cards.html."""
import re
CSS = open('../carrossel-fixado/cards.html').read().split('<style>')[1].split('</style>')[0]
CSS += """
.par{display:grid;grid-template-columns:1fr 1fr;gap:22px;margin-top:60px}
.col{border-radius:30px;padding:36px 34px;background:rgba(255,255,255,.06)}
.col h3{font-size:44px;font-weight:800;margin-bottom:22px}
.col.v2{background:linear-gradient(160deg,rgba(46,224,74,.18),rgba(47,99,255,.16));border:3px solid rgba(46,224,74,.5)}
.col li{list-style:none;font-size:40px;line-height:1.25;padding:14px 0;border-top:1px solid rgba(255,255,255,.12)}
.num{font-weight:800;font-size:190px;line-height:.8;color:var(--verde);letter-spacing:-.05em}
.caixa{margin-top:50px;background:#fff;color:#1b2333;border-radius:34px;padding:48px 52px;font-size:52px;line-height:1.35}
.caixa b{color:#14843a}
.sn{display:grid;gap:22px;margin-top:56px}
.sn div{display:flex;justify-content:space-between;align-items:center;gap:20px;font-size:44px;font-weight:600;background:rgba(255,255,255,.06);border-radius:26px;padding:30px 36px}
.sn div span{flex:none;font-size:32px;font-weight:800;border:3px solid rgba(255,255,255,.35);border-radius:99px;padding:8px 22px;color:var(--cinza)}
"""
CHK = '<b><svg viewBox="0 0 24 24" fill="none" stroke="#00103a" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg></b>'

def capa(t, sub):
    return f'''<img src="logo-capa.png" alt="Site no Ar" style="position:absolute;left:50%;top:0;width:560px;margin-left:-280px">
<div class="meio" style="top:600px"><h1 style="font-size:100px">{t}</h1><p class="sub">{sub}</p><div class="seta">Arrasta pro lado <span>→</span></div></div>'''
def miolo(h, corpo, top=300):
    return f'<img class="marca" src="logo-texto.png" alt="Site no Ar"><div class="meio" style="top:{top}px"><h2>{h}</h2>{corpo}</div>'
def final(h, sub):
    return miolo(h, f'<p class="sub">{sub}</p><div class="cta"><div class="b1">Comenta SITE</div><div class="b2">ou chama no direct</div></div>', 330)

def final_preco():
    return miolo('Quer o seu <span class="v">site no ar?</span>', '<div class="caixa" style="margin-top:40px;font-size:46px"><span style="font-size:96px;font-weight:800;letter-spacing:-.03em;line-height:1.1">R$ 297</span> para criar<br><span style="font-size:64px;font-weight:800;letter-spacing:-.02em">+ R$ 59</span> por mês, sem fidelidade<br><span style="color:#5a6480;font-size:40px">Pronto em 5 dias úteis.</span></div><div class="cta" style="margin-top:36px"><div class="b1">Comenta SITE</div><div class="b2">ou chama no direct</div></div>', 290)

C = {
 "a-cliente-procura": [
  capa('5 coisas que o cliente procura <span class="v">antes de te chamar</span>', 'Se ele não acha, vai no próximo.'),
  miolo('<span class="num">1</span><br>O que você <span class="v">faz</span>', '<div class="caixa">Seus serviços ou produtos, <b>escritos e com foto</b>. Não só nos destaques do Instagram.</div>'),
  miolo('<span class="num">2</span><br>Se você <span class="v">tá aberto</span>', '<div class="caixa">Horário de funcionamento visível. Ninguém quer chegar e <b>dar com a porta fechada.</b></div>'),
  miolo('<span class="num">3</span><br>Onde <span class="v">fica</span>', '<div class="caixa">Endereço com mapa e o botão <b>Como chegar</b>, que abre o GPS direto.</div>'),
  miolo('<span class="num">4 e 5</span><br>Como te <span class="v">chamar</span>', '<div class="caixa">Um botão de WhatsApp com <b>mensagem pronta</b>. E fotos do trabalho pra ele confiar.</div>'),
  final('Tudo isso numa <span class="v">página só.</span>', 'Um site de 1 página, pronto em 5 dias úteis.'),
 ],
 "b-instagram-x-site": [
  capa('Instagram <span class="v">ou</span> site?', 'Spoiler: os dois. Cada um faz uma coisa.'),
  miolo('O que o <span class="v">Instagram</span> faz bem', f'<ul class="lista">{"".join(f"<li>{CHK}{x}</li>" for x in ["Mostra o dia a dia","Cria relação","Traz quem já te segue"])}</ul>'),
  miolo('O que o Instagram <span class="v">não faz</span>', '<div class="caixa">Quem pesquisa no Google <b>“perto de mim”</b> nem sempre cai no seu perfil. E, quando cai, precisa rolar o feed pra achar o que quer.</div>'),
  miolo('Lado a lado', '<div class="par"><div class="col"><h3>Instagram</h3><ul><li>Feed rolando</li><li>Info espalhada</li><li>Pergunta no direct</li></ul></div><div class="col v2"><h3>Site</h3><ul><li>Uma tela</li><li>Tudo junto</li><li>Botão de WhatsApp</li></ul></div></div>'),
  miolo('O melhor: <span class="v">um leva pro outro</span>', '<div class="caixa">O link do site vai na bio. Quem chega pelo Instagram <b>acha tudo numa tela</b> e <b>te chama em 1 toque.</b></div>'),
  final('Quer o seu <span class="v">site no ar?</span>', 'Site de 1 página pra comércio local.'),
 ],
 "c-checklist": [
  capa('Seu comércio é <span class="v">fácil de achar?</span>', 'Faz o teste em 30 segundos. Salva pra fazer depois.'),
  miolo('Responde <span class="v">sim ou não:</span>', '<div class="sn"><div>Tenho link na bio?<span>sim / não</span></div><div>Meu horário tá fácil de ver?<span>sim / não</span></div><div>Tem mapa pra chegar?<span>sim / não</span></div></div>'),
  miolo('Continua:', '<div class="sn"><div>Meus serviços estão escritos?<span>sim / não</span></div><div>O cliente me chama com 1 toque?<span>sim / não</span></div><div>Tenho fotos do meu trabalho?<span>sim / não</span></div></div>'),
  miolo('Teve <span class="v">algum não?</span>', '<div class="caixa">Cada <b>não</b> é um cliente que desiste no meio do caminho e vai no próximo da lista.</div>'),
  miolo('Um site de 1 página <span class="v">resolve todos</span>', f'<ul class="lista">{"".join(f"<li>{CHK}{x}</li>" for x in ["Link pra bio","Horário e mapa","Serviços e fotos","Botão de WhatsApp"])}</ul>'),
  final_preco(),
 ],
}
for nome, cards in C.items():
    n = len(cards)
    secs = ''.join(f'<section class="card" id="c{i}">{c}<div class="rodape"><span>@sitenoar.oficial</span><span class="pag">{i}/{n}</span></div></section>' for i, c in enumerate(cards, 1))
    open(f'{nome}.html', 'w').write(f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><style>{CSS}</style></head><body>{secs}</body></html>')
