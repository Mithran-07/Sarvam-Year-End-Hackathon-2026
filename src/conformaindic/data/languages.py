"""Canonical 11-language application registry (10 Indian languages + English) with tier guards.

Primary benchmark evaluation is strictly restricted to:
  kn-IN, ta-IN, hi-IN, en-US.

The 7 additional Indian languages (te-IN, ml-IN, bn-IN, mr-IN, gu-IN, pa-IN, od-IN)
are exploratory application languages — NOT statistically certified benchmark groups
and NEVER receive empirical certification claims.

Per-product BCP-47 mappings across all 7 ratified Sarvam products:
  - prism, sarvam_105b, saaras, bulbul, translate, doc_ai, dictate
Key verified locale splits:
  - Bengali: bn-IN on all Sarvam products vs bn-BD in Amazon MASSIVE 1.1.
  - Odia: od-IN on Saaras/Bulbul/Translate/DocAI vs or-IN on Dictate/Realtime/Dubbing/DocTranslate.
  - English: en-US in MASSIVE 1.1 vs en-IN on Sarvam speech/translate/doc-ai/dictate.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

AppLanguageTier = Literal["primary_benchmark", "exploratory_application", "unsupported"]
LiveVerificationStatus = Literal["LIVE_SMOKE_VERIFIED", "UNVERIFIED_LIVE"]
ProductKey = Literal[
    "prism",
    "sarvam_105b",
    "saaras",
    "bulbul",
    "translate",
    "doc_ai",
    "dictate",
]
SarvamService = Literal[
    "prism",
    "sarvam-prism",
    "sarvam_105b",
    "sarvam-105b",
    "saaras",
    "stt_rest",
    "stt_realtime",
    "bulbul",
    "tts",
    "translate",
    "doc_ai",
    "doc-ai",
    "dictate",
    "dubbing",
    "doc_translate",
]

RATIFIED_PRODUCT_KEYS: tuple[ProductKey, ...] = (
    "prism",
    "sarvam_105b",
    "saaras",
    "bulbul",
    "translate",
    "doc_ai",
    "dictate",
)

# Canonical alias map from product/service name to the 7 ratified product keys.
_SERVICE_TO_PRODUCT: dict[str, ProductKey] = {
    "prism": "prism",
    "sarvam-prism": "prism",
    "sarvam_105b": "sarvam_105b",
    "sarvam-105b": "sarvam_105b",
    "saaras": "saaras",
    "stt_rest": "saaras",
    "bulbul": "bulbul",
    "tts": "bulbul",
    "translate": "translate",
    "doc_ai": "doc_ai",
    "doc-ai": "doc_ai",
    "dictate": "dictate",
}


@dataclass(frozen=True)
class ProductLanguageMapping:
    """Explicit BCP-47 API code mappings across all 7 ratified Sarvam products."""

    prism: str
    sarvam_105b: str
    saaras: str
    bulbul: str
    translate: str
    doc_ai: str
    dictate: str

    def for_product(self, product: ProductKey) -> str:
        return getattr(self, product)

    def to_dict(self) -> dict[str, str]:
        return {
            "prism": self.prism,
            "sarvam_105b": self.sarvam_105b,
            "saaras": self.saaras,
            "bulbul": self.bulbul,
            "translate": self.translate,
            "doc_ai": self.doc_ai,
            "dictate": self.dictate,
        }


@dataclass(frozen=True)
class ProductCapabilityFlags:
    """Per-product capability availability flags (offline adapter vs docs support)."""

    prism: bool = True
    sarvam_105b: bool = True
    saaras: bool = True
    bulbul: bool = True
    translate: bool = True
    doc_ai: bool = True
    dictate: bool = True

    def for_product(self, product: ProductKey) -> bool:
        return bool(getattr(self, product))

    def to_dict(self) -> dict[str, bool]:
        return {
            "prism": self.prism,
            "sarvam_105b": self.sarvam_105b,
            "saaras": self.saaras,
            "bulbul": self.bulbul,
            "translate": self.translate,
            "doc_ai": self.doc_ai,
            "dictate": self.dictate,
        }


@dataclass(frozen=True)
class ProductLiveStatus:
    """Per-product live verification status scoped strictly to historical live smoke-tested locales.

    Historical live API smoke verification only (NOT scientific certification;
    current public deployed app runs strictly keyless fixture-only with zero live calls).
    - prism: LIVE_SMOKE_VERIFIED on all 11 app locales (4 primary + 7 exploratory Indic)
    - sarvam_105b, doc_ai: LIVE_SMOKE_VERIFIED on en-US (Sarvam REST en-IN) only
    - saaras, bulbul: LIVE_SMOKE_VERIFIED on kn-IN only
    - translate: LIVE_SMOKE_VERIFIED on hi-IN (hi-IN -> en-IN) only
    - dictate: LIVE_SMOKE_VERIFIED on od-IN (Dictate or-IN) only
    All other product-locale cells remain UNVERIFIED_LIVE.
    """

    prism: LiveVerificationStatus = "UNVERIFIED_LIVE"
    sarvam_105b: LiveVerificationStatus = "UNVERIFIED_LIVE"
    saaras: LiveVerificationStatus = "UNVERIFIED_LIVE"
    bulbul: LiveVerificationStatus = "UNVERIFIED_LIVE"
    translate: LiveVerificationStatus = "UNVERIFIED_LIVE"
    doc_ai: LiveVerificationStatus = "UNVERIFIED_LIVE"
    dictate: LiveVerificationStatus = "UNVERIFIED_LIVE"

    def for_product(self, product: ProductKey) -> LiveVerificationStatus:
        return getattr(self, product)

    def to_dict(self) -> dict[str, str]:
        return {
            "prism": self.prism,
            "sarvam_105b": self.sarvam_105b,
            "saaras": self.saaras,
            "bulbul": self.bulbul,
            "translate": self.translate,
            "doc_ai": self.doc_ai,
            "dictate": self.dictate,
        }


def _standard_product_mappings(code: str) -> ProductLanguageMapping:
    return ProductLanguageMapping(
        prism=code,
        sarvam_105b=code,
        saaras=code,
        bulbul=code,
        translate=code,
        doc_ai=code,
        dictate=code,
    )


@dataclass(frozen=True)
class LanguageSpec:
    code: str
    name: str
    native_name: str
    script_family: str
    internal_locale_id: str
    tier: AppLanguageTier
    in_massive_1_1: bool
    massive_locale: str | None
    sarvam_rest_code: str
    sarvam_realtime_code: str
    product_mappings: ProductLanguageMapping
    product_capabilities: ProductCapabilityFlags = ProductCapabilityFlags()
    product_live_status: ProductLiveStatus = ProductLiveStatus()
    offline_fixture_available: bool = True
    live_verification_status: LiveVerificationStatus = "UNVERIFIED_LIVE"
    limitation_message: str = ""
    notes: str = ""

    @property
    def can_receive_empirical_certification(self) -> bool:
        """Strictly False for exploratory/unsupported languages."""
        return self.tier == "primary_benchmark"

    @property
    def product_api_codes(self) -> dict[str, str]:
        return self.product_mappings.to_dict()

    @property
    def capability_flags(self) -> dict[str, bool]:
        return self.product_capabilities.to_dict()

    def api_code_for(self, product: ProductKey) -> str:
        return self.product_mappings.for_product(product)

    def to_dict(self) -> dict[str, object]:
        return {
            "code": self.code,
            "name": self.name,
            "native_name": self.native_name,
            "script_family": self.script_family,
            "internal_locale_id": self.internal_locale_id,
            "tier": self.tier,
            "in_massive_1_1": self.in_massive_1_1,
            "massive_locale": self.massive_locale,
            "sarvam_rest_code": self.sarvam_rest_code,
            "sarvam_realtime_code": self.sarvam_realtime_code,
            "product_mappings": self.product_mappings.to_dict(),
            "product_capabilities": self.product_capabilities.to_dict(),
            "product_live_status": self.product_live_status.to_dict(),
            "offline_fixture_available": self.offline_fixture_available,
            "live_verification_status": self.live_verification_status,
            "can_receive_empirical_certification": self.can_receive_empirical_certification,
            "limitation_message": self.limitation_message,
            "notes": self.notes,
        }


APP_LANGUAGES: tuple[LanguageSpec, ...] = (
    # Primary benchmark languages (4) — strictly match frozen P0 scientific spec
    LanguageSpec(
        code="kn-IN",
        name="Kannada",
        native_name="ಕನ್ನಡ",
        script_family="Dravidian (Kannada)",
        internal_locale_id="ci-kn-IN",
        tier="primary_benchmark",
        in_massive_1_1=True,
        massive_locale="kn-IN",
        sarvam_rest_code="kn-IN",
        sarvam_realtime_code="kn-IN",
        product_mappings=_standard_product_mappings("kn-IN"),
        product_live_status=ProductLiveStatus(
            prism="LIVE_SMOKE_VERIFIED",
            saaras="LIVE_SMOKE_VERIFIED",
            bulbul="LIVE_SMOKE_VERIFIED",
        ),
        offline_fixture_available=True,
        live_verification_status="LIVE_SMOKE_VERIFIED",
        limitation_message=(
            "Historical exploratory smoke only (public app is keyless fixture-only; NOT benchmark-certified, "
            "APPROVED_PLAN_SHA256 = None): Prism (8 canonical 60-intent MASSIVE 1.1 train pilot calls "
            "[6 unique + 2 repeats] + 1 separate Day-1 18-scenario smoke call), Saaras v4 (1 owner non-native "
            "exploratory WAV; requires confirmation), Bulbul v4 Flash (1 bulbul:v4-flash call; C-04 applies). "
            "All other 4 products remain UNVERIFIED_LIVE for kn-IN."
        ),
        notes=(
            "Primary benchmark language; historical exploratory smoke only for Prism, Saaras v4, and "
            "Bulbul v4 Flash (all other 4 products UNVERIFIED_LIVE); NOT benchmark-certified."
        ),
    ),
    LanguageSpec(
        code="ta-IN",
        name="Tamil",
        native_name="தமிழ்",
        script_family="Dravidian (Tamil)",
        internal_locale_id="ci-ta-IN",
        tier="primary_benchmark",
        in_massive_1_1=True,
        massive_locale="ta-IN",
        sarvam_rest_code="ta-IN",
        sarvam_realtime_code="ta-IN",
        product_mappings=_standard_product_mappings("ta-IN"),
        product_live_status=ProductLiveStatus(prism="LIVE_SMOKE_VERIFIED"),
        offline_fixture_available=True,
        live_verification_status="LIVE_SMOKE_VERIFIED",
        limitation_message=(
            "Historical exploratory smoke only (public app is keyless fixture-only; NOT benchmark-certified, "
            "APPROVED_PLAN_SHA256 = None): Prism (8 canonical 60-intent MASSIVE 1.1 train pilot calls "
            "[6 unique + 2 repeats]; 0 Day-1 18-scenario calls). All other 6 products remain UNVERIFIED_LIVE for ta-IN."
        ),
        notes=(
            "Primary benchmark language; historical exploratory smoke only for Prism (8 canonical 60-intent "
            "train pilot calls; 0 Day-1 18-scenario calls); all other 6 products UNVERIFIED_LIVE; NOT benchmark-certified."
        ),
    ),
    LanguageSpec(
        code="hi-IN",
        name="Hindi",
        native_name="हिन्दी",
        script_family="Indo-Aryan (Devanagari)",
        internal_locale_id="ci-hi-IN",
        tier="primary_benchmark",
        in_massive_1_1=True,
        massive_locale="hi-IN",
        sarvam_rest_code="hi-IN",
        sarvam_realtime_code="hi-IN",
        product_mappings=_standard_product_mappings("hi-IN"),
        product_live_status=ProductLiveStatus(
            prism="LIVE_SMOKE_VERIFIED",
            translate="LIVE_SMOKE_VERIFIED",
        ),
        offline_fixture_available=True,
        live_verification_status="LIVE_SMOKE_VERIFIED",
        limitation_message=(
            "Historical exploratory smoke only (public app is keyless fixture-only; NOT benchmark-certified, "
            "APPROVED_PLAN_SHA256 = None): Prism (8 canonical 60-intent MASSIVE 1.1 train pilot calls "
            "[6 unique + 2 repeats]; 0 Day-1 18-scenario calls) and Mayura Translate (1 hi-IN -> en-IN "
            "call on mayura:v1; isolated robustness path). All other 5 products remain UNVERIFIED_LIVE for hi-IN."
        ),
        notes=(
            "Primary benchmark language; historical exploratory smoke only for Prism and Mayura Translate "
            "(hi-IN -> en-IN; all other 5 products UNVERIFIED_LIVE); NOT benchmark-certified."
        ),
    ),
    LanguageSpec(
        code="en-US",
        name="English",
        native_name="English",
        script_family="Latin",
        internal_locale_id="ci-en-US",
        tier="primary_benchmark",
        in_massive_1_1=True,
        massive_locale="en-US",
        sarvam_rest_code="en-IN",
        sarvam_realtime_code="en-IN",
        product_mappings=ProductLanguageMapping(
            prism="en-IN",
            sarvam_105b="en-IN",
            saaras="en-IN",
            bulbul="en-IN",
            translate="en-IN",
            doc_ai="en-IN",
            dictate="en-IN",
        ),
        product_live_status=ProductLiveStatus(
            prism="LIVE_SMOKE_VERIFIED",
            sarvam_105b="LIVE_SMOKE_VERIFIED",
            doc_ai="LIVE_SMOKE_VERIFIED",
        ),
        offline_fixture_available=True,
        live_verification_status="LIVE_SMOKE_VERIFIED",
        limitation_message=(
            "Locale mismatch disclosed: MASSIVE 1.1 uses en-US while Sarvam speech, translate, "
            "doc-ai, and dictate APIs use en-IN. Historical exploratory smoke only (public app is keyless "
            "fixture-only; NOT benchmark-certified, APPROVED_PLAN_SHA256 = None): Prism (8 canonical "
            "60-intent MASSIVE 1.1 train pilot calls [6 unique + 2 repeats]; 0 Day-1 18-scenario calls), "
            "Sarvam 105B (en-IN; 3 calls: 1 passed v2 reasoning_effort=none + 2 earlier failed attempts "
            "preserved; never_overrides_verdict=true), and Document AI (en-IN; 1 synthetic PDF job, 3 HTTP "
            "requests, trusted=False, 8-day retention). All other 4 products remain UNVERIFIED_LIVE for en-IN."
        ),
        notes=(
            "Primary benchmark reference locale (en-US in MASSIVE 1.1; mapped to en-IN "
            "on Sarvam APIs). Historical exploratory smoke only for Prism, Sarvam 105B, and Document AI "
            "(all other 4 products UNVERIFIED_LIVE); NOT benchmark-certified."
        ),
    ),
    # Exploratory application languages (7) — NEVER receive empirical certification claims
    LanguageSpec(
        code="te-IN",
        name="Telugu",
        native_name="తెలుగు",
        script_family="Dravidian (Telugu)",
        internal_locale_id="ci-te-IN",
        tier="exploratory_application",
        in_massive_1_1=True,
        massive_locale="te-IN",
        sarvam_rest_code="te-IN",
        sarvam_realtime_code="te-IN",
        product_mappings=_standard_product_mappings("te-IN"),
        product_live_status=ProductLiveStatus(prism="LIVE_SMOKE_VERIFIED"),
        offline_fixture_available=True,
        live_verification_status="LIVE_SMOKE_VERIFIED",
        limitation_message=(
            "Exploratory application language outside frozen 4-language P0 benchmark. "
            "Historical exploratory smoke only for Prism (1 Phase 3 60-intent call; public app is keyless "
            "fixture-only); all other 6 products remain UNVERIFIED_LIVE. Present in MASSIVE 1.1, NOT "
            "calibrated or empirically certified (APPROVED_PLAN_SHA256 = None); always escalates to REVIEW."
        ),
        notes="Exploratory only; defaults to REVIEW. Present in MASSIVE 1.1. Prism historical smoke only; other 6 products UNVERIFIED_LIVE.",
    ),
    LanguageSpec(
        code="ml-IN",
        name="Malayalam",
        native_name="മലയാളം",
        script_family="Dravidian (Malayalam)",
        internal_locale_id="ci-ml-IN",
        tier="exploratory_application",
        in_massive_1_1=True,
        massive_locale="ml-IN",
        sarvam_rest_code="ml-IN",
        sarvam_realtime_code="ml-IN",
        product_mappings=_standard_product_mappings("ml-IN"),
        product_live_status=ProductLiveStatus(prism="LIVE_SMOKE_VERIFIED"),
        offline_fixture_available=True,
        live_verification_status="LIVE_SMOKE_VERIFIED",
        limitation_message=(
            "Exploratory application language outside frozen 4-language P0 benchmark. "
            "Historical exploratory smoke only for Prism (1 Phase 3 60-intent call; public app is keyless "
            "fixture-only); all other 6 products remain UNVERIFIED_LIVE. Present in MASSIVE 1.1, NOT "
            "calibrated or empirically certified (APPROVED_PLAN_SHA256 = None); always escalates to REVIEW."
        ),
        notes="Exploratory only; defaults to REVIEW. Present in MASSIVE 1.1. Prism historical smoke only; other 6 products UNVERIFIED_LIVE.",
    ),
    LanguageSpec(
        code="bn-IN",
        name="Bengali",
        native_name="বাংলা",
        script_family="Indo-Aryan (Bengali)",
        internal_locale_id="ci-bn-IN",
        tier="exploratory_application",
        in_massive_1_1=True,
        massive_locale="bn-BD",
        sarvam_rest_code="bn-IN",
        sarvam_realtime_code="bn-IN",
        product_mappings=_standard_product_mappings("bn-IN"),
        product_live_status=ProductLiveStatus(prism="LIVE_SMOKE_VERIFIED"),
        offline_fixture_available=True,
        live_verification_status="LIVE_SMOKE_VERIFIED",
        limitation_message=(
            "Exploratory application language; NEVER certified (APPROVED_PLAN_SHA256 = None). Regional locale split: "
            "Sarvam APIs use bn-IN while Amazon MASSIVE 1.1 provides bn-BD (Bangladesh locale). "
            "Historical exploratory smoke only for Prism (1 Phase 3 60-intent call; public app is keyless "
            "fixture-only); all other 6 products remain UNVERIFIED_LIVE."
        ),
        notes="Exploratory only; defaults to REVIEW. MASSIVE 1.1 provides bn-BD (Bangladesh locale), not bn-IN. Prism historical smoke only; other 6 products UNVERIFIED_LIVE.",
    ),
    LanguageSpec(
        code="mr-IN",
        name="Marathi",
        native_name="मराठी",
        script_family="Indo-Aryan (Devanagari)",
        internal_locale_id="ci-mr-IN",
        tier="exploratory_application",
        in_massive_1_1=False,
        massive_locale=None,
        sarvam_rest_code="mr-IN",
        sarvam_realtime_code="mr-IN",
        product_mappings=_standard_product_mappings("mr-IN"),
        product_live_status=ProductLiveStatus(prism="LIVE_SMOKE_VERIFIED"),
        offline_fixture_available=True,
        live_verification_status="LIVE_SMOKE_VERIFIED",
        limitation_message=(
            "Exploratory application language; ABSENT from Amazon MASSIVE 1.1. "
            "Historical exploratory smoke only for Prism (1 Phase 3 60-intent call; public app is keyless "
            "fixture-only); all other 6 products remain UNVERIFIED_LIVE. Zero benchmark data or empirical "
            "certification (APPROVED_PLAN_SHA256 = None); always escalates to REVIEW."
        ),
        notes="Exploratory only; defaults to REVIEW. ABSENT from MASSIVE 1.1. Prism historical smoke only; other 6 products UNVERIFIED_LIVE.",
    ),
    LanguageSpec(
        code="gu-IN",
        name="Gujarati",
        native_name="ગુજરાતી",
        script_family="Indo-Aryan (Gujarati)",
        internal_locale_id="ci-gu-IN",
        tier="exploratory_application",
        in_massive_1_1=False,
        massive_locale=None,
        sarvam_rest_code="gu-IN",
        sarvam_realtime_code="gu-IN",
        product_mappings=_standard_product_mappings("gu-IN"),
        product_live_status=ProductLiveStatus(prism="LIVE_SMOKE_VERIFIED"),
        offline_fixture_available=True,
        live_verification_status="LIVE_SMOKE_VERIFIED",
        limitation_message=(
            "Exploratory application language; ABSENT from Amazon MASSIVE 1.1. "
            "Historical exploratory smoke only for Prism (1 Phase 3 60-intent call; public app is keyless "
            "fixture-only); all other 6 products remain UNVERIFIED_LIVE. Zero benchmark data or empirical "
            "certification (APPROVED_PLAN_SHA256 = None); always escalates to REVIEW."
        ),
        notes="Exploratory only; defaults to REVIEW. ABSENT from MASSIVE 1.1. Prism historical smoke only; other 6 products UNVERIFIED_LIVE.",
    ),
    LanguageSpec(
        code="pa-IN",
        name="Punjabi",
        native_name="ਪੰਜਾਬੀ",
        script_family="Indo-Aryan (Gurmukhi)",
        internal_locale_id="ci-pa-IN",
        tier="exploratory_application",
        in_massive_1_1=False,
        massive_locale=None,
        sarvam_rest_code="pa-IN",
        sarvam_realtime_code="pa-IN",
        product_mappings=_standard_product_mappings("pa-IN"),
        product_live_status=ProductLiveStatus(prism="LIVE_SMOKE_VERIFIED"),
        offline_fixture_available=True,
        live_verification_status="LIVE_SMOKE_VERIFIED",
        limitation_message=(
            "Exploratory application language; ABSENT from Amazon MASSIVE 1.1. "
            "Historical exploratory smoke only for Prism (1 Phase 3 60-intent call; public app is keyless "
            "fixture-only); all other 6 products remain UNVERIFIED_LIVE. Zero benchmark data or empirical "
            "certification (APPROVED_PLAN_SHA256 = None); always escalates to REVIEW."
        ),
        notes="Exploratory only; defaults to REVIEW. ABSENT from MASSIVE 1.1. Prism historical smoke only; other 6 products UNVERIFIED_LIVE.",
    ),
    LanguageSpec(
        code="od-IN",
        name="Odia",
        native_name="ଓଡ଼ିଆ",
        script_family="Indo-Aryan (Odia)",
        internal_locale_id="ci-od-IN",
        tier="exploratory_application",
        in_massive_1_1=False,
        massive_locale=None,
        sarvam_rest_code="od-IN",
        sarvam_realtime_code="or-IN",
        product_mappings=ProductLanguageMapping(
            prism="od-IN",
            sarvam_105b="od-IN",
            saaras="od-IN",
            bulbul="od-IN",
            translate="od-IN",
            doc_ai="od-IN",
            dictate="or-IN",
        ),
        product_live_status=ProductLiveStatus(
            prism="LIVE_SMOKE_VERIFIED",
            dictate="LIVE_SMOKE_VERIFIED",
        ),
        offline_fixture_available=True,
        live_verification_status="LIVE_SMOKE_VERIFIED",
        limitation_message=(
            "Exploratory application language; ABSENT from Amazon MASSIVE 1.1. "
            "Critical Sarvam BCP-47 split: use od-IN on Saaras/Bulbul/Translate/DocAI "
            "vs or-IN on Dictate/Realtime/Dubbing/DocTranslate. Historical exploratory smoke only "
            "(public app is keyless fixture-only; NOT certified, APPROVED_PLAN_SHA256 = None): "
            "Prism (1 Phase 3 60-intent call) and Dictate (or-IN; 1 call with owner non-native "
            "exploratory WAV; requires_user_confirmation=True). All other 5 products remain "
            "UNVERIFIED_LIVE for od-IN. Always escalates to REVIEW."
        ),
        notes=(
            "Exploratory only; defaults to REVIEW. ABSENT from MASSIVE 1.1. "
            "Note Sarvam code split: od-IN (REST/TTS/Translate/DocAI) vs or-IN "
            "(Realtime/Dictate/Dubbing/DocTranslate). Prism and Dictate (or-IN) historical smoke only; "
            "other 5 products UNVERIFIED_LIVE."
        ),
    ),
)

LANGUAGE_BY_CODE: dict[str, LanguageSpec] = {spec.code: spec for spec in APP_LANGUAGES}
PRIMARY_LANGUAGE_CODES: tuple[str, ...] = tuple(
    s.code for s in APP_LANGUAGES if s.tier == "primary_benchmark"
)
EXPLORATORY_LANGUAGE_CODES: tuple[str, ...] = tuple(
    s.code for s in APP_LANGUAGES if s.tier == "exploratory_application"
)

_OR_IN_SERVICES: frozenset[str] = frozenset(
    {"stt_realtime", "dictate", "dubbing", "doc_translate"}
)


def resolve_language(code: str) -> LanguageSpec:
    """Resolve a language code; unknown/unverified codes default to `unsupported` (REVIEW)."""
    cleaned = code.strip() if isinstance(code, str) else ""
    if cleaned in LANGUAGE_BY_CODE:
        return LANGUAGE_BY_CODE[cleaned]
    # Map common aliases transparently without claiming verification.
    if cleaned == "en-IN":
        return LANGUAGE_BY_CODE["en-US"]
    if cleaned == "bn-BD":
        return LANGUAGE_BY_CODE["bn-IN"]
    if cleaned == "or-IN":
        return LANGUAGE_BY_CODE["od-IN"]
    return LanguageSpec(
        code=cleaned or "unknown",
        name="Unsupported / Unverified",
        native_name="Unsupported",
        script_family="Unknown",
        internal_locale_id=f"ci-unsupported-{cleaned or 'unknown'}",
        tier="unsupported",
        in_massive_1_1=False,
        massive_locale=None,
        sarvam_rest_code="unknown",
        sarvam_realtime_code="unknown",
        product_mappings=_standard_product_mappings("unknown"),
        product_capabilities=ProductCapabilityFlags(
            prism=False,
            sarvam_105b=False,
            saaras=False,
            bulbul=False,
            translate=False,
            doc_ai=False,
            dictate=False,
        ),
        product_live_status=ProductLiveStatus(),
        offline_fixture_available=False,
        live_verification_status="UNVERIFIED_LIVE",
        limitation_message=(
            "Unverified / unsupported language code. Zero benchmark data, zero live verification; "
            "strictly defaults to REVIEW."
        ),
        notes="Unverified language — strictly defaults to REVIEW.",
    )


def sarvam_locale_for(code: str, service: SarvamService) -> str:
    """Map an application locale to the exact BCP-47 code required by each Sarvam service."""
    spec = resolve_language(code)
    if spec.tier == "unsupported":
        raise ValueError(f"Unsupported language code {code!r} cannot be mapped for {service}.")
    if service in _SERVICE_TO_PRODUCT:
        return spec.product_mappings.for_product(_SERVICE_TO_PRODUCT[service])
    if service in _OR_IN_SERVICES:
        return spec.sarvam_realtime_code
    return spec.sarvam_rest_code


def language_capability_matrix_rows() -> list[dict[str, object]]:
    """Return structured 11-language x 7-product rows for UI tables and documentation."""
    rows: list[dict[str, object]] = []
    for spec in APP_LANGUAGES:
        rows.append(
            {
                "code": spec.code,
                "name": spec.name,
                "native_name": spec.native_name,
                "script_family": spec.script_family,
                "tier": spec.tier,
                "in_massive_1_1": spec.in_massive_1_1,
                "massive_locale": spec.massive_locale or "ABSENT",
                "prism": spec.product_mappings.prism,
                "sarvam_105b": spec.product_mappings.sarvam_105b,
                "saaras": spec.product_mappings.saaras,
                "bulbul": spec.product_mappings.bulbul,
                "translate": spec.product_mappings.translate,
                "doc_ai": spec.product_mappings.doc_ai,
                "dictate": spec.product_mappings.dictate,
                "offline_fixture_available": spec.offline_fixture_available,
                "live_verification_status": spec.live_verification_status,
                "prism_live_status": spec.product_live_status.prism,
                "live_verified_products": ", ".join(
                    pk for pk in RATIFIED_PRODUCT_KEYS
                    if spec.product_live_status.for_product(pk) == "LIVE_SMOKE_VERIFIED"
                ) or "none",
                "limitation_message": spec.limitation_message,
            }
        )
    return rows
