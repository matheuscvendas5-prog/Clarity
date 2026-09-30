"""Isolamento de sales_logs: a log created by user A shows up in A's own listing/dashboard
and never in user B's listing, using two freshly signed-up tscheck accounts."""

import time

import httpx


def _signup(base_url) -> httpx.Client:
    email = f"tscheck-logs-iso-{int(time.time() * 1000)}-{id(object())}@example.com"
    session_client = httpx.Client(base_url=base_url, timeout=30.0)
    response = session_client.post(
        "/auth/signup", json={"name": "TSCheck Isolation", "email": email, "password": "SenhaSeguraIso123"}
    )
    assert response.status_code == 201, response.text
    return session_client


def test_sales_log_visible_only_to_creator(client: httpx.Client):
    user_a = _signup(client.base_url)
    user_b = _signup(client.base_url)
    try:
        marker = f"tscheck-logs-iso-contact-{int(time.time() * 1000)}"
        create_response = user_a.post(
            "/logs", json={"kind": "call", "contact": marker, "amount": 0, "notes": "isolamento"}
        )
        assert create_response.status_code == 200, create_response.text
        created_id = create_response.json()["id"]

        a_logs = user_a.get("/logs")
        assert a_logs.status_code == 200
        assert any(row["id"] == created_id for row in a_logs.json())

        b_logs = user_b.get("/logs")
        assert b_logs.status_code == 200
        assert all(row["id"] != created_id for row in b_logs.json())
        assert all(row.get("contact") != marker for row in b_logs.json())

        a_dashboard = user_a.get("/dashboard")
        b_dashboard = user_b.get("/dashboard")
        assert a_dashboard.status_code == 200 and b_dashboard.status_code == 200
        assert a_dashboard.json()["summary"]["calls"] >= 1
    finally:
        user_a.close()
        user_b.close()
