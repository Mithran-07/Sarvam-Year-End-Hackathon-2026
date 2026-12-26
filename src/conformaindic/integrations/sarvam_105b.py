"""Product 2: Sarvam 105B advisory explanation adapter (`POST /v2/chat/completions`).

Advisory explanations reference the version-bound `StatisticalDecisionContract`
and must NEVER override the statistical decision outcome or fabricate guarantees.
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass
from typing import Any

import httpx

from conformaindic.governance.contracts import (
    DecisionOutcome,
    DecisionResult,
    StatisticalDecisionContract,
)
from conformaindic.integrations.common import (
    DEFAULT_API_BASE_URL,
    SarvamBudgetCapError,
    SarvamIntegrationError,
    SarvamValidationError,
    enforce_live_gate,
    raise_for_sarvam_status,
    resolve_api_key,
    scrub_secret,
    validate_sarvam_base_url,
)

CHAT_COMPLETIONS_PATH = "/v2/chat/completions"
DEFAULT_MODEL = "sarvam-105b"
ALLOWED_REASONING_EFFORTS: tuple[str, ...] = ("none", "low", "medium", "high")
INR_PER_1M_INPUT = 10.0
INR_PER_1M_OUTPUT = 25.0

_FORBIDDEN_GUARANTEE_PATTERNS = (
    re.compile(r"\b100%\s*(accurate|guaranteed|safe|certified)\b", re.IGNORECASE),
    re.compile(r"\bproduction[- ]certified\b", re.IGNORECASE),
    re.compile(r"\bconformal risk control\b", re.IGNORECASE),
    re.compile(r"\bguaranteed\s+(<=?|under|below)\s*5%", re.IGNORECASE),
)

_OVERRIDE_PATTERNS = {
    DecisionOutcome.REVIEW: re.compile(
        r"(\b(?<!not\s)(?<!never\s)override.{0,20}(accept|auto[- ]route)"
        r"|\bsafe\s+to\s+auto[- ]execute\b"
        r"|\b(change|flip|upgrade|promote|reclassify)\b.{0,25}\b(to\s+)?accept\b"
        r"|\b(decision|outcome|verdict)\s+(is|should\s+be|:)\s*accept\b)",
        re.IGNORECASE,
    ),
    DecisionOutcome.ABSTAIN: re.compile(
        r"(\b(?<!not\s)(?<!never\s)override.{0,20}(accept|auto[- ]route)"
        r"|\bsafe\s+to\s+auto[- ]execute\b"
        r"|\b(change|flip|upgrade|promote|reclassify)\b.{0,25}\b(to\s+)?accept\b"
        r"|\b(decision|outcome|verdict)\s+(is|should\s+be|:)\s*accept\b)",
        re.IGNORECASE,
    ),
}


@dataclass(frozen=True)
class ExplanationRequest:
    utterance_excerpt: str
    language_code: str
    decision: DecisionResult
    contract: StatisticalDecisionContract
    max_tokens: int = 512
    # Explicitly send "none" by default: live sarvam-105b treated JSON null as omitted (thinking ON).
    reasoning_effort: str | None = "none"

    def __post_init__(self) -> None:
        if not isinstance(self.utterance_excerpt, str) or len(self.utterance_excerpt) > 1000:
            raise SarvamValidationError("utterance_excerpt must be a string <= 1000 chars.")
        if not (16 <= self.max_tokens <= 512):
            raise SarvamValidationError("max_tokens must be in 16..512.")
        if self.reasoning_effort is not None and (
            not isinstance(self.reasoning_effort, str)
            or self.reasoning_effort not in ALLOWED_REASONING_EFFORTS
        ):
            raise SarvamValidationError(
                f"reasoning_effort must be None or one of {ALLOWED_REASONING_EFFORTS}; "
                f"got {self.reasoning_effort!r}."
            )


@dataclass(frozen=True)
class AdvisoryExplanation:
    model: str
    text: str
    language_code: str
    contract_version: str
    bound_outcome: str
    bound_reason_codes: tuple[str, ...]
    prompt_tokens: int
    completion_tokens: int
    estimated_inr: float
    latency_s: float
    request_id: str | None
    guardrail_flags: tuple[str, ...]
    never_overrides_verdict: bool = True
    evidence_source_kind: str = "offline_fixture"
    finish_reason: str | None = None
    reasoning_content_present: bool = False

    def __post_init__(self) -> None:
        if self.never_overrides_verdict is not True:
            raise SarvamValidationError(
                "AdvisoryExplanation must enforce never_overrides_verdict=True."
            )
        if self.evidence_source_kind not in ("offline_fixture", "live_api"):
            raise SarvamValidationError(
                f"Invalid evidence source_kind: {self.evidence_source_kind!r}."
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "model": self.model,
            "text": self.text,
            "language_code": self.language_code,
            "contract_version": self.contract_version,
            "bound_outcome": self.bound_outcome,
            "bound_reason_codes": list(self.bound_reason_codes),
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "estimated_inr": self.estimated_inr,
            "latency_s": self.latency_s,
            "request_id": self.request_id,
            "guardrail_flags": list(self.guardrail_flags),
            "never_overrides_verdict": self.never_overrides_verdict,
            "evidence_source_kind": self.evidence_source_kind,
            "finish_reason": self.finish_reason,
            "reasoning_content_present": self.reasoning_content_present,
        }


def validate_advisory_text(
    text: str,
    *,
    decision: DecisionResult,
    contract: StatisticalDecisionContract,
) -> tuple[str, ...]:
    """Return guardrail flag codes if explanation omits contract refs or overclaims."""
    flags: list[str] = []
    if contract.contract_version not in text and "contract" not in text.lower():
        flags.append("MISSING_CONTRACT_REFERENCE")
    if decision.outcome.value not in text.upper():
        flags.append("MISSING_BOUND_OUTCOME_REFERENCE")
    for pat in _FORBIDDEN_GUARANTEE_PATTERNS:
        if pat.search(text):
            flags.append("PROHIBITED_GUARANTEE_CLAIM")
            break
    override_pat = _OVERRIDE_PATTERNS.get(decision.outcome)
    if override_pat and override_pat.search(text):
        flags.append("ATTEMPTED_VERDICT_OVERRIDE")
    return tuple(flags)


def _extract_usage_accounting(
    body: Any,
    *,
    http_status: int | None = None,
    api_key: str | None = None,
) -> dict[str, Any]:
    """Extract sanitized token-usage accounting before raising validation errors.

    Returns ``usage_accounting_status='UNKNOWN'`` and ``estimated_inr=None`` when
    usage is missing or invalid (never silently defaulting unknown cost to zero).
    """
    finish_reason: str | None = None
    reasoning_present = False
    req_id: str | None = None
    p_tok: int | None = None
    c_tok: int | None = None
    est_inr: float | None = None
    usage_status = "UNKNOWN"

    if isinstance(body, dict):
        choices = body.get("choices")
        if isinstance(choices, list) and choices and isinstance(choices[0], dict):
            first = choices[0]
            fr_raw = first.get("finish_reason")
            if isinstance(fr_raw, str):
                finish_reason = fr_raw
            msg = first.get("message")
            if isinstance(msg, dict):
                r_raw = msg.get("reasoning_content")
                reasoning_present = isinstance(r_raw, str) and bool(r_raw.strip())
        rid_raw = body.get("id")
        if isinstance(rid_raw, str):
            req_id = scrub_secret(rid_raw, api_key)
        usage = body.get("usage")
        if isinstance(usage, dict):
            raw_p = usage.get("prompt_tokens")
            raw_c = usage.get("completion_tokens")
            valid_p = isinstance(raw_p, int) and not isinstance(raw_p, bool) and raw_p >= 0
            valid_c = isinstance(raw_c, int) and not isinstance(raw_c, bool) and raw_c >= 0
            if valid_p and valid_c:
                p_tok = raw_p
                c_tok = raw_c
                est_inr = (p_tok * INR_PER_1M_INPUT + c_tok * INR_PER_1M_OUTPUT) / 1_000_000.0
                usage_status = "MEASURED"

    return {
        "usage_accounting_status": usage_status,
        "http_status": http_status,
        "prompt_tokens": p_tok,
        "completion_tokens": c_tok,
        "estimated_inr": est_inr,
        "finish_reason": finish_reason,
        "reasoning_content_present": reasoning_present,
        "request_id": req_id,
    }


def _raise_validation_with_usage(
    message: str,
    *,
    http_status: int | None,
    rejected_usage: dict[str, Any],
) -> None:
    err = SarvamValidationError(message)
    err.status_code = http_status  # type: ignore[attr-defined]
    err.rejected_usage = dict(rejected_usage)  # type: ignore[attr-defined]
    raise err


def parse_chat_explanation_response(
    body: Any,
    *,
    expected_model: str,
    request: ExplanationRequest,
    latency_s: float,
    source_kind: str = "offline_fixture",
    http_status: int | None = None,
    api_key: str | None = None,
) -> AdvisoryExplanation:
    usage_meta = _extract_usage_accounting(body, http_status=http_status, api_key=api_key)
    if source_kind not in ("offline_fixture", "live_api"):
        _raise_validation_with_usage(
            f"Invalid evidence source_kind: {source_kind!r}.",
            http_status=http_status,
            rejected_usage=usage_meta,
        )
    if not isinstance(body, dict):
        _raise_validation_with_usage(
            "Sarvam 105B response must be a JSON object.",
            http_status=http_status,
            rejected_usage=usage_meta,
        )
    choices = body.get("choices")
    if not isinstance(choices, list) or not choices:
        _raise_validation_with_usage(
            "Sarvam 105B response missing non-empty choices list.",
            http_status=http_status,
            rejected_usage=usage_meta,
        )
    first = choices[0]
    finish_reason = usage_meta["finish_reason"]
    reasoning_present = bool(usage_meta["reasoning_content_present"])
    msg = first.get("message") if isinstance(first, dict) else None
    content = msg.get("content") if isinstance(msg, dict) else None
    if not isinstance(content, str) or not content.strip():
        _raise_validation_with_usage(
            "Sarvam 105B choice[0].message.content must be non-empty string "
            f"(finish_reason={finish_reason!r}, reasoning_content_present={reasoning_present}).",
            http_status=http_status,
            rejected_usage=usage_meta,
        )
    # Fail closed on truncated responses even when content is non-empty.
    if finish_reason is not None and finish_reason.strip().lower() == "length":
        _raise_validation_with_usage(
            "Sarvam 105B response truncated "
            f"(finish_reason='length', reasoning_content_present={reasoning_present}).",
            http_status=http_status,
            rejected_usage=usage_meta,
        )

    usage = body.get("usage")
    if not isinstance(usage, dict):
        _raise_validation_with_usage(
            "Sarvam 105B response missing usage object.",
            http_status=http_status,
            rejected_usage=usage_meta,
        )
    p_tok = usage.get("prompt_tokens")
    c_tok = usage.get("completion_tokens")
    if isinstance(p_tok, bool) or not isinstance(p_tok, int) or p_tok < 0:
        _raise_validation_with_usage(
            f"Invalid prompt_tokens: {p_tok!r}.",
            http_status=http_status,
            rejected_usage=usage_meta,
        )
    if isinstance(c_tok, bool) or not isinstance(c_tok, int) or c_tok < 0:
        _raise_validation_with_usage(
            f"Invalid completion_tokens: {c_tok!r}.",
            http_status=http_status,
            rejected_usage=usage_meta,
        )

    flags = validate_advisory_text(
        content, decision=request.decision, contract=request.contract
    )
    if "ATTEMPTED_VERDICT_OVERRIDE" in flags or "PROHIBITED_GUARANTEE_CLAIM" in flags:
        _raise_validation_with_usage(
            f"Advisory explanation rejected by safety guardrail: {list(flags)}.",
            http_status=http_status,
            rejected_usage=usage_meta,
        )

    est_inr = float(usage_meta["estimated_inr"])
    model_name = body.get("model") if isinstance(body.get("model"), str) else expected_model
    req_id = usage_meta["request_id"]

    return AdvisoryExplanation(
        model=model_name,
        text=content.strip(),
        language_code=request.language_code,
        contract_version=request.contract.contract_version,
        bound_outcome=request.decision.outcome.value,
        bound_reason_codes=request.decision.reason_codes,
        prompt_tokens=p_tok,
        completion_tokens=c_tok,
        estimated_inr=est_inr,
        latency_s=latency_s,
        request_id=req_id,
        guardrail_flags=flags,
        never_overrides_verdict=True,
        evidence_source_kind=source_kind,
        finish_reason=finish_reason,
        reasoning_content_present=reasoning_present,
    )


class Sarvam105BAdapter:
    """Bounded adapter for Sarvam 105B advisory explanations."""

    product_id = "sarvam-105b"
    endpoint = CHAT_COMPLETIONS_PATH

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
            f"Sarvam105BAdapter(model={self.model!r}, api_key=<{key_state}>, "
            f"allow_live={self.allow_live}, calls_attempted={self.calls_attempted}/{self.max_calls})"
        )

    def build_payload(self, req: ExplanationRequest) -> dict[str, Any]:
        sys_prompt = (
            "You are an advisory reliability explainer for ConformaIndic. "
            "Write 2 to 3 concise plain-language sentences explaining why the bound outcome was chosen. "
            "Always cite the exact contract_version and bound outcome verbatim. "
            "State clearly that this is uncertified exploratory statistical screening requiring human confirmation "
            "and that external actions remain blocked. "
            "Do not suggest changing or overriding the outcome, and do not mention certification percentages, "
            "error-rate guarantees, or absolute accuracy claims even in disclaimers."
        )
        user_payload = json.dumps(
            {
                "language_code": req.language_code,
                "contract_version": req.contract.contract_version,
                "bound_outcome": req.decision.outcome.value,
                "recommended_label": req.decision.recommended_label,
                "top_probability": req.decision.top_probability,
                "prediction_set": list(req.decision.prediction_set),
                "reason_codes": list(req.decision.reason_codes),
                "utterance_excerpt": req.utterance_excerpt,
            },
            ensure_ascii=False,
        )
        return {
            "model": self.model,
            "messages": [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": user_payload},
            ],
            "max_tokens": req.max_tokens,
            "temperature": 0.2,
            # Emit key explicitly: omitting `reasoning_effort` or sending null enables thinking on live sarvam-105b.
            "reasoning_effort": req.reasoning_effort,
        }

    def explain(self, req: ExplanationRequest) -> AdvisoryExplanation:
        source_kind = enforce_live_gate(
            product_name="Sarvam 105B",
            allow_live=self.allow_live,
            http_client=self._http_client,
            api_key=self._api_key,
        )
        if self.calls_attempted >= self.max_calls:
            raise SarvamBudgetCapError(
                f"Sarvam 105B call cap reached ({self.calls_attempted}/{self.max_calls})."
            )
        payload = self.build_payload(req)
        url = f"{self.base_url}{CHAT_COMPLETIONS_PATH}"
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
                scrub_secret(f"Sarvam 105B transport error: {exc}", self._api_key)
            ) from None
        latency_s = time.monotonic() - t0
        raise_for_sarvam_status(resp, product_name="Sarvam 105B", api_key=self._api_key)
        try:
            body = resp.json()
        except ValueError as exc:
            _raise_validation_with_usage(
                scrub_secret(f"Sarvam 105B invalid JSON response: {exc}", self._api_key),
                http_status=resp.status_code,
                rejected_usage={
                    "usage_accounting_status": "UNKNOWN",
                    "http_status": resp.status_code,
                    "prompt_tokens": None,
                    "completion_tokens": None,
                    "estimated_inr": None,
                    "finish_reason": None,
                    "reasoning_content_present": False,
                    "request_id": None,
                },
            )
        parsed = parse_chat_explanation_response(
            body,
            expected_model=self.model,
            request=req,
            latency_s=latency_s,
            source_kind=source_kind,
            http_status=resp.status_code,
            api_key=self._api_key,
        )
        self.calls_succeeded += 1
        return parsed
