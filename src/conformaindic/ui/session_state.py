"""Explicit UI state machine and privacy-conscious session storage for CP30.

All request history lives strictly in memory inside ``st.session_state`` for the
active browser session only (capped to the last 5 items, cleared on reset/reload,
zero disk or persistent browser storage).
"""

from __future__ import annotations

from typing import Any, Literal

import streamlit as st

from conformaindic.data.taxonomy import TAXONOMY_ID_SCENARIOS_18

UIState = Literal[
    "HOME",
    "INPUT",
    "PROCESSING",
    "CLARIFICATION_REQUIRED",
    "HUMAN_SELECTION_RECORDED",
    "RESULT",
    "UNAVAILABLE",
    "ERROR",
]

PRIMARY_NAV_ITEMS: tuple[str, ...] = (
    "Home",
    "New request",
    "Recent requests",
    "How it works",
    "Advanced workspace",
)

# Extensible modality registry so future separately approved pathways (e.g. Voice Agents)
# can register cleanly without redesigning the primary workspace shell.
SUPPORTED_MODALITIES: tuple[tuple[str, str, str], ...] = (
    ("text", "Text", "Curated text examples (offline fixture demo)"),
    ("voice_fixture", "Sample voice", "Curated transcript fixture (no live microphone)"),
    ("document_fixture", "Sample document", "Curated untrusted extract (no live upload)"),
)

MAX_RECENT_REQUESTS = 5
DEFAULT_LANGUAGE_CODE = "ta-IN"
DEFAULT_TAXONOMY_ID = TAXONOMY_ID_SCENARIOS_18

_BOOL_TRANSIENT_KEYS: frozenset[str] = frozenset(
    {
        "cp30_human_confirmed",
        "cp30_reviewer_note_enabled",
        "cp30_reviewer_note_confirmed",
        "cp30_enable_translate",
        "cp30_enable_audio",
        "cp30_opt_translate_enabled",
        "cp30_opt_audio_enabled",
        "cp30_opt_reviewer_note_enabled",
        "cp30_opt_reviewer_note_confirmed",
        "cp30_speech_confirmed",
        "cp30_doc_confirmed",
        "cp30_include_injection",
    }
)

_TRANSIENT_KEYS: tuple[str, ...] = (
    "cp30_active_text",
    "cp30_active_fixture_doc_text",
    "cp30_active_pathway",
    "cp30_active_fixture_id",
    "cp30_active_outcome_kind",
    "cp30_clarification_key",
    "cp30_committed_clarification_key",
    "cp30_clarification_reprompt_note",
    "cp30_human_confirmed",
    "cp30_reviewer_note_enabled",
    "cp30_reviewer_note_text",
    "cp30_reviewer_note_confirmed",
    "cp30_enable_translate",
    "cp30_enable_audio",
    "cp30_opt_translate_enabled",
    "cp30_opt_audio_enabled",
    "cp30_opt_reviewer_note_enabled",
    "cp30_opt_reviewer_note_text",
    "cp30_opt_reviewer_note_confirmed",
    "cp30_speech_confirmed",
    "cp30_doc_confirmed",
    "cp30_include_injection",
    "cp30_error_message",
    "cp30_unavailable_text",
    "cp30_last_recorded_result_sig",
    "cp30_last_submit_sig",
)


def init_cp30_state() -> None:
    """Initialize CP30 session keys idempotently."""
    defaults: dict[str, Any] = {
        "cp30_nav": "Home",
        "cp30_ui_state": "HOME",
        "cp30_language_code": DEFAULT_LANGUAGE_CODE,
        "cp30_taxonomy_id": DEFAULT_TAXONOMY_ID,
        "cp30_composer_text": "",
        "cp30_active_text": "",
        "cp30_active_fixture_doc_text": "",
        "cp30_active_pathway": "text",
        "cp30_active_fixture_id": None,
        "cp30_active_outcome_kind": None,
        "cp30_clarification_key": "both",
        "cp30_committed_clarification_key": None,
        "cp30_clarification_reprompt_note": "",
        "cp30_human_confirmed": False,
        "cp30_opt_translate_enabled": False,
        "cp30_opt_audio_enabled": False,
        "cp30_opt_reviewer_note_enabled": False,
        "cp30_opt_reviewer_note_text": "",
        "cp30_opt_reviewer_note_confirmed": False,
        "cp30_speech_confirmed": False,
        "cp30_doc_confirmed": False,
        "cp30_include_injection": False,
        "cp30_error_message": "",
        "cp30_unavailable_text": "",
        "cp30_recent_requests": [],
        "cp30_last_language_code": DEFAULT_LANGUAGE_CODE,
        "cp30_last_taxonomy": None,
        "cp30_last_recorded_result_sig": None,
        "cp30_last_submit_sig": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def reset_active_request(*, clear_composer: bool = True, navigate_home: bool = True) -> None:
    """Clear active evaluation, clarification, and receipt state so no stale data leaks."""
    for key in _TRANSIENT_KEYS:
        if key in _BOOL_TRANSIENT_KEYS:
            st.session_state[key] = False
        elif key == "cp30_active_pathway":
            st.session_state[key] = "text"
        elif key == "cp30_clarification_key":
            st.session_state[key] = "both"
        elif key in (
            "cp30_active_fixture_id",
            "cp30_active_outcome_kind",
            "cp30_committed_clarification_key",
            "cp30_last_recorded_result_sig",
            "cp30_last_submit_sig",
        ):
            st.session_state[key] = None
        else:
            st.session_state[key] = ""
    if clear_composer:
        st.session_state["cp30_composer_text"] = ""
    st.session_state["cp30_ui_state"] = "HOME"
    if navigate_home:
        st.session_state["cp30_nav"] = "Home"


def edit_current_request() -> None:
    """Return to the composer pre-filled with the active request and wipe old decisions."""
    active = str(
        st.session_state.get("cp30_active_text")
        or st.session_state.get("cp30_active_fixture_doc_text")
        or st.session_state.get("cp30_unavailable_text")
        or ""
    )
    reset_active_request(clear_composer=False, navigate_home=True)
    st.session_state["cp30_composer_text"] = active
    st.session_state["cp30_ui_state"] = "INPUT"


def record_recent_request(entry: dict[str, Any]) -> None:
    """Append a privacy-conscious in-memory history entry (session-only, max 5)."""
    existing = list(st.session_state.get("cp30_recent_requests") or [])
    entry_pathway = entry.get("pathway") or entry.get("modality") or "text"
    deduped = [
        item
        for item in existing
        if not (
            item.get("request_text") == entry.get("request_text")
            and item.get("language_code") == entry.get("language_code")
            and item.get("taxonomy_id") == entry.get("taxonomy_id")
            and (item.get("pathway") or item.get("modality") or "text") == entry_pathway
            and item.get("fixture_id") == entry.get("fixture_id")
        )
    ]
    deduped.insert(0, entry)
    st.session_state["cp30_recent_requests"] = deduped[:MAX_RECENT_REQUESTS]


def clear_recent_requests() -> None:
    """Clear current-session request history."""
    st.session_state["cp30_recent_requests"] = []
