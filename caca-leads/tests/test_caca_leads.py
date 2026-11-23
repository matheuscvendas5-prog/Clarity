"""Testes offline: a API do Google e os sites são simulados."""
from datetime import date
from pathlib import Path
from unittest import mock

import pytest
import yaml

import requests

import analise_site
import busca
import main
import planilha
import score as sc

CFG = yaml.safe_load((Path(__file__).resolve().parent.parent / "config.yaml").read_text(encoding="utf-8"))
ANO = date.today().year


@pytest.mark.parametrize("url,esperado", [
    ("https://www.instagram.com/barbeariax/", "só Instagram"),
    ("http://linktr.ee/clinica", "só Linktree"),
    ("https://wa.me/5512999999999", "só WhatsApp"),
    ("https://minhaloja.wixsite.com/site", "sem site próprio (wixsite.com)"),
    ("https://petx.blogspot.com", "sem site próprio (blogspot.com)"),
    ("https://m.facebook.com/oficina", "só Facebook"),
    ("https://www.clinicaodonto.com.br", ""),
    ("barbeariadoze.com.br", ""),
])
def test_classificar_url(url, esperado):
    assert analise_site.classificar_url(url, CFG["nao_e_site"]) == esperado


@pytest.mark.parametrize("html,ano", [
    ("<footer>© 2019 Oficina do Zé</footer>", 2019),
    ("<p>&copy; 2015 - 2018 Todos os direitos</p>", 2018),
    ("Copyright 2021. Todos os direitos reservados", 2021),
    ("<p>Fundada em 1990. Telefone 2024-1234</p>", None),
    ("<!-- Copyright 2020 The Inter Project Authors --><footer>© 2025</footer>", 2025),
])
def test_ano_copyright(html, ano):
    assert analise_site.extrair_ano_copyright(html) == ano


@pytest.mark.parametrize("tel,link", [
    ("(12) 99129-6716", "https://wa.me/5512991296716"),
    ("+55 12 99129-6716", "https://wa.me/5512991296716"),
    ("(12) 3921-0000", ""),
    ("", ""),
])
def test_whatsapp(tel, link):
    assert planilha.link_whatsapp(tel) == link


def test_score_sem_site_ativo_ticket_alto():
    score, motivo = sc.calcular_score(analise_site.AnaliseSite(), 4.8, 230, 20, CFG)
    assert score == 40 + 30 + 20
    assert motivo == "sem site | 4,8 com 230 avaliações | ticket alto"


def test_score_instagram():
    a = analise_site.AnaliseSite(tem_site=True, tipo_falso="só Instagram")
    score, motivo = sc.calcular_score(a, 4.2, 30, 0, CFG)
    assert score == 40 + 10 + 6
    assert motivo.startswith("só Instagram")


def test_score_site_ruim_e_bom():
    ruim = analise_site.AnaliseSite(tem_site=True, site_de_verdade=True, https=False, mobile=False,
                         ano_copyright=ANO - 6, tempo_s=4.2, status=200)
    s, m = sc.calcular_score(ruim, None, None, 0, CFG)
    assert s == 30  # limitado a 30
    assert "sem HTTPS" in m and "não é mobile" in m and "lento (4,2s)" in m

    bom = analise_site.AnaliseSite(tem_site=True, site_de_verdade=True, https=True, mobile=True,
                        ano_copyright=ANO, tempo_s=0.8, status=200)
    s, m = sc.calcular_score(bom, 4.0, 10, 0, CFG)
    assert s == 10 + 3
    assert m.startswith("tem site ok")


def test_score_quebrado():
    a = analise_site.AnaliseSite(tem_site=True, site_de_verdade=True, quebrado=True, status=500)
    s, m = sc.calcular_score(a, None, None, 0, CFG)
    assert s == 30 and "site quebrado (500)" in m


class Resp:
    def __init__(self, status=200, json=None, text="", url=""):
        self.status_code, self._json, self.text, self.url = status, json, text, url

    def json(self):
        return self._json


def lugar(pid, nome, lat=-23.2335, lng=-45.8857, site=None, rating=4.7, n=120,
          tel="(12) 99111-2222", status="OPERATIONAL"):
    d = {"id": pid, "displayName": {"text": nome}, "formattedAddress": "Rua X, SJC",
         "nationalPhoneNumber": tel, "rating": rating, "userRatingCount": n,
         "googleMapsUri": f"https://maps.google.com/?cid={pid}", "types": ["store"],
         "location": {"latitude": lat, "longitude": lng}, "businessStatus": status}
    if site:
        d["websiteUri"] = site
    return d


def test_fluxo_completo_com_mesclagem(tmp_path, monkeypatch):
    """Paginação, duplicados, raio, fechados, planilha e preservação de status."""
    cfg = dict(CFG)
    cfg["nichos"] = [{"nome": "Barbearia", "busca": "barbearia", "bonus": 0},
                     {"nome": "Advocacia", "busca": "advogado", "bonus": 20}]
    cfg["limites"] = {"paginas_por_nicho": 3, "requisicoes_por_segundo": 1000,
                      "max_requisicoes": 50}
    cfg_path = tmp_path / "config.yaml"
    cfg_path.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    monkeypatch.setenv("GOOGLE_PLACES_API_KEY", "teste")

    paginas = {
        ("barbearia", None): {"places": [lugar("a", "Barbearia A"),
                                         lugar("b", "Barbearia B", site="https://instagram.com/b")],
                              "nextPageToken": "t2"},
        ("barbearia", "t2"): {"places": [lugar("a", "Barbearia A"),           # duplicado
                                         lugar("longe", "Longe", lat=-23.5),  # fora do raio
                                         lugar("fechada", "F", status="CLOSED_PERMANENTLY")]},
        ("advogado", None): {"places": [lugar("c", "Advocacia C", site="http://advc.com.br",
                                              tel="(12) 3922-0000")]},
    }
    chamadas = []

    def fake_request(metodo, url, **kw):
        chamadas.append(url)
        corpo = kw["json"]
        return Resp(json=paginas[(corpo["textQuery"], corpo.get("pageToken"))])

    def fake_get(url, **kw):
        return Resp(text="<html><footer>© 2017 Adv C</footer></html>", url="http://advc.com.br/")

    saida = tmp_path / "leads.xlsx"
    with mock.patch.object(requests, "request", fake_request), \
         mock.patch.object(requests, "get", fake_get):
        assert main.main(["--config", str(cfg_path), "--saida", str(saida)]) == 0

    assert len(chamadas) == 3  # 2 páginas + 1, centro já em coordenadas
    linhas = planilha.ler_existentes(saida)
    assert set(linhas) == {"a", "b", "c"}
    assert linhas["a"]["motivo"] == "sem site | 4,7 com 120 avaliações"
    assert linhas["b"]["motivo"].startswith("só Instagram")
    assert "sem HTTPS" in linhas["c"]["motivo"] and "não é mobile" in linhas["c"]["motivo"]
    assert linhas["c"]["whatsapp"] is None  # telefone fixo
    assert linhas["a"]["whatsapp"] == "https://wa.me/5512991112222"

    # Usuário edita status/observações, depois roda de novo
    from openpyxl import load_workbook
    wb = load_workbook(saida)
    ws = wb.active
    cab = [c.value for c in ws[1]]
    for row in ws.iter_rows(min_row=2):
        if row[cab.index("place_id")].value == "a":
            row[cab.index("status")].value = "abordado"
            row[cab.index("observações")].value = "ligar sexta"
    wb.save(saida)

    paginas[("barbearia", None)] = {"places": [lugar("a", "Barbearia A", rating=4.9, n=300)]}
    with mock.patch.object(requests, "request", fake_request), \
         mock.patch.object(requests, "get", fake_get):
        assert main.main(["--config", str(cfg_path), "--saida", str(saida)]) == 0

    linhas = planilha.ler_existentes(saida)
    assert linhas["a"]["status"] == "abordado"
    assert linhas["a"]["observações"] == "ligar sexta"
    assert "4,9 com 300 avaliações" in linhas["a"]["motivo"]  # dados atualizados
    assert "b" in linhas  # lead antigo mantido mesmo sem aparecer na busca
    assert linhas["b"]["maps"] == "https://maps.google.com/?cid=b"  # link não se perde

    wb = load_workbook(saida)
    ws = wb.active
    scores = [r[0] for r in ws.iter_rows(min_row=2, values_only=True)]
    assert scores == sorted(scores, reverse=True)
    assert ws.data_validations.dataValidation[0].formula1.startswith('"novo,abordado')


def test_limitador():
    lim = busca.Limitador(1000, 2)
    lim.aguardar(); lim.aguardar()
    with pytest.raises(busca.LimiteAtingido):
        lim.aguardar()
