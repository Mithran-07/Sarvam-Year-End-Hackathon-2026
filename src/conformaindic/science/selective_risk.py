"""Selective-risk screening with exact one-sided Clopper-Pearson upper bounds.

Enforces structural separation of synthetic/fixture data from empirical screening
evidence via an explicit evidence-category allowlist.

Trust-boundary note:
Local unsigned provenance and structural Python record types prevent accidental or
API-level promotion of synthetic/fixture records into `SCREENING_PASSED` certificates,
but do NOT defend against a malicious producer with local code or filesystem access who
fabricates empirical ProbabilityRecord payloads.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from typing import Any, Literal, Mapping, Sequence

from scipy.stats import beta, binom, norm

from conformaindic.science.probability import ProbabilityRecord, ResponseProvenance
from conformaindic.science.synthetic import (
    SYNTHETIC_PROVENANCE_TRUST_NOTE,
    SyntheticProbabilityRecord,
)

DEFAULT_RISK_TARGET = 0.05
DEFAULT_SELECTION_RISK_CAP = 0.04
DEFAULT_MIN_ACCEPTED = 100
DEFAULT_FWER_ALPHA = 0.05
DEFAULT_THRESHOLD_GRID: tuple[float, ...] = tuple(round(0.30 + 0.01 * i, 2) for i in range(70))
SCREENING_DISCLAIMER = (
    "Statistical risk screening under within-language i.i.d. sampling assumption; "
    "NOT production certification and NOT a conformal set-coverage guarantee."
)
LOCAL_PROVENANCE_TRUST_BOUNDARY_NOTE = SYNTHETIC_PROVENANCE_TRUST_NOTE

ScreeningStatus = Literal["SCREENING_PASSED", "NOT_CERTIFIED"]
EvidenceCategory = Literal[
    "empirical_held_out",
    "empirical_cached_live",
    "empirical_live_api",
    "offline_fixture",
    "synthetic_simulation",
    "unknown",
]

# Explicit allowlists (never denylist-only) for screening and claim-bearing boundaries.
CERTIFIABLE_SOURCE_KINDS: frozenset[str] = frozenset({"held_out_eval", "cached_live", "live_api"})
CERTIFIABLE_EVIDENCE_TAGS: frozenset[str] = frozenset({"HELD_OUT_EVAL", "CACHED_LIVE", "LIVE_API"})
CERTIFIABLE_EVIDENCE_CATEGORIES: frozenset[str] = frozenset(
    {"empirical_held_out", "empirical_cached_live", "empirical_live_api"}
)

CLAIM_BEARING_SOURCE_KINDS: frozenset[str] = frozenset({"held_out_eval"})
CLAIM_BEARING_EVIDENCE_TAGS: frozenset[str] = frozenset({"HELD_OUT_EVAL"})
CLAIM_BEARING_EVIDENCE_CATEGORIES: frozenset[str] = frozenset({"empirical_held_out"})

_SOURCE_KIND_TO_CATEGORY: Mapping[str, EvidenceCategory] = {
    "held_out_eval": "empirical_held_out",
    "cached_live": "empirical_cached_live",
    "live_api": "empirical_live_api",
    "offline_fixture": "offline_fixture",
    "synthetic": "synthetic_simulation",
}

_FORBIDDEN_POLICY_PARTITIONS: frozenset[str] = frozenset(
    {"cal_b", "screen", "risk_screen", "test", "held_out_eval", "train", "pilot", "pilot_train"}
)
_FORBIDDEN_SCREEN_PARTITIONS: frozenset[str] = frozenset(
    {"cal_a", "policy", "test", "held_out_eval", "train", "pilot", "pilot_train"}
)
_VALID_CAL_B_PARTITIONS: frozenset[str] = frozenset({"cal_b", "screen", "risk_screen"})


class PartitionLeakageError(ValueError):
    """Raised when policy-selection, risk-screening, or evaluation partitions overlap or mix."""


class EvidenceProvenanceError(ValueError):
    """Raised when non-empirical, synthetic, fixture, or corrupted provenance enters a claim gate."""


def _hash_ids(record_ids: Sequence[str]) -> str:
    payload = json.dumps(sorted(record_ids), separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _is_finite_real(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def classify_record_evidence_category(record: Any) -> EvidenceCategory:
    """Classify a record's structural evidence category using a fail-closed allowlist."""
    if not isinstance(record, ProbabilityRecord):
        return "unknown"
    if isinstance(record, SyntheticProbabilityRecord):
        return "synthetic_simulation"
    if getattr(record, "is_synthetic_simulation", False) is True:
        return "synthetic_simulation"

    meta = record.extra_metadata
    if isinstance(meta, Mapping):
        if meta.get("synthetic_generator") is True:
            return "synthetic_simulation"
        meta_cat = meta.get("evidence_category")
        if meta_cat == "synthetic_simulation":
            return "synthetic_simulation"
        if meta_cat == "offline_fixture":
            return "offline_fixture"

    prov = record.provenance
    if not isinstance(prov, ResponseProvenance):
        return "unknown"

    provider_low = prov.provider.strip().lower()
    model_low = prov.model_id.strip().lower()
    if (
        prov.source_kind == "synthetic"
        or "synthetic" in provider_low
        or "synthetic" in model_low
        or "simulator" in model_low
    ):
        return "synthetic_simulation"
    if prov.source_kind == "offline_fixture" or "fixture" in provider_low or "mock" in provider_low:
        return "offline_fixture"

    return _SOURCE_KIND_TO_CATEGORY.get(prov.source_kind, "unknown")


def is_screening_eligible_record(record: Any) -> bool:
    """Return True iff `record` is structurally non-synthetic and in the empirical allowlist."""
    if not isinstance(record, ProbabilityRecord) or isinstance(record, SyntheticProbabilityRecord):
        return False
    return classify_record_evidence_category(record) in CERTIFIABLE_EVIDENCE_CATEGORIES


def is_claim_eligible_record(record: Any) -> bool:
    """Return True iff `record` is structurally non-synthetic held-out empirical evidence."""
    if not isinstance(record, ProbabilityRecord) or isinstance(record, SyntheticProbabilityRecord):
        return False
    return classify_record_evidence_category(record) in CLAIM_BEARING_EVIDENCE_CATEGORIES


def assert_screening_eligible_records(records: Sequence[ProbabilityRecord]) -> None:
    """Enforce the empirical screening allowlist across all records at an ingestion boundary."""
    if not records:
        raise EvidenceProvenanceError("Cannot verify empty record sequence as empirical screening evidence.")
    bad = [
        (getattr(r, "record_id", "<invalid>"), classify_record_evidence_category(r))
        for r in records
        if not is_screening_eligible_record(r)
    ]
    if bad:
        raise EvidenceProvenanceError(
            f"Non-empirical records rejected at screening boundary: {bad[:5]} "
            f"(allowed categories: {sorted(CERTIFIABLE_EVIDENCE_CATEGORIES)})."
        )


def assert_claim_eligible_records(records: Sequence[ProbabilityRecord]) -> None:
    """Enforce the strict held-out empirical allowlist at a claim-bearing ingestion boundary."""
    if not records:
        raise EvidenceProvenanceError("Cannot verify empty record sequence as claim-bearing evidence.")
    bad = [
        (getattr(r, "record_id", "<invalid>"), classify_record_evidence_category(r))
        for r in records
        if not is_claim_eligible_record(r)
    ]
    if bad:
        raise EvidenceProvenanceError(
            f"Non-empirical or non-held-out records rejected at claim boundary: {bad[:5]} "
            f"(allowed categories: {sorted(CLAIM_BEARING_EVIDENCE_CATEGORIES)})."
        )


def clopper_pearson_upper_bound(k: int, m: int, delta: float) -> float:
    """Exact one-sided `(1 - delta)` Clopper-Pearson upper bound on binomial risk `p`.

    For `m == 0` or `k == m`, returns `1.0` (never passes screening).
    """
    if isinstance(k, bool) or isinstance(m, bool) or not isinstance(k, int) or not isinstance(m, int):
        raise ValueError("k and m must be strict integers.")
    if m < 0 or k < 0 or k > m:
        raise ValueError(f"Expected 0 <= k <= m; got k={k}, m={m}.")
    if not _is_finite_real(delta) or not (0.0 < float(delta) < 1.0):
        raise ValueError(f"delta must be in (0, 1); got {delta!r}.")
    if m == 0 or k == m:
        return 1.0
    return float(beta.ppf(1.0 - float(delta), k + 1, m - k))


def wilson_score_interval(
    k: int,
    n: int,
    *,
    alpha: float = 0.05,
) -> tuple[float, float, float]:
    """Return `(two_sided_lower, two_sided_upper, one_sided_upper)` Wilson bounds."""
    if isinstance(k, bool) or isinstance(n, bool) or not isinstance(k, int) or not isinstance(n, int):
        raise ValueError("k and n must be strict integers.")
    if n < 0:
        raise ValueError(f"n must be >= 0; got n={n}.")
    if n == 0:
        return 0.0, 1.0, 1.0
    if k < 0 or k > n:
        raise ValueError(f"Expected 0 <= k <= n; got k={k}, n={n}.")
    if not _is_finite_real(alpha) or not (0.0 < float(alpha) < 1.0):
        raise ValueError("alpha must be in (0, 1).")

    p_hat = k / n

    def _bounds(z: float) -> tuple[float, float]:
        denom = 1.0 + (z * z) / n
        center = (p_hat + (z * z) / (2.0 * n)) / denom
        half = (z / denom) * math.sqrt((p_hat * (1.0 - p_hat) + (z * z) / (4.0 * n)) / n)
        return max(0.0, center - half), min(1.0, center + half)

    lo_2, hi_2 = _bounds(float(norm.ppf(1.0 - float(alpha) / 2.0)))
    _, hi_1 = _bounds(float(norm.ppf(1.0 - float(alpha))))
    return lo_2, hi_2, hi_1


def exact_screening_power(
    m: int,
    true_risk: float,
    *,
    risk_target: float = DEFAULT_RISK_TARGET,
    delta: float = 0.0125,
) -> dict[str, Any]:
    """Exact max allowed errors `k_max` and binomial pass probability for `m` accepted items."""
    if isinstance(m, bool) or not isinstance(m, int) or m < 0:
        raise ValueError("m must be a non-negative integer.")
    if not _is_finite_real(true_risk) or not (0.0 <= float(true_risk) <= 1.0):
        raise ValueError("true_risk must be in [0, 1].")
    k_max = -1
    for k in range(m + 1):
        if clopper_pearson_upper_bound(k, m, delta) <= risk_target:
            k_max = k
        else:
            break
    power = float(binom.cdf(k_max, m, true_risk)) if (k_max >= 0 and m > 0) else 0.0
    return {
        "m": m,
        "true_risk": true_risk,
        "risk_target": risk_target,
        "delta": delta,
        "max_allowed_errors": k_max,
        "upper_at_k_max": clopper_pearson_upper_bound(k_max, m, delta) if k_max >= 0 else None,
        "upper_at_k_max_plus_1": clopper_pearson_upper_bound(k_max + 1, m, delta) if k_max + 1 <= m else 1.0,
        "power": power,
    }


@dataclass(frozen=True)
class ThresholdSelectionResult:
    """Result of selecting a probability threshold on the policy-selection partition (`cal-A`)."""

    language: str
    selected_threshold: float | None
    status: Literal["THRESHOLD_SELECTED", "NO_QUALIFYING_THRESHOLD"]
    selection_risk_cap: float
    min_accepted: int
    n_policy: int
    accepted_count: int
    error_count: int
    empirical_risk: float | None
    policy_record_ids: tuple[str, ...]
    policy_record_ids_sha256: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "language": self.language,
            "selected_threshold": self.selected_threshold,
            "status": self.status,
            "selection_risk_cap": self.selection_risk_cap,
            "min_accepted": self.min_accepted,
            "n_policy": self.n_policy,
            "accepted_count": self.accepted_count,
            "error_count": self.error_count,
            "empirical_risk": self.empirical_risk,
            "policy_record_ids_sha256": self.policy_record_ids_sha256,
        }


def select_threshold_on_policy_partition(
    records: Sequence[ProbabilityRecord],
    *,
    language: str | None = None,
    grid: Sequence[float] | None = None,
    selection_risk_cap: float = DEFAULT_SELECTION_RISK_CAP,
    min_accepted: int = DEFAULT_MIN_ACCEPTED,
) -> ThresholdSelectionResult:
    """Select the smallest threshold on raw `top_probability` meeting cap & min_accepted."""
    if not records:
        lang = language or "unknown"
        return ThresholdSelectionResult(
            language=lang,
            selected_threshold=None,
            status="NO_QUALIFYING_THRESHOLD",
            selection_risk_cap=selection_risk_cap,
            min_accepted=min_accepted,
            n_policy=0,
            accepted_count=0,
            error_count=0,
            empirical_risk=None,
            policy_record_ids=(),
            policy_record_ids_sha256=_hash_ids(()),
        )

    for rec in records:
        if not isinstance(rec, ProbabilityRecord):
            raise ValueError("All policy records must be ProbabilityRecord instances.")
        if rec.partition is not None and rec.partition in _FORBIDDEN_POLICY_PARTITIONS:
            raise PartitionLeakageError(
                f"Record {rec.record_id!r} belongs to forbidden partition {rec.partition!r} "
                "for policy-selection (cal-A)."
            )

    languages = {r.language for r in records}
    if len(languages) != 1:
        raise ValueError(
            f"select_threshold_on_policy_partition expects single-language records; got {sorted(languages)}."
        )
    lang = next(iter(languages))
    if language is not None and lang != language:
        raise ValueError(
            f"Language mismatch in policy partition: expected {language!r}, got {lang!r}."
        )
    taxonomies = {r.taxonomy_id for r in records}
    if len(taxonomies) != 1:
        raise ValueError(
            f"select_threshold_on_policy_partition expects a single taxonomy; got {sorted(taxonomies)}."
        )
    missing = [r.record_id for r in records if r.gold_label is None]
    if missing:
        raise ValueError(f"All policy records must carry gold_label; missing on {missing[:5]}.")

    ids = tuple(r.record_id for r in records)
    if len(set(ids)) != len(ids):
        raise ValueError(f"Duplicate record_id(s) detected in policy partition for {lang!r}.")
    ids_hash = _hash_ids(ids)

    candidates = sorted(float(t) for t in (grid if grid is not None else DEFAULT_THRESHOLD_GRID))

    for tau in candidates:
        accepted = [r for r in records if r.top_probability >= tau]
        m = len(accepted)
        if m < min_accepted:
            continue
        k = sum(1 for r in accepted if r.top_label != r.gold_label)
        risk = k / m
        if risk <= selection_risk_cap:
            return ThresholdSelectionResult(
                language=lang,
                selected_threshold=tau,
                status="THRESHOLD_SELECTED",
                selection_risk_cap=selection_risk_cap,
                min_accepted=min_accepted,
                n_policy=len(records),
                accepted_count=m,
                error_count=k,
                empirical_risk=risk,
                policy_record_ids=ids,
                policy_record_ids_sha256=ids_hash,
            )

    return ThresholdSelectionResult(
        language=lang,
        selected_threshold=None,
        status="NO_QUALIFYING_THRESHOLD",
        selection_risk_cap=selection_risk_cap,
        min_accepted=min_accepted,
        n_policy=len(records),
        accepted_count=0,
        error_count=0,
        empirical_risk=None,
        policy_record_ids=ids,
        policy_record_ids_sha256=ids_hash,
    )


@dataclass(frozen=True)
class SelectiveRiskScreeningResult:
    """Result of screening a frozen threshold on an independent partition (`cal-B`).

    Enforces structural invariants in `__post_init__` so synthetic, fixture, zero-accepted,
    or tampered bounds can never be represented as `SCREENING_PASSED`.
    """

    language: str
    threshold: float | None
    screening_status: ScreeningStatus
    risk_target: float
    delta: float
    n_screen: int
    accepted_count: int
    error_count: int
    acceptance_coverage: float
    empirical_risk: float | None
    upper_bound: float
    wilson_two_sided_lower: float
    wilson_two_sided_upper: float
    wilson_one_sided_upper: float
    screen_record_ids_sha256: str
    reason: str
    is_production_certification: bool = False
    disclaimer: str = SCREENING_DISCLAIMER
    evidence_eligible: bool = False
    evidence_categories: tuple[str, ...] = ()
    screen_record_ids: tuple[str, ...] = ()
    policy_record_ids: tuple[str, ...] = ()
    policy_record_ids_sha256: str | None = None
    screen_partitions: tuple[str | None, ...] = ()
    taxonomy_id: str | None = None
    model_id: str | None = None
    provenance_trust_note: str = LOCAL_PROVENANCE_TRUST_BOUNDARY_NOTE

    def __post_init__(self) -> None:
        if self.screening_status not in ("SCREENING_PASSED", "NOT_CERTIFIED"):
            raise ValueError(f"Invalid screening_status: {self.screening_status!r}.")
        if self.is_production_certification is not False:
            raise ValueError("SelectiveRiskScreeningResult must never set is_production_certification=True.")
        if (
            isinstance(self.n_screen, bool)
            or isinstance(self.accepted_count, bool)
            or isinstance(self.error_count, bool)
            or not isinstance(self.n_screen, int)
            or not isinstance(self.accepted_count, int)
            or not isinstance(self.error_count, int)
        ):
            raise ValueError("n_screen, accepted_count, and error_count must be strict integers.")
        if self.n_screen < 0 or self.accepted_count < 0 or self.error_count < 0:
            raise ValueError("Counts must be non-negative.")
        if self.accepted_count > self.n_screen or self.error_count > self.accepted_count:
            raise ValueError(
                f"Inconsistent screening counts: k={self.error_count}, m={self.accepted_count}, n={self.n_screen}."
            )
        if not _is_finite_real(self.risk_target) or not (0.0 < float(self.risk_target) < 1.0):
            raise ValueError(f"risk_target must be in (0, 1); got {self.risk_target!r}.")
        if not _is_finite_real(self.delta) or not (0.0 < float(self.delta) < 1.0):
            raise ValueError(f"delta must be in (0, 1); got {self.delta!r}.")
        if not _is_finite_real(self.upper_bound) or not (0.0 <= float(self.upper_bound) <= 1.0):
            raise ValueError(f"upper_bound must be in [0, 1]; got {self.upper_bound!r}.")

        expected_ub = clopper_pearson_upper_bound(self.error_count, self.accepted_count, self.delta)
        if self.screening_status == "SCREENING_PASSED":
            if self.evidence_eligible is not True:
                raise ValueError(
                    "Cannot mark SCREENING_PASSED when evidence_eligible is False (synthetic/fixture/unverified)."
                )
            if not self.evidence_categories or not all(
                cat in CERTIFIABLE_EVIDENCE_CATEGORIES for cat in self.evidence_categories
            ):
                raise ValueError(
                    f"Cannot mark SCREENING_PASSED with non-empirical evidence_categories={self.evidence_categories!r}."
                )
            if self.threshold is None or not _is_finite_real(self.threshold):
                raise ValueError("Cannot mark SCREENING_PASSED without a finite threshold.")
            if self.accepted_count <= 0:
                raise ValueError("Cannot mark SCREENING_PASSED with accepted_count == 0.")
            if expected_ub > float(self.risk_target):
                raise ValueError(
                    f"Cannot mark SCREENING_PASSED: recomputed CP upper bound {expected_ub:.6f} "
                    f"exceeds risk_target {self.risk_target:.6f}."
                )
            if abs(float(self.upper_bound) - expected_ub) > 1e-9:
                raise ValueError(
                    f"upper_bound={self.upper_bound:.9f} disagrees with recomputed CP bound {expected_ub:.9f}."
                )
            if len(self.screen_record_ids) != self.n_screen:
                raise ValueError(
                    f"SCREENING_PASSED requires screen_record_ids of length n_screen={self.n_screen}; "
                    f"got {len(self.screen_record_ids)}."
                )
            if len(set(self.screen_record_ids)) != len(self.screen_record_ids):
                raise ValueError("Duplicate screen_record_ids detected in SCREENING_PASSED result.")
            if _hash_ids(self.screen_record_ids) != self.screen_record_ids_sha256:
                raise ValueError("screen_record_ids_sha256 does not match screen_record_ids.")

    def to_dict(self) -> dict[str, Any]:
        return {
            "language": self.language,
            "threshold": self.threshold,
            "screening_status": self.screening_status,
            "risk_target": self.risk_target,
            "delta": self.delta,
            "n_screen": self.n_screen,
            "accepted_count": self.accepted_count,
            "error_count": self.error_count,
            "acceptance_coverage": self.acceptance_coverage,
            "empirical_risk": self.empirical_risk,
            "upper_bound": self.upper_bound,
            "wilson_two_sided_lower": self.wilson_two_sided_lower,
            "wilson_two_sided_upper": self.wilson_two_sided_upper,
            "wilson_one_sided_upper": self.wilson_one_sided_upper,
            "screen_record_ids_sha256": self.screen_record_ids_sha256,
            "reason": self.reason,
            "is_production_certification": self.is_production_certification,
            "disclaimer": self.disclaimer,
            "evidence_eligible": self.evidence_eligible,
            "evidence_categories": list(self.evidence_categories),
            "policy_record_ids_sha256": self.policy_record_ids_sha256,
            "screen_partitions": list(self.screen_partitions),
            "taxonomy_id": self.taxonomy_id,
            "model_id": self.model_id,
            "provenance_trust_note": self.provenance_trust_note,
        }


def screen_threshold_on_risk_partition(
    records: Sequence[ProbabilityRecord],
    *,
    threshold: float | None,
    language: str | None = None,
    risk_target: float = DEFAULT_RISK_TARGET,
    delta: float = DEFAULT_FWER_ALPHA,
    policy_record_ids: Sequence[str] | None = None,
) -> SelectiveRiskScreeningResult:
    """Screen a frozen threshold on an independent partition using exact Clopper-Pearson.

    Synthetic, offline-fixture, and unverified records are structurally barred from
    reaching `SCREENING_PASSED` even when `m > 0` and `U <= risk_target`.
    """
    if not _is_finite_real(risk_target) or not (0.0 < float(risk_target) < 1.0):
        raise ValueError(f"risk_target must be in (0, 1); got {risk_target!r}.")
    if not _is_finite_real(delta) or not (0.0 < float(delta) < 1.0):
        raise ValueError(f"delta must be in (0, 1); got {delta!r}.")
    if threshold is not None and (not _is_finite_real(threshold) or not (0.0 <= float(threshold) <= 1.0)):
        raise ValueError(f"threshold must be in [0, 1] or None; got {threshold!r}.")

    for rec in records:
        if not isinstance(rec, ProbabilityRecord):
            raise ValueError("All screening records must be ProbabilityRecord instances.")
        if rec.partition is not None and rec.partition in _FORBIDDEN_SCREEN_PARTITIONS:
            raise PartitionLeakageError(
                f"Record {rec.record_id!r} belongs to forbidden partition {rec.partition!r} "
                "for risk-screening (cal-B)."
            )

    screen_ids = tuple(r.record_id for r in records)
    if len(set(screen_ids)) != len(screen_ids):
        raise ValueError("Duplicate record_id(s) detected in screening partition.")
    screen_hash = _hash_ids(screen_ids)

    policy_ids_tuple: tuple[str, ...] = ()
    policy_ids_hash: str | None = None
    if policy_record_ids is not None:
        policy_ids_tuple = tuple(policy_record_ids)
        policy_ids_hash = _hash_ids(policy_ids_tuple)
        overlap = set(policy_ids_tuple).intersection(screen_ids)
        if overlap:
            raise PartitionLeakageError(
                f"Policy-selection and risk-screening partitions overlap on {len(overlap)} "
                f"record(s) (e.g. {sorted(overlap)[:3]})."
            )

    taxonomy_id: str | None = None
    model_id: str | None = None
    evidence_categories: tuple[str, ...] = ()
    evidence_eligible = False
    screen_partitions: tuple[str | None, ...] = ()

    if records:
        languages = {r.language for r in records}
        if len(languages) != 1:
            raise ValueError(
                f"screen_threshold_on_risk_partition expects single-language records; got {sorted(languages)}."
            )
        lang = next(iter(languages))
        if language is not None and lang != language:
            raise ValueError(
                f"Language mismatch in screening partition: expected {language!r}, got {lang!r}."
            )
        taxonomies = {r.taxonomy_id for r in records}
        if len(taxonomies) != 1:
            raise ValueError(
                f"screen_threshold_on_risk_partition expects a single taxonomy; got {sorted(taxonomies)}."
            )
        taxonomy_id = next(iter(taxonomies))
        models = {r.provenance.model_id for r in records}
        if len(models) != 1:
            raise ValueError(
                f"screen_threshold_on_risk_partition expects a single model_id; got {sorted(models)}."
            )
        model_id = next(iter(models))
        missing = [r.record_id for r in records if r.gold_label is None]
        if missing:
            raise ValueError(f"All screening records must carry gold_label; missing on {missing[:5]}.")

        evidence_categories = tuple(sorted({classify_record_evidence_category(r) for r in records}))
        evidence_eligible = all(is_screening_eligible_record(r) for r in records)
        screen_partitions = tuple(sorted({r.partition for r in records}, key=lambda x: "" if x is None else x))
    else:
        lang = language or "unknown"

    if threshold is None:
        return SelectiveRiskScreeningResult(
            language=lang,
            threshold=None,
            screening_status="NOT_CERTIFIED",
            risk_target=float(risk_target),
            delta=float(delta),
            n_screen=len(records),
            accepted_count=0,
            error_count=0,
            acceptance_coverage=0.0,
            empirical_risk=None,
            upper_bound=1.0,
            wilson_two_sided_lower=0.0,
            wilson_two_sided_upper=1.0,
            wilson_one_sided_upper=1.0,
            screen_record_ids_sha256=screen_hash,
            reason="NO_THRESHOLD_SELECTED",
            evidence_eligible=evidence_eligible,
            evidence_categories=evidence_categories,
            screen_record_ids=screen_ids,
            policy_record_ids=policy_ids_tuple,
            policy_record_ids_sha256=policy_ids_hash,
            screen_partitions=screen_partitions,
            taxonomy_id=taxonomy_id,
            model_id=model_id,
        )

    if not records:
        return SelectiveRiskScreeningResult(
            language=lang,
            threshold=float(threshold),
            screening_status="NOT_CERTIFIED",
            risk_target=float(risk_target),
            delta=float(delta),
            n_screen=0,
            accepted_count=0,
            error_count=0,
            acceptance_coverage=0.0,
            empirical_risk=None,
            upper_bound=1.0,
            wilson_two_sided_lower=0.0,
            wilson_two_sided_upper=1.0,
            wilson_one_sided_upper=1.0,
            screen_record_ids_sha256=screen_hash,
            reason="EMPTY_SCREENING_PARTITION",
            evidence_eligible=False,
            evidence_categories=(),
            screen_record_ids=(),
            policy_record_ids=policy_ids_tuple,
            policy_record_ids_sha256=policy_ids_hash,
            screen_partitions=(),
            taxonomy_id=None,
            model_id=None,
        )

    accepted = [r for r in records if r.top_probability >= float(threshold)]
    m = len(accepted)
    n = len(records)
    if m == 0:
        return SelectiveRiskScreeningResult(
            language=lang,
            threshold=float(threshold),
            screening_status="NOT_CERTIFIED",
            risk_target=float(risk_target),
            delta=float(delta),
            n_screen=n,
            accepted_count=0,
            error_count=0,
            acceptance_coverage=0.0,
            empirical_risk=None,
            upper_bound=1.0,
            wilson_two_sided_lower=0.0,
            wilson_two_sided_upper=1.0,
            wilson_one_sided_upper=1.0,
            screen_record_ids_sha256=screen_hash,
            reason="ZERO_ACCEPTED_OBSERVATIONS",
            evidence_eligible=evidence_eligible,
            evidence_categories=evidence_categories,
            screen_record_ids=screen_ids,
            policy_record_ids=policy_ids_tuple,
            policy_record_ids_sha256=policy_ids_hash,
            screen_partitions=screen_partitions,
            taxonomy_id=taxonomy_id,
            model_id=model_id,
        )

    k = sum(1 for r in accepted if r.top_label != r.gold_label)
    emp_risk = k / m
    ub = clopper_pearson_upper_bound(k, m, delta)
    w_lo, w_hi2, w_hi1 = wilson_score_interval(k, m, alpha=delta)

    if not evidence_eligible:
        status: ScreeningStatus = "NOT_CERTIFIED"
        reason = "NON_EMPIRICAL_EVIDENCE_NOT_CERTIFIABLE"
    elif ub <= float(risk_target):
        status = "SCREENING_PASSED"
        reason = "CLOPPER_PEARSON_BOUND_MET"
    else:
        status = "NOT_CERTIFIED"
        reason = "INSUFFICIENT_EVIDENCE_BOUND_EXCEEDS_TARGET"

    return SelectiveRiskScreeningResult(
        language=lang,
        threshold=float(threshold),
        screening_status=status,
        risk_target=float(risk_target),
        delta=float(delta),
        n_screen=n,
        accepted_count=m,
        error_count=k,
        acceptance_coverage=m / n,
        empirical_risk=emp_risk,
        upper_bound=ub,
        wilson_two_sided_lower=w_lo,
        wilson_two_sided_upper=w_hi2,
        wilson_one_sided_upper=w_hi1,
        screen_record_ids_sha256=screen_hash,
        reason=reason,
        evidence_eligible=evidence_eligible,
        evidence_categories=evidence_categories,
        screen_record_ids=screen_ids,
        policy_record_ids=policy_ids_tuple,
        policy_record_ids_sha256=policy_ids_hash,
        screen_partitions=screen_partitions,
        taxonomy_id=taxonomy_id,
        model_id=model_id,
    )


@dataclass(frozen=True)
class ScreeningVerificationResult:
    """Independent verification outcome for a cal-B Clopper-Pearson screening artifact."""

    verified: bool
    language: str
    recomputed_upper_bound: float
    risk_target: float
    delta: float
    accepted_count: int
    error_count: int
    evidence_eligible: bool
    evidence_categories: tuple[str, ...]
    failure_reasons: tuple[str, ...]
    trust_boundary_note: str = LOCAL_PROVENANCE_TRUST_BOUNDARY_NOTE

    def to_dict(self) -> dict[str, Any]:
        return {
            "verified": self.verified,
            "language": self.language,
            "recomputed_upper_bound": self.recomputed_upper_bound,
            "risk_target": self.risk_target,
            "delta": self.delta,
            "accepted_count": self.accepted_count,
            "error_count": self.error_count,
            "evidence_eligible": self.evidence_eligible,
            "evidence_categories": list(self.evidence_categories),
            "failure_reasons": list(self.failure_reasons),
            "trust_boundary_note": self.trust_boundary_note,
        }


def verify_selective_risk_screening(
    screening: SelectiveRiskScreeningResult | None,
    *,
    expected_language: str | None = None,
    expected_risk_target: float = DEFAULT_RISK_TARGET,
    max_delta: float = DEFAULT_FWER_ALPHA,
    expected_taxonomy_id: str | None = None,
    expected_model_id: str | None = None,
    eval_record_ids: Sequence[str] | None = None,
    policy_record_ids: Sequence[str] | None = None,
    cal_b_records: Sequence[ProbabilityRecord] | None = None,
    require_cal_b_partition_tag: bool = False,
) -> ScreeningVerificationResult:
    """Recompute and verify independent cal-B Clopper-Pearson screening evidence."""
    if not isinstance(screening, SelectiveRiskScreeningResult):
        return ScreeningVerificationResult(
            verified=False,
            language=expected_language or "unknown",
            recomputed_upper_bound=1.0,
            risk_target=float(expected_risk_target),
            delta=float(max_delta),
            accepted_count=0,
            error_count=0,
            evidence_eligible=False,
            evidence_categories=(),
            failure_reasons=("MISSING_SCREENING_EVIDENCE",),
        )

    failures: list[str] = []
    if expected_language is not None and screening.language != expected_language:
        failures.append("SCREENING_LANGUAGE_MISMATCH")
    if not math.isclose(float(screening.risk_target), float(expected_risk_target), abs_tol=1e-12):
        failures.append("SCREENING_RISK_TARGET_MISMATCH")
    if not _is_finite_real(screening.delta) or not (0.0 < float(screening.delta) <= float(max_delta) + 1e-12):
        failures.append("INVALID_SCREENING_DELTA")
    if screening.threshold is None or not _is_finite_real(screening.threshold) or not (0.0 <= float(screening.threshold) <= 1.0):
        failures.append("MISSING_OR_INVALID_THRESHOLD")

    if expected_taxonomy_id is not None and screening.taxonomy_id is not None and screening.taxonomy_id != expected_taxonomy_id:
        failures.append("SCREENING_TAXONOMY_MISMATCH")
    if expected_model_id is not None and screening.model_id is not None and screening.model_id != expected_model_id:
        failures.append("SCREENING_MODEL_MISMATCH")

    if screening.accepted_count <= 0:
        failures.append("ZERO_ACCEPTED_SCREENING_OBSERVATIONS")
        recomputed_ub = 1.0
    else:
        recomputed_ub = clopper_pearson_upper_bound(
            screening.error_count, screening.accepted_count, screening.delta
        )
        if abs(recomputed_ub - float(screening.upper_bound)) > 1e-9:
            failures.append("SCREENING_UPPER_BOUND_TAMPERED")
        if recomputed_ub > float(expected_risk_target):
            failures.append("SCREENING_UPPER_BOUND_EXCEEDS_TARGET")
        expected_emp = screening.error_count / screening.accepted_count
        if screening.empirical_risk is None or abs(float(screening.empirical_risk) - expected_emp) > 1e-9:
            failures.append("SCREENING_EMPIRICAL_RISK_MISMATCH")
        if screening.n_screen > 0:
            expected_cov = screening.accepted_count / screening.n_screen
            if abs(float(screening.acceptance_coverage) - expected_cov) > 1e-9:
                failures.append("SCREENING_COVERAGE_MISMATCH")

    if screening.screening_status != "SCREENING_PASSED":
        failures.append("SCREENING_STATUS_NOT_PASSED")

    if (
        screening.evidence_eligible is not True
        or not screening.evidence_categories
        or not all(cat in CERTIFIABLE_EVIDENCE_CATEGORIES for cat in screening.evidence_categories)
    ):
        failures.append("NON_EMPIRICAL_SCREENING_EVIDENCE")

    if require_cal_b_partition_tag:
        if not screening.screen_partitions or not all(
            p in _VALID_CAL_B_PARTITIONS for p in screening.screen_partitions
        ):
            failures.append("INVALID_OR_MISSING_CAL_B_PARTITION_TAG")

    if screening.screen_record_ids:
        if len(screening.screen_record_ids) != screening.n_screen:
            failures.append("SCREENING_RECORD_IDS_LENGTH_MISMATCH")
        if len(set(screening.screen_record_ids)) != len(screening.screen_record_ids):
            failures.append("DUPLICATE_SCREENING_RECORD_IDS")
        if _hash_ids(screening.screen_record_ids) != screening.screen_record_ids_sha256:
            failures.append("SCREENING_RECORD_IDS_HASH_MISMATCH")
        screen_id_set = set(screening.screen_record_ids)
        if eval_record_ids is not None and screen_id_set.intersection(eval_record_ids):
            failures.append("CAL_B_TEST_PARTITION_LEAKAGE")
        effective_policy_ids = (
            tuple(policy_record_ids) if policy_record_ids is not None else screening.policy_record_ids
        )
        if effective_policy_ids and screen_id_set.intersection(effective_policy_ids):
            failures.append("CAL_A_CAL_B_PARTITION_LEAKAGE")
        if eval_record_ids is not None and effective_policy_ids and set(effective_policy_ids).intersection(eval_record_ids):
            failures.append("CAL_A_TEST_PARTITION_LEAKAGE")
    elif screening.n_screen > 0 or eval_record_ids is not None:
        failures.append("MISSING_SCREENING_RECORD_IDS_FOR_DISJOINTNESS_CHECK")

    if cal_b_records is not None:
        try:
            recomputed = screen_threshold_on_risk_partition(
                cal_b_records,
                threshold=screening.threshold,
                language=expected_language or screening.language,
                risk_target=expected_risk_target,
                delta=screening.delta,
                policy_record_ids=policy_record_ids if policy_record_ids is not None else (
                    screening.policy_record_ids or None
                ),
            )
            if (
                recomputed.n_screen != screening.n_screen
                or recomputed.accepted_count != screening.accepted_count
                or recomputed.error_count != screening.error_count
                or recomputed.screen_record_ids_sha256 != screening.screen_record_ids_sha256
                or recomputed.evidence_eligible != screening.evidence_eligible
                or abs(recomputed.upper_bound - float(screening.upper_bound)) > 1e-9
            ):
                failures.append("SCREENING_RECOMPUTATION_MISMATCH")
        except (ValueError, PartitionLeakageError):
            failures.append("CAL_B_RECORDS_VALIDATION_FAILED")

    dedup_failures = tuple(dict.fromkeys(failures))
    return ScreeningVerificationResult(
        verified=(len(dedup_failures) == 0),
        language=screening.language,
        recomputed_upper_bound=recomputed_ub,
        risk_target=float(expected_risk_target),
        delta=float(screening.delta),
        accepted_count=screening.accepted_count,
        error_count=screening.error_count,
        evidence_eligible=screening.evidence_eligible,
        evidence_categories=screening.evidence_categories,
        failure_reasons=dedup_failures,
    )


@dataclass(frozen=True)
class SimultaneousScreeningReport:
    """Simultaneous 4-language Bonferroni-adjusted screening report (plus per-language view)."""

    primary_languages: tuple[str, ...]
    risk_target: float
    fwer_alpha: float
    delta_simultaneous: float
    delta_individual: float
    selections: Mapping[str, ThresholdSelectionResult]
    simultaneous_results: Mapping[str, SelectiveRiskScreeningResult]
    individual_results: Mapping[str, SelectiveRiskScreeningResult]
    all_simultaneous_passed: bool
    disclaimer: str = SCREENING_DISCLAIMER

    def to_dict(self) -> dict[str, Any]:
        return {
            "primary_languages": list(self.primary_languages),
            "risk_target": self.risk_target,
            "fwer_alpha": self.fwer_alpha,
            "delta_simultaneous": self.delta_simultaneous,
            "delta_individual": self.delta_individual,
            "selections": {k: v.to_dict() for k, v in self.selections.items()},
            "simultaneous_results": {k: v.to_dict() for k, v in self.simultaneous_results.items()},
            "individual_results": {k: v.to_dict() for k, v in self.individual_results.items()},
            "all_simultaneous_passed": self.all_simultaneous_passed,
            "disclaimer": self.disclaimer,
        }


def screen_multilingual_simultaneous(
    policy_records: Sequence[ProbabilityRecord],
    screen_records: Sequence[ProbabilityRecord],
    *,
    primary_languages: Sequence[str] = ("en-US", "kn-IN", "ta-IN", "hi-IN"),
    risk_target: float = DEFAULT_RISK_TARGET,
    fwer_alpha: float = DEFAULT_FWER_ALPHA,
    selection_risk_cap: float = DEFAULT_SELECTION_RISK_CAP,
    min_accepted: int = DEFAULT_MIN_ACCEPTED,
    grid: Sequence[float] | None = None,
) -> SimultaneousScreeningReport:
    """Run independent policy selection and simultaneous Bonferroni risk screening."""
    langs = tuple(primary_languages)
    if not langs:
        raise ValueError("primary_languages must be non-empty.")
    if len(set(langs)) != len(langs):
        raise ValueError(f"Duplicate language(s) in primary_languages: {langs!r}.")

    if set(langs) == {"en-US", "kn-IN", "ta-IN", "hi-IN"} and (
        fwer_alpha != DEFAULT_FWER_ALPHA or risk_target != DEFAULT_RISK_TARGET
    ):
        raise ValueError("Joint four-language screening uses frozen risk and FWER")
    overlap = {r.record_id for r in policy_records} & {r.record_id for r in screen_records}
    if overlap:
        raise PartitionLeakageError("Cross-locale cal-A/cal-B overlap")
    delta_sim = float(fwer_alpha) / len(langs)
    delta_ind = float(fwer_alpha)

    policy_by_lang: dict[str, list[ProbabilityRecord]] = {l: [] for l in langs}
    screen_by_lang: dict[str, list[ProbabilityRecord]] = {l: [] for l in langs}
    for r in policy_records:
        if r.language in policy_by_lang:
            policy_by_lang[r.language].append(r)
    for r in screen_records:
        if r.language in screen_by_lang:
            screen_by_lang[r.language].append(r)

    selections: dict[str, ThresholdSelectionResult] = {}
    sim_results: dict[str, SelectiveRiskScreeningResult] = {}
    ind_results: dict[str, SelectiveRiskScreeningResult] = {}

    for lang in langs:
        sel = select_threshold_on_policy_partition(
            policy_by_lang[lang],
            language=lang,
            grid=grid,
            selection_risk_cap=selection_risk_cap,
            min_accepted=min_accepted,
        )
        selections[lang] = sel
        sim_results[lang] = screen_threshold_on_risk_partition(
            screen_by_lang[lang],
            threshold=sel.selected_threshold,
            language=lang,
            risk_target=risk_target,
            delta=delta_sim,
            policy_record_ids=sel.policy_record_ids,
        )
        ind_results[lang] = screen_threshold_on_risk_partition(
            screen_by_lang[lang],
            threshold=sel.selected_threshold,
            language=lang,
            risk_target=risk_target,
            delta=delta_ind,
            policy_record_ids=sel.policy_record_ids,
        )

    all_passed = all(res.screening_status == "SCREENING_PASSED" for res in sim_results.values())
    return SimultaneousScreeningReport(
        primary_languages=langs,
        risk_target=risk_target,
        fwer_alpha=fwer_alpha,
        delta_simultaneous=delta_sim,
        delta_individual=delta_ind,
        selections=selections,
        simultaneous_results=sim_results,
        individual_results=ind_results,
        all_simultaneous_passed=all_passed,
    )
