"""Criterion: Cadastro privado e isolamento.

Signup requires a valid PILOT_INVITE_CODE; session lives in an httpOnly cookie;
data routes (dashboard/tasks/logs) filter strictly by user_id so two users never
see each other's data.
"""

import httpx
import pytest

from tests.conftest import API_URL, PILOT_INVITE_CODE, signup_new_client


def test_signup_rejects_invalid_invite_code(client: httpx.Client):
    if not PILOT_INVITE_CODE:
        pytest.skip("PILOT_INVITE_CODE não definida no ambiente — teste que precisa de cadastro foi pulado.")
    email = f"tscheck-badinvite-{__import__('time').time_ns()}@example.com"
    response = client.post(
        "/auth/signup",
        json={
            "name": "TSCheck Bad Invite",
            "email": email,
            "password": "SenhaSeguraBad123",
            "invite_code": "WRONG-CODE-0000",
            "accepted_privacy": True,
        },
    )
    assert response.status_code == 403, response.text

    ok = client.post(
        "/auth/signup",
        json={
            "name": "TSCheck Good Invite",
            "email": email,
            "password": "SenhaSeguraBad123",
            "invite_code": PILOT_INVITE_CODE,
            "accepted_privacy": True,
        },
    )
    assert ok.status_code == 201, ok.text
    set_cookie = ok.headers.get("set-cookie", "")
    assert "clarity_session" in set_cookie
    assert "httponly" in set_cookie.lower()


def test_two_users_data_is_fully_isolated():
    user_a = signup_new_client("isoa")
    user_b = signup_new_client("isob")
    try:
        log_resp = user_a.post("/logs", json={"kind": "sale", "contact": "tscheck-contact-a", "amount": 42})
        assert log_resp.status_code == 200, log_resp.text
        log_id = log_resp.json()["id"]

        task_resp = user_a.post("/tasks", json={"title": "tscheck-task-a", "contact": "a", "priority": "alta"})
        assert task_resp.status_code == 200, task_resp.text
        task_id = task_resp.json()["id"]

        a_logs = user_a.get("/logs")
        assert log_id in [item["id"] for item in a_logs.json()]
        b_logs = user_b.get("/logs")
        assert log_id not in [item["id"] for item in b_logs.json()]

        a_tasks = user_a.get("/tasks")
        assert task_id in [item["id"] for item in a_tasks.json()]
        b_tasks = user_b.get("/tasks")
        assert task_id not in [item["id"] for item in b_tasks.json()]

        # B cannot mutate A's task
        patch_resp = user_b.patch(f"/tasks/{task_id}", json={"completed": True})
        assert patch_resp.status_code == 404, patch_resp.text

        a_dashboard = user_a.get("/dashboard")
        assert a_dashboard.status_code == 200
        assert a_dashboard.json()["summary"]["sales"] >= 1
        b_dashboard = user_b.get("/dashboard")
        assert b_dashboard.json()["summary"]["sales"] == 0
    finally:
        user_a.close()
        user_b.close()


def test_data_routes_require_auth():
    anon = httpx.Client(base_url=API_URL, timeout=30.0)
    try:
        assert anon.get("/dashboard").status_code == 401
        assert anon.get("/tasks").status_code == 401
        assert anon.get("/logs").status_code == 401
        assert anon.get("/analyses").status_code == 401
    finally:
        anon.close()
