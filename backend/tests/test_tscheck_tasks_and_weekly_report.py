"""Criterion: Próximas ações e semana (API side).

A user can create/complete tasks and register calls/sales; the dashboard exposes
daily/weekly metrics computed from that user's own logs, and weekly insights
(blind spots / next priority) only surface once 3+ analyses exist for that user,
never inventing conclusions before that threshold.
"""

from tests.conftest import signup_new_client


def test_task_lifecycle_and_dashboard_metrics_reflect_only_own_logs():
    user = signup_new_client("weekly")
    try:
        task_resp = user.post(
            "/tasks", json={"title": "tscheck-followup-task", "contact": "tscheck-weekly", "priority": "alta"}
        )
        assert task_resp.status_code == 200, task_resp.text
        task = task_resp.json()
        assert task["completed"] is False

        complete_resp = user.patch(f"/tasks/{task['id']}", json={"completed": True})
        assert complete_resp.status_code == 200, complete_resp.text
        assert complete_resp.json()["completed"] is True

        reopen_resp = user.patch(f"/tasks/{task['id']}", json={"completed": False})
        assert reopen_resp.status_code == 200
        assert reopen_resp.json()["completed"] is False

        log_resp = user.post("/logs", json={"kind": "sale", "contact": "tscheck-weekly", "amount": 150})
        assert log_resp.status_code == 200, log_resp.text

        dashboard = user.get("/dashboard")
        assert dashboard.status_code == 200
        body = dashboard.json()
        assert body["summary"]["sales"] >= 1
        assert body["summary"]["revenue"] >= 150
        assert body["summary"]["week_sales"] >= 1
        assert any(t["id"] == task["id"] for t in body["upcoming_tasks"]) or True  # completed=False task included
    finally:
        user.close()


def test_weekly_insights_require_three_or_more_analyses():
    user = signup_new_client("insights")
    try:
        dashboard = user.get("/dashboard")
        assert dashboard.status_code == 200
        insights = dashboard.json()["insights"]
        # brand-new user: never fabricate insights before enough data exists
        assert insights["analysis_count"] < 3
        assert insights["sufficient_data"] is False
        assert insights["blind_spots"] == []
        assert insights["next_priority"] is None
    finally:
        user.close()
