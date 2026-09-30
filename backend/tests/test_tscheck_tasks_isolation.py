"""Isolamento de tasks: a task created by user A is invisible to user B, and B's attempt
to change A's task id returns 404 without mutating the document."""

import time

import httpx


def _signup(base_url) -> httpx.Client:
    email = f"tscheck-tasks-iso-{int(time.time() * 1000)}-{id(object())}@example.com"
    session_client = httpx.Client(base_url=base_url, timeout=30.0)
    response = session_client.post(
        "/auth/signup", json={"name": "TSCheck Task Isolation", "email": email, "password": "SenhaSeguraIso123"}
    )
    assert response.status_code == 201, response.text
    return session_client


def test_task_hidden_from_other_user_and_edit_returns_404(client: httpx.Client):
    user_a = _signup(client.base_url)
    user_b = _signup(client.base_url)
    try:
        title = f"tscheck-tasks-iso-title-{int(time.time() * 1000)}"
        create_response = user_a.post("/tasks", json={"title": title, "contact": "cliente iso"})
        assert create_response.status_code == 200, create_response.text
        task_id = create_response.json()["id"]
        assert create_response.json()["completed"] is False

        b_tasks = user_b.get("/tasks")
        assert b_tasks.status_code == 200
        assert all(row["id"] != task_id for row in b_tasks.json())

        # B tries to complete A's task by guessing its id -> must be rejected, not applied.
        forbidden_update = user_b.patch(f"/tasks/{task_id}", json={"completed": True})
        assert forbidden_update.status_code == 404, forbidden_update.text

        a_tasks_after = user_a.get("/tasks")
        assert a_tasks_after.status_code == 200
        own_task = next(row for row in a_tasks_after.json() if row["id"] == task_id)
        assert own_task["completed"] is False
    finally:
        user_a.close()
        user_b.close()
