"""Product 3: Token Factory secondary-model comparison adapter (`clef`, optional `glm5.3-flash`).

Hackathon separate scoring eligibility for Token Factory vs Sarvam Prism / 105B is
explicitly flagged as UNVERIFIED_REQUIRES_ORGANIZER_CONFIRMATION.
Model disagreement is strictly an investigation signal — NOT proof of correctness or error.
"""

from __future__ import annotations

import json
import math
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Mapping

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
from conformaindic.prism_client import DECISIONS_PATH, build_choice_request
from conformaindic.science.probability import (
    ProbabilityRecord,
    ResponseProvenance,
    from_validated_choice_decision,
)
from conformaindic.validation import PrismValidationError, validate_choice_response

DEFAULT_DECISION_MODEL = "clef"
CLEF_INR_PER_1M_INPUT = 20.0
DISAGREEMENT_SIGNAL_NOTE = (
    "Model disagreement is an investigation signal ONLY, not proof of correctness or error."
)
ELIGIBILITY_STATUS = "UNVERIFIED_REQUIRES_ORGANIZER_CONFIRMATION"


@dataclass(frozen=True)
class ModelComparisonSignal:
    primary_model: str
    secondary_model: str
    primary_winner: str
    secondary_winner: str
    winner_agreement: bool
    primary_top_probability: float
    secondary_top_probability: float
    top_probability_delta: float
    total_variation_distance: float
    jensen_shannon_divergence: float
    investigation_recommended: bool
    note: str = DISAGREEMENT_SIGNAL_NOTE
    eligibility_status: str = ELIGIBILITY_STATUS

    def to_dict(self) -> dict[str, Any]:
        return {
            "primary_model": self.primary_model,
            "secondary_model": self.secondary_model,
            "primary_winner": self.primary_winner,
            "secondary_winner": self.secondary_winner,
            "winner_agreement": self.winner_agreement,
            "primary_top_probability": self.primary_top_probability,
            "secondary_top_probability": self.secondary_top_probability,
            "top_probability_delta": self.top_probability_delta,
            "total_variation_distance": self.total_variation_distance,
            "jensen_shannon_divergence": self.jensen_shannon_divergence,
            "investigation_recommended": self.investigation_recommended,
            "note": self.note,
            "eligibility_status": self.eligibility_status,
        }


def _kl_div(p: list[float], m: list[float]) -> float:
    return math.fsum(pi * math.log(pi / mi) for pi, mi in zip(p, m) if pi > 0.0 and mi > 0.0)


def compare_primary_and_secondary(
    primary: ProbabilityRecord,
    secondary: ProbabilityRecord,
    *,
    tvd_alert_threshold: float = 0.20,
) -> ModelComparisonSignal:
    """Compare two validated probability records over identical taxonomies."""
    if primary.taxonomy_id != secondary.taxonomy_id:
        raise SarvamValidationError(
            f"Cannot compare records across taxonomies: {primary.taxonomy_id!r} vs {secondary.taxonomy_id!r}."
        )
    if set(primary.expected_options) != set(secondary.expected_options):
        raise SarvamValidationError("Cannot compare records with mismatched option sets.")

    options = primary.expected_options
    p = [primary.probabilities[o] for o in options]
    q = [secondary.probabilities[o] for o in options]
    m = [0.5 * (pi + qi) for pi, qi in zip(p, q)]

    tvd = 0.5 * math.fsum(abs(pi - qi) for pi, qi in zip(p, q))
    jsd = max(0.0, 0.5 * _kl_div(p, m) + 0.5 * _kl_div(q, m))
    agree = primary.top_label == secondary.top_label
    investigate = (not agree) or (tvd >= tvd_alert_threshold)

    return ModelComparisonSignal(
        primary_model=primary.provenance.model_id,
        secondary_model=secondary.provenance.model_id,
        primary_winner=primary.top_label,
        secondary_winner=secondary.top_label,
        winner_agreement=agree,
        primary_top_probability=primary.top_probability,
        secondary_top_probability=secondary.top_probability,
        top_probability_delta=abs(primary.top_probability - secondary.top_probability),
        total_variation_distance=tvd,
        jensen_shannon_divergence=jsd,
        investigation_recommended=investigate,
    )


class TokenFactoryComparisonAdapter:
    """Secondary decision-model adapter on Sarvam Token Factory (`clef`)."""

    product_id = "token-factory"
    endpoint = DECISIONS_PATH

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = DEFAULT_API_BASE_URL,
        model: str = DEFAULT_DECISION_MODEL,
        max_calls: int = 2,
        timeout_s: float = 60.0,
        allow_live: bool = False,
        http_client: httpx.Client | None = None,
    ) -> None:
        if model not in ("clef", "glm5.3-flash"):
            raise SarvamValidationError(
                f"Unsupported secondary comparison model {model!r}; expected 'clef' or 'glm5.3-flash'."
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
            f"TokenFactoryComparisonAdapter(model={self.model!r}, api_key=<{key_state}>, "
            f"allow_live={self.allow_live}, calls_attempted={self.calls_attempted}/{self.max_calls})"
        )

    def classify_secondary(
        self,
        state: str | dict[str, Any] | list[Any],
        *,
        record_id: str,
        language: str,
        taxonomy_id: str,
        question_id: str,
        criteria: Mapping[str, str],
        instructions: str | None = None,
    ) -> ProbabilityRecord:
        if self.model != "clef":
            raise SarvamValidationError(
                "Direct probability vector comparison is implemented for decision model 'clef' on /v2/systemone."
            )
        source_kind = enforce_live_gate(
            product_name=f"Token Factory ({self.model})",
            allow_live=self.allow_live,
            http_client=self._http_client,
            api_key=self._api_key,
        )
        if self.calls_attempted >= self.max_calls:
            raise SarvamBudgetCapError(
                f"Token Factory call cap reached ({self.calls_attempted}/{self.max_calls})."
            )

        payload = build_choice_request(
            state,
            question_id=question_id,
            criteria=criteria,
            instructions=instructions,
            model=self.model,
        )
        url = f"{self.base_url}{DECISIONS_PATH}"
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
                scrub_secret(f"Token Factory transport error: {exc}", self._api_key)
            ) from None
        latency_s = time.monotonic() - t0
        raise_for_sarvam_status(resp, product_name="Token Factory", api_key=self._api_key)
        try:
            raw_body = resp.json()
        except ValueError as exc:
            raise SarvamValidationError(
                scrub_secret(f"Token Factory invalid JSON: {exc}", self._api_key)
            ) from None

        try:
            decision = validate_choice_response(
                raw_body,
                question_id=question_id,
                expected_options=list(criteria.keys()),
                expected_model=self.model,
            )
        except PrismValidationError as exc:
            raise SarvamValidationError(scrub_secret(str(exc), self._api_key)) from None

        self.calls_succeeded += 1
        prov = ResponseProvenance(
            source_kind=source_kind,
            provider="sarvam-token-factory",
            model_id=decision.model,
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
            input_tokens=decision.usage.input_tokens,
            output_tokens=decision.usage.output_tokens,
            latency_s=latency_s,
            raw_response_sha256=sha256_text(
                json.dumps(raw_body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
            ),
        )
        return from_validated_choice_decision(
            decision,
            record_id=record_id,
            language=language,
            taxonomy_id=taxonomy_id,
            provenance=prov,
        )
