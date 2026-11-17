"""Importar da Breeze — reads the numbers of a Breeze (HubSpot) daily report for the quick log.

- Only the quick-log numbers come back (conversas, vendas, valor); missing ones are null, never guessed.
- Nothing is saved by the extraction: no report text, no logs, no history.
- On AI failure the route answers 502 and the manual quick log keeps working.
"""

import os

import httpx
import pytest

from tests.conftest import API_URL

os.environ.setdefault("MONGO_URL", "")  # the pure-function tests below import the router without a database
from routers.logs import _to_count, _to_money, normalize_breeze  # noqa: E402

REPORT = """Resumo do dia — 12/11/2026 (gerado pela Breeze)
Ligações realizadas: 15
E-mails enviados: 22
Reuniões agendadas: 4
Negócios ganhos: 3 (Cliente-Secreto-TSCheck Ltda, ...)
Receita fechada: R$ 12.500,00"""


# ------------------------------------------------------------------ parsing (no server needed)


@pytest.mark.parametrize(
    "value,expected",
    [("R$ 12.500,00", 12500.0), ("12,500.00", 12500.0), ("12.500", 12500.0), ("12.5", 12.5), ("R$ 980", 980.0), (3000, 3000.0), ("abc", None), (-5, None), (None, None), (True, None)],
)
def test_money_parsing(value, expected):
    assert _to_money(value) == expected


@pytest.mark.parametrize(
    "value,expected",
    [("15", 15), ("15 ligações", 15), ("1.200", 1200), (3, 3), (3.0, 3), (3.5, None), ("2,5", None), (-1, None), (None, None), (True, None), ("muitas", None)],
)
def test_count_parsing(value, expected):
    assert _to_count(value) == expected


def test_normalize_keeps_missing_numbers_null_and_drops_unknown_keys():
    result = normalize_breeze({"conversations": None, "sales": "3", "revenue": "não informado", "client_names": ["Fulano"], "report_date": "12/11/2026"})
    assert result.conversations is None and result.sales == 3 and result.revenue is None
    assert result.report_date is None  # only YYYY-MM-DD is accepted
    assert "Fulano" not in result.model_dump_json()
    assert set(result.model_dump()) == {"conversations", "sales", "revenue", "report_date", "other_metrics"}


def test_normalize_limits_other_metrics():
    many = [{"label": f"Métrica {index}", "value": str(index)} for index in range(30)] + [{"label": "", "value": "1"}, "lixo"]
    result = normalize_breeze({"other_metrics": many})
    assert len(result.other_metrics) == 12
    with pytest.raises(ValueError):
        normalize_breeze(["não é um objeto"])


# ------------------------------------------------------------------ API


def test_breeze_extract_requires_login_and_content(authenticated_client: httpx.Client):
    with httpx.Client(base_url=API_URL, timeout=30.0) as visitor:
        assert visitor.post("/logs/breeze-extract", data={"report_text": REPORT}).status_code == 401
    assert authenticated_client.post("/logs/breeze-extract", data={"report_text": "   "}).status_code == 422
    not_image = authenticated_client.post("/logs/breeze-extract", files={"image": ("relatorio.pdf", b"%PDF" + b"0" * 500, "application/pdf")})
    assert not_image.status_code == 415


def test_breeze_extract_returns_only_numbers_and_saves_nothing(authenticated_client: httpx.Client):
    logs_before = authenticated_client.get("/logs").json()
    history_before = authenticated_client.get("/analyses").json()
    dashboard_before = authenticated_client.get("/dashboard").json()["summary"]

    response = authenticated_client.post("/logs/breeze-extract", data={"report_text": REPORT})
    if response.status_code == 502:  # AI unavailable: clear message, manual form still works
        assert "manualmente" in response.json()["detail"]
    else:
        assert response.status_code == 200, response.text
        body = response.json()
        assert set(body) == {"conversations", "sales", "revenue", "report_date", "other_metrics"}
        for key in ("conversations", "sales"):
            assert body[key] is None or (isinstance(body[key], int) and body[key] >= 0)
        assert body["revenue"] is None or body["revenue"] >= 0
        assert "Cliente-Secreto-TSCheck" not in response.text  # no client names come back

    # the extraction itself never writes anything
    assert authenticated_client.get("/logs").json() == logs_before
    assert authenticated_client.get("/analyses").json() == history_before
    assert authenticated_client.get("/dashboard").json()["summary"] == dashboard_before


def test_manual_quick_log_still_works_and_feeds_the_kpis(authenticated_client: httpx.Client):
    """The import saves through the same POST /logs: N conversations + M sales, total value on one sale."""
    before = authenticated_client.get("/dashboard").json()["summary"]
    for _ in range(2):
        assert authenticated_client.post("/logs", json={"kind": "call", "contact": "", "amount": 0, "notes": "Importado da Breeze"}).status_code == 200
    assert authenticated_client.post("/logs", json={"kind": "sale", "contact": "", "amount": 1500.5, "notes": "Importado da Breeze"}).status_code == 200
    assert authenticated_client.post("/logs", json={"kind": "sale", "contact": "", "amount": 0, "notes": "Importado da Breeze"}).status_code == 200
    after = authenticated_client.get("/dashboard").json()["summary"]
    assert after["calls"] == before["calls"] + 2
    assert after["sales"] == before["sales"] + 2
    assert after["revenue"] == pytest.approx(before["revenue"] + 1500.5)
