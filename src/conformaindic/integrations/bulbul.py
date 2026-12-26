"""Product 5: Bulbul Text-to-Speech adapter (`POST /text-to-speech`).

Generates spoken decision explanations strictly from approved explanatory text
(`ApprovedSpeechScript`) derived from a `DecisionResult` or validated
`AdvisoryExplanation` — never from arbitrary unapproved strings.
"""

from __future__ import annotations

import base64
import binascii
import re
import time
from dataclasses import dataclass
from typing import Any

import httpx

from conformaindic.governance.contracts import DecisionResult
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
from conformaindic.integrations.sarvam_105b import AdvisoryExplanation

TTS_PATH = "/text-to-speech"
DEFAULT_MODEL = "bulbul:v4-flash"
DEFAULT_SPEAKER_V4 = "shubh_enhi_ads"
DEFAULT_SPEAKER_V3 = "shubh"
INR_PER_1K_CHARS_V4_FLASH = 2.00
INR_PER_1K_CHARS_V3 = 3.00
MAX_TTS_CHARS = 2500

ALLOWED_TTS_LANGUAGES: frozenset[str] = frozenset(
    {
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
    }
)

_DISALLOWED_SPEECH_CLAIMS = (
    re.compile(r"\b100%\s*(accurate|guaranteed|safe)\b", re.IGNORECASE),
    re.compile(r"\bproduction[- ]certified\b", re.IGNORECASE),
    re.compile(r"\bconformal risk control\b", re.IGNORECASE),
)


@dataclass(frozen=True)
class ApprovedSpeechScript:
    """Speech text verified to originate from an approved decision or explanation."""

    text: str
    language_code: str
    source_kind: str
    bound_outcome: str

    @classmethod
    def from_decision_result(
        cls,
        decision: DecisionResult,
        *,
        language_code: str,
    ) -> ApprovedSpeechScript:
        label = decision.recommended_label or "none"
        prob = f"{decision.top_probability:.2f}" if decision.top_probability is not None else "unavailable"
        reason = decision.reason_codes[0] if decision.reason_codes else "DEFAULT_ESCALATE"
        text = (
            f"ConformaIndic decision outcome is {decision.outcome.value}. "
            f"Top candidate label is {label} with raw probability {prob}. "
            f"Primary reason code is {reason}. "
            "This is statistical screening guidance, not production certification."
        )
        return cls._validated(
            text=text,
            language_code=language_code,
            source_kind="deterministic_decision_template",
            bound_outcome=decision.outcome.value,
        )

    @classmethod
    def from_advisory_explanation(
        cls,
        explanation: AdvisoryExplanation,
        *,
        language_code: str,
    ) -> ApprovedSpeechScript:
        return cls._validated(
            text=explanation.text,
            language_code=language_code,
            source_kind="validated_sarvam_105b_explanation",
            bound_outcome=explanation.bound_outcome,
        )

    @classmethod
    def _validated(
        cls,
        *,
        text: str,
        language_code: str,
        source_kind: str,
        bound_outcome: str,
    ) -> ApprovedSpeechScript:
        cleaned = text.strip()
        if not cleaned or len(cleaned) > MAX_TTS_CHARS:
            raise SarvamValidationError(f"Speech script length must be 1..{MAX_TTS_CHARS} chars.")
        if language_code == "or-IN":
            raise SarvamValidationError(
                "Use 'od-IN' (not 'or-IN') for Odia on Bulbul TTS. "
                "Call sarvam_locale_for('od-IN', 'tts') from conformaindic.data.languages."
            )
        if language_code not in ALLOWED_TTS_LANGUAGES:
            raise SarvamValidationError(f"Unsupported Bulbul language_code: {language_code!r}.")
        for pat in _DISALLOWED_SPEECH_CLAIMS:
            if pat.search(cleaned):
                raise SarvamValidationError("Speech script rejected: contains prohibited claim.")
        return cls(
            text=cleaned,
            language_code=language_code,
            source_kind=source_kind,
            bound_outcome=bound_outcome,
        )


@dataclass(frozen=True)
class SpeechSynthesisResult:
    audio_bytes: bytes
    audio_sha256: str
    codec: str
    char_count: int
    estimated_inr: float
    language_code: str
    model: str
    speaker: str
    request_id: str | None
    latency_s: float
    source_kind: str
    bound_outcome: str
    evidence_source_kind: str = "offline_fixture"


def parse_tts_response(
    body: Any,
    *,
    script: ApprovedSpeechScript,
    model: str,
    speaker: str,
    codec: str,
    latency_s: float,
    evidence_source_kind: str = "offline_fixture",
) -> SpeechSynthesisResult:
    if evidence_source_kind not in ("offline_fixture", "live_api"):
        raise SarvamValidationError(f"Invalid evidence source_kind: {evidence_source_kind!r}.")
    if not isinstance(body, dict):
        raise SarvamValidationError("Bulbul response must be a JSON object.")
    audios = body.get("audios")
    if not isinstance(audios, list) or not audios or not isinstance(audios[0], str):
        raise SarvamValidationError("Bulbul response missing non-empty base64 'audios' list.")
    try:
        raw_audio = b"".join(base64.b64decode(chunk, validate=True) for chunk in audios)
    except (binascii.Error, ValueError, TypeError) as exc:
        raise SarvamValidationError(f"Bulbul returned invalid base64 audio: {exc}") from None
    if not raw_audio:
        raise SarvamValidationError("Bulbul decoded audio payload is empty.")
    rate = INR_PER_1K_CHARS_V4_FLASH if model == "bulbul:v4-flash" else INR_PER_1K_CHARS_V3
    est_inr = len(script.text) * rate / 1000.0
    req_id = body.get("request_id") if isinstance(body.get("request_id"), str) else None
    return SpeechSynthesisResult(
        audio_bytes=raw_audio,
        audio_sha256=sha256_bytes(raw_audio),
        codec=codec,
        char_count=len(script.text),
        estimated_inr=est_inr,
        language_code=script.language_code,
        model=model,
        speaker=speaker,
        request_id=req_id,
        latency_s=latency_s,
        source_kind=script.source_kind,
        bound_outcome=script.bound_outcome,
        evidence_source_kind=evidence_source_kind,
    )


class BulbulTTSAdapter:
    """Bounded adapter for Bulbul v4 Flash (and v3) text-to-speech."""

    product_id = "bulbul"
    endpoint = TTS_PATH

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = DEFAULT_API_BASE_URL,
        model: str = DEFAULT_MODEL,
        speaker: str | None = None,
        max_calls: int = 2,
        timeout_s: float = 45.0,
        allow_live: bool = False,
        http_client: httpx.Client | None = None,
    ) -> None:
        if model not in ("bulbul:v4-flash", "bulbul:v3"):
            raise SarvamValidationError(f"Unsupported Bulbul model {model!r}.")
        self._api_key = resolve_api_key(api_key)
        self.base_url = validate_sarvam_base_url(base_url)
        self.model = model
        self.speaker = speaker or (DEFAULT_SPEAKER_V4 if model == "bulbul:v4-flash" else DEFAULT_SPEAKER_V3)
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
            f"BulbulTTSAdapter(model={self.model!r}, api_key=<{key_state}>, "
            f"allow_live={self.allow_live}, calls_attempted={self.calls_attempted}/{self.max_calls})"
        )

    def synthesize(
        self,
        script: ApprovedSpeechScript,
        *,
        codec: str = "wav",
        sample_rate: int = 22050,
    ) -> SpeechSynthesisResult:
        if not isinstance(script, ApprovedSpeechScript):
            raise SarvamValidationError(
                "BulbulTTSAdapter requires an ApprovedSpeechScript (raw unapproved strings rejected)."
            )
        evidence_source_kind = enforce_live_gate(
            product_name="Bulbul TTS",
            allow_live=self.allow_live,
            http_client=self._http_client,
            api_key=self._api_key,
        )
        if self.calls_attempted >= self.max_calls:
            raise SarvamBudgetCapError(
                f"Bulbul call cap reached ({self.calls_attempted}/{self.max_calls})."
            )
        payload = {
            "text": script.text,
            "language_code": script.language_code,
            "model": self.model,
            "speaker": self.speaker,
            "speech_sample_rate": sample_rate,
            "output_audio_codec": codec,
        }
        url = f"{self.base_url}{TTS_PATH}"
        headers = {
            "api-subscription-key": self._api_key or "",
            "Content-Type": "application/json",
        }
        # Count EVERY outbound request attempt BEFORE transmission (including failures/exceptions).
        self.calls_attempted += 1
        self.calls_made += 1
        t0 = time.monotonic()
        try:
            if self._http_client is not None:
                resp = self._http_client.request(
                    "POST",
                    url,
                    json=payload,
                    headers=headers,
                    timeout=self.timeout_s,
                    follow_redirects=False,
                )
            else:
                with httpx.Client(timeout=self.timeout_s, trust_env=False, follow_redirects=False) as client:
                    resp = client.request("POST", url, json=payload, headers=headers, follow_redirects=False)
        except httpx.HTTPError as exc:
            raise SarvamIntegrationError(
                scrub_secret(f"Bulbul transport error: {exc}", self._api_key)
            ) from None
        latency_s = time.monotonic() - t0
        raise_for_sarvam_status(resp, product_name="Bulbul TTS", api_key=self._api_key)
        try:
            body = resp.json()
        except ValueError as exc:
            raise SarvamValidationError(
                scrub_secret(f"Bulbul invalid JSON: {exc}", self._api_key)
            ) from None
        result = parse_tts_response(
            body,
            script=script,
            model=self.model,
            speaker=self.speaker,
            codec=codec,
            latency_s=latency_s,
            evidence_source_kind=evidence_source_kind,
        )
        self.calls_succeeded += 1
        return result
