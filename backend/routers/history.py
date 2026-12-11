import logging
import time

from fastapi import APIRouter, Depends, HTTPException
from pymongo import ReturnDocument

from lib.auth import get_current_user
from lib.db import db
from lib.rate_limit import begin_ai_usage, finish_ai_usage
from models.analyses import (
    MAX_REFINEMENTS,
    AnalysisHistory,
    AnalysisRefinement,
    RefineRequest,
    RefineResponse,
)
from models.auth import UserPublic
from routers import analysis as core

router = APIRouter(prefix="/analyses", tags=["analyses"])
logger = logging.getLogger(__name__)

ANALYSIS_LABELS = {
    "whatsapp": "conversa de WhatsApp",
    "call": "ligação",
    "review": "revisão de uma resposta antes de enviar",
    "reactivate": "retomada de um lead que parou de responder",
    "audio": "áudio de WhatsApp",
}
LIMIT_DETAIL = f"Você já usou os {MAX_REFINEMENTS} refinamentos desta análise. Para uma nova leitura, faça uma nova análise."
AI_FAILED_DETAIL = "A IA não conseguiu gerar a nova abordagem agora. Nada foi alterado no histórico: tente de novo em instantes."


@router.get("", response_model=list[AnalysisHistory])
async def list_analyses(current_user: UserPublic = Depends(get_current_user)):
    documents = await db.analyses.find({"user_id": current_user.id}).sort("created_at", -1).to_list(100)
    return [AnalysisHistory(**document) for document in documents]


def _refine_prompt(analysis: AnalysisHistory, context: str) -> str:
    """Built only from what the history already keeps (never the original conversation) plus the new context."""
    messages = "\n".join(f"- {message}" for message in analysis.suggested_messages) or "(nenhuma)"
    earlier = "\n".join(f"- {item.context}" for item in analysis.refinements) or "(nenhum)"
    return f"""O CLARITY já analisou uma {ANALYSIS_LABELS.get(analysis.analysis_type, 'conversa comercial')} e o vendedor trouxe um contexto que não estava na conversa.
Você NÃO tem a conversa original: use apenas a análise salva abaixo e o contexto novo. Não refaça o diagnóstico.

Análise salva:
- Diagnóstico: {analysis.diagnosis}
- Ponto cego: {analysis.blind_spot or '(não informado)'}
- Próxima ação sugerida: {analysis.next_action}
- Mensagens sugeridas:
{messages}

Contextos que o vendedor já tinha adicionado antes:
{earlier}

Contexto novo do vendedor (o objetivo real ou algo que a conversa não mostrava):
{context}

Com esse contexto, diga como mudar a abordagem para chegar ao objetivo do vendedor.
Retorne exatamente este JSON:
{{
  "approach": "a nova abordagem em até 3 frases: o que muda em relação à sugestão anterior e por quê",
  "next_action": "uma ação específica e imediata alinhada ao objetivo do vendedor",
  "suggested_messages": ["2 ou 3 mensagens naturais e curtas, prontas para enviar pelo WhatsApp"]
}}
As mensagens devem soar como um vendedor real, sem pressão nem falsa urgência.
Não invente preço, prazo, desconto ou fatos que não estejam na análise ou no contexto."""


def _parse_refinement(data: dict, context: str) -> AnalysisRefinement:
    approach = str(data.get("approach") or "").strip()
    next_action = str(data.get("next_action") or "").strip()
    raw_messages = data.get("suggested_messages")
    if not approach or not next_action or not isinstance(raw_messages, list):
        raise ValueError("resposta incompleta da IA")
    messages = [str(message).strip() for message in raw_messages if str(message).strip()][:3]
    if not messages:
        raise ValueError("a IA não retornou mensagens")
    return AnalysisRefinement(context=context, approach=approach, next_action=next_action, suggested_messages=messages)


@router.post("/{analysis_id}/refine", response_model=RefineResponse)
async def refine_analysis(analysis_id: str, input: RefineRequest, current_user: UserPublic = Depends(get_current_user)):
    """"Carta na manga": a new approach from the saved analysis + the seller's extra context.

    The original suggestion is kept; the refinement is appended. Nothing is written if the AI fails.
    """
    context = input.context.strip()
    if not context:
        raise HTTPException(status_code=422, detail="Escreva o contexto ou o objetivo que a conversa não mostrava.")

    # Ownership: another user's analysis looks exactly like a missing one.
    document = await db.analyses.find_one({"id": analysis_id, "user_id": current_user.id})
    if not document:
        raise HTTPException(status_code=404, detail="Análise não encontrada no seu histórico.")
    analysis = AnalysisHistory(**document)
    if len(analysis.refinements) >= MAX_REFINEMENTS:
        raise HTTPException(status_code=429, detail=LIMIT_DETAIL)

    usage_id = await begin_ai_usage(current_user.id, "refine", len(context.encode()))
    started = time.monotonic()
    try:
        data = core._json_from_text(await core._ask_groq(_refine_prompt(analysis, context)))
        refinement = _parse_refinement(data, context)
    except Exception as exc:
        logger.warning("CLARITY refine AI failure (%s)", type(exc).__name__)
        await finish_ai_usage(usage_id, "fallback", int((time.monotonic() - started) * 1000), core._error_kind(exc))
        raise HTTPException(status_code=502, detail=AI_FAILED_DETAIL) from exc

    # Atomic: only appends while the analysis still has room, so two parallel requests
    # can never push it past the limit. The original fields are never touched.
    saved = await db.analyses.find_one_and_update(
        {"id": analysis_id, "user_id": current_user.id, f"refinements.{MAX_REFINEMENTS - 1}": {"$exists": False}},
        {"$push": {"refinements": refinement.model_dump()}},
        projection={"refinements": True},
        return_document=ReturnDocument.AFTER,
    )
    await finish_ai_usage(usage_id, "success", int((time.monotonic() - started) * 1000))
    if not saved:
        raise HTTPException(status_code=429, detail=LIMIT_DETAIL)

    return RefineResponse(
        analysis_id=analysis_id,
        refinement=refinement,
        remaining=max(0, MAX_REFINEMENTS - len(saved.get("refinements", []))),
    )
