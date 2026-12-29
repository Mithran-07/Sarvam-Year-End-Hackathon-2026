"""A synthetic terminology screen must never stand in for a different target."""
import pytest
from streamlit.testing.v1 import AppTest

from conformaindic.integrations.content_studio_workflow import (
    SAMPLE_DUBBED_FIXTURES, verify_dubbing_content_preservation,
)


@pytest.mark.parametrize("locale", ["ta-IN", "kn-IN", "hi-IN"])
def test_english_only_is_not_localized(locale):
    result = verify_dubbing_content_preservation(
        source_transcript="ConformaIndic",
        dubbed_text="ConformaIndic review no external action",
        target_lang=locale,
    )
    assert not result.passed
    assert not result.uncertainty_preserved and not result.safety_limitation_preserved


@pytest.mark.parametrize("locale", ["kn-IN", "hi-IN"])
def test_tamil_cannot_validate_other_targets(locale):
    assert not verify_dubbing_content_preservation(
        source_transcript="ConformaIndic",
        dubbed_text=SAMPLE_DUBBED_FIXTURES["valid_ta"]["text"],
        target_lang=locale,
    ).passed


def test_readiness_separates_plan_sample_and_original_result():
    app = AppTest.from_file("streamlit_app.py", default_timeout=30).run()
    app.button(key="nav_advanced").click().run()
    app.button(key="sidebar_nav_product_readiness").click().run()
    for locale in ("kn-IN", "hi-IN", "ta-IN"):
        app.selectbox(key="cp35_cs_lang").select(locale).run()
        assert not app.exception
        text = " ".join(str(x.value) for x in (*app.markdown, *app.caption, *app.info))
        assert "Original REST preservation check: FAILED" in text
        assert "publication = blocked" in text
        if locale == "ta-IN":
            assert "Sample markers matched" in text
            app.selectbox(key="cp35_cs_sample").select("cp33lc_defect").run()
            assert any("Sample preservation defect" in x.value for x in app.markdown)
        else:
            assert "No matching sample" in text
            assert "PASS (human review required)" not in text
            assert "Sample markers matched" not in text
