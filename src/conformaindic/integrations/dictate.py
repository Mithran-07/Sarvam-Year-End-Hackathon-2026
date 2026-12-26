"""Product 7: Sarvam Dictate REST clip adapter (`POST /v2/dictate`).

Verified official interface (`docs.sarvam.ai`, 2026-12-26):
- Endpoint: `POST https://api.sarvam.ai/v2/dictate` (synchronous `multipart/form-data`
  clip transcription, up to 30 seconds / 10 MB; async `POST /v2/dictate/jobs` and
  streaming `WSS /v2/dictate/ws` are documented as future options).
- Auth header: `api-subscription-key: <SARVAM_API_KEY>`.
- Form parts: `file`, `language_code` (English + 22 Indian languages; CRITICAL:
  Odia = `or-IN`, Bengali = `bn-IN`, English = `en-IN`), `model` (`dictate-v1` or
  pinned `dictate-v1-2026-11-05`), optional `mode`, `style`, `vocabulary` (JSON list
  <= 1,000 terms), `context`, `output_rules`.
- Response schema:
  `{"transcript": "...", "text": "...", "language_code": "...", "model": "...",
    "usage": {"audio_duration_s": <float>}}`.

ConformaIndic role (Workflow E): reviewer dictation and correction notes on
`REVIEW` / `ABSTAIN` cases ONLY. Outputs ALWAYS require explicit user confirmation
and can NEVER override a statistical decision verdict or execute external actions.
"""

from __future__ import annotations

import io
import json
import math
import time
import wave
from dataclasses import dataclass
from typing import Any, Literal, Sequence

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

DICTATE_PATH = "/v2/dictate"
DICTATE_ASYNC_JOBS_PATH = "/v2/dictate/jobs"  # documented future async option
DICTATE_WS_PATH = "/v2/dictate/ws"  # documented future streaming option

DEFAULT_MODEL = "dictate-v1-2026-11-05"
ALLOWED_DICTATE_MODELS: frozenset[str] = frozenset({"dictate-v1", "dictate-v1-2026-11-05"})
INR_PER_MINUTE_PAYG = 0.50
MAX_AUDIO_BYTES = 10 * 1024 * 1024  # 10 MB sync clip limit
MAX_CLIP_DURATION_S = 30.0  # 30 second sync clip limit
MAX_VOCABULARY_TERMS = 1000
MAX_CONTEXT_CHARS = 4000
MAX_OUTPUT_RULES_CHARS = 2000

DICTATE_CLIP_LIMITATIONS: tuple[str, ...] = (
    "Synchronous POST /v2/dictate accepts audio clips up to 30 seconds and 10 MB only.",
    "Async POST /v2/dictate/jobs and streaming WSS /v2/dictate/ws are not implemented in this clip adapter.",
    "Dictated notes require explicit reviewer confirmation and NEVER override statistical decisions or authorize external actions.",
)

# English + 22 scheduled Indian languages.
# CRITICAL: Dictate uses `or-IN` for Odia (NOT `od-IN`), `bn-IN` for Bengali, `en-IN` for English.
ALLOWED_DICTATE_LANGUAGES: frozenset[str] = frozenset(
    {
        "as-IN",
        "bn-IN",
        "brx-IN",
        "doi-IN",
        "en-IN",
        "gu-IN",
        "hi-IN",
        "kn-IN",
        "kok-IN",
        "ks-IN",
        "mai-IN",
        "ml-IN",
        "mni-IN",
        "mr-IN",
        "ne-IN",
        "or-IN",
        "pa-IN",
        "sa-IN",
        "sat-IN",
        "sd-IN",
        "ta-IN",
        "te-IN",
        "ur-IN",
    }
)

ALLOWED_REVIEW_OUTCOMES: frozenset[str] = frozenset({"REVIEW", "ABSTAIN"})

DictateModel = Literal["dictate-v1", "dictate-v1-2026-11-05"]


def _probe_wav_duration_s(audio_bytes: bytes) -> float | None:
    """Best-effort WAV header duration check; returns None for non-WAV or stub bytes."""
    if len(audio_bytes) < 44 or not audio_bytes.startswith(b"RIFF"):
        return None
    try:
        with wave.open(io.BytesIO(audio_bytes), "rb") as wf:
            rate = wf.getframerate()
            frames = wf.getnframes()
            if rate <= 0:
                return None
            return frames / float(rate)
    except (wave.Error, EOFError, ValueError):
        return None


@dataclass(frozen=True)
class DictateRequest:
    """Typed request payload for synchronous `POST /v2/dictate`."""

    audio_bytes: bytes
    filename: str
    content_type: str = "audio/wav"
    language_code: str = "en-IN"
    model: str = DEFAULT_MODEL
    duration_s: float | None = None
    mode: str | None = None
    style: str | None = None
    vocabulary: tuple[str, ...] | None = None
    context: str | None = None
    output_rules: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.audio_bytes, (bytes, bytearray)) or len(self.audio_bytes) == 0:
            raise SarvamValidationError("audio_bytes must be non-empty bytes.")
        if len(self.audio_bytes) > MAX_AUDIO_BYTES:
            raise SarvamBudgetCapError(
                f"Dictate audio payload ({len(self.audio_bytes)} bytes) exceeds sync clip cap "
                f"{MAX_AUDIO_BYTES} bytes (10 MB)."
            )
        if not isinstance(self.filename, str) or not self.filename.strip():
            raise SarvamValidationError("filename must be a non-empty string.")
        if self.model not in ALLOWED_DICTATE_MODELS:
            raise SarvamValidationError(
                f"Unsupported Dictate model {self.model!r}; expected one of "
                f"{sorted(ALLOWED_DICTATE_MODELS)}."
            )
        if self.language_code == "od-IN":
            raise SarvamValidationError(
                "Use 'or-IN' (not 'od-IN') for Odia on Dictate POST /v2/dictate. "
                "Call sarvam_locale_for('od-IN', 'dictate') from conformaindic.data.languages."
            )
        if self.language_code not in ALLOWED_DICTATE_LANGUAGES:
            raise SarvamValidationError(
                f"Unsupported Dictate language_code: {self.language_code!r}. "
                "Map application locales via sarvam_locale_for(code, 'dictate') "
                "(Odia = 'or-IN', Bengali = 'bn-IN', English = 'en-IN')."
            )
        if self.duration_s is not None:
            if isinstance(self.duration_s, bool) or not isinstance(self.duration_s, (int, float)):
                raise SarvamValidationError(f"Invalid duration_s: {self.duration_s!r}.")
            dur = float(self.duration_s)
            if not math.isfinite(dur) or dur <= 0.0:
                raise SarvamValidationError(f"duration_s must be finite and > 0; got {self.duration_s!r}.")
            if dur > MAX_CLIP_DURATION_S:
                raise SarvamBudgetCapError(
                    f"Dictate clip duration ({dur:.2f}s) exceeds sync clip cap "
                    f"{MAX_CLIP_DURATION_S:.0f}s. Use async /v2/dictate/jobs (future option)."
                )
        else:
            probed = _probe_wav_duration_s(bytes(self.audio_bytes))
            if probed is not None and probed > MAX_CLIP_DURATION_S:
                raise SarvamBudgetCapError(
                    f"Dictate WAV duration ({probed:.2f}s) exceeds sync clip cap "
                    f"{MAX_CLIP_DURATION_S:.0f}s. Use async /v2/dictate/jobs (future option)."
                )
        if self.vocabulary is not None:
            if isinstance(self.vocabulary, (str, bytes)) or not isinstance(self.vocabulary, Sequence):
                raise SarvamValidationError("vocabulary must be a sequence of term strings.")
            terms = tuple(self.vocabulary)
            if len(terms) > MAX_VOCABULARY_TERMS:
                raise SarvamValidationError(
                    f"vocabulary exceeds Dictate limit of {MAX_VOCABULARY_TERMS} terms (got {len(terms)})."
                )
            for term in terms:
                if not isinstance(term, str) or not term.strip():
                    raise SarvamValidationError("Every vocabulary term must be a non-empty string.")
            object.__setattr__(self, "vocabulary", terms)
        if self.mode is not None and (not isinstance(self.mode, str) or not self.mode.strip()):
            raise SarvamValidationError("mode must be a non-empty string when provided.")
        if self.style is not None and (not isinstance(self.style, str) or not self.style.strip()):
            raise SarvamValidationError("style must be a non-empty string when provided.")
        if self.context is not None:
            if not isinstance(self.context, str) or len(self.context) > MAX_CONTEXT_CHARS:
                raise SarvamValidationError(f"context must be a string <= {MAX_CONTEXT_CHARS} chars.")
        if self.output_rules is not None:
            if not isinstance(self.output_rules, str) or len(self.output_rules) > MAX_OUTPUT_RULES_CHARS:
                raise SarvamValidationError(
                    f"output_rules must be a string <= {MAX_OUTPUT_RULES_CHARS} chars."
                )


@dataclass(frozen=True)
class DictateResponse:
    """Validated response from `POST /v2/dictate` with fail-closed governance flags."""

    transcript: str
    text: str
    language_code: str
    model: str
    audio_duration_s: float
    audio_sha256: str
    filename: str
    estimated_inr: float
    latency_s: float
    request_id: str | None = None
    requires_user_confirmation: bool = True
    can_override_decision: bool = False
    can_execute_external_action: bool = False
    limitations: tuple[str, ...] = DICTATE_CLIP_LIMITATIONS
    source_kind: str = "offline_fixture"

    def __post_init__(self) -> None:
        if self.requires_user_confirmation is not True:
            raise SarvamValidationError("DictateResponse must enforce requires_user_confirmation=True.")
        if self.can_override_decision is not False:
            raise SarvamValidationError("DictateResponse must enforce can_override_decision=False.")
        if self.can_execute_external_action is not False:
            raise SarvamValidationError("DictateResponse must enforce can_execute_external_action=False.")
        if self.source_kind not in ("offline_fixture", "live_api"):
            raise SarvamValidationError(f"Invalid evidence source_kind: {self.source_kind!r}.")

    def to_provenance(self) -> dict[str, Any]:
        return {
            "source_product": "dictate",
            "source_kind": self.source_kind,
            "model": self.model,
            "language_code": self.language_code,
            "audio_sha256": self.audio_sha256,
            "filename": self.filename,
            "audio_duration_s": self.audio_duration_s,
            "estimated_inr": self.estimated_inr,
            "request_id": self.request_id,
            "requires_user_confirmation": True,
            "can_override_decision": False,
            "can_execute_external_action": False,
            "limitations": list(self.limitations),
        }


@dataclass(frozen=True)
class ReviewerDictationNote:
    """Workflow E human-review correction note attached to a `REVIEW` or `ABSTAIN` case."""

    bound_decision_outcome: str
    dictation: DictateResponse
    note_text: str
    confirmed_by_reviewer: bool = False
    reviewer_label_suggestion: str | None = None
    contract_version: str | None = None
    requires_user_confirmation: bool = True
    can_override_decision: bool = False
    can_execute_external_action: bool = False

    def __post_init__(self) -> None:
        if self.bound_decision_outcome not in ALLOWED_REVIEW_OUTCOMES:
            raise SarvamValidationError(
                f"ReviewerDictationNote applies only to {sorted(ALLOWED_REVIEW_OUTCOMES)} cases; "
                f"got {self.bound_decision_outcome!r}."
            )
        if not isinstance(self.dictation, DictateResponse):
            raise SarvamValidationError("dictation must be a validated DictateResponse.")
        if not isinstance(self.note_text, str) or not self.note_text.strip():
            raise SarvamValidationError("note_text must be a non-empty string.")
        if self.requires_user_confirmation is not True:
            raise SarvamValidationError(
                "ReviewerDictationNote must enforce requires_user_confirmation=True."
            )
        if self.can_override_decision is not False:
            raise SarvamValidationError(
                "ReviewerDictationNote must enforce can_override_decision=False."
            )
        if self.can_execute_external_action is not False:
            raise SarvamValidationError(
                "ReviewerDictationNote must enforce can_execute_external_action=False."
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "bound_decision_outcome": self.bound_decision_outcome,
            "contract_version": self.contract_version,
            "note_text": self.note_text,
            "confirmed_by_reviewer": self.confirmed_by_reviewer,
            "reviewer_label_suggestion": self.reviewer_label_suggestion,
            "requires_user_confirmation": True,
            "can_override_decision": False,
            "can_execute_external_action": False,
            "dictation_provenance": self.dictation.to_provenance(),
        }


def build_reviewer_dictation_note(
    dictation: DictateResponse,
    *,
    bound_decision_outcome: str,
    note_text: str | None = None,
    confirmed_by_reviewer: bool = False,
    reviewer_label_suggestion: str | None = None,
    contract_version: str | None = None,
) -> ReviewerDictationNote:
    """Wrap a validated `DictateResponse` into a Workflow E `ReviewerDictationNote`."""
    resolved_text = dictation.text if note_text is None else note_text.strip()
    return ReviewerDictationNote(
        bound_decision_outcome=bound_decision_outcome,
        dictation=dictation,
        note_text=resolved_text,
        confirmed_by_reviewer=confirmed_by_reviewer,
        reviewer_label_suggestion=reviewer_label_suggestion,
        contract_version=contract_version,
    )


def parse_dictate_response(
    body: Any,
    *,
    request: DictateRequest,
    latency_s: float,
    source_kind: str = "offline_fixture",
    request_id: str | None = None,
) -> DictateResponse:
    """Validate a `POST /v2/dictate` JSON response against the verified official schema."""
    if source_kind not in ("offline_fixture", "live_api"):
        raise SarvamValidationError(f"Invalid evidence source_kind: {source_kind!r}.")
    if not isinstance(body, dict):
        raise SarvamValidationError("Dictate response must be a JSON object.")

    transcript = body.get("transcript")
    text = body.get("text")
    if not isinstance(transcript, str) or not transcript.strip():
        raise SarvamValidationError("Dictate response missing non-empty 'transcript' string.")
    if not isinstance(text, str) or not text.strip():
        raise SarvamValidationError("Dictate response missing non-empty 'text' string.")

    lang_code = body.get("language_code")
    if not isinstance(lang_code, str) or not lang_code.strip():
        raise SarvamValidationError("Dictate response missing non-empty 'language_code' string.")
    if lang_code == "od-IN":
        raise SarvamValidationError(
            "Dictate response unexpectedly returned legacy Odia code 'od-IN'; expected 'or-IN'."
        )

    model_name = body.get("model")
    if not isinstance(model_name, str) or not model_name.strip():
        raise SarvamValidationError("Dictate response missing non-empty 'model' string.")

    usage = body.get("usage")
    if not isinstance(usage, dict):
        raise SarvamValidationError("Dictate response missing 'usage' object.")
    dur_raw = usage.get("audio_duration_s")
    if isinstance(dur_raw, bool) or not isinstance(dur_raw, (int, float)):
        raise SarvamValidationError(f"Invalid usage.audio_duration_s: {dur_raw!r}.")
    dur = float(dur_raw)
    if not math.isfinite(dur) or dur < 0.0:
        raise SarvamValidationError(f"usage.audio_duration_s must be finite and >= 0; got {dur_raw!r}.")
    if dur > MAX_CLIP_DURATION_S:
        raise SarvamValidationError(
            f"Dictate response reported audio_duration_s={dur:.2f}s exceeding sync clip limit "
            f"{MAX_CLIP_DURATION_S:.0f}s."
        )

    hdr_req_id = request_id if isinstance(request_id, str) and request_id else None
    body_req_id = body.get("request_id") if isinstance(body.get("request_id"), str) else None
    est_inr = dur * INR_PER_MINUTE_PAYG / 60.0

    return DictateResponse(
        transcript=transcript.strip(),
        text=text.strip(),
        language_code=lang_code.strip(),
        model=model_name.strip(),
        audio_duration_s=dur,
        audio_sha256=sha256_bytes(bytes(request.audio_bytes)),
        filename=request.filename,
        estimated_inr=est_inr,
        latency_s=latency_s,
        request_id=hdr_req_id or body_req_id,
        requires_user_confirmation=True,
        can_override_decision=False,
        can_execute_external_action=False,
        source_kind=source_kind,
    )


class DictateAdapter:
    """Bounded synchronous clip adapter for Sarvam Dictate (`POST /v2/dictate`)."""

    product_id = "dictate"
    endpoint = DICTATE_PATH

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = DEFAULT_API_BASE_URL,
        model: str = DEFAULT_MODEL,
        max_calls: int = 2,
        timeout_s: float = 45.0,
        allow_live: bool = False,
        http_client: httpx.Client | None = None,
    ) -> None:
        if model not in ALLOWED_DICTATE_MODELS:
            raise SarvamValidationError(
                f"Unsupported Dictate model {model!r}; expected one of "
                f"{sorted(ALLOWED_DICTATE_MODELS)}."
            )
        self._api_key = resolve_api_key(api_key)
        self.base_url = validate_sarvam_base_url(base_url)
        self.model = model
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
            f"DictateAdapter(model={self.model!r}, api_key=<{key_state}>, "
            f"allow_live={self.allow_live}, calls_attempted={self.calls_attempted}/{self.max_calls})"
        )

    def build_form_data(self, req: DictateRequest) -> dict[str, str]:
        data: dict[str, str] = {
            "language_code": req.language_code,
            "model": req.model,
        }
        if req.mode is not None:
            data["mode"] = req.mode
        if req.style is not None:
            data["style"] = req.style
        if req.vocabulary is not None:
            data["vocabulary"] = json.dumps(list(req.vocabulary), ensure_ascii=False)
        if req.context is not None:
            data["context"] = req.context
        if req.output_rules is not None:
            data["output_rules"] = req.output_rules
        return data

    def dictate(self, req: DictateRequest) -> DictateResponse:
        source_kind = enforce_live_gate(
            product_name="Dictate",
            allow_live=self.allow_live,
            http_client=self._http_client,
            api_key=self._api_key,
        )
        if self.calls_attempted >= self.max_calls:
            raise SarvamBudgetCapError(
                f"Dictate call cap reached ({self.calls_attempted}/{self.max_calls})."
            )
        url = f"{self.base_url}{DICTATE_PATH}"
        headers = {"api-subscription-key": self._api_key or ""}
        data = self.build_form_data(req)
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
                scrub_secret(f"Dictate transport error: {exc}", self._api_key)
            ) from None
        latency_s = time.monotonic() - t0
        raise_for_sarvam_status(resp, product_name="Dictate", api_key=self._api_key)
        try:
            body = resp.json()
        except ValueError as exc:
            raise SarvamValidationError(
                scrub_secret(f"Dictate invalid JSON: {exc}", self._api_key)
            ) from None
        req_id = resp.headers.get("x-request-id") or resp.headers.get("request-id")
        result = parse_dictate_response(
            body,
            request=req,
            latency_s=latency_s,
            source_kind=source_kind,
            request_id=req_id,
        )
        self.calls_succeeded += 1
        return result


__all__ = [
    "ALLOWED_DICTATE_LANGUAGES",
    "ALLOWED_DICTATE_MODELS",
    "ALLOWED_REVIEW_OUTCOMES",
    "DEFAULT_MODEL",
    "DICTATE_ASYNC_JOBS_PATH",
    "DICTATE_CLIP_LIMITATIONS",
    "DICTATE_PATH",
    "DICTATE_WS_PATH",
    "DictateAdapter",
    "DictateModel",
    "DictateRequest",
    "DictateResponse",
    "INR_PER_MINUTE_PAYG",
    "MAX_AUDIO_BYTES",
    "MAX_CLIP_DURATION_S",
    "MAX_VOCABULARY_TERMS",
    "ReviewerDictationNote",
    "build_reviewer_dictation_note",
    "parse_dictate_response",
]
