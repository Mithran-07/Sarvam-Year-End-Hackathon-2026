"""Product 1: Sarvam Prism Decisions API adapter emitting validated ProbabilityRecord."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Mapping

import httpx

from conformaindic.integrations.common import (
    DEFAULT_API_BASE_URL,
    SarvamBudgetCapError,
    enforce_live_gate,
    resolve_api_key,
    scrub_secret,
    sha256_text,
    validate_sarvam_base_url,
)
from conformaindic.prism_client import (
    DEFAULT_MODEL,
    HARD_MAX_CALLS,
    BudgetCapError,
    PrismAPIError,
    PrismAuthError,
    PrismClientError,
    PrismQuotaError,
    SarvamPrismClient,
    build_choice_request,
)
from conformaindic.science.probability import (
    ProbabilityRecord,
    ResponseProvenance,
    from_validated_choice_decision,
)


class PrismDecisionAdapter:
    """Wraps the verified Day 1 `SarvamPrismClient` to emit governance-ready records."""

    product_id = "sarvam-prism"
    model_id = DEFAULT_MODEL

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = DEFAULT_API_BASE_URL,
        model: str = DEFAULT_MODEL,
        max_calls: int = 4,
        max_input_chars: int = 8000,
        allow_live: bool = False,
        http_client: httpx.Client | None = None,
    ) -> None:
        if not (1 <= max_calls <= HARD_MAX_CALLS):
            raise ValueError(f"max_calls must be in 1..{HARD_MAX_CALLS}.")
        self.allow_live = allow_live
        self.base_url = validate_sarvam_base_url(base_url)
        self.max_calls = max_calls
        self.max_input_chars = max_input_chars
        self._api_key = resolve_api_key(api_key)
        self._http_client = http_client
        self.calls_attempted = 0
        self.calls_made = 0
        self.calls_succeeded = 0
        self._client = SarvamPrismClient(
            api_key=self._api_key,
            base_url=self.base_url,
            model=model,
            max_calls=max_calls,
            max_input_chars=max_input_chars,
            allow_live=self.allow_live,
            trust_env=False,
            http_client=http_client,
        )

    def __repr__(self) -> str:
        key_state = "set" if self._api_key else "unset"
        return (
            f"PrismDecisionAdapter(model={self._client.model!r}, api_key=<{key_state}>, "
            f"allow_live={self.allow_live}, calls_attempted={self.calls_attempted}/{self.max_calls})"
        )

    def classify(
        self,
        state: str | dict[str, Any] | list[Any],
        *,
        record_id: str,
        language: str,
        taxonomy_id: str,
        question_id: str,
        criteria: Mapping[str, str],
        instructions: str | None = None,
        gold_label: str | None = None,
        partition: str | None = None,
        is_translated_input: bool = False,
        transcript_provenance: dict[str, Any] | None = None,
        document_provenance: dict[str, Any] | None = None,
        translation_provenance: dict[str, Any] | None = None,
    ) -> ProbabilityRecord:
        """Execute a bounded Prism choice call and return a validated `ProbabilityRecord`."""
        source_kind = enforce_live_gate(
            product_name="Sarvam Prism",
            allow_live=self.allow_live,
            http_client=self._http_client,
            api_key=self._api_key,
        )
        if self.calls_attempted >= self.max_calls:
            raise SarvamBudgetCapError(
                f"Sarvam Prism call cap reached ({self.calls_attempted}/{self.max_calls})."
            )
        # Pre-flight request validation so invalid local payloads do not consume an outbound attempt.
        payload = build_choice_request(
            state,
            question_id=question_id,
            criteria=criteria,
            instructions=instructions,
            model=self._client.model,
        )
        encoded = json.dumps(payload, ensure_ascii=False)
        if len(encoded) > self.max_input_chars:
            raise SarvamBudgetCapError(
                f"Refusing request: serialized payload ({len(encoded)} chars) exceeds "
                f"max_input_chars={self.max_input_chars}."
            )

        # Count EVERY outbound request attempt BEFORE transmission (including failures/exceptions).
        self.calls_attempted += 1
        self.calls_made += 1
        try:
            decision, latency_s, raw_body = self._client.classify_choice(
                state,
                question_id=question_id,
                criteria=criteria,
                instructions=instructions,
            )
        except PrismQuotaError as exc:
            raise PrismQuotaError(scrub_secret(str(exc), self._api_key)) from None
        except PrismAuthError as exc:
            raise PrismAuthError(scrub_secret(str(exc), self._api_key)) from None
        except BudgetCapError as exc:
            raise BudgetCapError(scrub_secret(str(exc), self._api_key)) from None
        except PrismAPIError as exc:
            raise PrismAPIError(
                scrub_secret(str(exc), self._api_key),
                status_code=exc.status_code,
                code=scrub_secret(exc.code, self._api_key) if exc.code is not None else None,
                request_id=scrub_secret(exc.request_id, self._api_key) if exc.request_id is not None else None,
                param=scrub_secret(exc.param, self._api_key) if exc.param is not None else None,
            ) from None
        except PrismClientError as exc:
            raise PrismClientError(scrub_secret(str(exc), self._api_key)) from None
        except Exception as exc:
            safe_msg = scrub_secret(str(exc), self._api_key)
            if safe_msg != str(exc):
                raise type(exc)(safe_msg) from None
            raise

        self.calls_succeeded += 1
        prompt_canonical = json.dumps(
            {"question_id": question_id, "instructions": instructions, "criteria": dict(criteria)},
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )
        raw_canonical = json.dumps(raw_body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        prov = ResponseProvenance(
            source_kind=source_kind,
            provider="sarvam-ai",
            model_id=decision.model,
            request_id=raw_body.get("request_id") if isinstance(raw_body, dict) else None,
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
            input_tokens=decision.usage.input_tokens,
            output_tokens=decision.usage.output_tokens,
            latency_s=latency_s,
            raw_response_sha256=sha256_text(raw_canonical),
            prompt_sha256=sha256_text(prompt_canonical),
            transcript_provenance=transcript_provenance,
            document_provenance=document_provenance,
            translation_provenance=translation_provenance,
        )
        return from_validated_choice_decision(
            decision,
            record_id=record_id,
            language=language,
            taxonomy_id=taxonomy_id,
            provenance=prov,
            gold_label=gold_label,
            partition=partition,
            is_translated_input=is_translated_input,
        )
