"""Active Sarvam product integration adapters (P3 / ratified 7-product target).

Ratified 7-product target (all offline-adapter-verified; live verification only
for Sarvam Prism n=1 Day 1 call, all other 6 products LIVE_PENDING_APPROVAL):
Prism, Sarvam 105B, Saaras v4, Bulbul v4 Flash, Mayura / Sarvam Translate,
Document AI (Sarvam Vision), and Dictate.

Token Factory (`integrations/token_factory.py`) is EXCLUDED from the ratified
7-product target and preserved live-blocked for audit only (import directly from
`conformaindic.integrations.token_factory` if needed for audit).
"""

from conformaindic.integrations.bulbul import (
    ApprovedSpeechScript,
    BulbulTTSAdapter,
    SpeechSynthesisResult,
)
from conformaindic.integrations.common import (
    ALLOWED_SARVAM_HOSTS,
    LiveCallBlockedError,
    ProductStatus,
    SarvamAPIError,
    SarvamAuthError,
    SarvamBudgetCapError,
    SarvamIntegrationError,
    SarvamQuotaError,
    SarvamSecurityError,
    SarvamValidationError,
    enforce_live_gate,
    is_mock_http_client,
    validate_sarvam_base_url,
)
from conformaindic.integrations.dictate import (
    DictateAdapter,
    DictateRequest,
    DictateResponse,
    ReviewerDictationNote,
    build_reviewer_dictation_note,
)
from conformaindic.integrations.doc_ai import (
    MAX_ALLOWED_POLLS,
    SMOKE_MAX_HTTP_PER_JOB,
    SMOKE_MAX_JOBS,
    SMOKE_MAX_POLLS,
    SMOKE_POLL_INTERVAL_S,
    DocumentAIAdapter,
    DocumentAIPollExhaustedError,
    DocumentParseRequest,
    UntrustedDocumentExtract,
    sanitize_untrusted_text,
)
from conformaindic.integrations.prism import PrismDecisionAdapter
from conformaindic.integrations.registry import (
    EXCLUDED_AUDIT_ONLY_PRODUCTS,
    PRODUCT_REGISTRY,
    get_product_status_map,
)
from conformaindic.integrations.saaras import (
    SaarasSTTAdapter,
    TranscriptionRequest,
    TranscriptResult,
)
from conformaindic.integrations.sarvam_105b import (
    AdvisoryExplanation,
    ExplanationRequest,
    Sarvam105BAdapter,
    validate_advisory_text,
)
from conformaindic.integrations.translate import (
    TranslateAdapter,
    TranslationRequest,
    TranslationResult,
)

__all__ = [
    "ALLOWED_SARVAM_HOSTS",
    "SarvamIntegrationError",
    "SarvamSecurityError",
    "LiveCallBlockedError",
    "SarvamAuthError",
    "SarvamQuotaError",
    "SarvamBudgetCapError",
    "SarvamValidationError",
    "SarvamAPIError",
    "enforce_live_gate",
    "is_mock_http_client",
    "validate_sarvam_base_url",
    "ProductStatus",
    "EXCLUDED_AUDIT_ONLY_PRODUCTS",
    "PRODUCT_REGISTRY",
    "get_product_status_map",
    "PrismDecisionAdapter",
    "ExplanationRequest",
    "AdvisoryExplanation",
    "Sarvam105BAdapter",
    "validate_advisory_text",
    "TranscriptionRequest",
    "TranscriptResult",
    "SaarasSTTAdapter",
    "ApprovedSpeechScript",
    "SpeechSynthesisResult",
    "BulbulTTSAdapter",
    "TranslationRequest",
    "TranslationResult",
    "TranslateAdapter",
    "DocumentParseRequest",
    "UntrustedDocumentExtract",
    "DocumentAIPollExhaustedError",
    "DocumentAIAdapter",
    "SMOKE_MAX_JOBS",
    "SMOKE_MAX_POLLS",
    "SMOKE_POLL_INTERVAL_S",
    "SMOKE_MAX_HTTP_PER_JOB",
    "MAX_ALLOWED_POLLS",
    "sanitize_untrusted_text",
    "DictateRequest",
    "DictateResponse",
    "ReviewerDictationNote",
    "DictateAdapter",
    "build_reviewer_dictation_note",
]
