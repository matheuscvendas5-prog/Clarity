"""Admin panel API. Every route depends on `require_admin` (checked in the backend).

Privacy rules enforced here:
- Usage numbers come from `ai_usage` metadata, which never holds conversation content.
- Analysis content (diagnosis + next action only) is returned ONLY for users who turned on
  `share_analyses_with_admin`. Contact names and blind spots are never returned.
"""

import os
from collections import Counter
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Response

from lib.auth import generate_temp_password, require_admin, set_temporary_password
from lib.config import role_for_email
from lib.db import db
from models.admin import (
    AdminFeedbackItem,
    AdminOverview,
    AdminSharedAnalysis,
    AdminUserDetail,
    AdminUserRow,
    DayCount,
    FunctionStat,
    NamedCount,
    TemporaryPassword,
    WeekCount,
)

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])

PERIOD_DAYS = 90  # ai_usage documents expire after 90 days
FUNCTION_LABELS = {
    "whatsapp": "Análise de WhatsApp",
    "audio": "Áudio do WhatsApp",
    "call": "Análise de ligação",
    "review": "Revisar antes de enviar",
    "reactivate": "Reativar lead que sumiu",
    "breeze": "Importar da Breeze",
    "refine": "Adicionar contexto",
}
WEEKS_SHOWN = 8


def _function_stats(usage: list[dict], feedback: list[dict]) -> list[FunctionStat]:
    """Usage, fallback and 👍/👎 per function — every function is listed, most used first."""
    stats = {key: FunctionStat(key=key, name=name) for key, name in FUNCTION_LABELS.items()}
    for item in usage:
        stat = stats.get(item.get("analysis_type", ""))
        if stat:
            stat.count += 1
            stat.fallback += 1 if item.get("status") == "fallback" else 0
    for item in feedback:
        stat = stats.get(item.get("analysis_type", ""))
        if stat:
            if item.get("rating") == "up":
                stat.feedback_up += 1
            elif item.get("rating") == "down":
                stat.feedback_down += 1
    for stat in stats.values():
        rated = stat.feedback_up + stat.feedback_down
        stat.approval_rate = round(stat.feedback_up * 100 / rated) if rated else None
    return sorted(stats.values(), key=lambda stat: stat.count, reverse=True)


def _weekly(usage: list[dict]) -> list[WeekCount]:
    """Analyses per week (Monday to Sunday, app timezone) for the last WEEKS_SHOWN weeks."""
    today = datetime.now(_zone()).date()
    this_monday = today - timedelta(days=today.weekday())
    per_week = Counter()
    for item in usage:
        day = _local(item["created_at"]).date()
        per_week[day - timedelta(days=day.weekday())] += 1
    mondays = [this_monday - timedelta(weeks=offset) for offset in range(WEEKS_SHOWN - 1, -1, -1)]
    return [WeekCount(week_start=monday.isoformat(), count=per_week.get(monday, 0)) for monday in mondays]


def _zone() -> ZoneInfo:
    try:
        return ZoneInfo(os.environ.get("APP_TZ", "UTC"))
    except Exception:
        return ZoneInfo("UTC")


def _local(moment: datetime) -> datetime:
    """Stored timestamps are naive UTC; convert to the app timezone for day/hour buckets."""
    return moment.replace(tzinfo=timezone.utc).astimezone(_zone())


def _user_row(user: dict, usage: list[dict], feedback: list[dict]) -> AdminUserRow:
    today = datetime.now(_zone()).date()
    week_start = today - timedelta(days=6)
    days = [_local(item["created_at"]).date() for item in usage]
    return AdminUserRow(
        id=user["id"],
        name=user.get("name", ""),
        email=user["email"],
        role=role_for_email(user["email"]),
        must_change_password=bool(user.get("must_change_password", False)),
        created_at=user["created_at"],
        last_seen_at=user.get("last_seen_at"),
        analyses_today=sum(1 for day in days if day == today),
        analyses_week=sum(1 for day in days if day >= week_start),
        analyses_total=len(usage),
        fallback_count=sum(1 for item in usage if item.get("status") == "fallback"),
        feedback_up=sum(1 for item in feedback if item.get("rating") == "up"),
        feedback_down=sum(1 for item in feedback if item.get("rating") == "down"),
        shares_analyses=bool(user.get("share_analyses_with_admin", False)),
    )


@router.get("/overview", response_model=AdminOverview)
async def overview():
    since = datetime.utcnow() - timedelta(days=PERIOD_DAYS)
    users = await db.users.find().sort("created_at", 1).to_list(None)
    usage = await db.ai_usage.find({"created_at": {"$gte": since}}).to_list(None)
    feedback = await db.feedback.find({"created_at": {"$gte": since}}).to_list(None)

    usage_by_user: dict[str, list[dict]] = {}
    for item in usage:
        usage_by_user.setdefault(item["user_id"], []).append(item)
    feedback_by_user: dict[str, list[dict]] = {}
    for item in feedback:
        feedback_by_user.setdefault(item["user_id"], []).append(item)

    rows = [_user_row(user, usage_by_user.get(user["id"], []), feedback_by_user.get(user["id"], [])) for user in users]
    week_start = datetime.now(_zone()).date() - timedelta(days=6)
    return AdminOverview(
        period_days=PERIOD_DAYS,
        timezone=str(_zone()),
        total_users=len(rows),
        analyses_today=sum(row.analyses_today for row in rows),
        analyses_week=sum(row.analyses_week for row in rows),
        fallback_week=sum(
            1 for item in usage if item.get("status") == "fallback" and _local(item["created_at"]).date() >= week_start
        ),
        feedback_up=sum(row.feedback_up for row in rows),
        feedback_down=sum(row.feedback_down for row in rows),
        functions=_function_stats(usage, feedback),
        weekly=_weekly(usage),
        users=sorted(rows, key=lambda row: row.analyses_week, reverse=True),
    )


@router.get("/users/{user_id}", response_model=AdminUserDetail)
async def user_detail(user_id: str):
    user = await db.users.find_one({"id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")

    since = datetime.utcnow() - timedelta(days=PERIOD_DAYS)
    usage = await db.ai_usage.find({"user_id": user_id, "created_at": {"$gte": since}}).to_list(None)
    feedback = await db.feedback.find({"user_id": user_id}).sort("created_at", -1).to_list(200)

    today = datetime.now(_zone()).date()
    per_day = Counter(_local(item["created_at"]).date() for item in usage)
    daily = [
        DayCount(date=(today - timedelta(days=offset)).isoformat(), count=per_day.get(today - timedelta(days=offset), 0))
        for offset in range(13, -1, -1)
    ]

    hours = [0] * 24
    for item in usage:
        hours[_local(item["created_at"]).hour] += 1

    errors = Counter(item.get("error_kind") or "não classificado" for item in usage if item.get("status") == "fallback")

    shares = bool(user.get("share_analyses_with_admin", False))
    analyses: list[AdminSharedAnalysis] = []
    if shares:  # the ONLY place analysis content leaves the user's own account
        documents = await db.analyses.find({"user_id": user_id}).sort("created_at", -1).to_list(50)
        analyses = [
            AdminSharedAnalysis(
                analysis_type=document["analysis_type"],
                diagnosis=document["diagnosis"],
                next_action=document["next_action"],
                created_at=document["created_at"],
            )
            for document in documents
        ]

    return AdminUserDetail(
        user=_user_row(user, usage, feedback),
        daily=daily,
        functions=_function_stats(usage, feedback),
        weekly=_weekly(usage),
        hours=hours,
        ai_success=sum(1 for item in usage if item.get("status") == "success"),
        ai_fallback=sum(1 for item in usage if item.get("status") == "fallback"),
        ai_errors=[NamedCount(name=name, count=count) for name, count in errors.most_common()],
        feedback=[
            AdminFeedbackItem(
                analysis_type=item["analysis_type"],
                rating=item["rating"],
                comment=item.get("comment", ""),
                used_fallback=bool(item.get("used_fallback", False)),
                created_at=item["created_at"],
            )
            for item in feedback
        ],
        shares_analyses=shares,
        analyses=analyses,
    )


@router.post("/users/{user_id}/temp-password", response_model=TemporaryPassword)
async def create_temp_password(user_id: str, response: Response):
    """Generates a random 10-character password, stores only its bcrypt hash, ends the user's
    sessions and forces a new password at next login. The plain value is shown only in this response."""
    user = await db.users.find_one({"id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    password = generate_temp_password()
    await set_temporary_password(user_id, password)
    response.headers["Cache-Control"] = "no-store"
    return TemporaryPassword(user_id=user_id, temporary_password=password)
