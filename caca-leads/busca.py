"""Fontes de dados: Google Places API (New) com cache, ou CSV manual."""
from __future__ import annotations

import csv
import json
import math
import re
import time
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path

import requests

PLACES_URL = "https://places.googleapis.com/v1/places:searchText"
FIELD_MASK = ",".join([
    "places.id", "places.displayName", "places.formattedAddress",
    "places.nationalPhoneNumber", "places.websiteUri", "places.rating",
    "places.userRatingCount", "places.googleMapsUri", "places.types",
    "places.location",  # necessário para descartar quem está fora do raio
    "nextPageToken",
])


# ---------------------------------------------------------------------------
# Erros e controle de custo
# ---------------------------------------------------------------------------
class LimiteAtingido(Exception):
    pass


class ErroAPI(Exception):
    def __init__(self, status: int, mensagem: str, fatal: bool):
        super().__init__(mensagem)
        self.status, self.fatal = status, fatal


class Contador:
    """Conta as requisições à Places API e faz a pausa entre elas."""

    def __init__(self, maximo: int, pausa_s: float = 1.0):
        self.maximo, self.pausa_s = maximo, pausa_s
        self.usadas = 0
        self._ultima: float | None = None

    def reservar(self) -> None:
        if self.usadas >= self.maximo:
            raise LimiteAtingido(
                f"Limite de {self.maximo} requisições por execução atingido. "
                "Rode de novo amanhã (o cache evita repetir nichos já buscados) "
                "ou aumente max_requests_por_execucao no config.yaml.")
        if self._ultima is not None:
            espera = self._ultima + self.pausa_s - time.monotonic()
            if espera > 0:
                time.sleep(espera)
        self._ultima = time.monotonic()
        self.usadas += 1

    def __str__(self) -> str:
        return f"{self.usadas}/{self.maximo}"


def _detalhe(r: requests.Response) -> str:
    try:
        return r.json()["error"]["message"]
    except Exception:
        return r.text[:200]


def erro_da_resposta(r: requests.Response) -> ErroAPI:
    d = _detalhe(r)
    if r.status_code == 403:
        return ErroAPI(403, (
            "A Google recusou a chave (403). Confira no Google Cloud Console:\n"
            "  1) a 'Places API (New)' está ATIVADA no projeto da chave;\n"
            "  2) o faturamento (billing) está ativo no projeto;\n"
            "  3) a chave não tem restrição que bloqueie a Places API (New).\n"
            f"  Detalhe da Google: {d}"), fatal=True)
    if r.status_code == 401:
        return ErroAPI(401, f"Chave inválida (401). Confira GOOGLE_PLACES_API_KEY no .env. Detalhe: {d}",
                       fatal=True)
    if r.status_code == 429:
        return ErroAPI(429, (
            "Limite de uso da Google atingido (429). Espere alguns minutos e rode de novo, "
            "ou aumente a cota da Places API no Google Cloud Console. "
            f"Detalhe: {d}"), fatal=True)
    if r.status_code == 400:
        return ErroAPI(400, f"Requisição recusada (400): {d}. Confira o config.yaml.", fatal=False)
    return ErroAPI(r.status_code, f"Erro {r.status_code} da Google: {d}", fatal=False)


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def slug(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def distancia_km(lat1, lng1, lat2, lng2) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(a))


def _num(v) -> float | None:
    """Aceita "4,8" ou "4.8"."""
    t = str(v or "").strip().replace(",", ".")
    try:
        return float(t) if t else None
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# Cache
# ---------------------------------------------------------------------------
def caminho_cache(pasta: Path, nicho: str) -> Path:
    return pasta / f"places_{slug(nicho)}.json"


def _parametros(nicho: str, cfg: dict) -> dict:
    return {"query": f"{nicho} em {cfg['cidade']}", "lat": cfg["centro"]["lat"],
            "lng": cfg["centro"]["lng"], "raio_km": cfg["raio_km"],
            "paginas": cfg.get("paginas_por_nicho", 3)}


def ler_cache(pasta: Path, nicho: str, cfg: dict, qualquer_idade: bool = False) -> dict | None:
    """Retorna {"data": datetime, "places": [...]} se o cache servir."""
    arq = caminho_cache(pasta, nicho)
    if not arq.exists():
        return None
    try:
        dados = json.loads(arq.read_text(encoding="utf-8"))
        data = datetime.fromisoformat(dados["data"])
    except Exception:
        return None
    if not qualquer_idade:
        if dados.get("parametros") != _parametros(nicho, cfg):
            return None  # mudou cidade/centro/raio: busca de novo
        if datetime.now() - data > timedelta(days=cfg.get("cache_dias", 7)):
            return None
    return {"data": data, "places": dados.get("places", [])}


def salvar_cache(pasta: Path, nicho: str, cfg: dict, places: list[dict]) -> None:
    pasta.mkdir(parents=True, exist_ok=True)
    caminho_cache(pasta, nicho).write_text(json.dumps({
        "data": datetime.now().isoformat(timespec="seconds"),
        "parametros": _parametros(nicho, cfg),
        "places": places,
    }, ensure_ascii=False, indent=1), encoding="utf-8")


# ---------------------------------------------------------------------------
# Google Places
# ---------------------------------------------------------------------------
def buscar_api(nicho: str, cfg: dict, chave: str,
               contador: Contador) -> tuple[list[dict], Exception | None]:
    """Busca um nicho paginando. Retorna (places, interrupcao).
    Se parar no meio (limite/erro) depois de já ter resultados, devolve o que
    achou junto com a exceção; sem nenhum resultado, a exceção é lançada."""
    p = _parametros(nicho, cfg)
    corpo = {
        "textQuery": p["query"],
        "languageCode": "pt-BR",
        "regionCode": "BR",
        "pageSize": 20,
        "locationBias": {"circle": {
            "center": {"latitude": p["lat"], "longitude": p["lng"]},
            "radius": min(float(p["raio_km"]) * 1000, 50000.0),
        }},
    }
    headers = {"Content-Type": "application/json", "X-Goog-Api-Key": chave,
               "X-Goog-FieldMask": FIELD_MASK}
    places: list[dict] = []
    try:
        for _ in range(p["paginas"]):
            contador.reservar()
            try:
                r = requests.post(PLACES_URL, headers=headers, json=corpo, timeout=30)
            except requests.RequestException as e:
                raise ErroAPI(0, f"Sem conexão com a Google ({type(e).__name__}). Verifique a internet.",
                              fatal=True)
            if r.status_code != 200:
                raise erro_da_resposta(r)
            dados = r.json()
            places.extend(dados.get("places") or [])
            token = dados.get("nextPageToken")
            if not token:
                break
            corpo["pageToken"] = token
    except (LimiteAtingido, ErroAPI) as e:
        if not places:
            raise
        return places, e
    return places, None


def requisicoes_previstas(nichos: list[str], cfg: dict, pasta_cache: Path,
                          forcar: bool) -> list[tuple[str, int, datetime | None]]:
    """Para o --dry-run: (nicho, requisições máximas, data do cache usado)."""
    plano = []
    for n in nichos:
        c = None if forcar else ler_cache(pasta_cache, n, cfg)
        plano.append((n, 0 if c else cfg.get("paginas_por_nicho", 3), c["data"] if c else None))
    return plano


def place_para_lead(place: dict, nicho: str) -> dict:
    return {
        "id": place["id"],
        "nome": (place.get("displayName") or {}).get("text", ""),
        "nicho": nicho,
        "telefone": place.get("nationalPhoneNumber") or "",
        "site": place.get("websiteUri") or "",
        "endereco": place.get("formattedAddress") or "",
        "nota": place.get("rating"),
        "avaliacoes": place.get("userRatingCount"),
        "link_maps": place.get("googleMapsUri") or "",
        "_location": place.get("location"),
    }


def filtrar_e_deduplicar(leads: list[dict], cfg: dict) -> tuple[list[dict], int, int]:
    """Remove fora do raio e duplicados. Retorna (leads, fora_do_raio, duplicados)."""
    lat, lng, raio = cfg["centro"]["lat"], cfg["centro"]["lng"], float(cfg["raio_km"])
    vistos, saida, fora, dup = set(), [], 0, 0
    for l in leads:
        if l["id"] in vistos:
            dup += 1
            continue
        loc = l.get("_location")
        if loc and distancia_km(lat, lng, loc["latitude"], loc["longitude"]) > raio:
            fora += 1
            continue
        vistos.add(l["id"])
        saida.append(l)
    return saida, fora, dup


# ---------------------------------------------------------------------------
# CSV manual
# ---------------------------------------------------------------------------
COLUNAS_CSV = ["nome", "nicho", "telefone", "site", "endereco", "nota", "avaliacoes", "link_maps"]


def ler_csv(caminho: Path) -> list[dict]:
    """Lê o CSV (aceita ; ou , como separador). Só nome e nicho são obrigatórios."""
    texto = caminho.read_text(encoding="utf-8-sig")
    try:
        dialeto = csv.Sniffer().sniff(texto.splitlines()[0], delimiters=";,")
    except (csv.Error, IndexError):
        dialeto = csv.excel
    leads, ignoradas = [], 0
    for linha in csv.DictReader(texto.splitlines(), dialect=dialeto):
        linha = {(k or "").strip().lower(): (v or "").strip() for k, v in linha.items()}
        if not linha.get("nome") or not linha.get("nicho"):
            ignoradas += 1
            continue
        av = re.sub(r"\D", "", linha.get("avaliacoes", ""))
        leads.append({
            "id": "csv:" + slug(linha["nome"] + re.sub(r"\D", "", linha.get("telefone", ""))),
            "nome": linha["nome"],
            "nicho": linha["nicho"],
            "telefone": linha.get("telefone", ""),
            "site": linha.get("site", ""),
            "endereco": linha.get("endereco", ""),
            "nota": _num(linha.get("nota")),
            "avaliacoes": int(av) if av else None,
            "link_maps": linha.get("link_maps", ""),
        })
    if ignoradas:
        print(f"  ! {ignoradas} linha(s) do CSV sem nome ou nicho foram ignoradas")
    return leads
