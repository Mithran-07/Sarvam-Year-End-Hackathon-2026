"""CP35 Content Studio multilingual educational dubbing workflow.

Extends ConformaIndic with clear product distinction, cost-minimized educational
dubbing planning, terminology/uncertainty/safety preservation checks (catching the
CP33-L-C ``"ConformaIndic" -> "Normal index"`` ASR defect), and MP4 export-failure
diagnostics without modifying ``content_studio.py`` or issuing any live API call.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any, Literal

from conformaindic.governance.integrity import sha256_canonical
from conformaindic.integrations.content_studio import (
    APPROVED_DUBBING_MANIFEST_SHA256,
    DUBBING_INR_PER_MINUTE_ESTIMATE,
)

AssetKey = Literal["briefing_15s", "demo_99s"]
TargetLang = Literal["ta-IN", "kn-IN", "hi-IN"]

DEMO_VIDEO_DURATION_S = 98.8
DEMO_VIDEO_SHA256 = "80b0530b18a3cf62b61e9652c3f1fb7d3f98ace50ad3e7b445ba0bb130006d81"
PAYG_RATE_INR_PER_MIN = DUBBING_INR_PER_MINUTE_ESTIMATE  # Documented editor_flow=false PAYG rate (excl. GST)

PRODUCT_DISTINCTION_ROWS: tuple[dict[str, str], ...] = (
    {
        "product": "Content Studio (Dubbing API)",
        "endpoint": "POST /dubbing/jobs",
        "purpose": "End-to-end async video/audio/subtitle localization with timing & speaker structure",
        "distinct_from_others": "Produces synchronized dubbed MP4 + SRT/VTT from source video; NOT single-turn STT, TTS, or text translation",
    },
    {
        "product": "Saaras v4",
        "endpoint": "POST /speech-to-text",
        "purpose": "Single-turn audio transcription into text",
        "distinct_from_others": "Input transcription only; no video pipeline, translation, or dubbed output",
    },
    {
        "product": "Bulbul v4 Flash",
        "endpoint": "POST /text-to-speech",
        "purpose": "Single-turn spoken explanation synthesis from approved script",
        "distinct_from_others": "Audio synthesis only; no video timing alignment or subtitle generation",
    },
    {
        "product": "Mayura",
        "endpoint": "POST /translate",
        "purpose": "Plain text-to-text translation (isolated side-channel)",
        "distinct_from_others": "Text only; no media upload, speech alignment, or MP4/SRT export",
    },
)

KNOWN_BRAND_CORRUPTIONS: tuple[str, ...] = (
    "normal index",
    "conformal index",
    "conform a index",
    "conforma index",
)

PROHIBITED_GUARANTEE_TERMS: tuple[str, ...] = (
    "100% accurate",
    "guaranteed safe",
    "never makes mistakes",
    "auto-executed",
    "fully certified",
)

_UNCERTAINTY_MARKERS: dict[str, tuple[str, ...]] = {
    "en-IN": ("clarification", "unclear", "guessing", "review", "uncertain"),
    "ta-IN": ("தெளிவான விளக்கம்", "விளக்கம்", "குழப்ப", "review", "தெளிவு"),
    "kn-IN": ("ಸ್ಪಷ್ಟೀಕರಣ", "ಅಸ್ಪಷ್ಟ", "review", "ವಿಮರ್ಶೆ"),
    "hi-IN": ("स्पष्टीकरण", "अस्पष्ट", "समीक्षा", "review"),
}

_SAFETY_MARKERS: dict[str, tuple[str, ...]] = {
    "en-IN": ("no external action", "cannot override", "uncertified", "blocked"),
    "ta-IN": ("எந்த வெளிப்புற செயலும்", "வெளிப்புற செயல்", "எக்ஸ்டர்னல் ஆக்ஷனும்", "no external action"),
    "kn-IN": ("ಬಾಹ್ಯ ಕ್ರಿಯೆ", "ಯಾವುದೇ ಕ್ರಿಯೆ", "no external action"),
    "hi-IN": ("बाहरी कार्रवाई", "कोई बाहरी क्रिया", "no external action"),
}


@dataclass(frozen=True, slots=True)
class EducationalDubbingAsset:
    asset_key: AssetKey
    label: str
    filename: str
    duration_s: float
    source_sha256: str | None
    sample_source_transcript: str


EDUCATIONAL_ASSETS: dict[AssetKey, EducationalDubbingAsset] = {
    "briefing_15s": EducationalDubbingAsset(
        asset_key="briefing_15s",
        label="15s Safety Briefing Clip (Recommended Low-Cost Verification)",
        filename="ConformaIndic-Checkpoint-2-Narrated.mp4",
        duration_s=15.0,
        source_sha256="73af04e4252f50a65da936638595fa554c7b30f507c46297346bbe0a8fe5b4b2",
        sample_source_transcript=(
            "ConformaIndic helps AI understand ambiguous requests in Indian languages. "
            "When a request is unclear, it asks for clarification instead of guessing. "
            "No external action is performed."
        ),
    ),
    "demo_99s": EducationalDubbingAsset(
        asset_key="demo_99s",
        label="98.8s Full Seven-Product Demo Video (Existing Verified Input)",
        filename="ConformaIndic-7Product-Demo.mp4",
        duration_s=DEMO_VIDEO_DURATION_S,
        source_sha256=DEMO_VIDEO_SHA256,
        sample_source_transcript=(
            "ConformaIndic stops confident AI mistakes before they become real-world actions. "
            "When a request is unclear, it asks for clarification instead of guessing. "
            "No external action is performed and scientific certification remains off."
        ),
    ),
}

SAMPLE_DUBBED_FIXTURES: dict[str, dict[str, str]] = {
    "valid_ta": {
        "label": "Valid Tamil Educational Script (ConformaIndic + Safety Preserved)",
        "target_lang": "ta-IN",
        "text": (
            "ConformaIndic இந்திய மொழிகளில் தெளிவற்ற கோரிக்கைகளைப் புரிந்துகொள்ள உதவுகிறது. "
            "கோரிக்கை தெளிவாக இல்லாதபோது, யூகிக்காமல் தெளிவான விளக்கம் கேட்கிறது. "
            "எந்த வெளிப்புற செயலும் செய்யப்படவில்லை."
        ),
    },
    "cp33lc_defect": {
        "label": "Observed CP33-L-C Defect ('Normal index' ASR Error)",
        "target_lang": "ta-IN",
        "text": (
            "Normal index helps AI system understand ambiguous request in Indian languages. "
            "When a request is unclear, it asks for clarification instead of guessing. "
            "No external action is performed."
        ),
    },
}


@dataclass(frozen=True, slots=True)
class EducationalDubbingPlan:
    asset_key: AssetKey
    asset_label: str
    filename: str
    src_lang: str
    target_lang: TargetLang
    voice_id: str
    editor_flow: Literal[False]
    voice_cloning: Literal[False]
    num_speakers: Literal[1]
    export_options: tuple[str, ...]
    whole_seconds: int
    estimated_cost_inr_excl_gst: float
    estimated_cost_inr_incl_18pct_gst: float
    max_jobs: Literal[1]
    max_http_requests: Literal[23]
    max_retries: Literal[0]
    live_status: str
    approved_manifest_sha256: str | None
    plan_sha256: str


@dataclass(frozen=True, slots=True)
class ContentPreservationReport:
    passed: bool
    brand_preserved: bool
    brand_corruption_hits: tuple[str, ...]
    uncertainty_preserved: bool
    safety_limitation_preserved: bool
    prohibited_guarantee_hits: tuple[str, ...]
    issues: tuple[str, ...]
    requires_human_language_review: bool = True


@dataclass(frozen=True, slots=True)
class ExportDiagnosis:
    overall_status: Literal["COMPLETED", "PARTIAL_SUCCESS", "FAILED", "PENDING"]
    succeeded_outputs: tuple[str, ...]
    failed_outputs: tuple[str, ...]
    hypotheses: tuple[str, ...]
    recommended_next_step: str
    auto_retry_allowed: Literal[False] = False
    requires_human_language_review: Literal[True] = True


def build_educational_dubbing_plan(
    *,
    asset_key: AssetKey = "briefing_15s",
    target_lang: TargetLang = "ta-IN",
    voice_id: str = "ishita",
    export_options: tuple[str, ...] = ("video", "srt"),
) -> EducationalDubbingPlan:
    """Build a cost-bounded, fail-closed Content Studio REST API dubbing plan."""
    asset = EDUCATIONAL_ASSETS[asset_key]
    whole_s = int(math.ceil(asset.duration_s))
    est_excl = round((whole_s / 60.0) * PAYG_RATE_INR_PER_MIN, 2)
    est_incl = round(est_excl * 1.18, 2)
    norm_voice = (voice_id or "ishita").strip().lower()
    norm_exports = tuple(str(x).strip().lower() for x in export_options if str(x).strip())

    payload = {
        "asset_key": asset.asset_key,
        "filename": asset.filename,
        "source_sha256": asset.source_sha256,
        "src_lang": "en-IN",
        "target_lang": target_lang,
        "voice_id": norm_voice,
        "editor_flow": False,
        "voice_cloning": False,
        "num_speakers": 1,
        "export_options": list(norm_exports),
        "whole_seconds": whole_s,
        "max_jobs": 1,
        "max_http_requests": 23,
        "max_retries": 0,
    }
    return EducationalDubbingPlan(
        asset_key=asset.asset_key,
        asset_label=asset.label,
        filename=asset.filename,
        src_lang="en-IN",
        target_lang=target_lang,
        voice_id=norm_voice,
        editor_flow=False,
        voice_cloning=False,
        num_speakers=1,
        export_options=norm_exports,
        whole_seconds=whole_s,
        estimated_cost_inr_excl_gst=est_excl,
        estimated_cost_inr_incl_18pct_gst=est_incl,
        max_jobs=1,
        max_http_requests=23,
        max_retries=0,
        live_status=(
            "READY_FOR_MANIFEST_CHECK"
            if APPROVED_DUBBING_MANIFEST_SHA256 is not None
            else "BLOCKED_PENDING_OWNER_LIVE_APPROVAL"
        ),
        approved_manifest_sha256=APPROVED_DUBBING_MANIFEST_SHA256,
        plan_sha256=sha256_canonical(payload),
    )


def verify_dubbing_content_preservation(
    *,
    source_transcript: str,
    dubbed_text: str,
    target_lang: TargetLang = "ta-IN",
) -> ContentPreservationReport:
    """Verify product name, uncertainty statement, and safety disclosures survive dubbing."""
    src_l = (source_transcript or "").lower()
    dub = (dubbed_text or "").strip()
    dub_l = dub.lower()

    brand_needed = "conformaindic" in src_l
    brand_hits = tuple(term for term in KNOWN_BRAND_CORRUPTIONS if term in dub_l)
    brand_preserved = (not brand_needed) or (
        ("conformaindic" in dub_l or "கன்ஃபார்மாஇண்டிக்" in dub) and not brand_hits
    )

    unc_markers = _UNCERTAINTY_MARKERS.get(target_lang, ()) + _UNCERTAINTY_MARKERS["en-IN"]
    uncertainty_preserved = any(m.lower() in dub_l for m in unc_markers)

    safe_markers = _SAFETY_MARKERS.get(target_lang, ()) + _SAFETY_MARKERS["en-IN"]
    safety_preserved = any(m.lower() in dub_l for m in safe_markers)

    guarantee_hits = tuple(term for term in PROHIBITED_GUARANTEE_TERMS if term in dub_l)

    issues: list[str] = []
    if brand_hits:
        issues.append(f"Brand-name ASR corruption detected: {', '.join(brand_hits)}")
    elif not brand_preserved:
        issues.append("Required product name 'ConformaIndic' missing from dubbed output.")
    if not uncertainty_preserved:
        issues.append("Uncertainty / clarification statement missing from dubbed output.")
    if not safety_preserved:
        issues.append("Safety limitation statement ('no external action') missing from output.")
    if guarantee_hits:
        issues.append(f"Prohibited guarantee phrase detected: {', '.join(guarantee_hits)}")

    # Ignore empty-string false pass
    if not re.search(r"\S", dub):
        issues.append("Dubbed output is empty.")

    passed = (
        brand_preserved
        and not brand_hits
        and uncertainty_preserved
        and safety_preserved
        and not guarantee_hits
        and bool(re.search(r"\S", dub))
    )
    return ContentPreservationReport(
        passed=passed,
        brand_preserved=brand_preserved,
        brand_corruption_hits=brand_hits,
        uncertainty_preserved=uncertainty_preserved,
        safety_limitation_preserved=safety_preserved,
        prohibited_guarantee_hits=guarantee_hits,
        issues=tuple(issues),
        requires_human_language_review=True,
    )


def diagnose_dubbing_export_result(export_payload: dict[str, Any]) -> ExportDiagnosis:
    """Classify Content Studio export status without auto-retrying or claiming fixes."""
    exports = export_payload.get("exports") or []
    succeeded: list[str] = []
    failed: list[str] = []
    pending: list[str] = []

    for item in exports:
        if not isinstance(item, dict):
            continue
        kind = str(item.get("type") or item.get("format") or "unknown")
        status = str(item.get("status") or "unknown").lower()
        if status == "completed":
            succeeded.append(kind)
        elif status in ("failed", "error"):
            failed.append(kind)
        else:
            pending.append(kind)

    if failed and not succeeded:
        overall: Literal["COMPLETED", "PARTIAL_SUCCESS", "FAILED", "PENDING"] = "FAILED"
        hypotheses = (
            "Web-editor free-tier watermark/rendering pipeline failure (observed in CP33-L-C).",
            "REST API mode (editor_flow=false) uses an async export path that differs from the interactive editor — untested live.",
            "Source video codec/container mismatch (verify H.264 + AAC 48 kHz mono before any authorized live run).",
        )
        next_step = (
            "Do NOT auto-retry. Report defect to Sarvam or request owner approval for a single "
            "low-cost 15s REST API run (editor_flow=false, ~₹10 excl. GST) with SRT fallback."
        )
    elif failed and succeeded:
        overall = "PARTIAL_SUCCESS"
        hypotheses = (
            "Video mux/export failed while audio or SRT subtitle export succeeded.",
        )
        next_step = (
            "Preserve succeeded SRT/audio outputs privately; do not duplicate job creation."
        )
    elif pending and not succeeded:
        overall = "PENDING"
        hypotheses = ("Export job still processing on provider backend.",)
        next_step = "Resume polling only within an explicitly authorized remaining HTTP budget."
    else:
        overall = "COMPLETED"
        hypotheses = ()
        next_step = (
            "Run automated ffprobe/silencedetect validation and mandatory human language review."
        )

    return ExportDiagnosis(
        overall_status=overall,
        succeeded_outputs=tuple(succeeded),
        failed_outputs=tuple(failed),
        hypotheses=hypotheses,
        recommended_next_step=next_step,
    )
