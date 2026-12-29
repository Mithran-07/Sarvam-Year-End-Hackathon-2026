import pytest
from streamlit.testing.v1 import AppTest

from conformaindic import app_service
from conformaindic.data.app_examples import get_curated_fixture_examples


@pytest.mark.parametrize("args", [
    {"text_input": "unseen request", "enable_translate": True},
    {"text_input": "unseen request", "input_pathway": "voice_fixture"},
    {"text_input": "unknown document", "input_pathway": "document_fixture"},
    {"language_code": "fr-FR"},
    {"fixture_id": "missing"},
    {"text_input": "  "},
    {"uploaded_audio_bytes": b"RIFF", "input_pathway": "voice_fixture"},
    {"uploaded_doc_bytes": b"PDF", "input_pathway": "document_fixture"},
    *[
        {"uploaded_doc_bytes": b"%PDF synthetic", "uploaded_doc_filename": filename,
         "text_input": get_curated_fixture_examples("ta-IN")[0].utterance,
         "language_code": "ta-IN", "input_pathway": "document_fixture"}
        for filename in ("test.pdf", None, "fake.txt")
    ],
    {"fixture_id": "kn-IN-high-ptop-03", "text_input": "unseen request"},
    {"text_input": "unseen request", "use_cached_day1_live": True},
])
def test_no_record_for_unsupported_input(args):
    with pytest.raises(ValueError, match="UNAVAILABLE"):
        app_service.run_workbench(**args)


def test_no_unrelated_advanced_score():
    app = AppTest.from_string("""
import streamlit as st
from conformaindic.ui.workbench_views import render_workflow_a
st.session_state["wf_a_text_kn-IN"] = "unmatched text"
render_workflow_a("massive-1.1-scenarios-18")
""").run()
    assert not app.exception
    text = " ".join(str(x.value) for x in (*app.markdown, *app.warning, *app.info))
    assert "UNAVAILABLE" in text
    assert "Raw Top Probability" not in text and "Top Intent" not in text
    assert not app.json and not app.expander


def test_unmatched_home_has_no_receipt_or_history():
    app = AppTest.from_file("streamlit_app.py", default_timeout=30).run()
    app.text_input(key="cp30_composer_text").set_value("unseen input").run()
    app.button(key="cp30_understand_btn").click().run()
    assert app.session_state["cp30_ui_state"] == "UNAVAILABLE"
    assert not app.json and not app.session_state["cp30_recent_requests"]


def test_receipt_rejects_mismatched_locale_and_fixture():
    from conformaindic.ui.view_models import build_cp30_resolution_receipt

    wb = app_service.run_workbench(language_code="ta-IN")
    for locale, fixture in (("fr-FR", wb.fixture_id), ("ta-IN", "unknown")):
        with pytest.raises(ValueError, match="UNAVAILABLE"):
            build_cp30_resolution_receipt(
                wb=wb, language_code=locale, taxonomy_id=wb.taxonomy_id, fixture_id=fixture,
                outcome_kind="CLEAR_BUT_UNCERTIFIED", clarification_key=None, clarification_label=None,
            )
