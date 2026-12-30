"""Gera os 8 sites modelo em sitenoar-site/modelos/<ramo>/index.html.
Uso: python3 sitenoar-modelos.py   (baixa as fotos do Unsplash só se faltarem)"""
import html, io, json, subprocess
from pathlib import Path
from PIL import Image
R = Path(__file__).resolve().parent / 'sitenoar-site' / 'modelos'
WA = '5512983014906'
F = {'Cormorant': ('cormorant-garamond-600', 600), 'Fraunces': ('fraunces-600', 600), 'Archivo': ('archivo-800', 800), 'Jost': ('jost-500', 500), 'DM': ('dm-sans-700', 700)}
T = {'Jost': ('jost-400', 'jost-500', 500), 'DM': ('dm-sans-400', 'dm-sans-700', 700), 'Archivo': ('archivo-400', 'archivo-600', 600)}
S = [('seg ter qua qui sex', 'Seg a Sex', '09:00', '19:00'), ('sab', 'Sáb', '09:00', '17:00')]
N = [('ter qua qui dom', 'Ter a Qui e Dom', '18:00', '23:00'), ('sex sab', 'Sex e Sáb', '18:00', '23:59')]
C = [('ter qua qui sex sab', 'Ter a Sáb', '08:00', '19:00'), ('dom', 'Dom', '08:00', '13:00')]
# itens: (nome, descrição, foto). hero: arco | cheio | bloco. itens em: cards | lista
M = [
 dict(id='estetica', ramo='Estética', nome='Sua Estética', frase='Um tempo só seu.', desc='Tratamentos de rosto e corpo com hora marcada, num espaço calmo e reservado.', hero='arco', modo='cards', ft='Cormorant', tx='Jost', bg='#f7f2ed', fg='#352b28', ac='#7a5045', on='#fff', sf='#fffdfb', capa='1600334089648-b0d9d3028eb2', acao='Agendar', tit='Tratamentos',
  itens=[('Massagem relaxante','Alivia a tensão das costas e dos ombros.','1519823551278-64ac92734fb1'),('Limpeza de pele','Higienização, extração e hidratação.','1540555700478-4be289fbecef'),('Óleos e aromas','Massagem com óleo aquecido.','1515377905703-c4788e51af15')], por=[('Hora marcada','Você chega e já é atendida.'),('Avaliação antes','A gente entende sua pele primeiro.'),('Material descartável','Tudo limpo a cada cliente.')], hor=S),
 dict(id='salao', ramo='Salão de beleza', nome='Seu Salão', frase='Saia pronta.', desc='Corte, cor, escova e tratamento, com quem escuta o que você quer antes de pegar na tesoura.', hero='bloco', modo='cards', ft='Jost', tx='Jost', bg='#fff6f7', fg='#33191f', ac='#a62c57', on='#fff', sf='#ffffff', capa='1521590832167-7bcbfaa6381f', acao='Agendar', tit='Serviços',
  itens=[('Corte e escova','Para o dia a dia ou para uma festa.','1522337360788-8b13dee7a37e'),('Coloração','Raiz, tonalizante e mechas.','1560066984-138dadb4c035')], por=[('Horário que cabe','Marque pelo WhatsApp em um toque.'),('Conversa primeiro','Referência, foto e o que combina com você.'),('Cuidado depois','Você sai sabendo como manter.')], hor=S),
 dict(id='barbearia', ramo='Barbearia', nome='Sua Barbearia', frase='Corte na régua, barba na navalha.', desc='Cadeira confortável, toalha quente e atendimento com hora marcada.', hero='cheio', modo='lista', ft='Archivo', tx='Archivo', bg='#15110e', fg='#f5ede2', ac='#e0a848', on='#1b1206', sf='#211a15', capa='1585747860715-2ba37e788b70', acao='Marcar horário', tit='Serviços',
  itens=[('Corte','Máquina, tesoura e acabamento.','1621605815971-fbc98d665033'),('Barba','Toalha quente e navalha.','1503951914875-452162b0f3f1'),('Corte e barba','O pacote completo.',None),('Sobrancelha','Rápido, junto com o corte.',None)], por=[('Sem fila','Você marca e chega na sua hora.'),('Perto de casa','Fácil de estacionar.'),('Todo dia no ponto','Corte e acabamento caprichados.')], hor=S),
 dict(id='pizzaria', ramo='Restaurante e pizzaria', nome='Sua Pizzaria', frase='Massa aberta na hora.', desc='Pizza de borda alta, pratos da casa e entrega no bairro.', hero='cheio', modo='lista', ft='Fraunces', tx='DM', bg='#fdf5e8', fg='#2b1a12', ac='#b0301c', on='#fff', sf='#fffcf5', capa='1565299624946-b28f40a0ae38', acao='Pedir', tit='Cardápio',
  itens=[('Quatro queijos','Muçarela, provolone, parmesão e catupiry.','1513104890138-7c749659a591'),('Carne grelhada','Fatias finas, cebola roxa e folhas.','1504674900247-0877df9cc836'),('Massa ao pesto','Com tomate-cereja.','1473093295043-cdd812d0e601'),('Frango com milho','A preferida das crianças.',None)], por=[('Pedido no WhatsApp','Escolheu, tocou, pediu.'),('Entrega no bairro','Ou retire no balcão.'),('Mesa para a família','Salão aberto de terça a domingo.')], hor=N),
 dict(id='cafe', ramo='Café e confeitaria', nome='Seu Café', frase='Bolo do dia e café passado agora.', desc='Doces feitos aqui, encomenda para festa e um canto gostoso para sentar.', hero='arco', modo='cards', ft='Fraunces', tx='DM', bg='#eef1e8', fg='#22301f', ac='#3d5c3a', on='#fff', sf='#fbfcf8', capa='1509042239860-f550ce710b93', acao='Encomendar', tit='Da vitrine',
  itens=[('Bolo de chocolate','Inteiro por encomenda ou em fatia.','1578985545062-69928b1d9587'),('Cupcakes','Caixa montada do seu jeito.','1486427944299-d1955d23e34d'),('Donuts','Fornada fresca toda manhã.','1551024601-bec78aea704b')], por=[('Feito na casa','Da massa à cobertura.'),('Encomenda fácil','Data, sabor e tamanho pelo WhatsApp.'),('Café especial','Coado ou expresso.')], hor=C),
 dict(id='pet', ramo='Pet shop e veterinário', nome='Seu Pet Shop', frase='Ele vai querer voltar.', desc='Banho, tosa e consulta para cães e gatos, com paciência e carinho.', hero='bloco', modo='cards', ft='DM', tx='DM', bg='#eaf5fa', fg='#0d2b3a', ac='#075f80', on='#fff', sf='#ffffff', capa='1587300003388-59208cc962cb', acao='Agendar', tit='O que a gente faz',
  itens=[('Banho e tosa','Produto certo para cada pelo.','1516734212186-a967f81ad0d7'),('Consulta','Avaliação, vacina e orientação.','1514888286974-6c03e2ca1dba'),('Leva e traz','A gente busca e devolve limpinho.','1450778869180-41d0601e046e')], por=[('Com calma','Sem pressa com pet medroso.'),('Você acompanha','Foto pelo WhatsApp quando fica pronto.'),('Cães e gatos','Horários separados.')], hor=S),
 dict(id='oficina', ramo='Oficina', nome='Sua Oficina', frase='Seu carro pronto. Sem surpresa.', desc='Revisão, freio, suspensão e motor. Orçamento antes de mexer.', hero='cheio', modo='lista', ft='Archivo', tx='Archivo', bg='#f3f3f0', fg='#15181c', ac='#c43d0c', on='#fff', sf='#ffffff', capa='1619642751034-765dfdf7c58e', acao='Pedir orçamento', tit='Serviços',
  itens=[('Revisão completa','Checagem de ponta a ponta antes da viagem.','1486262715619-67b85e0b08d3'),('Freio e suspensão','Barulho, vibração ou pedal baixo.','1530046339160-ce3e530c7d2f'),('Troca de óleo e filtros','Com o óleo certo para o seu motor.',None),('Carro e moto','Diagnóstico e manutenção.',None)], por=[('Orçamento antes','Só começa depois do seu ok.'),('Peça explicada','Você vê o que foi trocado.'),('Prazo combinado','Aviso no WhatsApp quando fica pronto.')], hor=S),
 dict(id='loja', ramo='Loja de roupas', nome='Sua Loja', frase='Chegou coleção nova.', desc='Roupa para toda a família. Escolha pelo site e separe pelo WhatsApp.', hero='arco', modo='cards', ft='Cormorant', tx='DM', bg='#ffffff', fg='#1c2321', ac='#1d4a43', on='#fff', sf='#f3f6f5', capa='1567401893414-76b7b1e5a7a5', acao='Separar peça', tit='Na arara',
  itens=[('Camisas','Do trabalho ao fim de semana.','1445205170230-053b83016050'),('Básicos','Camisetas em todas as cores.','1489987707025-afc232f7ea0f'),('Moletons','Do P ao GG.','1523381210434-271e8be1f52b')], por=[('Separe e prove','A gente guarda a peça para você.'),('Troca fácil','Não serviu, troca.'),('Novidade toda semana','Peça para receber as fotos.')], hor=S),
]
e = html.escape
def foto(pid, w, h):
    f = R / 'img' / f'{pid.split("-")[-1]}-{w}.webp'
    if not f.exists():
        b = subprocess.run(['curl','-sf','-m','60',f'https://images.unsplash.com/photo-{pid}?w={w}&h={h}&fit=crop&q=85&fm=jpg'], capture_output=True, check=True).stdout
        Image.open(io.BytesIO(b)).convert('RGB').save(f, quality=74, method=6)
    return '../img/' + f.name
IC = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm0 18.2a8.2 8.2 0 0 1-4.2-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8s-.4-.1-.6.1-.7.8-.8 1-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.2-.4.2-.4.7-1.3.1-.2 0-.3 0-.4l-.8-1.8c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2 5.2 5.2 0 0 0 1.1 2.8 11.9 11.9 0 0 0 4.6 4c1.7.7 2.4.8 3.2.7a2.8 2.8 0 0 0 1.8-1.3 2.3 2.3 0 0 0 .2-1.3c-.1-.1-.3-.2-.5-.3z"/></svg>'
CSS = open(Path(__file__).with_name('sitenoar-modelos.css')).read()
JS = open(Path(__file__).with_name('sitenoar-modelos.js')).read()
def pagina(m):
    tf, tp = F[m['ft']]; t4, t7, p7 = T[m['tx']]
    faces = f"@font-face{{font-family:T;src:url(../../fontes/{tf}.woff2) format('woff2');font-weight:{tp};font-display:swap}}@font-face{{font-family:X;src:url(../../fontes/{t4}.woff2) format('woff2');font-weight:400;font-display:swap}}@font-face{{font-family:X;src:url(../../fontes/{t7}.woff2) format('woff2');font-weight:700;font-display:swap}}"
    var = f":root{{--bg:{m['bg']};--fg:{m['fg']};--ac:{m['ac']};--on:{m['on']};--sf:{m['sf']};--pt:{tp}}}"
    msg = lambda x='': f"Oi! Vi o site e quero {m['acao'].lower()}" + (f": {x}." if x else '.')
    btn = lambda c, r, x='': f'<button type="button" class="{c}" data-msg="{e(msg(x))}">{IC if "wa" in c else ""}{e(r)}</button>'
    its = ''.join(f'<li{"" if f else " class=sf"}>' + (f'<img src="{foto(f,640,520)}" alt="" width="640" height="520" loading="lazy">' if f else '') + f'<div><h3>{e(n)}</h3><p>{e(d)}</p>{btn("link", m["acao"], n)}</div></li>' for n, d, f in m['itens'])
    por = ''.join(f'<li><h3>{e(a)}</h3><p>{e(b)}</p></li>' for a, b in m['por'])
    hor = ''.join(f'<tr data-d="{d}" data-a="{a}" data-f="{b}"><th scope="row">{e(r)}</th><td>{a[:2].lstrip("0")}h às {"0h" if b=="23:59" else b[:2]+"h"}</td></tr>' for d, r, a, b in m['hor'])
    capa = foto(m['capa'], 1000, 900)
    quero = f"https://wa.me/{WA}?text=" + __import__('urllib.parse').parse.quote(f"Oi! Vi o modelo de {m['ramo'].lower()} do Site no Ar e quero um site assim para meu comércio.")
    return f'''<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Modelo de site: {e(m['ramo'])} · Site no Ar</title>
<meta name="description" content="Veja como fica um site de 1 página para {e(m['ramo'].lower())}. Modelo de demonstração do Site no Ar.">
<meta name="robots" content="noindex"><meta name="theme-color" content="{m['bg']}"><link rel="icon" href="../../img/icone.png">
<meta property="og:title" content="Modelo de site: {e(m['ramo'])}"><meta property="og:description" content="Veja como o seu pode ficar. Modelo de demonstração do Site no Ar.">
<meta property="og:image" content="https://sitenoar-oficial.vercel.app/img/compartilhar.jpg"><meta property="og:locale" content="pt_BR">
<style>{faces}{var}{CSS}</style></head>
<body class="h-{m['hero']} i-{m['modo']}">
<div class="demo"><a href="../../#modelos">Voltar</a><span>Modelo de demonstração. Comércio fictício.</span></div>
<header class="hero"><img class="capa" src="{capa}" alt="" width="1000" height="900" fetchpriority="high"><div class="tx"><p class="marca">{e(m['nome'])}</p><h1>{e(m['frase'])}</h1><p class="desc">{e(m['desc'])}</p><p class="agora" hidden></p>{btn('btn wa', m['acao']+' no WhatsApp')}</div></header>
<main>
<section><h2>{e(m['tit'])}</h2><ul class="itens">{its}</ul></section>
<section class="faixa"><ul class="por">{por}</ul></section>
<section class="onde"><div><h2>Horário</h2><table>{hor}</table></div><div><h2>Onde fica</h2><p class="end">Rua do seu comércio, 123<br>Seu bairro, sua cidade</p><div class="mapa" role="img" aria-label="No seu site, aqui entra o mapa do seu endereço"><span>Aqui entra o mapa do seu endereço</span></div></div></section>
</main>
<footer><p>{e(m['nome'])}</p><small>Modelo feito por Site no Ar. Fotos ilustrativas do Unsplash.</small></footer>
<div class="quero"><a href="{e(quero)}" target="_blank" rel="noopener">{IC}Quero um site assim</a></div>
<dialog aria-labelledby="dt"><h2 id="dt">No seu site, este botão abre o seu WhatsApp</h2><p>O cliente já chega com a mensagem pronta:</p><blockquote></blockquote><a class="btn" href="{e(quero)}" target="_blank" rel="noopener">Quero um site assim</a><button type="button" class="fechar">Continuar olhando</button></dialog>
<script>{JS}</script></body></html>'''
for m in M:
    d = R / m['id']; d.mkdir(parents=True, exist_ok=True); (d / 'index.html').write_text(pagina(m), encoding='utf-8')
json.dump([[m['id'], m['ramo']] for m in M], open(Path(__file__).with_name('sitenoar-modelos.json'), 'w'), ensure_ascii=False)
print(len(M), 'modelos')
