"""Product 6: Mayura / Sarvam Translate adapter (`POST /translate`).

Keeps translated evaluation paths strictly separate from native-language paths
(`path_tag="TRANSLATED_ROBUSTNESS_PATH"`).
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
    sha256_text,
    validate_sarvam_base_url,
)

TRANSLATE_PATH = "/translate"
INR_PER_1K_CHARS = 2.00

TranslateModel = Literal["mayura:v1", "sarvam-translate:v1"]
TranslateMode = Literal["formal", "modern-colloquial", "classic-colloquial", "code-mixed"]

MAYURA_LANGUAGES: frozenset[str] = frozenset(
    {"bn-IN", "en-IN", "gu-IN", "hi-IN", "kn-IN", "ml-IN", "mr-IN", "od-IN", "pa-IN", "ta-IN", "te-IN"}
)
SARVAM_TRANSLATE_LANGUAGES: frozenset[str] = MAYURA_LANGUAGES | frozenset(
    {"as-IN", "brx-IN", "doi-IN", "kok-IN", "ks-IN", "mai-IN", "mni-IN", "ne-IN", "sa-IN", "sat-IN", "sd-IN", "ur-IN"}
)


@dataclass(frozen=True)
class TranslationRequest:
    text: str
    source_language_code: str
    target_language_code: str
    model: TranslateModel = "mayura:v1"
    mode: TranslateMode = "formal"

    def __post_init__(self) -> None:
        if not isinstance(self.text, str) or not self.text.strip():
            raise SarvamValidationError("text must be a non-empty string.")
        if self.source_language_code == "or-IN" or self.target_language_code == "or-IN":
            raise SarvamValidationError(
                "Use 'od-IN' (not 'or-IN') for Odia on POST /translate. "
                "Call sarvam_locale_for('od-IN', 'translate') from conformaindic.data.languages."
            )

        if self.model == "mayura:v1":
            if len(self.text) > 1000:
                raise SarvamValidationError("mayura:v1 max input length is 1000 characters.")
            if self.source_language_code != "auto" and self.source_language_code not in MAYURA_LANGUAGES:
                raise SarvamValidationError(f"Unsupported mayura:v1 source language: {self.source_language_code!r}.")
            if self.target_language_code not in MAYURA_LANGUAGES:
                raise SarvamValidationError(f"Unsupported mayura:v1 target language: {self.target_language_code!r}.")
        elif self.model == "sarvam-translate:v1":
            if len(self.text) > 2000:
                raise SarvamValidationError("sarvam-translate:v1 max input length is 2000 characters.")
            if self.mode != "formal":
                raise SarvamValidationError("sarvam-translate:v1 supports mode='formal' ONLY.")
            if self.source_language_code == "auto":
                raise SarvamValidationError("sarvam-translate:v1 does not support source_language_code='auto'.")
            if self.source_language_code not in SARVAM_TRANSLATE_LANGUAGES:
                raise SarvamValidationError(
                    f"Unsupported sarvam-translate:v1 source language: {self.source_language_code!r}."
                )
            if self.target_language_code not in SARVAM_TRANSLATE_LANGUAGES:
                raise SarvamValidationError(
                    f"Unsupported sarvam-translate:v1 target language: {self.target_language_code!r}."
                )
        else:
            raise SarvamValidationError(f"Unsupported translation model: {self.model!r}.")


@dataclass(frozen=True)
class TranslationResult:
    original_text: str
    translated_text: str
    source_language_code: str
    target_language_code: str
    model: str
    mode: str
    request_id: str | None
    latency_s: float
    estimated_inr: float
    path_tag: str = "TRANSLATED_ROBUSTNESS_PATH"
    is_translated_input: bool = True
    source_kind: str = "offline_fixture"

    def __post_init__(self) -> None:
        if self.path_tag != "TRANSLATED_ROBUSTNESS_PATH":
            raise SarvamValidationError(
                "TranslationResult must enforce path_tag='TRANSLATED_ROBUSTNESS_PATH'."
            )
        if self.is_translated_input is not True:
            raise SarvamValidationError(
                "TranslationResult must enforce is_translated_input=True."
            )
        if self.source_kind not in ("offline_fixture", "live_api"):
            raise SarvamValidationError(f"Invalid evidence source_kind: {self.source_kind!r}.")

    def to_provenance(self) -> dict[str, Any]:
        return {
            "source_product": "translate",
            "source_kind": self.source_kind,
            "model": self.model,
            "mode": self.mode,
            "source_language_code": self.source_language_code,
            "target_language_code": self.target_language_code,
            "original_text_sha256": sha256_text(self.original_text),
            "translated_text_sha256": sha256_text(self.translated_text),
            "path_tag": self.path_tag,
            "is_translated_input": True,
            "request_id": self.request_id,
        }


def parse_translate_response(
    body: Any,
    *,
    request: TranslationRequest,
    latency_s: float,
    source_kind: str = "offline_fixture",
) -> TranslationResult:
    if source_kind not in ("offline_fixture", "live_api"):
        raise SarvamValidationError(f"Invalid evidence source_kind: {source_kind!r}.")
    if not isinstance(body, dict):
        raise SarvamValidationError("Translate response must be a JSON object.")
    translated = body.get("translated_text")
    src = body.get("source_language_code")
    if not isinstance(translated, str) or not translated.strip():
        raise SarvamValidationError("Translate response missing non-empty translated_text.")
    if not isinstance(src, str) or not src.strip():
        raise SarvamValidationError("Translate response missing source_language_code.")
    req_id = body.get("request_id") if isinstance(body.get("request_id"), str) else None
    return TranslationResult(
        original_text=request.text,
        translated_text=translated.strip(),
        source_language_code=src,
        target_language_code=request.target_language_code,
        model=request.model,
        mode=request.mode,
        request_id=req_id,
        latency_s=latency_s,
        estimated_inr=len(request.text) * INR_PER_1K_CHARS / 1000.0,
        source_kind=source_kind,
    )


class TranslateAdapter:
    """Bounded adapter for Mayura (`mayura:v1`) and Sarvam Translate (`sarvam-translate:v1`)."""

    product_id = "translate"
    endpoint = TRANSLATE_PATH

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = DEFAULT_API_BASE_URL,
        max_calls: int = 2,
        timeout_s: float = 30.0,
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
            f"TranslateAdapter(api_key=<{key_state}>, allow_live={self.allow_live}, "
            f"calls_attempted={self.calls_attempted}/{self.max_calls})"
        )

    def translate(self, req: TranslationRequest) -> TranslationResult:
        source_kind = enforce_live_gate(
            product_name="Mayura / Sarvam Translate",
            allow_live=self.allow_live,
            http_client=self._http_client,
            api_key=self._api_key,
        )
        if self.calls_attempted >= self.max_calls:
            raise SarvamBudgetCapError(
                f"Translate call cap reached ({self.calls_attempted}/{self.max_calls})."
            )
        payload = {
            "input": req.text,
            "source_language_code": req.source_language_code,
            "target_language_code": req.target_language_code,
            "model": req.model,
            "mode": req.mode,
        }
        url = f"{self.base_url}{TRANSLATE_PATH}"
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
                scrub_secret(f"Translate transport error: {exc}", self._api_key)
            ) from None
        latency_s = time.monotonic() - t0
        raise_for_sarvam_status(resp, product_name="Translate", api_key=self._api_key)
        try:
            body = resp.json()
        except ValueError as exc:
            raise SarvamValidationError(
                scrub_secret(f"Translate invalid JSON: {exc}", self._api_key)
            ) from None
        result = parse_translate_response(
            body, request=req, latency_s=latency_s, source_kind=source_kind
        )
        self.calls_succeeded += 1
        return result
