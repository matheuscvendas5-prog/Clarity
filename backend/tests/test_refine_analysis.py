""""Carta na manga" — POST /api/analyses/{id}/refine.

Runs in-process against an in-memory MongoDB (mongomock) with the Groq call replaced,
so no real database, running backend or AI key is required.
"""

import json
import os
from datetime import datetime

import pytest

mongomock_motor = pytest.importorskip("mongomock_motor")
os.environ.setdefault("MONGO_URL", "")  # import the routers without a real database

import httpx  # noqa: E402
from fastapi import FastAPI  # noqa: E402

import lib.rate_limit as rate_limit  # noqa: E402
import routers.analysis as core  # noqa: E402
import routers.history as history  # noqa: E402
from lib.auth import get_current_user  # noqa: E402
from models.auth import UserPublic  # noqa: E402

OWNER = UserPublic(id="owner-1", email="owner@example.com", name="Owner", created_at=datetime.utcnow())
OTHER = UserPublic(id="other-1", email="other@example.com", name="Other", created_at=datetime.utcnow())
ORIGINAL_MESSAGES = ["Mensagem original A", "Mensagem original B"]
GOAL = "O objetivo é que ele entre para a Nova Aliança, mas, do jeito que foi, ele vai ser perdido."
AI_ANSWER = {
    "approach": "Pare de vender o plano e mostre por que a Nova Aliança resolve o que ele contou.",
    "next_action": "Pergunte se ele toparia conhecer a Nova Aliança numa conversa de 10 minutos.",
    "suggested_messages": ["Nova mensagem 1", "Nova mensagem 2", "  "],
}


@pytest.fixture
def env(monkeypatch):
    database = mongomock_motor.AsyncMongoMockClient()["clarity_refine_test"]
    monkeypatch.setattr(history, "db", database)
    monkeypatch.setattr(rate_limit, "db", database)
    monkeypatch.setenv("AI_RATE_LIMIT_PER_HOUR", "100")
    prompts: list[str] = []
    state = {"answer": json.dumps(AI_ANSWER), "fail": False, "user": OWNER}

    async def fake_groq(prompt: str, image_data_url: str | None = None) -> str:
        prompts.append(prompt)
        if state["fail"]:
            raise httpx.ConnectError("groq fora do ar")
        return state["answer"]

    monkeypatch.setattr(core, "_ask_groq", fake_groq)
    app = FastAPI()
    app.include_router(history.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: state["user"]
    return database, prompts, state, app


async def _seed(database, user_id: str = OWNER.id, analysis_id: str = "analysis-1", **extra) -> None:
    await database.analyses.insert_one({
        "id": analysis_id,
        "user_id": user_id,
        "analysis_type": "whatsapp",
        "contact": "Rafael",
        "diagnosis": "Lead interessado, mas travado no preço.",
        "blind_spot": "Não perguntou o que ele quer resolver.",
        "next_action": "Pergunte o que pesa mais na decisão.",
        "suggested_messages": ORIGINAL_MESSAGES,
        "created_at": datetime.utcnow(),
        **extra,
    })


async def _refine(app, analysis_id: str = "analysis-1", context: str = GOAL) -> httpx.Response:
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        return await client.post(f"/api/analyses/{analysis_id}/refine", json={"context": context})


async def test_refine_returns_new_approach_and_keeps_the_original(env):
    database, prompts, _, app = env
    await _seed(database)

    response = await _refine(app)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["remaining"] == 2
    assert body["refinement"]["context"] == GOAL
    assert body["refinement"]["approach"] == AI_ANSWER["approach"]
    assert body["refinement"]["suggested_messages"] == ["Nova mensagem 1", "Nova mensagem 2"]

    # The prompt is built from the saved analysis + the new context only.
    assert GOAL in prompts[0]
    assert "Lead interessado, mas travado no preço." in prompts[0]
    assert "Não perguntou o que ele quer resolver." in prompts[0]
    assert "Mensagem original A" in prompts[0]

    saved = await database.analyses.find_one({"id": "analysis-1"})
    assert saved["suggested_messages"] == ORIGINAL_MESSAGES
    assert saved["next_action"] == "Pergunte o que pesa mais na decisão."
    assert len(saved["refinements"]) == 1
    assert set(saved["refinements"][0]) == {"id", "context", "approach", "next_action", "suggested_messages", "created_at"}

    usage = await database.ai_usage.find_one({"analysis_type": "refine"})
    assert usage["status"] == "success"
    assert GOAL not in str(usage)  # usage metadata never holds content


async def test_history_lists_refinements(env):
    database, _, _, app = env
    await _seed(database)
    await _refine(app)

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        items = (await client.get("/api/analyses")).json()

    assert items[0]["suggested_messages"] == ORIGINAL_MESSAGES
    assert items[0]["refinements"][0]["context"] == GOAL


async def test_old_records_without_refinements_list_empty(env):
    database, _, _, app = env
    await _seed(database)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        items = (await client.get("/api/analyses")).json()
    assert items[0]["refinements"] == []


async def test_earlier_contexts_feed_the_next_refinement(env):
    database, prompts, _, app = env
    await _seed(database)
    await _refine(app, context="Ele já é cliente de outro plano.")
    await _refine(app)
    assert "Ele já é cliente de outro plano." in prompts[1]


async def test_limit_of_three_refinements(env):
    database, prompts, _, app = env
    await _seed(database)
    for expected_remaining in (2, 1, 0):
        response = await _refine(app)
        assert response.status_code == 200
        assert response.json()["remaining"] == expected_remaining

    response = await _refine(app)

    assert response.status_code == 429
    assert "3 refinamentos" in response.json()["detail"]
    assert len(prompts) == 3  # the 4th never reaches Groq
    saved = await database.analyses.find_one({"id": "analysis-1"})
    assert len(saved["refinements"]) == 3


async def test_other_users_analysis_is_not_found(env):
    database, prompts, state, app = env
    await _seed(database)
    state["user"] = OTHER

    response = await _refine(app)

    assert response.status_code == 404
    assert not prompts
    saved = await database.analyses.find_one({"id": "analysis-1"})
    assert "refinements" not in saved


async def test_missing_analysis_is_not_found(env):
    _, _, _, app = env
    assert (await _refine(app, analysis_id="nao-existe")).status_code == 404


@pytest.mark.parametrize("context", ["", "   ", "x" * 1001])
async def test_context_is_validated(env, context):
    database, prompts, _, app = env
    await _seed(database)
    response = await _refine(app, context=context)
    assert response.status_code == 422
    assert not prompts


@pytest.mark.parametrize("failure", ["network", "not-json", "missing-fields", "no-messages"])
async def test_ai_failure_does_not_touch_history(env, failure):
    database, _, state, app = env
    await _seed(database, refinements=[])
    if failure == "network":
        state["fail"] = True
    elif failure == "not-json":
        state["answer"] = "desculpe, não consegui"
    elif failure == "missing-fields":
        state["answer"] = json.dumps({"approach": "algo"})
    else:
        state["answer"] = json.dumps({**AI_ANSWER, "suggested_messages": ["", " "]})

    response = await _refine(app)

    assert response.status_code == 502
    assert "Nada foi alterado" in response.json()["detail"]
    saved = await database.analyses.find_one({"id": "analysis-1"})
    assert saved["refinements"] == []
    assert saved["suggested_messages"] == ORIGINAL_MESSAGES
    usage = await database.ai_usage.find_one({"analysis_type": "refine"})
    assert usage["status"] == "fallback"
    assert usage.get("error_kind")


async def test_failed_attempts_do_not_count_towards_the_limit(env):
    database, _, state, app = env
    await _seed(database)
    state["fail"] = True
    assert (await _refine(app)).status_code == 502
    state["fail"] = False
    response = await _refine(app)
    assert response.status_code == 200
    assert response.json()["remaining"] == 2
