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


class DashboardResponse(BaseModel):
    summary: DashboardSummary
    performance: list[DailyPerformance]
    upcoming_tasks: list[Task]


class CallAnalysis(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    summary: str
    missing_points: list[str]
    next_step: str
    objections: list[str]
    interest_level: Literal["alto", "médio", "baixo"]
    transcript: str = ""
    analyzed_by: str = "Gemini 3.1 Pro Preview"


class WhatsAppAnalysis(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    key_excerpt: str
    tactic: str
    suggested_messages: list[str]
    next_step: str
    analyzed_by: str = "Gemini 3.1 Pro Preview"