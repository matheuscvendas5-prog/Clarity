"""Criterion: Painel admin protegido e privado.

- /api/admin/* is refused for visitors (401) and regular users (403) — enforced by the backend.
- The admin sees usage numbers for every user, but never conversation content.
- Diagnosis + next action of a user appear ONLY while that user's
  "share_analyses_with_admin" setting is on (off by default).
- Feedback stores only the rating, type and optional comment.
"""

import json

import httpx
import pytest

from tests.conftest import API_URL, signup_new_client

ADMIN_ROUTES = ["/admin/overview", "/admin/users/any-user-id"]
CONTENT_KEYS = {"diagnosis", "next_action", "blind_spot", "contact", "conversation_text", "suggested_messages"}


def _keys_deep(value) -> set[str]:
    if isinstance(value, dict):
        found = set(value.keys())
        for item in value.values():
            found |= _keys_deep(item)
        return found
    if isinstance(value, list):
        found = set()
        for item in value:
            found |= _keys_deep(item)
        return found
    return set()


@pytest.mark.parametrize("route", ADMIN_ROUTES)
def test_admin_routes_reject_visitor_without_session(route: str):
    with httpx.Client(base_url=API_URL, timeout=30.0) as visitor:
        assert visitor.get(route).status_code == 401


@pytest.mark.parametrize("route", ADMIN_ROUTES)
def test_admin_routes_reject_regular_user(route: str):
    user = signup_new_client("adm-regular")
    try:
        response = user.get(route)
        assert response.status_code == 403, response.text
        assert "users" not in response.json()
    finally:
        user.close()


def test_regular_user_has_user_role_and_sharing_off_by_default():
    user = signup_new_client("adm-role")
    try:
        me = user.get("/auth/me").json()
        assert me["role"] == "user"
        assert me["share_analyses_with_admin"] is False
        assert user.get("/auth/settings").json() == {"share_analyses_with_admin": False}
    finally:
        user.close()


def test_admin_sees_usage_numbers_for_users(admin_client: httpx.Client):
    assert admin_client.get("/auth/me").json()["role"] == "admin"
    user = signup_new_client("adm-numbers")
    try:
        user_id = user.get("/auth/me").json()["id"]
        analysis = user.post("/analysis/whatsapp", data={"conversation_text": "Cliente: vou pensar e te aviso."})
        assert analysis.status_code == 200, analysis.text

        overview = admin_client.get("/admin/overview")
        assert overview.status_code == 200, overview.text
        row = next(item for item in overview.json()["users"] if item["id"] == user_id)
        assert row["analyses_today"] >= 1 and row["analyses_week"] >= 1
        assert row["last_seen_at"] is not None
        assert row["shares_analyses"] is False

        detail = admin_client.get(f"/admin/users/{user_id}")
        assert detail.status_code == 200, detail.text
        body = detail.json()
        assert len(body["daily"]) == 14 and len(body["hours"]) == 24
        assert sum(body["hours"]) >= 1
        assert body["ai_success"] + body["ai_fallback"] >= 1
        assert any(item["name"] == "Análise de WhatsApp" for item in body["functions"])
    finally:
        user.close()


def test_admin_overview_never_contains_analysis_content(admin_client: httpx.Client):
    overview = admin_client.get("/admin/overview")
    assert overview.status_code == 200
    assert not (_keys_deep(overview.json()) & CONTENT_KEYS)


def test_analysis_content_only_visible_with_user_permission(admin_client: httpx.Client):
    user = signup_new_client("adm-share")
    try:
        user_id = user.get("/auth/me").json()["id"]
        secret_contact = "tscheck-contato-secreto"
        secret_text = "Cliente: frase-unica-tscheck preciso de desconto para fechar."
        analysis = user.post("/analysis/whatsapp", data={"conversation_text": secret_text, "contact": secret_contact})
        assert analysis.status_code == 200, analysis.text
        result = analysis.json()

        # 1) Permission OFF (default): no content at all, whatever the AI returned.
        hidden = admin_client.get(f"/admin/users/{user_id}")
        assert hidden.status_code == 200, hidden.text
        assert hidden.json()["shares_analyses"] is False
        assert hidden.json()["analyses"] == []
        assert secret_contact not in hidden.text and "frase-unica-tscheck" not in hidden.text
        if not result["used_fallback"]:
            assert json.dumps(result["diagnosis"]) not in hidden.text
            assert json.dumps(result["next_action"]) not in hidden.text

        # 2) Permission ON: diagnosis + next action only (never contact, blind spot or the conversation).
        assert user.patch("/auth/settings", json={"share_analyses_with_admin": True}).status_code == 200
        shared = admin_client.get(f"/admin/users/{user_id}")
        assert shared.json()["shares_analyses"] is True
        assert secret_contact not in shared.text and "frase-unica-tscheck" not in shared.text
        for item in shared.json()["analyses"]:
            assert set(item.keys()) == {"analysis_type", "diagnosis", "next_action", "created_at"}

        # 3) Permission OFF again: content disappears immediately.
        assert user.patch("/auth/settings", json={"share_analyses_with_admin": False}).status_code == 200
        assert admin_client.get(f"/admin/users/{user_id}").json()["analyses"] == []

        if result["used_fallback"]:
            pytest.skip("IA indisponível: análise não foi salva no histórico, então a etapa 'conteúdo aparece com permissão' não pôde ser conferida.")
        assert [item["diagnosis"] for item in shared.json()["analyses"]] == [result["diagnosis"]]
        assert shared.json()["analyses"][0]["next_action"] == result["next_action"]
    finally:
        user.close()


def test_feedback_saves_only_rating_and_type(admin_client: httpx.Client):
    user = signup_new_client("adm-feedback")
    try:
        user_id = user.get("/auth/me").json()["id"]
        payload = {"analysis_id": "tscheck-analysis-0001", "analysis_type": "whatsapp", "rating": "down", "comment": "Ficou genérico"}
        assert user.post("/feedback", json=payload).status_code == 200
        # voting again updates the same rating instead of creating a second one
        assert user.post("/feedback", json={**payload, "rating": "up"}).status_code == 200
        # unknown fields (e.g. conversation text) and invalid ratings are not accepted/stored
        assert user.post("/feedback", json={**payload, "rating": "maybe"}).status_code == 422

        detail = admin_client.get(f"/admin/users/{user_id}").json()
        assert detail["user"]["feedback_up"] == 1 and detail["user"]["feedback_down"] == 0
        assert len(detail["feedback"]) == 1
        assert set(detail["feedback"][0].keys()) == {"analysis_type", "rating", "comment", "used_fallback", "created_at"}
        assert detail["feedback"][0]["comment"] == "Ficou genérico"
    finally:
        user.close()


def test_feedback_requires_login():
    with httpx.Client(base_url=API_URL, timeout=30.0) as visitor:
        response = visitor.post("/feedback", json={"analysis_id": "tscheck-analysis-0002", "analysis_type": "whatsapp", "rating": "up"})
        assert response.status_code == 401
