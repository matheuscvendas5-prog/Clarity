import asyncio
import base64
import json
import logging
import os
import re
import tempfile
import time
from pathlib import Path

import httpx
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from lib.auth import get_current_user
from lib.config import groq_model
from lib.db import db
from lib.rate_limit import begin_ai_usage, finish_ai_usage
from models.analyses import AnalysisHistory, CallAnalysis, WhatsAppAnalysis
from models.auth import UserPublic

router = APIRouter(prefix="/analysis", tags=["analysis"])
logger = logging.getLogger(__name__)
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_AUDIO_TYPES = {
    "audio/mpeg", "audio/mp3", "audio/wav", "audio/x-wav", "audio/mp4", "audio/m4a", "audio/x-m4a",
    "audio/ogg", "audio/opus", "application/ogg",  # WhatsApp voice notes (.ogg / .opus)
}
OGG_TYPES = {"audio/ogg", "audio/opus", "application/ogg"}
# Phones often send no usable MIME type for voice notes; fall back to the file extension.
AUDIO_TYPE_BY_EXTENSION = {".ogg": "audio/ogg", ".opus": "audio/ogg", ".oga": "audio/ogg", ".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".wav": "audio/wav"}
# Vercel refuses request bodies above ~4.5 MB, so uploads default to 4 MB.
DEFAULT_MAX_AUDIO_BYTES = "4194304"
DEFAULT_MAX_IMAGE_BYTES = "4194304"


def max_audio_bytes() -> int:
    return int(os.environ.get("MAX_AUDIO_UPLOAD_BYTES", DEFAULT_MAX_AUDIO_BYTES))



async def _ask_groq(prompt: str, image_data_url: str | None = None, max_tokens: int = 3000) -> str:
    key = os.environ.get("GROQ_API_KEY", "")
    if not key:
        raise RuntimeError("GROQ_API_KEY não configurada")

    timeout_seconds = int(os.environ.get("AI_TIMEOUT_SECONDS", "75"))

    content = prompt
    if image_data_url:
        content = [
            {"type": "text", "text": prompt},
            {
                "type": "image_url",
                "image_url": {"url": image_data_url},
            },
        ]

    payload = {
        "model": groq_model(),
        "messages": [
            {
                "role": "system",
                "content": (
                    "Você é o CLARITY, um professor de campo comercial. "
                    "Analise evidências, não invente fatos. "
                    "Se algo não puder ser inferido, diga que está incerto. "
                    "Seja objetivo, respeitoso e acionável. "
                    "Responda somente com JSON válido, sem markdown."
                ),
            },
            {"role": "user", "content": content},
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0.2,
        "max_completion_tokens": max_tokens,
    }

    async with httpx.AsyncClient(timeout=timeout_seconds) as client:
        response = await client.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
            },
            json=payload,
        )
        
        if response.is_error:
            logger.warning(
                "Groq HTTP %s | retry-after=%s | "
                "requests_remaining=%s | tokens_remaining=%s | "
                "requests_reset=%s | tokens_reset=%s",
                response.status_code,
                response.headers.get("retry-after", "n/d"),
                response.headers.get("x-ratelimit-remaining-requests", "n/d"),
                response.headers.get("x-ratelimit-remaining-tokens", "n/d"),
                response.headers.get("x-ratelimit-reset-requests", "n/d"),
                response.headers.get("x-ratelimit-reset-tokens", "n/d"),
            )
            response.raise_for_status()

        result = response.json()
    answer = result["choices"][0]["message"]["content"]
    if not answer:
        raise ValueError("Resposta vazia da Groq")

    return answer.strip()

def _groq_audio_filename(filename: str, audio_type: str) -> str:
    """Groq picks the decoder from the extension; WhatsApp .opus voice notes are Ogg files."""
    if audio_type in OGG_TYPES:
        return f"{Path(filename).stem or 'audio'}.ogg"
    return filename


async def _transcribe_groq(audio_bytes: bytes, filename: str, audio_type: str) -> str:
    key = os.environ.get("GROQ_API_KEY", "")
    if not key:
        raise RuntimeError("GROQ_API_KEY não configurada")

    async with httpx.AsyncClient(timeout=75) as client:
        response = await client.post(
            "https://api.groq.com/openai/v1/audio/transcriptions",
            headers={"Authorization": f"Bearer {key}"},
            data={
                "model": "whisper-large-v3-turbo",
                "language": "pt",
                "response_format": "json",
            },
            files={"file": (_groq_audio_filename(filename, audio_type), audio_bytes, audio_type)},
        )
        response.raise_for_status()
        result = response.json()

    transcript = result.get("text", "").strip()
    if not transcript:
        raise ValueError("A Groq não conseguiu transcrever o áudio")

    return transcript


def _error_kind(exc: Exception) -> str:
    """Short category of an AI failure for the admin panel — never the message or any content."""
    if isinstance(exc, RuntimeError) and "GROQ_API_KEY" in str(exc):
        return "sem_chave"
    if isinstance(exc, httpx.TimeoutException):
        return "timeout"
    if isinstance(exc, httpx.HTTPStatusError):
        return "limite_groq" if exc.response.status_code == 429 else "erro_groq"
    if isinstance(exc, httpx.HTTPError):
        return "conexao"
    if isinstance(exc, (ValueError, KeyError, TypeError)):  # bad/empty JSON or fields from the model
        return "resposta_invalida"
    return "outro"


def _json_from_text(raw: str) -> dict:
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if not match:
        raise ValueError("A IA não retornou JSON")
    return json.loads(match.group(0))


def _validate_text(value: str, field_name: str) -> str:
    clean = value.strip()
    if len(clean) > 20_000:
        raise HTTPException(status_code=413, detail=f"{field_name} excede o limite de 20.000 caracteres")
    return clean


def _valid_file_signature(content: bytes, content_type: str) -> bool:
    if content_type == "image/png":
        return content.startswith(b"\x89PNG\r\n\x1a\n")
    if content_type == "image/jpeg":
        return content.startswith(b"\xff\xd8\xff")
    if content_type == "image/webp":
        return content.startswith(b"RIFF") and content[8:12] == b"WEBP"
    if content_type in OGG_TYPES:
        return content.startswith(b"OggS")
    if content_type in {"audio/wav", "audio/x-wav"}:
        return content.startswith(b"RIFF") and content[8:12] == b"WAVE"
    if content_type in {"audio/mp4", "audio/m4a", "audio/x-m4a"}:
        return content[4:8] == b"ftyp"
    if content_type in {"audio/mpeg", "audio/mp3"}:
        return content.startswith(b"ID3") or (len(content) > 1 and content[0] == 0xFF and content[1] & 0xE0 == 0xE0)
    return False


async def _read_validated_upload(upload: UploadFile, allowed: set[str], max_bytes: int, label: str) -> tuple[bytes, str]:
    content_type = (upload.content_type or "").split(";", 1)[0].strip().lower()
    if allowed is ALLOWED_AUDIO_TYPES and content_type not in allowed:
        content_type = AUDIO_TYPE_BY_EXTENSION.get(Path(upload.filename or "").suffix.lower(), content_type)
    if content_type not in allowed:
        raise HTTPException(status_code=415, detail=f"Formato de {label} não suportado")
    content = await upload.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise HTTPException(status_code=413, detail=f"{label.capitalize()} excede o limite permitido")
    if len(content) < 128 or not _valid_file_signature(content, content_type):
        raise HTTPException(status_code=422, detail=f"Arquivo de {label} inválido ou vazio")
    return content, content_type


async def _save_history(user_id: str, analysis_type: str, contact: str, diagnosis: str, blind_spot: str, next_action: str, analysis_id: str, suggested_messages: list[str] | None = None) -> None:
    history = AnalysisHistory(
        id=analysis_id,
        user_id=user_id,
        analysis_type=analysis_type,
        contact=contact,
        diagnosis=diagnosis,
        blind_spot=blind_spot,
        next_action=next_action,
        # Only the generated messages are stored — never the original conversation.
        suggested_messages=[message.strip() for message in (suggested_messages or []) if message.strip()][:6],
    )
    await db.analyses.insert_one(history.model_dump())


def _whatsapp_fallback(user_id: str, contact: str) -> WhatsAppAnalysis:
    return WhatsAppAnalysis(
        user_id=user_id,
        contact=contact,
        diagnosis="A IA não concluiu a leitura desta conversa. Esta é uma orientação geral de contingência.",
        interest_level="incerto",
        interest_reason="Sem análise suficiente para estimar o interesse.",
        blocker="A trava específica não pôde ser confirmada.",
        blind_spot="Evite presumir a objeção. Confirme diretamente o que impede o próximo passo.",
        next_action="Pergunte qual é a principal dúvida ou trava antes de enviar uma nova proposta.",
        suggested_messages=["Quero garantir que eu entendi bem: o que mais pesa para você decidir o próximo passo agora?"],
        analyzed_by="Orientação local — IA indisponível",
        used_fallback=True,
    )


def _call_fallback(user_id: str, contact: str) -> CallAnalysis:
    return CallAnalysis(
        user_id=user_id,
        contact=contact,
        diagnosis="A IA não concluiu a leitura desta ligação. Esta é uma orientação geral de contingência.",
        summary="Não foi possível produzir um resumo confiável.",
        interest_level="incerto",
        interest_reason="Sem análise suficiente para estimar o interesse.",
        needs=[],
        objections=[],
        missing_questions=["Qual problema o lead quer resolver?", "O que impede a decisão agora?"],
        strengths=[],
        blind_spots=["Não avance por suposição: confirme a prioridade e o critério de decisão."],
        loss_risk="médio",
        next_action="Retome o contato com uma pergunta de diagnóstico antes de propor uma solução.",
        suggested_script="Quero confirmar se entendi: qual é a principal prioridade para você nesta decisão?",
        analyzed_by="Orientação local — IA indisponível",
        used_fallback=True,
    )


@router.post("/whatsapp", response_model=WhatsAppAnalysis)
async def analyze_whatsapp(
    image: UploadFile | None = File(default=None),
    conversation_text: str = Form(default=""),
    contact: str = Form(default=""),
    current_user: UserPublic = Depends(get_current_user),
):
    text = _validate_text(conversation_text, "Conversa")
    contact_label = _validate_text(contact, "Contato")[:120]
    image_data_url = None
    image_bytes = b""

    if image and image.filename:
        image_bytes, image_type = await _read_validated_upload(
            image,
            ALLOWED_IMAGE_TYPES,
            int(os.environ.get("MAX_IMAGE_UPLOAD_BYTES", DEFAULT_MAX_IMAGE_BYTES)),
            "imagem",
        )
        encoded_image = base64.b64encode(image_bytes).decode("utf-8")
        image_data_url = f"data:{image_type};base64,{encoded_image}"

    if not text and image_data_url is None:
        raise HTTPException(
            status_code=422,
            detail="Envie um print ou cole a conversa",
        )

    usage_id = await begin_ai_usage(
        current_user.id,
        "whatsapp",
        len(text.encode()) + len(image_bytes),
    )
    started = time.monotonic()

    try:
        prompt = f"""Analise a conversa comercial de WhatsApp abaixo ou na imagem anexada.
Conversa em texto: {text or '(use a imagem como fonte)'}

Retorne exatamente este JSON:
{{
  "diagnosis": "o que está acontecendo comercialmente, em até 3 frases",
  "interest_level": "alto|médio|baixo|incerto",
  "interest_reason": "evidência concreta da conversa",
  "blocker": "trava ou objeção principal; diga incerto se não houver evidência",
  "blind_spot": "algo útil que o vendedor provavelmente deixou passar, sem julgamento",
  "next_action": "uma ação específica e imediata, incluindo a pergunta certa quando necessário",
  "suggested_messages": ["2 ou 3 mensagens naturais, curtas e contextualizadas que um vendedor real enviaria"]
}}
Não use frases genéricas. Não invente intenção, urgência ou orçamento."""

        data = _json_from_text(await _ask_groq(prompt, image_data_url))
        result = WhatsAppAnalysis(
            **data,
            user_id=current_user.id,
            contact=contact_label,
            analyzed_by="Groq",
            used_fallback=False,
        )

        await _save_history(
            current_user.id,
            "whatsapp",
            contact_label,
            result.diagnosis,
            result.blind_spot,
            result.next_action,
            result.id,
            result.suggested_messages,
        )
        await finish_ai_usage(
            usage_id,
            "success",
            int((time.monotonic() - started) * 1000),
        )
        return result

    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("CLARITY WhatsApp AI fallback")
        await finish_ai_usage(
            usage_id,
            "fallback",
            int((time.monotonic() - started) * 1000),
            _error_kind(exc),
        )
        return _whatsapp_fallback(current_user.id, contact_label)



@router.post("/call", response_model=CallAnalysis)
async def analyze_call(
    audio: UploadFile | None = File(default=None),
    transcript: str = Form(default=""),
    contact: str = Form(default=""),
    current_user: UserPublic = Depends(get_current_user),
):
    text = _validate_text(transcript, "Transcrição")
    contact_label = _validate_text(contact, "Contato")[:120]
    audio_bytes = b""
    audio_type = ""
    audio_filename = "audio.mp3"

    if audio and audio.filename:
        audio_bytes, audio_type = await _read_validated_upload(
            audio,
            ALLOWED_AUDIO_TYPES,
            max_audio_bytes(),
            "áudio",
        )
        audio_filename = Path(audio.filename).name or audio_filename

    if not text and not audio_bytes:
        raise HTTPException(
            status_code=422,
            detail="Envie um áudio ou cole a transcrição",
        )

    usage_id = await begin_ai_usage(
        current_user.id,
        "call",
        len(text.encode()) + len(audio_bytes),
    )
    started = time.monotonic()

    try:
        if audio_bytes:
            audio_transcript = await _transcribe_groq(
                audio_bytes,
                audio_filename,
                audio_type,
            )
            text = f"{text}\n\nTranscrição do áudio:\n{audio_transcript}".strip()

        prompt = f"""Analise esta ligação comercial como um professor de campo.
Responda à pergunta: onde esta venda está?

Transcrição:
{text}

Retorne exatamente este JSON:
{{
  "diagnosis": "situação comercial atual em até 3 frases",
  "summary": "resumo objetivo da conversa",
  "interest_level": "alto|médio|baixo|incerto",
  "interest_reason": "evidência concreta",
  "needs": ["necessidades realmente identificadas"],
  "objections": ["objeções realmente identificadas"],
  "missing_questions": ["perguntas importantes que não foram feitas"],
  "strengths": ["pontos fortes da condução"],
  "blind_spots": ["1 a 3 pontos cegos objetivos, sem julgamento pessoal"],
  "loss_risk": "alto|médio|baixo",
  "next_action": "ação específica e imediata",
  "suggested_script": "o que o vendedor pode dizer ou perguntar no próximo contato"
}}
Não invente fatos ausentes. Use listas vazias quando não houver evidência."""

        data = _json_from_text(await _ask_groq(prompt))
        result = CallAnalysis(
            **data,
            user_id=current_user.id,
            contact=contact_label,
            analyzed_by="Groq",
            used_fallback=False,
        )

        first_blind_spot = (
            result.blind_spots[0]
            if result.blind_spots
            else "Nenhum ponto cego evidente nesta conversa."
        )
        await _save_history(
            current_user.id,
            "call",
            contact_label,
            result.diagnosis,
            first_blind_spot,
            result.next_action,
            result.id,
            [result.suggested_script] if result.suggested_script.strip() else [],
        )
        await finish_ai_usage(
            usage_id,
            "success",
            int((time.monotonic() - started) * 1000),
        )
        return result

    except HTTPException:
        raise
    except Exception as exc:
        logger.warning(
            "CLARITY call AI fallback (%s)",
            type(exc).__name__,
        )
        await finish_ai_usage(
            usage_id,
            "fallback",
            int((time.monotonic() - started) * 1000),
            _error_kind(exc),
        )
        return _call_fallback(current_user.id, contact_label)
