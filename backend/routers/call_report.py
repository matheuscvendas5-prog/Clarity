"""Relatório da Call (etapa 2 do piloto): rubric and product setup, and a tabbed report
generated from a pasted transcript.

GET/PUT /api/call-report/setup   rubric + products of the signed-in user
POST    /api/call-report         analyse a transcript with that rubric and one product
"""

import logging
import time
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException

from lib.auth import get_current_user
from lib.call_report_logic import (
    DEFAULT_RUBRIC,
    HANDLING_VALUES,
    INTEREST_VALUES,
    RISK_VALUES,
    build_prompt,
    score_report,
    seller_talk_share,
)
from lib.db import db
from lib.rate_limit import begin_ai_usage, finish_ai_usage
from models.analyses import AnalysisHistory
from models.auth import UserPublic
from models.call_report import (
    CallReport,
    CallReportRequest,
    CallSetup,
    CallSetupResponse,
    CrmNote,
    Improvement,
    Moment,
    ObjectionItem,
    PillarScore,
)
from routers import analysis as core

router = APIRouter(prefix="/call-report", tags=["call-report"])
logger = logging.getLogger(__name__)
REPORT_MAX_TOKENS = 5000


async def _load_setup(user_id: str) -> CallSetupResponse:
    stored = await db.call_setups.find_one({"user_id": user_id}, {"_id": 0})
    if stored and stored.get("rubric"):
        return CallSetupResponse(rubric=stored["rubric"], products=stored.get("products", []), is_default_rubric=False)
    return CallSetupResponse(rubric=DEFAULT_RUBRIC, products=(stored or {}).get("products", []), is_default_rubric=True)


@router.get("/setup", response_model=CallSetupResponse)
async def get_setup(current_user: UserPublic = Depends(get_current_user)):
    return await _load_setup(current_user.id)


@router.put("/setup", response_model=CallSetupResponse)
async def save_setup(body: CallSetup, current_user: UserPublic = Depends(get_current_user)):
    keys = [p.key.strip().upper() for p in body.rubric.pillars]
    if len(set(keys)) != len(keys):
        raise HTTPException(status_code=422, detail="Cada pilar precisa de uma letra diferente")
    await db.call_setups.update_one(
        {"user_id": current_user.id},
        {"$set": {**body.model_dump(), "user_id": current_user.id, "updated_at": datetime.utcnow()}},
        upsert=True,
    )
    return CallSetupResponse(**body.model_dump(), is_default_rubric=False)


def _score_label(score: float) -> str:
    return f"{score:.1f}".replace(".", ",")


def _text(value) -> str:
    return str(value or "").strip()


def _items(value) -> list[dict]:
    return [item for item in (value or []) if isinstance(item, dict)] if isinstance(value, list) else []


def _choice(value, allowed: tuple[str, ...], default: str) -> str:
    clean = _text(value).lower()
    return clean if clean in allowed else default


def _build_report(data: dict, setup: CallSetupResponse, product: dict | None, request: CallReportRequest, user_id: str) -> CallReport:
    rubric = setup.rubric.model_dump()
    pillars, overall = score_report(rubric, data.get("pillars"))
    seller = _text(data.get("seller_name"))[:40]
    crm = data.get("crm_note") if isinstance(data.get("crm_note"), dict) else {}
    return CallReport(
        user_id=user_id,
        contact=request.contact.strip(),
        product_name=(product or {}).get("name", ""),
        rubric_name=rubric.get("name", ""),
        headline=_text(data.get("headline")) or "Relatório da call",
        verdict=_text(data.get("verdict")),
        overall_score=overall,
        pillars=[PillarScore(**p) for p in pillars],
        client_wants=_text(data.get("client_wants")),
        blockers=_text(data.get("blockers")),
        interest_level=_choice(data.get("interest_level"), INTEREST_VALUES, "incerto"),
        interest_reason=_text(data.get("interest_reason")),
        close_risk=_choice(data.get("close_risk"), RISK_VALUES, "médio"),
        close_risk_reason=_text(data.get("close_risk_reason")),
        strengths=[Moment(text=_text(s.get("text")), quote=_text(s.get("quote")), time=_text(s.get("time"))) for s in _items(data.get("strengths")) if _text(s.get("text"))][:5],
        blind_spots=[_text(b) for b in (data.get("blind_spots") or []) if isinstance(b, str) and b.strip()][:3],
        objections=[
            ObjectionItem(
                objection=_text(o.get("objection")),
                quote=_text(o.get("quote")),
                time=_text(o.get("time")),
                how_handled=_text(o.get("how_handled")),
                handling=_choice(o.get("handling"), HANDLING_VALUES, "parcial"),
                better=_text(o.get("better")),
            )
            for o in _items(data.get("objections")) if _text(o.get("objection"))
        ][:8],
        improvements=[
            Improvement(
                title=_text(i.get("title")),
                quote=_text(i.get("quote")),
                time=_text(i.get("time")),
                what_happened=_text(i.get("what_happened")),
                say_instead=_text(i.get("say_instead")),
            )
            for i in _items(data.get("improvements")) if _text(i.get("title"))
        ][:6],
        follow_up_message=_text(data.get("follow_up_message")),
        crm_note=CrmNote(**{k: _text(crm.get(k)) for k in ("context", "interpretation", "action", "next_step", "due")}),
        manager_note=_text(data.get("manager_note")),
        seller_name=seller,
        seller_talk_share=seller_talk_share(request.transcript, seller),
    )


@router.post("", response_model=CallReport)
async def create_report(body: CallReportRequest, current_user: UserPublic = Depends(get_current_user)):
    transcript = body.transcript.strip()
    if len(transcript) < 20:
        raise HTTPException(status_code=422, detail="Cole a transcrição da call")
    setup = await _load_setup(current_user.id)
    product = None
    if body.product_id:
        product = next((p.model_dump() for p in setup.products if p.id == body.product_id), None)
        if product is None:
            raise HTTPException(status_code=404, detail="Produto não encontrado")

    usage_id = await begin_ai_usage(current_user.id, "call",  # admin panel groups it with Ligação
        len(transcript.encode()))
    started = time.monotonic()
    try:
        prompt = build_prompt(setup.rubric.model_dump(), product, transcript)
        data = core._json_from_text(await core._ask_groq(prompt, max_tokens=REPORT_MAX_TOKENS))
        report = _build_report(data, setup, product, body, current_user.id)
        if not report.verdict:
            raise ValueError("Relatório sem veredito")
        history = AnalysisHistory(
            id=report.id,
            user_id=current_user.id,
            analysis_type="call",
            contact=report.contact,
            diagnosis=f"Nota {_score_label(report.overall_score)}. {report.verdict}",
            blind_spot=report.blind_spots[0] if report.blind_spots else "",
            next_action=report.crm_note.next_step or report.crm_note.action or report.close_risk_reason,
            suggested_messages=[report.follow_up_message] if report.follow_up_message else [],
        )
        await db.analyses.insert_one(history.model_dump())
        await finish_ai_usage(usage_id, "success", int((time.monotonic() - started) * 1000))
        return report
    except HTTPException:
        raise
    except Exception as exc:
        logger.warning("CLARITY call report failed (%s)", type(exc).__name__)
        await finish_ai_usage(usage_id, "fallback", int((time.monotonic() - started) * 1000), core._error_kind(exc))
        raise HTTPException(status_code=503, detail="A IA não conseguiu gerar o relatório agora. Tente de novo em alguns minutos.")
