from datetime import datetime, timedelta

from fastapi import APIRouter, Depends

from lib.auth import get_current_user
from lib.dates import today_iso
from lib.db import db
from models.sales import DashboardResponse, DashboardSummary, DailyPerformance, Task, WeeklyInsights
from models.auth import UserPublic

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardResponse)
async def get_dashboard(current_user: UserPublic = Depends(get_current_user)):
    today = today_iso()
    today_logs = await db.sales_logs.find({"user_id": current_user.id, "date": today}).to_list(1000)
    week_start = (datetime.strptime(today, "%Y-%m-%d") - timedelta(days=6)).strftime("%Y-%m-%d")
    week_logs = await db.sales_logs.find({"user_id": current_user.id, "date": {"$gte": week_start, "$lte": today}}).to_list(1000)

    calls = sum(1 for item in today_logs if item.get("kind") == "call")
    sales = sum(1 for item in today_logs if item.get("kind") == "sale")
    revenue = sum(float(item.get("amount", 0)) for item in today_logs if item.get("kind") == "sale")
    week_calls = sum(1 for item in week_logs if item.get("kind") == "call")
    week_sales = sum(1 for item in week_logs if item.get("kind") == "sale")
    week_revenue = sum(float(item.get("amount", 0)) for item in week_logs if item.get("kind") == "sale")

    performance = []
    for offset in range(6, -1, -1):
        date = (datetime.strptime(today, "%Y-%m-%d") - timedelta(days=offset)).strftime("%Y-%m-%d")
        day_logs = [item for item in week_logs if item.get("date") == date]
        performance.append(
            DailyPerformance(
                label=(datetime.strptime(date, "%Y-%m-%d").strftime("%a")),
                calls=sum(1 for item in day_logs if item.get("kind") == "call"),
                sales=sum(1 for item in day_logs if item.get("kind") == "sale"),
                revenue=sum(float(item.get("amount", 0)) for item in day_logs if item.get("kind") == "sale"),
            )
        )

    task_docs = await db.tasks.find({"user_id": current_user.id, "completed": False}).sort([("date", 1), ("time", 1)]).to_list(4)
    tasks = [Task(**doc) for doc in task_docs]
    week_analyses = await db.analyses.find(
        {"user_id": current_user.id, "created_at": {"$gte": datetime.utcnow() - timedelta(days=7)}}
    ).sort("created_at", -1).to_list(20)
    blind_spots: list[str] = []
    for analysis in week_analyses:
        blind_spot = analysis.get("blind_spot", "").strip()
        if blind_spot and blind_spot not in blind_spots:
            blind_spots.append(blind_spot)
        if len(blind_spots) == 3:
            break
    return DashboardResponse(
        summary=DashboardSummary(
            today=today,
            calls=calls,
            sales=sales,
            revenue=revenue,
            conversion_rate=round((sales / calls) * 100, 1) if calls else 0,
            week_calls=week_calls,
            week_sales=week_sales,
            week_revenue=week_revenue,
        ),
        performance=performance,
        upcoming_tasks=tasks,
        insights=WeeklyInsights(
            analysis_count=len(week_analyses),
            sufficient_data=len(week_analyses) >= 3,
            blind_spots=blind_spots if len(week_analyses) >= 3 else [],
            next_priority=week_analyses[0].get("next_action") if len(week_analyses) >= 3 else None,
        ),
    )