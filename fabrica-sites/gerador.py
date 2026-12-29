"""Gerador de sites de 1 página a partir de clientes/<nome>/dados.json.

Ninguém precisa editar este arquivo para criar ou mudar um cliente:
tudo (textos, cores, fotos, horários) vem do dados.json.
"""
from __future__ import annotations

import html
import json
import re
import shutil
import unicodedata
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from urllib.parse import quote

RAIZ = Path(__file__).resolve().parent
MODELO = RAIZ / "modelo"
CLIENTES = RAIZ / "clientes"

PENDENTE = "a confirmar"
DIAS = ["seg", "ter", "qua", "qui", "sex", "sab", "dom"]
DIAS_NOME = {"seg": "Seg", "ter": "Ter", "qua": "Qua", "qui": "Qui", "sex": "Sex",
             "sab": "Sáb", "dom": "Dom"}
DIAS_SCHEMA = {"seg": "Monday", "ter": "Tuesday", "qua": "Wednesday", "qui": "Thursday",
               "sex": "Friday", "sab": "Saturday", "dom": "Sunday"}

# Cada visual: fontes, tipo de negócio para o Google e textos padrão.
VISUAIS = {
    "alimentacao": {
        "fontes": [("Fraunces", "fraunces", 600), ("Fraunces", "fraunces", 700),
                   ("DM Sans", "dm-sans", 400), ("DM Sans", "dm-sans", 500),
                   ("DM Sans", "dm-sans", 700)],
        "schema": "Restaurant",
        "textos": {"titulo_itens": "Cardápio", "botao_whatsapp": "Pedir pelo WhatsApp",
                   "botao_topo": "Pedir", "ver_itens": "Ver cardápio",
                   "mensagem_whatsapp": "Olá! Vi o site e gostaria de fazer um pedido.",
                   "titulo_diferenciais": "Por que pedir aqui", "titulo_fotos": "Da nossa cozinha"},
    },
    "beleza": {
        "fontes": [("Cormorant Garamond", "cormorant-garamond", 500),
                   ("Cormorant Garamond", "cormorant-garamond", 600),
                   ("Jost", "jost", 300), ("Jost", "jost", 400), ("Jost", "jost", 500)],
        "schema": "BeautySalon",
        "textos": {"titulo_itens": "Serviços", "botao_whatsapp": "Agendar pelo WhatsApp",
                   "botao_topo": "Agendar", "ver_itens": "Ver serviços",
                   "mensagem_whatsapp": "Olá! Vi o site e gostaria de agendar um horário.",
                   "titulo_diferenciais": "O nosso cuidado", "titulo_fotos": "Nosso espaço"},
    },
    "servicos": {
        "fontes": [("Archivo", "archivo", 400), ("Archivo", "archivo", 600),
                   ("Archivo", "archivo", 800)],
        "schema": "LocalBusiness",
        "textos": {"titulo_itens": "Serviços", "botao_whatsapp": "Pedir orçamento no WhatsApp",
                   "botao_topo": "Orçamento", "ver_itens": "Ver serviços",
                   "mensagem_whatsapp": "Olá! Vi o site e gostaria de pedir um orçamento.",
                   "titulo_diferenciais": "Por que escolher a gente", "titulo_fotos": "Nosso trabalho"},
    },
}


class ErroDados(Exception):
    """Problema no dados.json, com mensagem em português simples."""


@dataclass
class Relatorio:
    pendencias: list[str] = field(default_factory=list)   # campos "a confirmar"
    provisorias: list[str] = field(default_factory=list)  # imagens do modelo
    avisos: list[str] = field(default_factory=list)
    arquivos: list[Path] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def slug(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def e(texto) -> str:
    return html.escape(str(texto), quote=True)


def pendente(valor) -> bool:
    return isinstance(valor, str) and PENDENTE in valor.strip().lower()


def vazio(valor) -> bool:
    return valor is None or valor == "" or valor == [] or valor == {}


def txt(valor) -> str:
    """Texto escapado; "a confirmar" ganha destaque visual."""
    if pendente(valor):
        partes = re.split(r"(a confirmar)", str(valor), flags=re.I)
        return "".join(f'<span class="pendente">{e(p)}</span>' if p.lower() == PENDENTE
                       else e(p) for p in partes)
    return e(valor)


def procurar_pendencias(dados, caminho="") -> list[str]:
    """Lista onde aparece "a confirmar" (ex.: "itens > Pratos > Feijoada > preco")."""
    achados = []
    if isinstance(dados, dict):
        for k, v in dados.items():
            if k.startswith("_"):
                continue
            achados += procurar_pendencias(v, f"{caminho} > {k}" if caminho else k)
    elif isinstance(dados, list):
        for i, v in enumerate(dados, 1):
            nome = v.get("nome") or v.get("titulo") if isinstance(v, dict) else None
            achados += procurar_pendencias(v, f"{caminho} > {nome or i}")
    elif pendente(dados):
        achados.append(caminho)
    return achados


def link_whatsapp(numero: str, mensagem: str) -> str:
    return f"https://wa.me/{re.sub(r'\D', '', numero)}?text={quote(mensagem)}"


def whatsapp_valido(numero) -> bool:
    d = re.sub(r"\D", "", str(numero or ""))
    return len(d) in (12, 13) and d.startswith("55")


def hora_br(h: str) -> str:
    """"11:00" -> "11h"; "11:30" -> "11h30"."""
    hh, _, mm = h.partition(":")
    return f"{int(hh)}h" + (mm if mm and mm != "00" else "")


# ---------------------------------------------------------------------------
# Carregar dados
# ---------------------------------------------------------------------------
def carregar(nome_cliente: str) -> tuple[dict, Path]:
    pasta = CLIENTES / nome_cliente
    arq = pasta / "dados.json"
    if not arq.exists():
        existentes = ", ".join(sorted(p.name for p in CLIENTES.iterdir() if (p / "dados.json").exists())) \
            if CLIENTES.exists() else ""
        raise ErroDados(f"Cliente '{nome_cliente}' não encontrado."
                        + (f" Clientes existentes: {existentes}" if existentes else ""))
    try:
        dados = json.loads(arq.read_text(encoding="utf-8"))
    except json.JSONDecodeError as err:
        raise ErroDados(f"O arquivo {arq.relative_to(RAIZ)} tem um erro de digitação na linha "
                        f"{err.lineno}, coluna {err.colno}: {err.msg}. "
                        "Confira vírgulas e aspas perto desse ponto.")
    if not dados.get("nome"):
        raise ErroDados("O dados.json precisa ter o campo \"nome\".")
    if dados.get("visual") not in VISUAIS:
        raise ErroDados(f"Visual \"{dados.get('visual')}\" não existe. "
                        f"Use um destes: {', '.join(VISUAIS)}.")
    return dados, pasta


# ---------------------------------------------------------------------------
# Imagens
# ---------------------------------------------------------------------------
class Imagens:
    """Copia as imagens usadas para site/img e anota as provisórias."""

    def __init__(self, pasta_cliente: Path, destino: Path, rel: Relatorio):
        self.pasta, self.destino, self.rel = pasta_cliente, destino, rel
        self.copiadas: dict[str, str] = {}

    def __call__(self, ref: str | None, onde: str) -> str | None:
        if not ref or pendente(ref):
            return None
        if ref in self.copiadas:
            return self.copiadas[ref]
        if ref.startswith("modelo:"):
            origem = MODELO / "imagens" / (ref.removeprefix("modelo:") + ".svg")
            self.rel.provisorias.append(f"{onde} ({ref})")
        elif ref.startswith(("http://", "https://")):
            self.rel.avisos.append(f"{onde}: imagem externa ({ref}). Prefira salvar o arquivo em fotos/.")
            self.copiadas[ref] = ref
            return ref
        else:
            origem = self.pasta / ref
        if not origem.exists():
            self.rel.avisos.append(f"{onde}: imagem não encontrada ({ref}) — seção mostrada sem ela.")
            return None
        alvo = self.destino / "img" / origem.name
        alvo.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(origem, alvo)
        self.copiadas[ref] = f"img/{origem.name}"
        return self.copiadas[ref]


def img_tag(src: str | None, alt: str, classe: str = "", lazy: bool = True,
            largura: int = 800, altura: int = 600) -> str:
    if not src:
        return ""
    selo = '<span class="selo-ilustrativa">Imagem ilustrativa</span>' if src.endswith(".svg") else ""
    carregamento = ' loading="lazy" decoding="async"' if lazy else ' fetchpriority="high"'
    return (f'<figure class="{classe}"><img src="{e(src)}" alt="{e(alt)}" width="{largura}" '
            f'height="{altura}"{carregamento}>{selo}</figure>')


# ---------------------------------------------------------------------------
# Ícones (SVG simples, sem marcas registradas)
# ---------------------------------------------------------------------------
ICONES = {
    "conversa": '<path d="M21 11.5a8.4 8.4 0 0 1-12.3 7.5L3 21l2-5.4A8.5 8.5 0 1 1 21 11.5Z"/>'
                '<path d="M9 10h.01M12.5 10h.01M16 10h.01"/>',
    "relogio": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "local": '<path d="M12 21s7-6.1 7-11.5A7 7 0 0 0 5 9.5C5 14.9 12 21 12 21Z"/><circle cx="12" cy="9.5" r="2.5"/>',
    "telefone": '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2Z"/>',
    "camera": '<rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><path d="M17.5 6.5h.01"/>',
    "check": '<path d="m5 12 5 5L20 7"/>',
    "seta": '<path d="M5 12h14M13 6l6 6-6 6"/>',
}


def icone(nome: str) -> str:
    return (f'<svg class="ic" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{ICONES[nome]}</svg>')


# ---------------------------------------------------------------------------
# Seções (cada uma devolve "" quando não há dados e some da página)
# ---------------------------------------------------------------------------
def botao_wa(d: dict, textos: dict, classe: str, rotulo: str | None = None) -> str:
    numero = d.get("whatsapp")
    rotulo = rotulo or textos["botao_whatsapp"]
    if vazio(numero):
        return ""
    if pendente(numero) or not whatsapp_valido(numero):
        return (f'<span class="{classe} desativado" title="Número de WhatsApp a confirmar">'
                f'{icone("conversa")}<span>{e(rotulo)} <small class="pendente">a confirmar</small></span></span>')
    href = link_whatsapp(numero, d.get("mensagem_whatsapp") or textos["mensagem_whatsapp"])
    return (f'<a class="{classe}" href="{e(href)}" target="_blank" rel="noopener">'
            f'{icone("conversa")}<span>{e(rotulo)}</span></a>')


def secao_hero(d, textos, imagens) -> str:
    sobre_linha = " · ".join(x for x in (d.get("categoria"), d.get("bairro")) if x and not pendente(x))
    capa = imagens(d.get("foto_capa"), "foto_capa")
    tem_itens = bool((d.get("itens") or {}).get("grupos"))
    return f"""
<section class="hero{' sem-foto' if not capa else ''}" id="inicio">
  <div class="hero-texto">
    {f'<p class="sobrelinha">{e(sobre_linha)}</p>' if sobre_linha else ''}
    <h1>{e(d['nome'])}</h1>
    {f'<p class="slogan">{txt(d["slogan"])}</p>' if d.get('slogan') else ''}
    {f'<p class="descricao">{txt(d["descricao"])}</p>' if d.get('descricao') else ''}
    <div class="hero-acoes">
      {botao_wa(d, textos, 'btn btn-wa')}
      {f'<a class="btn btn-sec" href="#itens">{e(textos["ver_itens"])}</a>' if tem_itens else ''}
    </div>
    <p class="agora" data-agora hidden></p>
  </div>
  {img_tag(capa, f"Foto de {d['nome']}", "hero-foto", lazy=False, largura=900, altura=1100)}
</section>"""


def secao_itens(d, textos, imagens) -> str:
    bloco = d.get("itens") or {}
    grupos = [g for g in bloco.get("grupos") or [] if g.get("itens")]
    if not grupos:
        return ""
    partes = []
    for gi, g in enumerate(grupos):
        linhas = []
        for ii, it in enumerate(g["itens"]):
            if not it.get("nome"):
                continue
            foto = imagens(it.get("foto"), f"itens > {g.get('nome', gi + 1)} > {it['nome']} > foto")
            preco = it.get("preco")
            preco_html = f'<span class="preco">{txt(preco)}</span>' if not vazio(preco) else ""
            desc = f'<p class="item-desc">{txt(it["descricao"])}</p>' if it.get("descricao") else ""
            extra = f'<p class="item-extra">{txt(it["detalhe"])}</p>' if it.get("detalhe") else ""
            linhas.append(f"""
      <li class="item{' com-foto' if foto else ''}">
        {img_tag(foto, it['nome'], 'item-foto', largura=320, altura=320)}
        <div class="item-corpo">
          <div class="item-linha"><h4>{txt(it['nome'])}</h4><span class="pontilhado" aria-hidden="true"></span>{preco_html}</div>
          {desc}{extra}
        </div>
      </li>""")
        titulo_g = f'<h3 class="grupo-titulo">{txt(g["nome"])}</h3>' if g.get("nome") else ""
        nota_g = f'<p class="grupo-nota">{txt(g["nota"])}</p>' if g.get("nota") else ""
        partes.append(f'<div class="grupo">{titulo_g}{nota_g}<ul class="itens-lista">{"".join(linhas)}</ul></div>')
    nota = f'<p class="itens-nota">{txt(bloco["nota"])}</p>' if bloco.get("nota") else ""
    return f"""
<section class="secao itens" id="itens">
  <div class="secao-cab"><h2>{txt(bloco.get('titulo') or textos['titulo_itens'])}</h2>{nota}</div>
  <div class="grupos">{''.join(partes)}</div>
</section>"""


def secao_diferenciais(d, textos) -> str:
    lista = [x for x in d.get("diferenciais") or [] if x.get("titulo")]
    if not lista:
        return ""
    cards = "".join(f"""
    <li>{icone('check')}<div><h3>{txt(x['titulo'])}</h3>{f'<p>{txt(x["texto"])}</p>' if x.get('texto') else ''}</div></li>"""
                    for x in lista)
    return f"""
<section class="secao diferenciais" id="diferenciais">
  <div class="secao-cab"><h2>{e(d.get('titulo_diferenciais') or textos['titulo_diferenciais'])}</h2></div>
  <ul class="dif-lista">{cards}</ul>
</section>"""


def secao_sobre(d, imagens) -> str:
    s = d.get("sobre") or {}
    if not s.get("texto"):
        return ""
    foto = imagens(s.get("foto"), "sobre > foto")
    paragrafos = "".join(f"<p>{txt(p)}</p>" for p in str(s["texto"]).split("\n") if p.strip())
    return f"""
<section class="secao sobre{' com-foto' if foto else ''}" id="sobre">
  {img_tag(foto, s.get('titulo') or 'Sobre', 'sobre-foto', largura=800, altura=900)}
  <div class="sobre-texto"><h2>{txt(s.get('titulo') or 'Sobre nós')}</h2>{paragrafos}</div>
</section>"""


def secao_fotos(d, textos, imagens) -> str:
    itens = []
    for i, f in enumerate(d.get("fotos") or [], 1):
        src = imagens(f.get("imagem"), f"fotos > {f.get('legenda') or i}")
        if src:
            leg = f.get("legenda") or ""
            itens.append(f'<li>{img_tag(src, leg or d["nome"], "foto", largura=800, altura=800)}'
                         f'{f"<p>{txt(leg)}</p>" if leg else ""}</li>')
    if not itens:
        return ""
    return f"""
<section class="secao fotos" id="fotos">
  <div class="secao-cab"><h2>{e(d.get('titulo_fotos') or textos['titulo_fotos'])}</h2></div>
  <ul class="fotos-lista">{''.join(itens)}</ul>
</section>"""


def agrupar_horario(horario: list[dict]) -> list[tuple[str, str, list[str]]]:
    """[(rótulo dos dias, horas, [dias])] — ex.: ("Seg a Sex", "11h às 15h", [...])."""
    linhas = []
    for h in horario:
        dias = [x for x in DIAS if x in [str(dd).lower()[:3].replace("á", "a") for dd in h.get("dias", [])]]
        if not dias:
            continue
        idx = [DIAS.index(x) for x in dias]
        if len(dias) > 2 and idx == list(range(idx[0], idx[-1] + 1)):
            rotulo = f"{DIAS_NOME[dias[0]]} a {DIAS_NOME[dias[-1]]}"
        else:
            rotulo = ", ".join(DIAS_NOME[x] for x in dias)
        if h.get("fechado"):
            horas = "Fechado"
        elif pendente(h.get("abre")) or pendente(h.get("fecha")):
            horas = PENDENTE
        else:
            horas = f"{hora_br(h['abre'])} às {hora_br(h['fecha'])}"
        linhas.append((rotulo, horas, dias))
    return linhas


def secao_horario(d) -> str:
    h = d.get("horario")
    if vazio(h):
        return ""
    obs = f'<p class="horario-obs">{txt(d["observacao_horario"])}</p>' if d.get("observacao_horario") else ""
    if pendente(h):
        corpo = f'<p class="horario-pendente">Horário <span class="pendente">a confirmar</span></p>'
    else:
        linhas = "".join(
            f'<tr data-dias="{" ".join(dias)}"><th scope="row">{e(rot)}</th><td>{txt(horas)}</td></tr>'
            for rot, horas, dias in agrupar_horario(h))
        corpo = f'<table class="horario-tabela"><tbody>{linhas}</tbody></table>'
    return f"""
<section class="secao horario" id="horario">
  <div class="secao-cab"><h2>{icone('relogio')} Horário</h2></div>
  {corpo}{obs}
</section>"""


def secao_local(d) -> str:
    end = d.get("endereco")
    if vazio(end):
        return ""
    if pendente(end):
        mapa = '<div class="mapa mapa-pendente"><p>Mapa aparece quando o endereço for confirmado.</p></div>'
        rota = ""
    else:
        consulta = quote(d.get("mapa") or end)
        mapa = (f'<div class="mapa"><iframe title="Mapa: {e(d["nome"])}" loading="lazy" '
                f'referrerpolicy="no-referrer-when-downgrade" '
                f'src="https://maps.google.com/maps?q={consulta}&amp;z=16&amp;output=embed"></iframe></div>')
        rota = (f'<a class="btn btn-sec" href="https://www.google.com/maps/dir/?api=1&amp;destination={consulta}" '
                f'target="_blank" rel="noopener">{icone("seta")}<span>Como chegar</span></a>')
    return f"""
<section class="secao local" id="local">
  <div class="secao-cab"><h2>{icone('local')} Onde estamos</h2></div>
  <div class="local-grade">
    <div class="local-texto"><address>{txt(end)}</address>{rota}</div>
    {mapa}
  </div>
</section>"""


def secao_contato(d, textos) -> str:
    linhas = []
    wa = botao_wa(d, textos, "contato-wa", "WhatsApp")
    if wa:
        linhas.append(f"<li>{wa}</li>")
    tel = d.get("telefone")
    if tel and not pendente(tel):
        linhas.append(f'<li><a href="tel:+{re.sub(r"\\D", "", tel) if str(tel).startswith("55") else "55" + re.sub(r"\\D", "", tel)}">'
                      f'{icone("telefone")}<span>{e(tel)}</span></a></li>')
    elif pendente(tel):
        linhas.append(f'<li><span>{icone("telefone")}<span>Telefone {txt(tel)}</span></span></li>')
    ig = (d.get("instagram") or "").strip()
    if ig and not pendente(ig):
        usuario = ig.rstrip("/").split("/")[-1].lstrip("@")
        linhas.append(f'<li><a href="https://instagram.com/{e(usuario)}" target="_blank" rel="noopener">'
                      f'{icone("camera")}<span>@{e(usuario)}</span></a></li>')
    if not linhas:
        return ""
    return f"""
<section class="secao contato" id="contato">
  <div class="secao-cab"><h2>Fale com a gente</h2></div>
  <ul class="contato-lista">{''.join(linhas)}</ul>
</section>"""


# ---------------------------------------------------------------------------
# SEO / Google
# ---------------------------------------------------------------------------
def url_base(d: dict) -> str:
    if d.get("dominio"):
        return "https://" + d["dominio"].removeprefix("https://").removeprefix("http://").strip("/")
    return f"https://{d.get('projeto') or slug(d['nome'])}.pages.dev"


def dados_google(d: dict, conf: dict, og_url: str) -> str:
    ld = {"@context": "https://schema.org", "@type": d.get("tipo_google") or conf["schema"],
          "name": d["nome"], "url": url_base(d) + "/", "image": og_url}
    if d.get("descricao") and not pendente(d["descricao"]):
        ld["description"] = d["descricao"]
    if d.get("endereco") and not pendente(d["endereco"]):
        ld["address"] = {"@type": "PostalAddress", "streetAddress": d["endereco"],
                         "addressLocality": "São José dos Campos", "addressRegion": "SP",
                         "addressCountry": "BR"}
    if whatsapp_valido(d.get("whatsapp")):
        ld["telephone"] = "+" + re.sub(r"\D", "", d["whatsapp"])
    elif d.get("telefone") and not pendente(d["telefone"]):
        ld["telephone"] = d["telefone"]
    h = d.get("horario")
    if isinstance(h, list):
        spec = [{"@type": "OpeningHoursSpecification",
                 "dayOfWeek": [DIAS_SCHEMA[x] for x in dias], "opens": item["abre"], "closes": item["fecha"]}
                for item in h if not item.get("fechado") and not pendente(item.get("abre"))
                and not pendente(item.get("fecha"))
                for dias in [[x for x in DIAS if x in [str(dd).lower()[:3] for dd in item.get("dias", [])]]] if dias]
        if spec:
            ld["openingHoursSpecification"] = spec
    if d.get("instagram") and not pendente(d["instagram"]):
        ld["sameAs"] = [f"https://instagram.com/{d['instagram'].rstrip('/').split('/')[-1].lstrip('@')}"]
    return json.dumps(ld, ensure_ascii=False, indent=1).replace("</", "<\\/")


# ---------------------------------------------------------------------------
# Página
# ---------------------------------------------------------------------------
def css_fontes(conf: dict) -> str:
    return "".join(
        f"@font-face{{font-family:'{fam}';src:url(fontes/{arq}-{peso}.woff2) format('woff2');"
        f"font-weight:{peso};font-style:normal;font-display:swap}}"
        for fam, arq, peso in conf["fontes"])


def css_cores(d: dict) -> str:
    mapa = {"principal": "--cor-principal", "destaque": "--cor-destaque", "fundo": "--cor-fundo",
            "texto": "--cor-texto"}
    regras = [f"{var}:{d['cores'][k]}" for k, var in mapa.items()
              if (d.get("cores") or {}).get(k) and re.fullmatch(r"#[0-9a-fA-F]{3,8}", d["cores"][k])]
    return f":root{{{';'.join(regras)}}}" if regras else ""


JS_HORARIO = """
(function(){var h=window.HORARIO;if(!h||!h.length)return;
var dias=['dom','seg','ter','qua','qui','sex','sab'];
var p=new Intl.DateTimeFormat('pt-BR',{timeZone:'America/Sao_Paulo',weekday:'short',hour:'2-digit',minute:'2-digit',hour12:false}).formatToParts(new Date());
var wd={},m=0;p.forEach(function(x){wd[x.type]=x.value});
var mapa={'dom.':'dom','seg.':'seg','ter.':'ter','qua.':'qua','qui.':'qui','sex.':'sex','sáb.':'sab'};
var hoje=mapa[(wd.weekday||'').toLowerCase()]||dias[new Date().getDay()];
var agora=parseInt(wd.hour,10)%24*60+parseInt(wd.minute,10);
document.querySelectorAll('[data-dias]').forEach(function(tr){if(tr.dataset.dias.split(' ').indexOf(hoje)>-1)tr.classList.add('hoje')});
var aberto=h.some(function(f){if(f.dias.indexOf(hoje)<0)return false;var a=f.abre.split(':'),b=f.fecha.split(':');
var ia=a[0]*60+ +a[1],ib=b[0]*60+ +b[1];if(ib<=ia)ib+=1440;return agora>=ia&&agora<ib});
var el=document.querySelector('[data-agora]');if(!el)return;
el.textContent=aberto?'Aberto agora':'Fechado agora';el.className='agora '+(aberto?'aberto':'fechado');el.hidden=false;})();
"""


# Barra fixa de WhatsApp some enquanto o botão principal do topo está na tela
JS_BARRA = ("(function(){var b=document.querySelector('.wa-fixo'),h=document.querySelector('.hero .btn-wa');"
            "if(!b||!h||!('IntersectionObserver' in window))return;"
            "new IntersectionObserver(function(e){b.classList.toggle('recolhido',e[0].isIntersecting)}).observe(h);})();")


def montar_pagina(d: dict, modo: str, imagens: Imagens, rel: Relatorio) -> str:
    conf = VISUAIS[d["visual"]]
    textos = {**conf["textos"], **(d.get("textos") or {})}
    base = url_base(d)

    secoes = [
        secao_hero(d, textos, imagens),
        secao_itens(d, textos, imagens),
        secao_diferenciais(d, textos),
        secao_sobre(d, imagens),
        secao_fotos(d, textos, imagens),
        secao_horario(d),
        secao_local(d),
        secao_contato(d, textos),
    ]

    # Imagem de compartilhamento (prévia no WhatsApp): própria > padrão do visual
    og_ref = d.get("imagem_compartilhamento")
    og_src = imagens(og_ref, "imagem_compartilhamento") if og_ref else None
    if not og_src or og_src.endswith(".svg"):
        padrao = MODELO / "imagens" / f"compartilhar-{d['visual']}.png"
        alvo = imagens.destino / "img" / padrao.name
        alvo.parent.mkdir(parents=True, exist_ok=True)
        if padrao.exists():
            shutil.copy2(padrao, alvo)
        og_src = f"img/{padrao.name}"
        if modo == "final":
            rel.avisos.append("Sem imagem de compartilhamento própria: usando a imagem neutra do visual.")
    og_url = og_src if og_src.startswith("http") else f"{base}/{og_src}"

    seo = d.get("seo") or {}
    bairro = d.get("bairro") if d.get("bairro") and not pendente(d.get("bairro")) else ""
    titulo = seo.get("titulo") or " | ".join(
        x for x in (d["nome"], f"{d.get('categoria') or ''} em {bairro + ', ' if bairro else ''}São José dos Campos".strip())
        if x)
    descricao = seo.get("descricao") or (d.get("descricao") if not pendente(d.get("descricao")) else "") \
        or f"{d['nome']} em São José dos Campos."

    horario_js = ""
    if isinstance(d.get("horario"), list):
        lista = [{"dias": dias, "abre": h["abre"], "fecha": h["fecha"]}
                 for h in d["horario"] if not h.get("fechado")
                 and not pendente(h.get("abre")) and not pendente(h.get("fecha"))
                 for dias in [[x for x in DIAS if x in [str(dd).lower()[:3] for dd in h.get("dias", [])]]]]
        if lista:
            horario_js = f"<script>window.HORARIO={json.dumps(lista)};{JS_HORARIO}</script>"

    css = (MODELO / "base.css").read_text(encoding="utf-8") + \
        (MODELO / "visuais" / f"{d['visual']}.css").read_text(encoding="utf-8")

    faixa = ""
    robots = ""
    if modo == "demo":
        faixa = ('<div class="faixa-demo" role="note">Exemplo criado para apresentação. '
                 'Não é o site oficial.</div>')
        robots = '<meta name="robots" content="noindex, nofollow">'

    assinatura = d.get("assinatura") or ""
    rodape_assin = f'<p class="assinatura">{e(assinatura)}</p>' if assinatura else ""
    wa_fixo = botao_wa(d, textos, "wa-fixo")

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descricao)}">
{robots}
<link rel="canonical" href="{e(base)}/">
<meta property="og:type" content="website">
<meta property="og:locale" content="pt_BR">
<meta property="og:title" content="{e(titulo)}">
<meta property="og:description" content="{e(descricao)}">
<meta property="og:url" content="{e(base)}/">
<meta property="og:image" content="{e(og_url)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="{e((d.get('cores') or {}).get('principal') or '#ffffff')}">
<link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><rect width=%22100%22 height=%22100%22 rx=%2224%22 fill=%22%23333%22/><text x=%2250%22 y=%2268%22 font-size=%2256%22 text-anchor=%22middle%22 fill=%22white%22 font-family=%22sans-serif%22>{e(d['nome'][:1].upper())}</text></svg>">
<script type="application/ld+json">{dados_google(d, conf, og_url)}</script>
<style>{css_fontes(conf)}{css}{css_cores(d)}</style>
</head>
<body class="v-{d['visual']}{' modo-demo' if modo == 'demo' else ''}">
{faixa}
<header class="topo">
  <a class="marca" href="#inicio">{e(d['nome'])}</a>
  {botao_wa(d, textos, 'btn btn-topo', textos['botao_topo'])}
</header>
<main>
{''.join(s for s in secoes if s)}
</main>
<footer class="rodape">
  <p class="rodape-nome">{e(d['nome'])}</p>
  {f'<p>{txt(d["endereco"])}</p>' if d.get('endereco') else ''}
  <p>© {date.today().year} {e(d['nome'])}. Todos os direitos reservados.</p>
  {rodape_assin}
</footer>
{wa_fixo}
{horario_js}
<script>{JS_BARRA}</script>
</body>
</html>
"""


def gerar(nome_cliente: str, modo: str = "demo") -> tuple[Path, Relatorio]:
    """Monta clientes/<nome>/site/ e devolve (pasta do site, relatório)."""
    dados, pasta = carregar(nome_cliente)
    destino = pasta / "site"
    if destino.exists():
        shutil.rmtree(destino)
    destino.mkdir(parents=True)

    rel = Relatorio(pendencias=procurar_pendencias(dados))
    imagens = Imagens(pasta, destino, rel)
    pagina = montar_pagina(dados, modo, imagens, rel)
    (destino / "index.html").write_text(pagina, encoding="utf-8")

    conf = VISUAIS[dados["visual"]]
    (destino / "fontes").mkdir()
    for _, arq, peso in conf["fontes"]:
        shutil.copy2(MODELO / "fontes" / f"{arq}-{peso}.woff2", destino / "fontes")

    base = url_base(dados)
    if modo == "demo":
        (destino / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
        (destino / "_headers").write_text("/*\n  X-Robots-Tag: noindex, nofollow\n", encoding="utf-8")
    else:
        (destino / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n",
                                            encoding="utf-8")
        (destino / "sitemap.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            f"<url><loc>{base}/</loc><lastmod>{date.today().isoformat()}</lastmod></url></urlset>\n",
            encoding="utf-8")
        (destino / "_headers").write_text(
            "/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n"
            "/fontes/*\n  Cache-Control: public, max-age=31536000, immutable\n", encoding="utf-8")

    rel.arquivos = sorted(p for p in destino.rglob("*") if p.is_file())
    return destino, rel
