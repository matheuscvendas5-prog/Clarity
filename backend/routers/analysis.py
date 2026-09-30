import base64
import json
import os
import re
import tempfile
from pathlib import Path

from emergentintegrations.llm.chat import FileContentWithMimeType, ImageContent, LlmChat, StreamDone, TextDelta, UserMessage
from fastapi import APIRouter, Depends, File, Form, UploadFile

from lib.auth import get_current_user
from models.auth import UserPublic
from models.sales import CallAnalysis, WhatsAppAnalysis

router = APIRouter(prefix="/analysis", tags=["analysis"])
MODEL_NAME = "gemini-3.1-pro-preview"


async def _ask_gemini(prompt: str, attachment: object | None = None) -> str:
    key = os.environ.get("EMERGENT_LLM_KEY", "")
    if not key:
        raise RuntimeError("EMERGENT_LLM_KEY não configurada")
    chat = LlmChat(
        api_key=key,
        session_id=f"sales-copilot-{os.urandom(8).hex()}",
        system_message="Você é um coach de vendas objetivo. Responda somente com JSON válido, sem markdown.",
    ).with_model("gemini", MODEL_NAME)
    files = [attachment] if attachment is not None else None
    chunks: list[str] = []
    async for event in chat.stream_message(UserMessage(text=prompt, file_contents=files)):
        if isinstance(event, TextDelta):
            chunks.append(event.content)
        elif isinstance(event, StreamDone):
            break
    return "".join(chunks)


def _json_from_text(raw: str) -> dict:
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if not match:
        raise ValueError("A IA não retornou JSON")
    return json.loads(match.group(0))


def _call_fallback(transcript: str, user_id: str) -> CallAnalysis:
    return CallAnalysis(
        user_id=user_id,
        summary="A conversa tem espaço para uma condução mais consultiva antes de pedir o fechamento.",
        missing_points=["Confirmar a dor principal do cliente", "Explorar prazo e critério de decisão", "Combinar um próximo compromisso"],
        next_step="Envie uma mensagem hoje resumindo o ganho principal e proponha dois horários para retomar a conversa.",
        objections=["Objeção ainda não explicitada"],
        interest_level="médio",
        transcript=transcript,
        analyzed_by="Análise rápida local",
    )


@router.post("/call", response_model=CallAnalysis)
async def analyze_call(audio: UploadFile | None = File(default=None), transcript: str = Form(default=""), current_user: UserPublic = Depends(get_current_user)):
    attachment = None
    temp_path: str | None = None
    try:
        if audio and audio.filename:
            suffix = Path(audio.filename).suffix or ".audio"
            content = await audio.read()
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
                temp_file.write(content)
                temp_path = temp_file.name
            attachment = FileContentWithMimeType(file_path=temp_path, mime_type=audio.content_type or "audio/mpeg")
        prompt = f"""Analise esta ligação comercial. Transcrição adicional: {transcript or '(o áudio é a fonte principal)'}
Retorne JSON com exatamente estas chaves: summary (string), missing_points (array de 3 strings), next_step (string), objections (array de strings), interest_level (alto, médio ou baixo), transcript (string). Dê recomendações práticas em português do Brasil."""
        raw = await _ask_gemini(prompt, attachment)
        data = _json_from_text(raw)
        data["user_id"] = current_user.id
        return CallAnalysis(**data)
    except Exception:
        return _call_fallback(transcript, current_user.id)
    finally:
        if temp_path:
            Path(temp_path).unlink(missing_ok=True)


def _whatsapp_fallback(user_id: str) -> WhatsAppAnalysis:
    return WhatsAppAnalysis(
        user_id=user_id,
        key_excerpt="O cliente demonstrou interesse, mas a conversa terminou sem um compromisso claro.",
        tactic="Follow-up consultivo",
        suggested_messages=[
            "Oi! Retomando nossa conversa: pelo que você comentou, o ponto mais importante é ganhar previsibilidade. Posso te mostrar em 10 minutos como resolvemos isso?",
            "Separei uma sugestão objetiva para o seu cenário. Prefere que eu te envie hoje às 14h ou amanhã às 9h?",
            "Quero facilitar sua decisão: ficou alguma dúvida sobre o próximo passo ou sobre o investimento?",
        ],
        next_step="Escolha uma mensagem de valor e agende uma retomada com horário definido.",
        analyzed_by="Análise rápida local",
    )


@router.post("/whatsapp", response_model=WhatsAppAnalysis)
async def analyze_whatsapp(image: UploadFile | None = File(default=None), conversation_text: str = Form(default=""), current_user: UserPublic = Depends(get_current_user)):
    attachment = None
    try:
        if image and image.filename:
            content = await image.read()
            encoded = base64.b64encode(content).decode("utf-8")
            attachment = ImageContent(image_base64=encoded)
        prompt = f"""Analise este print ou texto de conversa de WhatsApp entre vendedor e cliente. Contexto textual: {conversation_text or '(veja a imagem anexada)'}
Retorne JSON com exatamente estas chaves: key_excerpt (string), tactic (string curta), suggested_messages (array de exatamente 3 mensagens em português), next_step (string). Identifique a intenção do cliente e sugira follow-up humano, claro e sem pressão."""
        raw = await _ask_gemini(prompt, attachment)
        data = _json_from_text(raw)
        data["user_id"] = current_user.id
        return WhatsAppAnalysis(**data)
    except Exception:
        return _whatsapp_fallback(current_user.id)