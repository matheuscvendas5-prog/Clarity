"""Criterion: Histórico privado e mínimo.

Only real analyses are stored, with type, contact, diagnosis, blind spot, next
action, date and the generated suggested messages — never the original
conversation/transcript, audio or screenshot. Each user only ever lists their
own history.
"""

from tests.conftest import signup_new_client

ALLOWED_HISTORY_FIELDS = {"id", "user_id", "analysis_type", "contact", "diagnosis", "blind_spot", "next_action", "suggested_messages", "refinements", "created_at"}


def test_history_only_stores_minimal_fields_and_is_private():
    owner = signup_new_client("hist-owner")
    other = signup_new_client("hist-other")
    try:
        conversation = "Cliente: Preciso pensar melhor sobre o valor da proposta antes de decidir."
        response = owner.post(
            "/analysis/whatsapp",
            data={"conversation_text": conversation, "contact": "tscheck-hist-contact"},
        )
        assert response.status_code == 200, response.text
        result = response.json()

        owner_history = owner.get("/analyses")
        assert owner_history.status_code == 200
        entries = owner_history.json()

        if result["used_fallback"] is False:
            matching = [item for item in entries if item.get("contact") == "tscheck-hist-contact"]
            assert matching, "expected the real analysis to be saved to history"
            entry = matching[0]
            for key in entry.keys():
                assert key in ALLOWED_HISTORY_FIELDS, f"unexpected persisted field: {key}"
            for forbidden in ("conversation_text", "transcript", "image", "audio", "suggested_script"):
                assert forbidden not in entry
            # The suggested messages are saved with the analysis, so the seller
            # can copy them days later instead of re-running the analysis.
            assert entry.get("suggested_messages") == result["suggested_messages"], (
                "expected the history entry to keep the analysis' suggested messages"
            )

            other_history = other.get("/analyses")
            assert other_history.status_code == 200
            other_ids = [item["id"] for item in other_history.json()]
            assert entry["id"] not in other_ids
        else:
            matching = [item for item in entries if item.get("contact") == "tscheck-hist-contact"]
            assert not matching, "fallback responses must not be persisted"
    finally:
        owner.close()
        other.close()
