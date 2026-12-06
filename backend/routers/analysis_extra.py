"""Phase 1 analyses: review a reply before sending, reactivate a silent lead, WhatsApp voice note.

Privacy: nothing the user sends (messages, conversation, audio, transcript) is stored.
History keeps a short diagnosis, an attention point, the next action and the
generated ready-to-send messages, so the seller can copy them later.
"""

import logging
import time
from pathlib import Path
from typing import Awaitable, Callable, TypeVar

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from lib.auth import get_current_user
from lib.rate_limit import begin_ai_usage, finish_ai_usage
from models.analyses import AudioAnalysis, FollowUpOption, ReactivateAnalysis, ReviewAnalysis
from models.auth import UserPublic
from routers import analysis as core

router = APIRouter(prefix="/analysis", tags=["analysis"])
logger = logging.getLogger(__name__)
AI_LABEL = "Groq"
FALLBACK_LABEL = "Orientação local — IA indisponível"
T = TypeVar("T")

# Empty follow-ups a real salesperson should never send; the prompt forbids them and we double-check.
BANNED_FOLLOW_UPS = ("conseguiu ver a proposta", "conseguiu ver minha proposta", "alguma novidade", "só passando para", "fico no aguardo")


async def _with_ai_usage(
    user_id: str,
    analysis_type: str,
    input_bytes: int,
    produce: Callable[[], Awaitable[T]],
    fallback: Callable[[], T],
) -> T:
    """Counts the call, runs the AI and, on any AI failure, returns the clearly-labelled local fallback."""
    usage_id = await begin_ai_usage(user_id, analysis_type, input_bytes)
    started = time.monotonic()
    try:
        result = await produce()
        await finish_ai_usage(usage_id, "success", int((time.monotonic() - started) * 1000))
        return result
    except HTTPException:
        raise
    except Exception as exc:
        logger.warning("CLARITY %s AI fallback (%s)", analysis_type, type(exc).__name__)
        await finish_ai_usage(usage_id, "fallback", int((time.monotonic() - started) * 1000), core._error_kind(exc))
        return fallback()


def _clean_list(value, limit: int = 6) -> list[str]:
    if not isinstance(value, list):
        raise ValueError("lista esperada")
    return [str(item).strip() for item in value if str(item).strip()][:limit]


def _required_text(data: dict, key: str) -> str:
    text = str(data.get(key) or "").strip()
    if not text:
        raise ValueError(f"campo ausente: {key}")
    return text


# ---------------------------------------------------------------- Revisar antes de enviar


@router.post("/review", response_model=ReviewAnalysis)
async def review_reply(
    lead_message: str = Form(default=""),
    draft_reply: str = Form(default=""),
    current_user: UserPublic = Depends(get_current_user),
):
    lead = core._validate_text(lead_message, "Mensagem do lead")
    draft = core._validate_text(draft_reply, "Sua resposta")
    if not lead or not draft:
        raise HTTPException(status_code=422, detail="Cole a última mensagem do lead e a resposta que você pretende enviar")

    async def produce() -> ReviewAnalysis:
        prompt = f"""Um vendedor vai responder um lead pelo WhatsApp e quer uma revisão antes de enviar.

Última mensagem do lead:
{lead}

Resposta que o vendedor pretende enviar:
{draft}

Retorne exatamente este JSON:
{{
  "verdict": "avaliação geral da resposta em 1 ou 2 frases, sem julgamento pessoal",
  "risks": ["riscos concretos desta resposta (ex.: ignora a dúvida do lead, pressiona, fica vaga); lista vazia se não houver"],
  "missing": ["o que falta na resposta (ex.: responder a pergunta, propor próximo passo, fazer uma pergunta); lista vazia se não faltar nada"],
  "improved_message": "versão melhorada, pronta para copiar e enviar, no mesmo tom e tamanho de uma mensagem real de WhatsApp",
  "recommendation": "uma frase dizendo o que fazer agora"
}}
A versão melhorada deve responder ao que o lead disse, manter a voz do vendedor e terminar com um próximo passo claro.
Não invente preço, prazo, desconto ou qualquer fato que não esteja nas mensagens."""
        data = core._json_from_text(await core._ask_groq(prompt))
        result = ReviewAnalysis(
            user_id=current_user.id,
            verdict=_required_text(data, "verdict"),
            risks=_clean_list(data.get("risks", [])),
            missing=_clean_list(data.get("missing", [])),
            improved_message=_required_text(data, "improved_message"),
            recommendation=_required_text(data, "recommendation"),
            analyzed_by=AI_LABEL,
        )
        await core._save_history(
            current_user.id, "review", "", result.verdict, result.missing[0] if result.missing else "", result.recommendation, result.id,
            [result.improved_message],
        )
        return result

    def fallback() -> ReviewAnalysis:
        return ReviewAnalysis(
            user_id=current_user.id,
            verdict="A IA não concluiu a revisão. Esta é uma orientação geral de contingência.",
            risks=["Sem análise: não foi possível avaliar os riscos desta resposta."],
            missing=["Confira se você respondeu ao que o lead perguntou.", "Confira se a mensagem termina com um próximo passo claro."],
            improved_message=draft,
            recommendation="Releia a mensagem do lead e confirme que sua resposta trata exatamente do que ele disse.",
            analyzed_by=FALLBACK_LABEL,
            used_fallback=True,
        )

    return await _with_ai_usage(current_user.id, "review", len(lead.encode()) + len(draft.encode()), produce, fallback)


# ---------------------------------------------------------------- Reativar lead que sumiu


@router.post("/reactivate", response_model=ReactivateAnalysis)
async def reactivate_lead(
    conversation_text: str = Form(default=""),
    contact: str = Form(default=""),
    current_user: UserPublic = Depends(get_current_user),
):
    text = core._validate_text(conversation_text, "Conversa")
    contact_label = core._validate_text(contact, "Contato")[:120]
    if not text:
        raise HTTPException(status_code=422, detail="Cole a conversa com o lead que parou de responder")

    async def produce() -> ReactivateAnalysis:
        prompt = f"""Um lead parou de responder. Leia a conversa de WhatsApp abaixo e ajude o vendedor a retomar o contato como uma pessoa, não como um robô de cobrança.

Conversa:
{text}

Retorne exatamente este JSON:
{{
  "diagnosis": "por que o lead provavelmente parou de responder, com base na conversa; diga incerto se não houver evidência",
  "options": [
    {{"tone": "Leve", "message": "mensagem curta e descontraída, que retoma algo específico da conversa"}},
    {{"tone": "Direto", "message": "mensagem objetiva e respeitosa, que facilita um sim ou um não"}},
    {{"tone": "De valor", "message": "mensagem que traz algo útil para o lead, ligado ao que ele disse que precisava"}}
  ],
  "next_action": "qual das opções enviar primeiro e quando"
}}
Regras das mensagens:
- Exatamente 3 opções, com tons realmente diferentes.
- Cada mensagem deve citar algo concreto desta conversa.
- Proibido: "conseguiu ver a proposta?", "alguma novidade?", "só passando para saber", "fico no aguardo" e qualquer cobrança genérica.
- Sem pressão, sem culpa, sem falsa urgência. Não invente preço, prazo ou desconto."""
        data = core._json_from_text(await core._ask_groq(prompt))
        raw_options = data.get("options")
        if not isinstance(raw_options, list) or len(raw_options) != 3:
            raise ValueError("a IA não retornou 3 opções")
        options = [FollowUpOption(tone=_required_text(item, "tone"), message=_required_text(item, "message")) for item in raw_options]
        if any(banned in option.message.lower() for option in options for banned in BANNED_FOLLOW_UPS):
            raise ValueError("follow-up genérico")
        result = ReactivateAnalysis(
            user_id=current_user.id,
            contact=contact_label,
            diagnosis=_required_text(data, "diagnosis"),
            options=options,
            next_action=_required_text(data, "next_action"),
            analyzed_by=AI_LABEL,
        )
        await core._save_history(current_user.id, "reactivate", contact_label, result.diagnosis, "", result.next_action, result.id, [option.message for option in options])
        return result

    def fallback() -> ReactivateAnalysis:
        return ReactivateAnalysis(
            user_id=current_user.id,
            contact=contact_label,
            diagnosis="A IA não concluiu a leitura desta conversa. Estas são opções gerais de contingência.",
            options=[
                FollowUpOption(tone="Leve", message="Oi! Lembrei de você hoje. Aquele assunto ainda faz sentido para você, ou mudou alguma coisa por aí?"),
                FollowUpOption(tone="Direto", message="Quero respeitar seu tempo: faz sentido a gente continuar essa conversa agora, ou prefere que eu volte mais para frente?"),
                FollowUpOption(tone="De valor", message="Fiquei pensando no que você me contou e separei uma ideia que pode ajudar. Posso te mandar em duas linhas?"),
            ],
            next_action="Adapte uma das opções com um detalhe real da conversa antes de enviar.",
            analyzed_by=FALLBACK_LABEL,
            used_fallback=True,
        )

    return await _with_ai_usage(current_user.id, "reactivate", len(text.encode()), produce, fallback)


# ---------------------------------------------------------------- Áudio do WhatsApp


@router.post("/audio", response_model=AudioAnalysis)
async def analyze_voice_note(
    audio: UploadFile | None = File(default=None),
    contact: str = Form(default=""),
    current_user: UserPublic = Depends(get_current_user),
):
    contact_label = core._validate_text(contact, "Contato")[:120]
    if not audio or not audio.filename:
        raise HTTPException(status_code=422, detail="Envie um áudio do WhatsApp (.ogg, .opus, .mp3 ou .m4a)")
    audio_bytes, audio_type = await core._read_validated_upload(audio, core.ALLOWED_AUDIO_TYPES, core.max_audio_bytes(), "áudio")
    filename = Path(audio.filename).name or "audio.ogg"

    async def produce() -> AudioAnalysis:
        # The transcript lives only in this request: it is never stored nor returned.
        transcript = await core._transcribe_groq(audio_bytes, filename, audio_type)
        prompt = f"""Este é o texto de um áudio de WhatsApp recebido ou enviado em uma conversa comercial.

Transcrição:
{transcript}

Retorne exatamente este JSON:
{{
  "summary": "resumo objetivo do áudio em até 3 frases",
  "interest_level": "alto|médio|baixo|incerto",
  "interest_reason": "evidência concreta do áudio",
  "next_action": "uma ação específica e imediata para o vendedor"
}}
Não invente fatos ausentes. Se o áudio não for sobre uma venda, diga isso no resumo e use interesse incerto."""
        data = core._json_from_text(await core._ask_groq(prompt))
        result = AudioAnalysis(
            user_id=current_user.id,
            contact=contact_label,
            summary=_required_text(data, "summary"),
            interest_level=data.get("interest_level"),
            interest_reason=_required_text(data, "interest_reason"),
            next_action=_required_text(data, "next_action"),
            analyzed_by=AI_LABEL,
        )
        await core._save_history(current_user.id, "audio", contact_label, result.summary, "", result.next_action, result.id)
        return result

    def fallback() -> AudioAnalysis:
        return AudioAnalysis(
            user_id=current_user.id,
            contact=contact_label,
            summary="A IA não conseguiu transcrever ou analisar este áudio. Esta é uma orientação geral de contingência.",
            interest_level="incerto",
            interest_reason="Sem análise suficiente para estimar o interesse.",
            next_action="Ouça o áudio de novo e anote: o que a pessoa pediu e o que impede o próximo passo.",
            analyzed_by=FALLBACK_LABEL,
            used_fallback=True,
        )

    return await _with_ai_usage(current_user.id, "audio", len(audio_bytes), produce, fallback)
