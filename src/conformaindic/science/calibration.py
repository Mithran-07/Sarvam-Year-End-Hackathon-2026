"""Probability-based scalar temperature scaling with explicit zero-probability handling.

Scientific distinction (Research 5 CP4):
A single positive scalar temperature `T > 0` applies a strictly monotonic transform
`q_i proportional to p_i^(1/T)`. It preserves full class ranking, argmax, and top-1
classification accuracy on every item. Architecture B is therefore strictly a
**probability-quality ablation** (NLL, Brier, ECE) — never a re-ranking or routing
frontier improvement mechanism.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import numpy as np
from scipy.optimize import minimize_scalar

from conformaindic.science.metrics import (
    PROB_CLIP_EPS,
    compute_brier_score,
    compute_ece,
    compute_nll,
)
from conformaindic.science.probability import (
    ProbabilityRecord,
    ProbabilityValidationError,
    validate_probability_record,
)


def _hash_ids(record_ids: Sequence[str]) -> str:
    payload = json.dumps(sorted(record_ids), separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def scale_probabilities_temperature(
    probabilities: Mapping[str, float],
    temperature: float,
    *,
    clip_eps: float = PROB_CLIP_EPS,
) -> tuple[dict[str, float], int]:
    """Apply numerically stable scalar temperature scaling in log-probability space.

    Returns `(scaled_probabilities, clipped_entry_count)`.
    """
    if (
        not isinstance(temperature, (int, float))
        or isinstance(temperature, bool)
        or not math.isfinite(temperature)
        or float(temperature) <= 0.0
    ):
        raise ValueError(f"temperature must be a positive finite number; got {temperature!r}.")
    if not isinstance(probabilities, Mapping) or len(probabilities) < 2:
        raise ValueError("probabilities must be a mapping with at least 2 options.")
    if clip_eps <= 0.0 or not math.isfinite(clip_eps):
        raise ValueError("clip_eps must be a positive finite float.")

    keys = list(probabilities.keys())
    raw = []
    clipped_count = 0
    for k in keys:
        v = probabilities[k]
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v):
            raise ProbabilityValidationError(f"Invalid probability for {k!r}: {v!r}.")
        fv = float(v)
        if fv < 0.0 or fv > 1.0:
            raise ProbabilityValidationError(f"Probability out of [0, 1] for {k!r}: {fv!r}.")
        if fv <= clip_eps:
            clipped_count += 1
            raw.append(clip_eps)
        else:
            raw.append(fv)

    log_p = np.log(np.asarray(raw, dtype=np.float64))
    scaled_logits = log_p / float(temperature)
    shifted = scaled_logits - np.max(scaled_logits)
    exp_vals = np.exp(shifted)
    probs = exp_vals / np.sum(exp_vals)
    return {k: float(probs[i]) for i, k in enumerate(keys)}, clipped_count


@dataclass(frozen=True)
class TemperatureScalingResult:
    """Result of fitting scalar temperature scaling on an independent fitting partition."""

    language: str
    temperature: float
    n_fit: int
    fit_partition: str | None
    fit_record_ids_sha256: str
    fit_record_ids: tuple[str, ...]
    nll_before: float
    nll_after: float
    brier_before: float
    brier_after: float
    ece_before: float
    ece_after: float
    zero_prob_entries_clipped: int
    total_prob_entries: int
    clip_rate: float
    converged: bool
    optimizer_message: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "language": self.language,
            "temperature": self.temperature,
            "n_fit": self.n_fit,
            "fit_partition": self.fit_partition,
            "fit_record_ids_sha256": self.fit_record_ids_sha256,
            "nll_before": self.nll_before,
            "nll_after": self.nll_after,
            "brier_before": self.brier_before,
            "brier_after": self.brier_after,
            "ece_before": self.ece_before,
            "ece_after": self.ece_after,
            "zero_prob_entries_clipped": self.zero_prob_entries_clipped,
            "total_prob_entries": self.total_prob_entries,
            "clip_rate": self.clip_rate,
            "converged": self.converged,
            "optimizer_message": self.optimizer_message,
        }


def apply_temperature_scaling(
    record: ProbabilityRecord,
    temperature: float,
    *,
    clip_eps: float = PROB_CLIP_EPS,
    fit_record_ids_sha256: str | None = None,
) -> tuple[ProbabilityRecord, int]:
    """Return a new immutable `ProbabilityRecord` with temperature-scaled probabilities."""
    scaled, clipped = scale_probabilities_temperature(
        record.probabilities, temperature, clip_eps=clip_eps
    )
    cal_meta = {
        "method": "temperature_scaling",
        "temperature": float(temperature),
        "clip_eps": float(clip_eps),
        "clipped_entries": clipped,
        "fit_record_ids_sha256": fit_record_ids_sha256,
    }
    new_rec = validate_probability_record(
        record_id=record.record_id,
        language=record.language,
        taxonomy_id=record.taxonomy_id,
        expected_options=record.expected_options,
        probabilities=scaled,
        provenance=record.provenance,
        reported_winner=None,
        rescaled_confidence=None,
        gold_label=record.gold_label,
        partition=record.partition,
        is_translated_input=record.is_translated_input,
        calibration_applied=cal_meta,
        extra_metadata=record.extra_metadata,
    )
    return new_rec, clipped


def fit_temperature_scaling(
    records: Sequence[ProbabilityRecord],
    *,
    clip_eps: float = PROB_CLIP_EPS,
    t_bounds: tuple[float, float] = (0.05, 20.0),
    min_samples: int = 10,
) -> TemperatureScalingResult:
    """Fit scalar temperature `T > 0` by minimizing NLL on a single-language fitting partition."""
    if len(records) < min_samples:
        raise ValueError(
            f"Temperature scaling requires at least {min_samples} records; got {len(records)}."
        )
    languages = {r.language for r in records}
    if len(languages) != 1:
        raise ValueError(
            f"fit_temperature_scaling expects single-language records; got {sorted(languages)}."
        )
    taxonomies = {r.taxonomy_id for r in records}
    if len(taxonomies) != 1:
        raise ValueError(
            f"fit_temperature_scaling expects a single taxonomy; got {sorted(taxonomies)}."
        )
    missing = [r.record_id for r in records if r.gold_label is None]
    if missing:
        raise ValueError(f"All fitting records must carry gold_label; missing on {missing[:5]}.")

    t_min, t_max = t_bounds
    if t_min <= 0.0 or t_max <= t_min:
        raise ValueError(f"Invalid t_bounds: {t_bounds!r}.")

    lang = next(iter(languages))
    options = records[0].expected_options
    opt_idx = {opt: i for i, opt in enumerate(options)}
    partitions = {r.partition for r in records}
    fit_partition = next(iter(partitions)) if len(partitions) == 1 else "mixed"

    # Build matrix of log-probabilities once for fast, numerically stable optimization.
    n = len(records)
    k = len(options)
    raw_matrix = np.empty((n, k), dtype=np.float64)
    y_idx = np.empty(n, dtype=np.int64)
    for i, r in enumerate(records):
        if r.expected_options != options:
            raise ValueError(f"Option ordering mismatch on record {r.record_id!r}.")
        for j, opt in enumerate(options):
            raw_matrix[i, j] = r.probabilities[opt]
        assert r.gold_label is not None
        y_idx[i] = opt_idx[r.gold_label]

    clip_mask = raw_matrix <= clip_eps
    clipped_total = int(clip_mask.sum())
    log_p = np.log(np.where(clip_mask, clip_eps, raw_matrix))

    def _objective(log_t: float) -> float:
        inv_t = math.exp(-log_t)
        z = log_p * inv_t
        z_max = np.max(z, axis=1, keepdims=True)
        log_sum_exp = np.log(np.sum(np.exp(z - z_max), axis=1)) + z_max[:, 0]
        target_z = z[np.arange(n), y_idx]
        return float(np.mean(log_sum_exp - target_z))

    opt_res = minimize_scalar(
        _objective,
        bounds=(math.log(t_min), math.log(t_max)),
        method="bounded",
    )
    t_hat = float(math.exp(opt_res.x))

    fit_ids = tuple(r.record_id for r in records)
    fit_ids_hash = _hash_ids(fit_ids)

    nll_before, _ = compute_nll(records, clip_eps=clip_eps)
    brier_before = compute_brier_score(records)
    ece_before = compute_ece(records, num_bins=10, strategy="equal_mass")

    scaled_records = [
        apply_temperature_scaling(r, t_hat, clip_eps=clip_eps, fit_record_ids_sha256=fit_ids_hash)[0]
        for r in records
    ]
    nll_after, _ = compute_nll(scaled_records, clip_eps=clip_eps)
    brier_after = compute_brier_score(scaled_records)
    ece_after = compute_ece(scaled_records, num_bins=10, strategy="equal_mass")

    total_entries = n * k
    return TemperatureScalingResult(
        language=lang,
        temperature=t_hat,
        n_fit=n,
        fit_partition=fit_partition,
        fit_record_ids_sha256=fit_ids_hash,
        fit_record_ids=fit_ids,
        nll_before=nll_before,
        nll_after=nll_after,
        brier_before=brier_before,
        brier_after=brier_after,
        ece_before=ece_before,
        ece_after=ece_after,
        zero_prob_entries_clipped=clipped_total,
        total_prob_entries=total_entries,
        clip_rate=clipped_total / total_entries,
        converged=bool(opt_res.success),
        optimizer_message=str(opt_res.message),
    )


def fit_per_language_temperature_scaling(
    records: Sequence[ProbabilityRecord],
    *,
    clip_eps: float = PROB_CLIP_EPS,
    t_bounds: tuple[float, float] = (0.05, 20.0),
    min_samples: int = 10,
) -> dict[str, TemperatureScalingResult]:
    """Fit independent scalar temperature per language (never pools across languages)."""
    grouped: dict[str, list[ProbabilityRecord]] = {}
    for r in records:
        grouped.setdefault(r.language, []).append(r)
    return {
        lang: fit_temperature_scaling(
            lang_records,
            clip_eps=clip_eps,
            t_bounds=t_bounds,
            min_samples=min_samples,
        )
        for lang, lang_records in sorted(grouped.items())
    }
