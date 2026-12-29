"""Authoritative registry for the ratified 7-product target (Research 6 / P3 / CP25).

Ratified 7-product target — all 7/7 have historical exploratory live API smoke
verification scoped strictly to the tested locale(s) below. The public
entrypoint runs strictly keyless fixture-only with ZERO live API calls and NO
scientific certification (`APPROVED_PLAN_SHA256 = None`).

1. Sarvam Prism (`OFFLINE_ADAPTER_VERIFIED` / `LIVE_SMOKE_VERIFIED`, 40 exploratory calls: 39 canonical 60-intent calls [32 Phase 1 train pilot + 7 Phase 3 exploratory] + 1 separate Day-1 18-scenario kn-IN smoke call; all 11 app locales: 4 primary + 7 exploratory Indic; NOT benchmark-certified or bulk-ready)
2. Sarvam 105B (`OFFLINE_ADAPTER_VERIFIED` / `LIVE_SMOKE_VERIFIED`, 3 exploratory calls, `en-IN` only: 1 passed v2 with `reasoning_effort="none"` + 2 earlier failed attempts preserved; `never_overrides_verdict=true`)
3. Saaras v4 (`OFFLINE_ADAPTER_VERIFIED` / `LIVE_SMOKE_VERIFIED`, 1 exploratory call, `kn-IN` only; owner non-native exploratory WAV; `requires_user_confirmation=True`)
4. Bulbul v4 Flash (`OFFLINE_ADAPTER_VERIFIED` / `LIVE_SMOKE_VERIFIED`, 1 exploratory call, `kn-IN` only; `bulbul:v4-flash`; non-publication rule `C-04` applies)
5. Mayura / Sarvam Translate (`OFFLINE_ADAPTER_VERIFIED` / `LIVE_SMOKE_VERIFIED`, 1 exploratory call, `hi-IN -> en-IN` only; `mayura:v1`; isolated robustness path)
6. Document AI / Sarvam Vision (`OFFLINE_ADAPTER_VERIFIED` / `LIVE_SMOKE_VERIFIED`, 1 exploratory job, 1-page synthetic PDF, `en-IN` only, 3 HTTP requests; `trusted=False`; 8-day retention)
7. Dictate (`OFFLINE_ADAPTER_VERIFIED` / `LIVE_SMOKE_VERIFIED`, 1 exploratory call, `or-IN` only; owner non-native exploratory WAV; `requires_user_confirmation=True`)

Token Factory (`clef` / `glm5.3-flash`) is EXCLUDED from the ratified 7-product
target. `integrations/token_factory.py` is preserved live-blocked for audit only.
Content Studio and Voice Agents have separate evidence outside the seven-product registry.
"""

from __future__ import annotations

from conformaindic.integrations.common import ProductStatus

EXCLUDED_AUDIT_ONLY_PRODUCTS: tuple[str, ...] = ("token-factory",)

_PUBLIC_MODE_DISCLAIMER = (
    "Historical live API smoke verification only (exploratory smoke, NOT scientific certification; "
    "APPROVED_PLAN_SHA256 = None). The public entrypoint runs strictly keyless fixture-only "
    "with ZERO live API calls."
)

# Sanitized historical reports. Keep these distinct from the seven smoke checks
# and from the public fixture-only workflows.
STUDIO_HISTORY = (
    "Reported private REST job: 15s en-IN → ta-IN, 10 requests plus one earlier blocked "
    "attempt (11/23), zero retries. Dashboard: 0.00 credit debit at displayed precision, "
    "15s free allowance used. Owner accepted audio. Original preservation check failed; "
    "publication = blocked."
)
VOICE_HISTORY = (
    "Reported dashboard simulations: v2 passed 2/3. Kannada closing switched to English. "
    "The targeted retest passed automatically but still closed in English. "
    "The public bridge is offline; no human consent or live Tests API execution."
)

PRODUCT_REGISTRY: tuple[ProductStatus, ...] = (
    ProductStatus(
        product_id="sarvam-prism",
        display_name="Sarvam Prism",
        role="Primary structured probabilistic decision engine (frozen P0)",
        endpoint="POST /v2/systemone",
        model_id="sarvam-prism",
        auth_error_statuses="403 (bad key), 402 (quota)",
        pricing_summary="₹4.00 / 1M input tokens, ₹0 output (excl. GST)",
        supported_languages="Multilingual text (calibrated only on verified benchmark splits)",
        adapter_status="OFFLINE_ADAPTER_VERIFIED",
        live_verification_status="LIVE_SMOKE_VERIFIED",
        live_calls_executed=40,
        eligibility_note=(
            "LIVE_SMOKE_VERIFIED (40 total exploratory calls, kept distinct: 39 canonical 60-intent "
            "calls [32 Phase 1 train pilot across kn-IN, ta-IN, hi-IN, en-US + 7 Phase 3 exploratory "
            "across te-IN, ml-IN, bn-IN, mr-IN, gu-IN, pa-IN, od-IN] + 1 separate Day-1 18-scenario "
            "kn-IN smoke call; all 11 app locales: 4 primary + 7 exploratory Indic). "
            f"{_PUBLIC_MODE_DISCLAIMER}"
        ),
        docs_url="https://docs.sarvam.ai/api-reference/decisions/systemone",
    ),
    ProductStatus(
        product_id="sarvam-105b",
        display_name="Sarvam 105B",
        role="Advisory explanations of uncertain decisions (never overrides verdict)",
        endpoint="POST /v2/chat/completions",
        model_id="sarvam-105b",
        auth_error_statuses="403 (bad key), 402 (quota)",
        pricing_summary="₹10.00 / 1M input, ₹0.25 cached, ₹25.00 / 1M output (introductory, excl. GST)",
        supported_languages="Multilingual Indian languages + English (128K context)",
        adapter_status="OFFLINE_ADAPTER_VERIFIED",
        live_verification_status="LIVE_SMOKE_VERIFIED",
        live_calls_executed=3,
        eligibility_note=(
            "LIVE_SMOKE_VERIFIED (en-IN only; 3 exploratory calls: 1 passed v2 with "
            "reasoning_effort=\"none\" + 2 earlier failed attempts preserved; never_overrides_verdict=true). "
            "Not tested live in the other 10 app locales. "
            f"{_PUBLIC_MODE_DISCLAIMER}"
        ),
        docs_url="https://docs.sarvam.ai/api-reference/chat/chat-completions-v2",
    ),
    ProductStatus(
        product_id="saaras",
        display_name="Saaras v4 (STT)",
        role="Speech-to-text input preserving transcript provenance & limitations",
        endpoint="POST /speech-to-text",
        model_id="saaras:v4",
        auth_error_statuses="403 (bad key), 402 (quota)",
        pricing_summary="₹0.49 / minute PAYG (billed per second, excl. GST)",
        supported_languages="22 Indian languages + en-IN + auto (Odia = od-IN, Bengali = bn-IN on REST)",
        adapter_status="OFFLINE_ADAPTER_VERIFIED",
        live_verification_status="LIVE_SMOKE_VERIFIED",
        live_calls_executed=1,
        eligibility_note=(
            "LIVE_SMOKE_VERIFIED (kn-IN only; 1 exploratory call with owner non-native exploratory WAV; "
            "requires_user_confirmation=True). Not tested live in the other 10 app locales. "
            f"{_PUBLIC_MODE_DISCLAIMER}"
        ),
        docs_url="https://docs.sarvam.ai/api-reference/speech-to-text/transcribe",
    ),
    ProductStatus(
        product_id="bulbul",
        display_name="Bulbul v4 Flash (TTS)",
        role="Spoken decision explanations from approved explanatory text only",
        endpoint="POST /text-to-speech",
        model_id="bulbul:v4-flash",
        auth_error_statuses="403 (bad key), 402 (quota)",
        pricing_summary="₹2.00 / 1,000 chars PAYG (bulbul:v3 = ₹3.00 / 1,000 chars, excl. GST)",
        supported_languages="11 languages: bn/en/gu/hi/kn/ml/mr/od/pa/ta/te-IN (Odia = od-IN, Bengali = bn-IN)",
        adapter_status="OFFLINE_ADAPTER_VERIFIED",
        live_verification_status="LIVE_SMOKE_VERIFIED",
        live_calls_executed=1,
        eligibility_note=(
            "LIVE_SMOKE_VERIFIED (kn-IN only; 1 exploratory call on bulbul:v4-flash; "
            "ApprovedSpeechScript enforced; non-publication rule C-04 applies). "
            "Not tested live in the other 10 app locales. "
            f"{_PUBLIC_MODE_DISCLAIMER}"
        ),
        docs_url="https://docs.sarvam.ai/api-reference/text-to-speech/convert",
    ),
    ProductStatus(
        product_id="translate",
        display_name="Mayura / Sarvam Translate",
        role="Optional translation-assisted robustness path (isolated from native path)",
        endpoint="POST /translate",
        model_id="mayura:v1 | sarvam-translate:v1",
        auth_error_statuses="403 (bad key), 402 (quota)",
        pricing_summary="₹2.00 / 1,000 chars PAYG (excl. GST)",
        supported_languages="mayura:v1 (11 langs + auto, 1000 chars); sarvam-translate:v1 (22+1 langs, formal only, 2000 chars; Odia = od-IN)",
        adapter_status="OFFLINE_ADAPTER_VERIFIED",
        live_verification_status="LIVE_SMOKE_VERIFIED",
        live_calls_executed=1,
        eligibility_note=(
            "LIVE_SMOKE_VERIFIED (hi-IN -> en-IN only; 1 exploratory call on mayura:v1; "
            "isolated robustness path with TRANSLATED_ROBUSTNESS_PATH + is_translated_input=True). "
            "Not tested live on other locale pairs. "
            f"{_PUBLIC_MODE_DISCLAIMER}"
        ),
        docs_url="https://docs.sarvam.ai/api-reference/text/translate-text",
    ),
    ProductStatus(
        product_id="doc-ai",
        display_name="Document AI (Sarvam Vision)",
        role="Async document text extraction wrapped as untrusted, injection-scanned input",
        endpoint="POST /doc-ai/v1/job/parse -> GET status -> GET results",
        model_id="sarvam-vision-v1",
        auth_error_statuses="401 (bad key), 402 (quota)",
        pricing_summary="₹0.50 / page PAYG for Parse (excl. GST)",
        supported_languages="22 Indian languages + en-IN (Odia = od-IN, Bengali = bn-IN)",
        adapter_status="OFFLINE_ADAPTER_VERIFIED",
        live_verification_status="LIVE_SMOKE_VERIFIED",
        live_calls_executed=1,
        eligibility_note=(
            "LIVE_SMOKE_VERIFIED (en-IN only; 1 exploratory job on a 1-page synthetic PDF, "
            "3 HTTP requests; trusted=False, requires_user_confirmation=True, 8-day retention, "
            "HTTP 401 auth). Not tested live in the other 10 app locales. "
            f"{_PUBLIC_MODE_DISCLAIMER}"
        ),
        docs_url="https://docs.sarvam.ai/api-reference/doc-ai/job/parse",
    ),
    ProductStatus(
        product_id="dictate",
        display_name="Dictate",
        role="Workflow E reviewer dictation and correction notes on REVIEW/ABSTAIN cases",
        endpoint="POST /v2/dictate (clip <= 30s / 10 MB; async /jobs & wss future)",
        model_id="dictate-v1-2026-11-05",
        auth_error_statuses="403 (bad key), 402 (quota) — verify before live use",
        pricing_summary="₹0.50 / minute PAYG (excl. GST)",
        supported_languages="22 Indian languages + en-IN (Odia = or-IN, Bengali = bn-IN on Dictate)",
        adapter_status="OFFLINE_ADAPTER_VERIFIED",
        live_verification_status="LIVE_SMOKE_VERIFIED",
        live_calls_executed=1,
        eligibility_note=(
            "LIVE_SMOKE_VERIFIED (or-IN only, Odia app locale od-IN; 1 exploratory call with owner "
            "non-native exploratory WAV; requires_user_confirmation=True, no override). "
            "Not tested live in the other 10 app locales. "
            f"{_PUBLIC_MODE_DISCLAIMER}"
        ),
        docs_url="https://docs.sarvam.ai/api-reference/dictate",
    ),
)


def get_product_status_map() -> dict[str, ProductStatus]:
    return {p.product_id: p for p in PRODUCT_REGISTRY}
