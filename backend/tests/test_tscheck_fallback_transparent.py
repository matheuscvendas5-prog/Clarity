"""Criterion: Fallback transparente.

The contingency builders (_whatsapp_fallback / _call_fallback) must always return
used_fallback=True, source "Orientação local — IA indisponível", explicitly
general content, and must never be persisted to the analyses history collection
(only the real-AI code path calls _save_history / db.analyses.insert_one).
"""

import inspect

from routers.analysis import _whatsapp_fallback, _call_fallback, analyze_whatsapp, analyze_call


def test_whatsapp_fallback_builder_is_explicitly_generic_and_flagged():
    result = _whatsapp_fallback("tscheck-fallback-user", "tscheck-fallback-contact")
    assert result.used_fallback is True
    assert result.analyzed_by == "Orientação local — IA indisponível"
    assert "contingência" in result.diagnosis.lower() or "contingencia" in result.diagnosis.lower()
    assert result.contact == "tscheck-fallback-contact"
    assert result.suggested_messages, "fallback must still provide at least one generic message"


def test_call_fallback_builder_is_explicitly_generic_and_flagged():
    result = _call_fallback("tscheck-fallback-user", "tscheck-fallback-contact")
    assert result.used_fallback is True
    assert result.analyzed_by == "Orientação local — IA indisponível"
    assert "contingência" in result.diagnosis.lower() or "contingencia" in result.diagnosis.lower()
    assert result.contact == "tscheck-fallback-contact"
    assert result.suggested_script


def test_fallback_path_never_calls_save_history():
    """The fallback branch in each endpoint must return _*_fallback(...) directly,
    never routing through _save_history (which is the only function that writes to
    db.analyses). We assert this structurally from the source of each endpoint."""
    whatsapp_src = inspect.getsource(analyze_whatsapp)
    call_src = inspect.getsource(analyze_call)

    # Locate the except-block (fallback) portion of each endpoint and make sure
    # _save_history is not called there.
    for src, fallback_call in ((whatsapp_src, "_whatsapp_fallback"), (call_src, "_call_fallback")):
        except_index = src.rindex("except Exception")
        fallback_branch = src[except_index:]
        assert fallback_call in fallback_branch
        assert "_save_history" not in fallback_branch
