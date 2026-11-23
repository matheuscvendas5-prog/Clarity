"""Análise dos sites: status, HTTPS, mobile, copyright, tempo e PageSpeed."""
from __future__ import annotations

import re
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date
from urllib.parse import urlparse

import requests

PAGESPEED_URL = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/130.0 Safari/537.36")

NOMES_AMIGAVEIS = {
    "instagram.com": "só Instagram", "facebook.com": "só Facebook", "fb.com": "só Facebook",
    "linktr.ee": "só Linktree", "wa.me": "só WhatsApp", "api.whatsapp.com": "só WhatsApp",
    "whatsapp.com": "só WhatsApp",
}

RE_VIEWPORT = re.compile(r"<meta[^>]+name\s*=\s*[\"']?viewport", re.I)
RE_COMENTARIO = re.compile(r"<!--.*?-->", re.S)
RE_COPYRIGHT = re.compile(
    r"(?:©|&copy;|&#169;|&#xa9;|copyright)[^<]{0,80}?(20\d{2})(?:\s*[-–—/]\s*(20\d{2}))?", re.I)


@dataclass
class AnaliseSite:
    tem_site: bool = False
    site_de_verdade: bool = False
    tipo_falso: str = ""            # ex.: "só Instagram"
    status: int | None = None
    https: bool | None = None
    tempo_s: float | None = None
    mobile: bool | None = None      # tem <meta name="viewport">
    ano_copyright: int | None = None
    erro: str = ""                  # timeout, SSL, DNS, conexão
    pagespeed: int | None = None

    @property
    def quebrado(self) -> bool:
        return bool(self.erro) or (self.status is not None and self.status >= 400)


def _host(url: str) -> str:
    u = url if "://" in url else "http://" + url
    return (urlparse(u).hostname or "").lower().removeprefix("www.")


def classificar_url(url: str, lista: list[str]) -> str:
    """"" se for site de verdade; senão um texto curto ("só Instagram", ...)."""
    host = _host(url)
    for item in lista:
        item = item.strip().lower()
        if "." in item:
            casou = host == item or host.endswith("." + item)
        else:
            casou = item.replace(" ", "") in host
        if casou:
            return NOMES_AMIGAVEIS.get(item, f"sem site próprio ({item})")
    return ""


def extrair_ano_copyright(html: str) -> int | None:
    html = RE_COMENTARIO.sub(" ", html)  # ignora licenças de fontes em comentários
    anos = [int(a) for m in RE_COPYRIGHT.finditer(html) for a in m.groups() if a]
    anos = [a for a in anos if a <= date.today().year + 1]
    return max(anos) if anos else None


def classificar(url: str | None, cfg: dict) -> AnaliseSite:
    """Sem acessar a internet: só diz se tem site e se é "de verdade"."""
    a = AnaliseSite(tem_site=bool(url and url.strip()))
    if a.tem_site:
        a.tipo_falso = classificar_url(url, cfg.get("sem_site_de_verdade", []))
        a.site_de_verdade = not a.tipo_falso
    return a


def _tipo_erro(e: Exception) -> str:
    if isinstance(e, requests.exceptions.Timeout):
        return "timeout"
    if isinstance(e, requests.exceptions.SSLError):
        return "erro SSL"
    texto = str(e)
    if any(s in texto for s in ("NameResolution", "Name or service not known",
                                "getaddrinfo", "nodename nor servname", "No address")):
        return "erro DNS"
    return "erro de conexão"


def visitar(url: str, cfg: dict) -> AnaliseSite:
    a = classificar(url, cfg)
    if not a.site_de_verdade:
        return a
    if "://" not in url:
        url = "http://" + url
    timeout = cfg.get("analise_site", {}).get("timeout_s", 10)
    inicio = time.monotonic()
    try:
        r = requests.get(url, timeout=timeout, allow_redirects=True,
                         headers={"User-Agent": USER_AGENT, "Accept-Language": "pt-BR,pt;q=0.9"})
        a.tempo_s = round(time.monotonic() - inicio, 2)
        a.status = r.status_code
        a.https = urlparse(r.url).scheme == "https"
        if r.status_code < 400:
            html = r.text[:2_000_000]
            a.mobile = bool(RE_VIEWPORT.search(html))
            a.ano_copyright = extrair_ano_copyright(html)
    except Exception as e:
        a.erro = _tipo_erro(e)
    return a


def nota_pagespeed(url: str, cfg: dict, chave: str = "") -> int | None:
    """Nota de desempenho mobile (0-100). A chave é opcional."""
    params = {"url": url, "strategy": "mobile", "category": "performance"}
    if chave:
        params["key"] = chave
    try:
        r = requests.get(PAGESPEED_URL, params=params,
                         timeout=cfg.get("analise_site", {}).get("pagespeed_timeout_s", 60))
        if r.status_code != 200:
            return None
        nota = r.json()["lighthouseResult"]["categories"]["performance"]["score"]
        return round(nota * 100) if nota is not None else None
    except Exception:
        return None


def analisar_todos(urls: list[str], cfg: dict, pagespeed: bool = False,
                   chave: str = "") -> dict[str, AnaliseSite]:
    """Analisa os sites em paralelo. Retorna {url: AnaliseSite}."""
    unicas = sorted({u for u in urls if u})
    workers = cfg.get("analise_site", {}).get("workers", 8)

    def tarefa(url: str) -> AnaliseSite:
        a = visitar(url, cfg)
        if pagespeed and a.site_de_verdade and not a.quebrado:
            a.pagespeed = nota_pagespeed(url, cfg, chave)
        return a

    if not unicas:
        return {}
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return dict(zip(unicas, ex.map(tarefa, unicas)))
