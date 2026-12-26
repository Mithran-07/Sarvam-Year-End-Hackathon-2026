"""Authoritative registry for the ratified 7-product target (Research 6 / P3).

Ratified 7-product target:
1. Sarvam Prism (`OFFLINE_ADAPTER_VERIFIED` / `LIVE_SMOKE_VERIFIED`, 33 exploratory calls: 1 separate Day-1 kn-IN 18-scenario smoke call + 32 canonical 60-intent MASSIVE 1.1 train pilot calls across kn-IN, ta-IN, hi-IN, en-US; NOT benchmark-certified or bulk-ready)
2. Sarvam 105B (`OFFLINE_ADAPTER_VERIFIED` / `LIVE_PENDING_APPROVAL`, 0 live calls)
3. Saaras v4 (`OFFLINE_ADAPTER_VERIFIED` / `LIVE_PENDING_APPROVAL`, 0 live calls)
4. Bulbul v4 Flash (`OFFLINE_ADAPTER_VERIFIED` / `LIVE_PENDING_APPROVAL`, 0 live calls)
5. Mayura / Sarvam Translate (`OFFLINE_ADAPTER_VERIFIED` / `LIVE_PENDING_APPROVAL`, 0 live calls)
6. Document AI / Sarvam Vision (`OFFLINE_ADAPTER_VERIFIED` / `LIVE_PENDING_APPROVAL`, 0 live calls)
7. Dictate (`OFFLINE_ADAPTER_VERIFIED` / `LIVE_PENDING_APPROVAL`, 0 live calls)

Token Factory (`clef` / `glm5.3-flash`) is EXCLUDED from the ratified 7-product
target. `integrations/token_factory.py` is preserved live-blocked for audit only.
"""

from __future__ import annotations

from conformaindic.integrations.common import ProductStatus

EXCLUDED_AUDIT_ONLY_PRODUCTS: tuple[str, ...] = ("token-factory",)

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
        live_calls_executed=33,
        eligibility_note=(
            "LIVE_SMOKE_VERIFIED (33 total exploratory calls, kept distinct: 1 separate Day-1 kn-IN "
            "18-scenario smoke call + 32 canonical 60-intent MASSIVE 1.1 train pilot calls across "
            "kn-IN, ta-IN, hi-IN, en-US; HTTP 200 verified). NOT benchmark-certified or bulk-ready."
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
        live_verification_status="LIVE_PENDING_APPROVAL",
        live_calls_executed=0,
        eligibility_note="OFFLINE_ADAPTER_VERIFIED (MockTransport tests passing; zero live calls, approval pending).",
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
        live_verification_status="LIVE_PENDING_APPROVAL",
        live_calls_executed=0,
        eligibility_note="OFFLINE_ADAPTER_VERIFIED (MockTransport tests passing; requires_user_confirmation=True; zero live calls).",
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
        live_verification_status="LIVE_PENDING_APPROVAL",
        live_calls_executed=0,
        eligibility_note="OFFLINE_ADAPTER_VERIFIED (ApprovedSpeechScript enforced; zero live calls, approval pending).",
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
        live_verification_status="LIVE_PENDING_APPROVAL",
        live_calls_executed=0,
        eligibility_note="OFFLINE_ADAPTER_VERIFIED (TRANSLATED_ROBUSTNESS_PATH + is_translated_input=True enforced; zero live calls).",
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
        live_verification_status="LIVE_PENDING_APPROVAL",
        live_calls_executed=0,
        eligibility_note="OFFLINE_ADAPTER_VERIFIED (UntrustedDocumentExtract + requires_user_confirmation=True; HTTP 401 auth; zero live calls).",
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
        live_verification_status="LIVE_PENDING_APPROVAL",
        live_calls_executed=0,
        eligibility_note="OFFLINE_ADAPTER_VERIFIED (verified docs.sarvam.ai 2026-12-26; requires_user_confirmation=True, no override; zero live calls).",
        docs_url="https://docs.sarvam.ai/api-reference/dictate",
    ),
)


def get_product_status_map() -> dict[str, ProductStatus]:
    return {p.product_id: p for p in PRODUCT_REGISTRY}
