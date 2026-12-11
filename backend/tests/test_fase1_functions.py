"""Fase 1, Partes B e D — funções novas, feedback e números do admin.

Each new function must: require its input, answer in the documented shape (real AI or the
clearly-labelled fallback) and never store what the user sent — only the essential result.
"""

import httpx
import pytest

from tests.conftest import API_URL, signup_new_client

ALLOWED_HISTORY_FIELDS = {"id", "user_id", "analysis_type", "contact", "diagnosis", "blind_spot", "next_action", "suggested_messages", "refinements", "created_at"}
FUNCTION_KEYS = {"whatsapp", "audio", "call", "review", "reactivate"}  # analyses with 👍/👎
ADMIN_FUNCTION_KEYS = FUNCTION_KEYS | {"breeze", "refine"}
BANNED = ("conseguiu ver a proposta", "alguma novidade", "só passando para", "fico no aguardo")


def _ogg(size: int = 2048) -> bytes:
    return b"OggS" + b"\x00" * (size - 4)


def _history_for(client: httpx.Client, analysis_type: str) -> list[dict]:
    return [item for item in client.get("/analyses").json() if item["analysis_type"] == analysis_type]


def _assert_minimal_history(entries: list[dict], *secrets: str) -> None:
    for entry in entries:
        assert set(entry.keys()) <= ALLOWED_HISTORY_FIELDS, entry.keys()
        for secret in secrets:
            assert secret not in str(entry)


# ------------------------------------------------------------------ Revisar antes de enviar


def test_review_requires_both_messages(authenticated_client: httpx.Client):
    assert authenticated_client.post("/analysis/review", data={"lead_message": "Quanto custa?"}).status_code == 422
    assert authenticated_client.post("/analysis/review", data={"draft_reply": "Custa 100"}).status_code == 422
    with httpx.Client(base_url=API_URL, timeout=30.0) as visitor:
        assert visitor.post("/analysis/review", data={"lead_message": "a", "draft_reply": "b"}).status_code == 401


def test_review_returns_risks_missing_and_improved_version(authenticated_client: httpx.Client):
    lead = "frase-unica-lead-tscheck: achei caro, vou pensar."
    draft = "frase-unica-rascunho-tscheck: ok, qualquer coisa me chama."
    response = authenticated_client.post("/analysis/review", data={"lead_message": lead, "draft_reply": draft})
    assert response.status_code == 200, response.text
    body = response.json()
    assert isinstance(body["risks"], list) and isinstance(body["missing"], list)
    assert body["verdict"] and body["improved_message"].strip() and body["recommendation"]
    entries = _history_for(authenticated_client, "review")
    if body["used_fallback"]:
        assert "indispon" in body["analyzed_by"].lower()
        assert entries == []  # fallbacks are never saved
    else:
        assert len(entries) == 1
        assert entries[0]["diagnosis"] == body["verdict"] and entries[0]["next_action"] == body["recommendation"]
    # neither the lead's message, the draft nor the improved version is stored
    _assert_minimal_history(entries, "frase-unica-lead-tscheck", "frase-unica-rascunho-tscheck", body["improved_message"])


# ------------------------------------------------------------------ Reativar lead que sumiu


def test_reactivate_requires_conversation(authenticated_client: httpx.Client):
    assert authenticated_client.post("/analysis/reactivate", data={"conversation_text": "   "}).status_code == 422


def test_reactivate_returns_three_distinct_human_follow_ups(authenticated_client: httpx.Client):
    conversation = "Vendedor: te mandei a proposta do plano anual.\nCliente: frase-unica-reativar-tscheck, vou ver com meu sócio."
    response = authenticated_client.post("/analysis/reactivate", data={"conversation_text": conversation, "contact": "tscheck-contato"})
    assert response.status_code == 200, response.text
    body = response.json()
    assert len(body["options"]) == 3
    assert len({option["tone"].lower() for option in body["options"]}) == 3
    assert len({option["message"] for option in body["options"]}) == 3
    for option in body["options"]:
        assert option["message"].strip()
        assert not any(banned in option["message"].lower() for banned in BANNED), option["message"]
    assert body["diagnosis"] and body["next_action"]
    entries = _history_for(authenticated_client, "reactivate")
    assert (entries == []) if body["used_fallback"] else (len(entries) == 1)
    _assert_minimal_history(entries, "frase-unica-reativar-tscheck", *[option["message"] for option in body["options"]])


# ------------------------------------------------------------------ Áudio do WhatsApp


def test_audio_requires_a_file_and_validates_it(authenticated_client: httpx.Client):
    assert authenticated_client.post("/analysis/audio", data={"contact": "x"}).status_code == 422
    not_audio = authenticated_client.post("/analysis/audio", files={"audio": ("nota.txt", b"texto" * 100, "text/plain")})
    assert not_audio.status_code == 415
    fake_ogg = authenticated_client.post("/analysis/audio", files={"audio": ("audio.ogg", b"NOPE" + b"\x00" * 2000, "audio/ogg")})
    assert fake_ogg.status_code == 422
    too_big = authenticated_client.post("/analysis/audio", files={"audio": ("audio.ogg", _ogg(4 * 1024 * 1024 + 2), "audio/ogg")})
    assert too_big.status_code == 413


@pytest.mark.parametrize(
    "filename,mime",
    [("PTT-20261111-WA0001.opus", "audio/ogg; codecs=opus"), ("audio.ogg", "audio/ogg"), ("WhatsApp Ptt.opus", "application/octet-stream"), ("audio.opus", "")],
)
def test_audio_accepts_whatsapp_voice_notes(authenticated_client: httpx.Client, filename: str, mime: str):
    response = authenticated_client.post("/analysis/audio", files={"audio": (filename, _ogg(), mime)}, data={"contact": "tscheck-audio"})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["summary"] and body["next_action"] and body["interest_level"] in ("alto", "médio", "baixo", "incerto")
    assert "transcript" not in body and "transcription" not in body  # the transcript is never returned or stored
    entries = _history_for(authenticated_client, "audio")
    _assert_minimal_history(entries, "OggS")
    if not body["used_fallback"]:
        assert entries and entries[0]["diagnosis"] == body["summary"]


def test_audio_accepts_mp3_and_m4a(authenticated_client: httpx.Client):
    mp3 = b"ID3" + b"\x00" * 2000
    m4a = b"\x00\x00\x00\x20ftypM4A " + b"\x00" * 2000
    assert authenticated_client.post("/analysis/audio", files={"audio": ("audio.mp3", mp3, "audio/mpeg")}).status_code == 200
    assert authenticated_client.post("/analysis/audio", files={"audio": ("audio.m4a", m4a, "audio/x-m4a")}).status_code == 200


def test_call_analysis_also_accepts_ogg_audio(authenticated_client: httpx.Client):
    response = authenticated_client.post("/analysis/call", files={"audio": ("ligacao.ogg", _ogg(), "audio/ogg")})
    assert response.status_code == 200, response.text


# ------------------------------------------------------------------ Feedback em todas as análises


@pytest.mark.parametrize("analysis_type", sorted(FUNCTION_KEYS))
def test_feedback_accepts_every_analysis_type(authenticated_client: httpx.Client, analysis_type: str):
    payload = {"analysis_id": f"tscheck-fb-{analysis_type}-0001", "analysis_type": analysis_type, "rating": "up", "comment": ""}
    assert authenticated_client.post("/feedback", json=payload).status_code == 200


def test_feedback_rejects_unknown_analysis_type(authenticated_client: httpx.Client):
    payload = {"analysis_id": "tscheck-fb-unknown-0001", "analysis_type": "outra-coisa", "rating": "up"}
    assert authenticated_client.post("/feedback", json=payload).status_code == 422


# ------------------------------------------------------------------ Admin: uso por função e por semana


def test_admin_sees_usage_and_approval_per_function_and_week(admin_client: httpx.Client):
    user = signup_new_client("fase1-stats")
    try:
        user_id = user.get("/auth/me").json()["id"]
        review = user.post("/analysis/review", data={"lead_message": "Tem desconto?", "draft_reply": "Não temos."}).json()
        user.post("/analysis/reactivate", data={"conversation_text": "Cliente: te respondo amanhã."})
        user.post("/analysis/audio", files={"audio": ("audio.ogg", _ogg(), "audio/ogg")})
        assert user.post("/feedback", json={"analysis_id": review["id"], "analysis_type": "review", "rating": "up"}).status_code == 200
        assert user.post("/feedback", json={"analysis_id": "tscheck-fake-reactivate-1", "analysis_type": "reactivate", "rating": "down"}).status_code == 200

        detail = admin_client.get(f"/admin/users/{user_id}")
        assert detail.status_code == 200, detail.text
        body = detail.json()
        functions = {item["key"]: item for item in body["functions"]}
        assert set(functions) == ADMIN_FUNCTION_KEYS
        assert functions["review"]["count"] == 1 and functions["reactivate"]["count"] == 1 and functions["audio"]["count"] == 1
        assert functions["whatsapp"]["count"] == 0 and functions["whatsapp"]["approval_rate"] is None
        assert functions["review"]["feedback_up"] == 1 and functions["review"]["approval_rate"] == 100
        assert functions["reactivate"]["feedback_down"] == 1 and functions["reactivate"]["approval_rate"] == 0
        assert len(body["weekly"]) == 8 and body["weekly"][-1]["count"] == 3
        assert body["user"]["last_seen_at"] is not None
        assert body["ai_success"] + body["ai_fallback"] == 3

        overview = admin_client.get("/admin/overview").json()
        assert {item["key"] for item in overview["functions"]} == ADMIN_FUNCTION_KEYS
        assert len(overview["weekly"]) == 8 and overview["weekly"][-1]["count"] >= 3
        totals = {item["key"]: item for item in overview["functions"]}
        assert totals["review"]["count"] >= 1 and totals["review"]["feedback_up"] >= 1
        # numbers only: no analysis content, messages or passwords anywhere in the admin answers
        for text in (detail.text if not body["shares_analyses"] else "", admin_client.get("/admin/overview").text):
            for forbidden in ("improved_message", "draft_reply", "lead_message", "transcript", "password_hash", "temporary_password", "Tem desconto?"):
                assert forbidden not in text
    finally:
        user.close()
