from datetime import datetime
from typing import Literal
import uuid

from pydantic import BaseModel, Field


AnalysisType = Literal["whatsapp", "call"]
InterestLevel = Literal["alto", "médio", "baixo", "incerto"]
RiskLevel = Literal["alto", "médio", "baixo"]


class AnalysisHistory(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    analysis_type: AnalysisType
    contact: str = ""
    diagnosis: str
    blind_spot: str
    next_action: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


class WhatsAppAnalysis(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    contact: str = ""
    diagnosis: str
    interest_level: InterestLevel
    interest_reason: str
    blocker: str
    blind_spot: str
    next_action: str
    suggested_messages: list[str]
    analyzed_by: str
    used_fallback: bool = False
    ai_calls: int = 1


class CallAnalysis(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    contact: str = ""
    diagnosis: str
    summary: str
    interest_level: InterestLevel
    interest_reason: str
    needs: list[str]
    objections: list[str]
    missing_questions: list[str]
    strengths: list[str]
    blind_spots: list[str]
    loss_risk: RiskLevel
    next_action: str
    suggested_script: str
    analyzed_by: str
    used_fallback: bool = False
    ai_calls: int = 1