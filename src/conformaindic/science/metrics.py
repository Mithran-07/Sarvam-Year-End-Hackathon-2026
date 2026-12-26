"""Evaluation metrics, evidence tags, risk-coverage curves, and paired bootstrap CIs."""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping, Sequence

import numpy as np

from conformaindic.science.probability import ProbabilityRecord

PROB_CLIP_EPS = 1e-12


class EvidenceTag(str, Enum):
    """Explicit separation of evidence provenance tiers."""

    SYNTHETIC = "SYNTHETIC"
    OFFLINE_FIXTURE = "OFFLINE_FIXTURE"
    CACHED_LIVE = "CACHED_LIVE"
    LIVE_API = "LIVE_API"
    HELD_OUT_EVAL = "HELD_OUT_EVAL"


def _require_labeled(records: Sequence[ProbabilityRecord]) -> list[ProbabilityRecord]:
    if not records:
        raise ValueError("records must be non-empty.")
    missing = [r.record_id for r in records if r.gold_label is None]
    if missing:
        raise ValueError(f"All records must carry gold_label; missing on {missing[:5]}.")
    return list(records)


def compute_accuracy(records: Sequence[ProbabilityRecord]) -> float:
    labeled = _require_labeled(records)
    correct = sum(1 for r in labeled if r.top_label == r.gold_label)
    return correct / len(labeled)


def compute_brier_score(records: Sequence[ProbabilityRecord]) -> float:
    """Multiclass Brier score: mean sum_k (p_k - y_k)^2."""
    labeled = _require_labeled(records)
    total = 0.0
    for r in labeled:
        gold = r.gold_label
        total += math.fsum(
            (r.probabilities[opt] - (1.0 if opt == gold else 0.0)) ** 2
            for opt in r.expected_options
        )
    return total / len(labeled)


def compute_nll(
    records: Sequence[ProbabilityRecord],
    *,
    clip_eps: float = PROB_CLIP_EPS,
) -> tuple[float, int]:
    """Mean negative log-likelihood with explicit clipping count for near-zero probabilities."""
    labeled = _require_labeled(records)
    if clip_eps <= 0.0 or not math.isfinite(clip_eps):
        raise ValueError("clip_eps must be a positive finite float.")
    clipped = 0
    losses: list[float] = []
    for r in labeled:
        assert r.gold_label is not None
        p_true = r.probabilities[r.gold_label]
        if p_true <= clip_eps:
            clipped += 1
            p_true = clip_eps
        losses.append(-math.log(p_true))
    return math.fsum(losses) / len(losses), clipped


def compute_ece(
    records: Sequence[ProbabilityRecord],
    *,
    num_bins: int = 10,
    strategy: str = "equal_mass",
) -> float:
    """Expected Calibration Error (default: 10 equal-mass bins per frozen spec §6)."""
    labeled = _require_labeled(records)
    if num_bins < 1:
        raise ValueError("num_bins must be >= 1.")
    if strategy not in ("equal_mass", "equal_width"):
        raise ValueError(f"Unsupported ECE strategy: {strategy!r}.")

    confidences = np.array([r.top_probability for r in labeled], dtype=np.float64)
    correctness = np.array([1.0 if r.top_label == r.gold_label else 0.0 for r in labeled], dtype=np.float64)
    n = len(labeled)

    if strategy == "equal_mass":
        order = np.argsort(confidences, kind="mergesort")
        bins = np.array_split(order, min(num_bins, n))
        ece = 0.0
        for idx in bins:
            if len(idx) == 0:
                continue
            weight = len(idx) / n
            ece += weight * abs(float(correctness[idx].mean()) - float(confidences[idx].mean()))
        return float(ece)

    edges = np.linspace(0.0, 1.0, num_bins + 1)
    ece = 0.0
    for b in range(num_bins):
        if b == num_bins - 1:
            mask = (confidences >= edges[b]) & (confidences <= edges[b + 1])
        else:
            mask = (confidences >= edges[b]) & (confidences < edges[b + 1])
        count = int(mask.sum())
        if count == 0:
            continue
        ece += (count / n) * abs(float(correctness[mask].mean()) - float(confidences[mask].mean()))
    return float(ece)


@dataclass(frozen=True)
class RiskCoveragePoint:
    coverage: float
    selective_risk: float
    threshold: float
    accepted_count: int
    error_count: int


@dataclass(frozen=True)
class RiskCoverageCurve:
    points: tuple[RiskCoveragePoint, ...]
    aurc: float
    total_count: int

    def to_list(self) -> list[dict[str, float | int]]:
        return [
            {
                "coverage": p.coverage,
                "selective_risk": p.selective_risk,
                "threshold": p.threshold,
                "accepted_count": p.accepted_count,
                "error_count": p.error_count,
            }
            for p in self.points
        ]


def compute_risk_coverage_curve(records: Sequence[ProbabilityRecord]) -> RiskCoverageCurve:
    """Compute exact risk-coverage curve (sorted descending by raw p_top) and AURC."""
    labeled = _require_labeled(records)
    n = len(labeled)
    ordered = sorted(labeled, key=lambda r: (-r.top_probability, r.record_id))

    points: list[RiskCoveragePoint] = []
    cum_errors = 0
    for i, rec in enumerate(ordered, start=1):
        if rec.top_label != rec.gold_label:
            cum_errors += 1
        points.append(
            RiskCoveragePoint(
                coverage=i / n,
                selective_risk=cum_errors / i,
                threshold=rec.top_probability,
                accepted_count=i,
                error_count=cum_errors,
            )
        )

    # Exact discrete AURC = mean of selective risks across acceptance counts 1..n.
    aurc = math.fsum(p.selective_risk for p in points) / n
    return RiskCoverageCurve(points=tuple(points), aurc=aurc, total_count=n)


def paired_bootstrap_ci(
    values_a: Sequence[float],
    values_b: Sequence[float],
    *,
    n_resamples: int = 10000,
    alpha: float = 0.05,
    seed: int = 20261229,
    groups: Sequence[str] | None = None,
) -> dict[str, float]:
    """Paired bootstrap CI for `mean(values_a - values_b)` (frozen spec seed master+3)."""
    if len(values_a) != len(values_b) or len(values_a) == 0:
        raise ValueError("values_a and values_b must be non-empty and have equal length.")
    if n_resamples < 100:
        raise ValueError("n_resamples must be >= 100.")
    if not (0.0 < alpha < 1.0):
        raise ValueError("alpha must be in (0, 1).")

    diffs = np.asarray(values_a, dtype=np.float64) - np.asarray(values_b, dtype=np.float64)
    n = len(diffs)
    rng = np.random.default_rng(seed)
    if groups is not None and len(groups) != n:
        raise ValueError("Group count must match paired observations")
    if groups is None or len(set(groups)) == n:
        idx = rng.integers(0, n, size=(n_resamples, n))
        boot_means = diffs[idx].mean(axis=1)
    else:
        _, group_ids = np.unique(groups, return_inverse=True)
        counts = np.bincount(group_ids)
        totals = np.bincount(group_ids, weights=diffs)
        idx = rng.integers(0, len(counts), size=(n_resamples, len(counts)))
        boot_means = totals[idx].sum(axis=1) / counts[idx].sum(axis=1)
    lo = float(np.quantile(boot_means, alpha / 2.0))
    hi = float(np.quantile(boot_means, 1.0 - alpha / 2.0))
    return {
        "mean_diff": float(diffs.mean()),
        "ci_lower": lo,
        "ci_upper": hi,
        "alpha": alpha,
        "n_resamples": float(n_resamples),
    }


def paired_id_bootstrap_ci(
    values_a_by_id: Mapping[str, float],
    values_b_by_id: Mapping[str, float],
    *,
    n_resamples: int = 10000,
    alpha: float = 0.05,
    seed: int = 20261229,
) -> dict[str, float]:
    """Paired bootstrap CI resampling aligned parallel item IDs jointly (LK-10)."""
    ids_a = set(values_a_by_id.keys())
    ids_b = set(values_b_by_id.keys())
    if not ids_a or ids_a != ids_b:
        missing_in_b = sorted(ids_a - ids_b)[:3]
        missing_in_a = sorted(ids_b - ids_a)[:3]
        raise ValueError(
            f"Paired bootstrap requires identical non-empty ID sets "
            f"(missing_in_b={missing_in_b}, missing_in_a={missing_in_a})."
        )
    ordered_ids = sorted(ids_a)
    return paired_bootstrap_ci(
        [float(values_a_by_id[i]) for i in ordered_ids],
        [float(values_b_by_id[i]) for i in ordered_ids],
        n_resamples=n_resamples,
        alpha=alpha,
        seed=seed,
    )


@dataclass(frozen=True)
class EvaluationSummary:
    method_name: str
    evidence_tag: EvidenceTag
    n_total: int
    n_accepted: int
    n_errors_accepted: int
    accuracy: float
    acceptance_coverage: float
    accepted_error: float | None
    brier_score: float
    nll: float
    nll_clipped_count: int
    ece_equal_mass: float
    aurc: float
    conformal_set_coverage: float | None
    mean_prediction_set_size: float | None
    empty_set_rate: float | None
    singleton_set_rate: float | None
    multilabel_set_rate: float | None
    note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "method_name": self.method_name,
            "evidence_tag": self.evidence_tag.value,
            "n_total": self.n_total,
            "n_accepted": self.n_accepted,
            "n_errors_accepted": self.n_errors_accepted,
            "accuracy": self.accuracy,
            "acceptance_coverage": self.acceptance_coverage,
            "accepted_error": self.accepted_error,
            "brier_score": self.brier_score,
            "nll": self.nll,
            "nll_clipped_count": self.nll_clipped_count,
            "ece_equal_mass": self.ece_equal_mass,
            "aurc": self.aurc,
            "conformal_set_coverage": self.conformal_set_coverage,
            "mean_prediction_set_size": self.mean_prediction_set_size,
            "empty_set_rate": self.empty_set_rate,
            "singleton_set_rate": self.singleton_set_rate,
            "multilabel_set_rate": self.multilabel_set_rate,
            "note": self.note,
        }


def evaluate_predictions(
    records: Sequence[ProbabilityRecord],
    accepted_mask: Sequence[bool],
    *,
    prediction_sets: Sequence[Sequence[str]] | None = None,
    evidence_tag: EvidenceTag,
    method_name: str,
    note: str = "",
) -> EvaluationSummary:
    """Compute complete classification, routing, calibration, and conformal set metrics."""
    labeled = _require_labeled(records)
    if len(accepted_mask) != len(labeled):
        raise ValueError("accepted_mask length must match records length.")
    if prediction_sets is not None and len(prediction_sets) != len(labeled):
        raise ValueError("prediction_sets length must match records length.")

    n_total = len(labeled)
    n_accepted = sum(1 for a in accepted_mask if a)
    n_errors_acc = sum(
        1 for r, a in zip(labeled, accepted_mask) if a and r.top_label != r.gold_label
    )
    accepted_error = (n_errors_acc / n_accepted) if n_accepted > 0 else None

    accuracy = compute_accuracy(labeled)
    brier = compute_brier_score(labeled)
    nll, clipped = compute_nll(labeled)
    ece = compute_ece(labeled, num_bins=10, strategy="equal_mass")
    aurc = compute_risk_coverage_curve(labeled).aurc

    set_cov: float | None = None
    mean_size: float | None = None
    empty_rate: float | None = None
    singleton_rate: float | None = None
    multilabel_rate: float | None = None

    if prediction_sets is not None:
        covered = sum(
            1 for r, pset in zip(labeled, prediction_sets) if r.gold_label in pset
        )
        sizes = [len(pset) for pset in prediction_sets]
        set_cov = covered / n_total
        mean_size = math.fsum(sizes) / n_total
        empty_rate = sum(1 for s in sizes if s == 0) / n_total
        singleton_rate = sum(1 for s in sizes if s == 1) / n_total
        multilabel_rate = sum(1 for s in sizes if s >= 2) / n_total

    return EvaluationSummary(
        method_name=method_name,
        evidence_tag=evidence_tag,
        n_total=n_total,
        n_accepted=n_accepted,
        n_errors_accepted=n_errors_acc,
        accuracy=accuracy,
        acceptance_coverage=n_accepted / n_total,
        accepted_error=accepted_error,
        brier_score=brier,
        nll=nll,
        nll_clipped_count=clipped,
        ece_equal_mass=ece,
        aurc=aurc,
        conformal_set_coverage=set_cov,
        mean_prediction_set_size=mean_size,
        empty_set_rate=empty_rate,
        singleton_set_rate=singleton_rate,
        multilabel_set_rate=multilabel_rate,
        note=note,
    )
