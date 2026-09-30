"""Login e persistência da sessão: an existing user can log in with email/password and
the resulting cookie keeps resolving the session on subsequent requests (simulating a
page reload), while wrong credentials are rejected."""

import time

import httpx


def test_login_then_session_persists_across_requests(client: httpx.Client):
    email = f"tscheck-login-{int(time.time() * 1000)}@example.com"
    password = "SenhaSeguraLogin123"
    signup = client.post("/auth/signup", json={"name": "TSCheck Login", "email": email, "password": password})
    assert signup.status_code == 201, signup.text

    # Fresh client without the signup cookie simulates a brand-new browser tab logging in.
    with httpx.Client(base_url=client.base_url, timeout=30.0) as fresh_client:
        login_response = fresh_client.post("/auth/login", json={"name": "", "email": email, "password": password})
        assert login_response.status_code == 200, login_response.text
        assert login_response.json()["user"]["email"] == email

        # Simulate a page reload: call /auth/session again on the same cookie jar.
        first_check = fresh_client.get("/auth/session")
        second_check = fresh_client.get("/auth/session")
        assert first_check.json()["authenticated"] is True
        assert second_check.json()["authenticated"] is True
        assert second_check.json()["user"]["email"] == email


def test_login_rejects_wrong_password(client: httpx.Client):
    email = f"tscheck-login-bad-{int(time.time() * 1000)}@example.com"
    password = "SenhaSeguraLogin123"
    signup = client.post("/auth/signup", json={"name": "TSCheck Bad Login", "email": email, "password": password})
    assert signup.status_code == 201, signup.text

    with httpx.Client(base_url=client.base_url, timeout=30.0) as fresh_client:
        response = fresh_client.post("/auth/login", json={"name": "", "email": email, "password": "WrongPassword999"})
        assert response.status_code == 401, response.text
