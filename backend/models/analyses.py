from datetime import datetime
from typing import Literal
import uuid

from pydantic import BaseModel, Field


AnalysisType = Literal["whatsapp", "call", "review", "reactivate", "audio"]
InterestLevel = Literal["alto", "médio", "baixo", "incerto"]
RiskLevel = Literal["alto", "médio", "baixo"]


class AnalysisHistory(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    analysis_type: AnalysisType
    contact: str = ""
    diagnosis: str
    blind_spot: str = ""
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


class ReviewAnalysis(BaseModel):
    """"Revisar antes de enviar": feedback on a reply the seller is about to send."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    verdict: str
    risks: list[str]
    missing: list[str]
    improved_message: str
    recommendation: str
    analyzed_by: str
    used_fallback: bool = False
    ai_calls: int = 1


class FollowUpOption(BaseModel):
    tone: str
    message: str


class ReactivateAnalysis(BaseModel):
    """"Reativar lead que sumiu": three human follow-ups in different tones."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    contact: str = ""
    diagnosis: str
    options: list[FollowUpOption]
    next_action: str
    analyzed_by: str
    used_fallback: bool = False
    ai_calls: int = 1


class AudioAnalysis(BaseModel):
    """"Áudio do WhatsApp": the transcript is used for the analysis and then discarded."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    contact: str = ""
    summary: str
    interest_level: InterestLevel
    interest_reason: str
    next_action: str
    analyzed_by: str
    used_fallback: bool = False
    ai_calls: int = 2
