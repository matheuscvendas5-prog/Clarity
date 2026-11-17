from datetime import datetime
from typing import Literal
import uuid

from pydantic import BaseModel, Field


class SalesLogCreate(BaseModel):
    kind: Literal["call", "sale"]
    contact: str = ""
    amount: float = 0
    notes: str = ""


class SalesLog(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    kind: Literal["call", "sale"]
    contact: str = ""
    amount: float = 0
    notes: str = ""
    logged_at: datetime = Field(default_factory=datetime.utcnow)
    date: str


class TaskCreate(BaseModel):
    title: str
    contact: str = ""
    date: str | None = None
    time: str = "09:00"
    priority: Literal["alta", "media", "baixa"] = "media"
    notes: str = ""


class TaskUpdate(BaseModel):
    completed: bool


class Task(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    title: str
    contact: str = ""
    date: str
    time: str = "09:00"
    priority: Literal["alta", "media", "baixa"] = "media"
    notes: str = ""
    completed: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)


class DashboardSummary(BaseModel):
    today: str
    calls: int
    sales: int
    revenue: float
    conversion_rate: float
    daily_goal: int = 12
    weekly_goal: int = 60
    week_calls: int
    week_sales: int
    week_revenue: float


class DailyPerformance(BaseModel):
    label: str
    calls: int
    sales: int
    revenue: float


class WeeklyInsights(BaseModel):
    analysis_count: int
    sufficient_data: bool
    blind_spots: list[str]
    next_priority: str | None = None


class DashboardResponse(BaseModel):
    summary: DashboardSummary
    performance: list[DailyPerformance]
    upcoming_tasks: list[Task]
    insights: WeeklyInsights



class BreezeMetric(BaseModel):
    """A number found in the Breeze report that the quick log has no field for. Shown, never saved."""

    label: str
    value: str


class BreezeExtraction(BaseModel):
    """Numbers read from a Breeze (HubSpot) daily report, in the quick-log fields.

    `None` means "not in the report" — never a guess. Nothing here is saved: the user reviews the
    numbers and saves them through the existing POST /logs.
    """

    conversations: int | None = None  # quick log kind "call" (Conversa)
    sales: int | None = None  # quick log kind "sale" (Venda)
    revenue: float | None = None  # quick log "amount" (Valor), total of the day's sales
    report_date: str | None = None  # YYYY-MM-DD when the report states it
    other_metrics: list[BreezeMetric] = Field(default_factory=list)
