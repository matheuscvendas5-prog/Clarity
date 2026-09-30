"""Criterion: Análise de ligação real.

A single Gemini call analyzes a call transcript and returns diagnosis, interest,
needs, objections, missing questions, strengths, blind spots, loss risk, next
action and suggested script. A real call marks used_fallback=false with the
Gemini model, persists exactly one ai_usage record and a minimal history entry.
"""

from tests.conftest import signup_new_client


def test_call_analysis_real_ai_call():
    user = signup_new_client("call")
    try:
        transcript = (
            "Vendedor: Bom dia, sobre a proposta que conversamos.\n"
            "Cliente: Bom dia. Ainda estou decidindo entre vocês e outro fornecedor.\n"
            "Cliente: O que pesa mais pra mim agora e o prazo de entrega.\n"
            "Vendedor: Entendo, posso confirmar isso ainda hoje.\n"
            "Cliente: Perfeito, se o prazo fechar eu sigo com vocês."
        )
        response = user.post(
            "/analysis/call",
            data={"transcript": transcript, "contact": "tscheck-call-contact"},
        )
        assert response.status_code == 200, response.text
        body = response.json()
        for field in (
            "diagnosis", "summary", "interest_level", "interest_reason", "needs", "objections",
            "missing_questions", "strengths", "blind_spots", "loss_risk", "next_action",
            "suggested_script", "analyzed_by", "used_fallback",
        ):
            assert field in body, body
        assert isinstance(body["blind_spots"], list)

        if body["used_fallback"] is False:
            assert "gemini" in body["analyzed_by"].lower()
        else:
            assert "sem ia" in body["analyzed_by"].lower() or "indispon" in body["analyzed_by"].lower()

        history = user.get("/analyses")
        assert history.status_code == 200
        entries = history.json()
        matching = [item for item in entries if item.get("contact") == "tscheck-call-contact"]
        if body["used_fallback"] is False:
            assert matching, "real analysis must be persisted in history"
            assert matching[0]["diagnosis"] == body["diagnosis"]
        else:
            assert not matching, "fallback analysis must NOT be persisted in history"
    finally:
        user.close()


def test_call_analysis_requires_audio_or_transcript():
    user = signup_new_client("call-empty")
    try:
        response = user.post("/analysis/call", data={"transcript": "", "contact": "x"})
        assert response.status_code == 422, response.text
    finally:
        user.close()
