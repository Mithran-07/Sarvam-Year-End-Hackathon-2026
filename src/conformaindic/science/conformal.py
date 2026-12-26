"""Language-specific Mondrian split conformal prediction (APS primary, LAC explicit comparator, optional RAPS)."""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from typing import Any, Literal, Mapping, Sequence

from conformaindic.science.calibration import apply_temperature_scaling
from conformaindic.science.probability import ProbabilityRecord

ConformalMethod = Literal["lac", "aps", "raps"]
DEFAULT_CONFORMAL_METHOD: ConformalMethod = "aps"
COMPARATOR_CONFORMAL_METHOD: ConformalMethod = "lac"
VALID_CONFORMAL_METHODS: frozenset[str] = frozenset({"lac", "aps", "raps"})
CONFORMAL_NOTE = (
    "Conformal set coverage P(true label in C(x)) is a supporting uncertainty guarantee "
    "under within-language exchangeability; it does NOT bound accepted-decision error. "
    "Deterministic inclusive-cumulative APS is the primary method; LAC is an explicit comparator only."
)


def _hash_ids(record_ids: Sequence[str]) -> str:
    payload = json.dumps(sorted(record_ids), separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def min_calibration_samples(alpha: float) -> int:
    """Smallest `n` such that `ceil((n + 1) * (1 - alpha)) <= n`."""
    if not isinstance(alpha, (int, float)) or isinstance(alpha, bool) or not (0.0 < float(alpha) < 1.0) or not math.isfinite(alpha):
        raise ValueError(f"alpha must be in (0, 1); got {alpha!r}.")
    # Condition: (n + 1)(1 - alpha) <= n  <=>  n >= (1 - alpha)/alpha
    return max(1, math.ceil((1.0 - float(alpha)) / float(alpha) - 1e-12))


def finite_sample_conformal_quantile(
    scores: Sequence[float],
    alpha: float,
) -> tuple[float | None, bool, int]:
    """Compute exact finite-sample split conformal quantile `q_hat = s_(k)`.

    Uses `k = ceil((n + 1) * (1 - alpha))` (1-indexed). Returns
    `(quantile_or_none, sufficient_samples, rank_k)`.
    """
    if not isinstance(alpha, (int, float)) or isinstance(alpha, bool) or not (0.0 < float(alpha) < 1.0) or not math.isfinite(alpha):
        raise ValueError(f"alpha must be in (0, 1); got {alpha!r}.")
    n = len(scores)
    k = math.ceil((n + 1) * (1.0 - float(alpha)))
    if n == 0 or k > n:
        return None, False, k
    ordered = sorted(float(s) for s in scores)
    return ordered[k - 1], True, k


def nonconformity_scores(
    probabilities: Mapping[str, float],
    *,
    method: ConformalMethod = DEFAULT_CONFORMAL_METHOD,
    raps_lambda: float = 0.01,
    raps_k_reg: int = 2,
) -> dict[str, float]:
    """Compute deterministic nonconformity scores `s(x, y)` for every option `y`.

    - `aps` (primary default): deterministic Romano et al. (2020) inclusive cumulative
      probability `sum_{j <= rank(y)} p_(j)` under deterministic tie ordering `(-p, label)`.
    - `lac` (explicit comparator only): `1 - p(y)` (may produce empty or multi-label sets).
    - `raps`: `aps(x, y) + raps_lambda * max(rank_1based - raps_k_reg, 0)`.
    """
    if method not in VALID_CONFORMAL_METHODS:
        raise ValueError(f"Unsupported conformal method {method!r}; expected {sorted(VALID_CONFORMAL_METHODS)}.")

    if method == "lac":
        return {opt: 1.0 - float(prob) for opt, prob in probabilities.items()}

    ranked = sorted(probabilities.items(), key=lambda kv: (-float(kv[1]), kv[0]))
    scores: dict[str, float] = {}
    cum_mass = 0.0
    for rank_1based, (opt, prob) in enumerate(ranked, start=1):
        cum_mass += float(prob)
        score = cum_mass
        if method == "raps":
            score += raps_lambda * max(rank_1based - raps_k_reg, 0)
        scores[opt] = score
    return scores


def construct_prediction_set_from_quantile(
    probabilities: Mapping[str, float],
    quantile: float,
    *,
    method: ConformalMethod = DEFAULT_CONFORMAL_METHOD,
    raps_lambda: float = 0.01,
    raps_k_reg: int = 2,
    tol: float = 1e-12,
) -> tuple[str, ...]:
    """Build deterministic prediction set ordered by `(-p(y), y)`.

    - `aps` (primary default) / `raps`: deterministic Romano et al. (2020) smallest top-`k`
      set whose inclusive cumulative (optionally regularized) probability mass reaches `>= q`
      (includes `y_(r)` iff `pre_mass(r) + penalty(r) < q - tol` or `score(r) <= q + tol`).
    - `lac` (explicit comparator only): `{y : 1 - p(y) <= q}` (preserves empty and multi-label sets).
    """
    if method not in VALID_CONFORMAL_METHODS:
        raise ValueError(f"Unsupported conformal method {method!r}; expected {sorted(VALID_CONFORMAL_METHODS)}.")

    ranked = sorted(probabilities.items(), key=lambda kv: (-float(kv[1]), kv[0]))
    if method == "lac":
        scores = nonconformity_scores(probabilities, method="lac")
        return tuple(opt for opt, _p in ranked if scores[opt] <= quantile + tol)

    selected: list[str] = []
    pre_mass = 0.0
    for rank_1based, (opt, prob) in enumerate(ranked, start=1):
        fprob = float(prob)
        inclusive_mass = pre_mass + fprob
        penalty = raps_lambda * max(rank_1based - raps_k_reg, 0) if method == "raps" else 0.0
        score = inclusive_mass + penalty
        if (pre_mass + penalty < quantile - tol) or (score <= quantile + tol):
            selected.append(opt)
        pre_mass = inclusive_mass
    return tuple(selected)


@dataclass(frozen=True)
class LanguageConformalModel:
    """Frozen per-language Mondrian conformal calibration state."""

    language: str
    alpha: float
    method: ConformalMethod
    quantile: float | None
    n_cal: int
    quantile_rank_k: int
    min_required_samples: int
    sufficient_samples: bool
    status: Literal["CALIBRATED", "INSUFFICIENT_CALIBRATION_SAMPLES"]
    cal_record_ids_sha256: str
    is_temperature_scaled: bool = False
    temperature: float | None = None
    temperature_fit_ids_sha256: str | None = None
    raps_lambda: float = 0.01
    raps_k_reg: int = 2

    def to_dict(self) -> dict[str, Any]:
        return {
            "language": self.language,
            "alpha": self.alpha,
            "method": self.method,
            "quantile": self.quantile,
            "n_cal": self.n_cal,
            "quantile_rank_k": self.quantile_rank_k,
            "min_required_samples": self.min_required_samples,
            "sufficient_samples": self.sufficient_samples,
            "status": self.status,
            "cal_record_ids_sha256": self.cal_record_ids_sha256,
            "is_temperature_scaled": self.is_temperature_scaled,
            "temperature": self.temperature,
            "temperature_fit_ids_sha256": self.temperature_fit_ids_sha256,
            "raps_lambda": self.raps_lambda,
            "raps_k_reg": self.raps_k_reg,
        }


@dataclass(frozen=True)
class ConformalPredictionSet:
    """Prediction set and explicit status for a single observation."""

    language: str
    method: ConformalMethod
    alpha: float
    calibrated: bool
    status: str
    prediction_set: tuple[str, ...]
    set_size: int
    is_empty: bool
    is_singleton: bool
    is_multilabel: bool
    quantile: float | None
    note: str = CONFORMAL_NOTE

    def to_dict(self) -> dict[str, Any]:
        return {
            "language": self.language,
            "method": self.method,
            "alpha": self.alpha,
            "calibrated": self.calibrated,
            "status": self.status,
            "prediction_set": list(self.prediction_set),
            "set_size": self.set_size,
            "is_empty": self.is_empty,
            "is_singleton": self.is_singleton,
            "is_multilabel": self.is_multilabel,
            "quantile": self.quantile,
            "note": self.note,
        }


class MondrianConformalCalibrator:
    """Language-specific Mondrian split conformal calibrator (never pools across languages)."""

    def __init__(
        self,
        models: Mapping[str, LanguageConformalModel],
        *,
        alpha: float = 0.10,
        method: ConformalMethod = DEFAULT_CONFORMAL_METHOD,
    ) -> None:
        if method not in VALID_CONFORMAL_METHODS:
            raise ValueError(f"Unsupported conformal method: {method!r}.")
        self.models: dict[str, LanguageConformalModel] = dict(models)
        self.alpha = float(alpha)
        self.method = method

    @classmethod
    def fit(
        cls,
        records: Sequence[ProbabilityRecord],
        *,
        alpha: float = 0.10,
        method: ConformalMethod = DEFAULT_CONFORMAL_METHOD,
        raps_lambda: float = 0.01,
        raps_k_reg: int = 2,
        temperature_by_language: Mapping[str, float] | None = None,
        temperature_fit_ids_by_language: Mapping[str, Sequence[str]] | None = None,
        secondary: bool = False,
    ) -> MondrianConformalCalibrator:
        """Fit per-language Mondrian quantiles (APS primary default; LAC explicit comparator).

        If `temperature_by_language` is supplied (C-TS), `temperature_fit_ids_by_language`
        MUST be provided and strictly disjoint from calibration record IDs per language.
        """
        if method not in VALID_CONFORMAL_METHODS:
            raise ValueError(f"Unsupported conformal method: {method!r}.")
        if not isinstance(alpha, (int, float)) or isinstance(alpha, bool) or not (0.0 < float(alpha) < 1.0) or not math.isfinite(alpha):
            raise ValueError(f"alpha must be in (0, 1); got {alpha!r}.")
        if temperature_by_language is not None and temperature_fit_ids_by_language is None:
            raise ValueError(
                "temperature_fit_ids_by_language is required when fitting temperature-scaled "
                "conformal quantiles (C-TS) to enforce partition disjointness."
            )

        if any(r.taxonomy_id == "massive-1.1-intents-60" for r in records):
            if secondary is not True and (method != "aps" or alpha != 0.10):
                raise ValueError("Primary analysis requires APS at alpha=0.10")
            if any(r.taxonomy_id != "massive-1.1-intents-60" or r.partition not in ("cal_a", "cal_b")
                   for r in records):
                raise ValueError("P0 requires canonical calibration records")
            if temperature_by_language is not None and any(r.partition != "cal_b" for r in records):
                raise ValueError("Temperature-scaled P0 conformal fit requires cal-B")
            if temperature_fit_ids_by_language is not None:
                fit_ids = {i for ids in temperature_fit_ids_by_language.values() for i in ids}
                if any(r.record_id in fit_ids for r in records):
                    raise ValueError("Cross-locale temperature calibration overlap")
        grouped: dict[str, list[ProbabilityRecord]] = {}
        for rec in records:
            if not isinstance(rec, ProbabilityRecord):
                raise ValueError("All calibration entries must be ProbabilityRecord instances.")
            if rec.gold_label is None:
                raise ValueError(f"Calibration record {rec.record_id!r} missing gold_label.")
            grouped.setdefault(rec.language, []).append(rec)

        min_req = min_calibration_samples(alpha)
        models: dict[str, LanguageConformalModel] = {}

        for lang, lang_records in sorted(grouped.items()):
            cal_ids = [r.record_id for r in lang_records]
            cal_ids_set = set(cal_ids)
            if len(cal_ids_set) != len(cal_ids):
                raise ValueError(
                    f"Duplicate calibration record_id(s) detected for language {lang!r}."
                )
            is_ts = False
            temp_val: float | None = None
            temp_fit_hash: str | None = None

            if temperature_by_language is not None and lang in temperature_by_language:
                assert temperature_fit_ids_by_language is not None
                fit_ids = list(temperature_fit_ids_by_language.get(lang, ()))
                if not fit_ids:
                    raise ValueError(
                        f"Missing temperature fit record IDs for language {lang!r}."
                    )
                overlap = cal_ids_set.intersection(fit_ids)
                if overlap:
                    raise ValueError(
                        f"Partition leakage detected for {lang!r}: {len(overlap)} record(s) "
                        f"overlap between temperature fit and conformal calibration (e.g. {sorted(overlap)[:3]})."
                    )
                temp_val = float(temperature_by_language[lang])
                temp_fit_hash = _hash_ids(fit_ids)
                is_ts = True

            scores: list[float] = []
            for rec in lang_records:
                eval_rec = (
                    apply_temperature_scaling(rec, temp_val, fit_record_ids_sha256=temp_fit_hash)[0]
                    if temp_val is not None
                    else rec
                )
                assert eval_rec.gold_label is not None
                opt_scores = nonconformity_scores(
                    eval_rec.probabilities,
                    method=method,
                    raps_lambda=raps_lambda,
                    raps_k_reg=raps_k_reg,
                )
                scores.append(opt_scores[eval_rec.gold_label])

            q_hat, sufficient, rank_k = finite_sample_conformal_quantile(scores, alpha)
            models[lang] = LanguageConformalModel(
                language=lang,
                alpha=float(alpha),
                method=method,
                quantile=q_hat,
                n_cal=len(lang_records),
                quantile_rank_k=rank_k,
                min_required_samples=min_req,
                sufficient_samples=sufficient,
                status="CALIBRATED" if sufficient else "INSUFFICIENT_CALIBRATION_SAMPLES",
                cal_record_ids_sha256=_hash_ids(cal_ids),
                is_temperature_scaled=is_ts,
                temperature=temp_val,
                temperature_fit_ids_sha256=temp_fit_hash,
                raps_lambda=raps_lambda,
                raps_k_reg=raps_k_reg,
            )

        return cls(models, alpha=alpha, method=method)

    def predict_set(self, record: ProbabilityRecord) -> ConformalPredictionSet:
        """Compute Mondrian prediction set for one record; never pools across languages."""
        model = self.models.get(record.language)
        if model is None:
            return ConformalPredictionSet(
                language=record.language,
                method=self.method,
                alpha=self.alpha,
                calibrated=False,
                status="UNSUPPORTED_OR_UNCALIBRATED_LANGUAGE",
                prediction_set=(),
                set_size=0,
                is_empty=True,
                is_singleton=False,
                is_multilabel=False,
                quantile=None,
            )
        if not model.sufficient_samples or model.quantile is None:
            return ConformalPredictionSet(
                language=record.language,
                method=model.method,
                alpha=model.alpha,
                calibrated=False,
                status="INSUFFICIENT_CALIBRATION_SAMPLES",
                prediction_set=(),
                set_size=0,
                is_empty=True,
                is_singleton=False,
                is_multilabel=False,
                quantile=None,
            )

        eval_rec = (
            apply_temperature_scaling(
                record,
                model.temperature,
                fit_record_ids_sha256=model.temperature_fit_ids_sha256,
            )[0]
            if model.is_temperature_scaled and model.temperature is not None
            else record
        )
        pset = construct_prediction_set_from_quantile(
            eval_rec.probabilities,
            model.quantile,
            method=model.method,
            raps_lambda=model.raps_lambda,
            raps_k_reg=model.raps_k_reg,
        )
        size = len(pset)
        return ConformalPredictionSet(
            language=record.language,
            method=model.method,
            alpha=model.alpha,
            calibrated=True,
            status="CALIBRATED",
            prediction_set=pset,
            set_size=size,
            is_empty=(size == 0),
            is_singleton=(size == 1),
            is_multilabel=(size >= 2),
            quantile=model.quantile,
        )


def apply_language_conformal_model(
    model: LanguageConformalModel,
    record: ProbabilityRecord,
) -> ConformalPredictionSet:
    """Apply a single-language Mondrian model, refusing cross-language application (CF-8)."""
    if model.language != record.language:
        raise ValueError(
            f"Language mismatch: refusing to apply conformal quantile for "
            f"{model.language!r} to record in {record.language!r}."
        )
    calibrator = MondrianConformalCalibrator(
        {model.language: model},
        alpha=model.alpha,
        method=model.method,
    )
    return calibrator.predict_set(record)
