"""Viveka AI V2 typed, offline-only API extension mounted under ``/api/v2/*``.

Connects the Viveka AI V2 React/Vite/TypeScript frontend directly to the existing
ConformaIndic scientific routines without modifying frozen protocols, worker digests,
or live-execution holds.

Strict invariants:
- Zero live Sarvam/Gemini/Veo API calls; ``external_actions_enabled = False``.
- Explicit provenance on every payload (``SYNTHETIC_DEMONSTRATION``, ``OFFLINE_FIXTURE_NOT_LIVE_API``,
  ``THEORETICAL_EXPLANATION``, ``PENDING_EVALUATION``, ``UNAVAILABLE``).
- Never reports undefined risk (``accepted == 0``) as ``0.0``; returns ``None``.
- Never fabricates empirical calibration quantiles, achieved coverage, or sample counts.
- Never pools global calibration data into language-specific Mondrian groups.
- Evaluates Fixed Threshold, Language-Aware Selective Prediction, and Mondrian APS
  as three independent policy branches (never a sequential waterfall).
"""

from __future__ import annotations

import math
from dataclasses import asdict
from typing import Any

from conformaindic import HARD_MAX_CALLS
from conformaindic.app_service import (
    DEFAULT_NOW_UTC,
    REASON_CODE_EXPLANATIONS,
    WorkbenchUnavailable,
    run_workbench,
)
from conformaindic.data.app_examples import (
    get_curated_fixture_examples,
    match_curated_fixture_example,
)
from conformaindic.data.languages import (
    APP_LANGUAGES,
    EXPLORATORY_LANGUAGE_CODES,
    PRIMARY_LANGUAGE_CODES,
    language_capability_matrix_rows,
)
from conformaindic.integrations.registry import STUDIO_HISTORY, VOICE_HISTORY, get_product_status_map
from conformaindic.governance.integrity import sha256_canonical
from conformaindic.ui.view_models import build_clarification_options, classify_workbench_outcome
from conformaindic.viveka_workflows import (
    attach_receipt, clarify, verify_receipt, restore_history, voice_sample, voice_respond, story_state, story_step,
)
from conformaindic.science import p0_evidence, p0_protocol
from conformaindic.science.calibration import scale_probabilities_temperature
from conformaindic.science.conformal import (
    CONFORMAL_NOTE,
    DEFAULT_CONFORMAL_METHOD,
    finite_sample_conformal_quantile,
    min_calibration_samples,
    nonconformity_scores,
)

# ---------------------------------------------------------------------------
# Deterministic Synthetic Lab Scores (explicitly NON-EMPIRICAL)
# Seeded/fixed arrays matching the Figma V2 159-item Tamil illustration and
# corresponding Hindi/Kannada/English educational distributions.
# ---------------------------------------------------------------------------

_LAB_LANG_META: dict[str, dict[str, Any]] = {
    "ta-IN": {
        "code": "ta-IN",
        "short": "Tamil",
        "native": "தமிழ்",
        "demo_selective_cutoff": 0.94,
        "script_review_status": "Pending native-speaker review",
        "empirical_available": False,
    },
    "hi-IN": {
        "code": "hi-IN",
        "short": "Hindi",
        "native": "हिन्दी",
        "demo_selective_cutoff": 0.88,
        "script_review_status": "Pending native-speaker review",
        "empirical_available": False,
    },
    "kn-IN": {
        "code": "kn-IN",
        "short": "Kannada",
        "native": "ಕನ್ನಡ",
        "demo_selective_cutoff": 0.91,
        "script_review_status": "Pending native-speaker review",
        "empirical_available": False,
    },
    "en-US": {
        "code": "en-US",
        "short": "English",
        "native": "English",
        "demo_selective_cutoff": 0.82,
        "script_review_status": "Owner-authored English copy",
        "empirical_available": False,
    },
}


def _build_synthetic_threshold_samples(locale: str) -> list[tuple[float, bool]]:
    """Return deterministic synthetic (confidence, is_correct) pairs for educational simulation.

    Tamil intentionally contains exactly 159 items with 49 >= 0.80 to stay faithful to
    the Figma V2 Interactive Lab reference (frame 3:60), while every value is explicitly
    tagged ``SYNTHETIC_DEMONSTRATION`` (never empirical Sarvam Prism measurements).
    """
    # 20 five-point histogram bins: [0,0.05), ..., [0.95,1.00]
    bin_counts: dict[str, list[int]] = {
        "ta-IN": [2, 4, 5, 7, 8, 5, 6, 8, 9, 10, 6, 9, 11, 11, 9, 0, 15, 14, 11, 9],  # 110 (<0.80) + 49 (>=0.80) = 159
        "hi-IN": [1, 1, 2, 3, 4, 4, 5, 6, 8, 9, 8, 9, 10, 11, 11, 10, 12, 13, 15, 17],
        "kn-IN": [2, 2, 3, 4, 5, 4, 5, 7, 8, 7, 7, 8, 10, 12, 12, 11, 10, 12, 13, 17],
        "en-US": [0, 1, 1, 1, 2, 2, 3, 3, 4, 5, 6, 7, 8, 9, 11, 12, 15, 18, 22, 27],
    }
    counts = bin_counts.get(locale, bin_counts["ta-IN"])
    samples: list[tuple[float, bool]] = []
    # Conservative Indic error profiles (synthetic illustration only)
    error_bias = {"ta-IN": 0.16, "hi-IN": 0.13, "kn-IN": 0.15, "en-US": 0.08}.get(locale, 0.14)
    for idx, count in enumerate(counts):
        low = idx * 0.05
        for j in range(count):
            score = round(min(0.995, low + (j + 0.5) / max(count, 1) * 0.048), 4)
            # Deterministic pseudo-correctness: higher score more likely correct, still imperfect
            true_prob = max(0.25, min(0.97, score - error_bias * (1.0 - 0.5 * score)))
            bucket_pos = (idx * 17 + j * 31) % 100
            is_correct = bucket_pos < int(round(true_prob * 100))
            samples.append((score, is_correct))
    return samples


# Curated V2 flagship & playground scenarios (explicitly SYNTHETIC_DEMONSTRATION)
V2_SYNTHETIC_SCENARIOS: list[dict[str, Any]] = [
    {
        "id": "transfer-ta",
        "key": "transfer",
        "category": "Banking · Missing transfer",
        "title": "Missing ₹10,000 transfer",
        "locale": "ta-IN",
        "language_label": "Tamil",
        "native_text": "நான் அனுப்பிய ₹10,000 இன்னும் வரவில்லை.",
        "english_gloss": "The ₹10,000 I sent still hasn't arrived.",
        "context_note": "The recipient has not received the transfer, but we do not yet know whether the sender's account was debited.",
        "provenance": "SYNTHETIC_DEMONSTRATION",
        "is_empirical": False,
        "is_live": False,
        "model_label": "Synthetic illustrative distribution (NOT Sarvam Prism output)",
        "candidates": [
            {"id": "credit_delayed", "label": "Credit delayed", "probability": 0.91, "description": "Funds left the sender account and are pending credit on the recipient side."},
            {"id": "debit_missing", "label": "Debit missing / not initiated", "probability": 0.06, "description": "The transfer may have failed before debiting the sender account."},
            {"id": "other_transfer_issue", "label": "Other transfer issue", "probability": 0.03, "description": "Wrong beneficiary details, reversal pending, or account limit hold."},
        ],
        "clarification_question": {
            "ta-IN": "உங்கள் கணக்கிலிருந்து பணம் கழிக்கப்பட்டதா?",
            "hi-IN": "क्या आपके खाते से पैसे कट गए हैं?",
            "kn-IN": "ನಿಮ್ಮ ಖಾತೆಯಿಂದ ಹಣ ಕಡಿತವಾಗಿದೆಯೇ?",
            "en-US": "Was the money deducted from your account?",
        },
        "clarification_options": [
            {"id": "debited", "label": "Yes, money was debited", "outcome_hint": "Verify recipient credit window and reference number before escalating."},
            {"id": "not_debited", "label": "No, not debited", "outcome_hint": "Do not file a delayed-credit dispute; help re-check initiation status."},
            {"id": "unsure", "label": "Not sure / check statement", "outcome_hint": "Hold automated action and suggest manual statement review."},
        ],
        "policy_context": {
            "fixed_threshold": 0.90,
            "selective_cutoff_by_locale": {"ta-IN": 0.94, "hi-IN": 0.88, "kn-IN": 0.91, "en-US": 0.82},
            "mondrian_target_coverage": 0.90,
            "mondrian_quantile_synthetic": 0.96,
            "mondrian_set_labels": ["Credit delayed", "Debit missing / not initiated"],
        },
    },
    {
        "id": "travel-hi",
        "key": "travel",
        "category": "Travel · Booking ambiguity",
        "title": "Cancel vs reschedule train ticket",
        "locale": "hi-IN",
        "language_label": "Hindi",
        "native_text": "मेरी कल की ट्रेन बदल दो या पैसे वापस कर दो।",
        "english_gloss": "Change tomorrow's train for me or refund the money.",
        "context_note": "Both rescheduling and refunding are requested conditionally; acting automatically could forfeit the seat.",
        "provenance": "SYNTHETIC_DEMONSTRATION",
        "is_empirical": False,
        "is_live": False,
        "model_label": "Synthetic illustrative distribution (NOT Sarvam Prism output)",
        "candidates": [
            {"id": "reschedule_booking", "label": "Reschedule booking", "probability": 0.58, "description": "Move the existing ticket to a later departure."},
            {"id": "cancel_and_refund", "label": "Cancel & refund", "probability": 0.34, "description": "Cancel tomorrow's ticket and initiate a refund."},
            {"id": "check_fare_rules", "label": "Check fare rules first", "probability": 0.08, "description": "Compare cancellation fee vs change fee before acting."},
        ],
        "clarification_question": {
            "en-US": "Would you like to reschedule the seat or cancel for a refund?",
            "hi-IN": "क्या आप टिकट की तारीख बदलना चाहते हैं या रद्द करके रिफंड लेना चाहते हैं?",
            "ta-IN": "பயண தேதியை மாற்ற வேண்டுமா அல்லது ரத்து செய்து பணம் திரும்பப் பெற வேண்டுமா?",
            "kn-IN": "ನೀವು ಟಿಕೆಟ್ ದಿನಾಂಕ ಬದಲಾಯಿಸಬೇಕಾ ಅಥವಾ ರದ್ದು ಮಾಡಿ ಮರುಪಾವತಿ ಬೇಕಾ?",
        },
        "clarification_options": [
            {"id": "reschedule", "label": "Reschedule only", "outcome_hint": "Keep the PNR active until the replacement train is confirmed."},
            {"id": "refund", "label": "Cancel & refund", "outcome_hint": "Show applicable fee summary before requesting final confirmation."},
            {"id": "fees", "label": "Compare fees first", "outcome_hint": "No booking change performed; present read-only fare policy."},
        ],
        "policy_context": {
            "fixed_threshold": 0.90,
            "selective_cutoff_by_locale": {"ta-IN": 0.94, "hi-IN": 0.88, "kn-IN": 0.91, "en-US": 0.82},
            "mondrian_target_coverage": 0.90,
            "mondrian_quantile_synthetic": 0.93,
            "mondrian_set_labels": ["Reschedule booking", "Cancel & refund"],
        },
    },
    {
        "id": "support-en",
        "key": "support",
        "category": "Customer support · Routing",
        "title": "Billing vs technical outage",
        "locale": "en-US",
        "language_label": "English",
        "native_text": "My card was charged twice and the app won't open my receipt.",
        "english_gloss": "My card was charged twice and the app won't open my receipt.",
        "context_note": "The message spans two separate support queues: duplicate billing and app receipt rendering.",
        "provenance": "SYNTHETIC_DEMONSTRATION",
        "is_empirical": False,
        "is_live": False,
        "model_label": "Synthetic illustrative distribution (NOT Sarvam Prism output)",
        "candidates": [
            {"id": "billing_dispute", "label": "Duplicate billing dispute", "probability": 0.67, "description": "Route to payments team to inspect duplicate authorization."},
            {"id": "technical_bug", "label": "Technical receipt error", "probability": 0.27, "description": "Route to app engineering to debug receipt viewer failure."},
            {"id": "account_access", "label": "Account login issue", "probability": 0.06, "description": "Verify session permissions."},
        ],
        "clarification_question": {
            "en-US": "Which issue should we prioritize first: duplicate charge or missing receipt?",
            "ta-IN": "இரட்டை கட்டணம் அல்லது ரசீது திறக்க முடியாதது — எதை முதலில் பார்க்க வேண்டும்?",
            "hi-IN": "पहले किस समस्या को हल करें: दो बार कटा शुल्क या रसीद न खुलना?",
            "kn-IN": "ಮೊದಲು ಯಾವ ಸಮಸ್ಯೆ ನೋಡಬೇಕು: ಎರಡು ಬಾರಿ ಶುಲ್ಕ ಅಥವಾ ರಸೀದಿ ತೆರೆಯುತ್ತಿಲ್ಲವೇ?",
        },
        "clarification_options": [
            {"id": "billing", "label": "Duplicate charge first", "outcome_hint": "Prepare billing ticket summary without issuing automatic refund."},
            {"id": "receipt", "label": "Receipt viewing issue", "outcome_hint": "Suggest read-only export troubleshooting steps."},
            {"id": "both", "label": "Flag both for review", "outcome_hint": "Hold automated routing and escalate dual-queue context."},
        ],
        "policy_context": {
            "fixed_threshold": 0.90,
            "selective_cutoff_by_locale": {"ta-IN": 0.94, "hi-IN": 0.88, "kn-IN": 0.91, "en-US": 0.82},
            "mondrian_target_coverage": 0.90,
            "mondrian_quantile_synthetic": 0.95,
            "mondrian_set_labels": ["Duplicate billing dispute", "Technical receipt error"],
        },
    },
    {
        "id": "services-kn",
        "key": "services",
        "category": "Government services · Forms",
        "title": "Address update vs new certificate",
        "locale": "kn-IN",
        "language_label": "Kannada",
        "native_text": "ನನ್ನ ವಿಳಾಸ ಬದಲಾವಣೆಗೆ ಯಾವ ದಾಖಲೆ ಬೇಕು?",
        "english_gloss": "Which document do I need to change my address?",
        "context_note": "Required documents differ depending on whether the citizen is updating an existing ID or applying for a new residence certificate.",
        "provenance": "SYNTHETIC_DEMONSTRATION",
        "is_empirical": False,
        "is_live": False,
        "model_label": "Synthetic illustrative distribution (NOT Sarvam Prism output)",
        "candidates": [
            {"id": "id_address_update", "label": "ID address update", "probability": 0.72, "description": "Modify address on an existing government ID card."},
            {"id": "residence_certificate", "label": "New residence certificate", "probability": 0.21, "description": "Apply for a new domicile or residence certificate."},
            {"id": "voter_roll", "label": "Electoral roll transfer", "probability": 0.07, "description": "Transfer polling registration to a new constituency."},
        ],
        "clarification_question": {
            "en-US": "Are you updating an existing ID card or applying for a new residence certificate?",
            "kn-IN": "ನೀವು ಇರುವ ಗುರುತಿನ ಚೀಟಿ ವಿಳಾಸ ಬದಲಾಯಿಸುತ್ತಿದ್ದೀರಾ ಅಥವಾ ಹೊಸ ನಿವಾಸ ಪ್ರಮಾಣಪತ್ರಕ್ಕೆ ಅರ್ಜಿ ಸಲ್ಲಿಸುತ್ತಿದ್ದೀರಾ?",
            "ta-IN": "தற்போதுள்ள அடையாள அட்டையில் முகவரி மாற்றுகிறீர்களா அல்லது புதிய இருப்பிட சான்றிதழா?",
            "hi-IN": "क्या आप मौजूदा पहचान पत्र का पता बदल रहे हैं या नया निवास प्रमाणपत्र बनवा रहे हैं?",
        },
        "clarification_options": [
            {"id": "id_update", "label": "Existing ID update", "outcome_hint": "Share proof-of-address checklist; no portal submission made."},
            {"id": "new_cert", "label": "New residence certificate", "outcome_hint": "List additional verification requirements."},
            {"id": "unsure_form", "label": "Not sure which form", "outcome_hint": "Recommend checking official helpdesk guidance."},
        ],
        "policy_context": {
            "fixed_threshold": 0.90,
            "selective_cutoff_by_locale": {"ta-IN": 0.94, "hi-IN": 0.88, "kn-IN": 0.91, "en-US": 0.82},
            "mondrian_target_coverage": 0.90,
            "mondrian_quantile_synthetic": 0.94,
            "mondrian_set_labels": ["ID address update", "New residence certificate"],
        },
    },
    {
        "id": "translation-ta",
        "key": "translation",
        "category": "Multilingual · Nuance",
        "title": "Code-mixed payment confirmation",
        "locale": "ta-IN",
        "language_label": "Tamil",
        "native_text": "நாளைக்கு payment hold ஆகுமா இல்ல cancel ஆகுமா?",
        "english_gloss": "Will the payment be put on hold tomorrow or cancelled?",
        "context_note": "Code-mixed phrasing combines English banking terms with Tamil grammar, raising uncertainty around intent polarity.",
        "provenance": "SYNTHETIC_DEMONSTRATION",
        "is_empirical": False,
        "is_live": False,
        "model_label": "Synthetic illustrative distribution (NOT Sarvam Prism output)",
        "candidates": [
            {"id": "payment_hold_query", "label": "Payment hold inquiry", "probability": 0.51, "description": "User asks whether a scheduled debit will be temporarily paused."},
            {"id": "payment_cancel_query", "label": "Payment cancellation inquiry", "probability": 0.43, "description": "User asks whether the scheduled debit will be permanently cancelled."},
            {"id": "general_schedule", "label": "Debit schedule question", "probability": 0.06, "description": "User wants to check cut-off times."},
        ],
        "clarification_question": {
            "en-US": "Are you asking to pause the payment temporarily or cancel it permanently?",
            "ta-IN": "கட்டணத்தை தற்காலிகமாக நிறுத்த விரும்புகிறீர்களா அல்லது நிரந்தரமாக ரத்து செய்ய விரும்புகிறீர்களா?",
            "hi-IN": "क्या आप भुगतान को अस्थायी रूप से रोकना चाहते हैं या स्थायी रूप से रद्द करना चाहते हैं?",
            "kn-IN": "ಪಾವತಿಯನ್ನು ತಾತ್ಕಾಲಿಕವಾಗಿ ನಿಲ್ಲಿಸಬೇಕಾ ಅಥವಾ ಶಾಶ್ವತವಾಗಿ ರದ್ದು ಮಾಡಬೇಕಾ?",
        },
        "clarification_options": [
            {"id": "hold", "label": "Temporary hold", "outcome_hint": "Explain pause window without altering mandate."},
            {"id": "cancel", "label": "Permanent cancellation", "outcome_hint": "Escalate for explicit mandate cancellation confirmation."},
        ],
        "policy_context": {
            "fixed_threshold": 0.90,
            "selective_cutoff_by_locale": {"ta-IN": 0.94, "hi-IN": 0.88, "kn-IN": 0.91, "en-US": 0.82},
            "mondrian_target_coverage": 0.90,
            "mondrian_quantile_synthetic": 0.95,
            "mondrian_set_labels": ["Payment hold inquiry", "Payment cancellation inquiry"],
        },
    },
]

_MULTILINGUAL_EQUIVALENTS: dict[str, dict[str, str]] = {
    "ta-IN": {
        "greeting": "வணக்கம்! தமிழில் ஒரு கேள்வியைப் பார்ப்போம்.",
        "request": "நான் அனுப்பிய ₹10,000 இன்னும் வரவில்லை.",
        "gloss": "The ₹10,000 I sent still hasn't arrived.",
        "clarify_prompt": "உங்கள் கணக்கிலிருந்து பணம் கழிக்கப்பட்டதா?",
        "note": "No verified empirical Tamil evaluation results are attached. Illustrates wording and uncertainty handling, not measured model performance.",
    },
    "hi-IN": {
        "greeting": "नमस्ते! आइए हिन्दी में एक अनुरोध देखें।",
        "request": "मैंने जो ₹10,000 भेजे थे, वे अभी तक नहीं पहुँचे।",
        "gloss": "The ₹10,000 I sent still hasn't arrived.",
        "clarify_prompt": "क्या आपके खाते से पैसे कट गए हैं?",
        "note": "No verified empirical Hindi evaluation results are attached. Illustrates wording and uncertainty handling, not measured model performance.",
    },
    "kn-IN": {
        "greeting": "ನಮಸ್ಕಾರ! ಕನ್ನಡದಲ್ಲಿ ಒಂದು ವಿನಂತಿಯನ್ನು ನೋಡೋಣ.",
        "request": "ನಾನು ಕಳುಹಿಸಿದ ₹10,000 ಇನ್ನೂ ಬಂದಿಲ್ಲ.",
        "gloss": "The ₹10,000 I sent still hasn't arrived.",
        "clarify_prompt": "ನಿಮ್ಮ ಖಾತೆಯಿಂದ ಹಣ ಕಡಿತವಾಗಿದೆಯೇ?",
        "note": "No verified empirical Kannada evaluation results are attached. Illustrates wording and uncertainty handling, not measured model performance.",
    },
    "en-US": {
        "greeting": "Hello — let's inspect one ambiguous request in English.",
        "request": "The ₹10,000 I sent still hasn't arrived.",
        "gloss": "English reference wording for the synthetic missing-transfer scenario.",
        "clarify_prompt": "Was the money deducted from your account?",
        "note": "No verified empirical English evaluation results are attached. Illustrates wording and uncertainty handling, not measured model performance.",
    },
}


def _evaluate_independent_policies(
    top_prob: float,
    locale: str,
    *,
    fixed_threshold: float = 0.90,
    selective_cutoff: float | None = None,
    mondrian_set: list[str] | None = None,
    mondrian_target_coverage: float = 0.90,
    mondrian_quantile: float | None = None,
    provenance: str = "SYNTHETIC_DEMONSTRATION",
) -> list[dict[str, Any]]:
    """Evaluate all three reliability policies independently on the same request.

    Never chains them as a waterfall, and never permanently binds a policy to one outcome.
    """
    if selective_cutoff is None:
        selective_cutoff = _LAB_LANG_META[locale]["demo_selective_cutoff"]
    if mondrian_set is None:
        mondrian_set = ["Top candidate"]

    # 1. Fixed global confidence threshold
    fixed_outcome = "Accept" if top_prob >= fixed_threshold else "Escalate"
    fixed_reason = (
        f"{top_prob * 100:.0f}% clears the fixed {fixed_threshold * 100:.0f}% global cutoff. "
        "One global threshold can behave differently across languages."
        if fixed_outcome == "Accept"
        else f"{top_prob * 100:.0f}% is below the fixed {fixed_threshold * 100:.0f}% global cutoff; automated action is withheld."
    )

    # 2. Language-aware selective prediction
    sel_outcome = "Accept" if top_prob >= selective_cutoff else "Escalate"
    sel_reason = (
        f"{top_prob * 100:.0f}% meets the illustrative {locale} selective cutoff ({selective_cutoff * 100:.0f}%)."
        if sel_outcome == "Accept"
        else f"{top_prob * 100:.0f}% is below the illustrative {locale} selective cutoff ({selective_cutoff * 100:.0f}%); held for review."
    )

    # 3. Mondrian APS conformal prediction set
    set_size = len(mondrian_set)
    if set_size == 1:
        conf_outcome = "Accept"
        conf_reason = f"Prediction set contains 1 label ({mondrian_set[0]}) at synthetic target {mondrian_target_coverage * 100:.0f}%."
    elif set_size >= 2:
        conf_outcome = "Clarify"
        conf_reason = f"{set_size} plausible labels remain inside the synthetic prediction set at target {mondrian_target_coverage * 100:.0f}%."
    else:
        conf_outcome = "Escalate"
        conf_reason = "Empty prediction set indicates unusual input; withhold automated action."

    return [
        {
            "policy_id": "fixed_threshold",
            "name": "Fixed confidence threshold",
            "revision": "illustrative-v1",
            "applicability": "Global single cutoff baseline (independent branch)",
            "inputs": {"raw_top_probability": top_prob, "threshold": fixed_threshold},
            "outcome": fixed_outcome,
            "reason": fixed_reason,
            "evidence_provenance": provenance,
            "is_certified": False,
        },
        {
            "policy_id": "language_aware_selective",
            "name": "Language-aware selective prediction",
            "revision": "illustrative-v1",
            "applicability": f"Per-language cutoff for {locale} (independent branch)",
            "inputs": {"raw_top_probability": top_prob, "locale": locale, "locale_cutoff": selective_cutoff},
            "outcome": sel_outcome,
            "reason": sel_reason,
            "evidence_provenance": provenance,
            "is_certified": False,
        },
        {
            "policy_id": "mondrian_aps",
            "name": "Mondrian APS conformal set",
            "revision": "aps-inclusive-v1",
            "applicability": f"Group-conditional label set for {locale} (independent branch)",
            "inputs": {
                "locale": locale,
                "target_coverage": mondrian_target_coverage,
                "quantile": mondrian_quantile,
                "prediction_set": mondrian_set,
                "set_size": set_size,
            },
            "outcome": conf_outcome,
            "reason": conf_reason,
            "evidence_provenance": provenance,
            "is_certified": False,
            "note": CONFORMAL_NOTE,
        },
    ]


def handle_v2_capabilities() -> tuple[int, dict[str, Any]]:
    return 200, {
        "product_name": "Viveka AI",
        "former_name": "ConformaIndic",
        "tagline": "Intelligence with judgment.",
        "mode": "PUBLIC_OFFLINE_ONLY",
        "live_sarvam_enabled": False,
        "external_actions_enabled": False,
        "empirical_runs_attached": False,
        "scientific_certification": False,
        "holds": {
            "APPROVED_PLAN_SHA256": p0_evidence.APPROVED_PLAN_SHA256,
            "HARD_MAX_CALLS": HARD_MAX_CALLS,
            "can_execute_external_action": False,
            "root_license": "WITHHELD_PENDING_OD_6",
            "content_studio_publication": "blocked",
            "approval_pins": None,
            "live_manifests": None,
        },
        "workflows": {
            "playground": "OFFLINE_FIXTURES_AND_SYNTHETIC_SCENARIOS",
            "voice": "SCRIPTED_TRANSCRIPT_ONLY",
            "audio_input": "UNAVAILABLE",
            "spoken_response": "UNAVAILABLE",
            "story": "SYNTHETIC_TRANSFER_ONLY",
            "history": "CLIENT_SESSION_ONLY",
            "receipt": "UNSIGNED_LOCAL_CONSISTENCY_ONLY",
        },
        "classifications": [
            {"feature": "Health & readiness", "class": "A", "status": "Supported via existing offline adapter & registry"},
            {"feature": "Fixture-based intent prediction & decision policy", "class": "B", "status": "Supported internally via app_service.run_workbench; exposed via thin /api/v2 adapter"},
            {"feature": "Temperature scaling (log-prob space)", "class": "B", "status": "Real math via science.calibration.scale_probabilities_temperature"},
            {"feature": "Conformal quantile & nonconformity scores", "class": "B", "status": "Real math via science.conformal on synthetic scores (empirical calibration unattached)"},
            {"feature": "Threshold / Risk–Coverage / Flagship ₹10,000 story", "class": "C", "status": "Local deterministic educational simulation (SYNTHETIC_DEMONSTRATION)"},
            {"feature": "Live Sarvam Prism / Saaras / Bulbul / Voice Agents / Dubbing", "class": "D", "status": "Requires external API key, owner approval pin, and authorization (disabled offline)"},
            {"feature": "Empirical held-out 90% coverage metrics & native-speaker review", "class": "E", "status": "Not yet executed / pending evaluation"},
        ],
    }


def _iter_all_curated_fixtures() -> list[tuple[str, Any]]:
    items: list[tuple[str, Any]] = []
    for code in (lang.code for lang in APP_LANGUAGES):
        for ex in get_curated_fixture_examples(code):
            items.append((code, ex))
    return items


def handle_v2_scenarios() -> tuple[int, dict[str, Any]]:
    fixtures = []
    for code, ex in _iter_all_curated_fixtures():
        fixtures.append({
            "fixture_id": ex.fixture_id,
            "language_code": code,
            "label": ex.label,
            "description": ex.description,
            "input_text": ex.utterance,
            "english_gloss": ex.english_translation,
            "provenance": "OFFLINE_FIXTURE_NOT_LIVE_API",
        })
    return 200, {
        "synthetic_scenarios": V2_SYNTHETIC_SCENARIOS,
        "backend_fixtures": fixtures,
        "provenance_note": "Synthetic V2 scenarios and offline backend fixtures are strictly non-empirical and never trigger live API calls.",
    }


def handle_v2_playground_analyze(payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    scenario_id = payload.get("scenario_id")
    fixture_id = payload.get("fixture_id")
    text = payload.get("text", "")
    locale = payload.get("locale", "ta-IN")
    if (
        set(payload) - {"scenario_id", "fixture_id", "text", "locale"}
        or type(locale) is not str or locale not in {lang.code for lang in APP_LANGUAGES}
        or type(text) is not str or len(text) > 2000
        or any(value is not None and (type(value) is not str or not value.strip())
               for value in (scenario_id, fixture_id))
        or (scenario_id and fixture_id)
        or not (scenario_id or fixture_id or text.strip())
    ):
        return 400, {"error_code": "INVALID_INPUT", "message": "Choose one supported example or enter text."}
    text = text.strip()

    # Path 1: Explicit synthetic V2 scenario (e.g., flagship banking transfer, travel, support)
    if isinstance(scenario_id, str) and scenario_id.strip():
        matched = next((s for s in V2_SYNTHETIC_SCENARIOS if s["id"] == scenario_id.strip()), None)
        if matched is None:
            return 404, {"error_code": "UNKNOWN_SCENARIO", "message": "Requested scenario was not found."}
        if locale != matched["locale"] or (text and text != matched["native_text"]):
            return 409, {"error_code": "INPUT_MISMATCH", "message": "The language or text differs from the selected scenario."}
        top = matched["candidates"][0]
        ctx = matched["policy_context"]
        policies = _evaluate_independent_policies(
            top["probability"],
            matched["locale"],
            fixed_threshold=ctx["fixed_threshold"],
            selective_cutoff=ctx["selective_cutoff_by_locale"].get(matched["locale"]),
            mondrian_set=ctx["mondrian_set_labels"],
            mondrian_target_coverage=ctx["mondrian_target_coverage"],
            mondrian_quantile=ctx["mondrian_quantile_synthetic"],
            provenance="SYNTHETIC_DEMONSTRATION",
        )
        return 200, attach_receipt({
            "status": "READY",
            "mode": "SYNTHETIC_DEMONSTRATION",
            "provenance": "SYNTHETIC_DEMONSTRATION",
            "is_empirical": False,
            "is_live": False,
            "scenario_id": matched["id"],
            "locale": matched["locale"],
            "input_text": matched["native_text"],
            "english_gloss": matched["english_gloss"],
            "context_note": matched["context_note"],
            "model_revision": "synthetic-illustrative-v2 (NOT Sarvam Prism)",
            "prediction_id": f"syn-{matched['id']}",
            "top_intent": top["label"],
            "raw_top_probability": top["probability"],
            "calibrated_available": False,
            "candidates": matched["candidates"],
            "policies": policies,
            "clarification_question": matched["clarification_question"].get(locale) or matched["clarification_question"]["en-US"],
            "clarification_options": matched["clarification_options"],
            "primary_decision": "Clarify" if len(ctx["mondrian_set_labels"]) >= 2 else policies[0]["outcome"],
            "external_action_taken": False,
            "human_reviewer_contacted": False,
            "can_execute_external_action": False,
            "backend_decision": None,
            "reason_codes": [],
        })

    # Path 2: Real backend fixture evaluation via app_service.run_workbench (strict CP35-R P1-05)
    matched_pair: tuple[str, Any] | None = None
    if fixture_id:
        found = next((ex for ex in get_curated_fixture_examples(locale) if ex.fixture_id == fixture_id), None)
        if found is None or (text and match_curated_fixture_example(locale, text) != found):
            return 409, {"error_code": "INPUT_MISMATCH", "message": "The language or text differs from the selected fixture."}
        matched_pair = (locale, found)
    elif text:
        found = match_curated_fixture_example(locale, text)
        if found is not None:
            matched_pair = (locale, found)

    if matched_pair is None:
        return 200, {
            "status": "UNAVAILABLE",
            "inference_succeeded": False,
            "mode": "PUBLIC_OFFLINE_ONLY",
            "provenance": "UNAVAILABLE",
            "is_empirical": False,
            "is_live": False,
            "locale": locale,
            "input_text": text,
            "message": "Arbitrary live text analysis is unavailable in offline public mode (no Sarvam Prism key active). Choose a validated offline fixture or a clearly labeled synthetic scenario.",
            "raw_top_probability": None,
            "calibrated_available": False,
            "can_execute_external_action": False,
            "receipt": None,
            "can_save_history": False,
            "candidates": [],
            "policies": [],
            "external_action_taken": False,
            "human_reviewer_contacted": False,
        }

    matched_locale, matched_fixture = matched_pair
    try:
        wb = run_workbench(
            text_input=matched_fixture.utterance,
            language_code=matched_locale,
            fixture_id=matched_fixture.fixture_id,
            taxonomy_id="massive-1.1-scenarios-18",
            enable_translate=False,
            now_utc=DEFAULT_NOW_UTC,
        )
    except WorkbenchUnavailable:
        return 200, {
            "status": "UNAVAILABLE",
            "inference_succeeded": False,
            "mode": "PUBLIC_OFFLINE_ONLY",
            "provenance": "UNAVAILABLE",
            "is_empirical": False,
            "is_live": False,
            "locale": locale,
            "input_text": text,
            "message": "This request could not be matched to an authorized offline fixture. No score was fabricated.",
            "raw_top_probability": None,
            "calibrated_available": False,
            "can_execute_external_action": False,
            "receipt": None,
            "can_save_history": False,
            "candidates": [],
            "policies": [],
            "external_action_taken": False,
            "human_reviewer_contacted": False,
        }

    probs = wb.record.ranked_options()
    top_label, top_prob = probs[0]
    candidates = [
        {"id": k, "label": k.replace("_", " ").title(), "probability": round(float(v), 4), "description": f"Offline fixture probability mass for {k}."}
        for k, v in probs[:5]
    ]
    decision_label = wb.decision.outcome.value
    if decision_label not in ("REVIEW", "ABSTAIN") or wb.decision.execution_authorization.can_execute_external_action:
        return 503, {"error_code": "POLICY_BLOCKED", "message": "Offline decision unavailable."}
    ambiguous = classify_workbench_outcome(wb, matched_fixture) == "GENUINELY_AMBIGUOUS"
    mapped_outcome = "Clarify" if ambiguous else "Escalate"
    # Demo thresholds are illustrative. Never infer a conformal prediction set
    # from the runner-up probability or report a fitted quantile for a fixture.
    policies = []
    if matched_locale in _LAB_LANG_META:
        policies = _evaluate_independent_policies(
            float(top_prob), matched_locale,
            mondrian_set=list(wb.aps_preview_set),
            provenance="SYNTHETIC_DEMONSTRATION",
        )
        policies[-1].update({
            "outcome": mapped_outcome,
            "applicability": "Illustrative APS preview only. No empirical calibration is attached.",
            "reason": "No calibrated set is available. The original decision requires review.",
        })
    options = [
        {"id": option.key, "label": option.label, "outcome_hint": option.description}
        for option in build_clarification_options(wb)
    ] if ambiguous else []
    prompts = {
        "ta-IN": "நீங்கள் எதைக் குறிப்பிடுகிறீர்கள்?",
        "hi-IN": "आपका मतलब क्या है?",
        "kn-IN": "ನೀವು ಯಾವುದನ್ನು ಉದ್ದೇಶಿಸಿದ್ದೀರಿ?",
        "en-US": "Which meaning did you intend?",
    }
    entropy_val = -sum(v * math.log(max(float(v), 1e-12)) for _, v in probs if float(v) > 0)
    return 200, attach_receipt({
        "status": "READY",
        "mode": "OFFLINE_FIXTURE_NOT_LIVE_API",
        "provenance": "OFFLINE_FIXTURE_NOT_LIVE_API",
        "is_empirical": False,
        "is_live": False,
        "fixture_id": matched_fixture.fixture_id,
        "locale": matched_locale,
        "input_text": matched_fixture.utterance,
        "english_gloss": matched_fixture.english_translation,
        "context_note": f"Evaluated by real backend decision contract ({decision_label}; offline fixture — NOT live Sarvam Prism).",
        "model_revision": f"{wb.record.taxonomy_id} (offline fixture)",
        "prediction_id": wb.record.record_id,
        "top_intent": top_label.replace("_", " ").title(),
        "raw_top_probability": round(float(top_prob), 4),
        "entropy_nats": round(float(entropy_val), 4),
        "calibrated_available": bool(wb.record.calibration_applied),
        "candidates": candidates,
        "policies": policies,
        "backend_decision": decision_label,
        "probability_record_sha256": sha256_canonical(wb.record.to_dict()),
        "clarification_question": prompts.get(matched_locale, prompts["en-US"]) if ambiguous else None,
        "clarification_options": options,
        "reason_codes": [
            {"code": c, "explanation": REASON_CODE_EXPLANATIONS.get(c, "Policy safeguard active.")}
            for c in wb.decision.reason_codes
        ],
        "primary_decision": mapped_outcome,
        "external_action_taken": False,
        "human_reviewer_contacted": False,
        "can_execute_external_action": bool(wb.decision.execution_authorization.can_execute_external_action),
    })


def handle_v2_lab_threshold(payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    locale = str(payload.get("locale") or "ta-IN")
    if locale not in _LAB_LANG_META:
        return 400, {"error_code": "INVALID_LOCALE", "message": "Choose Tamil, Hindi, Kannada, or English."}
    raw_threshold = payload.get("threshold", 0.80)
    try:
        if type(raw_threshold) not in (float, int):
            raise ValueError("Expected a number")
        threshold = float(raw_threshold)
    except (TypeError, ValueError, OverflowError):
        return 400, {"error_code": "INVALID_THRESHOLD", "message": "Threshold must be a finite number between 0 and 1."}
    if not math.isfinite(threshold) or not (0.0 <= threshold <= 1.0):
        return 400, {"error_code": "INVALID_THRESHOLD", "message": "Threshold must be between 0.0 and 1.0."}

    samples = _build_synthetic_threshold_samples(locale)
    def eligible(score: float, lo: float, hi: float, index: int) -> bool:
        return lo <= score < hi or (index == 19 and score == 1.0)

    bins = []
    for i in range(20):
        lo = round(i * 0.05, 2)
        hi = round((i + 1) * 0.05, 2)
        count = sum(1 for s, _ in samples if eligible(s, lo, hi, i))
        accepted_count = sum(
            1 for s, _ in samples if eligible(s, lo, hi, i) and s >= threshold
        )
        bins.append({
            "bin_start": lo, "bin_end": hi, "count": count,
            "accepted": count > 0 and accepted_count == count, "accepted_count": accepted_count,
        })

    accepted_items = [(s, ok) for s, ok in samples if s >= threshold]
    n_total = len(samples)
    n_acc = len(accepted_items)
    n_err = sum(1 for _, ok in accepted_items if not ok)
    coverage = n_acc / n_total if n_total > 0 else 0.0
    # Strict scientific rule: undefined risk (accepted == 0) MUST be None, never 0.0
    selective_risk = (n_err / n_acc) if n_acc > 0 else None

    return 200, {
        "experiment": "confidence_threshold",
        "provenance": "SYNTHETIC_DEMONSTRATION",
        "is_empirical": False,
        "locale": locale,
        "language_label": _LAB_LANG_META[locale]["short"],
        "threshold": round(threshold, 4),
        "total_items": n_total,
        "accepted_count": n_acc,
        "withheld_count": n_total - n_acc,
        "coverage": round(coverage, 4),
        "error_count": n_err,
        "selective_risk": round(selective_risk, 4) if selective_risk is not None else None,
        "bins": bins,
        "note": "Arbitrary cutoffs are illustrative only and are NOT statistically validated deployment thresholds.",
    }


def handle_v2_lab_temperature(payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    raw_t = payload.get("temperature", 1.0)
    try:
        if type(raw_t) not in (float, int):
            raise ValueError("Expected a number")
        temperature = float(raw_t)
    except (TypeError, ValueError, OverflowError):
        return 400, {"error_code": "INVALID_TEMPERATURE", "message": "Temperature must be a positive finite number."}
    if not math.isfinite(temperature) or temperature < 0.01 or temperature > 10.0:
        return 400, {"error_code": "INVALID_TEMPERATURE", "message": "Temperature T must satisfy 0.01 <= T <= 10."}

    base_probs = {
        "Credit delayed": 0.91,
        "Debit missing": 0.06,
        "Beneficiary hold": 0.02,
        "Other": 0.01,
    }
    scaled, clipped = scale_probabilities_temperature(base_probs, temperature)
    gold = "Credit delayed"
    # Single-item NLL & Brier illustration computed explicitly for the synthetic gold label
    raw_nll = -math.log(max(base_probs[gold], 1e-12))
    scaled_nll = -math.log(max(scaled[gold], 1e-12))
    raw_brier = sum((p - (1.0 if k == gold else 0.0)) ** 2 for k, p in base_probs.items())
    scaled_brier = sum((p - (1.0 if k == gold else 0.0)) ** 2 for k, p in scaled.items())

    raw_rank = [k for k, _ in sorted(base_probs.items(), key=lambda kv: (-kv[1], kv[0]))]
    scaled_rank = [k for k, _ in sorted(scaled.items(), key=lambda kv: (-kv[1], kv[0]))]

    return 200, {
        "experiment": "temperature_scaling",
        "provenance": "SYNTHETIC_DEMONSTRATION",
        "is_empirical": False,
        "method": "conformaindic.science.calibration.scale_probabilities_temperature (log-probability space)",
        "temperature": round(temperature, 4),
        "clipped_entries": clipped,
        "ranking_preserved": raw_rank == scaled_rank,
        "argmax_preserved": raw_rank[0] == scaled_rank[0],
        "items": [
            {"label": label, "before": round(base_probs[label], 4), "after": round(scaled[label], 4)}
            for label in raw_rank
        ],
        "metrics_note": "Single-item synthetic example NLL/Brier illustration — NOT a held-out calibration dataset.",
        "single_item_nll_before": round(raw_nll, 4),
        "single_item_nll_after": round(scaled_nll, 4),
        "single_item_brier_before": round(raw_brier, 4),
        "single_item_brier_after": round(scaled_brier, 4),
        "formula": "p_i(T) = exp(log(p_i) / T) / sum_j exp(log(p_j) / T)  (logits unavailable; probabilities are never treated as raw logits)",
    }


def handle_v2_lab_conformal(payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    raw_cov = payload.get("target_coverage", 0.90)
    try:
        if type(raw_cov) not in (float, int):
            raise ValueError("Expected a number")
        target_cov = float(raw_cov)
    except (TypeError, ValueError, OverflowError):
        return 400, {"error_code": "INVALID_COVERAGE", "message": "Target coverage must be between 0.50 and 0.99."}
    if not math.isfinite(target_cov) or not (0.50 <= target_cov <= 0.99):
        return 400, {"error_code": "INVALID_COVERAGE", "message": "Target coverage must be between 0.50 and 0.99."}

    alpha = round(1.0 - target_cov, 6)
    # Deterministic synthetic nonconformity calibration scores (n = 40 illustrative ONLY)
    syn_cal_scores = [round(0.12 + 0.021 * i, 4) for i in range(40)]
    q_hat, sufficient, rank_k = finite_sample_conformal_quantile(syn_cal_scores, alpha)
    min_n = min_calibration_samples(alpha)

    example_probs = {
        "Credit delayed": 0.61,
        "Debit missing": 0.24,
        "Reversal pending": 0.10,
        "Wrong beneficiary": 0.03,
        "Other": 0.02,
    }
    item_scores = nonconformity_scores(example_probs, method=DEFAULT_CONFORMAL_METHOD)
    prediction_set = (
        [label for label, s in sorted(item_scores.items(), key=lambda kv: -example_probs[kv[0]]) if s <= q_hat + 1e-12]
        if (sufficient and q_hat is not None)
        else []
    )
    return 200, {
        "experiment": "conformal_prediction",
        "provenance": "SYNTHETIC_DEMONSTRATION",
        "is_empirical": False,
        "method": "aps (inclusive cumulative)",
        "target_coverage": round(target_cov, 4),
        "alpha": alpha,
        "achieved_empirical_coverage": None,
        "synthetic_calibration_n": len(syn_cal_scores),
        "min_required_n": min_n,
        "rank_k": rank_k,
        "sufficient_samples": sufficient,
        "q_hat_synthetic": round(q_hat, 4) if q_hat is not None else None,
        "candidates": [
            {
                "label": label,
                "probability": example_probs[label],
                "aps_score": round(item_scores[label], 4),
                "included": label in prediction_set,
            }
            for label in sorted(example_probs, key=lambda k: -example_probs[k])
        ],
        "prediction_set": prediction_set,
        "note": CONFORMAL_NOTE,
        "guarantee_caveat": "Target coverage (1 - alpha) is distinct from achieved empirical coverage and does NOT guarantee correctness of any individual prediction.",
    }


def handle_v2_lab_mondrian() -> tuple[int, dict[str, Any]]:
    groups = []
    for code in ("ta-IN", "hi-IN", "kn-IN", "en-US"):
        meta = _LAB_LANG_META[code]
        groups.append({
            "locale": code,
            "language_label": meta["short"],
            "native_label": meta["native"],
            "empirical_sample_count": None,
            "empirical_quantile": None,
            "empirical_achieved_coverage": None,
            "status": "PENDING_EVALUATION",
            "pooling_used": False,
            "synthetic_illustration_n": 40,
            "synthetic_note": "No verified empirical calibration split is attached for this language group; global pooling is prohibited.",
        })
    return 200, {
        "experiment": "mondrian_aps",
        "provenance": "PENDING_EVALUATION",
        "is_empirical": False,
        "groups": groups,
        "note": "Each language is calibrated as an independent Mondrian group under FrozenP0Plan. Missing group evidence is never replaced with global estimates.",
    }


def handle_v2_lab_risk_coverage(payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    locale = str(payload.get("locale") or "ta-IN")
    if locale not in _LAB_LANG_META:
        return 400, {"error_code": "INVALID_LOCALE", "message": "Choose Tamil, Hindi, Kannada, or English."}
    samples = _build_synthetic_threshold_samples(locale)
    points = []
    for step in range(21):
        thr = round(step * 0.05, 2)
        acc = [(s, ok) for s, ok in samples if s >= thr - 1e-9]
        n_acc = len(acc)
        cov = round(n_acc / len(samples), 4) if samples else 0.0
        err = sum(1 for _, ok in acc if not ok)
        # Never coerce undefined risk to 0.0
        risk = round(err / n_acc, 4) if n_acc > 0 else None
        points.append({"threshold": thr, "coverage": cov, "accepted": n_acc, "risk": risk})
    return 200, {
        "experiment": "risk_coverage",
        "provenance": "SYNTHETIC_DEMONSTRATION",
        "is_empirical": False,
        "locale": locale,
        "language_label": _LAB_LANG_META[locale]["short"],
        "points": points,
        "note": "Deterministic synthetic curve for intuition only. Undefined risk (0 accepted items) is returned as null, never 0.",
    }


def handle_v2_lab_policies(payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    scenario_key = str(payload.get("scenario_key") or "transfer")
    matched = next((s for s in V2_SYNTHETIC_SCENARIOS if s["key"] == scenario_key), None)
    if matched is None:
        return 400, {"error_code": "INVALID_SCENARIO", "message": "Choose a listed scenario."}
    top = matched["candidates"][0]
    ctx = matched["policy_context"]
    locale = str(payload.get("locale") or matched["locale"])
    if locale not in _LAB_LANG_META:
        return 400, {"error_code": "INVALID_LOCALE", "message": "Choose a supported lab locale."}
    policies = _evaluate_independent_policies(
        top["probability"],
        locale,
        fixed_threshold=ctx["fixed_threshold"],
        selective_cutoff=ctx["selective_cutoff_by_locale"].get(locale),
        mondrian_set=ctx["mondrian_set_labels"],
        mondrian_target_coverage=ctx["mondrian_target_coverage"],
        mondrian_quantile=ctx["mondrian_quantile_synthetic"],
        provenance="SYNTHETIC_DEMONSTRATION",
    )
    return 200, {
        "experiment": "policy_comparison",
        "provenance": "SYNTHETIC_DEMONSTRATION",
        "is_empirical": False,
        "scenario_key": matched["key"],
        "scenario_title": matched["title"],
        "locale": locale,
        "raw_top_probability": top["probability"],
        "policies": policies,
        "note": "All three policies evaluate the same prediction independently. Temperature scaling is a separate probability-quality step, not a mandatory upstream gate.",
    }


def handle_v2_languages() -> tuple[int, dict[str, Any]]:
    matrix = language_capability_matrix_rows()
    core = []
    for code in ("ta-IN", "hi-IN", "kn-IN", "en-US"):
        eq = _MULTILINGUAL_EQUIVALENTS[code]
        meta = _LAB_LANG_META[code]
        core.append({
            "code": code,
            "name": meta["short"],
            "native_name": meta["native"],
            "tier": "PRIMARY_RESEARCH_LANGUAGE",
            "script_review_status": meta["script_review_status"],
            "empirical_results_available": False,
            "voice_playback_available": False,
            **eq,
        })
    return 200, {
        "core_languages": core,
        "all_app_languages": [asdict(lang) for lang in APP_LANGUAGES],
        "primary_codes": list(PRIMARY_LANGUAGE_CODES),
        "exploratory_codes": list(EXPLORATORY_LANGUAGE_CODES),
        "capability_matrix": matrix,
        "note": "Interface localization does not establish equal model performance across languages. No cross-language performance ranking is claimed.",
    }


def handle_v2_research_evidence() -> tuple[int, dict[str, Any]]:
    products = get_product_status_map()
    product_rows = []
    for pid, ps in products.items():
        product_rows.append({
            "product_id": pid,
            "name": ps.display_name,
            "status": ps.live_verification_status,
            "adapter_status": ps.adapter_status,
            "model_id": ps.model_id,
            "role": ps.role,
            "supported_languages": ps.supported_languages,
            "live_calls": ps.live_calls_executed,
            "note": ps.eligibility_note,
        })
    for key, title, note in (
        ("content-studio", "Content Studio", STUDIO_HISTORY),
        ("voice-agents", "Voice Agents", VOICE_HISTORY),
    ):
        product_rows.append({
            "product_id": key, "name": title, "status": "HISTORICAL_REPORT",
            "adapter_status": "OFFLINE_ONLY", "model_id": "—", "role": "Separate evidence",
            "supported_languages": "en-IN → ta-IN" if key == "content-studio" else "ta-IN, kn-IN, en-IN",
            "live_calls": None, "note": note,
        })
    return 200, {
        "provenance": "PENDING_EVALUATION",
        "empirical_runs_attached": False,
        "approved_plan_sha256": p0_evidence.APPROVED_PLAN_SHA256,
        "protocol": {
            "primary_method": "Raw-probability Mondrian APS conformal prediction + selective-risk screening",
            "secondary_method": "Scalar temperature-scaled probability-quality ablation (NLL, Brier, ECE; disjoint temp-fit and conformal calibration splits)",
            "risk_target": p0_protocol.FROZEN_RISK_TARGET,
            "held_out_wilson_upper": p0_protocol.FROZEN_HELD_OUT_WILSON_UPPER,
            "conformal_alpha": p0_protocol.FROZEN_CONFORMAL_ALPHA,
            "conformal_sensitivity_alpha": p0_protocol.FROZEN_CONFORMAL_SENSITIVITY_ALPHA,
            "conformal_primary_method": p0_protocol.FROZEN_CONFORMAL_PRIMARY_METHOD,
            "conformal_comparator_method": p0_protocol.FROZEN_CONFORMAL_COMPARATOR_METHOD,
            "primary_languages": list(p0_protocol.FROZEN_PRIMARY_LANGUAGES),
            "indic_languages": list(p0_protocol.FROZEN_INDIC_LANGUAGES),
            "partition_tier": "cal_a=500 / cal_b=500 / test=1000 (duplicate-group disjoint)",
            "dataset_version": "1.1",
            "model_id": "sarvam-prism",
            "hard_max_calls_pilot": HARD_MAX_CALLS,
        },
        "products": product_rows,
        "evidence_rows": [
            {"id": "current_runtime", "label": "Current public runtime", "provenance": "OFFLINE_FIXTURE_NOT_LIVE_API", "detail": "Keyless offline adapter serving 33 curated fixtures and deterministic demos. Zero live API calls or external actions on public runtime."},
            {"id": "cp40l_historical", "label": "CP40-L live check (historical)", "provenance": "PENDING_EVALUATION", "detail": "Historical private run: 8/8 calls (Prism 2, Sarvam 105B 2, Saaras 2, Bulbul 2) succeeded on exhausted ledger; zero retries; NOT empirical benchmark certification."},
            {"id": "study_design", "label": "Study design", "provenance": "PENDING_EVALUATION", "detail": "FrozenP0Plan (cal_a=500 / cal_b=500 / test=1000). Compare policies on identical held-out requests."},
            {"id": "datasets", "label": "Dataset and splits", "provenance": "UNAVAILABLE", "detail": "No verified empirical dataset partition, class inventory, or per-language held-out counts are bundled publicly."},
            {"id": "interactive_examples", "label": "Interactive examples", "provenance": "SYNTHETIC_DEMONSTRATION", "detail": "Story scores, Playground scenario previews, and Lab curves illustrate mechanics only — NOT Sarvam Prism measurements."},
            {"id": "coverage_assumptions", "label": "Coverage assumptions", "provenance": "THEORETICAL_EXPLANATION", "detail": "Finite-sample split conformal guarantees marginal within-group coverage under exchangeability, NOT individual prediction correctness."},
            {"id": "reproducibility", "label": "Reproducibility", "provenance": "UNAVAILABLE", "detail": "Verified run IDs, pinned plan digest (APPROVED_PLAN_SHA256), and authorized empirical artifacts are required before displaying measured results."},
        ],
        "references": [
            "Guo, C., Pleiss, G., Sun, Y., & Weinberger, K. Q. (2017). On Calibration of Modern Neural Networks. ICML 2017, PMLR 70:1321–1330. DOI: 10.48550/arXiv.1706.04599",
            "El-Yaniv, R., & Wiener, Y. (2010). On the Foundations of Noise-free Selective Classification. JMLR 11:1605–1641.",
            "Geifman, Y., & El-Yaniv, R. (2017). Selective Classification for Deep Neural Networks. NeurIPS 2017. DOI: 10.48550/arXiv.1705.08500",
            "Romano, Y., Sesia, M., & Candès, E. J. (2020). Classification with Valid and Adaptive Coverage. NeurIPS 2020. DOI: 10.48550/arXiv.2006.02544",
            "Vovk, V., Gammerman, A., & Shafer, G. (2005). Algorithmic Learning in a Random World. Springer. DOI: 10.1007/b106715",
            "Vovk, V., Lindsay, D., Nouretdinov, I., & Gammerman, A. (2003). Mondrian Confidence Machine. Royal Holloway, University of London, On-line Compression Modelling Project Working Paper #4.",
            "Angelopoulos, A. N., & Bates, S. (2023). Conformal Prediction: A Gentle Introduction. Foundations and Trends in Machine Learning, 16(4):494–591. DOI: 10.1561/2200000101",
        ],
        "reference_items": [
            {
                "id": "guo2017",
                "topic": "Temperature scaling",
                "citation": "Guo, C., Pleiss, G., Sun, Y., & Weinberger, K. Q. (2017). On Calibration of Modern Neural Networks. ICML 2017, PMLR 70:1321–1330.",
                "doi": "10.48550/arXiv.1706.04599",
                "url": "https://doi.org/10.48550/arXiv.1706.04599",
                "note": "Primary source for post-hoc temperature scaling and confidence calibration metrics (ECE/NLL). Calibration requires held-out evaluation.",
            },
            {
                "id": "elyaniv2010",
                "topic": "Risk–coverage analysis",
                "citation": "El-Yaniv, R., & Wiener, Y. (2010). On the Foundations of Noise-free Selective Classification. Journal of Machine Learning Research, 11:1605–1641.",
                "doi": None,
                "url": None,
                "note": "Formal foundation of the risk–coverage (RC) trade-off for classifiers with a reject option (no Crossref DOI issued).",
            },
            {
                "id": "geifman2017",
                "topic": "Selective prediction",
                "citation": "Geifman, Y., & El-Yaniv, R. (2017). Selective Classification for Deep Neural Networks. NeurIPS 2017.",
                "doi": "10.48550/arXiv.1705.08500",
                "url": "https://doi.org/10.48550/arXiv.1705.08500",
                "note": "Introduces selective risk–coverage guarantees for deep networks using a reject option at a target risk level.",
            },
            {
                "id": "romano2020",
                "topic": "Conformal prediction (APS)",
                "citation": "Romano, Y., Sesia, M., & Candès, E. J. (2020). Classification with Valid and Adaptive Coverage. NeurIPS 2020, 33:3581–3591.",
                "doi": "10.48550/arXiv.2006.02544",
                "url": "https://doi.org/10.48550/arXiv.2006.02544",
                "note": "Defines Adaptive Prediction Sets (APS) nonconformity scores for classification with marginal coverage under exchangeability.",
            },
            {
                "id": "vovk2005",
                "topic": "Conformal prediction",
                "citation": "Vovk, V., Gammerman, A., & Shafer, G. (2005). Algorithmic Learning in a Random World. Springer.",
                "doi": "10.1007/b106715",
                "url": "https://doi.org/10.1007/b106715",
                "note": "Foundational textbook covering split/inductive conformal prediction and Mondrian taxonomies.",
            },
            {
                "id": "vovk2003",
                "topic": "Mondrian APS",
                "citation": "Vovk, V., Lindsay, D., Nouretdinov, I., & Gammerman, A. (2003). Mondrian Confidence Machine. On-line Compression Modelling Project, Working Paper #4, Royal Holloway, University of London.",
                "doi": None,
                "url": None,
                "note": "Introduces group/type-wise (Mondrian) validity so coverage targets apply separately per predefined group (no Crossref DOI issued).",
            },
            {
                "id": "angelopoulos2023",
                "topic": "Conformal prediction overview",
                "citation": "Angelopoulos, A. N., & Bates, S. (2023). Conformal Prediction: A Gentle Introduction. Foundations and Trends in Machine Learning, 16(4):494–591.",
                "doi": "10.1561/2200000101",
                "url": "https://doi.org/10.1561/2200000101",
                "note": "Accessible modern reference on finite-sample split conformal quantiles, APS, and caveats on exchangeability vs individual guarantees.",
            },
        ],
    }


def dispatch_v2_api(
    method: str,
    path: str,
    payload: dict[str, Any] | None = None,
) -> tuple[int, dict[str, Any]] | None:
    """Route ``/api/v2/*`` endpoints; return ``None`` if path is not a V2 route."""
    if not path.startswith("/api/v2/"):
        return None
    if payload is not None and type(payload) is not dict:
        return 400, {"error_code": "INVALID_INPUT", "message": "Expected a JSON object."}
    body = payload or {}
    if method == "GET":
        if path == "/api/v2/stories/transfer":
            return 200, story_state(1)
        if path == "/api/v2/capabilities":
            return handle_v2_capabilities()
        if path == "/api/v2/scenarios":
            return handle_v2_scenarios()
        if path == "/api/v2/lab/mondrian":
            return handle_v2_lab_mondrian()
        if path == "/api/v2/languages":
            return handle_v2_languages()
        if path == "/api/v2/research/evidence":
            return handle_v2_research_evidence()
        return 404, {
            "error_code": "NOT_FOUND",
            "message": "This data request is not available on this server. Please refresh the page or return home.",
        }
    if method == "POST":
        if path == "/api/v2/playground/clarify":
            return clarify(body, handle_v2_playground_analyze)
        if path == "/api/v2/history/restore":
            return restore_history(body, handle_v2_playground_analyze)
        if path == "/api/v2/receipt/verify":
            return verify_receipt(body, handle_v2_playground_analyze)
        if path == "/api/v2/stories/transfer/step":
            return story_step(body)
        if path == "/api/v2/voice/transcribe":
            return voice_sample(body, _MULTILINGUAL_EQUIVALENTS, V2_SYNTHETIC_SCENARIOS[0])
        if path == "/api/v2/voice/respond":
            return voice_respond(body, _MULTILINGUAL_EQUIVALENTS, V2_SYNTHETIC_SCENARIOS[0])
        if path.startswith("/api/v2/lab/"):
            allowed = {
                "threshold": {"locale", "threshold"}, "temperature": {"temperature"},
                "conformal": {"target_coverage"}, "risk-coverage": {"locale"},
                "policies": {"scenario_key", "locale"},
            }.get(path.rsplit("/", 1)[-1], set())
            if set(body) - allowed:
                return 400, {"error_code": "INVALID_INPUT", "message": "Unsupported lab input."}
            if "locale" in body and body["locale"] not in tuple(_LAB_LANG_META):
                return 400, {"error_code": "INVALID_LOCALE", "message": "Choose a supported lab locale."}
        if path == "/api/v2/playground/analyze":
            return handle_v2_playground_analyze(body)
        if path == "/api/v2/lab/threshold":
            return handle_v2_lab_threshold(body)
        if path == "/api/v2/lab/temperature":
            return handle_v2_lab_temperature(body)
        if path == "/api/v2/lab/conformal":
            return handle_v2_lab_conformal(body)
        if path == "/api/v2/lab/risk-coverage":
            return handle_v2_lab_risk_coverage(body)
        if path == "/api/v2/lab/policies":
            return handle_v2_lab_policies(body)
        return 404, {
            "error_code": "NOT_FOUND",
            "message": "This action is not available on this server. Please refresh the page and try again.",
        }
    return 405, {"error_code": "METHOD_NOT_ALLOWED", "message": "HTTP method not supported."}
