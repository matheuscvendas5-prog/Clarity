"""Busca com a API simulada: paginação, raio, duplicados, limite, cache e erros."""
from pathlib import Path
from unittest import mock

import pytest
import yaml

import busca

CFG = yaml.safe_load((Path(__file__).resolve().parent.parent / "config.yaml").read_text(encoding="utf-8"))
CFG = dict(CFG, pausa_entre_chamadas_s=0)


class Resp:
    def __init__(self, status=200, dados=None):
        self.status_code, self._d, self.text = status, dados or {}, ""

    def json(self):
        return self._d


def place(pid, lat=-23.2580, lng=-45.8960):
    return {"id": pid, "displayName": {"text": pid}, "location": {"latitude": lat, "longitude": lng}}


def test_pagina_e_filtra(tmp_path):
    respostas = iter([
        Resp(dados={"places": [place("a"), place("b")], "nextPageToken": "t"}),
        Resp(dados={"places": [place("a"), place("longe", lat=-23.0)]}),
    ])
    corpos = []
    with mock.patch.object(busca.requests, "post", lambda *a, **k: corpos.append(k["json"].copy()) or next(respostas)):
        c = busca.Contador(40, 0)
        places, interr = busca.buscar_api("barbearia", CFG, "x", c)
    assert interr is None and c.usadas == 2
    assert corpos[0]["textQuery"] == "barbearia em São José dos Campos, SP"
    assert corpos[1]["pageToken"] == "t"
    leads, fora, dup = busca.filtrar_e_deduplicar([busca.place_para_lead(p, "barbearia") for p in places], CFG)
    assert [l["id"] for l in leads] == ["a", "b"] and fora == 1 and dup == 1


def test_limite_devolve_parcial():
    resp = Resp(dados={"places": [place("a")], "nextPageToken": "t"})
    with mock.patch.object(busca.requests, "post", lambda *a, **k: resp):
        places, interr = busca.buscar_api("barbearia", CFG, "x", busca.Contador(2, 0))
    assert len(places) == 2 and isinstance(interr, busca.LimiteAtingido)
    with pytest.raises(busca.LimiteAtingido):
        busca.buscar_api("barbearia", CFG, "x", busca.Contador(0, 0))


@pytest.mark.parametrize("status,trecho", [(403, "billing"), (429, "Espere alguns minutos")])
def test_erros_claros(status, trecho):
    with mock.patch.object(busca.requests, "post", lambda *a, **k: Resp(status)):
        with pytest.raises(busca.ErroAPI) as e:
            busca.buscar_api("barbearia", CFG, "x", busca.Contador(40, 0))
    assert trecho in str(e.value) and e.value.fatal


def test_cache(tmp_path):
    assert busca.ler_cache(tmp_path, "pet shop", CFG) is None
    busca.salvar_cache(tmp_path, "pet shop", CFG, [place("a")])
    assert (tmp_path / "places_pet-shop.json").exists()
    assert busca.ler_cache(tmp_path, "pet shop", CFG)["places"][0]["id"] == "a"
    outro_raio = dict(CFG, raio_km=2)
    assert busca.ler_cache(tmp_path, "pet shop", outro_raio) is None
    assert busca.ler_cache(tmp_path, "pet shop", outro_raio, qualquer_idade=True) is not None
    plano = busca.requisicoes_previstas(["pet shop", "barbearia"], CFG, tmp_path, forcar=False)
    assert [(n, q) for n, q, _ in plano] == [("pet shop", 0), ("barbearia", 3)]


def test_csv(tmp_path):
    arq = tmp_path / "e.csv"
    arq.write_text("nome;nicho;telefone;nota;avaliacoes\nZé Barbeiro;barbearia;(12) 99999-0000;4,7;1.234\n;pet shop;;;\n",
                   encoding="utf-8")
    leads = busca.ler_csv(arq)
    assert len(leads) == 1
    l = leads[0]
    assert l["id"] == "csv:ze-barbeiro12999990000" and l["nota"] == 4.7 and l["avaliacoes"] == 1234
