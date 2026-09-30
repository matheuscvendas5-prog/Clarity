import uuid


def test_dashboard_and_sales_logs(authenticated_client):
    client = authenticated_client
    suffix = uuid.uuid4().hex[:8]
    before = client.get("/dashboard"); assert before.status_code == 200, before.text
    call = client.post("/logs", json={"kind": "call", "contact": f"tscheck-dashboard-{suffix}", "amount": 0, "notes": "fixture"})
    assert call.status_code == 200, call.text
    sale = client.post("/logs", json={"kind": "sale", "contact": f"tscheck-dashboard-{suffix}", "amount": 321.45, "notes": "fixture"})
    assert sale.status_code == 200, sale.text
    after = client.get("/dashboard"); assert after.status_code == 200, after.text
    data = after.json()
    assert data["summary"]["calls"] >= before.json()["summary"]["calls"] + 1
    assert data["summary"]["sales"] >= before.json()["summary"]["sales"] + 1
    assert data["summary"]["revenue"] >= before.json()["summary"]["revenue"] + 321.45
    assert any(item["id"] == call.json()["id"] for item in client.get("/logs").json())
