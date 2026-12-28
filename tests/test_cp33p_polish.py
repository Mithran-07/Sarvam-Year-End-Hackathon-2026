"""Focused regression tests for CP33-P final polish fixes."""

from __future__ import annotations

import json
import math
from pathlib import Path

from streamlit.testing.v1 import AppTest

from conformaindic.app_service import run_synthetic_evaluation_dashboard
from conformaindic.governance.integrity import canonical_json_bytes, sha256_canonical
from conformaindic.private_demo.prism_request import worker_digest
from conformaindic.ui.observatory_views import _build_risk_coverage_chart

REPO_ROOT = Path(__file__).resolve().parents[1]
APP_PATH = str(REPO_ROOT / "src" / "conformaindic" / "app.py")


def _new_app() -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=25)
    at.run()
    assert not at.exception, f"Unexpected exception: {at.exception}"
    return at


def _get_download_button(at: AppTest, key: str):
    return next(
        (w for w in at.get("download_button") if key in getattr(w.proto, "id", "")),
        None,
    )


def test_fix1_sidebar_home_resets_unavailable_error_and_input_states() -> None:
    at = _new_app()

    # UNAVAILABLE -> sidebar Home resets to HOME
    at.text_input(key="cp30_composer_text").set_value("Book me a flight to Mumbai")
    at.button(key="cp30_understand_btn").click().run()
    assert at.session_state["cp30_ui_state"] == "UNAVAILABLE"
    at.button(key="nav_home").click().run()
    assert at.session_state["cp30_ui_state"] == "HOME"
    assert at.session_state["cp30_nav"] == "Home"

    # ERROR (empty submit) -> sidebar Home resets to HOME
    at.text_input(key="cp30_composer_text").set_value("")
    at.button(key="cp30_understand_btn").click().run()
    assert at.session_state["cp30_ui_state"] == "ERROR"
    at.button(key="nav_home").click().run()
    assert at.session_state["cp30_ui_state"] == "HOME"

    # INPUT (sample document draft) -> sidebar Home resets to HOME
    at.button(key="cp30_ex_doc").click().run()
    assert at.session_state["cp30_ui_state"] == "INPUT"
    at.button(key="nav_home").click().run()
    assert at.session_state["cp30_ui_state"] == "HOME"


def test_fix1_sidebar_home_preserves_clarification_and_result_roundtrip() -> None:
    at = _new_app()
    at.button(key="cp30_ex_ambiguous").click().run()
    assert at.session_state["cp30_ui_state"] == "CLARIFICATION_REQUIRED"

    # CLARIFICATION_REQUIRED survives Recent -> Home
    at.button(key="nav_recent").click().run()
    at.button(key="nav_home").click().run()
    assert at.session_state["cp30_ui_state"] == "CLARIFICATION_REQUIRED"

    # RESULT survives Recent -> Home
    at.radio(key="cp30_clarification_key").set_value("runner_up_only")
    at.button(key="cp30_confirm_clar_btn").click().run()
    assert at.session_state["cp30_ui_state"] == "RESULT"
    assert at.session_state["cp30_committed_clarification_key"] == "runner_up_only"

    at.button(key="nav_recent").click().run()
    at.button(key="nav_home").click().run()
    assert at.session_state["cp30_ui_state"] == "RESULT"
    assert at.session_state["cp30_committed_clarification_key"] == "runner_up_only"


def test_fix2_public_result_card_downloads_canonical_json_receipt() -> None:
    at = _new_app()
    at.button(key="cp30_ex_ambiguous").click().run()
    at.radio(key="cp30_clarification_key").set_value("runner_up_only")
    at.button(key="cp30_confirm_clar_btn").click().run()
    assert not at.exception

    dl = _get_download_button(at, "cp30_download_receipt_btn")
    assert dl is not None, "Expected cp30_download_receipt_btn on Result card"
    assert dl.proto.label == "Download receipt (JSON)"
    assert dl.proto.url.startswith("/media/") or dl.proto.id != ""

    # Read actual serialized JSON via AppTest / widget internals not exposing bytes:
    # Verify exact canonical JSON construction & filename pattern independently
    from conformaindic.app_service import run_workbench
    from conformaindic.ui.view_models import (
        build_cp30_resolution_receipt,
        classify_workbench_outcome,
    )

    wb = run_workbench(
        language_code="ta-IN",
        taxonomy_id=str(at.session_state["cp30_taxonomy_id"]),
        input_pathway="text",
        text_input=str(at.session_state["cp30_active_text"]),
        enable_translate=False,
    )
    outcome_kind = classify_workbench_outcome(wb)
    receipt = build_cp30_resolution_receipt(
        wb=wb,
        fixture_id=str(at.session_state["cp30_active_fixture_id"]),
        language_code="ta-IN",
        taxonomy_id=str(at.session_state["cp30_taxonomy_id"]),
        outcome_kind=outcome_kind,
        clarification_key="runner_up_only",
        clarification_label="Calendar / reminder only",
    )
    raw_bytes = canonical_json_bytes(receipt)
    parsed = json.loads(raw_bytes.decode("utf-8"))
    bound = {
        k: v
        for k, v in parsed.items()
        if k not in ("receipt_sha256", "disclaimer", "unsigned_hash_disclaimer")
    }
    assert parsed["receipt_sha256"] == sha256_canonical(bound)
    assert parsed["original_statistical_verdict"]["outcome"] == "REVIEW"
    assert parsed["original_statistical_verdict"]["approved_plan_sha256"] is None
    assert parsed["execution_authorization"]["can_execute_external_action"] is False
    assert parsed["human_clarification_selection"]["key"] == "runner_up_only"

    # Also verify optional reviewer note attaches cleanly without mutating REVIEW
    at.checkbox(key="cp30_reviewer_note_enabled").set_value(True).run()
    assert not at.exception
    dl_after = _get_download_button(at, "cp30_download_receipt_btn")
    assert dl_after is not None
    assert at.session_state["cp30_committed_clarification_key"] == "runner_up_only"


def test_fix3_risk_coverage_chart_has_finite_non_clipping_domains() -> None:
    sim = run_synthetic_evaluation_dashboard()
    all_pts = [pt for pts in sim["risk_coverage_curves"].values() for pt in pts]
    assert len(all_pts) == 224

    spec = _build_risk_coverage_chart(all_pts).to_dict()
    x_scale = spec["encoding"]["x"]["scale"]
    y_scale = spec["encoding"]["y"]["scale"]

    assert x_scale["clamp"] is False
    assert y_scale["clamp"] is False
    assert len(x_scale["domain"]) == 2
    assert len(y_scale["domain"]) == 2
    assert all(math.isfinite(v) for v in x_scale["domain"] + y_scale["domain"])

    cov_vals = [float(p["coverage"]) for p in all_pts]
    risk_vals = [float(p["selective_risk"]) for p in all_pts]
    assert x_scale["domain"][0] <= min(cov_vals)
    assert x_scale["domain"][1] >= max(cov_vals)
    assert y_scale["domain"][0] <= min(risk_vals)
    assert y_scale["domain"][1] >= max(risk_vals)

    # Empty data fallback also produces finite domains (no Infinity/-Infinity)
    empty_spec = _build_risk_coverage_chart([]).to_dict()
    for axis in ("x", "y"):
        dom = empty_spec["encoding"][axis]["scale"]["domain"]
        assert all(math.isfinite(v) for v in dom)
        assert dom[0] < dom[1]


def test_fix4_macos_canonical_temp_root_doc_and_worker_sha_preserved() -> None:
    doc_text = (REPO_ROOT / "docs" / "CP32-PRIVATE-PRISM-DEMO.md").read_text(encoding="utf-8")
    assert 'cd -P "$(mktemp -d)" && pwd' in doc_text
    assert "O_NOFOLLOW" in doc_text
    # On cp33-l-closure (post CP33-L-A integration), verify CP33-L worker digest is preserved unchanged
    assert worker_digest() == "22d194a1758dc29c3cfb403eaf1423029dc31bcc3287b47e73503e7097e99080"


def test_cp33p_judge_docs_and_positioning_present() -> None:
    tagline = "ConformaIndic — Stop confident AI mistakes before they become real-world actions."
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    evidence = (REPO_ROOT / "PRODUCT-EVIDENCE.md").read_text(encoding="utf-8")
    walkthrough = (REPO_ROOT / "docs" / "CP33-P-JUDGE-WALKTHROUGH.md").read_text(encoding="utf-8")
    usability = (REPO_ROOT / "docs" / "CP33-P-USABILITY-PROTOCOL.md").read_text(encoding="utf-8")

    for text in (readme, evidence, walkthrough, usability):
        assert tagline in text
    assert "APPROVED_DUBBING_MANIFEST_SHA256" in readme
    assert "APPROVED_VOICE_MANIFEST_SHA256" in readme
    assert "APPROVED_DUBBING_MANIFEST_SHA256" in evidence
    assert "APPROVED_VOICE_MANIFEST_SHA256" in evidence
    assert "NOT_EXECUTED" in usability
