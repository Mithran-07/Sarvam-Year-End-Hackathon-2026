"""Stateless offline interaction contracts. No provider transport or server-side history."""
from __future__ import annotations

import hmac
from typing import Any, Callable

from conformaindic.governance.integrity import canonical_json_bytes, sha256_canonical

Payload = dict[str, Any]
Response = tuple[int, Payload]
Analyze = Callable[[Payload], Response]

_HOLDS = {
    "is_live": False,
    "is_empirical": False,
    "external_action_taken": False,
    "human_reviewer_contacted": False,
    "can_execute_external_action": False,
    "is_certified_accept": False,
}
_TRUST = "UNSIGNED_LOCAL_CONSISTENCY_ONLY"
_SCHEMA = "viveka-offline-receipt-v1"


def _error(code: str, message: str, status: int = 400) -> Response:
    return status, {"error_code": code, "message": message}


def _mismatch() -> Response:
    return _error("STALE_STATE", "This result no longer matches the current selection. Start again.", 409)


def _same_digest(value: Any, expected: str) -> bool:
    return type(value) is str and value.isascii() and hmac.compare_digest(value, expected)


def _receipt(body: Payload) -> Payload:
    return {
        "body": body,
        "sha256": sha256_canonical(body),
        "trust": _TRUST,
        "provider_authenticated": False,
        "trust_description": (
            "Unsigned local SHA-256 consistency digest only — NOT provider-authenticated "
            "or cryptographically signed proof."
        ),
    }


def attach_receipt(result: Payload) -> Payload:
    """Bind the entire displayed analysis to its canonical fixture or scenario."""
    result.update(_HOLDS)
    result["can_save_history"] = True
    selector = {"locale": result["locale"]}
    key = "scenario_id" if result.get("scenario_id") else "fixture_id"
    selector[key] = result[key]
    result["selector"] = selector
    result["receipt"] = _receipt({
        "schema": _SCHEMA,
        "stage": "analysis",
        "selector": selector,
        "provenance": result["provenance"],
        "analysis_sha256": sha256_canonical(result),
        "backend_decision": result["backend_decision"],
        "primary_decision": result["primary_decision"],
        "raw_top_probability": result["raw_top_probability"],
        "top_intent": result["top_intent"],
        **_HOLDS,
    })
    return result


def clarify(payload: Payload, analyze: Analyze) -> Response:
    """Re-evaluate immutable inputs. Never trust a submitted score, label or verdict."""
    keys = {"locale", "fixture_id", "scenario_id", "analysis_sha256", "confirmed", "choice_id"}
    if (
        set(payload) - keys
        or "locale" not in payload
        or len({"fixture_id", "scenario_id"} & payload.keys()) != 1
        or type(payload.get("choice_id")) is not str
    ):
        return _error("INVALID_INPUT", "Select a listed interpretation for a single example.")
    if payload.get("confirmed") is not True:
        return _error("CONFIRMATION_REQUIRED", "Confirm your interpretation to continue.", 409)
    selector = {k: payload[k] for k in ("locale", "fixture_id", "scenario_id") if k in payload}
    status, result = analyze(selector)
    if status != 200 or result.get("status") != "READY":
        return _mismatch()
    initial = result["receipt"]
    if not _same_digest(payload.get("analysis_sha256"), initial["sha256"]):
        return _mismatch()
    choice = next((o for o in result.get("clarification_options", [])
                   if o["id"] == payload["choice_id"]), None)
    if choice is None or result["primary_decision"] != "Clarify":
        return _error("INVALID_CHOICE", "This choice is unavailable for this analysis.")
    if choice["id"] == "none_of_these":
        return 200, {"status": "EDIT_REQUESTED", "receipt": None, **_HOLDS}
    # The clarified meaning never upgrades a REVIEW to ACCEPT. For the
    # synthetic case it remains a hypothetical interpretation, not a model result.
    outcome = "Escalate" if result["backend_decision"] or choice["id"] == "unsure" else "Clarify"
    body = {
        **initial["body"], "stage": "clarified", "original_receipt_sha256": initial["sha256"],
        "choice_id": choice["id"], "choice_label": choice["label"], "primary_decision": outcome,
        "confirmed": True,
    }
    return 200, {
        "status": "RESOLVED", "choice": choice, "receipt": _receipt(body),
        "selector": selector, "provenance": result["provenance"],
        "backend_decision": result["backend_decision"], "primary_decision": outcome,
        "original_receipt_sha256": initial["sha256"], **_HOLDS,
    }


def verify_receipt(payload: Payload, analyze: Analyze) -> Response:
    """Check the full replayed receipt, including policy and trust fields."""
    invalid = _error("INVALID_RECEIPT", "Receipt failed offline consistency verification.")
    receipt = payload.get("receipt")
    if set(payload) != {"receipt"} or type(receipt) is not dict:
        return invalid
    body = receipt.get("body")
    if type(body) is not dict or type(body.get("selector")) is not dict:
        return invalid
    selector = body["selector"]
    if set(selector) not in ({"locale", "scenario_id"}, {"locale", "fixture_id"}):
        return invalid
    if body.get("stage") == "analysis":
        status, result = analyze(selector)
    elif body.get("stage") == "clarified":
        status, result = clarify({
            **selector, "analysis_sha256": body.get("original_receipt_sha256"),
            "choice_id": body.get("choice_id"), "confirmed": body.get("confirmed"),
        }, analyze)
    else:
        return invalid
    if status != 200 or not result.get("receipt"):
        return invalid
    try:
        if canonical_json_bytes(result["receipt"]) != canonical_json_bytes(receipt):
            return invalid
    except (ValueError, TypeError, RecursionError):
        return invalid
    return 200, {"valid": True, "trust": _TRUST, "provider_authenticated": False, **_HOLDS}


def restore_history(payload: Payload, analyze: Analyze) -> Response:
    """Rebuild a bounded client-owned history, newest first, without storing text."""
    receipts = payload.get("receipts")
    if set(payload) != {"receipts"} or type(receipts) is not list or len(receipts) > 20:
        return _error("INVALID_HISTORY", "Provide at most 20 offline receipts.")
    entries = []
    seen = set()
    for receipt in receipts:
        status, _ = verify_receipt({"receipt": receipt}, analyze)
        if status != 200:
            return _error("INVALID_HISTORY", "A saved receipt failed replay.")
        body = receipt["body"]
        identity = body.get("original_receipt_sha256", receipt["sha256"])
        if identity in seen:
            continue
        seen.add(identity)
        entries.append({
            "selector": body["selector"], "stage": body["stage"], "receipt": receipt,
            "choice_label": body.get("choice_label"), "backend_decision": body["backend_decision"],
            "primary_decision": body["primary_decision"], "provenance": body["provenance"],
        })
    return 200, {"entries": entries, "storage": "CLIENT_SESSION_ONLY", **_HOLDS}


def voice_sample(payload: Payload, languages: Payload, scenario: Payload) -> Response:
    """Use the script catalog only. Raw audio never reaches a provider."""
    if "audio_base64" in payload:
        return 200, {
            "status": "UNAVAILABLE", "transcript": None, "audio": None,
            "message": "Audio transcription is disabled. Choose a scripted sample.",
            "text_fallback": "/playground", "retry_allowed": False,
            **_HOLDS,
        }
    locale = payload.get("locale")
    if (
        set(payload) != {"sample_id", "locale"} or payload.get("sample_id") != "transfer"
        or type(locale) is not str or locale not in languages
    ):
        return _error("INVALID_SAMPLE", "Select the transfer sample and a supported language.")
    selected = languages[locale]
    preview = {
        "sample_id": "transfer", "locale": locale,
        "provenance": "SYNTHETIC_DEMONSTRATION", "audio_received": False,
        "transcript": selected["request"], "requires_confirmation": True,
        "text_fallback": "/playground", "retry_allowed": True, "narration_track": None,
        "clarification_question": selected["clarify_prompt"],
        "clarification_options": scenario["clarification_options"], **_HOLDS,
    }
    return 200, {"status": "TRANSCRIPT_READY", **preview, "transcript_sha256": sha256_canonical(preview)}


def voice_respond(payload: Payload, languages: Payload, scenario: Payload) -> Response:
    if set(payload) - {"sample_id", "locale", "transcript_sha256", "choice_id", "confirmed"}:
        return _error("INVALID_INPUT", "Unexpected audio or response field.")
    if payload.get("confirmed") is not True:
        return _error("CONFIRMATION_REQUIRED", "Confirm the scripted transcript before proceeding.", 409)
    status, sample = voice_sample({"sample_id": payload.get("sample_id"), "locale": payload.get("locale")},
                                  languages, scenario)
    if status != 200:
        return status, sample
    if not _same_digest(payload.get("transcript_sha256"), sample["transcript_sha256"]):
        return _mismatch()
    choice = next((opt for opt in sample["clarification_options"] if opt["id"] == payload.get("choice_id")), None)
    if choice is None:
        return _error("INVALID_CHOICE", "Choose a listed response.")
    responses = {
        "ta-IN": {
            "debited": "பெறுநரின் கணக்கில் பணம் வரவு வைக்கப்பட்டதா என்பதைச் சரிபார்க்கவும்.",
            "not_debited": "பரிமாற்றம் தொடங்கப்பட்டதா என்பதைச் சரிபார்க்கவும்.",
            "unsure": "முதலில் கணக்கு அறிக்கையைச் சரிபார்க்கவும்.",
        },
        "hi-IN": {
            "debited": "जाँचें कि प्राप्तकर्ता के खाते में राशि जमा हुई है या नहीं।",
            "not_debited": "जाँचें कि लेनदेन शुरू हुआ था या नहीं।",
            "unsure": "पहले अपना खाता विवरण देखें।",
        },
        "kn-IN": {
            "debited": "ಸ್ವೀಕರಿಸುವವರ ಖಾತೆಗೆ ಹಣ ಜಮಾ ಆಗಿದೆಯೇ ಎಂದು ಪರಿಶೀಲಿಸಿ.",
            "not_debited": "ವರ್ಗಾವಣೆ ಆರಂಭವಾಗಿದೆಯೇ ಎಂದು ಪರಿಶೀಲಿಸಿ.",
            "unsure": "ಮೊದಲು ಖಾತೆಯ ವಿವರಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.",
        },
    }
    locale = sample["locale"]
    reply = responses[locale][choice["id"]] if locale in responses else choice["outcome_hint"]
    return 200, {
        "status": "RESPONDED", "provenance": "SYNTHETIC_DEMONSTRATION", "locale": sample["locale"],
        "choice_id": choice["id"], "transcript_sha256": sample["transcript_sha256"],
        "response_text": reply, "response_locale": locale, "script_review": "PENDING_NATIVE_REVIEW",
        "audio": None, "audio_status": "UNAVAILABLE", "external_execution": False, **_HOLDS,
    }


_SCENES = ("request", "prediction", "alternatives", "policies", "decision", "consequence")
_CONSEQUENCES = {
    "Accept": "The fictional assistant gives delayed-credit guidance. If no debit occurred, the customer waits unnecessarily.",
    "Clarify": "The fictional assistant asks whether money was deducted before suggesting the next step.",
    "Escalate": "The fictional assistant withholds guidance and prepares a summary for review. No reviewer was contacted.",
}


# Versioned public scripts from the six-scene transfer story. The backend
# serves text and timing only. The frontend retains playback and media controls.
_SCENE_SCRIPTS = (
    (22, "The sender reports a missing transfer. The recipient's side is still unknown.", 'அனுப்பியவர் பணம் வரவில்லை என்று கூறுகிறார். கணக்கில் இருந்து பணம் கழிக்கப்பட்டதா என்பது தெரியவில்லை.'),
    (24, "Raw score 91% suggests delayed credit — without verifying the sender's debit state.", '91% நம்பிக்கை மதிப்பு தாமதமான வரவு என்கிறது; ஆனால் பணம் கழிக்கப்பட்டதா என்பது உறுதிப்படுத்தப்படவில்லை.'),
    (26, 'Alternative explanations include a failed debit (6%) or another beneficiary/hold issue (3%).', 'பணம் கழிக்கப்படாத நிலை (6%) அல்லது பிற கணக்குப் பிரச்சினை (3%) ஆகிய மாற்று அர்த்தங்களும் உள்ளன.'),
    (28, 'These policies evaluate the same prediction independently — not as a mandatory sequence.', 'ஒரே கணிப்பை மூன்று சுயாதீனக் கொள்கைகள் வெவ்வேறு விதமாக மதிப்பிடுகின்றன.'),
    (25, 'Choose Accept, Clarify, or Escalate to inspect the hypothetical consequence.', 'ஏற்றுக்கொள் (Accept), தெளிவுபடுத்து (Clarify), அல்லது மேலாய்வுக்கு அனுப்பு (Escalate) என்பதைத் தேர்வு செய்யவும்.'),
    (25, 'Synthetic educational simulation only. No live banking access or empirical loss claim.', 'இது கற்பனை கல்வி உருவகப்படுத்துதல் மட்டுமே. உண்மையான வங்கி பரிவர்த்தனை இல்லை.'),
)
_BRANCH_CAPTIONS = {
    'Accept': ('Accept path: zero friction when right, silent misdirection when the debit never occurred.', 'ஏற்றுக்கொள் பாதை: சரியாக இருந்தால் வேகமானது; பணம் கழிக்கப்படாமல் இருந்தால் தவறான வழிகாட்டுதல்.'),
    'Clarify': ('Clarify path: small extra turn prevents guessing across two plausible intents.', 'தெளிவுபடுத்து பாதை: ஒரு எளிய கேள்வி மூலம் தவறான ஊகத்தைத் தவிர்க்கலாம்.'),
    'Escalate': ('Escalate path: safest against automated error, at the cost of manual review delay.', 'மேலாய்வு பாதை: தானியங்கி பிழையைத் தவிர்க்கும்; ஆனால் நேரமும் மனித ஆய்வின் தேவையும் அதிகரிக்கும்.'),
}


def story_state(scene: int, choice: str | None = None) -> Payload:
    seconds, en, ta = _SCENE_SCRIPTS[scene - 1]
    if choice is not None:
        en, ta = _BRANCH_CAPTIONS[choice]
    state = {
        "story_id": "transfer", "scene": scene, "scene_id": f"scene-{scene}",
        "duration_seconds": seconds, "captions": {"en-US": en, "ta-IN": ta},
        "narration_track": None, "next_scene": scene + 1 if scene < 5 else None,
        "decisions": list(_CONSEQUENCES) if scene in (5, 6) else [],
        "kind": _SCENES[scene - 1], "choice": choice, "consequence": _CONSEQUENCES.get(choice),
        "reliability_explanation": {
            "Accept": "A fixed cutoff accepts 91% without checking the missing debit fact.",
            "Clarify": "A second plausible intent makes the debit question relevant before routing.",
            "Escalate": "A 91% score falls below the illustrative 94% Tamil cutoff. No calibration claim.",
        }.get(choice),
        "provenance": "SYNTHETIC_DEMONSTRATION", "requires_choice": scene == 5,
        "complete": scene == 6, **_HOLDS,
    }
    return {**state, "state_sha256": sha256_canonical(state)}


def story_step(payload: Payload) -> Response:
    """Validate the supplied cursor; allow navigation without persisting an account."""
    state = payload.get("state")
    if type(state) is not dict or set(payload) - {"state", "action", "choice"}:
        return _mismatch()
    scene = state.get("scene")
    choice = state.get("choice")
    if (
        type(scene) is not int or not 1 <= scene <= 6
        or (scene == 6 and (type(choice) is not str or choice not in _CONSEQUENCES))
        or (scene != 6 and choice is not None)
    ):
        return _mismatch()
    try:
        if canonical_json_bytes(story_state(scene, choice)) != canonical_json_bytes(state):
            return _mismatch()
    except (TypeError, ValueError, RecursionError):
        return _mismatch()
    action = payload.get("action")
    if action == "choose" and scene in (5, 6):
        selected = payload.get("choice")
        if type(selected) is not str or selected not in _CONSEQUENCES:
            return _error("INVALID_CHOICE", "Select Accept, Clarify or Escalate.")
        return 200, story_state(6, selected)
    if "choice" in payload:
        return _error("INVALID_INPUT", "Use choose to record a decision.")
    if action == "next" and scene < 5:
        return 200, story_state(scene + 1)
    if action == "back" and scene > 1:
        return 200, story_state(scene - 1)
    if action == "reset":
        return 200, story_state(1)
    return _error("STORY_TRANSITION_BLOCKED", "Choose a branch or return to an earlier scene.", 409)
