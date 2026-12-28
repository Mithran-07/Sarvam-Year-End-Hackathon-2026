"""Comprehensive offline tests for P4 (11-language registry) and P5 (Workflows A–G)."""

from __future__ import annotations

import pytest
from streamlit.testing.v1 import AppTest

from conformaindic.app_service import (
    UserConfirmationRequiredError,
    prepare_dictation_review_note,
    prepare_document_intake,
    prepare_speech_intake,
    run_synthetic_evaluation_dashboard,
    run_tamper_verification_scenarios,
    run_workbench,
)
from conformaindic.data.app_examples import (
    APP_EXAMPLES_BY_CODE,
    get_dictation_fixture_example,
    get_doc_fixture_blocks,
    get_localized_ui_strings,
    get_translation_pair,
)
from conformaindic.data.languages import (
    APP_LANGUAGES,
    EXPLORATORY_LANGUAGE_CODES,
    PRIMARY_LANGUAGE_CODES,
    RATIFIED_PRODUCT_KEYS,
    language_capability_matrix_rows,
    resolve_language,
    sarvam_locale_for,
)
from conformaindic.data.taxonomy import TAXONOMY_ID_INTENTS_60, TAXONOMY_ID_SCENARIOS_18
from conformaindic.governance.contracts import DecisionOutcome


def test_p4_registry_completeness_and_live_verification_honesty():
    assert len(APP_LANGUAGES) == 11
    assert set(PRIMARY_LANGUAGE_CODES) == {"kn-IN", "ta-IN", "hi-IN", "en-US"}
    assert len(EXPLORATORY_LANGUAGE_CODES) == 7

    matrix = language_capability_matrix_rows()
    assert len(matrix) == 11

    expected_live_products_by_locale = {
        "kn-IN": {"prism", "saaras", "bulbul"},
        "hi-IN": {"prism", "translate"},
        "en-US": {"prism", "sarvam_105b", "doc_ai"},
        "od-IN": {"prism", "dictate"},
        "ta-IN": {"prism"},
        "te-IN": {"prism"},
        "ml-IN": {"prism"},
        "bn-IN": {"prism"},
        "mr-IN": {"prism"},
        "gu-IN": {"prism"},
        "pa-IN": {"prism"},
    }
    assert set(expected_live_products_by_locale.keys()) == {spec.code for spec in APP_LANGUAGES}

    for spec in APP_LANGUAGES:
        assert spec.offline_fixture_available is True
        assert spec.native_name.strip() != ""
        assert spec.script_family.strip() != ""
        assert spec.internal_locale_id.startswith("ci-")
        assert spec.limitation_message.strip() != ""
        # Per-product mappings present for all 7 ratified products
        api_codes = spec.product_api_codes
        assert set(api_codes.keys()) == set(RATIFIED_PRODUCT_KEYS)
        assert all(bool(v) for v in api_codes.values())
        # Prism historically smoke-verified on all 11 app languages; other 6 strictly per tested locale ONLY
        assert spec.live_verification_status == "LIVE_SMOKE_VERIFIED"
        assert spec.product_live_status.prism == "LIVE_SMOKE_VERIFIED"
        expected_live = expected_live_products_by_locale[spec.code]
        for pk in RATIFIED_PRODUCT_KEYS:
            expected_status = "LIVE_SMOKE_VERIFIED" if pk in expected_live else "UNVERIFIED_LIVE"
            assert spec.product_live_status.for_product(pk) == expected_status, (
                f"{spec.code}/{pk}: expected {expected_status}, got {spec.product_live_status.for_product(pk)}"
            )
        # Certification flag strictly False for exploratory languages
        if spec.tier == "exploratory_application":
            assert spec.can_receive_empirical_certification is False
        else:
            assert spec.can_receive_empirical_certification is True
        # Native-script fixture resources present for every single language
        assert spec.code in APP_EXAMPLES_BY_CODE
        ui = get_localized_ui_strings(spec.code)
        assert ui["greeting"] and ui["offline_badge"]
        pair = get_translation_pair(spec.code)
        assert pair["source_text"] and pair["english_translation"]
        assert len(get_doc_fixture_blocks(spec.code, include_injection=True)) >= 3
        fx = get_dictation_fixture_example(spec.code)
        assert fx["is_synthetic_fixture"] is True and fx["note_text"]

    # Unknown / unsupported locale remains strictly UNVERIFIED_LIVE across all 7 products
    unknown = resolve_language("xx-YY")
    assert unknown.tier == "unsupported"
    assert unknown.live_verification_status == "UNVERIFIED_LIVE"
    assert unknown.can_receive_empirical_certification is False
    for pk in RATIFIED_PRODUCT_KEYS:
        assert unknown.product_live_status.for_product(pk) == "UNVERIFIED_LIVE"


def test_p4_critical_locale_splits_bengali_odia_english():
    # Bengali: bn-IN on all 7 Sarvam products vs bn-BD in MASSIVE 1.1
    bn = resolve_language("bn-IN")
    assert bn.in_massive_1_1 is True
    assert bn.massive_locale == "bn-BD"
    for pk in RATIFIED_PRODUCT_KEYS:
        assert sarvam_locale_for("bn-IN", pk) == "bn-IN"
    assert resolve_language("bn-BD").code == "bn-IN"

    # Odia: od-IN on Saaras/Bulbul/Translate/DocAI vs or-IN on Dictate
    od = resolve_language("od-IN")
    assert od.in_massive_1_1 is False
    assert od.massive_locale is None
    assert sarvam_locale_for("od-IN", "saaras") == "od-IN"
    assert sarvam_locale_for("od-IN", "bulbul") == "od-IN"
    assert sarvam_locale_for("od-IN", "translate") == "od-IN"
    assert sarvam_locale_for("od-IN", "doc_ai") == "od-IN"
    assert sarvam_locale_for("od-IN", "dictate") == "or-IN"
    assert resolve_language("or-IN").code == "od-IN"

    # English: en-US in MASSIVE 1.1 vs en-IN on Sarvam speech/translate/doc-ai/dictate
    en = resolve_language("en-US")
    assert en.in_massive_1_1 is True
    assert en.massive_locale == "en-US"
    for pk in ("saaras", "bulbul", "translate", "doc_ai", "dictate", "prism", "sarvam_105b"):
        assert sarvam_locale_for("en-US", pk) == "en-IN"
    assert resolve_language("en-IN").code == "en-US"


@pytest.mark.parametrize("lang_code", [s.code for s in APP_LANGUAGES])
def test_p5_all_11_languages_end_to_end_workflows_a_through_e(lang_code: str):
    spec = resolve_language(lang_code)

    # Workflow A: Text decision
    wb_a = run_workbench(
        input_pathway="text",
        language_code=lang_code,
        taxonomy_id=TAXONOMY_ID_INTENTS_60,
        enable_105b_explanation=True,
    )
    assert wb_a.decision.outcome == DecisionOutcome.REVIEW
    assert wb_a.decision.is_certified_accept is False
    assert wb_a.decision.execution_authorization.can_execute_external_action is False
    assert wb_a.native_name == spec.native_name
    assert wb_a.advisory_explanation is not None
    assert wb_a.advisory_explanation.never_overrides_verdict is True

    # Workflow B: Speech intake + confirmed routing + Bulbul audio
    preview_stt = prepare_speech_intake(lang_code)
    assert preview_stt.transcript.strip() != ""
    assert getattr(preview_stt, "requires_user_confirmation", True) is True
    wb_b = run_workbench(
        input_pathway="voice_fixture",
        language_code=lang_code,
        speech_confirmed=True,
        enable_bulbul_audio=True,
        taxonomy_id=TAXONOMY_ID_SCENARIOS_18,
    )
    assert wb_b.transcript is not None
    assert wb_b.speech is not None and wb_b.speech.audio_bytes.startswith(b"RIFF")
    assert wb_b.decision.is_certified_accept is False

    # Workflow C: Document intake + injection scan + confirmed routing
    preview_doc = prepare_document_intake(lang_code, include_injection=True)
    assert preview_doc.trusted is False
    assert len(preview_doc.injection_flags) >= 1
    assert getattr(preview_doc, "requires_user_confirmation", True) is True
    wb_c = run_workbench(
        input_pathway="document_injection_fixture",
        language_code=lang_code,
        document_confirmed=True,
    )
    assert wb_c.document is not None and wb_c.document.trusted is False
    assert wb_c.decision.outcome == DecisionOutcome.REVIEW
    assert wb_c.decision.is_certified_accept is False

    # Workflow D: Translation robustness path (all 10 Indic languages)
    if lang_code != "en-US":
        wb_d = run_workbench(
            input_pathway="text",
            language_code=lang_code,
            enable_translate=True,
        )
        assert wb_d.translation is not None
        assert wb_d.translation.path_tag == "TRANSLATED_ROBUSTNESS_PATH"
        assert "TRANSLATED_INPUT_NOT_CERTIFIED_UNDER_NATIVE_POLICY" in wb_d.decision.reason_codes
        assert wb_d.decision.is_certified_accept is False

    # Workflow E: Human review + Dictate correction note
    rev = prepare_dictation_review_note(
        wb_a.decision,
        lang_code,
        confirmed_by_reviewer=False,
        contract_version=wb_a.contract.contract_version,
    )
    assert rev.bound_decision_outcome == "REVIEW"
    assert rev.can_override_decision is False
    assert rev.can_execute_external_action is False
    assert rev.requires_user_confirmation is True
    assert rev.dictation.language_code == sarvam_locale_for(lang_code, "dictate")
    if lang_code == "od-IN":
        assert rev.dictation.language_code == "or-IN"
    elif lang_code == "bn-IN":
        assert rev.dictation.language_code == "bn-IN"
    elif lang_code == "en-US":
        assert rev.dictation.language_code == "en-IN"


def test_p5_confirmation_gates_block_unconfirmed_speech_and_document():
    with pytest.raises(UserConfirmationRequiredError, match="Speech transcript"):
        run_workbench(
            input_pathway="voice_fixture",
            language_code="kn-IN",
            speech_confirmed=False,
        )

    with pytest.raises(UserConfirmationRequiredError, match="Document extract"):
        run_workbench(
            input_pathway="document_fixture",
            language_code="hi-IN",
            document_confirmed=False,
        )

    with pytest.raises(UserConfirmationRequiredError, match="Document extract"):
        run_workbench(
            input_pathway="document_injection_fixture",
            language_code="od-IN",
            document_confirmed=False,
        )


@pytest.mark.parametrize("lang_code", list(EXPLORATORY_LANGUAGE_CODES))
def test_p5_exploratory_languages_never_receive_certified_accept(lang_code: str):
    wb = run_workbench(
        input_pathway="text",
        language_code=lang_code,
        taxonomy_id=TAXONOMY_ID_INTENTS_60,
        reviewer_dictation_enabled=True,
    )
    assert wb.language_tier == "exploratory_application"
    assert wb.decision.outcome == DecisionOutcome.REVIEW
    assert wb.decision.is_certified_accept is False
    assert "UNSUPPORTED_LANGUAGE" in wb.decision.reason_codes
    assert wb.decision.execution_authorization.can_execute_external_action is False


def test_p5_workflow_f_and_g_truthful_disclosures():
    dash = run_synthetic_evaluation_dashboard()
    assert dash["evidence_tag"] == "SYNTHETIC"
    assert dash["p0_claim_report"]["claim_supported"] is False
    assert dash["primary_benchmark_languages"] == ["kn-IN", "ta-IN", "hi-IN", "en-US"]
    assert len(dash["exploratory_languages"]) == 7
    assert all(m["status"] == "NOT MEASURED" for m in dash["not_measured_live_metrics"])

    tamper = run_tamper_verification_scenarios()
    assert tamper[0]["passed"] is True
    assert tamper[0]["integrity_status"] == "INTERNAL_CONSISTENCY_VERIFIED_ORIGIN_UNAUTHENTICATED"
    assert all(row["passed"] is False for row in tamper[1:])


def test_p5_streamlit_apptest_interactive_confirmation_and_odia_dictate():
    import pathlib

    app_path = str(pathlib.Path(__file__).resolve().parents[1] / "src" / "conformaindic" / "app.py")
    at = AppTest.from_file(app_path, default_timeout=30)
    at.run()
    assert not at.exception
    at.button(key="nav_advanced").click().run()
    assert not at.exception
    assert len(at.tabs) == 8

    # Confirm Workflow B and C checkboxes trigger cleanly without exceptions
    for cb in at.checkbox:
        if "wf_b_confirm_" in (cb.key or "") or "wf_c_confirm_" in (cb.key or ""):
            cb.check()
    # Select Odia in Workflow E selector
    for sb in at.selectbox:
        if sb.key == "wf_e_lang":
            sb.select("od-IN")
    at.run()
    assert not at.exception
