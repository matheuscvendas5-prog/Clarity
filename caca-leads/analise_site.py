"""Análise do site de cada comércio (status, HTTPS, mobile, copyright, velocidade)."""
from __future__ import annotations

import re
import sys
import time
from dataclasses import dataclass
from datetime import date
from urllib.parse import urlparse

import requests

from busca import LimiteAtingido, Limitador, erro_api, requisitar

PAGESPEED_URL = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")

NOMES_FALSOS = {
    "instagram.com": "só Instagram",
    "facebook.com": "só Facebook", "fb.com": "só Facebook", "fb.me": "só Facebook",
    "linktr.ee": "só Linktree", "linktree.com": "só Linktree",
    "wa.me": "só WhatsApp", "whatsapp.com": "só WhatsApp", "wa.link": "só WhatsApp",
    "ifood.com.br": "só iFood",
}

RE_VIEWPORT = re.compile(r"<meta[^>]+name\s*=\s*[\"']?viewport", re.I)
RE_COMENTARIO = re.compile(r"<!--.*?-->", re.S)
RE_COPYRIGHT = re.compile(
    r"(?:©|&copy;|&#169;|&#xa9;|copyright|direitos reservados)"
    r"[^<]{0,80}?((?:19|20)\d{2})(?:\s*[-–—]\s*((?:19|20)\d{2}))?",
    re.I,
)


@dataclass
class AnaliseSite:
    tem_site: bool = False
    site_de_verdade: bool = False
    tipo_falso: str = ""          # ex.: "só Instagram"
    quebrado: bool = False
    status: int | None = None
    erro: str = ""
    https: bool | None = None
    mobile: bool | None = None
    ano_copyright: int | None = None
    tempo_s: float | None = None
    pagespeed: int | None = None


def classificar_url(url: str, dominios_falsos: list[str]) -> str:
    """"" se for site de verdade; senão uma descrição curta (ex.: "só Instagram")."""
    host = (urlparse(url if "://" in url else "http://" + url).hostname or "").lower()
    host = host.removeprefix("www.")
    for dom in dominios_falsos:
        dom = dom.lower()
        if host == dom or host.endswith("." + dom):
            return NOMES_FALSOS.get(dom, f"sem site próprio ({dom})")
    return ""


def extrair_ano_copyright(html: str) -> int | None:
    html = RE_COMENTARIO.sub(" ", html)  # ignora licenças de fontes em comentários
    anos = []
    for m in RE_COPYRIGHT.finditer(html):
        anos.extend(int(a) for a in m.groups() if a)
    anos = [a for a in anos if 1995 <= a <= date.today().year + 1]
    return max(anos) if anos else None


def so_classificar(url: str | None, cfg: dict) -> AnaliseSite:
    """Sem visitar o site: só diz se é rede social/subdomínio grátis."""
    a = AnaliseSite(tem_site=bool(url))
    if url:
        a.tipo_falso = classificar_url(url, cfg.get("nao_e_site", []))
        a.site_de_verdade = not a.tipo_falso
    return a


def analisar_site(url: str | None, cfg: dict, limitador: Limitador | None = None,
                  chave: str = "", usar_pagespeed: bool = False) -> AnaliseSite:
    a = so_classificar(url, cfg)
    if not a.site_de_verdade:
        return a

    timeout = cfg.get("analise_site", {}).get("timeout_s", 10)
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
    """Nota de desempenho mobile (0-100) do Google PageSpeed Insights."""
    try:
        r = requisitar(limitador, "GET", PAGESPEED_URL, tentativas=2, timeout=90, params={
            "url": url, "strategy": "mobile", "category": "performance", "key": chave})
        if r.status_code != 200:
            print(f"  ! PageSpeed falhou para {url}: {erro_api(r)}", file=sys.stderr)
            return None
        nota = r.json()["lighthouseResult"]["categories"]["performance"]["score"]
        return round(nota * 100) if nota is not None else None
    except LimiteAtingido:
        raise
    except Exception as e:
        print(f"  ! PageSpeed falhou para {url}: {e}", file=sys.stderr)
        return None
