"""Relatório da Call: rubric + product setup and the tabbed report.

The report is returned to the seller and never stored whole: only the same short history
entry the other analyses save (verdict, blind spot, next step, follow-up message). The
transcript itself is never saved, as the privacy page promises.
"""

from datetime import datetime
from typing import Literal
import uuid

from pydantic import BaseModel, Field

MAX_PILLARS = 5
MAX_CRITERIA = 6
MAX_PRODUCTS = 10
MAX_TRANSCRIPT_CHARS = 40_000

Handling = Literal["bem", "parcial", "mal", "não tratada"]
RiskLevel = Literal["alto", "médio", "baixo"]
InterestLevel = Literal["alto", "médio", "baixo", "incerto"]


class RubricCriterion(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=400)


class RubricPillar(BaseModel):
    key: str = Field(min_length=1, max_length=3)
    name: str = Field(min_length=1, max_length=60)
    criteria: list[RubricCriterion] = Field(min_length=1, max_length=MAX_CRITERIA)


class Rubric(BaseModel):
    name: str = Field(default="DEF", max_length=60)
    pillars: list[RubricPillar] = Field(min_length=1, max_length=MAX_PILLARS)


class Product(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), max_length=64)
    name: str = Field(min_length=1, max_length=120)
    price: str = Field(default="", max_length=200)
    audience: str = Field(default="", max_length=400)
    promise: str = Field(default="", max_length=600)
    guarantee: str = Field(default="", max_length=200)
    proof: str = Field(default="", max_length=600)
    common_objections: str = Field(default="", max_length=800)


class CallSetup(BaseModel):
    rubric: Rubric
    products: list[Product] = Field(default_factory=list, max_length=MAX_PRODUCTS)


class CallSetupResponse(CallSetup):
    is_default_rubric: bool = False


class CallReportRequest(BaseModel):
    transcript: str = Field(min_length=20, max_length=MAX_TRANSCRIPT_CHARS)
    contact: str = Field(default="", max_length=120)
    product_id: str = Field(default="", max_length=64)


class CriterionScore(BaseModel):
    name: str
    score: int | None = None
    evidence: str = ""


class PillarScore(BaseModel):
    key: str
    name: str
    score: float
    criteria: list[CriterionScore]


class Moment(BaseModel):
    text: str
    quote: str = ""
    time: str = ""


class ObjectionItem(BaseModel):
    objection: str
    quote: str = ""
    time: str = ""
    how_handled: str = ""
    handling: Handling = "parcial"
    better: str = ""


class Improvement(BaseModel):
    title: str
    quote: str = ""
    time: str = ""
    what_happened: str = ""
    say_instead: str = ""


class CrmNote(BaseModel):
    context: str = ""
    interpretation: str = ""
    action: str = ""
    next_step: str = ""
    due: str = ""


class CallReport(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    contact: str = ""
    product_name: str = ""
    rubric_name: str = ""
    headline: str
    verdict: str
    overall_score: float
    pillars: list[PillarScore]
    client_wants: str = ""
    blockers: str = ""
    interest_level: InterestLevel = "incerto"
    interest_reason: str = ""
    close_risk: RiskLevel = "médio"
    close_risk_reason: str = ""
    strengths: list[Moment] = []
    blind_spots: list[str] = []
    objections: list[ObjectionItem] = []
    improvements: list[Improvement] = []
    follow_up_message: str = ""
    crm_note: CrmNote = CrmNote()
    manager_note: str = ""
    seller_name: str = ""
    seller_talk_share: int | None = None
    analyzed_by: str = "Groq"
    created_at: datetime = Field(default_factory=datetime.utcnow)
