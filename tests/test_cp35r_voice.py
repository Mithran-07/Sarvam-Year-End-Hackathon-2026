import pytest
from streamlit.testing.v1 import AppTest

from conformaindic.integrations import voice_agent_bridge as voice


@pytest.mark.parametrize("code", ["fr-FR", "hi-IN", "ta-XX", "", "kn-unknown"])
def test_unsupported_voice_language(code):
    with pytest.raises(ValueError):
        voice.normalize_voice_locale(code)


@pytest.mark.parametrize("text", ["धन्यवाद", "Thank you धन्यवाद", "123", ""])
def test_english_closing_needs_english(text):
    with pytest.raises(voice.VoiceLanguageConsistencyError):
        voice.enforce_localized_closing("en-IN", text)


@pytest.mark.parametrize("key", [None, "unknown", ""])
def test_unresolved_selection(key):
    response = voice.run_voice_clarification_session(language_code="ta-IN", choice_key=key)
    assert response.selected_choice_key is None
    assert response.view.user_response is None
    assert response.view.selection_origin == "none"
    assert not response.closing_verified and not response.closing and not response.acknowledgment
    assert not response.external_execution and not response.can_override_decision


def test_no_default_choice_or_misleading_audio():
    app = AppTest.from_file("streamlit_app.py", default_timeout=30).run()
    app.button(key="cp30_ex_clear").click().run()
    assert "tone" in app.checkbox(key="cp30_enable_audio").label.lower()
    app.button(key="nav_advanced").click().run()
    choice = app.selectbox(key="cp35_va_choice_kn-IN_ambiguous_clarification")
    assert choice.value is None
    text = " ".join(str(x.value) for x in (*app.markdown, *app.info))
    assert "Awaiting simulated choice" in text
    choice.select("set_alarm").run()
    assert any("Simulated acknowledgment" in x.value for x in app.markdown)
