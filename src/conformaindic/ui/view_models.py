"""Typed plain-language presentation view-models for ConformaIndic CP30.

Strictly consumes existing backend objects (``WorkbenchResult``, ``DecisionResult``,
``CuratedFixtureExample``, ``sha256_canonical``) without duplicating probability,
calibration, conformal, routing-policy, or receipt-verification math.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from conformaindic.app_service import WorkbenchResult
from conformaindic.data.app_examples import CuratedFixtureExample
from conformaindic.data.languages import APP_LANGUAGES
from conformaindic.governance.contracts import DecisionOutcome
from conformaindic.governance.integrity import (
    UNSIGNED_HASH_DISCLAIMER,
    sha256_canonical,
)
from conformaindic.science import p0_evidence

OutcomeKind = Literal[
    "GENUINELY_AMBIGUOUS",
    "CLEAR_BUT_UNCERTIFIED",
    "ABSTAIN_OR_UNSUPPORTED",
    "ACCEPTED_ROUTING",
]

# Static verified welcome greetings across the 11 supported languages (10 Indian + English).
# Interface chrome remains in English; greetings & sample requests match the chosen language.
NATIVE_GREETINGS: dict[str, str] = {
    "en-US": "Hello",
    "ta-IN": "வணக்கம்",
    "kn-IN": "ನಮಸ್ಕಾರ",
    "hi-IN": "नमस्ते",
    "te-IN": "నమస్కారం",
    "ml-IN": "നമസ്കാരം",
    "bn-IN": "নমস্কার",
    "mr-IN": "नमस्कार",
    "gu-IN": "નમસ્તે",
    "pa-IN": "ਸਤ ਸ੍ਰੀ ਅਕਾਲ",
    "od-IN": "ନମସ୍କାର",
}

_FRIENDLY_LANGUAGE_NAMES: dict[str, str] = {
    lang.code: (
        f"{lang.native_name} · {lang.name}"
        if lang.native_name != lang.name
        else lang.name
    )
    for lang in APP_LANGUAGES
}

LANGUAGE_CODES: tuple[str, ...] = tuple(lang.code for lang in APP_LANGUAGES)

_AMBIGUOUS_ENGLISH_GLOSS: dict[str, str] = {
    "kn-IN": "Check my shopping list AND whether I have any reminder tomorrow.",
    "ta-IN": "Check my shopping list AND whether I have any reminder tomorrow.",
    "hi-IN": "Check my shopping list AND whether I have any reminder tomorrow.",
    "en-US": "Check what is on my shopping list and whether I have a reminder tomorrow.",
}

_HUMAN_INTENT_LABELS: dict[str, str] = {
    "lists": "Shopping list",
    "lists_query": "Shopping list",
    "calendar": "Calendar / reminder",
    "calendar_query": "Calendar / reminder",
    "calendar_set": "Set a calendar reminder",
    "alarm": "Alarm",
    "alarm_set": "Set an alarm",
    "alarm_query": "Check an alarm",
    "play": "Play music",
    "play_music": "Play music",
    "weather": "Weather",
    "weather_query": "Check the weather",
    "datetime": "Date & time",
    "transport": "Transport",
    "transport_taxi": "Book a cab",
    "email": "Email",
    "qa": "Question",
}

UNSIGNED_RECEIPT_NOTE = (
    "Unsigned local consistency hash only — NOT authenticated provider provenance."
)


def friendly_language_label(code: str) -> str:
    """Return a human-friendly language label without requiring locale-code knowledge."""
    return _FRIENDLY_LANGUAGE_NAMES.get(code, code)


def greeting_for_language(code: str) -> str:
    """Return the static verified greeting for the chosen language."""
    return NATIVE_GREETINGS.get(code, NATIVE_GREETINGS["en-US"])


def human_intent_name(raw_label: str | None) -> str:
    """Translate technical taxonomy identifiers into plain user-facing words."""
    if not raw_label:
        return "unclear request"
    if raw_label in _HUMAN_INTENT_LABELS:
        return _HUMAN_INTENT_LABELS[raw_label]
    return raw_label.replace("_", " ").capitalize()


def top_two_candidates(wb: WorkbenchResult) -> tuple[tuple[str, float], tuple[str, float]]:
    """Return the top two (label, raw_probability) pairs from the evaluated record."""
    ordered = sorted(
        wb.record.probabilities.items(),
        key=lambda kv: kv[1],
        reverse=True,
    )
    first = ordered[0] if ordered else ("unknown", 0.0)
    second = ordered[1] if len(ordered) > 1 else ("other", 0.0)
    return (str(first[0]), float(first[1])), (str(second[0]), float(second[1]))


def classify_workbench_outcome(
    wb: WorkbenchResult,
    matched_example: CuratedFixtureExample | None = None,
) -> OutcomeKind:
    """Distinguish decision semantics faithfully (NEVER conflate REVIEW with ambiguity).

    - ``ABSTAIN`` -> ``ABSTAIN_OR_UNSUPPORTED``
    - ``ACCEPT`` -> ``ACCEPTED_ROUTING``
    - ``REVIEW`` with genuine dual-intent / narrow margin (< 0.35) -> ``GENUINELY_AMBIGUOUS``
    - ``REVIEW`` with clear single-intent high margin -> ``CLEAR_BUT_UNCERTIFIED``
    """
    outcome = wb.decision.outcome
    if outcome == DecisionOutcome.ABSTAIN:
        return "ABSTAIN_OR_UNSUPPORTED"
    if outcome == DecisionOutcome.ACCEPT:
        return "ACCEPTED_ROUTING"

    is_ambiguous_fixture = (
        matched_example is not None and "ambiguous" in matched_example.fixture_id.lower()
    )
    if is_ambiguous_fixture or float(wb.top_two_margin) < 0.35:
        return "GENUINELY_AMBIGUOUS"
    return "CLEAR_BUT_UNCERTIFIED"


@dataclass(frozen=True)
class ClarificationOption:
    key: str
    label: str
    description: str


def build_clarification_options(wb: WorkbenchResult) -> tuple[ClarificationOption, ...]:
    """Build grounded clarification choices strictly from the actual top-2 candidates."""
    (top_lbl, _top_p), (sec_lbl, _sec_p) = top_two_candidates(wb)
    top_human = human_intent_name(top_lbl)
    sec_human = human_intent_name(sec_lbl)
    return (
        ClarificationOption(
            key="both",
            label=f"Both: {top_human} and {sec_human}",
            description=f"Handle both parts ({top_lbl} + {sec_lbl}).",
        ),
        ClarificationOption(
            key="top_only",
            label=f"{top_human} only",
            description=f"Focus only on {top_lbl}.",
        ),
        ClarificationOption(
            key="runner_up_only",
            label=f"{sec_human} only",
            description=f"Focus only on {sec_lbl}.",
        ),
        ClarificationOption(
            key="none_of_these",
            label="None of these — ask me again",
            description="Do not choose any of the suggested interpretations.",
        ),
    )


def build_plain_clarification_question(
    wb: WorkbenchResult,
    language_code: str,
) -> tuple[str, str]:
    """Return a concise plain-language clarification headline & explanation."""
    (top_lbl, _), (sec_lbl, _) = top_two_candidates(wb)
    top_h = human_intent_name(top_lbl)
    sec_h = human_intent_name(sec_lbl)
    headline = "I need a little clarification."
    body = (
        f"This request appears to involve both {top_h.lower()} and {sec_h.lower()}. "
        "Please choose what you meant before anything proceeds."
    )
    gloss = _AMBIGUOUS_ENGLISH_GLOSS.get(language_code)
    if gloss and language_code != "en-US":
        body = f"{body} (Sample meaning: {gloss})"
    return headline, body


def build_advisory_presentation(wb: WorkbenchResult) -> dict[str, Any]:
    """Return plain-language advisory summary without overriding deterministic governance."""
    (top_lbl, top_p), (sec_lbl, sec_p) = top_two_candidates(wb)
    adv = wb.advisory_explanation
    never_overrides = adv.never_overrides_verdict if adv is not None else True
    return {
        "title": "Why am I being asked?",
        "plain_reason": (
            f"The top two possible interpretations — {human_intent_name(top_lbl)} "
            f"({top_p * 100:.0f}%) and {human_intent_name(sec_lbl)} ({sec_p * 100:.0f}%) — "
            "are close enough that guessing could trigger the wrong action. "
            "Also, scientific certification is off in this offline demonstration."
        ),
        "raw_advisory_text": (
            adv.text if adv is not None else "No advisory note attached."
        ),
        "never_overrides_verdict": never_overrides,
        "source_note": (
            "Offline sample advisory note (NOT live Sarvam 105B). "
            "Advisory text explains the verdict and cannot override it."
        ),
    }


def build_cp30_resolution_receipt(
    *,
    wb: WorkbenchResult,
    fixture_id: str | None,
    language_code: str,
    taxonomy_id: str,
    outcome_kind: OutcomeKind,
    clarification_key: str | None,
    clarification_label: str | None,
    reviewer_note_text: str | None = None,
    reviewer_note_locale: str | None = None,
) -> dict[str, Any]:
    """Build an unsigned local consistency receipt bound by canonical SHA-256."""
    if (
        wb.fixture_match_status != "MATCHED_CURATED_FIXTURE"
        or wb.language_tier == "unsupported"
        or not wb.fixture_id
        or wb.fixture_id != fixture_id
        or wb.language_code != language_code
        or wb.taxonomy_id != taxonomy_id
    ):
        raise ValueError("UNAVAILABLE: receipt requires matching offline evidence.")
    record_sha = sha256_canonical(wb.record.to_dict())
    cleaned_note = (reviewer_note_text or "").strip()
    note_payload: dict[str, Any] | None = None
    if cleaned_note:
        note_payload = {
            "text": cleaned_note,
            "dictation_locale": reviewer_note_locale,
            "can_override_decision": False,
        }

    clar_payload: dict[str, Any] | None = None
    if clarification_key is not None and clarification_label is not None:
        clar_payload = {
            "key": str(clarification_key),
            "label": str(clarification_label),
        }

    bound: dict[str, Any] = {
        "schema_version": "conformaindic-cp30-resolution-receipt-v1",
        "fixture_id": str(fixture_id or "unspecified"),
        "language_code": str(language_code),
        "taxonomy_id": str(taxonomy_id),
        "outcome_kind": str(outcome_kind),
        "probability_record_sha256": record_sha,
        "original_statistical_verdict": {
            "outcome": wb.decision.outcome.value,
            "recommended_label": wb.decision.recommended_label,
            "reason_codes": list(wb.decision.reason_codes),
            "is_certified_accept": bool(wb.decision.is_certified_accept),
            "approved_plan_sha256": p0_evidence.APPROVED_PLAN_SHA256,
        },
        "human_clarification_selection": clar_payload,
        "reviewer_note": note_payload,
        "execution_authorization": {
            "can_execute_external_action": bool(
                wb.decision.execution_authorization.can_execute_external_action
            ),
            "mode": "ROUTING_ONLY_OFFLINE_FIXTURE",
        },
    }
    return {
        **bound,
        "receipt_sha256": sha256_canonical(bound),
        "disclaimer": UNSIGNED_RECEIPT_NOTE,
        "unsigned_hash_disclaimer": UNSIGNED_HASH_DISCLAIMER,
    }


def build_result_presentation(
    *,
    wb: WorkbenchResult,
    outcome_kind: OutcomeKind,
    human_clarification_label: str | None = None,
) -> dict[str, str]:
    """Build honest plain-language final outcome summary answering all 3 user questions."""
    (top_lbl, _top_p), _ = top_two_candidates(wb)
    top_human = human_intent_name(wb.decision.recommended_label or top_lbl)
    verdict_val = wb.decision.outcome.value
    can_exec = bool(wb.decision.execution_authorization.can_execute_external_action)
    exec_text = (
        "No external action has been executed."
        if not can_exec
        else "External action authorization enabled."
    )

    if outcome_kind == "GENUINELY_AMBIGUOUS" and human_clarification_label:
        return {
            "headline": "Your clarification has been recorded.",
            "understood": f"Likely related to {top_human} (multiple interpretations were possible).",
            "confirmed": human_clarification_label,
            "decision_status": (
                f"Original verdict remains {verdict_val} (uncertified offline demo — "
                "your selection does not certify or replace the model verdict)."
            ),
            "external_action": exec_text,
            "orb_state": "recorded",
            "orb_label": "Clarification recorded · No external action",
        }
    if outcome_kind == "CLEAR_BUT_UNCERTIFIED":
        return {
            "headline": f"Understood: {top_human} (held for review).",
            "understood": f"This request clearly points to {top_human}. No clarification is needed.",
            "confirmed": "No clarification required.",
            "decision_status": (
                f"Original verdict is {verdict_val} because scientific certification is off "
                "in this public offline demonstration (not because your request was unclear)."
            ),
            "external_action": exec_text,
            "orb_state": "recorded",
            "orb_label": "Request understood · Held for review",
        }
    if outcome_kind == "ABSTAIN_OR_UNSUPPORTED":
        return {
            "headline": "Unable to route safely.",
            "understood": "The system chose not to guess the intent of this request.",
            "confirmed": human_clarification_label or "No automated interpretation selected.",
            "decision_status": f"Original verdict is {verdict_val} (uncertified offline demo).",
            "external_action": exec_text,
            "orb_state": "unavailable",
            "orb_label": "Held safely · No external action",
        }
    return {
        "headline": f"Understood: {top_human} (routing only).",
        "understood": f"The request points to {top_human}.",
        "confirmed": human_clarification_label or "No additional clarification needed.",
        "decision_status": f"Original verdict is {verdict_val}.",
        "external_action": exec_text,
        "orb_state": "recorded",
        "orb_label": "Understood · No external action",
    }
