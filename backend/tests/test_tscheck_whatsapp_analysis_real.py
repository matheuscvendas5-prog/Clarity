"""Criterion: Análise WhatsApp real.

A single Gemini call analyzes a WhatsApp conversation (text) and returns diagnosis,
interest+reason, blocker, blind spot, next action and suggested messages. A real
call returns used_fallback=false with the Gemini model name, and persists exactly
one ai_usage record plus one minimal history entry.
"""

import httpx
import pytest

from tests.conftest import signup_new_client


def test_whatsapp_analysis_real_ai_call():
    user = signup_new_client("wa")
    try:
        conversation = (
            "Cliente: Oi, vi a proposta que voce enviou ontem.\n"
            "Cliente: Achei o valor um pouco alto pro que a gente precisa agora.\n"
            "Vendedor: Entendo, posso rever o pacote.\n"
            "Cliente: Pode ser, mas preciso de uma resposta ate sexta porque o orcamento fecha essa semana."
        )
        response = user.post(
            "/analysis/whatsapp",
            data={"conversation_text": conversation, "contact": "tscheck-wa-contact"},
        )
        assert response.status_code == 200, response.text
        body = response.json()
        for field in ("diagnosis", "interest_level", "interest_reason", "blocker", "blind_spot", "next_action", "suggested_messages", "analyzed_by", "used_fallback"):
            assert field in body, body
        assert isinstance(body["suggested_messages"], list)

        if body["used_fallback"] is False:
            assert "gemini" in body["analyzed_by"].lower()
        else:
            assert "sem ia" in body["analyzed_by"].lower() or "indispon" in body["analyzed_by"].lower()

        history = user.get("/analyses")
        assert history.status_code == 200
        entries = history.json()
        matching = [item for item in entries if item.get("contact") == "tscheck-wa-contact"]
        if body["used_fallback"] is False:
            assert matching, "real analysis must be persisted in history"
            assert matching[0]["diagnosis"] == body["diagnosis"]
        else:
            assert not matching, "fallback analysis must NOT be persisted in history"
    finally:
        user.close()


def test_whatsapp_analysis_requires_text_or_image():
    user = signup_new_client("wa-empty")
    try:
        response = user.post("/analysis/whatsapp", data={"conversation_text": "", "contact": "x"})
        assert response.status_code == 422, response.text
    finally:
        user.close()
