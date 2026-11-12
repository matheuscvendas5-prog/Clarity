"""Pre-scaffolded pytest fixtures for the FastAPI backend.

Tests hit the live uvicorn process managed by supervisor (not an in-process ASGI app), so
the app under test is the same one the frontend and Playwright see. Do NOT re-create this
file — add app-specific fixtures below the marker at the bottom.
"""

import os

import httpx
import pytest
import pytest_asyncio

BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:8001")
API_URL = f"{BACKEND_URL}/api"


def api_url(path: str = "") -> str:
    """Absolute URL for an /api route: api_url("/status") -> http://localhost:8001/api/status."""
    return f"{API_URL}{path}"


@pytest.fixture(scope="session")
def backend_url() -> str:
    return BACKEND_URL


@pytest.fixture
def client():
    """Sync httpx client rooted at /api — the default for endpoint tests.

    Example:
        def test_status(client):
            assert client.get("/status").status_code == 200
    """
    with httpx.Client(base_url=API_URL, timeout=30.0) as c:
        yield c


@pytest_asyncio.fixture
async def aclient():
    """Async variant, for tests that also await motor/backend helpers directly."""
    async with httpx.AsyncClient(base_url=API_URL, timeout=30.0) as c:
        yield c


# --- app-specific fixtures below this line ---

import time as _time


# The invite code comes ONLY from the environment (never hardcode it here).
# It must match the PILOT_INVITE_CODE the backend under test was started with.
PILOT_INVITE_CODE = os.environ.get("PILOT_INVITE_CODE", "").strip()


def signup_new_client(prefix: str = "fixture") -> httpx.Client:
    """Signs up a brand-new tscheck user (with valid pilot invite code) and
    returns a Client carrying its session cookie."""
    if not PILOT_INVITE_CODE:
        pytest.skip("PILOT_INVITE_CODE não definida no ambiente — teste que precisa de cadastro foi pulado.")
    email = f"tscheck-{prefix}-{int(_time.time() * 1000)}-{os.urandom(3).hex()}@example.com"
    session_client = httpx.Client(base_url=API_URL, timeout=90.0)
    response = session_client.post(
        "/auth/signup",
        json={
            "name": f"TSCheck {prefix.title()}",
            "email": email,
            "password": "SenhaSeguraFixture123",
            "invite_code": PILOT_INVITE_CODE,
            "accepted_privacy": True,
        },
    )
    assert response.status_code == 201, response.text
    return session_client


@pytest.fixture
def authenticated_client():
    """Sync httpx client, signed up as a brand-new tscheck user and carrying its
    session cookie — for endpoints that require auth."""
    session_client = signup_new_client("fixture")
    yield session_client
    session_client.close()


# Admin panel tests: the backend under test must run with the same ADMIN_EMAIL.
# TEST_ADMIN_PASSWORD is the password of that admin account in the TEST database only.
ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "").split(",")[0].strip().lower()
TEST_ADMIN_PASSWORD = os.environ.get("TEST_ADMIN_PASSWORD", "")


def admin_session_client() -> httpx.Client:
    """Client logged in as the admin (signs the account up on first use, logs in afterwards)."""
    if not (ADMIN_EMAIL and TEST_ADMIN_PASSWORD and PILOT_INVITE_CODE):
        pytest.skip("ADMIN_EMAIL, TEST_ADMIN_PASSWORD e PILOT_INVITE_CODE são necessárias para os testes do painel admin.")
    session_client = httpx.Client(base_url=API_URL, timeout=90.0)
    response = session_client.post(
        "/auth/signup",
        json={"name": "TSCheck Admin", "email": ADMIN_EMAIL, "password": TEST_ADMIN_PASSWORD, "invite_code": PILOT_INVITE_CODE, "accepted_privacy": True},
    )
    if response.status_code == 409:  # already registered on a previous run
        response = session_client.post("/auth/login", json={"email": ADMIN_EMAIL, "password": TEST_ADMIN_PASSWORD})
    assert response.status_code in (200, 201), response.text
    return session_client


@pytest.fixture
def admin_client():
    session_client = admin_session_client()
    yield session_client
    session_client.close()
