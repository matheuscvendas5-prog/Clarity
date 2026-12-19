"""Relatório da Call — /api/call-report.

Runs in-process against an in-memory MongoDB (mongomock) with the Groq call replaced,
so no real database, running backend or AI key is required.
"""

import json
import os
from datetime import datetime

import pytest

mongomock_motor = pytest.importorskip("mongomock_motor")
os.environ.setdefault("MONGO_URL", "")

import httpx  # noqa: E402
from fastapi import FastAPI  # noqa: E402

import lib.rate_limit as rate_limit  # noqa: E402
import routers.analysis as core  # noqa: E402
import routers.call_report as call_report  # noqa: E402
from lib.auth import get_current_user  # noqa: E402
from lib.call_report_logic import DEFAULT_RUBRIC, score_report, seller_talk_share  # noqa: E402
from models.auth import UserPublic  # noqa: E402

OWNER = UserPublic(id="owner-1", email="owner@example.com", name="Owner", created_at=datetime.utcnow())
TRANSCRIPT = "[00:00] Rafael: Oi, tudo bem? Me conta da sua agenda.\n[00:05] Juliana: Tenho horários vazios na terça e na quarta, uns dez por semana.\n[00:20] Rafael: Então conversa com seu marido e me dá um retorno."
AI_ANSWER = {
    "headline": "Boa descoberta, sem próximo passo",
    "verdict": "A cliente tem dor clara. Saiu sem data.",
    "seller_name": "Rafael",
    "interest_level": "médio",
    "close_risk": "alto",
    "pillars": [
        {"key": "D", "criteria": [{"score": 9}, {"score": 10}, {"score": 9}, {"score": 2}]},
        {"key": "E", "criteria": [{"score": 5}, {"score": 3}, {"score": 4}, {"score": 6}]},
        {"key": "F", "criteria": [{"score": 6}, {"score": 3}, {"score": 1}, {"score": 3}]},
    ],
    "objections": [{"objection": "Marido", "handling": "não tratada", "quote": "me dá um retorno"}],
    "improvements": [{"title": "Saiu sem data", "say_instead": "Que horário amanhã vocês dois conseguem?"}],
    "follow_up_message": "Oi Juliana, faço uma chamada rápida com vocês dois amanhã?",
    "crm_note": {"next_step": "Call com o casal"},
}


@pytest.fixture
def env(monkeypatch):
    database = mongomock_motor.AsyncMongoMockClient()["clarity_call_report_test"]
    monkeypatch.setattr(call_report, "db", database)
    monkeypatch.setattr(rate_limit, "db", database)
    monkeypatch.setenv("AI_RATE_LIMIT_PER_HOUR", "100")
    state = {"answer": json.dumps(AI_ANSWER), "fail": False, "prompts": []}

    async def fake_groq(prompt: str, image_data_url: str | None = None, max_tokens: int = 3000) -> str:
        state["prompts"].append(prompt)
        if state["fail"]:
            raise httpx.ConnectError("groq fora do ar")
        return state["answer"]

    monkeypatch.setattr(core, "_ask_groq", fake_groq)
    app = FastAPI()
    app.include_router(call_report.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: OWNER
    return database, state, app


async def _client(app):
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


def test_scores_are_computed_not_trusted():
    pillars, overall = score_report(DEFAULT_RUBRIC, AI_ANSWER["pillars"])
    assert [p["score"] for p in pillars] == [7.5, 4.5, 3.2]
    assert overall == 5.1


def test_talk_share():
    assert seller_talk_share(TRANSCRIPT, "Rafael") is not None
    assert seller_talk_share("sem falantes aqui", "Rafael") is None


async def test_default_setup_then_save(env):
    database, _, app = env
    async with await _client(app) as client:
        first = (await client.get("/api/call-report/setup")).json()
        assert first["is_default_rubric"] is True
        assert [p["key"] for p in first["rubric"]["pillars"]] == ["D", "E", "F"]
        body = {"rubric": first["rubric"], "products": [{"id": "p1", "name": "Mentoria"}]}
        saved = await client.put("/api/call-report/setup", json=body)
        assert saved.status_code == 200 and saved.json()["is_default_rubric"] is False
        again = (await client.get("/api/call-report/setup")).json()
        assert again["products"][0]["name"] == "Mentoria"


async def test_report_uses_rubric_and_product_and_saves_only_summary(env):
    database, state, app = env
    async with await _client(app) as client:
        setup = (await client.get("/api/call-report/setup")).json()
        await client.put("/api/call-report/setup", json={"rubric": setup["rubric"], "products": [{"id": "p1", "name": "Mentoria Teste", "price": "R$ 497"}]})
        response = await client.post("/api/call-report", json={"transcript": TRANSCRIPT, "contact": "Juliana", "product_id": "p1"})
    assert response.status_code == 200
    report = response.json()
    assert report["overall_score"] == 5.1
    assert report["product_name"] == "Mentoria Teste"
    assert report["objections"][0]["handling"] == "não tratada"
    assert "Mentoria Teste" in state["prompts"][0] and "Descoberta" in state["prompts"][0]
    saved = await database.analyses.find_one({"id": report["id"]})
    assert saved["diagnosis"].startswith("Nota 5,1.")
    assert TRANSCRIPT not in json.dumps(saved, default=str)


async def test_ai_failure_returns_503(env):
    _, state, app = env
    state["fail"] = True
    async with await _client(app) as client:
        response = await client.post("/api/call-report", json={"transcript": TRANSCRIPT})
    assert response.status_code == 503
