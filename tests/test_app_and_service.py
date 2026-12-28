"""Headless tests for app_service.py and Streamlit AppTest smoke test (zero network)."""

from __future__ import annotations

import inspect

import pytest
from streamlit.testing.v1 import AppTest

from conformaindic.app_service import (
    build_default_manifest_receipt,
    run_synthetic_evaluation_dashboard,
    run_tamper_verification_scenarios,
    run_workbench,
)
from conformaindic.data.taxonomy import TAXONOMY_ID_INTENTS_60
from conformaindic.governance import DecisionOutcome


def test_workbench_text_voice_doc_and_language_tiers():
    wb_kn = run_workbench(input_pathway="text", language_code="kn-IN", enable_bulbul_audio=True)
    assert wb_kn.decision.outcome == DecisionOutcome.REVIEW
    assert wb_kn.decision.is_certified_accept is False
    assert wb_kn.decision.execution_authorization.can_execute_external_action is False
    assert wb_kn.advisory_explanation is not None
    assert wb_kn.advisory_explanation.never_overrides_verdict is True
    assert wb_kn.speech is not None and wb_kn.speech.audio_bytes.startswith(b"RIFF")

    wb_voice = run_workbench(input_pathway="voice_fixture", language_code="ta-IN")
    assert wb_voice.transcript is not None

    wb_inj = run_workbench(input_pathway="document_injection_fixture", language_code="en-US")
    assert wb_inj.document is not None and len(wb_inj.document.injection_flags) >= 2
    assert wb_inj.decision.outcome == DecisionOutcome.REVIEW

    wb_tr = run_workbench(input_pathway="text", language_code="hi-IN", enable_translate=True)
    assert wb_tr.translation is not None
    assert "TRANSLATED_INPUT_NOT_CERTIFIED_UNDER_NATIVE_POLICY" in wb_tr.decision.reason_codes

    wb_od = run_workbench(
        input_pathway="text",
        language_code="od-IN",
        taxonomy_id=TAXONOMY_ID_INTENTS_60,
        reviewer_dictation_enabled=True,
    )
    assert wb_od.language_tier == "exploratory_application"
    assert wb_od.in_massive_1_1 is False
    assert wb_od.decision.outcome == DecisionOutcome.REVIEW
    assert wb_od.decision.is_certified_accept is False
    assert wb_od.reviewer_dictation_note is not None
    assert wb_od.reviewer_dictation_note.dictation.language_code == "or-IN"

    wb_fr = run_workbench(input_pathway="text", language_code="fr-FR")
    assert wb_fr.language_tier == "unsupported"
    assert "UNSUPPORTED_LANGUAGE" in wb_fr.decision.reason_codes
    assert wb_fr.decision.is_certified_accept is False


def test_token_factory_not_activatable_via_app_service_and_receipt_routing_only():
    sig = inspect.signature(run_workbench)
    assert "enable_secondary_model" not in sig.parameters
    with pytest.raises(TypeError):
        run_workbench(enable_secondary_model=True)  # type: ignore[call-arg]

    receipt = build_default_manifest_receipt()
    meta = receipt.get("metadata", {})
    assert meta.get("can_execute_external_action") is False
    assert "ROUTING_ONLY" in str(meta.get("execution_authorization", ""))


def test_tamper_scenarios_and_synthetic_dashboard():
    rows = run_tamper_verification_scenarios()
    assert len(rows) == 7
    assert rows[0]["passed"] is True
    assert rows[0]["integrity_status"] == "INTERNAL_CONSISTENCY_VERIFIED_ORIGIN_UNAUTHENTICATED"
    assert all(not r["passed"] for r in rows[1:])

    dash = run_synthetic_evaluation_dashboard()
    assert dash["evidence_tag"] == "SYNTHETIC"
    assert len(dash["baseline_rows"]) == 7
    assert len(dash["products"]) == 7
    product_ids = {p["product_id"] for p in dash["products"]}
    assert "token-factory" not in product_ids
    assert "dictate" in product_ids
    assert set(dash["risk_coverage_curves"].keys()) == {"en-US", "kn-IN", "ta-IN", "hi-IN"}
    assert len(dash["not_measured_live_metrics"]) >= 5
    assert all(m["status"] == "NOT MEASURED" for m in dash["not_measured_live_metrics"])


def test_streamlit_app_renders_without_exception():
    import pathlib

    app_path = str(pathlib.Path(__file__).resolve().parents[1] / "src" / "conformaindic" / "app.py")
    at = AppTest.from_file(app_path, default_timeout=30)
    at.run()
    assert not at.exception
    at.button(key="nav_advanced").click().run()
    assert not at.exception
    assert len(at.tabs) == 8
