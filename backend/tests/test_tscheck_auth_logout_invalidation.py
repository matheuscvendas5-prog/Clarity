"""Logout: invalidates the server-side session so protected routes respond 401
right after, using a fresh signup so the flow never touches seeded rows."""

import time

import httpx


def test_logout_invalidates_session_and_protected_routes_401(client: httpx.Client):
    email = f"tscheck-logout-{int(time.time() * 1000)}@example.com"
    password = "SenhaSeguraLogout123"

    with httpx.Client(base_url=client.base_url, timeout=30.0) as session_client:
        signup = session_client.post("/auth/signup", json={"name": "TSCheck Logout", "email": email, "password": password})
        assert signup.status_code == 201, signup.text

        pre_logout = session_client.get("/dashboard")
        assert pre_logout.status_code == 200, pre_logout.text

        logout_response = session_client.post("/auth/logout")
        assert logout_response.status_code == 204, logout_response.text

        session_after = session_client.get("/auth/session")
        assert session_after.status_code == 200
        assert session_after.json()["authenticated"] is False

        post_logout_dashboard = session_client.get("/dashboard")
        assert post_logout_dashboard.status_code == 401, post_logout_dashboard.text

        post_logout_tasks = session_client.get("/tasks")
        assert post_logout_tasks.status_code == 401, post_logout_tasks.text
