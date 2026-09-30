"""Criterion: Fallback, uploads e abuso.

Invalid image/audio formats or oversized payloads are rejected with a 4xx before
any AI call is attempted (fast, no Gemini latency). Fallback responses (when the
AI genuinely fails) are explicitly marked used_fallback=true / "sem IA" and are
never persisted to history — covered by the whatsapp/call real-AI test files.
"""

import io

from tests.conftest import signup_new_client


def test_whatsapp_rejects_invalid_image_type_before_ai_call():
    user = signup_new_client("abuse-wa")
    try:
        fake_file = ("not-an-image.txt", io.BytesIO(b"just some plain text, not an image"), "text/plain")
        response = user.post(
            "/analysis/whatsapp",
            data={"conversation_text": "", "contact": "tscheck-abuse"},
            files={"image": fake_file},
        )
        assert response.status_code == 415, response.text
    finally:
        user.close()


def test_whatsapp_rejects_image_with_wrong_signature_despite_correct_mimetype():
    user = signup_new_client("abuse-wa-sig")
    try:
        # Claims to be a PNG but the bytes are not a valid PNG signature.
        fake_png = ("fake.png", io.BytesIO(b"NOT_A_REAL_PNG" * 20), "image/png")
        response = user.post(
            "/analysis/whatsapp",
            data={"conversation_text": "", "contact": "tscheck-abuse"},
            files={"image": fake_png},
        )
        assert response.status_code == 422, response.text
    finally:
        user.close()


def test_call_rejects_invalid_audio_type_before_ai_call():
    user = signup_new_client("abuse-call")
    try:
        fake_file = ("not-audio.txt", io.BytesIO(b"just some plain text, not audio"), "text/plain")
        response = user.post(
            "/analysis/call",
            data={"transcript": "", "contact": "tscheck-abuse"},
            files={"audio": fake_file},
        )
        assert response.status_code == 415, response.text
    finally:
        user.close()


def test_whatsapp_text_over_limit_rejected():
    user = signup_new_client("abuse-textlen")
    try:
        too_long = "a" * 20_001
        response = user.post(
            "/analysis/whatsapp",
            data={"conversation_text": too_long, "contact": "tscheck-abuse"},
        )
        assert response.status_code == 413, response.text
    finally:
        user.close()
