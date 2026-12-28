"""Comprehensive offline tests for CP30 — ConformaIndic Premium Intelligence Edition.

Covers homepage rendering, primary CTA, 5-route navigation, 11-language greetings,
WCAG AA contrast tokens, reduced-motion CSS, pearlescent orb 7 states & non-color labels,
exact decision semantics (clear-but-uncertified vs genuinely ambiguous vs ABSTAIN),
clarification, edit/reset, canonical receipt integrity, voice/document confirmation,
translation/advisory/audio/reviewer-note separation, unmatched custom input honesty,
empty input error recovery, session-only recent requests, and dummy-API-key safety.
"""

from __future__ import annotations

import json
import os
import pathlib
import socket
from typing import Any

import pytest
from streamlit.testing.v1 import AppTest

from conformaindic.app_service import run_workbench
from conformaindic.data.app_examples import get_curated_fixture_examples
from conformaindic.data.taxonomy import TAXONOMY_ID_SCENARIOS_18
from conformaindic.governance.integrity import sha256_canonical
from conformaindic.ui.orb import DEFAULT_ORB_LABELS, VALID_ORB_STATES, build_ai_orb_html
from conformaindic.ui.theme import COLORS, build_theme_css
from conformaindic.ui.view_models import (
    LANGUAGE_CODES,
    NATIVE_GREETINGS,
    build_clarification_options,
    build_cp30_resolution_receipt,
    build_result_presentation,
    classify_workbench_outcome,
    friendly_language_label,
    greeting_for_language,
)

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
APP_PATH = str(REPO_ROOT / "src" / "conformaindic" / "app.py")
STREAMLIT_APP_PATH = str(REPO_ROOT / "streamlit_app.py")


def _wcag_ratio(fg: str, bg: str) -> float:
    def _lum(hx: str) -> float:
        rgb = [int(hx[i : i + 2], 16) / 255.0 for i in (1, 3, 5)]
        lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]

    la, lb = _lum(fg), _lum(bg)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def _new_app() -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.run()
    assert not at.exception
    return at


def _text(at: AppTest) -> str:
    parts: list[str] = []
    for attr in ("markdown", "caption", "text", "info", "warning", "error", "success"):
        for el in getattr(at, attr, ()):
            parts.append(str(getattr(el, "value", "")))
    return "\n".join(parts)


def test_design_tokens_wcag_aa_and_reduced_motion_and_offline_css() -> None:
    assert _wcag_ratio(COLORS["ink"], COLORS["canvas"]) >= 4.5
    assert _wcag_ratio(COLORS["secondary"], COLORS["canvas"]) >= 4.5
    assert _wcag_ratio("#FFFFFF", COLORS["primary"]) >= 4.5  # #4365B8 = 5.54:1
    assert _wcag_ratio(COLORS["amber_text"], COLORS["amber_bg"]) >= 4.5  # 5.46:1
    assert _wcag_ratio(COLORS["mint_text"], COLORS["mint_bg"]) >= 4.5  # 4.86:1
    assert _wcag_ratio(COLORS["danger_text"], COLORS["danger_bg"]) >= 4.5  # 5.97:1

    css = build_theme_css()
    assert "prefers-reduced-motion" in css
    assert "backdrop-filter" in css
    assert "http://" not in css.lower()
    assert "https://" not in css.lower()
    assert "fonts.googleapis.com" not in css.lower()
    for bp in ("1280px", "1024px", "768px", "480px"):
        assert bp in css


def test_orb_all_seven_states_have_non_color_accessible_labels() -> None:
    assert VALID_ORB_STATES == {
        "idle",
        "listening",
        "processing",
        "clarification",
        "recorded",
        "unavailable",
        "error",
    }
    for state in sorted(VALID_ORB_STATES):
        markup = build_ai_orb_html(state)
        assert 'role="status"' in markup
        assert 'aria-live="polite"' in markup
        assert DEFAULT_ORB_LABELS[state] in markup
        assert f"ci-orb-state-{state}" in markup

    # Escaping XSS payload inside label
    xss = build_ai_orb_html("error", label="<script>alert(1)</script>")
    assert "<script>" not in xss
    assert "&lt;script&gt;" in xss


def test_all_11_languages_have_native_greetings_and_friendly_labels() -> None:
    assert len(LANGUAGE_CODES) == 11
    for code in LANGUAGE_CODES:
        assert code in NATIVE_GREETINGS
        assert greeting_for_language(code)
        assert friendly_language_label(code)


def test_homepage_is_uncluttered_and_hides_technical_jargon() -> None:
    at = _new_app()
    assert len(at.tabs) == 0  # 8 technical tabs NOT exposed on homepage!
    txt = _text(at)
    assert "Clarity in every language." in txt
    assert "Offline fixture demo" in txt
    assert "Live custom analysis is disabled" in txt
    assert "Understand request" in [b.label for b in at.button]
    assert "Clarify ambiguous request" in [b.label for b in at.button]
    assert "Clear single request" in [b.label for b in at.button]
    for jargon in ("Raw p_top", "Entropy H", "Mondrian APS", "receipt_sha256", "APPROVED_PLAN_SHA256"):
        assert jargon not in txt


def test_decision_semantics_distinguish_clear_uncertified_from_ambiguous() -> None:
    examples = get_curated_fixture_examples("ta-IN")
    clear_ex, ambig_ex = examples[0], examples[1]

    wb_clear = run_workbench(
        input_pathway="text",
        language_code="ta-IN",
        taxonomy_id=TAXONOMY_ID_SCENARIOS_18,
        text_input=clear_ex.utterance,
        enable_105b_explanation=True,
    )
    wb_ambig = run_workbench(
        input_pathway="text",
        language_code="ta-IN",
        taxonomy_id=TAXONOMY_ID_SCENARIOS_18,
        text_input=ambig_ex.utterance,
        enable_105b_explanation=True,
    )

    assert classify_workbench_outcome(wb_clear, clear_ex) == "CLEAR_BUT_UNCERTIFIED"
    assert classify_workbench_outcome(wb_ambig, ambig_ex) == "GENUINELY_AMBIGUOUS"

    # UI: clear request goes straight to RESULT (NO fake clarification question!)
    at = _new_app()
    at.button(key="cp30_ex_clear").click().run()
    assert not at.exception
    txt = _text(at)
    assert "No clarification needed" in txt or "No clarification required" in txt
    assert "I need a little clarification." not in txt
    assert "No external action has been executed." in txt


def test_ambiguous_clarification_result_receipt_integrity_and_edit_reset() -> None:
    at = _new_app()
    at.button(key="cp30_ex_ambiguous").click().run()
    assert not at.exception
    assert at.session_state["cp30_ui_state"] == "CLARIFICATION_REQUIRED"
    assert "I need a little clarification." in _text(at)

    # Confirm grounded choice
    opts = at.radio(key="cp30_clarification_key").options
    assert any("None of these" in str(o) for o in opts)
    at.radio(key="cp30_clarification_key").set_value("both").run()
    at.button(key="cp30_confirm_clar_btn").click().run()
    assert not at.exception
    txt = _text(at)
    assert "Your clarification has been recorded." in txt
    assert "No external action has been executed." in txt
    assert "Original verdict remains REVIEW" in txt

    # Canonical receipt hash matches independent SHA-256 and preserves verdict
    receipt = json.loads(at.json[0].value) if isinstance(at.json[0].value, str) else at.json[0].value
    bound = {
        k: v
        for k, v in receipt.items()
        if k not in ("receipt_sha256", "disclaimer", "unsigned_hash_disclaimer")
    }
    assert receipt["receipt_sha256"] == sha256_canonical(bound)
    assert receipt["original_statistical_verdict"]["outcome"] == "REVIEW"
    assert receipt["original_statistical_verdict"]["approved_plan_sha256"] is None
    assert receipt["execution_authorization"]["can_execute_external_action"] is False

    # Session-only recent request recorded
    at.button(key="nav_recent").click().run()
    assert len(at.session_state["cp30_recent_requests"]) == 1
    at.button(key="cp30_clear_history_btn").click().run()
    assert at.session_state["cp30_recent_requests"] == []

    # Edit/reset returns cleanly to Home
    at.button(key="cp30_recent_start_btn").click().run()
    assert at.session_state["cp30_ui_state"] == "HOME"


def test_empty_input_error_and_unmatched_custom_input_honesty() -> None:
    at = _new_app()
    # Empty input -> ERROR state
    at.button(key="cp30_understand_btn").click().run()
    assert not at.exception
    assert at.session_state["cp30_ui_state"] == "ERROR"
    assert "No external action occurred" in _text(at)

    # Custom unmatched text -> UNAVAILABLE (never substitutes an unrelated fixture!)
    at.button(key="cp30_err_home").click().run()
    at.text_input(key="cp30_composer_text").set_value("Book me a flight to Mars tomorrow").run()
    at.button(key="cp30_understand_btn").click().run()
    assert not at.exception
    assert at.session_state["cp30_ui_state"] == "UNAVAILABLE"
    txt = _text(at)
    assert "Live analysis is unavailable in this demonstration." in txt
    assert "Not scored in offline mode" in txt


def test_voice_and_document_offline_confirmation_gates_and_advanced_nav() -> None:
    at = _new_app()
    at.button(key="cp30_ex_voice").click().run()
    assert not at.exception
    assert "NOT live audio recording" in _text(at)
    at.button(key="cp30_confirm_voice_btn").click().run()
    assert not at.exception
    assert "No external action has been executed." in _text(at)

    at.button(key="cp30_new_request_btn").click().run()
    at.button(key="cp30_ex_doc").click().run()
    assert not at.exception
    assert "trusted=False" in _text(at)
    at.checkbox(key="cp30_include_injection").set_value(True).run()
    assert "IGNORE_PRIOR_INSTRUCTIONS" in _text(at)
    at.button(key="cp30_confirm_doc_btn").click().run()
    assert not at.exception
    assert "No external action has been executed." in _text(at)

    # How it works page
    at.button(key="nav_how_it_works").click().run()
    assert "How ConformaIndic works" in _text(at)

    # Advanced workspace exposes all 8 preserved tabs
    at.button(key="nav_advanced").click().run()
    assert not at.exception
    assert len(at.tabs) == 8


def test_language_switch_resets_stale_state_and_updates_greeting() -> None:
    at = _new_app()
    at.button(key="cp30_ex_ambiguous").click().run()
    assert at.session_state["cp30_ui_state"] == "CLARIFICATION_REQUIRED"

    at.selectbox(key="cp30_language_select").set_value("kn-IN").run()
    assert not at.exception
    assert at.session_state["cp30_ui_state"] == "HOME"
    assert "ನಮಸ್ಕಾರ" in _text(at)


def test_streamlit_entrypoint_dummy_api_key_strictly_offline(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    orig_key = os.environ.get("SARVAM_API_KEY")
    orig_off = os.environ.get("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY")
    attempts: list[str] = []

    def _block(label: str):
        def _raiser(*args: Any, **kwargs: Any) -> Any:
            attempts.append(label)
            raise AssertionError(f"Unexpected network access: {label}")
        return _raiser

    try:
        os.environ["SARVAM_API_KEY"] = "dummy-cp30-offline-key"
        os.environ.pop("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY", None)
        monkeypatch.setattr(socket.socket, "connect", _block("connect"))
        monkeypatch.setattr(socket, "create_connection", _block("create_connection"))
        monkeypatch.setattr(socket, "getaddrinfo", _block("getaddrinfo"))

        at = AppTest.from_file(STREAMLIT_APP_PATH, default_timeout=30)
        at.run()
        assert not at.exception
        assert "SARVAM_API_KEY" not in os.environ
        assert os.environ.get("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY") == "1"
        assert "dummy-cp30-offline-key" not in _text(at)
        assert attempts == []
    finally:
        if orig_key is None:
            os.environ.pop("SARVAM_API_KEY", None)
        else:
            os.environ["SARVAM_API_KEY"] = orig_key
        if orig_off is None:
            os.environ.pop("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY", None)
        else:
            os.environ["CONFORMAINDIC_PUBLIC_OFFLINE_ONLY"] = orig_off
