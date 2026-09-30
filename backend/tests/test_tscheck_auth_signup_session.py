"""Cadastro e sessão segura: signup issues an httpOnly session cookie and /auth/session
reflects the authenticated user with no token needed on the client side."""

import time

import httpx


def test_signup_creates_httponly_session_cookie(client: httpx.Client):
    email = f"tscheck-signup-{int(time.time() * 1000)}@example.com"
    payload = {"name": "TSCheck Signup", "email": email, "password": "SenhaSeguraX123"}

    response = client.post("/auth/signup", json=payload)
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["user"]["email"] == email

    cookie_header = response.headers.get("set-cookie", "")
    assert "vendasflow_session=" in cookie_header
    assert "httponly" in cookie_header.lower()

    # The cookie the client just received is enough to resolve the session; no token in body.
    session_response = client.get("/auth/session")
    assert session_response.status_code == 200
    session_body = session_response.json()
    assert session_body["authenticated"] is True
    assert session_body["user"]["email"] == email


def test_signup_rejects_short_password(client: httpx.Client):
    email = f"tscheck-signup-weak-{int(time.time() * 1000)}@example.com"
    response = client.post("/auth/signup", json={"name": "Weak", "email": email, "password": "short"})
    assert response.status_code == 422, response.text
