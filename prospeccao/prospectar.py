#!/usr/bin/env python3
"""Encontra comércios locais com potencial para comprar site e gera uma
planilha ranqueada por "lead quente".

Uso:
    python prospectar.py                    # busca + análise + planilha
    python prospectar.py --pagespeed        # inclui nota mobile do PageSpeed
    python prospectar.py --nichos Barbearia "Pet shop"
    python prospectar.py --sem-analise      # pula a análise dos sites (mais rápido)
"""
from __future__ import annotations

import argparse
import math
import os
import re
import sys
import time
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

import requests
import yaml
from dotenv import load_dotenv

PLACES_URL = "https://places.googleapis.com/v1/places:searchText"
PAGESPEED_URL = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"

# Campos pedidos ao Places. "location" é usado para filtrar pelo raio e
# "businessStatus" para descartar comércios fechados.
FIELD_MASK = ",".join(
    "places." + f
    for f in (
        "id",
        "displayName",
        "formattedAddress",
        "nationalPhoneNumber",
        "websiteUri",
        "rating",
        "userRatingCount",
        "googleMapsUri",
        "types",
        "location",
        "businessStatus",
    )
) + ",nextPageToken"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

STATUS_OPCOES = ["novo", "abordado", "respondeu", "reunião", "fechou", "perdido"]

COLUNAS = [
    "score", "motivo", "nome", "nicho", "telefone", "whatsapp", "endereço",
    "nota", "avaliações", "site", "maps", "status", "data", "observações",
    "place_id",
]


# --------------------------------------------------------------------------
# Limite de requisições
# --------------------------------------------------------------------------
class LimiteAtingido(Exception):
    pass


class Limitador:
    """Espaça as chamadas e impõe um teto de requisições por execução."""

    def __init__(self, por_segundo: float, maximo: int):
        self.intervalo = 1.0 / por_segundo if por_segundo > 0 else 0
        self.maximo = maximo
        self.feitas = 0
        self._ultima = 0.0

    def aguardar(self) -> None:
        if self.feitas >= self.maximo:
            raise LimiteAtingido(f"limite de {self.maximo} requisições atingido")
        espera = self._ultima + self.intervalo - time.monotonic()
        if espera > 0:
            time.sleep(espera)
        self._ultima = time.monotonic()
        self.feitas += 1


def requisitar(limitador: Limitador, metodo: str, url: str, tentativas: int = 4, **kw):
    """Faz a requisição respeitando o limitador, com nova tentativa em 429/5xx."""
    for i in range(tentativas):
        limitador.aguardar()
        try:
            r = requests.request(metodo, url, **kw)
        except requests.RequestException:
            if i == tentativas - 1:
                raise
        else:
            if r.status_code != 429 and r.status_code < 500:
                return r
            if i == tentativas - 1:
                return r
        time.sleep(2 ** i)
    raise RuntimeError("inalcançável")


# --------------------------------------------------------------------------
# Busca (Google Places API New - Text Search)
# --------------------------------------------------------------------------
def distancia_km(lat1, lng1, lat2, lng2) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _cabecalhos(chave: str, field_mask: str) -> dict:
    return {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": chave,
        "X-Goog-FieldMask": field_mask,
    }


def _erro_api(r: requests.Response) -> str:
    try:
        return r.json()["error"]["message"]
    except Exception:
        return r.text[:300]


def resolver_centro(cfg: dict, chave: str, limitador: Limitador) -> tuple[float, float]:
    centro = cfg.get("centro") or {}
    lat, lng = centro.get("latitude"), centro.get("longitude")
    if lat is not None and lng is not None:
        return float(lat), float(lng)
    endereco = centro.get("endereco")
    if not endereco:
        sys.exit("config.yaml: informe centro.latitude/longitude ou centro.endereco")
    r = requisitar(
        limitador, "POST", PLACES_URL, timeout=20,
        headers=_cabecalhos(chave, "places.location"),
        json={"textQuery": endereco, "languageCode": "pt-BR", "regionCode": "BR"},
    )
    if r.status_code != 200:
        sys.exit(f"Erro ao localizar o endereço do centro: {_erro_api(r)}")
    lugares = r.json().get("places") or []
    if not lugares:
        sys.exit(f"Endereço do centro não encontrado: {endereco}")
    loc = lugares[0]["location"]
    return loc["latitude"], loc["longitude"]


def buscar_nicho(nicho: dict, centro: tuple[float, float], raio_km: float,
                 paginas: int, chave: str, limitador: Limitador) -> list[dict]:
    corpo = {
        "textQuery": nicho["busca"],
        "languageCode": "pt-BR",
        "regionCode": "BR",
        "pageSize": 20,
        "locationBias": {
            "circle": {
                "center": {"latitude": centro[0], "longitude": centro[1]},
                "radius": min(raio_km * 1000, 50000.0),
            }
        },
    }
    resultados: list[dict] = []
    for _ in range(paginas):
        r = requisitar(limitador, "POST", PLACES_URL, timeout=20,
                       headers=_cabecalhos(chave, FIELD_MASK), json=corpo)
        if r.status_code != 200:
            print(f"  ! erro na busca '{nicho['nome']}': {_erro_api(r)}", file=sys.stderr)
            break
        dados = r.json()
        resultados.extend(dados.get("places") or [])
        token = dados.get("nextPageToken")
        if not token:
            break
        corpo["pageToken"] = token
    return resultados


def filtrar_e_deduplicar(lugares_por_nicho: list[tuple[dict, dict]],
                         centro: tuple[float, float], raio_km: float) -> dict[str, dict]:
    """Remove fora do raio, fechados e duplicados (mantém a 1ª ocorrência)."""
    unicos: dict[str, dict] = {}
    for nicho, lugar in lugares_por_nicho:
        pid = lugar.get("id")
        if not pid or pid in unicos:
            continue
        if lugar.get("businessStatus") in ("CLOSED_PERMANENTLY", "CLOSED_TEMPORARILY"):
            continue
        loc = lugar.get("location")
        if loc and distancia_km(centro[0], centro[1], loc["latitude"], loc["longitude"]) > raio_km:
            continue
        unicos[pid] = {"nicho": nicho, "lugar": lugar}
    return unicos


# --------------------------------------------------------------------------
# Análise do site
# --------------------------------------------------------------------------
@dataclass
class AnaliseSite:
    tem_site: bool = False
    site_de_verdade: bool = False
    tipo_falso: str = ""          # ex.: "Instagram", "subdomínio grátis"
    quebrado: bool = False
    status: int | None = None
    erro: str = ""
    https: bool | None = None
    mobile: bool | None = None
    ano_copyright: int | None = None
    tempo_s: float | None = None
    pagespeed: int | None = None
    problemas: list[str] = field(default_factory=list)


NOMES_FALSOS = {
    "instagram.com": "só Instagram",
    "facebook.com": "só Facebook", "fb.com": "só Facebook", "fb.me": "só Facebook",
    "linktr.ee": "só Linktree", "linktree.com": "só Linktree",
    "wa.me": "só WhatsApp", "whatsapp.com": "só WhatsApp", "wa.link": "só WhatsApp",
    "ifood.com.br": "só iFood",
}


def classificar_url(url: str, dominios_falsos: list[str]) -> str:
    """Retorna "" se for site de verdade, senão uma descrição curta."""
    host = (urlparse(url if "://" in url else "http://" + url).hostname or "").lower()
    host = host.removeprefix("www.")
    for dom in dominios_falsos:
        dom = dom.lower()
        if host == dom or host.endswith("." + dom):
            return NOMES_FALSOS.get(dom, f"sem site próprio ({dom})")
    return ""


RE_VIEWPORT = re.compile(r"<meta[^>]+name\s*=\s*[\"']?viewport", re.I)
RE_COPYRIGHT = re.compile(
    r"(?:©|&copy;|&#169;|&#xa9;|copyright|direitos reservados)"
    r"[^<]{0,80}?((?:19|20)\d{2})(?:\s*[-–—]\s*((?:19|20)\d{2}))?",
    re.I,
)


RE_COMENTARIO = re.compile(r"<!--.*?-->", re.S)


def extrair_ano_copyright(html: str) -> int | None:
    html = RE_COMENTARIO.sub(" ", html)  # ignora licenças de fontes em comentários
    anos = []
    for m in RE_COPYRIGHT.finditer(html):
        anos.extend(int(a) for a in m.groups() if a)
    anos = [a for a in anos if 1995 <= a <= date.today().year + 1]
    return max(anos) if anos else None


def analisar_site(url: str | None, cfg: dict, limitador: Limitador | None,
                  chave: str, usar_pagespeed: bool) -> AnaliseSite:
    a = AnaliseSite()
    if not url:
        return a
    a.tem_site = True
    a.tipo_falso = classificar_url(url, cfg.get("nao_e_site", []))
    if a.tipo_falso:
        return a
    a.site_de_verdade = True

    opc = cfg.get("analise_site", {})
    timeout = opc.get("timeout_s", 10)
    inicio = time.monotonic()
    try:
        r = requests.get(url, timeout=timeout, allow_redirects=True,
                         headers={"User-Agent": USER_AGENT, "Accept-Language": "pt-BR"})
        a.tempo_s = round(time.monotonic() - inicio, 2)
        a.status = r.status_code
        a.https = urlparse(r.url).scheme == "https"
        if r.status_code >= 400:
            a.quebrado = True
        else:
            html = r.text[:2_000_000]
            a.mobile = bool(RE_VIEWPORT.search(html))
            a.ano_copyright = extrair_ano_copyright(html)
    except requests.exceptions.SSLError:
        a.quebrado, a.erro, a.https = True, "certificado HTTPS inválido", False
    except requests.exceptions.Timeout:
        a.quebrado, a.erro = True, f"não respondeu em {timeout}s"
    except requests.RequestException as e:
        a.quebrado, a.erro = True, f"fora do ar: {type(e).__name__}"

    if usar_pagespeed and not a.quebrado and limitador is not None:
        a.pagespeed = nota_pagespeed(url, chave, limitador)
    return a


def nota_pagespeed(url: str, chave: str, limitador: Limitador) -> int | None:
    try:
        r = requisitar(limitador, "GET", PAGESPEED_URL, tentativas=2, timeout=90, params={
            "url": url, "strategy": "mobile", "category": "performance", "key": chave,
        })
        if r.status_code != 200:
            print(f"  ! PageSpeed falhou para {url}: {_erro_api(r)}", file=sys.stderr)
            return None
        nota = r.json()["lighthouseResult"]["categories"]["performance"]["score"]
        return round(nota * 100) if nota is not None else None
    except LimiteAtingido:
        raise
    except Exception as e:
        print(f"  ! PageSpeed falhou para {url}: {e}", file=sys.stderr)
        return None


# --------------------------------------------------------------------------
# Score
# --------------------------------------------------------------------------
def _num_br(x: float) -> str:
    return f"{x:.1f}".replace(".", ",")


def pontos_atividade(nota: float | None, avaliacoes: int | None) -> int:
    pts = 0
    if nota is not None:
        pts += 15 if nota >= 4.5 else 10 if nota >= 4.0 else 5 if nota >= 3.5 else 0
    n = avaliacoes or 0
    pts += (15 if n >= 200 else 12 if n >= 100 else 9 if n >= 50
            else 6 if n >= 20 else 3 if n >= 5 else 0)
    return min(pts, 30)


def calcular_score(analise: AnaliseSite, nota: float | None, avaliacoes: int | None,
                   bonus_nicho: int, cfg: dict) -> tuple[int, str]:
    opc = cfg.get("analise_site", {})
    lento = opc.get("lento_acima_de_s", 3.0)
    anos_velho = opc.get("anos_copyright_velho", 4)
    score, motivos = 0, []

    # 1) Sem site / sem site de verdade: +40
    if not analise.tem_site:
        score += 40
        motivos.append("sem site")
    elif not analise.site_de_verdade:
        score += 40
        motivos.append(analise.tipo_falso)
    else:
        # 2) Site ruim: até +30
        ruim, probs = 0, []
        if analise.quebrado:
            ruim = 30
            probs.append(f"site quebrado ({analise.erro or analise.status})")
        else:
            if analise.https is False:
                ruim += 10; probs.append("sem HTTPS")
            if analise.mobile is False:
                ruim += 10; probs.append("não é mobile")
            if analise.ano_copyright and analise.ano_copyright <= date.today().year - anos_velho:
                ruim += 8; probs.append(f"copyright {analise.ano_copyright}")
            if analise.tempo_s is not None and analise.tempo_s > lento:
                ruim += 5; probs.append(f"lento ({_num_br(analise.tempo_s)}s)")
            if analise.pagespeed is not None and analise.pagespeed < 50:
                ruim += 7; probs.append(f"PageSpeed {analise.pagespeed}")
        score += min(ruim, 30)
        motivos.append(" | ".join(probs) if probs else "tem site ok")

    # 3) Negócio ativo: até +30
    score += pontos_atividade(nota, avaliacoes)
    if nota is not None:
        motivos.append(f"{_num_br(nota)} com {avaliacoes or 0} avaliações")
    else:
        motivos.append("sem avaliações")

    # 4) Nicho de ticket alto
    if bonus_nicho:
        score += bonus_nicho
        motivos.append("ticket alto")

    return max(0, min(score, 100)), " | ".join(motivos)


# --------------------------------------------------------------------------
# Telefone / WhatsApp
# --------------------------------------------------------------------------
def link_whatsapp(telefone: str | None) -> str:
    """wa.me só para celular brasileiro (DDD + 9 + 8 dígitos)."""
    if not telefone:
        return ""
    d = re.sub(r"\D", "", telefone)
    if d.startswith("55") and len(d) in (12, 13):
        d = d[2:]
    d = d.lstrip("0")
    if len(d) == 11 and d[2] == "9":
        return f"https://wa.me/55{d}"
    return ""


# --------------------------------------------------------------------------
# Planilha
# --------------------------------------------------------------------------
def ler_existentes(caminho: Path) -> dict[str, dict]:
    """Lê a planilha anterior: place_id -> linha completa."""
    if not caminho.exists():
        return {}
    from openpyxl import load_workbook
    wb = load_workbook(caminho)
    ws = wb.active
    cab = [c.value for c in ws[1]]
    if "place_id" not in cab:
        return {}
    linhas = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        d = dict(zip(cab, row))
        if d.get("place_id"):
            linhas[d["place_id"]] = d
    return linhas


def mesclar(novos: list[dict], existentes: dict[str, dict]) -> list[dict]:
    """Novos dados substituem os antigos, mas status, data e observações
    de leads já conhecidos são preservados. Leads antigos que não vieram
    nesta busca continuam na planilha."""
    final = {}
    for lead in novos:
        antigo = existentes.get(lead["place_id"])
        if antigo:
            lead["status"] = antigo.get("status") or "novo"
            lead["observações"] = antigo.get("observações") or ""
            lead["data"] = antigo.get("data") or lead["data"]
        final[lead["place_id"]] = lead
    for pid, antigo in existentes.items():
        if pid not in final:
            final[pid] = {c: antigo.get(c) for c in COLUNAS}
    return sorted(final.values(), key=lambda l: -(l.get("score") or 0))


def salvar_planilha(leads: list[dict], caminho: Path) -> None:
    from openpyxl import Workbook
    from openpyxl.formatting.rule import ColorScaleRule
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation

    wb = Workbook()
    ws = wb.active
    ws.title = "Leads"
    ws.append(COLUNAS)
    for lead in leads:
        ws.append([lead.get(c) for c in COLUNAS])

    cab_fill = PatternFill("solid", fgColor="1F2937")
    for cel in ws[1]:
        cel.font = Font(bold=True, color="FFFFFF")
        cel.fill = cab_fill
        cel.alignment = Alignment(vertical="center")

    larguras = {"score": 7, "motivo": 48, "nome": 34, "nicho": 18, "telefone": 16,
                "whatsapp": 26, "endereço": 48, "nota": 6, "avaliações": 11,
                "site": 34, "maps": 22, "status": 12, "data": 11,
                "observações": 40, "place_id": 30}
    idx = {c: i + 1 for i, c in enumerate(COLUNAS)}
    for c, w in larguras.items():
        ws.column_dimensions[ws.cell(1, idx[c]).column_letter].width = w

    n = ws.max_row
    link_font = Font(color="0563C1", underline="single")
    for r in range(2, n + 1):
        for c, texto in (("whatsapp", None), ("site", None), ("maps", "abrir no Maps")):
            cel = ws.cell(r, idx[c])
            if cel.value and str(cel.value).startswith("http"):
                cel.hyperlink = str(cel.value)
                if texto:
                    cel.value = texto
                cel.font = link_font
        ws.cell(r, idx["data"]).number_format = "DD/MM/YYYY"
        ws.cell(r, idx["nota"]).number_format = "0.0"

    # Lista suspensa de status
    col_status = ws.cell(1, idx["status"]).column_letter
    dv = DataValidation(type="list", formula1='"' + ",".join(STATUS_OPCOES) + '"',
                        allow_blank=True)
    dv.add(f"{col_status}2:{col_status}{max(n, 2) + 500}")
    ws.add_data_validation(dv)

    # Cor no score (vermelho = quente)
    col_score = ws.cell(1, idx["score"]).column_letter
    ws.conditional_formatting.add(
        f"{col_score}2:{col_score}{max(n, 2)}",
        ColorScaleRule(start_type="num", start_value=0, start_color="F3F4F6",
                       mid_type="num", mid_value=50, mid_color="FDE68A",
                       end_type="num", end_value=100, end_color="F87171"))

    ws.freeze_panes = "C2"
    ws.auto_filter.ref = ws.dimensions
    ws.column_dimensions[ws.cell(1, idx["place_id"]).column_letter].hidden = True
    wb.save(caminho)


# --------------------------------------------------------------------------
# Principal
# --------------------------------------------------------------------------
def montar_lead(item: dict, analise: AnaliseSite, cfg: dict) -> dict:
    lugar, nicho = item["lugar"], item["nicho"]
    nota = lugar.get("rating")
    avaliacoes = lugar.get("userRatingCount")
    score, motivo = calcular_score(analise, nota, avaliacoes, int(nicho.get("bonus", 0)), cfg)
    telefone = lugar.get("nationalPhoneNumber") or ""
    return {
        "score": score,
        "motivo": motivo,
        "nome": (lugar.get("displayName") or {}).get("text", ""),
        "nicho": nicho["nome"],
        "telefone": telefone,
        "whatsapp": link_whatsapp(telefone),
        "endereço": lugar.get("formattedAddress", ""),
        "nota": nota,
        "avaliações": avaliacoes,
        "site": lugar.get("websiteUri") or "",
        "maps": lugar.get("googleMapsUri") or "",
        "status": "novo",
        "data": date.today(),
        "observações": "",
        "place_id": lugar["id"],
    }


def main(argv: list[str] | None = None) -> int:
    pasta = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description="Prospecção de comércios locais sem site.")
    ap.add_argument("--config", default=str(pasta / "config.yaml"))
    ap.add_argument("--saida", help="arquivo .xlsx (padrão: o do config.yaml)")
    ap.add_argument("--pagespeed", action="store_true",
                    help="inclui a nota mobile do Google PageSpeed (mais lento)")
    ap.add_argument("--sem-analise", action="store_true",
                    help="não acessa os sites (só classifica Instagram/Linktree etc.)")
    ap.add_argument("--nichos", nargs="+", help="rodar só estes nichos (pelo nome)")
    args = ap.parse_args(argv)

    load_dotenv(pasta / ".env")
    chave = os.getenv("GOOGLE_PLACES_API_KEY", "").strip()
    if not chave:
        sys.exit("Defina GOOGLE_PLACES_API_KEY no arquivo .env (veja .env.example).")

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    nichos = cfg["nichos"]
    if args.nichos:
        pedidos = {n.lower() for n in args.nichos}
        nichos = [n for n in nichos if n["nome"].lower() in pedidos]
        if not nichos:
            sys.exit("Nenhum nicho do config.yaml corresponde a --nichos.")

    lim = cfg.get("limites", {})
    limitador = Limitador(lim.get("requisicoes_por_segundo", 2), lim.get("max_requisicoes", 100))
    raio = float(cfg.get("raio_km", 5))
    saida = Path(args.saida or cfg.get("saida", "leads.xlsx"))
    if not saida.is_absolute():
        saida = pasta / saida

    brutos: list[tuple[dict, dict]] = []
    try:
        centro = resolver_centro(cfg, chave, limitador)
        print(f"Centro: {centro[0]:.5f}, {centro[1]:.5f} | raio {raio:g} km")
        for nicho in nichos:
            achados = buscar_nicho(nicho, centro, raio, lim.get("paginas_por_nicho", 3),
                                   chave, limitador)
            print(f"  {nicho['nome']}: {len(achados)} resultados")
            brutos.extend((nicho, l) for l in achados)
    except LimiteAtingido as e:
        print(f"  ! {e}; seguindo com o que foi encontrado", file=sys.stderr)
        if not brutos:
            return 1

    unicos = filtrar_e_deduplicar(brutos, centro, raio)
    print(f"{len(unicos)} comércios únicos dentro do raio. Analisando sites...")

    leads = []
    pagespeed = args.pagespeed
    for i, item in enumerate(unicos.values(), 1):
        url = item["lugar"].get("websiteUri")
        try:
            if args.sem_analise:
                a = AnaliseSite(tem_site=bool(url))
                if url:
                    a.tipo_falso = classificar_url(url, cfg.get("nao_e_site", []))
                    a.site_de_verdade = not a.tipo_falso
            else:
                a = analisar_site(url, cfg, limitador, chave, pagespeed)
        except LimiteAtingido as e:
            print(f"  ! {e}; PageSpeed desativado para o restante", file=sys.stderr)
            pagespeed = False
            a = analisar_site(url, cfg, None, chave, False)
        leads.append(montar_lead(item, a, cfg))
        if url and not args.sem_analise:
            print(f"  [{i}/{len(unicos)}] {leads[-1]['nome']}: {leads[-1]['motivo']}")

    existentes = ler_existentes(saida)
    final = mesclar(leads, existentes)
    try:
        salvar_planilha(final, saida)
    except PermissionError:
        sys.exit(f"Não consegui salvar {saida}. A planilha está aberta no Excel? Feche e rode de novo.")

    novos = sum(1 for l in leads if l["place_id"] not in existentes)
    print(f"\nPlanilha salva: {saida}")
    print(f"{len(final)} leads ({novos} novos) | {limitador.feitas} requisições à API Google")
    print("Top 5:")
    for l in final[:5]:
        print(f"  {l['score']:>3}  {l['nome']}  —  {l['motivo']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
