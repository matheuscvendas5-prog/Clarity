from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from models.analyses import AnalysisType

Rating = Literal["up", "down"]


class FeedbackRequest(BaseModel):
    """What the user sends after an analysis. No conversation content — only the rating and type."""

    analysis_id: str = Field(min_length=8, max_length=64)
    analysis_type: AnalysisType
    rating: Rating
    comment: str = Field(default="", max_length=500)
    used_fallback: bool = False


class FeedbackSaved(BaseModel):
    analysis_id: str
    rating: Rating


class AdminUserRow(BaseModel):
    id: str
    name: str
    email: str
    role: Literal["user", "admin"]
    created_at: datetime
    last_seen_at: datetime | None = None
    analyses_today: int = 0
    analyses_week: int = 0
    analyses_total: int = 0
    fallback_count: int = 0
    feedback_up: int = 0
    feedback_down: int = 0
    shares_analyses: bool = False


class AdminOverview(BaseModel):
    period_days: int
    timezone: str
    total_users: int
    analyses_today: int
    analyses_week: int
    fallback_week: int
    feedback_up: int
    feedback_down: int
    users: list[AdminUserRow]


class DayCount(BaseModel):
    date: str
    count: int


class NamedCount(BaseModel):
    name: str
    count: int


class AdminFeedbackItem(BaseModel):
    analysis_type: AnalysisType
    rating: Rating
    comment: str = ""
    used_fallback: bool = False
    created_at: datetime


class AdminSharedAnalysis(BaseModel):
    """Only shown when the user opted in. Deliberately excludes contact and blind spot."""

    analysis_type: AnalysisType
    diagnosis: str
    next_action: str
    created_at: datetime


class AdminUserDetail(BaseModel):
    user: AdminUserRow
    daily: list[DayCount]  # last 14 days
    functions: list[NamedCount]  # most used first
    hours: list[int]  # 24 buckets, local time
    ai_success: int
    ai_fallback: int
    ai_errors: list[NamedCount]  # by error category
    feedback: list[AdminFeedbackItem]
    shares_analyses: bool
    analyses: list[AdminSharedAnalysis]  # empty unless shares_analyses is true
