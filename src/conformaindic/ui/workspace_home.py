"""Primary user-first workspace for ConformaIndic CP30.

Prioritizes instant comprehension, plain language, truthful offline-mode disclosures,
and honest decision semantics (distinguishing clear-but-uncertified requests from
genuinely ambiguous requests requiring clarification).
"""

from __future__ import annotations

import html
import inspect
import re
from typing import Any

import streamlit as st

import conformaindic.app_service as app_service
from conformaindic.app_service import (
    WorkbenchResult,
    WorkbenchUnavailable,
    prepare_dictation_review_note,
    prepare_document_intake,
    prepare_speech_intake,
    run_workbench,
)
from conformaindic.data.app_examples import (
    get_app_example,
    get_curated_fixture_examples,
    get_doc_fixture_blocks,
    match_curated_fixture_example,
)
from conformaindic.data.taxonomy import TAXONOMY_ID_SCENARIOS_18
from conformaindic.governance.contracts import DecisionOutcome
from conformaindic.governance.integrity import canonical_json_bytes
from conformaindic.ui.components import render_notice_banner
from conformaindic.ui.orb import render_ai_orb
from conformaindic.ui.session_state import (
    clear_recent_requests,
    edit_current_request,
    record_recent_request,
    reset_active_request,
)
from conformaindic.ui.view_models import (
    LANGUAGE_CODES,
    build_advisory_presentation,
    build_clarification_options,
    build_cp30_resolution_receipt,
    build_plain_clarification_question,
    build_result_presentation,
    classify_workbench_outcome,
    friendly_language_label,
    greeting_for_language,
    top_two_candidates,
)

MAX_UNAVAILABLE_PREVIEW_CHARS = 500
_MARKDOWN_ESCAPE_RE = re.compile(r"([\\`*_\[\]()#+\-!|~><])")


def _esc(val: object) -> str:
    return html.escape(str(val), quote=True)


def _escape_markdown(val: object) -> str:
    """Escape Markdown and HTML control characters for untrusted preview strings."""
    return _MARKDOWN_ESCAPE_RE.sub(r"\\\1", str(val))


def _sync_shadow_key(widget_key: str, shadow_key: str) -> None:
    if widget_key in st.session_state:
        st.session_state[shadow_key] = st.session_state[widget_key]


def _restore_widget_from_shadow(widget_key: str, shadow_key: str, default: Any) -> Any:
    if shadow_key not in st.session_state:
        st.session_state[shadow_key] = default
    if widget_key not in st.session_state:
        st.session_state[widget_key] = st.session_state[shadow_key]
    return st.session_state[shadow_key]


def _reset_optional_tool_state() -> None:
    for key in (
        "cp30_enable_translate",
        "cp30_enable_audio",
        "cp30_reviewer_note_enabled",
        "cp30_reviewer_note_confirmed",
        "cp30_opt_translate_enabled",
        "cp30_opt_audio_enabled",
        "cp30_opt_reviewer_note_enabled",
        "cp30_opt_reviewer_note_confirmed",
    ):
        st.session_state[key] = False
    st.session_state["cp30_reviewer_note_text"] = ""
    st.session_state["cp30_opt_reviewer_note_text"] = ""


def _render_runtime_error_card(title: str, message: str, *, key_prefix: str = "cp30_runtime_err") -> None:
    """Render a fail-closed, non-crashing recovery card with zero raw tracebacks."""
    reset_active_request(clear_composer=True, navigate_home=False)
    st.session_state["cp30_ui_state"] = "ERROR"
    st.session_state["cp30_error_message"] = title
    render_ai_orb("error", label="Needs attention", compact=True)
    with st.container(border=True):
        st.markdown(f'<div class="ci-cp30-section-title">{_esc(title)}</div>', unsafe_allow_html=True)
        render_notice_banner(
            "No external action occurred",
            message,
            variant="danger",
            show_dot=True,
        )
        c1, c2 = st.columns(2, gap="small")
        with c1:
            st.button(
                "Start new request",
                key=f"{key_prefix}_new",
                type="primary",
                use_container_width=True,
                on_click=reset_active_request,
            )
        with c2:
            st.button(
                "Back to Home",
                key=f"{key_prefix}_home",
                type="secondary",
                use_container_width=True,
                on_click=reset_active_request,
            )


def _fetch_sidechannel_translation(
    *,
    language_code: str,
    fixture_id: str | None,
    original_text: str,
) -> dict[str, Any]:
    """Fetch a strictly non-mutating offline fixture English translation."""
    if language_code == "en-US":
        return {
            "available": False,
            "translated_text": None,
            "source_language": "en-US",
            "target_language": "en-IN",
            "model": "mayura:v1",
            "is_fixture": True,
            "mutates_evaluation": False,
            "note": "Already in English.",
        }

    helper = getattr(app_service, "get_sidechannel_translation", None)
    if callable(helper):
        try:
            res = helper(
                language_code=language_code,
                fixture_id=fixture_id,
                original_text=original_text,
            )
            if isinstance(res, dict):
                return res
        except Exception:
            return {
                "available": False,
                "translated_text": None,
                "source_language": language_code,
                "target_language": "en-IN",
                "model": "mayura:v1",
                "is_fixture": True,
                "mutates_evaluation": False,
                "note": "Offline translation preview is temporarily unavailable. Original evaluation is unchanged.",
            }

    # Defensive fallback before Agent B's get_sidechannel_translation helper is merged:
    # ONLY return Example 1's translation when the active request genuinely matches Example 1.
    ex = get_app_example(language_code)
    examples = get_curated_fixture_examples(language_code)
    default_fx = examples[0]
    norm_orig = " ".join(original_text.strip().split()).casefold()
    norm_ex1 = " ".join(ex.utterance.strip().split()).casefold()
    if (fixture_id and fixture_id == default_fx.fixture_id) or (norm_orig and norm_orig == norm_ex1):
        return {
            "available": True,
            "translated_text": ex.english_translation,
            "source_language": language_code,
            "target_language": "en-IN",
            "model": "mayura:v1",
            "is_fixture": True,
            "mutates_evaluation": False,
            "note": "Offline sample translation for reference only. Original request and evaluation are unchanged.",
        }
    return {
        "available": False,
        "translated_text": None,
        "source_language": language_code,
        "target_language": "en-IN",
        "model": "mayura:v1",
        "is_fixture": True,
        "mutates_evaluation": False,
        "note": "No verified offline English translation fixture is available for this request yet. Original request and evaluation are unchanged.",
    }


def _call_prepare_dictation_review_note(
    decision: DecisionOutcome | Any,
    lang_code: str,
    *,
    fixture_id: str | None,
    note_override: str | None,
    confirmed_by_reviewer: bool,
    contract_version: str | None,
) -> Any:
    """Invoke prepare_dictation_review_note, passing fixture_id only when supported."""
    kwargs: dict[str, Any] = {
        "note_override": note_override,
        "confirmed_by_reviewer": confirmed_by_reviewer,
        "contract_version": contract_version,
    }
    try:
        sig = inspect.signature(prepare_dictation_review_note)
        if "fixture_id" in sig.parameters or any(
            p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()
        ):
            kwargs["fixture_id"] = fixture_id
    except (TypeError, ValueError):
        pass
    return prepare_dictation_review_note(decision, lang_code, **kwargs)


def _on_language_change() -> None:
    new_lang = str(st.session_state.get("cp30_language_select", "ta-IN"))
    if new_lang != st.session_state.get("cp30_last_language_code"):
        st.session_state["cp30_language_code"] = new_lang
        st.session_state["cp30_last_language_code"] = new_lang
        reset_active_request(clear_composer=True, navigate_home=True)


def _cb_load_and_run_text(text: str, fixture_id: str | None = None) -> None:
    st.session_state["cp30_composer_text"] = text
    st.session_state["cp30_active_text"] = text
    st.session_state["cp30_active_fixture_doc_text"] = ""
    st.session_state["cp30_active_pathway"] = "text"
    st.session_state["cp30_active_fixture_id"] = fixture_id
    st.session_state["cp30_human_confirmed"] = False
    st.session_state["cp30_clarification_key"] = "both"
    st.session_state["cp30_committed_clarification_key"] = None
    st.session_state["cp30_clarification_reprompt_note"] = ""
    _reset_optional_tool_state()
    st.session_state["cp30_error_message"] = ""
    st.session_state["cp30_unavailable_text"] = ""
    st.session_state["cp30_last_recorded_result_sig"] = None
    st.session_state["cp30_ui_state"] = "PROCESSING"
    st.session_state["cp30_nav"] = "Home"


def _cb_open_sample_pathway(pathway: str) -> None:
    reset_active_request(clear_composer=True, navigate_home=True)
    st.session_state["cp30_active_pathway"] = pathway
    st.session_state["cp30_ui_state"] = "INPUT"


def _cb_submit_composer(taxonomy_id: str) -> None:
    lang = str(st.session_state.get("cp30_language_code", "ta-IN"))
    raw = str(st.session_state.get("cp30_composer_text", "")).strip()
    ui_state = str(st.session_state.get("cp30_ui_state", "HOME"))

    # Duplicate-submission guard (rapid Enter + button click).
    submit_sig = (lang, taxonomy_id, raw, ui_state)
    if ui_state in ("PROCESSING", "CLARIFICATION_REQUIRED", "RESULT") and (
        st.session_state.get("cp30_last_submit_sig") == (lang, taxonomy_id, raw, "HOME")
        or st.session_state.get("cp30_last_submit_sig") == (lang, taxonomy_id, raw, "INPUT")
    ):
        return
    st.session_state["cp30_last_submit_sig"] = submit_sig
    st.session_state["cp30_clarification_reprompt_note"] = ""

    if not raw:
        reset_active_request(clear_composer=False, navigate_home=False)
        st.session_state["cp30_error_message"] = (
            "Please enter a request first. Click 'Try an example request' below to run "
            "a supported sample, or 'Back to Home' to type your own."
        )
        st.session_state["cp30_ui_state"] = "ERROR"
        return
    matched = match_curated_fixture_example(lang, raw)
    if matched is None:
        reset_active_request(clear_composer=False, navigate_home=False)
        st.session_state["cp30_unavailable_text"] = raw
        st.session_state["cp30_ui_state"] = "UNAVAILABLE"
        return
    _cb_load_and_run_text(matched.utterance, fixture_id=matched.fixture_id)


def _cb_confirm_clarification() -> None:
    chosen = str(st.session_state.get("cp30_clarification_key") or "both")
    st.session_state["cp30_committed_clarification_key"] = chosen
    st.session_state["cp30_last_recorded_result_sig"] = None
    if chosen == "none_of_these":
        active_text = str(st.session_state.get("cp30_active_text", ""))
        st.session_state["cp30_human_confirmed"] = False
        st.session_state["cp30_composer_text"] = active_text
        st.session_state["cp30_active_pathway"] = "text"
        st.session_state["cp30_last_submit_sig"] = None
        st.session_state["cp30_clarification_reprompt_note"] = (
            "None of the previous options matched your intent. Please rephrase your request "
            "with more detail below, or choose one of the supported examples."
        )
        st.session_state["cp30_ui_state"] = "INPUT"
        st.session_state["cp30_nav"] = "Home"
        return
    st.session_state["cp30_clarification_reprompt_note"] = ""
    st.session_state["cp30_human_confirmed"] = True
    st.session_state["cp30_ui_state"] = "RESULT"


def _cb_change_clarification() -> None:
    previous = st.session_state.get("cp30_committed_clarification_key") or "both"
    st.session_state["cp30_clarification_key"] = str(previous)
    st.session_state["cp30_human_confirmed"] = False
    st.session_state["cp30_last_recorded_result_sig"] = None
    st.session_state["cp30_ui_state"] = "CLARIFICATION_REQUIRED"


def _cb_confirm_voice() -> None:
    lang = str(st.session_state.get("cp30_language_code", "ta-IN"))
    ex = get_app_example(lang)
    st.session_state["cp30_speech_confirmed"] = True
    st.session_state["cp30_active_text"] = ex.speech_transcript
    st.session_state["cp30_active_fixture_doc_text"] = ""
    st.session_state["cp30_active_pathway"] = "voice_fixture"
    st.session_state["cp30_committed_clarification_key"] = None
    st.session_state["cp30_human_confirmed"] = False
    st.session_state["cp30_last_recorded_result_sig"] = None
    st.session_state["cp30_ui_state"] = "PROCESSING"


def _cb_confirm_document() -> None:
    lang = str(st.session_state.get("cp30_language_code", "ta-IN"))
    include_inj = bool(st.session_state.get("cp30_include_injection", False))
    try:
        blocks = get_doc_fixture_blocks(lang, include_injection=include_inj)
    except Exception:
        ex = get_app_example(lang)
        blocks = list(ex.doc_body_lines) + ([ex.doc_injection_line] if include_inj else [])
    st.session_state["cp30_doc_confirmed"] = True
    # Leave cp30_active_text empty so run_workbench() loads BOTH body lines AND injection flags.
    st.session_state["cp30_active_text"] = ""
    st.session_state["cp30_active_fixture_doc_text"] = "\n".join(blocks)
    st.session_state["cp30_active_pathway"] = (
        "document_injection_fixture" if include_inj else "document_fixture"
    )
    st.session_state["cp30_committed_clarification_key"] = None
    st.session_state["cp30_human_confirmed"] = False
    st.session_state["cp30_last_recorded_result_sig"] = None
    st.session_state["cp30_ui_state"] = "PROCESSING"


def _cb_go_advanced() -> None:
    st.session_state["cp30_nav"] = "Advanced workspace"


def _cb_reopen_recent_request(entry: dict[str, Any]) -> None:
    lang_code = str(entry.get("language_code") or "ta-IN")
    taxonomy_id = str(entry.get("taxonomy_id") or TAXONOMY_ID_SCENARIOS_18)
    pathway = str(entry.get("pathway") or entry.get("modality") or "text")
    req_text = str(entry.get("request_text") or "")
    fixture_id = entry.get("fixture_id")
    committed_key = entry.get("committed_clarification_key")
    include_inj = bool(
        entry.get("include_injection")
        if entry.get("include_injection") is not None
        else (pathway == "document_injection_fixture")
    )

    reset_active_request(clear_composer=True, navigate_home=True)
    st.session_state["cp30_language_code"] = lang_code
    st.session_state["cp30_last_language_code"] = lang_code
    st.session_state["cp30_taxonomy_id"] = taxonomy_id
    st.session_state["cp30_last_taxonomy"] = taxonomy_id
    st.session_state["cp30_active_pathway"] = pathway
    st.session_state["cp30_active_fixture_id"] = fixture_id
    st.session_state["cp30_include_injection"] = include_inj

    if pathway in ("document_fixture", "document_injection_fixture"):
        st.session_state["cp30_active_text"] = ""
        st.session_state["cp30_active_fixture_doc_text"] = req_text
        st.session_state["cp30_doc_confirmed"] = True
    elif pathway == "voice_fixture":
        st.session_state["cp30_active_text"] = req_text
        st.session_state["cp30_speech_confirmed"] = True
    else:
        st.session_state["cp30_active_text"] = req_text
        st.session_state["cp30_composer_text"] = req_text

    if committed_key:
        st.session_state["cp30_committed_clarification_key"] = str(committed_key)
        st.session_state["cp30_clarification_key"] = str(committed_key)
        st.session_state["cp30_human_confirmed"] = True
        st.session_state["cp30_ui_state"] = "RESULT"
    else:
        st.session_state["cp30_ui_state"] = "PROCESSING"
    st.session_state["cp30_nav"] = "Home"


def _render_compact_header(lang_code: str) -> None:
    left, right = st.columns([1.8, 1.2], gap="small", vertical_alignment="center")
    with left:
        st.markdown(
            '<div class="ci-cp30-topbar">'
            '<span class="ci-cp30-brand">ConformaIndic</span>'
            '<span class="ci-pill ci-pill-neutral">Offline fixture demo · No external actions</span>'
            "</div>",
            unsafe_allow_html=True,
        )
    with right:
        idx = LANGUAGE_CODES.index(lang_code) if lang_code in LANGUAGE_CODES else 0
        st.selectbox(
            "Choose language",
            options=list(LANGUAGE_CODES),
            index=idx,
            format_func=friendly_language_label,
            key="cp30_language_select",
            on_change=_on_language_change,
            label_visibility="collapsed",
        )


def _render_home_view(lang_code: str, taxonomy_id: str) -> None:
    examples = get_curated_fixture_examples(lang_code)
    clear_ex, ambig_ex, _high_ex = examples[0], examples[1], examples[2]
    greeting = greeting_for_language(lang_code)
    reprompt_note = str(st.session_state.get("cp30_clarification_reprompt_note") or "").strip()

    render_ai_orb(
        "clarification" if reprompt_note else "idle",
        label="Please rephrase your request" if reprompt_note else "Ready · Offline fixture demo",
        compact=bool(reprompt_note),
    )

    lang_note = (
        "Interface labels are in English; greeting and examples match your selected language."
        if lang_code != "en-US"
        else "Choose any of 10 Indian languages or English from the selector above."
    )
    st.markdown(
        '<div class="ci-cp30-hero">'
        f'<div class="ci-cp30-greeting" lang="{_esc(lang_code)}">{_esc(greeting)}</div>'
        '<div class="ci-cp30-tagline">Clarity in every language.</div>'
        '<p class="ci-cp30-sub">Stop confident AI mistakes before they become real-world actions. '
        "Check 60-intent uncertainty across 11 languages before acting.</p>"
        f'<p class="ci-cp30-lang-note">{_esc(lang_note)}</p>'
        '<div class="ci-cp30-how-strip" role="region" aria-label="How ConformaIndic works">'
        '<div class="ci-cp30-how-step">'
        '<span class="ci-cp30-how-num">1. Inspect</span>'
        '<span class="ci-cp30-how-desc">60-intent probability &amp; untrusted-doc scan</span>'
        "</div>"
        '<div class="ci-cp30-how-step">'
        '<span class="ci-cp30-how-num">2. Pause &amp; Clarify</span>'
        '<span class="ci-cp30-how-desc">Hold uncertain or uncertified requests for review</span>'
        "</div>"
        '<div class="ci-cp30-how-step">'
        '<span class="ci-cp30-how-num">3. Audit Receipt</span>'
        '<span class="ci-cp30-how-desc">Export canonical SHA-256 JSON · Actions blocked</span>'
        "</div>"
        "</div>"
        "</div>",
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        if reprompt_note:
            render_notice_banner(
                "Clarification guidance",
                reprompt_note,
                variant="warning",
                show_dot=True,
            )
        st.markdown(
            '<p class="ci-cp30-mode-line">'
            "<strong>Offline demo mode:</strong> Try a supported example below or type one to see "
            "how ConformaIndic checks meaning and asks for clarification. Live custom analysis is "
            "disabled in this public demo."
            "</p>",
            unsafe_allow_html=True,
        )
        with st.form(key="cp30_composer_form", clear_on_submit=False, border=False):
            c_in, c_btn = st.columns([3.0, 1.15], gap="small", vertical_alignment="bottom")
            with c_in:
                st.text_input(
                    "Your request",
                    placeholder="Tell me what you need...",
                    key="cp30_composer_text",
                    label_visibility="collapsed",
                )
            with c_btn:
                st.form_submit_button(
                    "Understand request",
                    key="cp30_understand_btn",
                    type="primary",
                    use_container_width=True,
                    on_click=_cb_submit_composer,
                    args=(taxonomy_id,),
                )

        st.caption("Try an example (one click — no live API calls):")
        s1, s2, s3, s4 = st.columns(4, gap="small")
        with s1:
            st.button(
                "Clarify ambiguous request",
                key="cp30_ex_ambiguous",
                type="secondary",
                use_container_width=True,
                on_click=_cb_load_and_run_text,
                args=(ambig_ex.utterance, ambig_ex.fixture_id),
                help="Example: dual-intent shopping list + reminder",
            )
        with s2:
            st.button(
                "Clear single request",
                key="cp30_ex_clear",
                type="secondary",
                use_container_width=True,
                on_click=_cb_load_and_run_text,
                args=(clear_ex.utterance, clear_ex.fixture_id),
                help="Example: clear request held only because certification is off",
            )
        with s3:
            st.button(
                "Sample voice request",
                key="cp30_ex_voice",
                type="secondary",
                use_container_width=True,
                on_click=_cb_open_sample_pathway,
                args=("voice_fixture",),
                help="Offline sample transcript (no microphone access)",
            )
        with s4:
            st.button(
                "Sample document",
                key="cp30_ex_doc",
                type="secondary",
                use_container_width=True,
                on_click=_cb_open_sample_pathway,
                args=("document_fixture",),
                help="Offline sample extract treated as untrusted data",
            )


def _render_voice_intake(lang_code: str) -> None:
    try:
        transcript = prepare_speech_intake(lang_code)
    except Exception:
        _render_runtime_error_card(
            "Could not load the sample voice transcript.",
            "The offline voice fixture failed to load. No audio was recorded and no external action occurred.",
            key_prefix="cp30_voice_err",
        )
        return

    render_ai_orb("unavailable", label="Sample voice fixture · No microphone active", compact=True)
    with st.container(border=True):
        st.markdown('<div class="ci-cp30-section-title">Sample voice request</div>', unsafe_allow_html=True)
        st.markdown(
            '<p class="ci-cp30-section-sub">'
            "Microphone recording and live transcription are disabled in this offline demo. "
            "Review the sample transcript below before continuing."
            "</p>",
            unsafe_allow_html=True,
        )
        st.markdown(
            '<div class="ci-cp30-utterance-box">'
            f'<p class="ci-cp30-utterance-text" lang="{_esc(lang_code)}">{_esc(transcript.transcript)}</p>'
            '<p class="ci-cp30-utterance-meta">Source: Offline sample transcript (NOT live audio recording)</p>'
            "</div>",
            unsafe_allow_html=True,
        )
        b1, b2 = st.columns([1.6, 1.0], gap="small")
        with b1:
            st.button(
                "Confirm transcript & understand request",
                key="cp30_confirm_voice_btn",
                type="primary",
                use_container_width=True,
                on_click=_cb_confirm_voice,
            )
        with b2:
            st.button(
                "Back to Home",
                key="cp30_voice_back_btn",
                type="secondary",
                use_container_width=True,
                on_click=reset_active_request,
            )


def _render_document_intake(lang_code: str) -> None:
    include_inj = bool(st.session_state.get("cp30_include_injection", False))
    try:
        doc = prepare_document_intake(lang_code, include_injection=include_inj)
    except Exception:
        _render_runtime_error_card(
            "Could not load the sample document extract.",
            "The offline document fixture failed to load. No file was parsed and no external action occurred.",
            key_prefix="cp30_doc_err",
        )
        return

    render_ai_orb("unavailable", label="Sample document fixture · Untrusted text", compact=True)
    with st.container(border=True):
        st.markdown('<div class="ci-cp30-section-title">Sample document request</div>', unsafe_allow_html=True)
        st.markdown(
            '<p class="ci-cp30-section-sub">'
            "Live document upload and parsing are disabled in this offline demo. "
            "Extracted text is treated as untrusted data and never executed as instructions."
            "</p>",
            unsafe_allow_html=True,
        )
        st.checkbox(
            "Include a sample prompt-injection warning test",
            key="cp30_include_injection",
        )
        st.markdown(
            '<div class="ci-cp30-utterance-box">'
            f'<p class="ci-cp30-utterance-text" lang="{_esc(lang_code)}">{_esc(doc.sanitized_text)}</p>'
            f'<p class="ci-cp30-utterance-meta">Source: Offline sample document · trusted=False · Injection flags: {_esc(", ".join(doc.injection_flags) or "None detected")}</p>'
            "</div>",
            unsafe_allow_html=True,
        )
        b1, b2 = st.columns([1.6, 1.0], gap="small")
        with b1:
            st.button(
                "Confirm extract & understand request",
                key="cp30_confirm_doc_btn",
                type="primary",
                use_container_width=True,
                on_click=_cb_confirm_document,
            )
        with b2:
            st.button(
                "Back to Home",
                key="cp30_doc_back_btn",
                type="secondary",
                use_container_width=True,
                on_click=reset_active_request,
            )


def _evaluate_active(lang_code: str, taxonomy_id: str) -> tuple[WorkbenchResult, Any]:
    pathway = str(st.session_state.get("cp30_active_pathway", "text"))
    text = str(st.session_state.get("cp30_active_text", ""))
    matched = match_curated_fixture_example(lang_code, text) if pathway == "text" else None
    audio_enabled = bool(
        st.session_state.get(
            "cp30_opt_audio_enabled",
            st.session_state.get("cp30_enable_audio", False),
        )
    )
    # Home Result ALWAYS passes enable_translate=False so original request, p_top,
    # reason_codes, and receipt_sha256 remain strictly immutable.
    wb = run_workbench(
        input_pathway=pathway,  # type: ignore[arg-type]
        language_code=lang_code,
        taxonomy_id=taxonomy_id,
        text_input=text,
        enable_translate=False,
        enable_105b_explanation=True,
        enable_bulbul_audio=audio_enabled,
        speech_confirmed=True,
        document_confirmed=True,
    )
    return wb, matched


def _render_clarification_view(lang_code: str, taxonomy_id: str, wb: WorkbenchResult) -> None:
    _ = taxonomy_id
    render_ai_orb("clarification", label="Clarification needed", compact=True)
    headline, explanation = build_plain_clarification_question(wb, lang_code)
    options = build_clarification_options(wb)
    opt_keys = [o.key for o in options]
    opt_map = {o.key: o.label for o in options}
    if st.session_state.get("cp30_clarification_key") not in opt_map:
        committed = st.session_state.get("cp30_committed_clarification_key")
        st.session_state["cp30_clarification_key"] = (
            committed if committed in opt_map else opt_keys[0]
        )

    with st.container(border=True):
        st.markdown(f'<div class="ci-cp30-section-title">{_esc(headline)}</div>', unsafe_allow_html=True)
        st.markdown(f'<p class="ci-cp30-section-sub">{_esc(explanation)}</p>', unsafe_allow_html=True)

        st.markdown(
            '<div class="ci-cp30-utterance-box">'
            f'<p class="ci-cp30-utterance-text" lang="{_esc(lang_code)}">{_esc(wb.effective_text)}</p>'
            f'<p class="ci-cp30-utterance-meta">Original request · {_esc(friendly_language_label(lang_code))} · Offline example fixture</p>'
            "</div>",
            unsafe_allow_html=True,
        )

        st.radio(
            "What would you like to do?",
            options=opt_keys,
            format_func=lambda k: opt_map[k],
            key="cp30_clarification_key",
        )

        c1, c2 = st.columns([1.6, 1.0], gap="small")
        with c1:
            st.button(
                "Confirm interpretation",
                key="cp30_confirm_clar_btn",
                type="primary",
                use_container_width=True,
                on_click=_cb_confirm_clarification,
            )
        with c2:
            st.button(
                "Edit request",
                key="cp30_edit_request_btn",
                type="secondary",
                use_container_width=True,
                on_click=edit_current_request,
            )

        adv = build_advisory_presentation(wb)
        with st.expander(adv["title"], expanded=False):
            st.write(adv["plain_reason"])
            st.caption(adv["source_note"])


def _render_result_view(
    lang_code: str,
    taxonomy_id: str,
    wb: WorkbenchResult,
    outcome_kind: str,
) -> None:
    clar_key: str | None = None
    clar_label: str | None = None
    if outcome_kind == "GENUINELY_AMBIGUOUS":
        opts = {o.key: o.label for o in build_clarification_options(wb)}
        committed_raw = st.session_state.get("cp30_committed_clarification_key")
        if committed_raw:
            clar_key = str(committed_raw)
        else:
            clar_key = str(st.session_state.get("cp30_clarification_key") or "both")
            st.session_state["cp30_committed_clarification_key"] = clar_key
        clar_label = opts.get(clar_key, next(iter(opts.values())))

    active_fixture_id = wb.fixture_id or st.session_state.get("cp30_active_fixture_id")
    pres = build_result_presentation(
        wb=wb,
        outcome_kind=outcome_kind,  # type: ignore[arg-type]
        human_clarification_label=clar_label,
    )
    render_ai_orb(pres["orb_state"], label=pres["orb_label"], compact=True)

    result_sig = (
        wb.effective_text,
        lang_code,
        taxonomy_id,
        wb.input_pathway,
        active_fixture_id,
        wb.decision.outcome.value,
        outcome_kind,
        clar_key,
    )
    if st.session_state.get("cp30_last_recorded_result_sig") != result_sig:
        record_recent_request(
            {
                "request_text": wb.effective_text,
                "language_code": lang_code,
                "language_label": friendly_language_label(lang_code),
                "taxonomy_id": taxonomy_id,
                "fixture_id": active_fixture_id,
                "pathway": wb.input_pathway,
                "modality": wb.input_pathway,
                "include_injection": bool(
                    wb.document is not None and bool(wb.document.injection_flags)
                ),
                "verdict": wb.decision.outcome.value,
                "outcome_kind": outcome_kind,
                "committed_clarification_key": clar_key,
                "clarification_label": clar_label or "No clarification needed",
            }
        )
        st.session_state["cp30_last_recorded_result_sig"] = result_sig

    with st.container(border=True):
        st.markdown(f'<div class="ci-cp30-section-title">{_esc(pres["headline"])}</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="ci-cp30-safety-strip" role="status">&#10003; {_esc(pres["external_action"])}</div>',
            unsafe_allow_html=True,
        )

        (_top_lbl, _top_p), (_sec_lbl, _sec_p) = top_two_candidates(wb)
        _margin_val = float(wb.top_two_margin)
        _aps_set = wb.aps_preview_set
        _aps_chip = (
            f'<span class="ci-cp30-ev-chip">APS preview set: <strong>{len(_aps_set)}</strong></span>'
            if _aps_set is not None
            else ""
        )
        _pause_reason = {
            "GENUINELY_AMBIGUOUS": (
                "Two interpretations were close in probability (narrow top-2 margin), so ConformaIndic "
                "paused for human clarification instead of guessing."
            ),
            "CLEAR_BUT_UNCERTIFIED": (
                "The top intent was clear, but ConformaIndic still routes to REVIEW because "
                "scientific certification is off (APPROVED_PLAN_SHA256 = None)."
            ),
            "ABSTAIN_OR_UNSUPPORTED": (
                "Request lacked sufficient contract or probability support, so ConformaIndic "
                "abstained instead of taking an action."
            ),
        }.get(
            outcome_kind,
            "Routing-only outcome — external actions remain blocked without separate execution authority.",
        )
        st.markdown(
            '<div class="ci-cp30-evidence-ribbon" role="region" aria-label="Decision evidence summary">'
            f'<span class="ci-cp30-ev-chip">Verdict: <strong>{_esc(wb.decision.outcome.value)}</strong></span>'
            f'<span class="ci-cp30-ev-chip">Top-1 raw prob: <strong>{_top_p:.1%}</strong></span>'
            f'<span class="ci-cp30-ev-chip">Top-2 margin: <strong>{_margin_val:.1%}</strong></span>'
            f"{_aps_chip}"
            '<span class="ci-cp30-ev-chip ci-cp30-ev-chip-safe">External action: <strong>Blocked</strong></span>'
            "</div>"
            f'<p class="ci-cp30-pause-line"><strong>Why ConformaIndic paused:</strong> {_esc(_pause_reason)}</p>',
            unsafe_allow_html=True,
        )

        if wb.document is not None and wb.document.injection_flags:
            flags_str = ", ".join(wb.document.injection_flags)
            render_notice_banner(
                "Prompt-injection content detected & neutralized",
                f"Document text was treated strictly as untrusted data (trusted=False). Flags: {flags_str}",
                variant="warning",
                show_dot=True,
            )

        st.markdown(
            '<div class="ci-cp30-result-grid">'
            '<div class="ci-cp30-result-tile ci-cp30-result-tile-full">'
            '<div class="ci-cp30-result-k">Original request</div>'
            f'<div class="ci-cp30-result-v" lang="{_esc(lang_code)}">{_esc(wb.effective_text)}</div>'
            "</div>"
            '<div class="ci-cp30-result-tile">'
            '<div class="ci-cp30-result-k">What ConformaIndic understood</div>'
            f'<div class="ci-cp30-result-v">{_esc(pres["understood"])}</div>'
            "</div>"
            '<div class="ci-cp30-result-tile">'
            '<div class="ci-cp30-result-k">Confirmed interpretation</div>'
            f'<div class="ci-cp30-result-v">{_esc(pres["confirmed"])}</div>'
            "</div>"
            '<div class="ci-cp30-result-tile ci-cp30-result-tile-full">'
            '<div class="ci-cp30-result-k">Current decision status</div>'
            f'<div class="ci-cp30-result-v">{_esc(pres["decision_status"])}</div>'
            "</div>"
            "</div>",
            unsafe_allow_html=True,
        )

        if outcome_kind == "GENUINELY_AMBIGUOUS":
            b1, b2, b3, b4 = st.columns([1.25, 1.35, 0.9, 1.15], gap="small")
            with b1:
                st.button(
                    "Start new request",
                    key="cp30_new_request_btn",
                    type="primary",
                    use_container_width=True,
                    on_click=reset_active_request,
                )
            with b2:
                st.button(
                    "Change clarification choice",
                    key="cp30_change_clar_btn",
                    type="secondary",
                    use_container_width=True,
                    on_click=_cb_change_clarification,
                )
            with b3:
                st.button(
                    "Edit request",
                    key="cp30_result_edit_btn",
                    type="secondary",
                    use_container_width=True,
                    on_click=edit_current_request,
                )
            with b4:
                st.button(
                    "Advanced workspace",
                    key="cp30_result_advanced_btn",
                    type="secondary",
                    use_container_width=True,
                    on_click=_cb_go_advanced,
                )
        else:
            b1, b2, b3 = st.columns([1.4, 1.0, 1.2], gap="small")
            with b1:
                st.button(
                    "Start new request",
                    key="cp30_new_request_btn",
                    type="primary",
                    use_container_width=True,
                    on_click=reset_active_request,
                )
            with b2:
                st.button(
                    "Edit request",
                    key="cp30_result_edit_btn",
                    type="secondary",
                    use_container_width=True,
                    on_click=edit_current_request,
                )
            with b3:
                st.button(
                    "Advanced workspace",
                    key="cp30_result_advanced_btn",
                    type="secondary",
                    use_container_width=True,
                    on_click=_cb_go_advanced,
                )

    # Optional progressive-disclosure secondary capabilities (Flows E, F, G, H + Receipt)
    with st.expander("View decision details & optional tools", expanded=False):
        adv = build_advisory_presentation(wb)
        st.markdown("**Advisory explanation (offline sample — never overrides verdict)**")
        st.write(adv["raw_advisory_text"])
        st.caption(adv["source_note"])

        st.divider()
        if lang_code == "en-US":
            st.checkbox(
                "Show English translation (isolated offline Mayura fixture)",
                value=False,
                disabled=True,
                key="cp30_enable_translate_en_disabled",
            )
            st.caption("Already in English — translation preview is not needed.")
        else:
            _restore_widget_from_shadow(
                "cp30_enable_translate",
                "cp30_opt_translate_enabled",
                False,
            )
            translate_checked = st.checkbox(
                "Show English translation (isolated offline Mayura fixture)",
                key="cp30_enable_translate",
                on_change=_sync_shadow_key,
                args=("cp30_enable_translate", "cp30_opt_translate_enabled"),
            )
            st.session_state["cp30_opt_translate_enabled"] = bool(translate_checked)
            if bool(st.session_state.get("cp30_opt_translate_enabled", False)):
                side_tr = _fetch_sidechannel_translation(
                    language_code=lang_code,
                    fixture_id=active_fixture_id,
                    original_text=wb.effective_text,
                )
                if side_tr.get("available") and side_tr.get("translated_text"):
                    st.info(
                        f"Translation (offline fixture, does not alter evaluation): "
                        f"{side_tr['translated_text']}"
                    )
                    if side_tr.get("note"):
                        st.caption(str(side_tr["note"]))
                else:
                    st.info(
                        str(
                            side_tr.get("note")
                            or "No verified offline English translation fixture is available for this request."
                        )
                    )

        _restore_widget_from_shadow(
            "cp30_enable_audio",
            "cp30_opt_audio_enabled",
            False,
        )
        audio_checked = st.checkbox(
            "Play sample tone (offline Bulbul fixture, no speech)",
            key="cp30_enable_audio",
            on_change=_sync_shadow_key,
            args=("cp30_enable_audio", "cp30_opt_audio_enabled"),
        )
        st.session_state["cp30_opt_audio_enabled"] = bool(audio_checked)
        if wb.speech is not None:
            speech_model = getattr(wb.speech, "model", "bulbul:v4-flash")
            st.caption(
                f"Offline synthetic audio fixture · 0.25 s tone ({speech_model}, {wb.speech.language_code}; "
                "non-publication rule applies)."
            )
            st.audio(wb.speech.audio_bytes, format="audio/wav")

        st.divider()
        note_text: str | None = None
        note_locale: str | None = None
        if wb.decision.outcome not in (DecisionOutcome.REVIEW, DecisionOutcome.ABSTAIN):
            st.info(
                f"Outcome is {wb.decision.outcome.value} — reviewer dictation notes apply only to "
                "REVIEW or ABSTAIN outcomes."
            )
        else:
            _restore_widget_from_shadow(
                "cp30_reviewer_note_enabled",
                "cp30_opt_reviewer_note_enabled",
                False,
            )
            note_on = st.checkbox(
                "Add optional reviewer note (offline Dictate fixture — cannot override verdict)",
                key="cp30_reviewer_note_enabled",
                on_change=_sync_shadow_key,
                args=("cp30_reviewer_note_enabled", "cp30_opt_reviewer_note_enabled"),
            )
            if note_on:
                _restore_widget_from_shadow(
                    "cp30_reviewer_note_text",
                    "cp30_opt_reviewer_note_text",
                    "",
                )
                _restore_widget_from_shadow(
                    "cp30_reviewer_note_confirmed",
                    "cp30_opt_reviewer_note_confirmed",
                    False,
                )
                st.text_input(
                    "Reviewer note (leave blank for sample dictation text)",
                    key="cp30_reviewer_note_text",
                    on_change=_sync_shadow_key,
                    args=("cp30_reviewer_note_text", "cp30_opt_reviewer_note_text"),
                )
                note_confirmed = bool(
                    st.checkbox(
                        "Confirm reviewer note is accurate",
                        key="cp30_reviewer_note_confirmed",
                        on_change=_sync_shadow_key,
                        args=("cp30_reviewer_note_confirmed", "cp30_opt_reviewer_note_confirmed"),
                    )
                )
                st.session_state["cp30_opt_reviewer_note_confirmed"] = note_confirmed
                raw_note = str(st.session_state.get("cp30_opt_reviewer_note_text") or "").strip()
                try:
                    dict_note = _call_prepare_dictation_review_note(
                        wb.decision,
                        lang_code,
                        fixture_id=active_fixture_id,
                        note_override=raw_note or None,
                        confirmed_by_reviewer=note_confirmed,
                        contract_version=wb.contract.contract_version,
                    )
                    note_text = dict_note.note_text
                    note_locale = dict_note.dictation.language_code
                    st.caption(
                        f"Separate reviewer note ({note_locale}, can_override_decision=False, "
                        f"confirmed={note_confirmed}): {note_text}"
                    )
                except Exception:
                    render_notice_banner(
                        "Reviewer note unavailable",
                        "Could not prepare the offline reviewer note fixture. Original decision and receipt remain unchanged.",
                        variant="warning",
                        show_dot=True,
                    )

        receipt = build_cp30_resolution_receipt(
            wb=wb,
            fixture_id=active_fixture_id,
            language_code=lang_code,
            taxonomy_id=taxonomy_id,
            outcome_kind=outcome_kind,  # type: ignore[arg-type]
            clarification_key=clar_key,
            clarification_label=clar_label,
            reviewer_note_text=note_text,
            reviewer_note_locale=note_locale,
        )
        st.divider()
        st.caption(f"Unsigned receipt SHA-256: {receipt['receipt_sha256']}")
        st.caption(receipt["disclaimer"])
        st.json(receipt)

    receipt_bytes = canonical_json_bytes(receipt)
    receipt_filename = f"conformaindic-receipt-{lang_code}-{receipt['receipt_sha256'][:12]}.json"
    st.caption(
        f"Canonical SHA-256: `{receipt['receipt_sha256'][:16]}…` · "
        "Unsigned local audit record · Deterministic verdict preserved"
    )
    st.download_button(
        label="Download receipt (JSON)",
        data=receipt_bytes,
        file_name=receipt_filename,
        mime="application/json",
        key="cp30_download_receipt_btn",
        help="Unsigned local consistency receipt in canonical JSON (UTF-8, sorted keys).",
        use_container_width=True,
    )


def _render_unavailable_view(lang_code: str) -> None:
    examples = get_curated_fixture_examples(lang_code)
    ambig_ex, clear_ex = examples[1], examples[0]
    raw = str(st.session_state.get("cp30_unavailable_text", ""))
    is_truncated = len(raw) > MAX_UNAVAILABLE_PREVIEW_CHARS
    display_raw = raw[:MAX_UNAVAILABLE_PREVIEW_CHARS] + "…" if is_truncated else raw
    meta_note = (
        f"Not scored in offline mode · Showing first {MAX_UNAVAILABLE_PREVIEW_CHARS} of {len(raw):,} characters"
        if is_truncated
        else "Not scored in offline mode"
    )
    render_ai_orb("unavailable", label="Unavailable in offline demo", compact=True)
    with st.container(border=True):
        st.markdown(
            '<div class="ci-cp30-section-title">Live analysis is unavailable in this demonstration.</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            '<p class="ci-cp30-section-sub">'
            "This public offline demo only evaluates curated sample requests — it does not "
            "substitute an unrelated example for custom text. No external action has occurred."
            "</p>",
            unsafe_allow_html=True,
        )
        if raw:
            st.markdown(
                '<div class="ci-cp30-utterance-box">'
                f'<p class="ci-cp30-utterance-text" lang="{_esc(lang_code)}">{_esc(display_raw)}</p>'
                f'<p class="ci-cp30-utterance-meta">{_esc(meta_note)}</p>'
                "</div>",
                unsafe_allow_html=True,
            )
        c1, c2, c3 = st.columns(3, gap="small")
        with c1:
            st.button(
                "Try ambiguous example",
                key="cp30_unavail_ambig",
                type="primary",
                use_container_width=True,
                on_click=_cb_load_and_run_text,
                args=(ambig_ex.utterance, ambig_ex.fixture_id),
            )
        with c2:
            st.button(
                "Try clear example",
                key="cp30_unavail_clear",
                type="secondary",
                use_container_width=True,
                on_click=_cb_load_and_run_text,
                args=(clear_ex.utterance, clear_ex.fixture_id),
            )
        with c3:
            st.button(
                "Edit request",
                key="cp30_unavail_edit",
                type="secondary",
                use_container_width=True,
                on_click=edit_current_request,
            )


def _render_error_view(lang_code: str) -> None:
    msg = str(
        st.session_state.get(
            "cp30_error_message",
            "Please enter a request first. Click 'Try an example request' below to run "
            "a supported sample, or 'Back to Home' to type your own.",
        )
    )
    ambig_ex = get_curated_fixture_examples(lang_code)[1]
    render_ai_orb("error", label="Needs attention", compact=True)
    with st.container(border=True):
        st.markdown('<div class="ci-cp30-section-title">We need a request to continue.</div>', unsafe_allow_html=True)
        render_notice_banner(
            "No external action occurred",
            msg,
            variant="danger",
            show_dot=True,
        )
        c1, c2 = st.columns(2, gap="small")
        with c1:
            st.button(
                "Try an example request",
                key="cp30_err_try_example",
                type="primary",
                use_container_width=True,
                on_click=_cb_load_and_run_text,
                args=(ambig_ex.utterance, ambig_ex.fixture_id),
            )
        with c2:
            st.button(
                "Back to Home",
                key="cp30_err_home",
                type="secondary",
                use_container_width=True,
                on_click=reset_active_request,
            )


def render_primary_flow(taxonomy_id: str) -> None:
    """Render the active primary user experience (Home / Clarification / Result / Error)."""
    lang_code = str(st.session_state.get("cp30_language_code", "ta-IN"))
    if st.session_state.get("cp30_last_taxonomy") not in (None, taxonomy_id):
        reset_active_request(clear_composer=True, navigate_home=False)
    st.session_state["cp30_last_taxonomy"] = taxonomy_id

    if lang_code not in LANGUAGE_CODES:
        reset_active_request(clear_composer=True, navigate_home=False)
        st.session_state["cp30_ui_state"] = "UNAVAILABLE"
        st.warning("UNAVAILABLE · This language has no offline routing evidence. Choose a supported language in Advanced.")
        return
    _render_compact_header(lang_code)

    state = str(st.session_state.get("cp30_ui_state", "HOME"))
    pathway = str(st.session_state.get("cp30_active_pathway", "text"))

    if state == "ERROR":
        _render_error_view(lang_code)
        return
    if state == "UNAVAILABLE":
        _render_unavailable_view(lang_code)
        return
    if state == "INPUT" and pathway == "voice_fixture":
        _render_voice_intake(lang_code)
        return
    if state == "INPUT" and pathway in ("document_fixture", "document_injection_fixture"):
        _render_document_intake(lang_code)
        return
    if state in ("PROCESSING", "CLARIFICATION_REQUIRED", "HUMAN_SELECTION_RECORDED", "RESULT"):
        try:
            wb, matched = _evaluate_active(lang_code, taxonomy_id)
            outcome_kind = classify_workbench_outcome(wb, matched)
        except WorkbenchUnavailable:
            raw = st.session_state.get("cp30_active_text") or st.session_state.get("cp30_active_fixture_doc_text")
            reset_active_request(clear_composer=False, navigate_home=False)
            st.session_state["cp30_unavailable_text"] = raw or ""
            st.session_state["cp30_ui_state"] = "UNAVAILABLE"
            _render_unavailable_view(lang_code)
            return
        except Exception:
            _render_runtime_error_card(
                "Unable to evaluate this request safely.",
                "An unexpected offline evaluation error occurred. No external action was executed.",
                key_prefix="cp30_eval_err",
            )
            return
        st.session_state["cp30_active_outcome_kind"] = outcome_kind
        if outcome_kind == "GENUINELY_AMBIGUOUS" and not bool(
            st.session_state.get("cp30_human_confirmed", False)
        ):
            st.session_state["cp30_ui_state"] = "CLARIFICATION_REQUIRED"
            _render_clarification_view(lang_code, taxonomy_id, wb)
        else:
            st.session_state["cp30_ui_state"] = "RESULT"
            _render_result_view(lang_code, taxonomy_id, wb, outcome_kind)
        return

    _render_home_view(lang_code, taxonomy_id)


def render_recent_requests_page() -> None:
    """Render privacy-conscious session-only recent requests history."""
    st.markdown('<div class="ci-cp30-section-title">Recent requests</div>', unsafe_allow_html=True)
    st.markdown(
        '<p class="ci-cp30-section-sub">'
        "Stored in memory for this browser session only. Cleared automatically when you reload "
        "or click Clear history."
        "</p>",
        unsafe_allow_html=True,
    )
    items: list[dict[str, Any]] = list(st.session_state.get("cp30_recent_requests") or [])
    if not items:
        with st.container(border=True):
            st.write("No requests in this session yet.")
            st.button(
                "Start a new request",
                key="cp30_recent_start_btn",
                type="primary",
                on_click=reset_active_request,
            )
        return

    for idx, item in enumerate(items):
        with st.container(border=True):
            c_txt, c_btn = st.columns([4.0, 1.0], gap="small", vertical_alignment="center")
            with c_txt:
                st.markdown(f"**{_escape_markdown(item.get('request_text', ''))}**")
                st.caption(
                    f"{item.get('language_label', item.get('language_code', ''))} · "
                    f"Verdict: {item.get('verdict', 'REVIEW')} · "
                    f"Clarification: {item.get('clarification_label', 'None')} · "
                    "No external action executed"
                )
            with c_btn:
                st.button(
                    "Reopen",
                    key=f"cp30_recent_reopen_{idx}",
                    type="secondary",
                    use_container_width=True,
                    on_click=_cb_reopen_recent_request,
                    args=(item,),
                )
    st.button(
        "Clear session history",
        key="cp30_clear_history_btn",
        type="secondary",
        on_click=clear_recent_requests,
    )


def render_how_it_works_page() -> None:
    """Render plain-language 3-step explanation without statistical jargon."""
    st.markdown('<div class="ci-cp30-section-title">How ConformaIndic works</div>', unsafe_allow_html=True)
    st.markdown(
        '<p class="ci-cp30-section-sub">'
        "Designed to prevent guesswork in multilingual requests before anything acts on your behalf."
        "</p>",
        unsafe_allow_html=True,
    )
    c1, c2, c3 = st.columns(3, gap="medium")
    with c1:
        with st.container(border=True):
            st.markdown("### 1. Understand")
            st.write(
                "Share a request in any of 10 Indian languages or English. "
                "This public demo uses curated offline examples with zero live API calls."
            )
    with c2:
        with st.container(border=True):
            st.markdown("### 2. Clarify when unsure")
            st.write(
                "If a request could mean two different things, ConformaIndic pauses and asks "
                "a simple question instead of guessing."
            )
    with c3:
        with st.container(border=True):
            st.markdown("### 3. Stay in control")
            st.write(
                "No external action runs automatically. Your confirmation is recorded alongside "
                "the original decision so every step stays transparent."
            )
    st.button(
        "Try an example now",
        key="cp30_hiw_try_btn",
        type="primary",
        on_click=reset_active_request,
    )
    st.caption(
        "For probability vectors, calibration status, policy comparisons, and integration evidence, "
        "open Advanced workspace from the sidebar."
    )
