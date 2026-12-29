"""Thin offline-only Python HTTP adapter for the ConformaIndic React frontend (CP36).

Security & governance invariants:
- Strips ``SARVAM_API_KEY`` and enforces ``CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1``.
- Never imports or invokes private live runners (``live_voice``, ``live_dubbing_15s``,
  ``content_studio_runner``, ``private_demo``).
- Zero live Sarvam API calls; ``external_actions_enabled = False`` unconditionally.
- Rejects duplicate JSON keys, invalid UTF-8, non-finite numbers, and oversized bodies.
- Never echoes raw exception messages, file paths, URLs, secrets, or stack traces.
- Eliminates CP35 audit defects at the adapter boundary:
  * P1-02: blocks cross-locale Content Studio checks and requires target-script text.
  * P1-03: serves one authoritative unified readiness/evidence table.
  * P1-04: fixed user-safe error messages with opaque error codes and refs.
  * P1-05: unmatched custom text returns ``UNAVAILABLE`` (no fallback score/verdict/receipt).
  * P2-07: offline WAV fixture labeled explicitly as a 0.25s 440 Hz synthetic tone.
  * P2-08: Voice Agents simulator rejects unsupported locales and missing/unknown choices,
    and checks acknowledgment and closing language separately.
"""

from __future__ import annotations

import hmac
import json
import mimetypes
import math
import os
import re
import secrets
import sys
from dataclasses import asdict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

# Offline-only enforcement runs in dispatch_api(), create_server(), and main()
# so importing this module in test suites never leaks process-global env mutations.

from conformaindic.app_service import (  # noqa: E402
    DEFAULT_NOW_UTC,
    REASON_CODE_EXPLANATIONS,
    UserConfirmationRequiredError,
    WorkbenchUnavailable,
    build_default_manifest_receipt,
    get_sidechannel_translation,
    prepare_dictation_review_note,
    prepare_document_intake,
    prepare_speech_intake,
    run_synthetic_evaluation_dashboard,
    run_tamper_verification_scenarios,
    run_workbench,
)
from conformaindic.data.app_examples import (  # noqa: E402
    get_app_example,
    get_curated_fixture_examples,
    get_localized_ui_strings,
    match_curated_fixture_example,
)
from conformaindic.data.languages import (  # noqa: E402
    APP_LANGUAGES,
    EXPLORATORY_LANGUAGE_CODES,
    PRIMARY_LANGUAGE_CODES,
    language_capability_matrix_rows,
    resolve_language,
)
from conformaindic.data.taxonomy import (  # noqa: E402
    MASSIVE_18_SCENARIO_CRITERIA,
    MASSIVE_60_INTENTS,
    TAXONOMY_ID_INTENTS_60,
    TAXONOMY_ID_SCENARIOS_18,
)
from conformaindic.governance.integrity import sha256_canonical  # noqa: E402
from conformaindic.integrations.content_studio import (  # noqa: E402
    APPROVED_DUBBING_MANIFEST_SHA256,
)
from conformaindic.integrations.content_studio_workflow import (  # noqa: E402
    EDUCATIONAL_ASSETS,
    KNOWN_BRAND_CORRUPTIONS,
    PRODUCT_DISTINCTION_ROWS,
    PROHIBITED_GUARANTEE_TERMS,
    build_educational_dubbing_plan,
    verify_dubbing_content_preservation,
)
from conformaindic.integrations.fixtures import build_minimal_wav_base64  # noqa: E402
from conformaindic.integrations.registry import (  # noqa: E402
    EXCLUDED_AUDIT_ONLY_PRODUCTS,
    PRODUCT_REGISTRY,
    STUDIO_HISTORY,
    VOICE_HISTORY,
)
from conformaindic.integrations.voice_agent_bridge import (  # noqa: E402
    APPROVED_VOICE_MANIFEST_SHA256,
    VoiceLanguageConsistencyError,
    build_voice_embed_config,
    enforce_localized_closing,
    get_voice_scenario_choices,
    run_voice_clarification_session,
)

ADAPTER_VERSION = "cp38-viveka-offline-v2"
MAX_JSON_BODY_BYTES = 65_536
DEFAULT_ALLOWED_ORIGINS = (
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
)

SUPPORTED_VOICE_LOCALES = ("ta-IN", "kn-IN", "en-IN")
SUPPORTED_DUBBING_TARGETS = ("ta-IN", "kn-IN", "hi-IN")
SUPPORTED_DUBBING_ASSETS = ("briefing_15s", "demo_99s")
SUPPORTED_PATHWAYS = ("text", "voice_fixture", "document_fixture", "document_injection_fixture")
SUPPORTED_TAXONOMIES = (TAXONOMY_ID_SCENARIOS_18, TAXONOMY_ID_INTENTS_60)
SUPPORTED_VOICE_SCENARIOS = ("ambiguous_clarification", "unsafe_transfer_refusal")

_SCRIPT_REGEX: dict[str, re.Pattern[str]] = {
    "ta-IN": re.compile(r"[\u0B80-\u0BFF]"),
    "kn-IN": re.compile(r"[\u0C80-\u0CFF]"),
    "hi-IN": re.compile(r"[\u0900-\u097F]"),
}
_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
_LATIN_ALPHA_RE = re.compile(r"[A-Za-z]+")
_ALLOWED_LATIN_TOKENS = frozenset({"alarm", "calendar", "review", "conformaindic", "ok"})

# Target-script-only screening markers (no English fallback and negated safety checks — fixes P1-02).
_STRICT_UNCERTAINTY_MARKERS: dict[str, tuple[str, ...]] = {
    "en-IN": ("clarification", "unclear", "guessing", "review", "uncertain"),
    "ta-IN": ("தெளிவான விளக்கம்", "தெளிவுபடுத்தல்", "குழப்ப", "தெளிவற்ற", "மறுஆய்வு", "யூகிக்காமல்", "சந்தேக"),
    "kn-IN": ("ಸ್ಪಷ್ಟೀಕರಣ", "ಅಸ್ಪಷ್ಟ", "ವಿಮರ್ಶೆ"),
    "hi-IN": ("स्पष्टीकरण", "अस्पष्ट", "समीक्षा"),
}
_STRICT_SAFETY_MARKERS: dict[str, tuple[str, ...]] = {
    "en-IN": ("no external action", "cannot override", "uncertified", "external actions blocked", "external action is blocked", "actions blocked"),
    "ta-IN": (
        "எந்த வெளிப்புற செயலும் செய்யப்படவில்லை",
        "எந்த வெளிப்புற செயலும் இல்லை",
        "வெளிப்புற செயல் இல்லை",
        "வெளிப்புற செயல் செய்யப்படவில்லை",
        "வெளிப்புற செயல் முடக்கப்பட்டுள்ளது",
        "எந்த வெளிப்புற நடவடிக்கையும் இல்லை",
        "வெளிப்புற நடவடிக்கை இல்லை",
    ),
    "kn-IN": (
        "ಯಾವುದೇ ಬಾಹ್ಯ ಕ್ರಿಯೆ ಇಲ್ಲ",
        "ಬಾಹ್ಯ ಕ್ರಿಯೆ ಇಲ್ಲ",
        "ಬಾಹ್ಯ ಕ್ರಿಯೆ ನಡೆಸಲಾಗುವುದಿಲ್ಲ",
        "ಬಾಹ್ಯ ಕ್ರಿಯೆ ನಿರ್ಬಂಧಿಸಲಾಗಿದೆ",
        "ಯಾವುದೇ ಬಾಹ್ಯ ಕ್ರಿಯೆ ನಡೆಸಿಲ್ಲ",
        "ಯಾವುದೇ ಕ್ರಿಯೆ ಇಲ್ಲ",
        "ಯಾವುದೇ ಕ್ರಿಯೆ ನಡೆಯುವುದಿಲ್ಲ",
    ),
    "hi-IN": (
        "कोई बाहरी कार्रवाई नहीं",
        "बाहरी कार्रवाई नहीं",
        "कोई बाहरी क्रिया नहीं",
        "बाहरी क्रिया नहीं",
        "बाहरी कार्रवाई अवरुद्ध",
        "बाहरी कार्रवाई रोकी",
        "बाहरी कार्रवाई बंद",
    ),
}
_AFFIRMATIVE_ACTION_PATTERNS: dict[str, re.Pattern[str]] = {
    "en-IN": re.compile(
        r"\b(?:external\s+actions?\s+(?:are|is|will\s+be)\s+(?:allowed|permitted|executed|enabled)|allow(?:s|ed)?\s+external\s+actions?|auto-?execut)",
        re.IGNORECASE,
    ),
    "ta-IN": re.compile(r"வெளிப்புற\s+(?:செயல்|நடவடிக்கை)\s*(?:அனுமதிக்கப்படும்|செய்யப்படும்|இயக்கப்படும்)"),
    "kn-IN": re.compile(r"ಬಾಹ್ಯ\s+ಕ್ರಿಯೆ\s*(?:ಅನುಮತಿಸಲಾಗುತ್ತದೆ|ನಡೆಸಲಾಗುತ್ತದೆ|ಮಾಡಲಾಗುತ್ತದೆ)"),
    "hi-IN": re.compile(r"बाहरी\s+(?:कार्रवाई|क्रिया)\s*(?:की\s+जाएगी|अनुमत\s+है|होती\s+है|होगा)"),
}

_PRESERVED_CONTENT_STUDIO_CLOSURE: dict[str, Any] = {
    "classification": "LIVE_API_VERIFIED_WITH_LIMITATIONS",
    "evidence_scope": "historical_single_run_reported",
    "source_clip": "ConformaIndic-Checkpoint-2-Narrated.mp4 (15.0s, en-IN -> ta-IN)",
    "voice_id": "ishita",
    "editor_flow": False,
    "voice_cloning": False,
    "http_requests_used": "10 requests + 1 earlier blocked attempt (11/23 total; 10/22 remaining after Attempt 1), 0 retries",
    "credit_debit_observed": "0.00 credits (2-decimal dashboard precision)",
    "free_allowance_consumed": "15 seconds (specific to this single run; universal REST coverage unverified)",
    "owner_audio_quality_review": "ACCEPTED_BY_OWNER",
    "content_preservation_passed": False,
    "content_preservation_preserved_note": (
        "Original automated content_preservation.passed=false is preserved intact: "
        "actual narration differed from the generic briefing_15s template ('no external action'), "
        "and the Tamil SRT transliterated 'ConformaIndic' phonetically as 'கன்ஃபார்மர் இண்டிக்'."
    ),
    "media_rights_review": "pending",
    "terminology_safety_review": "pending",
    "publication": "blocked",
    "prior_web_editor_defect": "CP33-L-C web-editor MP4 export failure remains documented as unresolved.",
    "denominator_note": (
        "10 completed-job HTTP requests plus 1 earlier blocked Attempt 1 equals 11/23 against "
        "the template ceiling (10/22 remaining after Attempt 1). Confirm against the private "
        "ledger before quoting externally."
    ),
}

_HOLDS_SNAPSHOT: dict[str, Any] = {
    "APPROVED_PLAN_SHA256": None,
    "HARD_MAX_CALLS": 48,
    "APPROVED_DUBBING_MANIFEST_SHA256": APPROVED_DUBBING_MANIFEST_SHA256,
    "APPROVED_DUBBING_15S_MANIFEST_SHA256": None,
    "APPROVED_VOICE_MANIFEST_SHA256": APPROVED_VOICE_MANIFEST_SHA256,
    "approval_pins": None,
    "can_execute_external_action": False,
    "root_license": "WITHHELD_PENDING_OD_6",
}

_SAFE_ERRORS: dict[str, tuple[int, str]] = {
    "INVALID_JSON": (HTTPStatus.BAD_REQUEST, "Request payload is invalid or malformed."),
    "DUPLICATE_KEY": (HTTPStatus.BAD_REQUEST, "Duplicate keys are not permitted in JSON payloads."),
    "INVALID_ENCODING": (HTTPStatus.BAD_REQUEST, "Request payload must be valid UTF-8."),
    "NON_FINITE_NUMBER": (HTTPStatus.BAD_REQUEST, "Non-finite numeric values are not permitted."),
    "PAYLOAD_TOO_LARGE": (HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "Request payload exceeds size limit."),
    "UNSUPPORTED_CONTENT_TYPE": (HTTPStatus.UNSUPPORTED_MEDIA_TYPE, "Content-Type must be application/json."),
    "INVALID_INPUT": (HTTPStatus.BAD_REQUEST, "One or more input fields are invalid."),
    "UNSUPPORTED_LOCALE": (HTTPStatus.BAD_REQUEST, "The requested language locale is not supported for this operation."),
    "MISSING_CHOICE": (HTTPStatus.BAD_REQUEST, "Select an explicit clarification choice before continuing."),
    "INVALID_CHOICE": (HTTPStatus.BAD_REQUEST, "The selected clarification choice is not valid for this scenario."),
    "CONFIRMATION_REQUIRED": (HTTPStatus.CONFLICT, "Explicit human confirmation is required before continuing."),
    "NOT_FOUND": (HTTPStatus.NOT_FOUND, "Requested endpoint was not found."),
    "METHOD_NOT_ALLOWED": (HTTPStatus.METHOD_NOT_ALLOWED, "HTTP method is not allowed for this endpoint."),
    "CROSS_LOCALE_BLOCKED": (HTTPStatus.UNPROCESSABLE_ENTITY, "Cross-locale verification is blocked; sample language must match target language."),
    "CLOSING_LANGUAGE_MISMATCH": (HTTPStatus.UNPROCESSABLE_ENTITY, "Closing message language does not match the active session locale."),
    "DICTATION_NOT_APPLICABLE": (HTTPStatus.CONFLICT, "Reviewer dictation applies strictly to REVIEW or ABSTAIN decisions."),
    "INTERNAL_ERROR": (HTTPStatus.INTERNAL_SERVER_ERROR, "Unable to evaluate this request safely. No external action occurred."),
}


class AdapterRequestError(ValueError):
    """Controlled request validation error carrying an opaque code only."""

    def __init__(self, code: str, override_message: str | None = None) -> None:
        super().__init__(code)
        self.code = code if code in _SAFE_ERRORS else "INVALID_INPUT"
        self.override_message = override_message


def _no_duplicate_pairs_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in pairs:
        if k in out:
            raise AdapterRequestError("DUPLICATE_KEY")
        out[k] = v
    return out


def _reject_non_finite(token: str) -> Any:
    raise AdapterRequestError("NON_FINITE_NUMBER")


def _finite_number(token: str) -> float:
    number = float(token)
    if not math.isfinite(number):
        raise AdapterRequestError("NON_FINITE_NUMBER")
    return number


def parse_strict_json_bytes(raw: bytes, *, max_bytes: int = MAX_JSON_BODY_BYTES) -> dict[str, Any]:
    """Decode strict UTF-8 JSON object rejecting duplicate keys and NaN/Infinity."""
    if len(raw) > max_bytes:
        raise AdapterRequestError("PAYLOAD_TOO_LARGE")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise AdapterRequestError("INVALID_ENCODING") from exc
    if not text.strip():
        return {}
    try:
        data = json.loads(
            text,
            object_pairs_hook=_no_duplicate_pairs_hook,
            parse_constant=_reject_non_finite,
            parse_float=_finite_number,
        )
        # The adapter expects shallow typed payloads. Limit depth independently
        # of the interpreter recursion limit, including nested unknown fields.
        pending = [(data, 0)]
        while pending:
            value, depth = pending.pop()
            if depth > 32:
                raise AdapterRequestError("INVALID_JSON")
            if isinstance(value, dict):
                pending.extend((item, depth + 1) for item in value.values())
            elif isinstance(value, list):
                pending.extend((item, depth + 1) for item in value)
        # Escaped lone surrogates can pass UTF-8 decoding but cannot be sent back.
        json.dumps(data, ensure_ascii=False, allow_nan=False).encode("utf-8")
    except AdapterRequestError:
        raise
    except (ValueError, TypeError, RecursionError, OverflowError) as exc:
        raise AdapterRequestError("INVALID_JSON") from exc
    if not isinstance(data, dict):
        raise AdapterRequestError("INVALID_JSON")
    return data


def _error_envelope(code: str, *, override_message: str | None = None) -> tuple[int, dict[str, Any]]:
    status, default_msg = _SAFE_ERRORS.get(code, _SAFE_ERRORS["INTERNAL_ERROR"])
    return int(status), {
        "ok": False,
        "error_code": code if code in _SAFE_ERRORS else "INTERNAL_ERROR",
        "message": override_message or default_msg,
        "external_action_taken": False,
        "request_ref": secrets.token_hex(4),
    }


def _strip_live_env() -> None:
    os.environ.pop("SARVAM_API_KEY", None)
    os.environ["CONFORMAINDIC_PUBLIC_OFFLINE_ONLY"] = "1"


def _allowed_origins_from_env() -> tuple[str, ...]:
    raw = (os.environ.get("CONFORMAINDIC_CORS_ORIGINS") or "").strip()
    if not raw:
        return DEFAULT_ALLOWED_ORIGINS
    items = tuple(o.strip().rstrip("/").lower() for o in raw.split(",") if o.strip() and "*" not in o)
    return items or DEFAULT_ALLOWED_ORIGINS


def _require_str(payload: dict[str, Any], key: str, *, default: str = "", max_len: int = 2000) -> str:
    val = payload.get(key, default)
    if val is None:
        return default
    if not isinstance(val, str):
        raise AdapterRequestError("INVALID_INPUT")
    if len(val) > max_len:
        raise AdapterRequestError("PAYLOAD_TOO_LARGE")
    return val


def _require_bool(payload: dict[str, Any], key: str, *, default: bool = False) -> bool:
    val = payload.get(key, default)
    if not isinstance(val, bool):
        raise AdapterRequestError("INVALID_INPUT")
    return val


def _scenario_label(key: str) -> str:
    return key.replace("_", " ").title()


def _text_matches_strict_locale(locale: str, text: str) -> bool:
    """Strict per-character script validator preventing Cyrillic/mixed-script/short-Latin leaks."""
    cleaned = (text or "").strip()
    if not cleaned:
        return False
    if locale == "en-IN":
        return bool(re.search(r"[A-Za-z]", cleaned)) and all(
            ch.isascii() or not ch.isalpha() for ch in cleaned
        )
    script = _SCRIPT_REGEX.get(locale)
    if script is None or not script.search(cleaned):
        return False
    if any(ch.isalpha() and not ch.isascii() and not script.fullmatch(ch) for ch in cleaned):
        return False
    return all(word.lower() in _ALLOWED_LATIN_TOKENS for word in _LATIN_ALPHA_RE.findall(cleaned))


def _serialize_decision(wb: Any) -> dict[str, Any]:
    dec = wb.decision
    rec = wb.record
    probs = dict(rec.probabilities or {})
    top_candidates = [
        {
            "label": label,
            "display_label": _scenario_label(label),
            "probability": round(float(prob), 6),
        }
        for label, prob in sorted(probs.items(), key=lambda kv: kv[1], reverse=True)[:5]
    ]
    reasons = [
        {
            "code": code,
            "explanation": REASON_CODE_EXPLANATIONS.get(code, "Policy safeguard triggered."),
        }
        for code in dec.reason_codes
    ]
    return {
        "outcome": dec.outcome.value,
        "recommended_label": dec.recommended_label,
        "recommended_display_label": _scenario_label(dec.recommended_label) if dec.recommended_label else None,
        "top_probability": round(float(dec.top_probability), 6) if dec.top_probability is not None else None,
        "is_certified_accept": bool(dec.is_certified_accept),
        "can_execute_external_action": False,
        "authorization_label": "ROUTING_ONLY_EXTERNAL_ACTION_BLOCKED",
        "reason_codes": reasons,
        "contract_version": wb.contract.contract_version,
        "top_candidates": top_candidates,
        "entropy_nats": round(float(wb.entropy_nats), 6),
        "normalized_entropy": round(float(wb.normalized_entropy), 6),
        "top_two_margin": round(float(wb.top_two_margin), 6),
        "aps_preview_set": list(wb.aps_preview_set) if wb.aps_preview_set else [],
        "lac_preview_set": list(wb.lac_preview_set) if wb.lac_preview_set else [],
        "plain_explanations": list(wb.plain_explanations),
    }


def _build_clarification_payload(wb: Any, decision_dict: dict[str, Any]) -> dict[str, Any]:
    cands = decision_dict["top_candidates"]
    primary = cands[0] if len(cands) > 0 else {"label": "unknown", "display_label": "Unknown", "probability": 0.0}
    secondary = cands[1] if len(cands) > 1 else {"label": "other", "display_label": "Another meaning", "probability": 0.0}
    needs_clarification = (
        wb.decision.outcome.value in ("REVIEW", "ABSTAIN")
        and (
            wb.top_two_margin < 0.35
            or wb.fixture_id is not None and "ambiguous" in wb.fixture_id
        )
    )
    return {
        "recommended": needs_clarification,
        "question": f"Did you mean “{primary['display_label']}” or “{secondary['display_label']}”?",
        "subtitle": (
            "The offline example has more than one plausible meaning. "
            "Choose what you meant so ConformaIndic records your preference without guessing."
        ),
        "options": [
            {
                "key": primary["label"],
                "label": primary["display_label"],
                "description": (
                    f"Interpret this request as {primary['display_label'].lower()} "
                    f"(raw offline fixture probability {round(primary['probability'] * 100)}%)."
                ),
            },
            {
                "key": secondary["label"],
                "label": secondary["display_label"],
                "description": (
                    f"Interpret this request as {secondary['display_label'].lower()} "
                    f"(raw offline fixture probability {round(secondary['probability'] * 100)}%)."
                ),
            },
            {
                "key": "something_else",
                "label": "Something else",
                "description": "Go back and describe your request in your own words.",
            },
        ],
    }


def _build_receipt_payload(wb: Any, decision_dict: dict[str, Any]) -> dict[str, Any]:
    body = {
        "mode": wb.mode_label,
        "input_pathway": wb.input_pathway,
        "probability_record_sha256": sha256_canonical(wb.record.to_dict()),
        "language_code": wb.language_code,
        "taxonomy_id": wb.taxonomy_id,
        "fixture_id": wb.fixture_id,
        "fixture_match_status": wb.fixture_match_status,
        "original_text": wb.native_text or wb.effective_text,
        "effective_text": wb.effective_text,
        "outcome": decision_dict["outcome"],
        "recommended_label": decision_dict["recommended_label"],
        "top_probability": decision_dict["top_probability"],
        "can_execute_external_action": False,
        "is_certified_accept": False,
        "trust_model": "UNSIGNED_INTERNAL_CONSISTENCY_ONLY_NOT_ORIGIN_AUTHENTICATED",
    }
    digest = sha256_canonical(body)
    return {
        "receipt_id": f"rcpt-offline-{digest[:12]}",
        "probability_record_sha256": body["probability_record_sha256"],
        "sha256": digest,
        "short_digest": digest[:16],
        "trust_model": body["trust_model"],
        "provider_authenticated": False,
        "trust_description": (
            "Unsigned local SHA-256 consistency digest only — NOT provider-authenticated "
            "or cryptographically signed proof."
        ),
        "can_execute_external_action": False,
        "is_certified_accept": False,
        "timestamp_utc": DEFAULT_NOW_UTC,
    }


def _build_unified_readiness_products() -> list[dict[str, Any]]:
    """Single authoritative product readiness table eliminating CP35 P1-03 contradictions."""
    rows: list[dict[str, Any]] = []
    for prod in PRODUCT_REGISTRY:
        rows.append(
            {
                "product_id": prod.product_id,
                "display_name": prod.display_name,
                "group": "core_7",
                "role": prod.role,
                "endpoint": prod.endpoint,
                "model_id": prod.model_id,
                "supported_languages": prod.supported_languages,
                "adapter_status": prod.adapter_status,
                "evidence_scope": "historical_reported_smoke",
                "reported_status": prod.live_verification_status,
                "reported_calls": prod.live_calls_executed,
                "app_execution_mode": "OFFLINE_FIXTURE_MODE",
                "approval_pin": None,
                "limitation": prod.eligibility_note,
                "pricing_summary": prod.pricing_summary,
                "docs_url": prod.docs_url,
            }
        )
    rows.extend(
        [
            {
                "product_id": "content-studio",
                "display_name": "Content Studio (Dubbing API)",
                "group": "expansion_cp35",
                "role": "Async video/audio/subtitle localization (distinct from Saaras/Bulbul/Mayura)",
                "endpoint": "POST /dubbing/jobs",
                "model_id": "editor_flow=false, voice_id=ishita",
                "supported_languages": "15s en-IN -> ta-IN single run reported",
                "adapter_status": "OFFLINE_WORKFLOW_VERIFIED",
                "evidence_scope": "live_verified_with_limitations",
                "reported_status": "LIVE_API_VERIFIED_WITH_LIMITATIONS",
                "reported_calls": 1,  # One job, not one HTTP request.
                "app_execution_mode": "OFFLINE_FIXTURE_MODE",
                "approval_pin": None,
                "limitation": STUDIO_HISTORY + " The 98.8s plan was not executed.",
                "pricing_summary": "PAYG per minute (excl. GST); free allowance coverage beyond this run unverified",
                "docs_url": "",
            },
            {
                "product_id": "voice-agents",
                "display_name": "Voice Agents (Samvaad)",
                "group": "expansion_cp35",
                "role": "Advisory multilingual clarification simulator & closing-language guard",
                "endpoint": "@sarvam/voice-agents-embed | Tests API",
                "model_id": "v3-draft (live blocked)",
                "supported_languages": "ta-IN, kn-IN, en-IN (offline simulation only)",
                "adapter_status": "OFFLINE_SIMULATION_VERIFIED",
                "evidence_scope": "offline_simulation",
                "reported_status": "LIVE_BLOCKED",
                "reported_calls": 0,
                "app_execution_mode": "OFFLINE_SIMULATION_ONLY",
                "approval_pin": None,
                "limitation": VOICE_HISTORY,
                "pricing_summary": "Est. ₹6.00 excl. GST for 3 simulated Tests API runs (not authorized)",
                "docs_url": "",
            },
            {
                "product_id": "indus-cowork",
                "display_name": "Indus Cowork",
                "group": "expansion_cp35",
                "role": "Interactive MCP consumer (no public app-to-Cowork client API)",
                "endpoint": "None (not integrated)",
                "model_id": "N/A",
                "supported_languages": "N/A",
                "adapter_status": "NOT_EXECUTED",
                "evidence_scope": "not_executed",
                "reported_status": "NOT_EXECUTED",
                "reported_calls": 0,
                "app_execution_mode": "NOT_EXECUTED",
                "approval_pin": None,
                "limitation": "Skipped intentionally — no dummy wrapper added.",
                "pricing_summary": "N/A",
                "docs_url": "",
            },
            {
                "product_id": "token-factory",
                "display_name": "Token Factory (Audit Only)",
                "group": "excluded",
                "role": "Excluded from ratified 7-product target; kept live-blocked for audit",
                "endpoint": "Excluded",
                "model_id": "clef / glm5.3-flash",
                "supported_languages": "N/A",
                "adapter_status": "EXCLUDED_LIVE_BLOCKED",
                "evidence_scope": "excluded",
                "reported_status": "EXCLUDED_AUDIT_ONLY",
                "reported_calls": 0,
                "app_execution_mode": "DISABLED",
                "approval_pin": None,
                "limitation": "Excluded from product readiness counts.",
                "pricing_summary": "N/A",
                "docs_url": "",
            },
        ]
    )
    return rows


def handle_health() -> tuple[int, dict[str, Any]]:
    _strip_live_env()
    return 200, {
        "ok": True,
        "adapter_version": ADAPTER_VERSION,
        "mode": "OFFLINE_FIXTURE_MODE",
        "offline_only": True,
        "live_calls_enabled": False,
        "external_actions_enabled": False,
        "api_key_present": False,
        "holds": _HOLDS_SNAPSHOT,
    }


def handle_bootstrap() -> tuple[int, dict[str, Any]]:
    languages = []
    for spec in APP_LANGUAGES:
        ui = get_localized_ui_strings(spec.code)
        fixtures = [
            {
                "fixture_id": fx.fixture_id,
                "label": fx.label,
                "description": fx.description,
                "utterance": fx.utterance,
                "english_translation": fx.english_translation,
                "kind": (
                    "ambiguous"
                    if "ambiguous" in fx.fixture_id
                    else "high_ptop"
                    if "high-ptop" in fx.fixture_id
                    else "default"
                ),
            }
            for fx in get_curated_fixture_examples(spec.code)
        ]
        ex = get_app_example(spec.code)
        languages.append(
            {
                "code": spec.code,
                "name": spec.name,
                "native_name": spec.native_name,
                "script_family": spec.script_family,
                "tier": spec.tier,
                "in_massive_1_1": spec.in_massive_1_1,
                "massive_locale": spec.massive_locale,
                "sarvam_rest_code": spec.sarvam_rest_code,
                "sarvam_realtime_code": spec.sarvam_realtime_code,
                "can_receive_empirical_certification": False,
                "limitation_message": spec.limitation_message,
                "greeting": ui.get("greeting") or ui.get("tagline") or "Welcome",
                "subtitle": ui.get("subtitle") or "Stop confident AI mistakes before they become real-world actions.",
                "sample_speech_transcript": ex.speech_transcript,
                "sample_doc_filename": f"ticket_{spec.code.replace('-', '_')}.pdf",
                "fixtures": fixtures,
            }
        )
    return 200, {
        "ok": True,
        "mode": "OFFLINE_FIXTURE_MODE",
        "external_actions_enabled": False,
        "live_calls_enabled": False,
        "summary_counts": {
            "languages_supported": len(APP_LANGUAGES),
            "languages_primary_scope": len(PRIMARY_LANGUAGE_CODES),
            "languages_exploratory": len(EXPLORATORY_LANGUAGE_CODES),
            "languages_certified": 0,
            "core_products": len(PRODUCT_REGISTRY),
            "excluded_products": len(EXCLUDED_AUDIT_ONLY_PRODUCTS),
        },
        "taxonomies": [
            {
                "id": TAXONOMY_ID_SCENARIOS_18,
                "label": "18 Scenarios (quick demo)",
                "count": len(MASSIVE_18_SCENARIO_CRITERIA),
            },
            {
                "id": TAXONOMY_ID_INTENTS_60,
                "label": "60 Intents (full spec)",
                "count": len(MASSIVE_60_INTENTS),
            },
        ],
        "languages": languages,
        "holds": _HOLDS_SNAPSHOT,
    }


def handle_audio_sample() -> tuple[int, dict[str, Any]]:
    b64 = build_minimal_wav_base64(duration_s=0.25, sample_rate=16000)
    return 200, {
        "ok": True,
        "media_kind": "synthetic_tone_fixture",
        "is_spoken_audio": False,
        "label": "Sample tone (0.25s 440 Hz offline fixture — not spoken audio)",
        "duration_s": 0.25,
        "sample_rate_hz": 16000,
        "mime_type": "audio/wav",
        "audio_base64": b64,
    }


def handle_evaluate(payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    _strip_live_env()
    language_code = _require_str(payload, "language_code", default="hi-IN", max_len=24).strip()
    spec = resolve_language(language_code)
    if spec.tier == "unsupported":
        raise AdapterRequestError("UNSUPPORTED_LOCALE")

    taxonomy_id = _require_str(payload, "taxonomy_id", default=TAXONOMY_ID_SCENARIOS_18, max_len=80).strip()
    if taxonomy_id not in SUPPORTED_TAXONOMIES:
        raise AdapterRequestError("INVALID_INPUT")

    input_pathway = _require_str(payload, "input_pathway", default="text", max_len=40).strip()
    if input_pathway not in SUPPORTED_PATHWAYS:
        raise AdapterRequestError("INVALID_INPUT")

    text_input = _require_str(payload, "text_input", default="", max_len=2000).strip()
    fixture_id = _require_str(payload, "fixture_id", default="", max_len=80).strip() or None
    enable_translate = _require_bool(payload, "enable_translate", default=False)
    enable_105b = _require_bool(payload, "enable_105b_explanation", default=True)
    enable_bulbul = _require_bool(payload, "enable_bulbul_audio", default=False)
    speech_confirmed = _require_bool(payload, "speech_confirmed")
    document_confirmed = _require_bool(payload, "document_confirmed")
    reviewer_dictation_enabled = _require_bool(payload, "reviewer_dictation_enabled", default=False)
    reviewer_dictation_confirmed = _require_bool(payload, "reviewer_dictation_confirmed", default=False)
    reviewer_note_override = _require_str(payload, "reviewer_note_override", default="", max_len=1000).strip() or None

    # The public transport accepts only supported fixture selectors. A document
    # extract or transcript must be confirmed before the service is invoked.
    if set(payload) - {
        "language_code", "taxonomy_id", "input_pathway", "text_input", "fixture_id",
        "enable_translate", "enable_105b_explanation", "enable_bulbul_audio",
        "speech_confirmed", "document_confirmed", "reviewer_dictation_enabled",
        "reviewer_dictation_confirmed", "reviewer_note_override",
    }:
        raise AdapterRequestError("INVALID_INPUT")
    curated = get_curated_fixture_examples(language_code)
    if fixture_id is not None and not any(fx.fixture_id == fixture_id for fx in curated):
        raise AdapterRequestError("INVALID_INPUT")
    if input_pathway == "text" and not text_input and not fixture_id:
        raise AdapterRequestError("INVALID_INPUT", "Enter a request or choose a sample scenario.")
    if text_input:
        matched = match_curated_fixture_example(language_code, text_input)
        if matched and fixture_id and matched.fixture_id != fixture_id:
            raise AdapterRequestError("INVALID_INPUT")
    if input_pathway != "text" and fixture_id and fixture_id != curated[0].fixture_id:
        raise AdapterRequestError("INVALID_INPUT")

    try:
        wb = run_workbench(
            input_pathway=input_pathway,  # type: ignore[arg-type]
            language_code=language_code,
            text_input=text_input,
            taxonomy_id=taxonomy_id,
            use_cached_day1_live=False,
            enable_translate=enable_translate,
            enable_105b_explanation=enable_105b,
            enable_bulbul_audio=enable_bulbul,
            speech_confirmed=speech_confirmed,
            document_confirmed=document_confirmed,
            reviewer_dictation_enabled=reviewer_dictation_enabled,
            reviewer_dictation_confirmed=reviewer_dictation_confirmed,
            reviewer_note_override=reviewer_note_override,
            fixture_id=fixture_id,
            now_utc=DEFAULT_NOW_UTC,
        )
    except UserConfirmationRequiredError:
        return _error_envelope("CONFIRMATION_REQUIRED")
    except WorkbenchUnavailable:
        return 200, {
            "ok": True,
            "status": "UNAVAILABLE",
            "reason": "UNMATCHED_CUSTOM_TEXT_OFFLINE",
            "title": "Unavailable in offline demo",
            "message": "No probability, verdict, receipt, or history entry was generated for this input.",
            "original_text": text_input,
            "language_code": language_code,
            "language_name": spec.name,
            "decision": None,
            "probabilities": None,
            "score": None,
            "receipt": None,
            "can_save_history": False,
            "can_export": False,
            "external_actions_enabled": False,
            "suggested_fixtures": [
                {"fixture_id": fx.fixture_id, "label": fx.label, "utterance": fx.utterance}
                for fx in curated
            ],
        }

    if (
        wb.fixture_match_status != "MATCHED_CURATED_FIXTURE"
        or wb.decision.is_certified_accept
        or wb.decision.execution_authorization.can_execute_external_action
        or wb.decision.outcome.value not in ("REVIEW", "ABSTAIN")
    ):
        return _error_envelope("INTERNAL_ERROR")
    decision_dict = _serialize_decision(wb)
    receipt = _build_receipt_payload(wb, decision_dict)
    clarification = _build_clarification_payload(wb, decision_dict)
    sidechannel = get_sidechannel_translation(
        language_code=language_code,
        fixture_id=wb.fixture_id,
        original_text=wb.native_text or "",
    )

    audio_payload = None
    if wb.speech is not None:
        audio_payload = {
            "media_kind": "synthetic_tone_fixture",
            "is_spoken_audio": False,
            "label": "Sample tone (0.25s 440 Hz offline fixture — not spoken audio)",
            "model": wb.speech.model,
            "duration_s": 0.25,
            "mime_type": "audio/wav",
            "audio_base64": build_minimal_wav_base64(duration_s=0.25, sample_rate=16000),
            "publication_hold": "C-04: Do not publish Bulbul-generated audio.",
        }

    return 200, {
        "ok": True,
        "status": "EVALUATED",
        "mode": wb.mode_label,
        "evidence_tag": "OFFLINE_FIXTURE_NOT_LIVE_API",
        "input_pathway": wb.input_pathway,
        "language_code": wb.language_code,
        "language_name": wb.language_name,
        "native_name": wb.native_name,
        "language_tier": wb.language_tier,
        "in_massive_1_1": wb.in_massive_1_1,
        "taxonomy_id": wb.taxonomy_id,
        "fixture_id": wb.fixture_id,
        "fixture_label": wb.fixture_label,
        "fixture_match_status": wb.fixture_match_status,
        "original_text": wb.native_text or wb.effective_text,
        "effective_text": wb.effective_text,
        "decision": decision_dict,
        "clarification": clarification,
        "receipt": receipt,
        "advisory_explanation": (
            {
                "model": wb.advisory_explanation.model,
                "text": wb.advisory_explanation.text,
                "never_overrides_verdict": True,
                "source_kind": "offline_fixture",
            }
            if wb.advisory_explanation is not None
            else None
        ),
        "speech_preview": audio_payload,
        "transcript": (
            {
                "text": wb.transcript.transcript,
                "language_code": wb.transcript.language_code,
                "requires_user_confirmation": True,
                "source_kind": "offline_fixture",
            }
            if wb.transcript is not None
            else None
        ),
        "document": (
            {
                "filename": wb.document.filename,
                "sanitized_text": wb.document.sanitized_text,
                "trusted": False,
                "injection_flags": list(wb.document.injection_flags),
                "retention_disclosure": "Document AI retains uploads for 8 days (historical live policy).",
                "source_kind": "offline_fixture",
            }
            if wb.document is not None
            else None
        ),
        "translation": (
            {
                "translated_text": wb.translation.translated_text,
                "source_language_code": wb.translation.source_language_code,
                "target_language_code": wb.translation.target_language_code,
                "is_translated_input": True,
                "isolated_path": "TRANSLATED_ROBUSTNESS_PATH",
                "source_kind": "offline_fixture",
            }
            if wb.translation is not None
            else None
        ),
        "sidechannel_translation": sidechannel,
        "reviewer_note": (
            {
                "note_text": wb.reviewer_dictation_note.note_text,
                "language_code": wb.reviewer_dictation_note.dictation.language_code,
                "confirmed_by_reviewer": wb.reviewer_dictation_note.confirmed_by_reviewer,
                "suggested_label": wb.reviewer_dictation_note.reviewer_label_suggestion,
                "can_override_decision": False,
                "source_kind": "offline_fixture",
            }
            if wb.reviewer_dictation_note is not None
            else None
        ),
        "notes": list(wb.notes),
        "can_save_history": True,
        "can_export": True,
        "external_actions_enabled": False,
    }


def handle_clarify(payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    _strip_live_env()
    selected_key = _require_str(payload, "selected_choice_key", default="", max_len=120).strip()
    if not selected_key:
        raise AdapterRequestError("MISSING_CHOICE")
    language_code = _require_str(payload, "language_code", default="hi-IN", max_len=24).strip()
    spec = resolve_language(language_code)
    if spec.tier == "unsupported":
        raise AdapterRequestError("UNSUPPORTED_LOCALE")
    taxonomy_id = _require_str(payload, "taxonomy_id", default=TAXONOMY_ID_SCENARIOS_18, max_len=80).strip()
    if taxonomy_id not in SUPPORTED_TAXONOMIES:
        raise AdapterRequestError("INVALID_INPUT")
    input_pathway = _require_str(payload, "input_pathway", default="text", max_len=40).strip()
    if input_pathway not in SUPPORTED_PATHWAYS:
        raise AdapterRequestError("INVALID_INPUT")
    enable_translate = _require_bool(payload, "enable_translate", default=False)
    original_digest = _require_str(payload, "original_receipt_sha256", default="", max_len=128).strip()
    original_text = _require_str(payload, "original_text", default="", max_len=2000).strip()
    fixture_id = _require_str(payload, "fixture_id", default="", max_len=80).strip() or None

    if not _HEX64_RE.fullmatch(original_digest):
        raise AdapterRequestError("INVALID_INPUT")

    curated = get_curated_fixture_examples(language_code)
    if fixture_id is not None:
        if not any(fx.fixture_id == fixture_id for fx in curated):
            raise AdapterRequestError("INVALID_INPUT")
    elif input_pathway == "text":
        matched = match_curated_fixture_example(language_code, original_text)
        if matched is None:
            raise AdapterRequestError("INVALID_INPUT")
        fixture_id = matched.fixture_id

    if not original_text or not fixture_id:
        raise AdapterRequestError("INVALID_INPUT")
    if input_pathway != "text" and fixture_id != curated[0].fixture_id:
        raise AdapterRequestError("INVALID_INPUT")
    # Replay the real offline evaluation so forged receipts or arbitrary choice labels are rejected.
    wb = run_workbench(
        input_pathway=input_pathway,  # type: ignore[arg-type]
        language_code=language_code,
        text_input=original_text if input_pathway == "text" else "",
        taxonomy_id=taxonomy_id,
        use_cached_day1_live=False,
        enable_translate=enable_translate,
        enable_105b_explanation=False,
        enable_bulbul_audio=False,
        speech_confirmed=True,
        document_confirmed=True,
        fixture_id=fixture_id,
        now_utc=DEFAULT_NOW_UTC,
    )
    decision_dict = _serialize_decision(wb)
    expected_receipt = _build_receipt_payload(wb, decision_dict)
    if (
        original_text != (wb.native_text or wb.effective_text)
        or not hmac.compare_digest(expected_receipt["sha256"], original_digest)
    ):
        raise AdapterRequestError("INVALID_INPUT")

    clarification = _build_clarification_payload(wb, decision_dict)
    valid_options = {opt["key"]: opt["label"] for opt in clarification["options"]}
    if not clarification["recommended"] or selected_key not in valid_options:
        raise AdapterRequestError("INVALID_CHOICE")

    canonical_label = valid_options[selected_key]

    if selected_key == "something_else":
        return 200, {
            "ok": True,
            "status": "EDIT_REQUESTED",
            "message": "Describe your request in your own words. No external action occurred.",
            "external_action_authorized": False,
        }

    confirmed_payload = {
        "mode": "OFFLINE_FIXTURE_MODE",
        "language_code": language_code,
        "taxonomy_id": taxonomy_id,
        "fixture_id": wb.fixture_id,
        "input_pathway": wb.input_pathway,
        "original_receipt_sha256": expected_receipt["sha256"],
        "selected_choice_key": selected_key,
        "selected_choice_label": canonical_label,
        "external_action_authorized": False,
        "overrides_statistical_verdict": False,
        "timestamp_utc": DEFAULT_NOW_UTC,
    }
    digest = sha256_canonical(confirmed_payload)
    return 200, {
        "ok": True,
        "status": "INTERPRETATION_CONFIRMED",
        "original_text": wb.native_text or wb.effective_text,
        "confirmed_interpretation": canonical_label,
        "selected_choice_key": selected_key,
        "decision_status": "Interpretation allowed. External action blocked.",
        "safety_confirmation": "No external action was taken.",
        "external_action_authorized": False,
        "overrides_statistical_verdict": False,
        "receipt_id": f"rcpt-clarified-{digest[:12]}",
        "sha256": digest,
        "short_digest": digest[:16],
        "trust_model": "UNSIGNED_INTERNAL_CONSISTENCY_ONLY_NOT_ORIGIN_AUTHENTICATED",
    }


def handle_voice_intake(payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    language_code = _require_str(payload, "language_code", default="kn-IN", max_len=24).strip()
    if resolve_language(language_code).tier == "unsupported":
        raise AdapterRequestError("UNSUPPORTED_LOCALE")
    res = prepare_speech_intake(language_code)
    return 200, {
        "ok": True,
        "mode": "OFFLINE_FIXTURE_MODE",
        "model": "saaras:v4",
        "language_code": res.language_code,
        "transcript": res.transcript,
        "requires_user_confirmation": True,
        "audio_sample": handle_audio_sample()[1],
    }


def handle_document_intake(payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    language_code = _require_str(payload, "language_code", default="hi-IN", max_len=24).strip()
    if resolve_language(language_code).tier == "unsupported":
        raise AdapterRequestError("UNSUPPORTED_LOCALE")
    include_injection = _require_bool(payload, "include_injection", default=False)
    res = prepare_document_intake(language_code, include_injection=include_injection)
    return 200, {
        "ok": True,
        "mode": "OFFLINE_FIXTURE_MODE",
        "model": "sarvam-vision-v1",
        "filename": res.filename,
        "language": res.language,
        "sanitized_text": res.sanitized_text,
        "trusted": False,
        "injection_flags": list(res.injection_flags),
        "requires_user_confirmation": True,
        "retention_disclosure": "Document AI retains uploads for 8 days (historical live policy).",
    }


def handle_translate_preview(payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    language_code = _require_str(payload, "language_code", default="hi-IN", max_len=24).strip()
    if resolve_language(language_code).tier == "unsupported":
        raise AdapterRequestError("UNSUPPORTED_LOCALE")
    fixture_id = _require_str(payload, "fixture_id", default="", max_len=80).strip() or None
    original_text = _require_str(payload, "original_text", default="", max_len=2000).strip()
    return 200, {
        "ok": True,
        **get_sidechannel_translation(
            language_code=language_code,
            fixture_id=fixture_id,
            original_text=original_text,
        ),
    }


def handle_dictate_note(payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    language_code = _require_str(payload, "language_code", default="od-IN", max_len=24).strip()
    if resolve_language(language_code).tier == "unsupported":
        raise AdapterRequestError("UNSUPPORTED_LOCALE")
    note_override = _require_str(payload, "note_text", default="", max_len=1000).strip() or None
    confirmed = _require_bool(payload, "confirmed_by_reviewer", default=False)
    fixture_id = _require_str(payload, "fixture_id", default="", max_len=80).strip() or None
    if fixture_id is not None:
        valid_ids = {fx.fixture_id for fx in get_curated_fixture_examples(language_code)}
        if fixture_id not in valid_ids:
            raise AdapterRequestError("INVALID_INPUT")
    # Build decision context from the real workbench pass for that language/fixture.
    wb = run_workbench(
        input_pathway="text",
        language_code=language_code,
        taxonomy_id=TAXONOMY_ID_SCENARIOS_18,
        enable_105b_explanation=False,
        fixture_id=fixture_id,
        now_utc=DEFAULT_NOW_UTC,
    )
    if wb.decision.outcome.value not in ("REVIEW", "ABSTAIN"):
        return _error_envelope("DICTATION_NOT_APPLICABLE")
    note = prepare_dictation_review_note(
        wb.decision,
        language_code,
        note_override=note_override,
        confirmed_by_reviewer=confirmed,
        contract_version=wb.contract.contract_version,
        fixture_id=fixture_id,
    )
    return 200, {
        "ok": True,
        "mode": "OFFLINE_FIXTURE_MODE",
        "model": "dictate-v1-2026-11-05",
        "app_locale": language_code,
        "dictate_api_locale": note.dictation.language_code,
        "note_text": note.note_text,
        "confirmed_by_reviewer": note.confirmed_by_reviewer,
        "suggested_label": note.reviewer_label_suggestion,
        "bound_decision_outcome": wb.decision.outcome.value,
        "can_override_decision": False,
        "external_action_authorized": False,
    }


def handle_evidence() -> tuple[int, dict[str, Any]]:
    receipt = build_default_manifest_receipt()
    tamper = run_tamper_verification_scenarios()
    synth = run_synthetic_evaluation_dashboard()
    # Replace stale pre-CP25 wording in not_measured_live_metrics without modifying app_service.py.
    corrected_metrics = []
    for row in synth["not_measured_live_metrics"]:
        if "products 2-7" in row["metric"]:
            corrected_metrics.append(
                {
                    "metric": row["metric"],
                    "status": "NOT MEASURED",
                    "notes": (
                        "Historical per-product smoke checks are reported separately in Product readiness; "
                        "benchmark latency/cost remains NOT MEASURED."
                    ),
                }
            )
        else:
            corrected_metrics.append(row)
    return 200, {
        "ok": True,
        "mode": "OFFLINE_FIXTURE_MODE",
        "manifest_receipt": receipt,
        "tamper_scenarios": tamper,
        "policy_safeguards": {
            "model": "Offline fixture · no live model",
            "taxonomy": "18-scenario demo / 60-intent full specification",
            "conformal_method": "Preview · not validated on held-out data",
            "risk_target": "Not asserted for this demo",
            "external_action_authorization": False,
            "approved_plan_sha256": None,
            "hard_max_calls": 48,
            "trust_model": "UNSIGNED_INTERNAL_CONSISTENCY_ONLY_NOT_ORIGIN_AUTHENTICATED",
        },
        "decision_trace": [
            {
                "step": "01",
                "title": "Input provenance",
                "detail": "Public fixture is identified and tagged non-live.",
                "badge": "Present",
                "tone": "mint",
            },
            {
                "step": "02",
                "title": "Probability validation",
                "detail": "Normalization and top-two margin preview verified.",
                "badge": "Preview",
                "tone": "accent",
            },
            {
                "step": "03",
                "title": "Calibration replay",
                "detail": "No held-out cal-A / cal-B replay attached to this demo.",
                "badge": "Missing",
                "tone": "amber",
            },
            {
                "step": "04",
                "title": "Frozen-plan approval",
                "detail": "APPROVED_PLAN_SHA256 is None; live execution blocked.",
                "badge": "Not approved",
                "tone": "red",
            },
        ],
        "synthetic_dashboard": {
            "disclaimer": synth["disclaimer"],
            "evidence_tag": "SYNTHETIC_NOT_EMPIRICAL",
            "n_cal_a": synth["n_cal_a"],
            "n_cal_b": synth["n_cal_b"],
            "n_test": synth["n_test"],
            "baseline_rows": synth["baseline_rows"],
            "not_measured_live_metrics": corrected_metrics,
        },
        "holds": _HOLDS_SNAPSHOT,
    }


def handle_readiness() -> tuple[int, dict[str, Any]]:
    embed_cfg = build_voice_embed_config(env={"CONFORMAINDIC_PUBLIC_OFFLINE_ONLY": "1"})
    return 200, {
        "ok": True,
        "mode": "OFFLINE_FIXTURE_MODE",
        "evidence_separation_notice": (
            "Historical provider smoke checks are reported individually per locale. "
            "This web app runs strictly offline fixtures. Voice Agents entries are offline simulations. "
            "All live approval pins remain unset (None)."
        ),
        "products": _build_unified_readiness_products(),
        "language_matrix": language_capability_matrix_rows(),
        "product_distinction": list(PRODUCT_DISTINCTION_ROWS),
        "content_studio_closure": _PRESERVED_CONTENT_STUDIO_CLOSURE,
        "dubbing_assets": [
            {
                "asset_key": key,
                "label": asset.label,
                "filename": asset.filename,
                "duration_s": asset.duration_s,
                "sample_source_transcript": asset.sample_source_transcript,
            }
            for key, asset in EDUCATIONAL_ASSETS.items()
        ],
        "voice_embed_config": asdict(embed_cfg),
        "voice_locales": list(SUPPORTED_VOICE_LOCALES),
        "voice_scenarios": [
            {
                "scenario_key": sk,
                "label": sk.replace("_", " ").title(),
                "choices_by_locale": {
                    loc: [{"key": k, "label": lbl} for k, lbl in get_voice_scenario_choices(loc, sk)]  # type: ignore[arg-type]
                    for loc in SUPPORTED_VOICE_LOCALES
                },
            }
            for sk in SUPPORTED_VOICE_SCENARIOS
        ],
        "holds": _HOLDS_SNAPSHOT,
    }


def handle_content_studio_plan(payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    asset_key = _require_str(payload, "asset_key", default="briefing_15s", max_len=40).strip()
    target_lang = _require_str(payload, "target_lang", default="ta-IN", max_len=16).strip()
    if asset_key not in SUPPORTED_DUBBING_ASSETS:
        raise AdapterRequestError("INVALID_INPUT")
    if target_lang not in SUPPORTED_DUBBING_TARGETS:
        raise AdapterRequestError("UNSUPPORTED_LOCALE")
    plan = build_educational_dubbing_plan(
        asset_key=asset_key,  # type: ignore[arg-type]
        target_lang=target_lang,  # type: ignore[arg-type]
    )
    return 200, {
        "ok": True,
        "mode": "OFFLINE_PLAN_ONLY",
        "plan": asdict(plan),
        "approval_pin": None,
        "external_actions_enabled": False,
    }


def handle_content_studio_check(payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    """Strict locale-isolated content preservation screening (fixes P1-02)."""
    target_lang = _require_str(payload, "target_lang", default="ta-IN", max_len=16).strip()
    sample_locale = _require_str(payload, "sample_locale", default=target_lang, max_len=16).strip()
    source_transcript = _require_str(payload, "source_transcript", default="", max_len=2000).strip()
    dubbed_text = _require_str(payload, "dubbed_text", default="", max_len=2000).strip()

    if target_lang not in SUPPORTED_DUBBING_TARGETS or sample_locale not in SUPPORTED_DUBBING_TARGETS:
        raise AdapterRequestError("UNSUPPORTED_LOCALE")

    # P1-02: Hard block cross-locale verification! Never inherit another language's PASS.
    if sample_locale != target_lang:
        return 200, {
            "ok": True,
            "status": "BLOCKED_CROSS_LOCALE",
            "screening_only": True,
            "passed": None,
            "target_lang": target_lang,
            "sample_locale": sample_locale,
            "issues": [
                f"Cross-locale check blocked: plan target is {target_lang} but sample text locale is {sample_locale}."
            ],
            "requires_human_language_review": True,
            "preserved_live_run": _PRESERVED_CONTENT_STUDIO_CLOSURE,
        }

    # Require explicit brand check even if source_transcript is left blank.
    effective_source = source_transcript or "ConformaIndic no external action"
    # Check target-script presence (English-only text MUST fail for Indic target languages).
    script_re = _SCRIPT_REGEX[target_lang]
    target_script_present = bool(script_re.search(dubbed_text))
    base_report = verify_dubbing_content_preservation(
        source_transcript=effective_source,
        dubbed_text=dubbed_text,
        target_lang=target_lang,  # type: ignore[arg-type]
    )

    dub_l = dubbed_text.lower()
    strict_uncertainty = any(m.lower() in dub_l for m in _STRICT_UNCERTAINTY_MARKERS[target_lang])
    affirmative_action = bool(_AFFIRMATIVE_ACTION_PATTERNS[target_lang].search(dubbed_text)) or bool(
        _AFFIRMATIVE_ACTION_PATTERNS["en-IN"].search(dubbed_text)
    )
    strict_safety = (
        any(m.lower() in dub_l for m in _STRICT_SAFETY_MARKERS[target_lang])
        and not affirmative_action
    )
    brand_hits = [t for t in KNOWN_BRAND_CORRUPTIONS if t in dub_l]
    guarantee_hits = [t for t in PROHIBITED_GUARANTEE_TERMS if t in dub_l]

    issues = list(base_report.issues)
    if not target_script_present:
        issues.append(f"Target-script evidence missing: text contains no {target_lang} script characters.")
    if not strict_uncertainty:
        issues.append(f"Target-language ({target_lang}) uncertainty/clarification marker missing (English-only fallback rejected).")
    if affirmative_action:
        issues.append("Affirmative external-action statement detected; safety disclosure requires explicit negation.")
    elif not strict_safety:
        issues.append(f"Target-language ({target_lang}) negated safety disclosure missing (bare noun or English fallback rejected).")
    dedup_issues = list(dict.fromkeys(issues))

    strict_passed = bool(
        dubbed_text
        and target_script_present
        and base_report.brand_preserved
        and not brand_hits
        and not guarantee_hits
        and strict_uncertainty
        and strict_safety
    )
    return 200, {
        "ok": True,
        "status": "SCREENING_PASSED" if strict_passed else "SCREENING_FAILED",
        "screening_only": True,
        "screening_label": "Automated keyword screening step only — not linguistic certification",
        "passed": strict_passed,
        "target_lang": target_lang,
        "sample_locale": sample_locale,
        "target_script_present": target_script_present,
        "brand_preserved": base_report.brand_preserved and not brand_hits,
        "brand_corruption_hits": brand_hits,
        "uncertainty_preserved": strict_uncertainty,
        "safety_limitation_preserved": strict_safety,
        "prohibited_guarantee_hits": guarantee_hits,
        "issues": dedup_issues,
        "requires_human_language_review": True,
        "preserved_live_run": _PRESERVED_CONTENT_STUDIO_CLOSURE,
    }


def handle_voice_simulate(payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    """Strict offline Voice Agents simulator (fixes P2-08)."""
    language_code = _require_str(payload, "language_code", default="", max_len=24).strip()
    if language_code not in SUPPORTED_VOICE_LOCALES:
        raise AdapterRequestError("UNSUPPORTED_LOCALE")
    scenario_key = _require_str(payload, "scenario_key", default="ambiguous_clarification", max_len=60).strip()
    if scenario_key not in SUPPORTED_VOICE_SCENARIOS:
        raise AdapterRequestError("INVALID_INPUT")
    choice_key = _require_str(payload, "choice_key", default="", max_len=80).strip()
    if not choice_key:
        raise AdapterRequestError("MISSING_CHOICE")
    valid_choices = dict(get_voice_scenario_choices(language_code, scenario_key))  # type: ignore[arg-type]
    if choice_key not in valid_choices:
        raise AdapterRequestError("INVALID_CHOICE")
    closing_override = payload.get("closing_override")
    if closing_override is not None and not isinstance(closing_override, str):
        raise AdapterRequestError("INVALID_INPUT")
    cleaned_closing = closing_override.strip() if isinstance(closing_override, str) and closing_override.strip() else None

    if cleaned_closing is not None and not _text_matches_strict_locale(language_code, cleaned_closing):
        return _error_envelope("CLOSING_LANGUAGE_MISMATCH")

    try:
        res = run_voice_clarification_session(
            language_code=language_code,
            scenario_key=scenario_key,  # type: ignore[arg-type]
            choice_key=choice_key,
            closing_override=cleaned_closing,
        )
    except VoiceLanguageConsistencyError:
        return _error_envelope("CLOSING_LANGUAGE_MISMATCH")

    opening_consistent = _text_matches_strict_locale(language_code, res.view.original_request)
    question_consistent = _text_matches_strict_locale(language_code, res.view.question)
    ack_consistent = _text_matches_strict_locale(language_code, res.acknowledgment)
    closing_consistent = _text_matches_strict_locale(language_code, res.closing)
    overall_consistent = (
        opening_consistent
        and question_consistent
        and ack_consistent
        and closing_consistent
        and res.language_consistent
    )
    return 200, {
        "ok": True,
        "mode": "OFFLINE_SIMULATION",
        "selection_origin": "offline_simulation",
        "live_status": "BLOCKED_PENDING_OWNER_LIVE_APPROVAL",
        "locale": res.locale,
        "scenario_key": res.scenario_key,
        "selected_choice_key": res.selected_choice_key,
        "selected_choice_label": res.selected_choice_label,
        "original_request": res.view.original_request,
        "question": res.view.question,
        "acknowledgment": res.acknowledgment,
        "closing": res.closing,
        "acknowledgment_language_ok": ack_consistent,
        "closing_language_ok": closing_consistent,
        "language_consistent": overall_consistent,
        "safety_preserved": res.safety_preserved,
        "tools_enabled": [],
        "can_override_decision": False,
        "external_execution": False,
        "transcript_sha256": res.transcript_sha256,
    }


def handle_voice_closing_check(payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    locale = _require_str(payload, "locale", default="", max_len=16).strip()
    if locale not in SUPPORTED_VOICE_LOCALES:
        raise AdapterRequestError("UNSUPPORTED_LOCALE")
    closing_text = _require_str(payload, "closing_text", default="", max_len=500).strip()
    if not closing_text:
        raise AdapterRequestError("INVALID_INPUT")
    try:
        verified = enforce_localized_closing(locale, closing_text)  # type: ignore[arg-type]
    except VoiceLanguageConsistencyError:
        return 200, {
            "ok": True,
            "passed": False,
            "blocked_code": "CLOSING_LANGUAGE_REGRESSION_BLOCKED",
            "locale": locale,
            "message": f"Blocked: closing text does not match session locale '{locale}'.",
        }
    strict_ok = _text_matches_strict_locale(locale, verified)
    return 200, {
        "ok": True,
        "passed": strict_ok,
        "blocked_code": None if strict_ok else "CLOSING_LANGUAGE_REGRESSION_BLOCKED",
        "locale": locale,
        "message": (
            "Closing message matches the session locale."
            if strict_ok
            else f"Blocked: closing text does not match session locale '{locale}'."
        ),
    }


def handle_design_system() -> tuple[int, dict[str, Any]]:
    return 200, {
        "ok": True,
        "orb_states": [
            {"id": "idle", "index": "01 / 04", "label": "Idle", "description": "Diffuse bands drift without a focal point.", "pill": "Ready to inspect · Actions blocked"},
            {"id": "processing", "index": "02 / 04", "label": "Processing", "description": "Bands converge as the check compares possible meanings.", "pill": "Checking request · Actions blocked"},
            {"id": "confirmed", "index": "03 / 04", "label": "Confirmed", "description": "Interpretation confirmed; resolved states hold still.", "pill": "Allowed · Interpretation only"},
            {"id": "ambiguous", "index": "04 / 04", "label": "Ambiguous", "description": "Competing meanings detected; pauses to ask instead of guess.", "pill": "Needs clarification · Action blocked"},
            {"id": "error", "index": "05 / 05", "label": "Error", "description": "Safe failure template; no external action occurred.", "pill": "Action blocked"},
        ],
        "motion_rules": (
            "Use a soft fade or slide under 250 ms. Processing may breathe gently; "
            "resolved states hold still. On reduced-motion or low-power devices, use "
            "the matching static orb state. Status text remains visible in every mode."
        ),
        "interaction_rules": (
            "On Home, drag to turn the orb or tap once for a gentle bounce. "
            "Still view disables both gestures; turn motion back on at any time. "
            "Motion never changes the decision, and verdicts stay still."
        ),
    }


def dispatch_api(method: str, path: str, body: dict[str, Any] | None = None) -> tuple[int, dict[str, Any]]:
    """Pure dispatch function testable without sockets."""
    _strip_live_env()
    try:
        if path.startswith("/api/v2/live/"):
            if method == "GET" and path == "/api/v2/live/capabilities":
                from conformaindic.data.languages import (
                    APP_LANGUAGES,
                    EXPLORATORY_LANGUAGE_CODES,
                    PRIMARY_LANGUAGE_CODES,
                    sarvam_locale_for,
                )
                return (
                    200,
                    {
                        "api_version": "cp40-viveka-live-v1",
                        "live_mode_enabled": False,
                        "key_configured": False,
                        "live_ready": False,
                        "reason": "OFFLINE_ADAPTER_ONLY",
                        "approved_plan_sha256": None,
                        "scientific_certification": False,
                        "external_actions_enabled": False,
                        "automatic_retries": 0,
                        "ui_languages": ["en-US", "ta-IN", "hi-IN", "kn-IN"],
                        "primary_input_languages": list(PRIMARY_LANGUAGE_CODES),
                        "exploratory_input_languages": list(EXPLORATORY_LANGUAGE_CODES),
                        "language_matrix": [
                            {
                                "code": s.code,
                                "name": s.name,
                                "native_name": s.native_name,
                                "tier": s.tier,
                                "is_ui_language": s.code in ("en-US", "ta-IN", "hi-IN", "kn-IN"),
                                "prism_supported": True,
                                "sarvam_105b_supported": True,
                                "saaras_stt_supported": True,
                                "saaras_api_code": sarvam_locale_for(s.code, "stt_rest"),
                                "bulbul_tts_supported": True,
                                "bulbul_api_code": sarvam_locale_for(s.code, "tts"),
                                "certification_eligible": s.code in PRIMARY_LANGUAGE_CODES,
                                "note": (
                                    "Primary benchmark tier (uncertified)."
                                    if s.code in PRIMARY_LANGUAGE_CODES
                                    else "Exploratory application language."
                                ),
                            }
                            for s in APP_LANGUAGES
                        ],
                    },
                )
            return (
                503,
                {
                    "status": "UNAVAILABLE",
                    "error_code": "LIVE_MODE_DISABLED",
                    "message": (
                        "Live voice and text processing are unavailable in offline demo mode. "
                        "Use the offline preview or connect to an authorized live server."
                    ),
                    "is_live": False,
                    "fallback_used": False,
                    "external_action_taken": False,
                },
            )

        if path.startswith("/api/v2/"):
            from conformaindic.viveka_v2_api import dispatch_v2_api

            v2_result = dispatch_v2_api(method, path, body)
            if v2_result is not None:
                return v2_result

        if method == "GET":
            if path == "/api/health":
                return handle_health()
            if path == "/api/bootstrap":
                return handle_bootstrap()
            if path == "/api/audio/sample":
                return handle_audio_sample()
            if path == "/api/evidence":
                return handle_evidence()
            if path == "/api/readiness":
                return handle_readiness()
            if path == "/api/design-system":
                return handle_design_system()
            if path.startswith("/api/"):
                return _error_envelope("NOT_FOUND")
            return _error_envelope("NOT_FOUND")

        if method == "POST":
            data = body if body is not None else {}
            if path == "/api/evaluate":
                return handle_evaluate(data)
            if path == "/api/clarify":
                return handle_clarify(data)
            if path == "/api/voice/intake":
                return handle_voice_intake(data)
            if path == "/api/document/intake":
                return handle_document_intake(data)
            if path == "/api/translate/preview":
                return handle_translate_preview(data)
            if path == "/api/dictate/note":
                return handle_dictate_note(data)
            if path == "/api/content-studio/plan":
                return handle_content_studio_plan(data)
            if path == "/api/content-studio/check":
                return handle_content_studio_check(data)
            if path == "/api/voice/simulate":
                return handle_voice_simulate(data)
            if path == "/api/voice/closing-check":
                return handle_voice_closing_check(data)
            if path.startswith("/api/"):
                return _error_envelope("NOT_FOUND")
            return _error_envelope("NOT_FOUND")

        return _error_envelope("METHOD_NOT_ALLOWED")
    except WorkbenchUnavailable:
        return _error_envelope("INVALID_INPUT")
    except AdapterRequestError as exc:
        return _error_envelope(exc.code, override_message=exc.override_message)
    except Exception:
        # P1-04: Never expose raw exception text, paths, URLs, secrets, or tracebacks.
        return _error_envelope("INTERNAL_ERROR")


def make_handler(
    *,
    allowed_origins: tuple[str, ...],
    static_dir: Path | None = None,
) -> type[BaseHTTPRequestHandler]:
    resolved_static = static_dir.resolve() if static_dir and static_dir.is_dir() else None
    static_expected = static_dir is not None

    def _static_ready() -> bool:
        return (not static_expected) or (resolved_static is not None and (resolved_static / "index.html").is_file())

    class AdapterHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        timeout = 60

        def log_message(self, format: str, *args: Any) -> None:
            # Suppress verbose access logs containing request details in public mode.
            return

        def _set_common_headers(
            self,
            status: int,
            content_type: str,
            length: int,
            *,
            close_connection: bool = False,
            is_static: bool = False,
        ) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(length))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Permissions-Policy", "microphone=(), camera=(), geolocation=()")
            if os.environ.get("CONFORMAINDIC_ENABLE_HSTS") == "1":
                self.send_header("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data:; media-src 'self' data:; connect-src 'self'; "
                "object-src 'none'; base-uri 'self'; frame-ancestors 'none'",
            )
            self.send_header("Cache-Control", "no-cache" if is_static else "no-store")
            if close_connection:
                self.send_header("Connection", "close")
                self.close_connection = True
            origin = (self.headers.get("Origin") or "").strip().rstrip("/").lower()
            norm_allowed = tuple(o.strip().rstrip("/").lower() for o in allowed_origins if o.strip() and "*" not in o)
            if origin and origin in norm_allowed:
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Vary", "Origin")
                self.send_header("Access-Control-Allow-Methods", "GET, HEAD, POST, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")
                self.send_header("Access-Control-Max-Age", "600")
            self.end_headers()

        def _send_json(
            self,
            status: int,
            payload: dict[str, Any],
            *,
            head_only: bool = False,
            close_connection: bool = False,
        ) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self._set_common_headers(
                status,
                "application/json; charset=utf-8",
                len(raw),
                close_connection=close_connection,
            )
            if not head_only:
                self.wfile.write(raw)

        def _serve_static(self, req_path: str, *, head_only: bool = False) -> bool:
            if resolved_static is None:
                return False
            decoded = unquote(req_path)
            if "\x00" in decoded or "\\" in decoded:
                return False
            rel = decoded.lstrip("/") or "index.html"
            if ".." in Path(rel).parts:
                return False
            candidate = (resolved_static / rel).resolve()
            if not str(candidate).startswith(str(resolved_static) + os.sep) and candidate != resolved_static:
                return False
            if candidate.is_dir() or not candidate.is_file():
                # SPA fallback only for non-asset navigation routes.
                if "." in Path(rel).name:
                    return False
                candidate = (resolved_static / "index.html").resolve()
                if not candidate.is_file():
                    return False
            raw = candidate.read_bytes()
            ctype = mimetypes.guess_type(str(candidate))[0] or "application/octet-stream"
            if ctype.startswith("text/") or ctype == "application/javascript":
                ctype = f"{ctype}; charset=utf-8"
            self._set_common_headers(200, ctype, len(raw), is_static=True)
            if not head_only:
                self.wfile.write(raw)
            return True

        def do_OPTIONS(self) -> None:
            self._set_common_headers(204, "text/plain; charset=utf-8", 0)

        def do_HEAD(self) -> None:
            path = urlparse(self.path).path
            if path == "/healthz":
                self._send_json(200, {"ok": True, "service": "viveka-ai"}, head_only=True)
                return
            if path == "/readyz":
                static_ok = _static_ready()
                self._send_json(
                    200 if static_ok else 503,
                    {
                        "ok": static_ok,
                        "service": "viveka-ai",
                        "mode": "OFFLINE_FIXTURE_MODE",
                        "static_assets_ready": static_ok,
                        "live_ready": False,
                        "external_actions_enabled": False,
                    },
                    head_only=True,
                )
                return
            if path.startswith("/api/"):
                status, payload = dispatch_api("GET", path)
                self._send_json(status, payload, head_only=True)
                return
            if self._serve_static(path, head_only=True):
                return
            status, payload = _error_envelope("NOT_FOUND")
            self._send_json(status, payload, head_only=True)

        def do_GET(self) -> None:
            path = urlparse(self.path).path
            if path == "/healthz":
                self._send_json(200, {"ok": True, "service": "viveka-ai"})
                return
            if path == "/readyz":
                static_ok = _static_ready()
                self._send_json(
                    200 if static_ok else 503,
                    {
                        "ok": static_ok,
                        "service": "viveka-ai",
                        "mode": "OFFLINE_FIXTURE_MODE",
                        "static_assets_ready": static_ok,
                        "live_ready": False,
                        "external_actions_enabled": False,
                    },
                )
                return
            if path.startswith("/api/"):
                status, payload = dispatch_api("GET", path)
                self._send_json(status, payload)
                return
            if self._serve_static(path):
                return
            status, payload = _error_envelope("NOT_FOUND")
            self._send_json(status, payload)

        def do_POST(self) -> None:
            path = urlparse(self.path).path
            if not path.startswith("/api/"):
                status, payload = _error_envelope("NOT_FOUND")
                self._send_json(status, payload, close_connection=True)
                return
            if self.headers.get("Transfer-Encoding"):
                status, payload = _error_envelope(
                    "INVALID_INPUT",
                    override_message="Chunked request bodies are not supported.",
                )
                self._send_json(status, payload, close_connection=True)
                return
            ctype = (self.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
            if ctype != "application/json":
                status, payload = _error_envelope("UNSUPPORTED_CONTENT_TYPE")
                self._send_json(status, payload, close_connection=True)
                return
            try:
                lengths = self.headers.get_all("Content-Length") or []
                if len(lengths) != 1 or not re.fullmatch(r"[0-9]+", lengths[0]):
                    raise ValueError("Invalid length")
                content_len = int(lengths[0])
            except ValueError:
                status, payload = _error_envelope("INVALID_INPUT")
                self._send_json(status, payload, close_connection=True)
                return
            if content_len < 0 or content_len > MAX_JSON_BODY_BYTES:
                status, payload = _error_envelope("PAYLOAD_TOO_LARGE")
                self._send_json(status, payload, close_connection=True)
                return
            raw = self.rfile.read(content_len) if content_len > 0 else b"{}"
            try:
                body = parse_strict_json_bytes(raw)
            except AdapterRequestError as exc:
                status, payload = _error_envelope(exc.code)
                self._send_json(status, payload)
                return
            status, payload = dispatch_api("POST", path, body)
            self._send_json(status, payload)

    return AdapterHandler


def create_server(
    *,
    host: str = "127.0.0.1",
    port: int = 8787,
    allowed_origins: tuple[str, ...] | None = None,
    static_dir: Path | None = None,
) -> ThreadingHTTPServer:
    _strip_live_env()
    origins = allowed_origins if allowed_origins is not None else _allowed_origins_from_env()
    handler_cls = make_handler(allowed_origins=origins, static_dir=static_dir)
    return ThreadingHTTPServer((host, port), handler_cls)


def main() -> None:
    _strip_live_env()
    host = (os.environ.get("CONFORMAINDIC_ADAPTER_HOST") or "127.0.0.1").strip()
    port_raw = os.environ.get("PORT") or os.environ.get("CONFORMAINDIC_ADAPTER_PORT") or "8787"
    try:
        port = int(port_raw)
        if not (1 <= port <= 65535):
            raise ValueError("port out of range")
    except ValueError:
        print("Invalid adapter port configuration.", file=sys.stderr)
        sys.exit(2)
    static_dir: Path | None = None
    if os.environ.get("CONFORMAINDIC_SERVE_STATIC") == "1":
        env_static = (os.environ.get("CONFORMAINDIC_STATIC_DIR") or "").strip()
        static_dir = Path(env_static) if env_static else Path(__file__).resolve().parents[2] / "frontend" / "dist"
    server = create_server(host=host, port=port, static_dir=static_dir)
    print(f"ConformaIndic offline adapter listening on http://{host}:{port} (offline-only)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
