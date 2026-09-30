import uuid


def test_task_create_complete_and_reopen(authenticated_client):
    client = authenticated_client
    title = f"tscheck-task-{uuid.uuid4().hex[:8]}"
    created = client.post("/tasks", json={"title": title, "contact": "Cliente fixture", "date": "2030-01-02", "time": "14:30", "priority": "alta"})
    assert created.status_code == 200, created.text
    task = created.json()
    assert task["title"] == title and task["completed"] is False
    completed = client.patch(f"/tasks/{task['id']}", json={"completed": True})
    assert completed.status_code == 200, completed.text
    assert completed.json()["completed"] is True
    reopened = client.patch(f"/tasks/{task['id']}", json={"completed": False})
    assert reopened.status_code == 200, reopened.text
    assert reopened.json()["completed"] is False
