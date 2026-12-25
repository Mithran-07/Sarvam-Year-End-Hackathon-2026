"""Uncertainty metrics and uncertified preliminary review baseline (Day 1 only)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal, Mapping

from conformaindic.validation import ValidatedChoiceDecision

BASELINE_LABEL = "UNCERTIFIED_PRELIMINARY_BASELINE"
BASELINE_DISCLAIMER = (
    "Preliminary uncertified heuristic baseline (Day 1 only). Uses raw top-option "
    "probability p_top = probabilities[choice], NOT the rescaled confidence field. "
    "Confers NO selective-risk certification and NO conformal coverage guarantee."
)

Recommendation = Literal["AUTO_ROUTE_CANDIDATE", "RECOMMEND_HUMAN_REVIEW"]


def _validate_distribution(
    probabilities: Mapping[str, float],
    *,
    sum_tolerance: float = 1e-3,
) -> list[float]:
    if not isinstance(probabilities, Mapping) or len(probabilities) < 2:
        raise ValueError("probabilities must be a mapping with at least 2 options.")
    values: list[float] = []
    for key, val in probabilities.items():
        if (
            not isinstance(val, (int, float))
            or isinstance(val, bool)
            or not math.isfinite(val)
        ):
            raise ValueError(f"Probability for {key!r} must be a finite real number.")
        fval = float(val)
        if fval < 0.0 or fval > 1.0:
            raise ValueError(f"Probability for {key!r} out of [0, 1]: {fval!r}.")
        values.append(fval)
    total = math.fsum(values)
    if abs(total - 1.0) > sum_tolerance:
        raise ValueError(f"Probabilities must sum to 1 within {sum_tolerance}; got {total:.6f}.")
    return values


def predictive_entropy(probabilities: Mapping[str, float]) -> float:
    """Compute Shannon predictive entropy in nats using the convention 0 log 0 = 0."""
    values = _validate_distribution(probabilities)
    entropy = -math.fsum(p * math.log(p) for p in values if p > 0.0)
    return 0.0 if entropy == 0.0 else entropy


def normalized_entropy(probabilities: Mapping[str, float]) -> float:
    """Compute Shannon entropy normalized by log(K), clamped to [0, 1]."""
    values = _validate_distribution(probabilities)
    max_h = math.log(len(values))
    entropy = -math.fsum(p * math.log(p) for p in values if p > 0.0)
    ratio = entropy / max_h
    return min(1.0, max(0.0, 0.0 if ratio == 0.0 else ratio))


def top_two_margin(probabilities: Mapping[str, float]) -> float:
    """Compute margin p_(1) - p_(2) between the two highest option probabilities."""
    values = sorted(_validate_distribution(probabilities), reverse=True)
    return values[0] - values[1]


@dataclass(frozen=True)
class PreliminaryReviewAssessment:
    """Uncertified Day 1 threshold-based review recommendation."""

    label: str
    disclaimer: str
    threshold_on_top_probability: float
    top_probability: float
    separate_confidence_field: float
    predictive_entropy_nats: float
    normalized_entropy: float
    top_two_margin: float
    recommendation: Recommendation
    reason: str
    certified: bool = False


def assess_preliminary_review(
    decision: ValidatedChoiceDecision,
    *,
    probability_threshold: float = 0.90,
) -> PreliminaryReviewAssessment:
    """Produce an UNCERTIFIED preliminary review recommendation from a validated choice.

    Gating compares `decision.top_probability` (`probabilities[choice]`) against
    `probability_threshold`. It explicitly does NOT gate on the API's rescaled
    `confidence` field.
    """
    if (
        not isinstance(probability_threshold, (int, float))
        or isinstance(probability_threshold, bool)
        or not math.isfinite(probability_threshold)
        or not (0.0 <= float(probability_threshold) <= 1.0)
    ):
        raise ValueError("probability_threshold must be a finite number in [0, 1].")

    threshold = float(probability_threshold)
    h_nats = predictive_entropy(decision.probabilities)
    h_norm = normalized_entropy(decision.probabilities)
    margin = top_two_margin(decision.probabilities)

    if decision.top_probability >= threshold:
        recommendation: Recommendation = "AUTO_ROUTE_CANDIDATE"
        reason = (
            f"p_top={decision.top_probability:.4f} >= threshold={threshold:.2f} "
            f"(separate confidence={decision.confidence:.4f}; uncertified baseline only)."
        )
    else:
        recommendation = "RECOMMEND_HUMAN_REVIEW"
        reason = (
            f"p_top={decision.top_probability:.4f} < threshold={threshold:.2f} "
            f"(separate confidence={decision.confidence:.4f}; uncertified baseline only)."
        )

    return PreliminaryReviewAssessment(
        label=BASELINE_LABEL,
        disclaimer=BASELINE_DISCLAIMER,
        threshold_on_top_probability=threshold,
        top_probability=decision.top_probability,
        separate_confidence_field=decision.confidence,
        predictive_entropy_nats=h_nats,
        normalized_entropy=h_norm,
        top_two_margin=margin,
        recommendation=recommendation,
        reason=reason,
        certified=False,
    )
