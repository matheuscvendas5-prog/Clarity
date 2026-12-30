"""Gera os 7 reels da semana 01 como projetos HyperFrames.

Uso:  python3 gerar_semana.py            (gera vozes + index.html de todos)
      python3 gerar_semana.py 3          (só o vídeo 3)
Depois: check, snapshot e render com o CLI do HyperFrames.
"""
import json, os, re, shutil, subprocess, sys, html

AQUI = os.path.dirname(os.path.abspath(__file__))
VIDEOS = os.path.dirname(AQUI)
SFX_ORIG = os.path.join(VIDEOS, "01-bruna", "assets", "sfx")
GERAR_VOZ = os.path.join(VIDEOS, "01-bruna", "voz", "gerar.py")
LASH = os.path.join(VIDEOS, "02-gancho", "assets")
LOGO = os.path.join(VIDEOS, "..", "carrossel-fixado", "logo-texto.png")
TROCA = {"dʒiɾˈektʃ": "dʒiɾˈɛktʃi", "lˈiŋk": "lˈiŋki", "wˈatz ˈap": "wˈatsˌapi"}
SFX_DUR = {"whoosh-short": .57, "whoosh": .57, "error": 1.6, "click": .36, "pop": .72, "sparkle": 1.8, "impact-bass-1": 2.1}

# ---------------------------------------------------------------- sites de exemplo (fictícios)
SITES = {
    "barbearia": dict(nome="Navalha Fina", sub="Barbearia", cor1="#1d2b4f", cor2="#2f63ff",
                      itens=["Corte", "Barba", "Corte + barba"], horario="Ter a Sáb · 9h às 20h"),
    "restaurante": dict(nome="Sabor da Vila", sub="Restaurante", cor1="#7a2e12", cor2="#e8692a",
                        itens=["Prato do dia", "Marmita", "Sobremesa"], horario="Seg a Sáb · 11h às 15h"),
    "oficina": dict(nome="Auto Center Ponto", sub="Oficina", cor1="#222", cor2="#f2b705",
                    itens=["Revisão", "Freios", "Suspensão"], horario="Seg a Sex · 8h às 18h"),
    "lash": dict(nome="Studio Olhar", sub="Lash designer", cor1="#7a3b2a", cor2="#e8692a",
                 itens=["Brasileiro", "Fox Eyes", "5D"], horario="Ter a Sáb · 9h às 19h"),
}

def site_html(p, s, montar=False):
    S = SITES[s]
    esc = 'style="opacity:0"' if montar else ""
    itens = "".join(f'<div class="ms-li">{html.escape(i)}</div>' for i in S["itens"])
    return f'''<div class="ms" data-layout-ignore>
  <div id="{p}-topo" class="ms-topo" style="background:linear-gradient(130deg,{S['cor1']},{S['cor2']})" {esc}>
    <div class="ms-ex">site de exemplo</div><div class="ms-nome">{S['nome']}</div><div class="ms-sub">{S['sub']} · Zona Sul</div>
    <div class="ms-aberto">● Aberto agora</div></div>
  <div id="{p}-serv" class="ms-sec" {esc}><div class="ms-h">Serviços</div>{itens}</div>
  <div id="{p}-hor" class="ms-sec" {esc}><div class="ms-h">Horário</div><div class="ms-li">{S['horario']}</div></div>
  <div id="{p}-mapa" class="ms-sec" {esc}><div class="ms-mapa"><i></i></div><div class="ms-chegar">Como chegar</div></div>
</div>''', f'<div id="{p}-wa" class="ms-wa" {esc}>WhatsApp</div>'

def fone(p, s, montar=False, top=640, left=None, escala=1.3):
    st = f"top:{top}px;" + (f"left:{left}px;margin-left:0;" if left is not None else "")
    return f'<div id="{p}-fone" class="fone" style="{st}transform-origin:50% 0;scale:{escala}"><div id="{p}-tela" class="tela">{site_html(p, s, montar)[0]}</div>{site_html(p, s, montar)[1]}</div>'

def perfil(p, top=700, link=None, left=120, largura=710, nicho="Barbearia · Zona Sul", ini="B"):
    lk = (f'<div id="{p}-link" class="pf-link cheio">🔗 {html.escape(link)}</div>' if link
          else f'<div id="{p}-link" class="pf-link vazio">link na bio <b>nenhum</b></div>')
    return f'''<div id="{p}-perfil" class="pf" style="top:{top}px;left:{left}px;width:{largura}px">
  <div class="pf-topo"><div class="pf-av">{ini}</div><div><div class="pf-b1"></div><div class="pf-b2"></div></div></div>
  <div class="pf-bio">{html.escape(nicho)}</div>{lk}</div>'''

# ---------------------------------------------------------------- roteiros
V = {
 1: dict(pasta="03-antes-depois", cenas=[
   dict(fala="Antes: só Instagram. Depois: site no ar.", titulo="Antes: só Instagram.<br>Depois: <b>site no ar.</b>", visual="dividido"),
   dict(fala="Esse é o perfil de quase todo comércio de bairro.", titulo="O perfil de quase todo <b>comércio de bairro.</b>", visual="perfil"),
   dict(fala="Agora olha com um site de uma página.", titulo="Agora com um <b>site de 1 página.</b>", visual="fone_rolar"),
   dict(fala="Serviços, horário, mapa e botão de WhatsApp.", titulo="Serviços · horário ·<br>mapa · <b>WhatsApp</b>", visual="fone_destacar",
        marcas=["Serviços", "horário", "mapa", "botão"]),
   dict(fala="Qual dos dois você escolheria? Comenta SITE.", titulo="Qual dos dois você escolheria?", visual="cta")]),
 2: dict(pasta="04-demo-montando", cenas=[
   dict(fala="Olha um site de comércio sendo montado, parte por parte.", titulo="Olha um site de comércio <b>sendo montado.</b>", visual="fone_hook"),
   dict(fala="Primeiro, o nome e uma foto boa.", titulo="Primeiro, <b>o nome.</b>", visual="montar", secoes=["topo"]),
   dict(fala="Depois, os serviços.", titulo="Depois, <b>os serviços.</b>", visual="montar", secoes=["serv"]),
   dict(fala="O horário, que mostra se tá aberto agora.", titulo="O horário, <b>aberto agora.</b>", visual="montar", secoes=["hor"]),
   dict(fala="O mapa, com o caminho.", titulo="O mapa, <b>com o caminho.</b>", visual="montar", secoes=["mapa"]),
   dict(fala="E o botão que já abre o WhatsApp.", titulo="E o botão do <b>WhatsApp.</b>", visual="montar", secoes=["wa"], tocar=True),
   dict(fala="Pronto. Quer um desse? Comenta SITE.", titulo="Pronto. <b>Quer um desse?</b>", visual="cta")]),
 3: dict(pasta="05-dor-google", cenas=[
   dict(fala="Seu cliente te procurou agora. E não te achou.", titulo="Seu cliente te procurou.<br><b>Não te achou.</b>", visual="busca"),
   dict(fala="Ele achou outro.", titulo="Ele <b>achou outro.</b>", visual="busca_outro"),
   dict(fala="E foi lá.", titulo="E <b>foi lá.</b>", visual="seta"),
   dict(fala="Com um site, você aparece com endereço, horário e WhatsApp.", titulo="Com um site, <b>você aparece.</b>",
        visual="fone_destacar", marcas=["endereço", "horário", "WhatsApp"], ordem=["mapa", "hor", "wa"]),
   dict(fala="Não quer perder esse cliente? Comenta SITE.", titulo="Não quer perder <b>esse cliente?</b>", visual="cta")]),
 4: dict(pasta="06-bastidor-lash", cenas=[
   dict(fala="Olha como eu fiz o catálogo de uma lash designer.", titulo="Como eu fiz o catálogo de uma <b>lash designer.</b>", visual="lash_hook"),
   dict(fala="Ela me mandou as fotos e a lista de técnicas pelo WhatsApp.", titulo="Ela mandou fotos e técnicas <b>pelo WhatsApp.</b>", visual="lash_fotos"),
   dict(fala="Eu montei um card pra cada técnica, com foto.", titulo="Um card pra <b>cada técnica.</b>", visual="lash_card"),
   dict(fala="Em cada uma, um botão que já manda a técnica escolhida.", titulo="Um botão que já manda <b>a técnica escolhida.</b>", visual="lash_msg"),
   dict(fala="E o link foi pra bio.", titulo="E o link <b>foi pra bio.</b>", visual="link_bio"),
   dict(fala="Quer um assim? Comenta SITE.", titulo="Quer um <b>assim?</b>", visual="cta")]),
 5: dict(pasta="07-o-que-vem", cenas=[
   dict(fala="O que vem num site de uma página?", titulo="O que vem num site de <b>1 página?</b>", visual="check_hook"),
   dict(fala="Seus serviços ou produtos. Fotos do seu trabalho. Horário e mapa. E o botão de WhatsApp com a mensagem pronta.",
        titulo="Tudo numa <b>página só.</b>", visual="checklist", marcas=["Seus", "Fotos", "Horário", "mapa", "botão"]),
   dict(fala="No ar em cinco dias úteis.", titulo="No ar em<br><b>5 dias úteis.</b>", visual="prazo"),
   dict(fala="Quer saber quanto custa? Chama no direct.", titulo="Quer saber <b>quanto custa?</b>", visual="cta_direct")]),
 6: dict(pasta="08-erro-comum", cenas=[
   dict(fala="O erro de quem só tem Instagram.", titulo="O erro de quem só tem <b>Instagram.</b>", visual="direct_hook"),
   dict(fala="O cliente pergunta preço, horário, endereço...", titulo="O cliente pergunta <b>tudo no direct.</b>", visual="direct", marcas=["preço", "horário", "endereço"]),
   dict(fala="E fica esperando você responder.", titulo="E fica <b>esperando.</b>", visual="relogio"),
   dict(fala="Num site, ele vê tudo sozinho.", titulo="Num site, ele vê <b>tudo sozinho.</b>", visual="fone_rolar"),
   dict(fala="E já chama decidido.", titulo="E já chama <b>decidido.</b>", visual="fone_tocar"),
   dict(fala="Comenta SITE.", titulo="Seu comércio só tem <b>Instagram?</b>", visual="cta")]),
 7: dict(pasta="09-chamada", cenas=[
   dict(fala="Quer um desse pro seu comércio?", titulo="Quer um desse pro seu <b>comércio?</b>", visual="fone_hook"),
   dict(fala="Salão, barbearia, restaurante, oficina...", titulo="Pra qualquer <b>comércio local.</b>", visual="nichos",
        marcas=["Salão", "barbearia", "restaurante", "oficina"]),
   dict(fala="Comenta SITE aqui embaixo, que eu te chamo e te mostro como fica o seu.", titulo="Eu te chamo e te mostro <b>como fica o seu.</b>", visual="cta")]),
}

CSS = r'''
:root{--navy:#000b2e;--navy2:#06205e;--verde:#2ee04a;--azul:#2f63ff;--branco:#fff;--cinza:#aab8d8}
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:1080px;height:1920px;overflow:hidden;background:var(--navy)}
#root{position:relative;width:100%;height:100%;font-family:Montserrat,sans-serif;color:#fff}
.cena{position:absolute;inset:0;overflow:hidden}
.fundo{position:absolute;inset:0}
.logo{position:absolute;left:120px;top:250px;height:64px;opacity:.95}
.tit{position:absolute;left:120px;top:340px;width:740px;font-weight:800;font-size:76px;line-height:1.04;letter-spacing:-.025em}
.tit b{color:var(--verde)}
.tit .w{display:inline-block}
.fone{position:absolute;left:50%;width:360px;height:600px;margin-left:-180px;border:11px solid #0b1430;border-radius:48px;background:#fff;overflow:hidden;box-shadow:0 0 70px rgba(46,224,74,.22)}
.fone .tela{position:absolute;left:0;top:0;width:338px}
.fone .ms-wa{position:absolute}
.ms{font-family:Inter,sans-serif;color:#1b2333;padding-bottom:90px}
.ms-wa{z-index:3}
.ms-topo{position:relative;padding:30px 22px 22px;color:#fff}
.ms-ex{position:absolute;right:12px;top:10px;font-size:13px;background:rgba(0,0,0,.3);border-radius:99px;padding:3px 10px}
.ms-nome{font-family:Montserrat;font-weight:800;font-size:30px;line-height:1.05}
.ms-sub{font-size:17px;opacity:.9;margin-top:4px}
.ms-aberto{display:inline-block;margin-top:12px;background:#fff;color:#14843a;font-weight:700;font-size:15px;border-radius:99px;padding:5px 12px}
.ms-sec{margin:12px 14px 0;padding:14px 16px;border-radius:16px;background:#f2f5fb}
.ms-h{font-family:Montserrat;font-weight:800;font-size:19px;margin-bottom:6px}
.ms-li{font-size:17px;padding:5px 0;border-bottom:1px solid #e1e6f0}
.ms-li:last-child{border:0}
.ms-mapa{height:96px;border-radius:12px;background:repeating-linear-gradient(0deg,#e3e9f4 0 2px,transparent 2px 26px),repeating-linear-gradient(90deg,#e3e9f4 0 2px,transparent 2px 26px),#eef2f9;position:relative}
.ms-mapa i{position:absolute;left:50%;top:50%;width:26px;height:26px;margin:-22px 0 0 -13px;border-radius:50% 50% 50% 0;transform:rotate(-45deg);background:#e5484d}
.ms-chegar{margin-top:10px;font-weight:700;font-size:17px;color:#1f4fd6}
.ms-wa{position:absolute;left:14px;right:14px;bottom:14px;height:58px;border-radius:99px;background:#148a43;color:#fff;font-weight:800;font-size:22px;display:flex;align-items:center;justify-content:center;font-family:Inter}
.destaque-on{outline:4px solid var(--verde);outline-offset:2px}
.pf{position:absolute;background:#fff;color:#1b2333;border-radius:32px;padding:34px;font-family:Inter,sans-serif}
.pf-topo{display:flex;align-items:center;gap:24px}
.pf-av{width:110px;height:110px;border-radius:50%;background:linear-gradient(130deg,#1d2b4f,#2f63ff);color:#fff;font:800 50px Montserrat;display:flex;align-items:center;justify-content:center;flex:none}
.pf-b1{width:260px;height:28px;border-radius:99px;background:#dfe5f0}
.pf-b2{width:170px;height:22px;border-radius:99px;background:#eceff6;margin-top:12px}
.pf-bio{font-size:30px;margin-top:24px}
.pf-link{margin-top:20px;height:68px;border-radius:16px;display:flex;align-items:center;padding:0 22px;font-size:28px;font-weight:700}
.pf-link.vazio{border:3px dashed #c6cedd;color:#6b7690;justify-content:space-between}
.pf-link.vazio b{background:#fde2e1;color:#b3261e;border-radius:99px;padding:4px 16px;font-size:28px}
.pf-link.cheio{background:#eaf9ee;color:#14843a}
.rot{position:absolute;font-weight:800;font-size:40px}
.busca{position:absolute;left:120px;width:740px;height:96px;border-radius:99px;background:#fff;color:#4a5568;display:flex;align-items:center;gap:20px;padding:0 34px;font:400 34px Inter}
.res{position:absolute;left:120px;width:740px;height:96px;border-radius:22px;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.14);display:flex;align-items:center;padding:0 30px;font:600 32px Inter;gap:18px}
.res i{width:40px;height:40px;border-radius:10px;background:rgba(255,255,255,.15);flex:none}
.res.sua{border:3px dashed rgba(255,255,255,.3);background:none;color:var(--cinza);font-weight:400}
.chk{position:absolute;left:120px;width:740px;height:96px;border-radius:24px;background:rgba(255,255,255,.07);display:flex;align-items:center;gap:24px;padding:0 28px;font:600 36px Inter}
.chk i{width:56px;height:56px;border-radius:50%;border:4px solid rgba(255,255,255,.3);flex:none;display:flex;align-items:center;justify-content:center;font-style:normal;font-size:30px;color:#00103a}
.bolha{position:absolute;left:120px;max-width:600px;background:#262b3d;border-radius:30px 30px 30px 8px;padding:24px 30px;font:500 36px Inter}
.bolha.eu{left:auto;right:240px;background:#2f63ff;border-radius:30px 30px 8px 30px}
.bolha.wa{left:auto;right:240px;background:#dcf8c6;color:#111;border-radius:22px 22px 6px 22px;font-size:32px;max-width:640px}
.cta{position:absolute;left:120px;top:820px;font-weight:900;font-size:140px;line-height:.95;letter-spacing:-.03em}
.cta .cx{display:inline-block;margin-top:20px;border-radius:26px;padding:6px 34px 16px;background:linear-gradient(100deg,var(--verde),#1fc8a0 60%,var(--azul));color:#00103a}
.grande{position:absolute;left:120px;font-weight:900;color:var(--verde);letter-spacing:-.05em;line-height:.85}
'''

def palavras(t):
    # envolve palavras (fora de tags) em spans para a entrada palavra a palavra
    out, i = [], 0
    for tok in re.split(r'(<[^>]+>)', t):
        if tok.startswith('<'): out.append(tok); continue
        out.append(re.sub(r'(\S+)', r'<span class="w">\1</span>', tok))
    return ''.join(out)

def gerar(num):
    cfg = V[num]; proj = os.path.join(VIDEOS, cfg["pasta"]); A = os.path.join(proj, "assets")
    os.makedirs(os.path.join(A, "voz"), exist_ok=True); os.makedirs(os.path.join(A, "sfx"), exist_ok=True)
    for f in os.listdir(SFX_ORIG): shutil.copy(os.path.join(SFX_ORIG, f), os.path.join(A, "sfx", f))
    shutil.copy(LOGO, os.path.join(A, "logo.png"))
    for f in ("site-catalogo.png", "card-b.png", "avatar.jpg"): shutil.copy(os.path.join(LASH, f), os.path.join(A, f))
    for f in ("brasileiro.jpg", "5d-beauty.jpg", "express.jpg"):
        shutil.copy(os.path.join(VIDEOS, "..", "..", "bruna-bio", "img", f), os.path.join(A, f))
    for f in ("hyperframes.json", "package.json", "CLAUDE.md", "AGENTS.md"):
        shutil.copy(os.path.join(VIDEOS, "02-gancho", f), os.path.join(proj, f))
    json.dump({"id": cfg["pasta"], "name": cfg["pasta"]}, open(os.path.join(proj, "meta.json"), "w"))
    # vozes
    falas = [{"fala": c["fala"], "troca": TROCA} for c in cfg["cenas"]]
    fj = os.path.join(proj, "falas.json"); json.dump(falas, open(fj, "w"), ensure_ascii=False, indent=1)
    subprocess.run([sys.executable, GERAR_VOZ, fj, os.path.join(A, "voz"), "pm_alex", "1.1"], check=True, capture_output=True)
    durs = []
    for i in range(1, len(falas) + 1):
        d = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", os.path.join(A, "voz", f"n{i}.wav")], capture_output=True, text=True).stdout
        durs.append(float(d))
    # tempos
    cenas, t = [], 0.0
    for i, (c, d) in enumerate(zip(cfg["cenas"], durs)):
        ultima = i == len(durs) - 1
        dur = round(max(d + (2.6 if ultima else 1.0), 2.4), 2)
        cenas.append(dict(c, ini=round(t, 2), dur=dur, voz=d, vini=round(t + 0.12, 2))); t += dur
    total = round(t, 2)
    html_c, js, aud = [], [], []
    sfx = []
    def marca(c, sub):
        # instante aproximado em que a palavra é falada (proporção de caracteres)
        k = c["fala"].find(sub); k = max(k, 0)
        return round(c["vini"] + c["voz"] * (k / max(len(c["fala"]), 1)), 2)
    for n, c in enumerate(cenas, 1):
        p = f"s{n}"; t0 = c["ini"]; fundo = "var(--navy)" if n % 2 else "var(--navy2)"
        partes = [f'<div class="fundo" style="background:radial-gradient(110% 60% at 85% 10%,{"#06205e" if n%2 else "#0a2c7a"},{fundo} 70%)"></div>',
                  f'<img class="logo" src="assets/logo.png" alt="">',
                  f'<h1 id="{p}-tit" class="tit">{palavras(c["titulo"])}</h1>']
        hook = n == 1
        if not hook:
            js.append(f'tl.fromTo("#{p}-tit .w",{{opacity:0,filter:"blur(6px)"}},{{opacity:1,filter:"blur(0px)",duration:.14,stagger:.06,ease:"power4.out"}},{t0+0.05});')
            sfx.append(("whoosh-short", t0, .35))
        vis = c["visual"]; s = {1: "barbearia", 2: "barbearia", 3: "barbearia", 6: "restaurante", 7: "barbearia"}.get(num, "barbearia")
        if vis in ("fone_hook",):
            partes.append(fone(p, s))
            js.append(f'tl.fromTo("#{p}-fone",{{y:0}},{{y:-20,duration:{c["dur"]},ease:"none"}},{t0});')
        elif vis == "dividido":
            partes.append(f'<div class="rot" style="left:120px;top:620px;color:var(--cinza)">Antes</div><div class="rot" style="left:560px;top:620px;color:var(--verde)">Depois</div>')
            partes.append(perfil(p, top=690, left=120, largura=400).replace('class="pf"', 'class="pf" style="transform:scale(.82);transform-origin:0 0"', 1) if False else
                          perfil(p, top=690, left=100, largura=430))
            partes[-1] = partes[-1].replace(f'id="{p}-perfil" class="pf" style="', f'id="{p}-perfil" class="pf" style="scale:.86;transform-origin:0 0;')
            partes.append(fone(p, s, top=690, left=560, escala=.92))
            js.append(f'tl.fromTo("#{p}-fone",{{y:0}},{{y:-14,duration:{c["dur"]},ease:"none"}},{t0});')
        elif vis == "perfil":
            partes.append(perfil(p, top=760))
            js.append(f'tl.fromTo("#{p}-perfil",{{y:140,opacity:0}},{{y:0,opacity:1,duration:.6,ease:"expo.out"}},{t0+.1});')
            m = round(c["vini"] + c["voz"] * .8, 2)
            js.append(f'tl.fromTo("#{p}-link",{{scale:1}},{{scale:1.06,duration:.2,yoyo:true,repeat:1,ease:"power2.out"}},{m});'); sfx.append(("error", m, .18))
        elif vis in ("fone_rolar", "fone_destacar", "fone_tocar"):
            partes.append(fone(p, s))
            js.append(f'tl.fromTo("#{p}-fone",{{y:600,opacity:0}},{{y:0,opacity:1,duration:.6,ease:"expo.out"}},{t0+.05});')
            if vis == "fone_rolar":
                js.append(f'tl.fromTo("#{p}-tela",{{y:0}},{{y:-120,duration:{max(c["dur"]-.9,.6)},ease:"power2.inOut"}},{t0+.7});')
            if vis == "fone_destacar":
                ordem = c.get("ordem", ["serv", "hor", "mapa", "wa"])
                for sec, mk in zip(ordem, c["marcas"]):
                    m = marca(c, mk)
                    js.append(f'tl.fromTo("#{p}-{sec}",{{outlineColor:"rgba(46,224,74,0)",outlineWidth:4,outlineStyle:"solid",outlineOffset:2,scale:1}},{{outlineColor:"rgba(46,224,74,1)",scale:1.04,duration:.18,ease:"power2.out"}},{m});')
                    js.append(f'tl.to("#{p}-{sec}",{{outlineColor:"rgba(46,224,74,0)",scale:1,duration:.25,ease:"power2.in"}},{round(m+.7,2)});')
                    sfx.append(("pop", m, .25))
            if vis == "fone_tocar":
                m = round(c["vini"] + c["voz"] * .55, 2)
                js.append(f'tl.to("#{p}-wa",{{scale:.92,duration:.12,ease:"power2.in"}},{m});tl.to("#{p}-wa",{{scale:1,duration:.2,ease:"power2.out"}},{round(m+.12,2)});')
                sfx.append(("click", m, .6))
        elif vis == "montar":
            partes.append(fone(p, s, montar=True))
            prev = {"topo": [], "serv": ["topo"], "hor": ["topo", "serv"], "mapa": ["topo", "serv", "hor"], "wa": ["topo", "serv", "hor", "mapa"]}[c["secoes"][0]]
            for sec in prev: js.append(f'tl.set("#{p}-{sec}",{{opacity:1}},{t0});')
            for sec in c["secoes"]:
                m = round(c["vini"] + c["voz"] * .25, 2)
                js.append(f'tl.fromTo("#{p}-{sec}",{{opacity:0,y:30,scale:.95}},{{opacity:1,y:0,scale:1,duration:.45,ease:"expo.out"}},{m});'); sfx.append(("pop", m, .3))
            if c.get("tocar"):
                m = round(c["vini"] + c["voz"] * .75, 2)
                js.append(f'tl.to("#{p}-wa",{{scale:.92,duration:.12,ease:"power2.in"}},{m});tl.to("#{p}-wa",{{scale:1,duration:.2,ease:"power2.out"}},{round(m+.12,2)});'); sfx.append(("click", m, .6))
        elif vis in ("busca", "busca_outro"):
            q = "barbearia perto de mim"
            letras = "".join(f'<span class="q">{html.escape(ch)}</span>' for ch in q)
            partes.append(f'<div class="busca" style="top:680px"><svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="#4a5568" stroke-width="2.4" stroke-linecap="round"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/></svg><span>{letras}</span></div>')
            nomes = ["Barbearia Central", "Barber Club", "Corte &amp; Cia"]
            for k, nm in enumerate(nomes):
                partes.append(f'<div id="{p}-r{k}" class="res" style="top:{800+k*106}px"><i></i>{nm}</div>')
            if vis == "busca":
                partes.append(f'<div id="{p}-sua" class="res sua" style="top:{800+3*106}px">Seu comércio: não aparece</div>')
                js.append(f'tl.fromTo("#{p}-tit .w",{{opacity:1}},{{opacity:1,duration:.01}},0);')
                js.append(f'tl.fromTo("#{p} .q",{{opacity:0}},{{opacity:1,duration:.01,stagger:.035}},{t0+.1});')
                for k in range(3): js.append(f'tl.fromTo("#{p}-r{k}",{{opacity:0,x:-40}},{{opacity:1,x:0,duration:.35,ease:"expo.out"}},{round(t0+1.0+k*.15,2)});')
                m = marca(c, "não te achou")
                js.append(f'tl.fromTo("#{p}-sua",{{opacity:0}},{{opacity:1,duration:.3}},{m});'); sfx.append(("error", m, .18))
            else:
                js.append(f'tl.fromTo("#{p}-r0",{{scale:1,borderColor:"rgba(255,255,255,.14)"}},{{scale:1.05,borderColor:"#2ee04a",duration:.25,ease:"power2.out"}},{t0+.3});')
                sfx.append(("click", t0 + .3, .5))
        elif vis == "seta":
            partes.append(f'''<div id="{p}-a" class="res" style="top:860px;width:280px;justify-content:center">Cliente</div>
<div id="{p}-b" class="res" style="top:860px;left:530px;width:280px;justify-content:center;border-color:#e5484d">Concorrente</div>
<svg id="{p}-s" style="position:absolute;left:420px;top:880px" width="120" height="60" viewBox="0 0 120 60"><path d="M5 30h100M85 10l20 20-20 20" stroke="#2ee04a" stroke-width="8" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>
<div id="{p}-x" class="res sua" style="top:1010px;width:720px">Seu comércio ficou de fora</div>''')
            js.append(f'tl.fromTo("#{p}-s",{{opacity:0,x:-40}},{{opacity:1,x:0,duration:.35,ease:"expo.out"}},{t0+.2});')
            js.append(f'tl.fromTo("#{p}-x",{{opacity:0}},{{opacity:1,duration:.3}},{t0+.5});')
        elif vis == "lash_hook":
            partes.append(f'<div id="{p}-fone" class="fone" style="top:640px;transform-origin:50% 0;scale:1.3"><img id="{p}-tela" class="tela" src="assets/site-catalogo.png" alt=""></div>')
            js.append(f'tl.fromTo("#{p}-tela",{{y:0}},{{y:-260,duration:{c["dur"]},ease:"power1.inOut"}},{t0});')
        elif vis == "lash_fotos":
            partes.append(f'''<div id="{p}-chat" style="position:absolute;left:120px;top:720px;width:740px;height:520px;border-radius:32px;background:#ece5dd;overflow:hidden">
<div style="height:90px;background:#075e54;display:flex;align-items:center;padding:0 30px;font:700 30px Inter">WhatsApp</div></div>''')
            for k, f in enumerate(["brasileiro.jpg", "5d-beauty.jpg", "express.jpg"]):
                partes.append(f'<img id="{p}-f{k}" src="assets/{f}" style="position:absolute;left:{170+k*230}px;top:840px;width:200px;height:200px;object-fit:cover;border-radius:18px;border:6px solid #dcf8c6">')
                js.append(f'tl.fromTo("#{p}-f{k}",{{opacity:0,y:40}},{{opacity:1,y:0,duration:.35,ease:"expo.out"}},{round(t0+.4+k*.35,2)});'); sfx.append(("pop", round(t0 + .4 + k * .35, 2), .22))
            partes.append(f'<div id="{p}-lista" class="bolha wa" style="top:1080px">Brasileiro, Fox Eyes, 5D, Sirena, Express, 4D</div>')
            m = marca(c, "lista"); js.append(f'tl.fromTo("#{p}-lista",{{opacity:0,y:30}},{{opacity:1,y:0,duration:.35,ease:"expo.out"}},{m});'); sfx.append(("pop", m, .3))
        elif vis == "lash_card":
            partes.append(f'<img id="{p}-card" src="assets/card-b.png" style="position:absolute;left:120px;top:760px;width:740px;border-radius:30px">')
            js.append(f'tl.fromTo("#{p}-card",{{opacity:0,scale:.6,y:120}},{{opacity:1,scale:1,y:0,duration:.6,ease:"expo.out"}},{t0+.15});')
        elif vis == "lash_msg":
            partes.append(f'<img id="{p}-card" src="assets/card-b.png" style="position:absolute;left:220px;top:620px;width:540px;border-radius:30px">')
            partes.append(f'<div id="{p}-msg" class="bolha wa" style="top:1060px">Oi! Quero agendar Fox Eyes</div>')
            m = round(c["vini"] + c["voz"] * .45, 2)
            js.append(f'tl.to("#{p}-card",{{scale:.97,duration:.12,ease:"power2.in"}},{m});tl.to("#{p}-card",{{scale:1,duration:.2}},{round(m+.12,2)});'); sfx.append(("click", m, .6))
            js.append(f'tl.fromTo("#{p}-msg",{{opacity:0,y:40}},{{opacity:1,y:0,duration:.35,ease:"expo.out"}},{round(m+.35,2)});'); sfx.append(("pop", round(m + .35, 2), .35))
        elif vis == "link_bio":
            partes.append(perfil(p, top=760, link="catálogo no ar", nicho="Lash designer · Zona Sul", ini="L"))
            js.append(f'tl.fromTo("#{p}-perfil",{{y:140,opacity:0}},{{y:0,opacity:1,duration:.5,ease:"expo.out"}},{t0+.05});')
            m = marca(c, "link"); js.append(f'tl.fromTo("#{p}-link",{{opacity:0,scale:.85}},{{opacity:1,scale:1,duration:.4,ease:"back.out(1.4)"}},{m});'); sfx.append(("sparkle", m, .3))
        elif vis in ("check_hook", "checklist"):
            itens = ["Serviços ou produtos", "Fotos", "Horário", "Mapa", "Botão de WhatsApp"]
            for k, it in enumerate(itens):
                partes.append(f'<div id="{p}-c{k}" class="chk" style="top:{720+k*112}px"><i id="{p}-i{k}"></i>{it}</div>')
            if vis == "checklist":
                for k, mk in enumerate(c["marcas"]):
                    m = marca(c, mk)
                    js.append(f'tl.fromTo("#{p}-i{k}",{{backgroundColor:"rgba(46,224,74,0)",borderColor:"rgba(255,255,255,.3)"}},{{backgroundColor:"#2ee04a",borderColor:"#2ee04a",duration:.15}},{m});')
                    js.append(f'tl.fromTo("#{p}-c{k}",{{scale:1}},{{scale:1.03,duration:.12,yoyo:true,repeat:1}},{m});'); sfx.append(("pop", m, .25))
                    partes[-5 + k] = partes[-5 + k]  # sem mudança
                partes = [x.replace('<i id', '<i style="" id') for x in partes]
        elif vis == "prazo":
            partes.append(f'<div id="{p}-n" class="grande" style="top:760px;font-size:420px">5</div><div id="{p}-d" class="rot" style="left:420px;top:900px;font-size:90px;line-height:1">dias<br>úteis</div>')
            js.append(f'tl.fromTo("#{p}-n",{{opacity:0,scale:1.3}},{{opacity:1,scale:1,duration:.4,ease:"expo.out"}},{t0+.1});')
            js.append(f'tl.fromTo("#{p}-d",{{opacity:0,x:40}},{{opacity:1,x:0,duration:.35,ease:"expo.out"}},{t0+.35});'); sfx.append(("impact-bass-1", t0 + .1, .3))
        elif vis in ("direct_hook", "direct"):
            msgs = ["Quanto custa?", "Que horas abre?", "Onde fica?"]
            for k, mm in enumerate(msgs):
                partes.append(f'<div id="{p}-m{k}" class="bolha" style="top:{760+k*150}px">{mm}</div>')
            if vis == "direct":
                for k, mk in enumerate(c["marcas"]):
                    m = marca(c, mk); js.append(f'tl.fromTo("#{p}-m{k}",{{opacity:0,y:30}},{{opacity:1,y:0,duration:.3,ease:"expo.out"}},{m});'); sfx.append(("pop", m, .3))
        elif vis == "relogio":
            partes.append(f'''<svg style="position:absolute;left:390px;top:760px" width="300" height="300" viewBox="0 0 100 100"><circle cx="50" cy="50" r="44" fill="none" stroke="#2ee04a" stroke-width="5"/>
<line id="{p}-pt" x1="50" y1="50" x2="50" y2="18" stroke="#fff" stroke-width="5" stroke-linecap="round" style="transform-origin:50px 50px"/></svg>
<div id="{p}-v" class="res sua" style="top:1110px;justify-content:center">Visto · sem resposta</div>''')
            js.append(f'tl.fromTo("#{p}-pt",{{rotation:0}},{{rotation:720,duration:{c["dur"]},ease:"none",svgOrigin:"50 50"}},{t0});')
            js.append(f'tl.fromTo("#{p}-v",{{opacity:0}},{{opacity:1,duration:.3}},{t0+.6});')
        elif vis == "nichos":
            for k, (sk, mk) in enumerate(zip(["lash", "barbearia", "restaurante", "oficina"], c["marcas"])):
                x = 120 + k * 190
                partes.append(f'<div id="{p}-n{k}" class="fone" style="top:{760 + (k % 2) * 60}px;left:{x}px;margin-left:0;scale:.5;transform-origin:0 0"><div class="tela">{site_html(f"{p}n{k}", sk)[0]}</div>{site_html(f"{p}n{k}", sk)[1]}</div>')
                m = marca(c, mk); js.append(f'tl.fromTo("#{p}-n{k}",{{opacity:0,y:60}},{{opacity:1,y:0,duration:.35,ease:"expo.out"}},{m});'); sfx.append(("pop", m, .25))
        elif vis in ("cta", "cta_direct"):
            txt = "Chama no<br><span class=\"cx\">direct</span>" if vis == "cta_direct" else "Comenta<br><span class=\"cx\">SITE</span>"
            partes.append(f'<div id="{p}-cta" class="cta" style="font-size:{120 if vis == "cta_direct" else 140}px" data-hold>{txt}</div>')
            m = marca(c, "Comenta") if "Comenta" in c["fala"] else marca(c, "Chama")
            js.append(f'tl.fromTo("#{p}-cta",{{opacity:0,y:60,filter:"blur(8px)"}},{{opacity:1,y:0,filter:"blur(0px)",duration:.35,ease:"expo.out"}},{m});')
            sfx.append(("impact-bass-1", m, .4))
        html_c.append(f'<div id="{p}" class="cena clip" data-start="{c["ini"]}" data-duration="{c["dur"]}" data-track-index="0">\n{chr(10).join(partes)}\n</div>')
        aud.append(f'<audio id="voz{n}" class="clip" src="assets/voz/n{n}.wav" data-start="{c["vini"]}" data-duration="{round(c["voz"],2)}" data-track-index="2" data-volume="1"></audio>')
    for k, (nm, st, vol) in enumerate(sfx, 1):
        aud.append(f'<audio id="sfx{k}" class="clip" src="assets/sfx/{nm}.mp3" data-start="{round(st,2)}" data-duration="{SFX_DUR[nm]}" data-track-index="{3 + k % 3}" data-volume="{vol}"></audio>')
    doc = f'''<!doctype html>
<html lang="pt-BR"><head><meta charset="UTF-8"><meta name="viewport" content="width=1080, height=1920">
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>{CSS}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{total}" data-width="1080" data-height="1920">
{chr(10).join(html_c)}
{chr(10).join(aud)}
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(js)}
window.__timelines = window.__timelines || {{}};
window.__timelines["main"] = tl;
</script></body></html>'''
    open(os.path.join(proj, "index.html"), "w").write(doc)
    print(cfg["pasta"], "duração", total, "s")

if __name__ == "__main__":
    nums = [int(a) for a in sys.argv[1:]] or list(V)
    for n in nums: gerar(n)
