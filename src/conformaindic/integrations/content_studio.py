"""Optional expansion: Sarvam Content Studio Dubbing adapter (Phase A offline prepared).

Status: ``OFFLINE_PREPARED_NOT_LIVE_VERIFIED``.
This module is a standalone, optional accessibility workflow targeting English-to-Tamil
dubbing of ConformaIndic's existing English demonstration video. It is NOT counted among
the 7 individually smoke-verified products, does NOT modify scientific governance or the
frozen 48-call pilot cap, and blocks live calls unless an immutable owner-approved
execution manifest digest matches ``APPROVED_DUBBING_MANIFEST_SHA256`` (currently ``None``).
"""

from __future__ import annotations

import ipaddress
import json
import math
import os
import re
import subprocess
import time
import urllib.parse
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import httpx

from conformaindic.governance.integrity import sha256_canonical
from conformaindic.integrations.common import (
    DEFAULT_API_BASE_URL,
    LiveCallBlockedError,
    SarvamBudgetCapError,
    SarvamIntegrationError,
    SarvamSecurityError,
    SarvamValidationError,
    enforce_live_gate,
    raise_for_sarvam_status,
    resolve_api_key,
    scrub_secret,
    sha256_bytes,
    validate_sarvam_base_url,
)

# Hard fail-closed approval binding (CLI flags alone are NEVER sufficient).
APPROVED_DUBBING_MANIFEST_SHA256: str | None = None

DUBBING_STATUS_LABEL = "OFFLINE_PREPARED_NOT_LIVE_VERIFIED"
DUBBING_JOBS_PATH = "/dubbing/jobs"
DUBBING_DOCS_URL = "https://docs.sarvam.ai/creative/api/dubbing/overview"

# Hard bounded limits for the single proposed English-to-Tamil job.
MAX_DUBBING_JOBS = 1
MAX_HTTP_REQUESTS = 23
MAX_LIVE_POLLS = 16
MAX_EXPORT_POLLS = 2
MAX_DOWNLOADS = 2
MAX_RETRIES = 0
MAX_SOURCE_VIDEO_BYTES = 50 * 1024 * 1024
DEFAULT_POLL_INTERVAL_S = 15.0

# Billing disclosure constants — kept separate and explicitly non-preventive.
DUBBING_INR_PER_MINUTE_ESTIMATE = 40.0
PROPOSED_DETECTION_ONLY_CREDIT_THRESHOLD = "75.00"
FREE_ALLOWANCE_STATUS_NOTE = (
    "UNRESOLVED CONFLICT: Sarvam docs reference both a '30 minutes' promotional offer "
    "and a '60 minutes' Content Studio free allowance. Verify exact dashboard eligibility "
    "before authorizing any live run."
)

# Official preset voice names documented for single-speaker voice_cloning=False jobs.
# Owner selected 'ishita' subject to live API validation against official support.
DEFAULT_PRESET_VOICE_ID = "ishita"
OFFICIAL_PRESET_VOICES: frozenset[str] = frozenset(
    {
        "ishita",
        "priya",
        "ritu",
        "kavya",
        "shubh",
        "rahul",
        "rohan",
        "amit",
        "dev",
        "ratan",
        "manan",
        "sumit",
    }
)
ALLOWED_PACE_PRESETS: frozenset[str] = frozenset({"slow", "moderate", "normal", "fast"})
ALLOWED_EXPORT_OPTIONS: frozenset[str] = frozenset(
    {"video", "audio", "audio_vocals", "srt", "vtt"}
)
ALLOWED_SIGNED_MEDIA_EXACT_HOSTS: frozenset[str] = frozenset(
    {
        "api.sarvam.ai",
        "saas-prod-studio-app.s3.amazonaws.com",
    }
)
ALLOWED_SIGNED_BLOB_SUFFIXES: tuple[str, ...] = (".blob.core.windows.net",)
TERMINAL_LIVE_STATUSES: frozenset[str] = frozenset(
    {"completed", "partial_failure", "failed"}
)

_SAFE_JOB_ID_RE = re.compile(r"^[A-Za-z0-9._-]+$")
_TAMIL_UNICODE_RE = re.compile(r"[\u0B80-\u0BFF]")
_SRT_TIMESTAMP_RE = re.compile(r"\d{2}:\d{2}:\d{2},\d{3}\s*-->\s*\d{2}:\d{2}:\d{2},\d{3}")
_SILENCE_DURATION_RE = re.compile(r"silence_duration:\s*([0-9]+(?:\.[0-9]+)?)")
_MEAN_VOLUME_RE = re.compile(r"mean_volume:\s*(-?[0-9]+(?:\.[0-9]+)?)\s*dB")
_MAX_VOLUME_RE = re.compile(r"max_volume:\s*(-?[0-9]+(?:\.[0-9]+)?)\s*dB")

HUMAN_TAMIL_REVIEW_CHECKLIST: tuple[str, ...] = (
    "Verify natural, intelligible Tamil pronunciation and pacing (no clipped narration).",
    "Verify audio-visual synchronization across all 10 demonstration scenes.",
    "Verify technical terms and disclaimers match the English source (no fabricated accuracy or certification claims).",
    "Confirm offline/fixture-only and certification-off disclosures remain accurate.",
    "Keep outputs private and gitignored until commercial redistribution rights are confirmed.",
)

VERIFIED_WIRE_REQUEST_KEYS: frozenset[str] = frozenset(
    {
        "job_name",
        "original_filename",
        "src_lang",
        "target_langs",
        "num_speakers",
        "voice_cloning",
        "voice_id",
        "pace_preset",
        "editor_flow",
        "export_options",
    }
)


class ContentStudioPollExhaustedError(SarvamIntegrationError):
    """Raised when live-status polling hits its bounded ceiling before terminal status."""

    def __init__(
        self,
        message: str,
        *,
        job_id: str,
        last_status: str,
        polls_executed: int,
    ) -> None:
        super().__init__(message)
        self.job_id = job_id
        self.last_status = last_status
        self.polls_executed = polls_executed
        self.status = "poll_exhausted"


def _validate_safe_job_id(job_id: str) -> str:
    cleaned = str(job_id or "").strip()
    if not cleaned or not _SAFE_JOB_ID_RE.match(cleaned) or ".." in cleaned:
        raise SarvamValidationError(f"Unsafe or malformed dubbing job_id: {job_id!r}.")
    return cleaned


def _is_ip_literal(host: str) -> bool:
    try:
        ipaddress.ip_address(host.strip("[]"))
        return True
    except ValueError:
        return False


def redact_signed_url(url: str) -> str:
    """Strip query strings and fragments so SAS tokens never enter logs, errors, or receipts."""
    if not isinstance(url, str) or not url:
        return ""
    try:
        parsed = urllib.parse.urlsplit(url)
    except ValueError:
        return "[REDACTED_INVALID_URL]"
    base = urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, parsed.path, "", ""))
    if parsed.query or parsed.fragment:
        return f"{base}?[REDACTED_SIGNED_QUERY]"
    return base


def validate_signed_media_url(url: str, *, allow_mock_test_host: bool = False) -> str:
    """Validate a signed upload/download URL against strict HTTPS and host allowlists."""
    if not isinstance(url, str) or not url:
        raise SarvamSecurityError("Signed media URL must be a non-empty string.")
    if any(ch.isspace() or ord(ch) < 0x20 or ord(ch) == 0x7F for ch in url):
        raise SarvamSecurityError("Signed media URL must not contain whitespace or control chars.")
    if "\\" in url:
        raise SarvamSecurityError("Signed media URL must not contain backslashes.")
    if not url.lower().startswith("https://"):
        raise SarvamSecurityError("Signed media URL must use HTTPS ('https://').")
    try:
        parsed = urllib.parse.urlsplit(url)
        port = parsed.port
    except ValueError:
        raise SarvamSecurityError("Signed media URL is malformed.") from None

    if parsed.scheme.lower() != "https":
        raise SarvamSecurityError("Signed media URL must use HTTPS.")
    if parsed.username is not None or parsed.password is not None:
        raise SarvamSecurityError("Signed media URL must not contain user-info credentials.")
    if port not in (None, 443):
        raise SarvamSecurityError(f"Signed media URL port {port!r} is forbidden.")
    host = (parsed.hostname or "").lower()
    if not host or host.endswith(".") or host == "localhost" or _is_ip_literal(host):
        raise SarvamSecurityError("Signed media URL host is forbidden.")

    allowed = (
        host in ALLOWED_SIGNED_MEDIA_EXACT_HOSTS
        or any(host.endswith(suffix) and len(host) > len(suffix) for suffix in ALLOWED_SIGNED_BLOB_SUFFIXES)
        or (allow_mock_test_host and host == "mock.sarvam.test")
    )
    if not allowed:
        raise SarvamSecurityError(
            f"Signed media URL host {host!r} is not on the Content Studio allowlist."
        )
    return url


def estimate_provider_charge_inr(duration_s: float, *, num_languages: int = 1) -> tuple[int, float]:
    """Compute whole-second estimated provider charge (excl. GST). NOT a guaranteed spending cap."""
    if not math.isfinite(duration_s) or duration_s <= 0:
        raise SarvamValidationError("duration_s must be finite and positive.")
    if num_languages < 1:
        raise SarvamValidationError("num_languages must be >= 1.")
    billed_seconds = int(math.ceil(duration_s))
    est_inr = round((billed_seconds / 60.0) * DUBBING_INR_PER_MINUTE_ESTIMATE * num_languages, 2)
    return billed_seconds, est_inr


@dataclass(frozen=True)
class SourceVideoMetadata:
    """Validated source MP4 metadata and non-guaranteed INR estimate."""

    path: str
    filename: str
    size_bytes: int
    sha256: str
    duration_s: float
    billed_whole_seconds: int
    estimated_provider_charge_inr: float
    video_codec: str | None = None
    width: int | None = None
    height: int | None = None
    audio_codec: str | None = None
    audio_sample_rate: int | None = None
    audio_channels: int | None = None


def _probe_media_with_ffprobe(path: Path) -> dict[str, Any]:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration,size,format_name",
        "-show_entries",
        "stream=codec_type,codec_name,width,height,sample_rate,channels",
        "-of",
        "json",
        str(path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=20)
    if proc.returncode != 0:
        raise SarvamValidationError(
            f"ffprobe failed for {path.name!r}: {(proc.stderr or '').strip()[:240]}"
        )
    try:
        return json.loads(proc.stdout)
    except ValueError as exc:
        raise SarvamValidationError(f"ffprobe returned invalid JSON for {path.name!r}.") from exc


def validate_source_video(
    path: Path | str,
    *,
    expected_sha256: str | None = None,
    probe_media: bool = True,
    fallback_duration_s: float | None = None,
) -> SourceVideoMetadata:
    """Validate source MP4 file size, magic bytes, SHA-256, and optional ffprobe metadata."""
    vid_path = Path(path)
    if not vid_path.is_file():
        raise SarvamValidationError(f"Source video does not exist: {vid_path.name!r}.")
    if vid_path.suffix.lower() != ".mp4":
        raise SarvamValidationError(f"Source video must be an .mp4 file, got {vid_path.suffix!r}.")
    size_bytes = vid_path.stat().st_size
    if size_bytes <= 0:
        raise SarvamValidationError("Source video is empty (0 bytes).")
    if size_bytes > MAX_SOURCE_VIDEO_BYTES:
        raise SarvamBudgetCapError(
            f"Source video size ({size_bytes} bytes) exceeds cap ({MAX_SOURCE_VIDEO_BYTES} bytes)."
        )
    data = vid_path.read_bytes()
    if len(data) < 12 or data[4:8] != b"ftyp":
        raise SarvamValidationError("Source video lacks valid MP4 'ftyp' container signature.")
    digest = sha256_bytes(data)
    if expected_sha256 is not None and digest.lower() != expected_sha256.strip().lower():
        raise SarvamValidationError(
            f"Source video SHA-256 mismatch: expected {expected_sha256}, got {digest}."
        )

    video_codec: str | None = None
    width: int | None = None
    height: int | None = None
    audio_codec: str | None = None
    audio_sample_rate: int | None = None
    audio_channels: int | None = None

    if probe_media:
        info = _probe_media_with_ffprobe(vid_path)
        duration_s = float(info.get("format", {}).get("duration", 0.0))
        for strm in info.get("streams", []):
            ctype = strm.get("codec_type")
            if ctype == "video" and video_codec is None:
                video_codec = strm.get("codec_name")
                width = int(strm["width"]) if strm.get("width") is not None else None
                height = int(strm["height"]) if strm.get("height") is not None else None
            elif ctype == "audio" and audio_codec is None:
                audio_codec = strm.get("codec_name")
                audio_sample_rate = (
                    int(strm["sample_rate"]) if strm.get("sample_rate") is not None else None
                )
                audio_channels = (
                    int(strm["channels"]) if strm.get("channels") is not None else None
                )
        if video_codec is None or audio_codec is None:
            raise SarvamValidationError("Source video must contain both video and audio streams.")
    else:
        if fallback_duration_s is None:
            raise SarvamValidationError(
                "fallback_duration_s is required when probe_media=False."
            )
        duration_s = float(fallback_duration_s)

    billed_s, est_inr = estimate_provider_charge_inr(duration_s, num_languages=1)
    return SourceVideoMetadata(
        path=str(vid_path),
        filename=vid_path.name,
        size_bytes=size_bytes,
        sha256=digest,
        duration_s=duration_s,
        billed_whole_seconds=billed_s,
        estimated_provider_charge_inr=est_inr,
        video_codec=video_codec,
        width=width,
        height=height,
        audio_codec=audio_codec,
        audio_sample_rate=audio_sample_rate,
        audio_channels=audio_channels,
    )


@dataclass(frozen=True)
class DubbingJobRequest:
    """Strictly validated REST request for ``POST /dubbing/jobs`` (no unsupported fields)."""

    job_name: str
    original_filename: str
    src_lang: str = "en-IN"
    target_langs: tuple[str, ...] = ("ta-IN",)
    num_speakers: int = 1
    voice_cloning: bool = False
    voice_id: str = DEFAULT_PRESET_VOICE_ID
    pace_preset: str = "normal"
    editor_flow: bool = False
    export_options: tuple[str, ...] = ("video", "srt")

    def __post_init__(self) -> None:
        if not self.job_name.strip():
            raise SarvamValidationError("job_name must be non-empty.")
        if not self.original_filename.strip().lower().endswith(".mp4"):
            raise SarvamValidationError("original_filename must end with '.mp4'.")
        if self.src_lang != "en-IN":
            raise SarvamValidationError(
                f"Bounded CP29-A workflow permits src_lang='en-IN' only, got {self.src_lang!r}."
            )
        if len(self.target_langs) != 1 or self.target_langs[0] != "ta-IN":
            raise SarvamValidationError(
                f"Bounded CP29-A workflow permits exactly one target ('ta-IN'), got {self.target_langs!r}."
            )
        if self.voice_cloning is not False:
            raise SarvamValidationError(
                "voice_cloning=True is strictly forbidden by CP29-A policy (preset voices only)."
            )
        if self.num_speakers != 1:
            raise SarvamValidationError(
                "num_speakers must equal 1; multi-speaker jobs force voice cloning and ignore voice_id."
            )
        if self.editor_flow is not False:
            raise SarvamValidationError(
                "editor_flow=True is strictly forbidden (doubles provider rate and suppresses auto-export)."
            )
        norm_voice = self.voice_id.strip().lower()
        if norm_voice not in OFFICIAL_PRESET_VOICES:
            raise SarvamValidationError(
                f"Unsupported preset voice_id {self.voice_id!r}. Allowed: {sorted(OFFICIAL_PRESET_VOICES)}."
            )
        object.__setattr__(self, "voice_id", norm_voice)
        if self.pace_preset not in ALLOWED_PACE_PRESETS:
            raise SarvamValidationError(
                f"Invalid pace_preset {self.pace_preset!r}; allowed: {sorted(ALLOWED_PACE_PRESETS)}."
            )
        if not self.export_options or len(set(self.export_options)) != len(self.export_options):
            raise SarvamValidationError("export_options must be non-empty and deduplicated.")
        invalid_exports = [opt for opt in self.export_options if opt not in ALLOWED_EXPORT_OPTIONS]
        if invalid_exports:
            raise SarvamValidationError(
                f"Unsupported export_options {invalid_exports!r}; allowed: {sorted(ALLOWED_EXPORT_OPTIONS)}."
            )
        if len(self.export_options) > MAX_DOWNLOADS:
            raise SarvamBudgetCapError(
                f"export_options count ({len(self.export_options)}) exceeds MAX_DOWNLOADS={MAX_DOWNLOADS}."
            )

    def to_wire_payload(self) -> dict[str, Any]:
        """Serialize strictly verified REST fields for ``POST /dubbing/jobs``."""
        payload = {
            "job_name": self.job_name,
            "original_filename": self.original_filename,
            "src_lang": self.src_lang,
            "target_langs": list(self.target_langs),
            "num_speakers": self.num_speakers,
            "voice_cloning": False,
            "voice_id": self.voice_id,
            "pace_preset": self.pace_preset,
            "editor_flow": False,
            "export_options": list(self.export_options),
        }
        assert set(payload.keys()) == VERIFIED_WIRE_REQUEST_KEYS
        return payload


@dataclass(frozen=True)
class DubbingExecutionManifest:
    """Immutable owner-approved execution manifest binding any future live dispatch."""

    schema_version: str
    job_slot_id: str
    source_video_sha256: str
    source_video_bytes: int
    source_duration_s: float
    wire_payload: dict[str, Any]
    max_jobs: int
    max_http_requests: int
    max_live_polls: int
    max_export_polls: int
    max_downloads: int
    max_retries: int
    estimated_provider_charge_inr: float
    proposed_detection_only_credit_threshold: str
    fresh_balance_2dp: str | None
    free_allowance_conflict_resolved: bool
    owner_approval_statement: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "job_slot_id": self.job_slot_id,
            "source_video_sha256": self.source_video_sha256,
            "source_video_bytes": self.source_video_bytes,
            "source_duration_s": self.source_duration_s,
            "wire_payload": self.wire_payload,
            "max_jobs": self.max_jobs,
            "max_http_requests": self.max_http_requests,
            "max_live_polls": self.max_live_polls,
            "max_export_polls": self.max_export_polls,
            "max_downloads": self.max_downloads,
            "max_retries": self.max_retries,
            "estimated_provider_charge_inr": self.estimated_provider_charge_inr,
            "estimated_charge_disclaimer": (
                "Estimated provider charge only (excl. GST) — NOT a guaranteed spending ceiling."
            ),
            "proposed_detection_only_credit_threshold": self.proposed_detection_only_credit_threshold,
            "credit_threshold_disclaimer": (
                "Proposed detection-only threshold — NOT a preventive spending control."
            ),
            "fresh_balance_2dp": self.fresh_balance_2dp,
            "free_allowance_conflict_resolved": self.free_allowance_conflict_resolved,
            "owner_approval_statement": self.owner_approval_statement,
        }

    def canonical_sha256(self) -> str:
        return sha256_canonical(self.to_dict())


def build_proposed_execution_manifest(
    video: SourceVideoMetadata,
    request: DubbingJobRequest,
    *,
    job_slot_id: str = "cp29a-dubbing-en-ta-v1",
    fresh_balance_2dp: str | None = None,
    free_allowance_conflict_resolved: bool = False,
    owner_approval_statement: str = "",
) -> DubbingExecutionManifest:
    """Build an unapproved (or pending-approval) immutable manifest for pre-live review."""
    return DubbingExecutionManifest(
        schema_version="cp29a-dubbing-execution-manifest-v1",
        job_slot_id=job_slot_id,
        source_video_sha256=video.sha256,
        source_video_bytes=video.size_bytes,
        source_duration_s=video.duration_s,
        wire_payload=request.to_wire_payload(),
        max_jobs=MAX_DUBBING_JOBS,
        max_http_requests=MAX_HTTP_REQUESTS,
        max_live_polls=MAX_LIVE_POLLS,
        max_export_polls=MAX_EXPORT_POLLS,
        max_downloads=MAX_DOWNLOADS,
        max_retries=MAX_RETRIES,
        estimated_provider_charge_inr=video.estimated_provider_charge_inr,
        proposed_detection_only_credit_threshold=PROPOSED_DETECTION_ONLY_CREDIT_THRESHOLD,
        fresh_balance_2dp=fresh_balance_2dp,
        free_allowance_conflict_resolved=free_allowance_conflict_resolved,
        owner_approval_statement=owner_approval_statement,
    )


def verify_live_manifest_authorization(
    manifest: DubbingExecutionManifest,
    *,
    expected_sha256: str | None,
    approved_sha256: str | None = APPROVED_DUBBING_MANIFEST_SHA256,
) -> str:
    """Fail closed unless an immutable owner-approved manifest digest explicitly matches."""
    if os.environ.get("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY") == "1":
        raise LiveCallBlockedError(
            "Live dubbing blocked: CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1 is active."
        )
    if not approved_sha256:
        raise LiveCallBlockedError(
            "Live dubbing blocked: APPROVED_DUBBING_MANIFEST_SHA256 is None. "
            "CLI flags alone cannot authorize live execution."
        )
    computed = manifest.canonical_sha256()
    if not expected_sha256 or expected_sha256.strip().lower() != approved_sha256.strip().lower():
        raise LiveCallBlockedError(
            "Live dubbing blocked: provided manifest digest does not match APPROVED_DUBBING_MANIFEST_SHA256."
        )
    if computed != approved_sha256.strip().lower():
        raise LiveCallBlockedError(
            "Live dubbing blocked: manifest content digest does not match APPROVED_DUBBING_MANIFEST_SHA256."
        )
    if manifest.free_allowance_conflict_resolved is not True:
        raise LiveCallBlockedError(
            "Live dubbing blocked: 30-minute vs 60-minute free allowance documentation conflict "
            "must be verified and resolved before live authorization."
        )
    if not manifest.fresh_balance_2dp:
        raise LiveCallBlockedError(
            "Live dubbing blocked: fresh 2-decimal dashboard balance is required in the approved manifest."
        )
    if not manifest.owner_approval_statement.strip():
        raise LiveCallBlockedError(
            "Live dubbing blocked: explicit owner_approval_statement is missing from the manifest."
        )
    if manifest.max_jobs != 1 or manifest.max_http_requests > MAX_HTTP_REQUESTS or manifest.max_retries != 0:
        raise LiveCallBlockedError(
            "Live dubbing blocked: manifest exceeds hard CP29-A limits (max_jobs=1, max_http<=23, retries=0)."
        )
    return computed


@dataclass(frozen=True)
class DubbingResumeManifest:
    """Explicit remaining-budget authorization required to poll an interrupted/unfinished job."""

    remote_job_id: str
    job_slot_id: str
    remaining_http_budget: int
    owner_approval_statement: str

    def __post_init__(self) -> None:
        _validate_safe_job_id(self.remote_job_id)
        if not self.job_slot_id.strip():
            raise SarvamValidationError("job_slot_id must be non-empty.")
        if self.remaining_http_budget < 1 or self.remaining_http_budget > MAX_HTTP_REQUESTS:
            raise SarvamValidationError(
                f"remaining_http_budget must be in [1, {MAX_HTTP_REQUESTS}]."
            )
        if not self.owner_approval_statement.strip():
            raise SarvamValidationError(
                "Explicit owner_approval_statement is required to resume polling."
            )


@dataclass(frozen=True)
class DubbingJobCreated:
    job_id: str
    upload_url: str
    redacted_upload_url: str


@dataclass(frozen=True)
class DubbingLiveStatus:
    job_id: str
    status: str
    progress: float | None
    current_step: str | None
    error_message: str | None


@dataclass(frozen=True)
class DubbingExportItem:
    export_id: str | None
    export_type: str
    target_language: str
    status: str
    is_stale: bool
    download_url: str | None
    redacted_download_url: str | None


@dataclass(frozen=True)
class AudioSilenceAnalysis:
    mean_volume_db: float | None
    max_volume_db: float | None
    total_silence_seconds: float
    silence_ratio: float | None
    flagged_silent: bool


def parse_ffmpeg_audio_analysis(stderr_text: str, *, duration_s: float | None = None) -> AudioSilenceAnalysis:
    """Parse ffmpeg silencedetect + volumedetect stderr output into structured silence metrics."""
    mean_match = _MEAN_VOLUME_RE.search(stderr_text)
    max_match = _MAX_VOLUME_RE.search(stderr_text)
    mean_db = float(mean_match.group(1)) if mean_match else None
    max_db = float(max_match.group(1)) if max_match else None
    total_silence = sum(float(x) for x in _SILENCE_DURATION_RE.findall(stderr_text))
    silence_ratio = (
        round(min(1.0, total_silence / duration_s), 4)
        if duration_s is not None and duration_s > 0
        else None
    )
    flagged = bool(
        (mean_db is not None and mean_db < -50.0)
        or (silence_ratio is not None and silence_ratio > 0.85)
    )
    return AudioSilenceAnalysis(
        mean_volume_db=mean_db,
        max_volume_db=max_db,
        total_silence_seconds=round(total_silence, 3),
        silence_ratio=silence_ratio,
        flagged_silent=flagged,
    )


@dataclass(frozen=True)
class DubbingOutputValidation:
    valid_container: bool
    size_bytes: int
    sha256: str
    duration_s: float | None
    duration_delta_s: float | None
    audio_analysis: AudioSilenceAnalysis | None
    srt_valid: bool | None
    srt_contains_tamil: bool | None
    warnings: tuple[str, ...]
    requires_human_tamil_review: bool = True
    human_review_checklist: tuple[str, ...] = HUMAN_TAMIL_REVIEW_CHECKLIST


def validate_tamil_srt(srt_bytes: bytes) -> tuple[bool, bool, tuple[str, ...]]:
    """Validate UTF-8 SRT timestamps and Tamil script presence."""
    warnings: list[str] = []
    try:
        text = srt_bytes.decode("utf-8").strip()
    except UnicodeDecodeError:
        return False, False, ("SRT_INVALID_UTF8",)
    if not text:
        return False, False, ("SRT_EMPTY",)
    has_ts = bool(_SRT_TIMESTAMP_RE.search(text))
    has_ta = bool(_TAMIL_UNICODE_RE.search(text))
    if not has_ts:
        warnings.append("SRT_MISSING_TIMESTAMPS")
    if not has_ta:
        warnings.append("SRT_NO_TAMIL_UNICODE")
    return has_ts, has_ta, tuple(warnings)


def validate_dubbed_output_media(
    video_path: Path | str,
    *,
    source_duration_s: float,
    srt_bytes: bytes | None = None,
    run_media_probes: bool = True,
) -> DubbingOutputValidation:
    """Validate downloaded dubbed MP4 container, duration, audio silence, and optional Tamil SRT."""
    out_path = Path(video_path)
    data = out_path.read_bytes()
    digest = sha256_bytes(data)
    valid_container = len(data) >= 12 and data[4:8] == b"ftyp"
    warnings: list[str] = []
    if not valid_container:
        warnings.append("INVALID_MP4_CONTAINER")

    duration_s: float | None = None
    duration_delta_s: float | None = None
    audio_analysis: AudioSilenceAnalysis | None = None

    if run_media_probes and valid_container:
        info = _probe_media_with_ffprobe(out_path)
        duration_s = float(info.get("format", {}).get("duration", 0.0))
        duration_delta_s = round(duration_s - source_duration_s, 3)
        if abs(duration_delta_s) > 5.0:
            warnings.append("DURATION_DELTA_EXCEEDS_5S")
        has_audio = any(s.get("codec_type") == "audio" for s in info.get("streams", []))
        if not has_audio:
            warnings.append("MISSING_AUDIO_STREAM")
        else:
            proc = subprocess.run(
                [
                    "ffmpeg",
                    "-hide_banner",
                    "-nostats",
                    "-i",
                    str(out_path),
                    "-af",
                    "silencedetect=noise=-40dB:d=2.0,volumedetect",
                    "-f",
                    "null",
                    "-",
                ],
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
            audio_analysis = parse_ffmpeg_audio_analysis(proc.stderr, duration_s=duration_s)
            if audio_analysis.flagged_silent:
                warnings.append("AUDIO_SILENT_OR_NEAR_SILENT")

    srt_valid: bool | None = None
    srt_tamil: bool | None = None
    if srt_bytes is not None:
        srt_valid, srt_tamil, srt_warn = validate_tamil_srt(srt_bytes)
        warnings.extend(srt_warn)

    return DubbingOutputValidation(
        valid_container=valid_container,
        size_bytes=len(data),
        sha256=digest,
        duration_s=duration_s,
        duration_delta_s=duration_delta_s,
        audio_analysis=audio_analysis,
        srt_valid=srt_valid,
        srt_contains_tamil=srt_tamil,
        warnings=tuple(warnings),
        requires_human_tamil_review=True,
    )


@dataclass(frozen=True)
class DubbingJobResult:
    """Sanitized result of a completed single-job run (never contains signed URLs or secrets)."""

    job_id: str
    final_status: str
    http_requests_used: int
    live_polls_executed: int
    export_polls_executed: int
    downloads_completed: int
    exported_assets: tuple[dict[str, Any], ...]
    video_bytes: bytes | None
    srt_bytes: bytes | None
    estimated_provider_charge_inr: float
    source_kind: str


class ContentStudioDubbingAdapter:
    """Bounded async REST adapter for Sarvam Content Studio Dubbing (zero retries)."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str = DEFAULT_API_BASE_URL,
        http_client: httpx.Client | None = None,
        allow_live: bool = False,
        allow_mock_test_host: bool = False,
        max_http_requests: int = MAX_HTTP_REQUESTS,
        max_live_polls: int = MAX_LIVE_POLLS,
        max_export_polls: int = MAX_EXPORT_POLLS,
        poll_interval_s: float = DEFAULT_POLL_INTERVAL_S,
        sleep_fn: Callable[[float], None] = time.sleep,
        pre_send_hook: Callable[[str, str, str], None] | None = None,
    ) -> None:
        if max_http_requests < 1 or max_http_requests > MAX_HTTP_REQUESTS:
            raise SarvamBudgetCapError(
                f"max_http_requests must be in [1, {MAX_HTTP_REQUESTS}], got {max_http_requests}."
            )
        if max_live_polls < 1 or max_live_polls > MAX_LIVE_POLLS:
            raise SarvamBudgetCapError(
                f"max_live_polls must be in [1, {MAX_LIVE_POLLS}], got {max_live_polls}."
            )
        if max_export_polls < 1 or max_export_polls > MAX_EXPORT_POLLS:
            raise SarvamBudgetCapError(
                f"max_export_polls must be in [1, {MAX_EXPORT_POLLS}], got {max_export_polls}."
            )
        self._api_key = resolve_api_key(api_key)
        self._base_url = validate_sarvam_base_url(
            base_url, allow_mock_test_host=allow_mock_test_host
        )
        self._http_client = http_client
        self._allow_live = allow_live
        self._allow_mock_test_host = allow_mock_test_host
        self._max_http_requests = max_http_requests
        self._max_live_polls = max_live_polls
        self._max_export_polls = max_export_polls
        self._poll_interval_s = max(0.0, float(poll_interval_s))
        self._sleep_fn = sleep_fn
        self._pre_send_hook = pre_send_hook
        self.http_requests_used = 0

    def _source_kind(self) -> str:
        return enforce_live_gate(
            product_name="Content Studio Dubbing",
            allow_live=self._allow_live,
            http_client=self._http_client,
            api_key=self._api_key,
        )

    def _reserve_http(self, step_name: str, method: str, target_url: str) -> None:
        if self.http_requests_used >= self._max_http_requests:
            raise SarvamBudgetCapError(
                f"Content Studio HTTP request cap ({self._max_http_requests}) reached before {step_name}."
            )
        safe_target = redact_signed_url(target_url)
        if self._pre_send_hook is not None:
            self._pre_send_hook(step_name, method, safe_target)
        self.http_requests_used += 1

    def _send(
        self,
        *,
        step_name: str,
        method: str,
        url: str,
        headers: dict[str, str],
        json_body: dict[str, Any] | None = None,
        content: bytes | None = None,
        accepted_statuses: tuple[int, ...] = (200,),
        send_api_key: bool = True,
    ) -> httpx.Response:
        self._source_kind()
        self._reserve_http(step_name, method, url)
        req_headers = dict(headers)
        if send_api_key and self._api_key:
            req_headers["api-subscription-key"] = self._api_key
        else:
            req_headers.pop("api-subscription-key", None)

        own_client = self._http_client is None
        client = (
            httpx.Client(follow_redirects=False, timeout=60.0)
            if own_client
            else self._http_client
        )
        assert client is not None
        try:
            resp = client.request(
                method,
                url,
                headers=req_headers,
                json=json_body,
                content=content,
                follow_redirects=False,
            )
        finally:
            if own_client:
                client.close()

        raise_for_sarvam_status(
            resp,
            product_name=f"Content Studio Dubbing ({step_name})",
            api_key=self._api_key,
            accepted_statuses=accepted_statuses,
        )
        return resp

    def create_job(
        self,
        request: DubbingJobRequest,
        *,
        on_job_id_received: Callable[[str], None] | None = None,
    ) -> DubbingJobCreated:
        url = f"{self._base_url}{DUBBING_JOBS_PATH}"
        resp = self._send(
            step_name="create_job",
            method="POST",
            url=url,
            headers={"Content-Type": "application/json"},
            json_body=request.to_wire_payload(),
            accepted_statuses=(200, 201),
            send_api_key=True,
        )
        try:
            body = resp.json()
        except ValueError as exc:
            raise SarvamValidationError("Create job returned invalid JSON.") from exc
        data = body.get("data", body) if isinstance(body, dict) else {}
        job_id = _validate_safe_job_id(str(data.get("job_id") or ""))
        # Persist the validated remote job_id BEFORE URL validation so a rejected
        # upload_url still leaves an auditable, duplicate-blocking job record.
        if on_job_id_received is not None:
            on_job_id_received(job_id)
        raw_upload = str(data.get("upload_url") or "")
        safe_upload = validate_signed_media_url(
            raw_upload, allow_mock_test_host=self._allow_mock_test_host
        )
        return DubbingJobCreated(
            job_id=job_id,
            upload_url=safe_upload,
            redacted_upload_url=redact_signed_url(safe_upload),
        )

    def upload_media(self, upload_url: str, media_bytes: bytes) -> None:
        if not media_bytes or len(media_bytes) > MAX_SOURCE_VIDEO_BYTES:
            raise SarvamBudgetCapError("Media bytes empty or exceed MAX_SOURCE_VIDEO_BYTES.")
        safe_url = validate_signed_media_url(
            upload_url, allow_mock_test_host=self._allow_mock_test_host
        )
        host = (urllib.parse.urlsplit(safe_url).hostname or "").lower()
        upload_headers: dict[str, str] = {"Content-Type": "video/mp4"}
        if host != "saas-prod-studio-app.s3.amazonaws.com":
            upload_headers["x-ms-blob-type"] = "BlockBlob"
        # NEVER send api-subscription-key to external signed storage hosts.
        self._send(
            step_name="upload_media",
            method="PUT",
            url=safe_url,
            headers=upload_headers,
            content=media_bytes,
            accepted_statuses=(200, 201, 204),
            send_api_key=False,
        )

    def start_job(self, job_id: str) -> None:
        safe_id = _validate_safe_job_id(job_id)
        url = f"{self._base_url}{DUBBING_JOBS_PATH}/{safe_id}/start"
        self._send(
            step_name="start_job",
            method="POST",
            url=url,
            headers={},
            accepted_statuses=(200, 202),
            send_api_key=True,
        )

    def get_live_status(self, job_id: str) -> DubbingLiveStatus:
        safe_id = _validate_safe_job_id(job_id)
        url = f"{self._base_url}{DUBBING_JOBS_PATH}/{safe_id}/live-status"
        resp = self._send(
            step_name="live_status",
            method="GET",
            url=url,
            headers={},
            accepted_statuses=(200,),
            send_api_key=True,
        )
        body = resp.json()
        data = body.get("data", body) if isinstance(body, dict) else {}
        err = data.get("error_message")
        if "job_id" in data and data["job_id"] != safe_id:
            raise SarvamValidationError("Mismatched job status.")
        return DubbingLiveStatus(
            job_id=safe_id,
            status=str(data.get("status") or "unknown").lower(),
            progress=float(data["progress"]) if data.get("progress") is not None else None,
            current_step=str(data["current_step"]) if data.get("current_step") is not None else None,
            error_message=scrub_secret(str(err), self._api_key) if err else None,
        )

    def get_export_status(self, job_id: str) -> tuple[DubbingExportItem, ...]:
        safe_id = _validate_safe_job_id(job_id)
        url = f"{self._base_url}{DUBBING_JOBS_PATH}/{safe_id}/export-status?limit=5"
        resp = self._send(
            step_name="export_status",
            method="GET",
            url=url,
            headers={},
            accepted_statuses=(200,),
            send_api_key=True,
        )
        body = resp.json()
        data = body.get("data", body) if isinstance(body, dict) else {}
        exports = data.get("exports", [])
        if "job_id" in data and data["job_id"] != safe_id:
            raise SarvamValidationError("Mismatched export job.")
        items: list[DubbingExportItem] = []
        for entry in exports:
            raw_dl = entry.get("download_url")
            dl_url: str | None = None
            redacted: str | None = None
            if raw_dl:
                dl_url = validate_signed_media_url(
                    str(raw_dl), allow_mock_test_host=self._allow_mock_test_host
                )
                redacted = redact_signed_url(dl_url)
            items.append(
                DubbingExportItem(
                    export_id=str(entry["id"]) if entry.get("id") is not None else None,
                    export_type=str(entry.get("export_type") or ""),
                    target_language=str(entry.get("target_language") or ""),
                    status=str(entry.get("status") or "").lower(),
                    is_stale=bool(entry.get("is_stale", False)),
                    download_url=dl_url,
                    redacted_download_url=redacted,
                )
            )
        return tuple(items)

    def download_export(self, download_url: str, *, step_name: str = "download_export") -> bytes:
        safe_url = validate_signed_media_url(
            download_url, allow_mock_test_host=self._allow_mock_test_host
        )
        resp = self._send(
            step_name=step_name,
            method="GET",
            url=safe_url,
            headers={},
            accepted_statuses=(200,),
            send_api_key=False,
        )
        return resp.content

    def poll_and_retrieve_outputs(
        self,
        job_id: str,
        *,
        expected_exports: tuple[str, ...] = ("video", "srt"),
        estimated_provider_charge_inr: float = 0.0,
    ) -> DubbingJobResult:
        """Poll an already-started job without ever creating a duplicate job."""
        source_kind = self._source_kind()
        safe_id = _validate_safe_job_id(job_id)
        last_status = "unknown"
        live_polls = 0
        for idx in range(self._max_live_polls):
            ls = self.get_live_status(safe_id)
            live_polls += 1
            last_status = ls.status
            if ls.status in TERMINAL_LIVE_STATUSES:
                break
            if idx < self._max_live_polls - 1 and self._poll_interval_s > 0:
                self._sleep_fn(self._poll_interval_s)
        else:
            raise ContentStudioPollExhaustedError(
                f"Live status polling exhausted ({live_polls} polls) for job {safe_id!r}; "
                f"last_status={last_status!r}. Preserve job_id; do NOT create a duplicate job.",
                job_id=safe_id,
                last_status=last_status,
                polls_executed=live_polls,
            )

        if last_status != "completed":
            raise SarvamIntegrationError("Dubbing job did not complete successfully.")

        export_polls = 0
        exports: tuple[DubbingExportItem, ...] = ()
        for idx in range(self._max_export_polls):
            exports = self.get_export_status(safe_id)
            export_polls += 1
            if any(e.target_language != "ta-IN" or e.is_stale for e in exports):
                raise SarvamValidationError("Unexpected language or stale dubbing export.")
            if len({e.export_type for e in exports}) != len(exports):
                raise SarvamValidationError("Duplicate dubbing export.")
            ready_types = {
                e.export_type for e in exports if e.status == "completed" and e.download_url
            }
            if all(req_type in ready_types for req_type in expected_exports):
                break
            if idx < self._max_export_polls - 1 and self._poll_interval_s > 0:
                self._sleep_fn(self._poll_interval_s)

        if not all(req_type in ready_types for req_type in expected_exports):
            raise SarvamIntegrationError("Incomplete dubbing exports. Preserve the job for review.")
        video_bytes: bytes | None = None
        srt_bytes: bytes | None = None
        downloads = 0
        sanitized_assets: list[dict[str, Any]] = []
        for req_type in expected_exports:
            match = next(
                (
                    e
                    for e in exports
                    if e.export_type == req_type and e.status == "completed" and e.download_url
                ),
                None,
            )
            if match is None or match.download_url is None:
                continue
            if downloads >= MAX_DOWNLOADS:
                break
            blob = self.download_export(
                match.download_url, step_name=f"download_{req_type}"
            )
            downloads += 1
            if req_type == "video":
                video_bytes = blob
            elif req_type == "srt":
                srt_bytes = blob
            sanitized_assets.append(
                {
                    "export_id": match.export_id,
                    "export_type": match.export_type,
                    "target_language": match.target_language,
                    "status": match.status,
                    "is_stale": match.is_stale,
                    "size_bytes": len(blob),
                    "sha256": sha256_bytes(blob),
                    "redacted_download_url": match.redacted_download_url,
                }
            )

        return DubbingJobResult(
            job_id=safe_id,
            final_status=last_status,
            http_requests_used=self.http_requests_used,
            live_polls_executed=live_polls,
            export_polls_executed=export_polls,
            downloads_completed=downloads,
            exported_assets=tuple(sanitized_assets),
            video_bytes=video_bytes,
            srt_bytes=srt_bytes,
            estimated_provider_charge_inr=estimated_provider_charge_inr,
            source_kind=source_kind,
        )

    def run_dubbing_job(
        self,
        request: DubbingJobRequest,
        media_bytes: bytes,
        *,
        estimated_provider_charge_inr: float = 0.0,
        on_job_created: Callable[[str], None] | None = None,
    ) -> DubbingJobResult:
        """Execute one bounded async dubbing job (create -> upload -> start -> poll -> download)."""
        self._source_kind()
        created = self.create_job(request, on_job_id_received=on_job_created)
        self.upload_media(created.upload_url, media_bytes)
        self.start_job(created.job_id)
        return self.poll_and_retrieve_outputs(
            created.job_id,
            expected_exports=request.export_options,
            estimated_provider_charge_inr=estimated_provider_charge_inr,
        )


def build_offline_dubbing_preview() -> dict[str, Any]:
    """Return strictly offline-prepared metadata for the keyless public UI readiness view."""
    billed_s, est_inr = estimate_provider_charge_inr(98.8, num_languages=1)
    return {
        "status_label": DUBBING_STATUS_LABEL,
        "counted_in_verified_7": False,
        "live_calls_executed": 0,
        "direction": "en-IN → ta-IN (English demo to Tamil)",
        "preset_voice_id": DEFAULT_PRESET_VOICE_ID,
        "voice_cloning": False,
        "editor_flow": False,
        "export_options": ("video", "srt"),
        "proposed_max_jobs": MAX_DUBBING_JOBS,
        "proposed_max_http_requests": MAX_HTTP_REQUESTS,
        "max_retries": MAX_RETRIES,
        "source_duration_s": 98.8,
        "billed_whole_seconds": billed_s,
        "estimated_provider_charge_inr": est_inr,
        "proposed_detection_only_credit_threshold": PROPOSED_DETECTION_ONLY_CREDIT_THRESHOLD,
        "approved_manifest_sha256": APPROVED_DUBBING_MANIFEST_SHA256,
        "free_allowance_note": FREE_ALLOWANCE_STATUS_NOTE,
        "publication_notice": (
            "Any future Tamil dubbed output must remain private and gitignored until commercial "
            "redistribution rights and human Tamil quality review are completed."
        ),
        "docs_url": DUBBING_DOCS_URL,
    }
