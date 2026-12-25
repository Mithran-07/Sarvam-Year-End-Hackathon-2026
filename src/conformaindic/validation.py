"""Strict validation for Sarvam Prism `choice` responses from POST /v2/systemone."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Sequence

MIN_CHOICE_OPTIONS = 2
MAX_CHOICE_OPTIONS = 255


class PrismValidationError(ValueError):
    """Raised when a Sarvam Prism Decisions API response fails contract checks."""


@dataclass(frozen=True)
class UsageInfo:
    """Validated token usage metadata returned by POST /v2/systemone."""

    input_tokens: int
    output_tokens: int


@dataclass(frozen=True)
class ValidatedChoiceDecision:
    """Validated `choice` decision preserving raw probability vs rescaled confidence."""

    model: str
    question_id: str
    winner: str
    top_probability: float
    confidence: float
    expected_confidence: float
    confidence_discrepancy: float
    probabilities: dict[str, float]
    probability_sum: float
    sum_residual: float
    usage: UsageInfo


def _is_finite_real(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_choice_response(
    response: Any,
    question_id: str,
    expected_options: Sequence[str],
    *,
    expected_model: str = "sarvam-prism",
    sum_tolerance: float = 1e-3,
    tie_tolerance: float = 1e-9,
    confidence_tolerance: float = 1e-2,
) -> ValidatedChoiceDecision:
    """Validate and extract normalized probabilities, winner, confidence, and usage.

    The API's `confidence` field is the rescaled decisiveness
    `(p_top - 1/K) / (1 - 1/K)` for `K` options, NOT `probabilities[choice]`.
    Both values are validated and exposed as separate fields.
    """
    if not isinstance(question_id, str) or not question_id.strip():
        raise PrismValidationError("question_id must be a non-empty string.")

    option_list = list(expected_options)
    if not (MIN_CHOICE_OPTIONS <= len(option_list) <= MAX_CHOICE_OPTIONS):
        raise PrismValidationError(
            f"expected_options must contain {MIN_CHOICE_OPTIONS}..{MAX_CHOICE_OPTIONS} options; "
            f"got {len(option_list)}."
        )
    if any(not isinstance(opt, str) or not opt for opt in option_list):
        raise PrismValidationError("All expected_options must be non-empty strings.")
    expected_set = set(option_list)
    if len(expected_set) != len(option_list):
        raise PrismValidationError("expected_options must not contain duplicates.")

    if not isinstance(response, dict):
        raise PrismValidationError("Response payload must be a JSON object.")

    model = response.get("model")
    if model != expected_model:
        raise PrismValidationError(
            f"Unexpected model {model!r}; expected {expected_model!r}."
        )

    answers = response.get("answers")
    if not isinstance(answers, dict) or question_id not in answers:
        raise PrismValidationError(f"Response missing answers[{question_id!r}].")

    answer = answers[question_id]
    if not isinstance(answer, dict):
        raise PrismValidationError(f"answers[{question_id!r}] must be an object.")
    if answer.get("type") != "choice":
        raise PrismValidationError(
            f"answers[{question_id!r}].type must be 'choice'; got {answer.get('type')!r}."
        )

    raw_probs = answer.get("probabilities")
    if not isinstance(raw_probs, dict):
        raise PrismValidationError(
            f"answers[{question_id!r}].probabilities must be an object."
        )

    actual_keys = set(raw_probs.keys())
    if actual_keys != expected_set:
        missing = sorted(expected_set - actual_keys)
        extra = sorted(str(k) for k in (actual_keys - expected_set))
        raise PrismValidationError(
            f"Option key mismatch: missing={missing}, extra={extra}."
        )

    raw_float_probs: dict[str, float] = {}
    for opt in option_list:
        val = raw_probs[opt]
        if not _is_finite_real(val):
            raise PrismValidationError(
                f"Probability for option {opt!r} must be a finite real number (got {val!r})."
            )
        fval = float(val)
        if fval < 0.0 or fval > 1.0:
            raise PrismValidationError(
                f"Probability for option {opt!r} out of [0, 1]: {fval!r}."
            )
        raw_float_probs[opt] = fval

    total = math.fsum(raw_float_probs.values())
    residual = abs(total - 1.0)
    if total <= 0.0 or residual > sum_tolerance:
        raise PrismValidationError(
            f"Probabilities must sum to 1 within {sum_tolerance}; got {total:.6f} "
            f"(residual {residual:.6f})."
        )

    winner = answer.get("choice")
    if not isinstance(winner, str) or winner not in raw_float_probs:
        raise PrismValidationError(
            f"choice winner {winner!r} is missing from option probabilities."
        )
    max_raw_prob = max(raw_float_probs.values())
    if raw_float_probs[winner] + tie_tolerance < max_raw_prob:
        raise PrismValidationError(
            f"Inconsistent winner {winner!r}: p={raw_float_probs[winner]:.6f} "
            f"< max_p={max_raw_prob:.6f}."
        )

    norm_probs = {opt: raw_float_probs[opt] / total for opt in option_list}
    top_probability = norm_probs[winner]

    raw_confidence = answer.get("confidence")
    if not _is_finite_real(raw_confidence):
        raise PrismValidationError(
            f"confidence field must be a finite real number; got {raw_confidence!r}."
        )
    confidence = float(raw_confidence)
    if confidence < 0.0 or confidence > 1.0:
        raise PrismValidationError(
            f"confidence field out of [0, 1]: {confidence!r}."
        )

    k = len(option_list)
    expected_conf = (top_probability - (1.0 / k)) / (1.0 - (1.0 / k))
    expected_conf = min(1.0, max(0.0, expected_conf))
    confidence_discrepancy = abs(confidence - expected_conf)
    if confidence_discrepancy > confidence_tolerance:
        raise PrismValidationError(
            f"confidence={confidence:.6f} disagrees with rescaled formula "
            f"expected={expected_conf:.6f} (diff={confidence_discrepancy:.6f} > "
            f"tol={confidence_tolerance}). Remember: confidence is NOT probabilities[choice]."
        )

    usage_raw = response.get("usage")
    if not isinstance(usage_raw, dict):
        raise PrismValidationError("Response missing usage object.")
    input_tokens = usage_raw.get("input_tokens")
    output_tokens = usage_raw.get("output_tokens")
    if not _is_strict_int(input_tokens) or input_tokens <= 0:
        raise PrismValidationError(
            f"usage.input_tokens must be a positive integer; got {input_tokens!r}."
        )
    if not _is_strict_int(output_tokens) or output_tokens != 0:
        raise PrismValidationError(
            f"usage.output_tokens must be integer 0 for sarvam-prism; got {output_tokens!r}."
        )

    return ValidatedChoiceDecision(
        model=model,
        question_id=question_id,
        winner=winner,
        top_probability=top_probability,
        confidence=confidence,
        expected_confidence=expected_conf,
        confidence_discrepancy=confidence_discrepancy,
        probabilities=norm_probs,
        probability_sum=total,
        sum_residual=residual,
        usage=UsageInfo(input_tokens=input_tokens, output_tokens=output_tokens),
    )
