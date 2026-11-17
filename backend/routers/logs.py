import base64
import logging
import re
import time

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from lib.auth import get_current_user
from lib.dates import today_iso
from lib.db import db
from lib.rate_limit import begin_ai_usage, finish_ai_usage
from models.auth import UserPublic
from models.sales import BreezeExtraction, BreezeMetric, SalesLog, SalesLogCreate
from routers import analysis as core

router = APIRouter(prefix="/logs", tags=["sales"])
logger = logging.getLogger(__name__)
BREEZE_FAILED_DETAIL = "Não foi possível ler o relatório agora. Preencha os números manualmente."
MAX_COUNT = 10_000
MAX_OTHER_METRICS = 12


@router.post("", response_model=SalesLog)
async def create_log(input: SalesLogCreate, current_user: UserPublic = Depends(get_current_user)):
    item = SalesLog(**input.model_dump(), user_id=current_user.id, date=today_iso())
    await db.sales_logs.insert_one(item.model_dump())
    return item


@router.get("", response_model=list[SalesLog])
async def list_logs(current_user: UserPublic = Depends(get_current_user)):
    docs = await db.sales_logs.find({"user_id": current_user.id}).sort("logged_at", -1).to_list(1000)
    return [SalesLog(**doc) for doc in docs]


# ------------------------------------------------------------------ Importar da Breeze
# Reads the numbers of a Breeze (HubSpot AI) daily report so the quick log can be filled in.
# The report text/print is used only inside this request: it is never stored nor logged.


def _to_count(value) -> int | None:
    """Whole, non-negative number of events, or None. Never rounds a guess into existence."""
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        number = float(value)
    elif isinstance(value, str):
        digits = re.sub(r"[^0-9]", "", value)
        if not digits or re.search(r"[0-9][.,][0-9]{1,2}$", value.strip()):
            return None  # "2,5 vendas" is not a count
        number = float(digits)
    else:
        return None
    if number < 0 or number != int(number) or number > MAX_COUNT:
        return None
    return int(number)


def _to_money(value) -> float | None:
    """Amount in reais from a number or text like "R$ 12.500,00", "12,500.00" or "12.500"."""
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        amount = float(value)
    elif isinstance(value, str):
        text = re.sub(r"[^0-9,.]", "", value)
        if not re.search(r"[0-9]", text):
            return None
        if "," in text and "." in text:
            decimal = "," if text.rfind(",") > text.rfind(".") else "."
            thousands = "." if decimal == "," else ","
            text = text.replace(thousands, "").replace(decimal, ".")
        elif "," in text:
            head, _, tail = text.rpartition(",")
            text = f"{head.replace(',', '')}.{tail}" if len(tail) <= 2 else text.replace(",", "")
        elif text.count(".") > 1 or re.search(r"\.[0-9]{3}$", text):
            text = text.replace(".", "")  # Brazilian thousands: "12.500" is twelve thousand
        try:
            amount = float(text)
        except ValueError:
            return None
    else:
        return None
    if amount < 0 or amount > 1_000_000_000:
        return None
    return round(amount, 2)


def _to_date(value) -> str | None:
    if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value.strip()):
        return value.strip()
    return None


def normalize_breeze(data: dict) -> BreezeExtraction:
    """Turns the AI answer into safe quick-log numbers; anything unclear becomes None."""
    if not isinstance(data, dict):
        raise ValueError("JSON inesperado")
    others: list[BreezeMetric] = []
    raw_others = data.get("other_metrics")
    if isinstance(raw_others, list):
        for item in raw_others[:MAX_OTHER_METRICS]:
            if not isinstance(item, dict):
                continue
            label = str(item.get("label") or "").strip()[:60]
            value = str(item.get("value") if item.get("value") is not None else "").strip()[:30]
            if label and value:
                others.append(BreezeMetric(label=label, value=value))
    return BreezeExtraction(
        conversations=_to_count(data.get("conversations")),
        sales=_to_count(data.get("sales")),
        revenue=_to_money(data.get("revenue")),
        report_date=_to_date(data.get("report_date")),
        other_metrics=others,
    )


BREEZE_PROMPT = """Abaixo está o relatório diário de vendas gerado pela Breeze IA do HubSpot (em texto e/ou na imagem anexada).
Extraia SOMENTE os números pedidos. Não analise, não comente, não resuma.

Relatório em texto:
{text}

Retorne exatamente este JSON:
{{
  "conversations": número inteiro de ligações ou conversas com leads/clientes realizadas no dia, ou null,
  "sales": número inteiro de vendas fechadas / negócios ganhos no dia, ou null,
  "revenue": valor total em reais das vendas fechadas no dia, só o número (ex.: 12500.50), ou null,
  "report_date": data a que o relatório se refere no formato AAAA-MM-DD, ou null,
  "other_metrics": [{{"label": "nome genérico da métrica", "value": "número como aparece"}}]
}}
Regras:
- Use null quando o número não estiver escrito no relatório. NUNCA invente, estime ou calcule um número que não esteja lá.
- E-mails enviados NÃO contam como conversas. Reuniões NÃO contam como vendas.
- "other_metrics": outros números do relatório que não se encaixam nos campos acima (ex.: e-mails enviados, reuniões agendadas, negócios perdidos, valor em pipeline, tarefas concluídas). No máximo 12.
- Nunca escreva nomes de clientes, empresas, pessoas, e-mails ou telefones em nenhum campo."""


@router.post("/breeze-extract", response_model=BreezeExtraction)
async def extract_breeze_report(
    report_text: str = Form(default=""),
    image: UploadFile | None = File(default=None),
    current_user: UserPublic = Depends(get_current_user),
):
    """Reads the numbers of a Breeze daily report. Saves NOTHING: the user reviews the numbers and
    saves them with the existing POST /logs. On AI failure answers 502 so the manual form is used."""
    text = core._validate_text(report_text, "Relatório")
    image_bytes = b""
    image_data_url = None
    if image and image.filename:
        image_bytes, image_type = await core._read_validated_upload(
            image, core.ALLOWED_IMAGE_TYPES, int(core.os.environ.get("MAX_IMAGE_UPLOAD_BYTES", core.DEFAULT_MAX_IMAGE_BYTES)), "imagem"
        )
        image_data_url = f"data:{image_type};base64,{base64.b64encode(image_bytes).decode('utf-8')}"
    if not text and not image_bytes:
        raise HTTPException(status_code=422, detail="Cole o texto do relatório da Breeze ou envie um print")

    usage_id = await begin_ai_usage(current_user.id, "breeze", len(text.encode()) + len(image_bytes))
    started = time.monotonic()
    try:
        prompt = BREEZE_PROMPT.format(text=text or "(use a imagem como fonte)")
        result = normalize_breeze(core._json_from_text(await core._ask_groq(prompt, image_data_url)))
    except HTTPException:
        raise
    except Exception as exc:
        logger.warning("CLARITY breeze extract failed (%s)", type(exc).__name__)
        await finish_ai_usage(usage_id, "fallback", int((time.monotonic() - started) * 1000), core._error_kind(exc))
        raise HTTPException(status_code=502, detail=BREEZE_FAILED_DETAIL)
    await finish_ai_usage(usage_id, "success", int((time.monotonic() - started) * 1000))
    return result
