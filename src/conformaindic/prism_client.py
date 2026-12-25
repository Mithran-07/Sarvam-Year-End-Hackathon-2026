"""Minimal Sarvam Prism Decisions API client (`POST /v2/systemone`).

No unrelated Sarvam products are imported or called.
Credentials are read solely from the `SARVAM_API_KEY` environment variable
(unless explicitly injected for tests) and are never logged or returned in errors.
"""

from __future__ import annotations

import json
import os
import time
from typing import Any, Mapping

import httpx

from conformaindic.validation import (
    MAX_CHOICE_OPTIONS,
    MIN_CHOICE_OPTIONS,
    ValidatedChoiceDecision,
    validate_choice_response,
)

DEFAULT_BASE_URL = "https://api.sarvam.ai"
DECISIONS_PATH = "/v2/systemone"
DEFAULT_MODEL = "sarvam-prism"
HARD_MAX_CALLS = 48
PRISM_INR_PER_1M_INPUT_TOKENS = 4.0
DEFAULT_TIMEOUT_SECONDS = 60.0


class PrismClientError(RuntimeError):
    """Base error for Sarvam Prism client operations."""


class PrismAuthError(PrismClientError):
    """Raised when SARVAM_API_KEY is missing/empty or rejected with HTTP 403."""


class PrismQuotaError(PrismClientError):
    """Raised on HTTP 402 insufficient_quota_error. Never auto-retry."""


class BudgetCapError(PrismClientError):
    """Raised when a configured call cap or payload-size cap would be exceeded."""


class PrismAPIError(PrismClientError):
    """Raised for non-200 HTTP responses from POST /v2/systemone."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int,
        code: str | None = None,
        request_id: str | None = None,
        param: str | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.request_id = request_id
        self.param = param


def build_choice_request(
    state: str | dict[str, Any] | list[Any],
    *,
    question_id: str,
    criteria: Mapping[str, str],
    instructions: str | None = None,
    model: str = DEFAULT_MODEL,
) -> dict[str, Any]:
    """Build a verified POST /v2/systemone payload with a single `choice` question."""
    if state is None:
        raise ValueError("state must not be None (empty string is allowed).")
    if not isinstance(question_id, str) or not question_id.strip():
        raise ValueError("question_id must be a non-empty string.")
    if not isinstance(criteria, Mapping) or not (
        MIN_CHOICE_OPTIONS <= len(criteria) <= MAX_CHOICE_OPTIONS
    ):
        raise ValueError(
            f"criteria must map {MIN_CHOICE_OPTIONS}..{MAX_CHOICE_OPTIONS} option IDs to descriptions."
        )

    question: dict[str, Any] = {
        "type": "choice",
        "criteria": dict(criteria),
    }
    if instructions is not None:
        question["instructions"] = instructions

    return {
        "model": model,
        "state": state,
        "questions": {question_id: question},
    }


def _extract_error_fields(response: httpx.Response) -> tuple[str | None, str | None, str | None, str]:
    """Parse Sarvam V2ErrorObject without exposing headers or credentials."""
    try:
        body = response.json()
    except ValueError:
        text = response.text.strip()[:300]
        return None, None, None, text or f"HTTP {response.status_code}"

    if isinstance(body, dict):
        err = body.get("error")
        if isinstance(err, dict):
            return (
                err.get("code") if isinstance(err.get("code"), str) else None,
                err.get("request_id") if isinstance(err.get("request_id"), str) else None,
                err.get("param") if isinstance(err.get("param"), str) else None,
                str(err.get("message") or f"HTTP {response.status_code}"),
            )
    return None, None, None, f"HTTP {response.status_code}"


class SarvamPrismClient:
    """Bounded, fail-closed synchronous client for Sarvam Prism (`POST /v2/systemone`)."""

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        model: str = DEFAULT_MODEL,
        timeout_s: float = DEFAULT_TIMEOUT_SECONDS,
        max_calls: int = 4,
        max_input_chars: int = 8000,
        http_client: httpx.Client | None = None,
    ) -> None:
        if not isinstance(max_calls, int) or isinstance(max_calls, bool) or not (1 <= max_calls <= HARD_MAX_CALLS):
            raise ValueError(f"max_calls must be an integer in 1..{HARD_MAX_CALLS}.")
        if not isinstance(max_input_chars, int) or isinstance(max_input_chars, bool) or max_input_chars <= 0:
            raise ValueError("max_input_chars must be a positive integer.")

        resolved_key = os.environ.get("SARVAM_API_KEY") if api_key is None else api_key
        self._api_key: str | None = resolved_key.strip() if isinstance(resolved_key, str) else None
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_s = float(timeout_s)
        self.max_calls = max_calls
        self.max_input_chars = max_input_chars
        self._http_client = http_client

        self.calls_made: int = 0
        self.total_input_tokens: int = 0

    def __repr__(self) -> str:
        key_state = "set" if self._api_key else "unset"
        return (
            f"SarvamPrismClient(base_url={self.base_url!r}, model={self.model!r}, "
            f"api_key=<{key_state}>, calls_made={self.calls_made}/{self.max_calls})"
        )

    @property
    def estimated_inr_cost(self) -> float:
        """Estimated INR cost using documented ₹4 / 1M input tokens (excl. GST)."""
        return self.total_input_tokens * PRISM_INR_PER_1M_INPUT_TOKENS / 1_000_000.0

    def _scrub_secret(self, message: str) -> str:
        if self._api_key and self._api_key in message:
            return message.replace(self._api_key, "[REDACTED]")
        return message

    def classify_choice(
        self,
        state: str | dict[str, Any] | list[Any],
        *,
        question_id: str,
        criteria: Mapping[str, str],
        instructions: str | None = None,
    ) -> tuple[ValidatedChoiceDecision, float, dict[str, Any]]:
        """Execute one bounded, non-retrying `choice` request and validate the response."""
        if not self._api_key:
            raise PrismAuthError("SARVAM_API_KEY is missing or empty in the environment.")

        if self.calls_made >= self.max_calls:
            raise BudgetCapError(
                f"Refusing request: configured call cap reached ({self.calls_made}/{self.max_calls})."
            )

        payload = build_choice_request(
            state,
            question_id=question_id,
            criteria=criteria,
            instructions=instructions,
            model=self.model,
        )
        encoded = json.dumps(payload, ensure_ascii=False)
        if len(encoded) > self.max_input_chars:
            raise BudgetCapError(
                f"Refusing request: serialized payload ({len(encoded)} chars) exceeds "
                f"max_input_chars={self.max_input_chars}."
            )

        url = f"{self.base_url}{DECISIONS_PATH}"
        headers = {
            "api-subscription-key": self._api_key,
            "Content-Type": "application/json",
        }

        t0 = time.monotonic()
        try:
            if self._http_client is not None:
                response = self._http_client.post(
                    url, content=encoded.encode("utf-8"), headers=headers, timeout=self.timeout_s
                )
            else:
                with httpx.Client(timeout=self.timeout_s) as client:
                    response = client.post(
                        url, content=encoded.encode("utf-8"), headers=headers
                    )
        except httpx.HTTPError as exc:
            raise PrismClientError(
                self._scrub_secret(f"Transport error calling {DECISIONS_PATH}: {exc}")
            ) from None
        latency_s = time.monotonic() - t0

        if response.status_code != 200:
            code, request_id, param, msg = _extract_error_fields(response)
            safe_msg = self._scrub_secret(
                f"Sarvam Prism HTTP {response.status_code} ({code or 'error'}): {msg}"
            )
            if response.status_code == 402:
                raise PrismQuotaError(safe_msg)
            if response.status_code == 403:
                raise PrismAuthError(safe_msg)
            raise PrismAPIError(
                safe_msg,
                status_code=response.status_code,
                code=code,
                request_id=request_id,
                param=param,
            )

        try:
            raw_body = response.json()
        except ValueError as exc:
            raise PrismClientError(f"Invalid JSON in 200 response: {exc}") from None

        decision = validate_choice_response(
            raw_body,
            question_id=question_id,
            expected_options=list(criteria.keys()),
            expected_model=self.model,
        )

        self.calls_made += 1
        self.total_input_tokens += decision.usage.input_tokens
        return decision, latency_s, raw_body
