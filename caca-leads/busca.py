"""Busca de comércios no Google Places API (New) - Text Search."""
from __future__ import annotations

import math
import sys
import time

import requests

PLACES_URL = "https://places.googleapis.com/v1/places:searchText"

# "location" filtra pelo raio e "businessStatus" descarta comércios fechados.
CAMPOS = (
    "id", "displayName", "formattedAddress", "nationalPhoneNumber", "websiteUri",
    "rating", "userRatingCount", "googleMapsUri", "types", "location", "businessStatus",
)
FIELD_MASK = ",".join("places." + c for c in CAMPOS) + ",nextPageToken"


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
    """Requisição respeitando o limitador, com nova tentativa em 429/5xx."""
    for i in range(tentativas):
        limitador.aguardar()
        try:
            r = requests.request(metodo, url, **kw)
        except requests.RequestException:
            if i == tentativas - 1:
                raise
        else:
            if (r.status_code != 429 and r.status_code < 500) or i == tentativas - 1:
                return r
        time.sleep(2 ** i)
    raise RuntimeError("inalcançável")


def erro_api(r: requests.Response) -> str:
    try:
        return r.json()["error"]["message"]
    except Exception:
        return r.text[:300]


def distancia_km(lat1, lng1, lat2, lng2) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(a))


def _cabecalhos(chave: str, field_mask: str) -> dict:
    return {"Content-Type": "application/json", "X-Goog-Api-Key": chave,
            "X-Goog-FieldMask": field_mask}


def resolver_centro(cfg: dict, chave: str, limitador: Limitador) -> tuple[float, float]:
    """Usa latitude/longitude do config; se faltar, localiza o endereço."""
    centro = cfg.get("centro") or {}
    lat, lng = centro.get("latitude"), centro.get("longitude")
    if lat is not None and lng is not None:
        return float(lat), float(lng)
    endereco = centro.get("endereco")
    if not endereco:
        sys.exit("config.yaml: informe centro.latitude/longitude ou centro.endereco")
    r = requisitar(limitador, "POST", PLACES_URL, timeout=20,
                   headers=_cabecalhos(chave, "places.location"),
                   json={"textQuery": endereco, "languageCode": "pt-BR", "regionCode": "BR"})
    if r.status_code != 200:
        sys.exit(f"Erro ao localizar o endereço do centro: {erro_api(r)}")
    lugares = r.json().get("places") or []
    if not lugares:
        sys.exit(f"Endereço do centro não encontrado: {endereco}")
    loc = lugares[0]["location"]
    return loc["latitude"], loc["longitude"]


def buscar_nicho(nicho: dict, centro: tuple[float, float], raio_km: float,
                 paginas: int, chave: str, limitador: Limitador) -> list[dict]:
    """Busca um nicho, paginando até `paginas` páginas de 20 resultados."""
    corpo = {
        "textQuery": nicho["busca"],
        "languageCode": "pt-BR",
        "regionCode": "BR",
        "pageSize": 20,
        "locationBias": {"circle": {
            "center": {"latitude": centro[0], "longitude": centro[1]},
            "radius": min(raio_km * 1000, 50000.0),
        }},
    }
    resultados: list[dict] = []
    for _ in range(paginas):
        r = requisitar(limitador, "POST", PLACES_URL, timeout=20,
                       headers=_cabecalhos(chave, FIELD_MASK), json=corpo)
        if r.status_code != 200:
            print(f"  ! erro na busca '{nicho['nome']}': {erro_api(r)}", file=sys.stderr)
            break
        dados = r.json()
        resultados.extend(dados.get("places") or [])
        token = dados.get("nextPageToken")
        if not token:
            break
        corpo["pageToken"] = token
    return resultados


def filtrar_e_deduplicar(achados: list[tuple[dict, dict]], centro: tuple[float, float],
                         raio_km: float) -> dict[str, dict]:
    """Remove fora do raio, fechados e duplicados por place_id (fica o 1º nicho)."""
    unicos: dict[str, dict] = {}
    for nicho, lugar in achados:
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
