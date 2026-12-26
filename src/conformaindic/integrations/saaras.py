"""Product 4: Saaras v4 Speech-to-Text REST adapter (`POST /speech-to-text`).

Preserves original transcript provenance and exposes REST ASR limitations.
Uses `od-IN` for Odia on REST (never `or-IN`).
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Literal

import httpx

from conformaindic.integrations.common import (
    DEFAULT_API_BASE_URL,
    SarvamBudgetCapError,
    SarvamIntegrationError,
    SarvamValidationError,
    enforce_live_gate,
    raise_for_sarvam_status,
    resolve_api_key,
    scrub_secret,
    sha256_bytes,
    validate_sarvam_base_url,
)

STT_PATH = "/speech-to-text"
DEFAULT_MODEL = "saaras:v4"
INR_PER_MINUTE_PAYG = 0.49
MAX_AUDIO_BYTES = 10 * 1024 * 1024  # 10 MB safety cap for REST <= 30s clips

STTMode = Literal["transcribe", "translate", "verbatim", "translit", "codemix"]
VALID_MODES: frozenset[str] = frozenset({"transcribe", "translate", "verbatim", "translit", "codemix"})
SAARAS_REST_LIMITATIONS: tuple[str, ...] = (
    "REST endpoint accepts audio clips up to 30 seconds only.",
    "Speaker diarization is unavailable on REST (requires Batch API).",
    "Upstream ASR transcription errors are NOT captured by text-only statistical calibration.",
)

ALLOWED_REST_LANGUAGES: frozenset[str] = frozenset(
    {
        "unknown",
        "bn-IN",
        "en-IN",
        "gu-IN",
        "hi-IN",
        "kn-IN",
        "ml-IN",
        "mr-IN",
        "od-IN",
        "pa-IN",
        "ta-IN",
        "te-IN",
        "as-IN",
        "ur-IN",
        "ne-IN",
        "kok-IN",
        "ks-IN",
        "sd-IN",
        "sa-IN",
        "sat-IN",
        "mni-IN",
        "brx-IN",
        "mai-IN",
        "doi-IN",
    }
)


@dataclass(frozen=True)
class TranscriptionRequest:
    audio_bytes: bytes
    filename: str
    content_type: str = "audio/wav"
    language_code: str = "unknown"
    mode: STTMode = "transcribe"
    model: str = DEFAULT_MODEL
    timestamp_granularity: Literal["word", "segment"] | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.audio_bytes, (bytes, bytearray)) or len(self.audio_bytes) == 0:
            raise SarvamValidationError("audio_bytes must be non-empty bytes.")
        if len(self.audio_bytes) > MAX_AUDIO_BYTES:
            raise SarvamBudgetCapError(
                f"Audio payload ({len(self.audio_bytes)} bytes) exceeds cap {MAX_AUDIO_BYTES}."
            )
        if self.model == "saaras:v3":
            raise SarvamValidationError("Legacy model 'saaras:v3' is prohibited; use 'saaras:v4'.")
        if self.mode not in VALID_MODES:
            raise SarvamValidationError(f"Invalid STT mode {self.mode!r}; expected {sorted(VALID_MODES)}.")
        if self.language_code == "or-IN":
            raise SarvamValidationError(
                "Use 'od-IN' (not 'or-IN') for Odia on Saaras REST /speech-to-text. "
                "Call sarvam_locale_for('od-IN', 'stt_rest') from conformaindic.data.languages."
            )
        if self.language_code not in ALLOWED_REST_LANGUAGES:
            raise SarvamValidationError(f"Unsupported Saaras REST language_code: {self.language_code!r}.")


@dataclass(frozen=True)
class TranscriptResult:
    transcript: str
    language_code: str | None
    language_probability: float | None
    model: str
    mode: str
    audio_sha256: str
    filename: str
    request_id: str | None
    latency_s: float
    limitations: tuple[str, ...] = SAARAS_REST_LIMITATIONS
    requires_user_confirmation: bool = True
    source_kind: str = "offline_fixture"

    def __post_init__(self) -> None:
        if self.requires_user_confirmation is not True:
            raise SarvamValidationError(
                "TranscriptResult must enforce requires_user_confirmation=True."
            )
        if self.source_kind not in ("offline_fixture", "live_api"):
            raise SarvamValidationError(f"Invalid evidence source_kind: {self.source_kind!r}.")

    def to_provenance(self) -> dict[str, Any]:
        return {
            "source_product": "saaras",
            "source_kind": self.source_kind,
            "model": self.model,
            "mode": self.mode,
            "audio_sha256": self.audio_sha256,
            "filename": self.filename,
            "detected_language_code": self.language_code,
            "language_probability": self.language_probability,
            "request_id": self.request_id,
            "requires_user_confirmation": True,
            "limitations": list(self.limitations),
        }


def parse_stt_response(
    body: Any,
    *,
    request: TranscriptionRequest,
    latency_s: float,
    source_kind: str = "offline_fixture",
) -> TranscriptResult:
    if source_kind not in ("offline_fixture", "live_api"):
        raise SarvamValidationError(f"Invalid evidence source_kind: {source_kind!r}.")
    if not isinstance(body, dict):
        raise SarvamValidationError("Saaras response must be a JSON object.")
    transcript = body.get("transcript")
    if not isinstance(transcript, str) or not transcript.strip():
        raise SarvamValidationError("Saaras response missing non-empty transcript string.")
    lang_code = body.get("language_code")
    if lang_code is not None and not isinstance(lang_code, str):
        raise SarvamValidationError(f"Invalid language_code in Saaras response: {lang_code!r}.")
    lang_prob = body.get("language_probability")
    if lang_prob is not None:
        if isinstance(lang_prob, bool) or not isinstance(lang_prob, (int, float)) or not (0.0 <= float(lang_prob) <= 1.0):
            raise SarvamValidationError(f"Invalid language_probability: {lang_prob!r}.")
        lang_prob = float(lang_prob)
    req_id = body.get("request_id") if isinstance(body.get("request_id"), str) else None
    return TranscriptResult(
        transcript=transcript.strip(),
        language_code=lang_code,
        language_probability=lang_prob,
        model=request.model,
        mode=request.mode,
        audio_sha256=sha256_bytes(bytes(request.audio_bytes)),
        filename=request.filename,
        request_id=req_id,
        latency_s=latency_s,
        source_kind=source_kind,
    )


class SaarasSTTAdapter:
    """Bounded adapter for Saaras v4 REST speech-to-text."""

    product_id = "saaras"
    endpoint = STT_PATH

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = DEFAULT_API_BASE_URL,
        max_calls: int = 2,
        timeout_s: float = 45.0,
        allow_live: bool = False,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._api_key = resolve_api_key(api_key)
        self.base_url = validate_sarvam_base_url(base_url)
        self.max_calls = max_calls
        self.timeout_s = timeout_s
        self.allow_live = allow_live
        self._http_client = http_client
        self.calls_attempted = 0
        self.calls_made = 0
        self.calls_succeeded = 0

    def __repr__(self) -> str:
        key_state = "set" if self._api_key else "unset"
        return (
            f"SaarasSTTAdapter(api_key=<{key_state}>, allow_live={self.allow_live}, "
            f"calls_attempted={self.calls_attempted}/{self.max_calls})"
        )

    def transcribe(self, req: TranscriptionRequest) -> TranscriptResult:
        source_kind = enforce_live_gate(
            product_name="Saaras STT",
            allow_live=self.allow_live,
            http_client=self._http_client,
            api_key=self._api_key,
        )
        if self.calls_attempted >= self.max_calls:
            raise SarvamBudgetCapError(
                f"Saaras call cap reached ({self.calls_attempted}/{self.max_calls})."
            )
        url = f"{self.base_url}{STT_PATH}"
        headers = {"api-subscription-key": self._api_key or ""}
        data: dict[str, str] = {
            "model": req.model,
            "mode": req.mode,
            "language_code": req.language_code,
        }
        if req.timestamp_granularity is not None:
            data["timestamp_granularity"] = req.timestamp_granularity
        files = {"file": (req.filename, bytes(req.audio_bytes), req.content_type)}

        # Count EVERY outbound request attempt BEFORE transmission (including failures/exceptions).
        self.calls_attempted += 1
        self.calls_made += 1
        t0 = time.monotonic()
        try:
            if self._http_client is not None:
                resp = self._http_client.request(
                    "POST",
                    url,
                    data=data,
                    files=files,
                    headers=headers,
                    timeout=self.timeout_s,
                    follow_redirects=False,
                )
            else:
                with httpx.Client(timeout=self.timeout_s, trust_env=False, follow_redirects=False) as client:
                    resp = client.request(
                        "POST", url, data=data, files=files, headers=headers, follow_redirects=False
                    )
        except httpx.HTTPError as exc:
            raise SarvamIntegrationError(
                scrub_secret(f"Saaras transport error: {exc}", self._api_key)
            ) from None
        latency_s = time.monotonic() - t0
        raise_for_sarvam_status(resp, product_name="Saaras STT", api_key=self._api_key)
        try:
            body = resp.json()
        except ValueError as exc:
            raise SarvamValidationError(
                scrub_secret(f"Saaras invalid JSON: {exc}", self._api_key)
            ) from None
        result = parse_stt_response(
            body, request=req, latency_s=latency_s, source_kind=source_kind
        )
        self.calls_succeeded += 1
        return result
