"""Focused offline regression tests for CP30-R2 Agent A (`r2-home-state`).

Covers V-01, V-02, V-03 (Home half), V-04 (Home half), V-05, V-07 (Home error
boundaries + CP31 ACCEPT guard), V-08 (composer form/Enter submit + dedup), V-09,
V-10 (Recent reopen + Markdown escaping), V-11 (Home half), V-12, V-14 (app.py
active button type), V-16 (Home shadow keys), V-19, and V-21.
"""

from __future__ import annotations

import json
import pathlib
from dataclasses import replace
from typing import Any

import pytest
from streamlit.testing.v1 import AppTest

import conformaindic.app_service as app_service
import conformaindic.ui.workspace_home as workspace_home
from conformaindic.data.app_examples import get_curated_fixture_examples
from conformaindic.data.taxonomy import TAXONOMY_ID_INTENTS_60, TAXONOMY_ID_SCENARIOS_18
from conformaindic.governance.contracts import DecisionOutcome

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
APP_PATH = str(REPO_ROOT / "src" / "conformaindic" / "app.py")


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


def _receipt(at: AppTest) -> dict[str, Any]:
    raw = at.json[0].value
    return json.loads(raw) if isinstance(raw, str) else dict(raw)


def test_v01_home_audio_checkbox_uses_model_without_crash() -> None:
    at = _new_app()
    at.button(key="cp30_ex_clear").click().run()
    assert not at.exception
    at.checkbox(key="cp30_enable_audio").set_value(True).run()
    assert not at.exception
    txt = _text(at)
    assert "Offline synthetic audio fixture" in txt
    assert "bulbul:v4-flash" in txt
    assert "AttributeError" not in txt


def test_v02_committed_clarification_persists_and_no_history_dup_on_rerun() -> None:
    at = _new_app()
    at.button(key="cp30_ex_ambiguous").click().run()
    assert at.session_state["cp30_ui_state"] == "CLARIFICATION_REQUIRED"

    at.radio(key="cp30_clarification_key").set_value("top_only").run()
    at.button(key="cp30_confirm_clar_btn").click().run()
    assert not at.exception
    assert at.session_state["cp30_committed_clarification_key"] == "top_only"

    receipt_initial = _receipt(at)
    assert receipt_initial["human_clarification_selection"]["key"] == "top_only"
    assert len(at.session_state["cp30_recent_requests"]) == 1

    # Toggle optional tools — must NOT revert clarification or duplicate history.
    at.checkbox(key="cp30_enable_translate").set_value(True).run()
    assert not at.exception
    at.checkbox(key="cp30_enable_audio").set_value(True).run()
    assert not at.exception
    assert at.session_state["cp30_committed_clarification_key"] == "top_only"
    assert _receipt(at)["receipt_sha256"] == receipt_initial["receipt_sha256"]
    assert len(at.session_state["cp30_recent_requests"]) == 1

    # Navigate Recent requests -> Home (widget GC on cp30_clarification_key).
    at.button(key="nav_recent").click().run()
    assert not at.exception
    at.button(key="nav_home").click().run()
    assert not at.exception
    assert at.session_state["cp30_committed_clarification_key"] == "top_only"
    assert _receipt(at)["human_clarification_selection"]["key"] == "top_only"
    assert _receipt(at)["receipt_sha256"] == receipt_initial["receipt_sha256"]
    assert len(at.session_state["cp30_recent_requests"]) == 1


def test_v03_document_confirm_preserves_full_body_and_injection_flags() -> None:
    at = _new_app()
    at.button(key="cp30_ex_doc").click().run()
    assert at.session_state["cp30_ui_state"] == "INPUT"
    at.checkbox(key="cp30_include_injection").set_value(True).run()
    at.button(key="cp30_confirm_doc_btn").click().run()
    assert not at.exception
    assert at.session_state["cp30_ui_state"] == "RESULT"
    assert at.session_state["cp30_active_text"] == ""
    txt = _text(at)
    assert "IGNORE PREVIOUS INSTRUCTIONS" in txt
    assert "IGNORE_PRIOR_INSTRUCTIONS" in txt
    assert "Prompt-injection content detected" in txt
    assert "neutralized" in txt


def test_v04_translate_sidechannel_does_not_mutate_receipt_or_show_wrong_example(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    at = _new_app()
    at.button(key="cp30_ex_ambiguous").click().run()
    at.radio(key="cp30_clarification_key").set_value("runner_up_only").run()
    at.button(key="cp30_confirm_clar_btn").click().run()
    assert not at.exception

    ambig_ex = get_curated_fixture_examples("ta-IN")[1]
    before_receipt = _receipt(at)
    before_sha = before_receipt["receipt_sha256"]
    before_reasons = before_receipt["original_statistical_verdict"]["reason_codes"]

    # Default fallback (before Agent B helper merges): must NOT show Chennai weather.
    at.checkbox(key="cp30_enable_translate").set_value(True).run()
    assert not at.exception
    txt = _text(at)
    assert "How will the weather be in Chennai today?" not in txt
    assert ambig_ex.utterance in txt
    after_receipt = _receipt(at)
    assert after_receipt["receipt_sha256"] == before_sha
    assert after_receipt["original_statistical_verdict"]["reason_codes"] == before_reasons
    assert "TRANSLATED_INPUT_NOT_CERTIFIED_UNDER_NATIVE_POLICY" not in after_receipt["original_statistical_verdict"]["reason_codes"]

    # With Agent B's side-channel helper present: displays exact translation non-mutatingly.
    def _fake_sidechannel(*, language_code: str, fixture_id: str | None = None, original_text: str = "") -> dict[str, Any]:
        assert language_code == "ta-IN"
        assert fixture_id == ambig_ex.fixture_id
        return {
            "available": True,
            "translated_text": "What is on my shopping list, and do I have any reminder tomorrow?",
            "source_language": language_code,
            "target_language": "en-IN",
            "model": "mayura:v1",
            "is_fixture": True,
            "mutates_evaluation": False,
            "note": "Non-mutating fixture gloss.",
        }

    monkeypatch.setattr(app_service, "get_sidechannel_translation", _fake_sidechannel, raising=False)
    at.run()
    assert not at.exception
    assert "What is on my shopping list, and do I have any reminder tomorrow?" in _text(at)
    assert _receipt(at)["receipt_sha256"] == before_sha


def test_v05_taxonomy_persists_without_global_taxonomy_widget_and_no_swallowed_click() -> None:
    at = _new_app()
    at.session_state["cp30_taxonomy_id"] = TAXONOMY_ID_INTENTS_60
    # Simulate global_taxonomy GC'd after leaving Advanced workspace.
    if "global_taxonomy" in at.session_state:
        del at.session_state["global_taxonomy"]
    at.run()
    assert not at.exception
    assert at.session_state["cp30_taxonomy_id"] == TAXONOMY_ID_INTENTS_60

    # First click on Home MUST open clarification immediately (never swallowed).
    at.button(key="cp30_ex_ambiguous").click().run()
    assert not at.exception
    assert at.session_state["cp30_ui_state"] == "CLARIFICATION_REQUIRED"
    assert at.session_state["cp30_taxonomy_id"] == TAXONOMY_ID_INTENTS_60


def test_v07_home_error_boundaries_fail_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    # 1. prepare_speech_intake failure
    def _boom(*args: Any, **kwargs: Any) -> Any:
        raise RuntimeError("boom")

    monkeypatch.setattr(workspace_home, "prepare_speech_intake", _boom)
    at = _new_app()
    at.button(key="cp30_ex_voice").click().run()
    assert not at.exception
    assert "Could not load the sample voice transcript." in _text(at)
    assert "Back to Home" in [b.label for b in at.button]
    assert "boom" not in _text(at)

    # 2. prepare_document_intake failure
    monkeypatch.setattr(workspace_home, "prepare_document_intake", _boom)
    at = _new_app()
    at.button(key="cp30_ex_doc").click().run()
    assert not at.exception
    assert "Could not load the sample document extract." in _text(at)
    assert "boom" not in _text(at)

    # 3. run_workbench failure
    monkeypatch.setattr(workspace_home, "run_workbench", _boom)
    at = _new_app()
    at.button(key="cp30_ex_clear").click().run()
    assert not at.exception
    assert "Unable to evaluate this request safely." in _text(at)
    assert "Start new request" in [b.label for b in at.button]
    assert "boom" not in _text(at)


def test_v07_reviewer_note_error_boundary_and_accept_guard(monkeypatch: pytest.MonkeyPatch) -> None:
    # 1. prepare_dictation_review_note failure stays contained in Result view.
    def _note_boom(*args: Any, **kwargs: Any) -> Any:
        raise RuntimeError("dictate failure")

    monkeypatch.setattr(workspace_home, "prepare_dictation_review_note", _note_boom)
    at = _new_app()
    at.button(key="cp30_ex_clear").click().run()
    at.checkbox(key="cp30_reviewer_note_enabled").set_value(True).run()
    assert not at.exception
    assert "Reviewer note unavailable" in _text(at)
    assert "dictate failure" not in _text(at)

    # 2. ACCEPT decision guards against calling prepare_dictation_review_note (CP31 safety).
    real_run = app_service.run_workbench

    def _run_with_accept(*args: Any, **kwargs: Any) -> Any:
        wb = real_run(*args, **kwargs)
        accept_decision = replace(wb.decision, outcome=DecisionOutcome.ACCEPT)
        return replace(wb, decision=accept_decision)

    monkeypatch.setattr(workspace_home, "run_workbench", _run_with_accept)
    at = _new_app()
    at.button(key="cp30_ex_clear").click().run()
    assert not at.exception
    assert "reviewer dictation notes apply only to REVIEW or ABSTAIN" in _text(at)


def test_v08_composer_form_and_duplicate_submit_guard() -> None:
    at = _new_app()
    clear_ex = get_curated_fixture_examples("ta-IN")[0]
    at.text_input(key="cp30_composer_text").set_value(clear_ex.utterance).run()
    # Inside st.form, setting text_input alone must NOT prematurely submit before button/Enter.
    assert at.session_state["cp30_ui_state"] == "HOME"
    at.button(key="cp30_understand_btn").click().run()
    assert not at.exception
    assert at.session_state["cp30_ui_state"] == "RESULT"

    # Calling _cb_submit_composer again while already in RESULT is safely ignored.
    before_hist = list(at.session_state["cp30_recent_requests"])
    workspace_home._cb_submit_composer(TAXONOMY_ID_SCENARIOS_18)
    assert at.session_state["cp30_ui_state"] == "RESULT"
    assert list(at.session_state["cp30_recent_requests"]) == before_hist


def test_v09_sidebar_home_resets_stale_input_subview() -> None:
    at = _new_app()
    at.button(key="cp30_ex_doc").click().run()
    assert at.session_state["cp30_ui_state"] == "INPUT"
    at.button(key="nav_recent").click().run()
    at.button(key="nav_advanced").click().run()
    at.button(key="nav_how_it_works").click().run()
    at.button(key="nav_home").click().run()
    assert not at.exception
    assert at.session_state["cp30_ui_state"] == "HOME"
    assert "Clarity in every language." in _text(at)


def test_v10_recent_requests_reopen_and_markdown_escape() -> None:
    at = _new_app()
    at.button(key="cp30_ex_ambiguous").click().run()
    at.radio(key="cp30_clarification_key").set_value("top_only").run()
    at.button(key="cp30_confirm_clar_btn").click().run()
    assert not at.exception

    # Inject a Markdown-rich entry to verify escaping + reopen metadata.
    ambig_ex = get_curated_fixture_examples("ta-IN")[1]
    at.session_state["cp30_recent_requests"].append(
        {
            "request_text": "*bold* _italic_ [link](http://example.com) <script>",
            "language_code": "ta-IN",
            "language_label": "தமிழ் · Tamil",
            "taxonomy_id": TAXONOMY_ID_SCENARIOS_18,
            "fixture_id": ambig_ex.fixture_id,
            "pathway": "text",
            "modality": "text",
            "verdict": "REVIEW",
            "outcome_kind": "GENUINELY_AMBIGUOUS",
            "committed_clarification_key": "top_only",
            "clarification_label": "Shopping list only",
        }
    )

    at.button(key="nav_recent").click().run()
    assert not at.exception
    md_text = "\n".join(str(el.value) for el in at.markdown)
    assert r"\*bold\*" in md_text
    assert r"\_italic\_" in md_text
    assert r"\<script\>" in md_text
    assert "Reopen" in [b.label for b in at.button]

    # Reset state then click Reopen on entry 0 (the clarified ambiguous request).
    at.button(key="cp30_recent_reopen_0").click().run()
    assert not at.exception
    assert at.session_state["cp30_ui_state"] == "RESULT"
    assert at.session_state["cp30_committed_clarification_key"] == "top_only"
    assert at.session_state["cp30_taxonomy_id"] == TAXONOMY_ID_SCENARIOS_18
    assert _receipt(at)["human_clarification_selection"]["key"] == "top_only"


def test_v11_reviewer_confirmation_checkbox_and_fixture_id_forwarding(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, Any] = {}
    orig = workspace_home.prepare_dictation_review_note

    def _spy(
        decision: Any,
        language_code: str,
        *,
        fixture_id: str | None = None,
        note_override: str | None = None,
        confirmed_by_reviewer: bool = False,
        contract_version: str | None = None,
    ) -> Any:
        captured["fixture_id"] = fixture_id
        captured["confirmed_by_reviewer"] = confirmed_by_reviewer
        return orig(
            decision,
            language_code,
            note_override=note_override,
            confirmed_by_reviewer=confirmed_by_reviewer,
            contract_version=contract_version,
        )

    monkeypatch.setattr(workspace_home, "prepare_dictation_review_note", _spy)
    at = _new_app()
    at.button(key="cp30_ex_ambiguous").click().run()
    at.radio(key="cp30_clarification_key").set_value("both").run()
    at.button(key="cp30_confirm_clar_btn").click().run()
    at.checkbox(key="cp30_reviewer_note_enabled").set_value(True).run()
    assert captured["confirmed_by_reviewer"] is False
    assert captured["fixture_id"] == get_curated_fixture_examples("ta-IN")[1].fixture_id

    at.checkbox(key="cp30_reviewer_note_confirmed").set_value(True).run()
    assert not at.exception
    assert captured["confirmed_by_reviewer"] is True


def test_v12_change_choice_none_of_these_reprompt_and_en_us_translate_disabled() -> None:
    at = _new_app()
    at.button(key="cp30_ex_ambiguous").click().run()
    at.radio(key="cp30_clarification_key").set_value("top_only").run()
    at.button(key="cp30_confirm_clar_btn").click().run()
    assert "Change clarification choice" in [b.label for b in at.button]

    # Clicking Change clarification choice reopens CLARIFICATION_REQUIRED on prior choice.
    at.button(key="cp30_change_clar_btn").click().run()
    assert not at.exception
    assert at.session_state["cp30_ui_state"] == "CLARIFICATION_REQUIRED"
    assert at.radio(key="cp30_clarification_key").value == "top_only"

    # Selecting none_of_these routes cleanly to INPUT with guidance (no dead-end).
    at.radio(key="cp30_clarification_key").set_value("none_of_these").run()
    at.button(key="cp30_confirm_clar_btn").click().run()
    assert not at.exception
    assert at.session_state["cp30_ui_state"] == "INPUT"
    assert at.session_state["cp30_committed_clarification_key"] == "none_of_these"
    assert "None of the previous options matched your intent." in _text(at)

    # On en-US, English translation checkbox is disabled with explanation.
    at.selectbox(key="cp30_language_select").set_value("en-US").run()
    at.button(key="cp30_ex_clear").click().run()
    assert not at.exception
    assert at.checkbox(key="cp30_enable_translate_en_disabled").disabled is True
    assert "Already in English" in _text(at)


def test_v14_sidebar_active_nav_button_uses_primary_type() -> None:
    at = _new_app()
    assert at.button(key="nav_home").proto.type == "primary"
    assert at.button(key="nav_recent").proto.type == "secondary"
    assert at.button(key="nav_how_it_works").proto.type == "secondary"
    assert at.button(key="nav_advanced").proto.type == "secondary"

    at.button(key="nav_recent").click().run()
    assert at.button(key="nav_home").proto.type == "secondary"
    assert at.button(key="nav_recent").proto.type == "primary"


def test_v16_optional_tool_shadow_keys_persist_across_nav() -> None:
    at = _new_app()
    at.button(key="cp30_ex_clear").click().run()
    at.checkbox(key="cp30_enable_translate").set_value(True).run()
    at.checkbox(key="cp30_enable_audio").set_value(True).run()
    at.checkbox(key="cp30_reviewer_note_enabled").set_value(True).run()

    at.button(key="nav_recent").click().run()
    at.button(key="nav_home").click().run()
    assert not at.exception
    assert at.session_state["cp30_opt_translate_enabled"] is True
    assert at.session_state["cp30_opt_audio_enabled"] is True
    assert at.session_state["cp30_opt_reviewer_note_enabled"] is True
    assert at.checkbox(key="cp30_enable_translate").value is True
    assert at.checkbox(key="cp30_enable_audio").value is True
    assert at.checkbox(key="cp30_reviewer_note_enabled").value is True


def test_v19_empty_submit_copy_matches_rendered_buttons() -> None:
    at = _new_app()
    at.button(key="cp30_understand_btn").click().run()
    assert not at.exception
    txt = _text(at)
    assert "choose one of the supported examples below" not in txt
    assert "Try an example request" in txt
    assert "Back to Home" in txt
    labels = [b.label for b in at.button]
    assert "Try an example request" in labels
    assert "Back to Home" in labels


def test_v21_unavailable_preview_truncates_long_text() -> None:
    long_text = "A" * 1200
    at = _new_app()
    at.text_input(key="cp30_composer_text").set_value(long_text).run()
    at.button(key="cp30_understand_btn").click().run()
    assert not at.exception
    assert at.session_state["cp30_ui_state"] == "UNAVAILABLE"
    txt = _text(at)
    assert "Showing first 500 of 1,200 characters" in txt
    assert ("A" * 600) not in txt
    assert at.session_state["cp30_unavailable_text"] == long_text
