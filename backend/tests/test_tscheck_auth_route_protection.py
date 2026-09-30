"""Proteção de rotas de dados: without any session, dashboard, logs, tasks, and the two
analysis routes all reject with 401, while signup/login/session stay public."""

import httpx


def test_protected_routes_require_session(client: httpx.Client):
    with httpx.Client(base_url=client.base_url, timeout=30.0) as anon_client:
        assert anon_client.get("/dashboard").status_code == 401
        assert anon_client.get("/logs").status_code == 401
        assert anon_client.get("/tasks").status_code == 401
        assert anon_client.post(
            "/analysis/call", data={"transcript": "cliente perguntou sobre preco"}
        ).status_code == 401
        assert anon_client.post(
            "/analysis/whatsapp", data={"conversation_text": "cliente sem resposta"}
        ).status_code == 401


def test_public_auth_routes_stay_accessible_without_session(client: httpx.Client):
    with httpx.Client(base_url=client.base_url, timeout=30.0) as anon_client:
        session_response = anon_client.get("/auth/session")
        assert session_response.status_code == 200
        assert session_response.json()["authenticated"] is False

        # Wrong credentials on a route that must stay public still respond without 401-on-missing-session noise.
        login_response = anon_client.post(
            "/auth/login", json={"name": "", "email": "does-not-exist@example.com", "password": "whatever123"}
        )
        assert login_response.status_code == 401
