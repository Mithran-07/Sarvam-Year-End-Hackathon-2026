"""Frozen P0 statistical protocol criteria (per Approval Record 21 & specs/).

Preserves without modification:
  - 5% selective-risk certification target (Clopper-Pearson on disjoint cal-B)
  - 7.5% held-out test Wilson 95% upper-bound evidence acceptance criterion
  - Conformal alpha = 0.10 (APS primary, LAC comparator; 0.05 sensitivity)
  - Coverage-recovery claim bar (>= 10 pp in >= 2 DISTINCT eligible Indic languages,
    paired-bootstrap 95% CI lower bound > 5 pp, held-out Wilson upper bound <= 7.5%,
    AND independent cal-B Clopper-Pearson screening pass U <= 5.0%, m > 0)
  - Method B vs A monotonicity audit margins (|dAURC| <= 0.005, |dCov| <= 0.02)
  - Pilot authorization limits (48 calls / 5 credits — NOT permission to resume live runs)

Trust-boundary note:
Structural record typing and local unsigned provenance prevent accidental or API-level
promotion of synthetic/fixture records into empirical claims, but local unsigned
provenance does NOT defend against a malicious producer with local code/file access.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import numpy as np
from scipy.stats import spearmanr

from . import p0_evidence
from .p0_evidence import FrozenP0Plan, INDIC_DELTA, INDIC_FAMILY, PRIMARY_LOCALES
from conformaindic.science.metrics import (
    EvidenceTag,
    compute_risk_coverage_curve,
    paired_bootstrap_ci,
)
from conformaindic.science.probability import ProbabilityRecord, ResponseProvenance
from conformaindic.science.selective_risk import (
    LOCAL_PROVENANCE_TRUST_BOUNDARY_NOTE,
    PartitionLeakageError,
    SelectiveRiskScreeningResult,
    classify_record_evidence_category,
    is_claim_eligible_record,
    verify_selective_risk_screening,
    wilson_score_interval,
)

FROZEN_RISK_TARGET = 0.05
FROZEN_HELD_OUT_WILSON_UPPER = 0.075
FROZEN_WILSON_ALPHA = 0.05
FROZEN_CONFORMAL_ALPHA = 0.10
FROZEN_CONFORMAL_SENSITIVITY_ALPHA = 0.05
FROZEN_CONFORMAL_PRIMARY_METHOD = "aps"
FROZEN_CONFORMAL_COMPARATOR_METHOD = "lac"
FROZEN_PRIMARY_LANGUAGES = PRIMARY_LOCALES
FROZEN_INDIC_LANGUAGES = INDIC_FAMILY
FROZEN_COVERAGE_RECOVERY_MIN_PP = 0.10
FROZEN_COVERAGE_RECOVERY_CI_LOWER_PP = 0.05
FROZEN_MIN_INDIC_LANGUAGES = 2
FROZEN_BASELINE_FIXED_THRESHOLD = 0.90
FROZEN_BOOTSTRAP_SEED = 20261229
FROZEN_BOOTSTRAP_RESAMPLES = 10000
FROZEN_BOOTSTRAP_ALPHA = 0.05
FROZEN_MONOTONICITY_AURC_MARGIN = 0.005
FROZEN_MONOTONICITY_COV_MARGIN = 0.02
FROZEN_PILOT_MAX_CALLS = 48
FROZEN_PILOT_MAX_CREDITS = 5.0

_PRIMARY_LANGUAGE_SET: frozenset[str] = frozenset(FROZEN_PRIMARY_LANGUAGES)
_INDIC_LANGUAGE_SET: frozenset[str] = frozenset(FROZEN_INDIC_LANGUAGES)
_FORBIDDEN_EVAL_PARTITIONS: frozenset[str] = frozenset(
    {"cal", "cal_a", "cal_b", "dev", "policy", "screen", "risk_screen", "train", "pilot", "pilot_train"}
)
_VALID_HELD_OUT_PARTITIONS: frozenset[str] = frozenset({"test", "held_out_eval"})
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_PLACEHOLDER_EXACT: frozenset[str] = frozenset(
    {"", "placeholder", "todo", "tbd", "test", "dummy", "fake", "unknown", "none", "null", "changeme", "xxx", "n/a"}
)
_PLACEHOLDER_SUBSTRINGS: tuple[str, ...] = ("placeholder", "uncollected", "todo", "changeme")

WILSON_CRITERION_DISCLAIMER = (
    "The 7.5% held-out Wilson 95% upper bound is a test-evidence acceptance criterion ONLY. "
    "It is strictly weaker than and NEVER certifies the 5% calibration selective-risk target."
)


def _is_finite_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _assert_frozen_float(name: str, value: Any, expected: float) -> None:
    if not _is_finite_number(value) or not math.isclose(float(value), expected, abs_tol=1e-12, rel_tol=0.0):
        raise ValueError(
            f"Cannot override frozen protocol parameter {name}={expected!r} (got {value!r})."
        )


def _assert_frozen_int(name: str, value: Any, expected: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value != expected:
        raise ValueError(
            f"Cannot override frozen protocol parameter {name}={expected!r} (got {value!r})."
        )


def _is_placeholder_string(value: Any) -> bool:
    if not isinstance(value, str):
        return True
    stripped = value.strip()
    low = stripped.lower()
    if low in _PLACEHOLDER_EXACT:
        return True
    return any(sub in low for sub in _PLACEHOLDER_SUBSTRINGS)


def _validate_binding_value(name: str, value: str, *, require_sha256: bool = False) -> None:
    if not isinstance(value, str) or _is_placeholder_string(value):
        raise ValueError(f"Invalid or placeholder protocol/dataset binding for {name}: {value!r}.")
    if require_sha256 and not _SHA256_RE.match(value):
        raise ValueError(f"{name} must be a 64-character lowercase hex SHA-256 digest; got {value!r}.")


def _validate_bool_mask(name: str, mask: Sequence[bool], expected_len: int) -> list[bool]:
    if isinstance(mask, (str, bytes)):
        raise ValueError(f"{name} must be a sequence of booleans, not {type(mask).__name__}.")
    items = list(mask)
    if len(items) != expected_len:
        raise ValueError(
            f"Mask length mismatch for {name}: expected {expected_len}, got {len(items)}."
        )
    for idx, val in enumerate(items):
        if not isinstance(val, bool):
            raise ValueError(
                f"{name}[{idx}] must be a strict bool; got {type(val).__name__} ({val!r})."
            )
    return items


def _validate_canonical_indic_languages(indic_languages: Sequence[str]) -> tuple[str, ...]:
    if isinstance(indic_languages, (str, bytes)):
        raise ValueError("indic_languages must be a sequence of canonical BCP-47 language codes.")
    langs = tuple(indic_languages)
    if not langs:
        raise ValueError("indic_languages must be non-empty.")
    for lang in langs:
        if not isinstance(lang, str) or lang != lang.strip() or not lang:
            raise ValueError(f"Non-canonical language code in indic_languages: {lang!r}.")
    if len(set(langs)) != len(langs):
        seen: set[str] = set()
        dups = [l for l in langs if (l in seen or seen.add(l))]  # type: ignore[func-returns-value]
        raise ValueError(
            f"Duplicate language(s) forbidden in indic_languages: {sorted(set(dups))}."
        )
    if "en-US" in langs:
        raise ValueError(
            "'en-US' is NOT an Indic language and must never be counted toward the Indic claim bar."
        )
    unsupported = [l for l in langs if l not in _INDIC_LANGUAGE_SET]
    if unsupported:
        raise ValueError(
            f"Unsupported or non-canonical Indic language(s): {unsupported}; "
            f"allowed canonical Indic languages are {FROZEN_INDIC_LANGUAGES}."
        )
    if len(langs) < FROZEN_MIN_INDIC_LANGUAGES:
        raise ValueError(
            f"At least {FROZEN_MIN_INDIC_LANGUAGES} distinct eligible Indic languages are required; "
            f"got {len(langs)} ({langs})."
        )
    return langs


def _validate_mapping_language_keys(name: str, mapping: Mapping[str, Any]) -> None:
    if not isinstance(mapping, Mapping):
        raise ValueError(f"{name} must be a mapping keyed by canonical language code.")
    bad = [
        k for k in mapping.keys()
        if not isinstance(k, str) or k not in _PRIMARY_LANGUAGE_SET
    ]
    if bad:
        raise ValueError(
            f"Unsupported or non-canonical language key(s) in {name}: {bad}; "
            f"allowed canonical primary languages are {FROZEN_PRIMARY_LANGUAGES}."
        )


@dataclass(frozen=True)
class HeldOutTestCriterionResult:
    """Result of the pre-registered 7.5% held-out Wilson 95% upper-bound criterion."""

    n_total: int
    n_accepted: int
    n_errors_accepted: int
    acceptance_coverage: float
    empirical_risk: float | None
    wilson_two_sided_lower: float
    wilson_two_sided_upper: float
    wilson_one_sided_upper: float
    max_wilson_upper: float
    passed: bool
    reason: str
    disclaimer: str = WILSON_CRITERION_DISCLAIMER

    def to_dict(self) -> dict[str, Any]:
        return {
            "n_total": self.n_total,
            "n_accepted": self.n_accepted,
            "n_errors_accepted": self.n_errors_accepted,
            "acceptance_coverage": self.acceptance_coverage,
            "empirical_risk": self.empirical_risk,
            "wilson_two_sided_lower": self.wilson_two_sided_lower,
            "wilson_two_sided_upper": self.wilson_two_sided_upper,
            "wilson_one_sided_upper": self.wilson_one_sided_upper,
            "max_wilson_upper": self.max_wilson_upper,
            "passed": self.passed,
            "reason": self.reason,
            "disclaimer": self.disclaimer,
        }


def evaluate_held_out_test_criterion(
    records: Sequence[ProbabilityRecord],
    accepted_mask: Sequence[bool],
    *,
    max_wilson_upper: float = FROZEN_HELD_OUT_WILSON_UPPER,
    alpha: float = FROZEN_WILSON_ALPHA,
    expected_language: str | None = None,
) -> HeldOutTestCriterionResult:
    """Evaluate observed held-out selective risk against the frozen 7.5% Wilson upper bound."""
    _assert_frozen_float("max_wilson_upper", max_wilson_upper, FROZEN_HELD_OUT_WILSON_UPPER)
    _assert_frozen_float("alpha", alpha, FROZEN_WILSON_ALPHA)

    mask = _validate_bool_mask("accepted_mask", accepted_mask, len(records))
    if not records:
        return HeldOutTestCriterionResult(
            n_total=0,
            n_accepted=0,
            n_errors_accepted=0,
            acceptance_coverage=0.0,
            empirical_risk=None,
            wilson_two_sided_lower=0.0,
            wilson_two_sided_upper=1.0,
            wilson_one_sided_upper=1.0,
            max_wilson_upper=FROZEN_HELD_OUT_WILSON_UPPER,
            passed=False,
            reason="EMPTY_EVALUATION_SET",
        )

    for rec in records:
        if not isinstance(rec, ProbabilityRecord):
            raise ValueError("All evaluation records must be ProbabilityRecord instances.")
        if rec.partition is not None and rec.partition in _FORBIDDEN_EVAL_PARTITIONS:
            raise PartitionLeakageError(
                f"Record {rec.record_id!r} belongs to non-test partition {rec.partition!r}."
            )

    ids = [r.record_id for r in records]
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate record_id(s) detected in held-out evaluation records.")

    langs = {r.language for r in records}
    if len(langs) != 1:
        raise ValueError(
            f"evaluate_held_out_test_criterion expects single-language records; got {sorted(langs)}."
        )
    rec_lang = next(iter(langs))
    if expected_language is not None and rec_lang != expected_language:
        raise ValueError(
            f"Language mismatch in evaluation records: expected {expected_language!r}, got {rec_lang!r}."
        )

    missing = [r.record_id for r in records if r.gold_label is None]
    if missing:
        raise ValueError(f"All evaluation records must carry gold_label; missing on {missing[:5]}.")

    n_total = len(records)
    m = sum(1 for a in mask if a)
    if m == 0:
        return HeldOutTestCriterionResult(
            n_total=n_total,
            n_accepted=0,
            n_errors_accepted=0,
            acceptance_coverage=0.0,
            empirical_risk=None,
            wilson_two_sided_lower=0.0,
            wilson_two_sided_upper=1.0,
            wilson_one_sided_upper=1.0,
            max_wilson_upper=FROZEN_HELD_OUT_WILSON_UPPER,
            passed=False,
            reason="ZERO_ACCEPTED_OBSERVATIONS",
        )

    k = sum(1 for r, a in zip(records, mask) if a and r.top_label != r.gold_label)
    lo_2, hi_2, hi_1 = wilson_score_interval(k, m, alpha=FROZEN_WILSON_ALPHA)
    passed = hi_2 <= FROZEN_HELD_OUT_WILSON_UPPER
    return HeldOutTestCriterionResult(
        n_total=n_total,
        n_accepted=m,
        n_errors_accepted=k,
        acceptance_coverage=m / n_total,
        empirical_risk=k / m,
        wilson_two_sided_lower=lo_2,
        wilson_two_sided_upper=hi_2,
        wilson_one_sided_upper=hi_1,
        max_wilson_upper=FROZEN_HELD_OUT_WILSON_UPPER,
        passed=passed,
        reason="WILSON_UPPER_BOUND_MET" if passed else "WILSON_UPPER_BOUND_EXCEEDS_7_5_PCT",
    )


@dataclass(frozen=True)
class LanguageClaimCheck:
    language: str
    method_a_coverage: float
    baseline_90_coverage: float
    coverage_recovery_pp: float
    ci_lower_pp: float
    ci_upper_pp: float
    held_out_test: HeldOutTestCriterionResult
    qualifies: bool
    descriptive_ci_95: tuple[float, float] = (0.0, 0.0)
    diagnostic_pass: bool = False
    recovery_bar_met: bool = False
    screening_verified: bool = False
    screening_result: SelectiveRiskScreeningResult | None = None
    screening_failure_reasons: tuple[str, ...] = ()
    eval_evidence_categories: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "language": self.language,
            "method_a_coverage": self.method_a_coverage,
            "baseline_90_coverage": self.baseline_90_coverage,
            "coverage_recovery_pp": self.coverage_recovery_pp,
            "ci_lower_pp": self.ci_lower_pp,
            "ci_upper_pp": self.ci_upper_pp,
            "simultaneous_interval_confidence": 1 - INDIC_DELTA,
            "descriptive_ci_95": list(self.descriptive_ci_95),
            "diagnostic_pass": self.diagnostic_pass,
            "held_out_test": self.held_out_test.to_dict(),
            "recovery_bar_met": self.recovery_bar_met,
            "screening_verified": self.screening_verified,
            "screening_result": self.screening_result.to_dict() if self.screening_result is not None else None,
            "screening_failure_reasons": list(self.screening_failure_reasons),
            "eval_evidence_categories": list(self.eval_evidence_categories),
            "qualifies": self.qualifies,
        }


@dataclass(frozen=True)
class P0ClaimEvaluationReport:
    evidence_tag: EvidenceTag
    per_indic_language: Mapping[str, LanguageClaimCheck]
    qualifying_languages: tuple[str, ...]
    qualifying_count: int
    min_required_languages: int
    claim_supported: bool
    status: str
    disclaimer: str = WILSON_CRITERION_DISCLAIMER
    recovery_only_languages: tuple[str, ...] = ()
    evidence_verified: bool = False
    evidence_blocker: str | None = None
    claim_wording: str = ""
    provenance_trust_note: str = LOCAL_PROVENANCE_TRUST_BOUNDARY_NOTE

    def to_dict(self) -> dict[str, Any]:
        return {
            "evidence_tag": self.evidence_tag.value,
            "per_indic_language": {k: v.to_dict() for k, v in self.per_indic_language.items()},
            "qualifying_languages": list(self.qualifying_languages),
            "qualifying_count": self.qualifying_count,
            "recovery_only_languages": list(self.recovery_only_languages),
            "min_required_languages": self.min_required_languages,
            "evidence_verified": self.evidence_verified,
            "evidence_blocker": self.evidence_blocker,
            "claim_supported": self.claim_supported,
            "status": self.status,
            "claim_wording": self.claim_wording,
            "disclaimer": self.disclaimer,
            "provenance_trust_note": self.provenance_trust_note,
        }


def evaluate_p0_claim_bar(
    eval_records_by_lang: Mapping[str, Sequence[ProbabilityRecord]],
    method_a_accepted_by_lang: Mapping[str, Sequence[bool]],
    baseline_90_accepted_by_lang: Mapping[str, Sequence[bool]],
    *,
    evidence_tag: EvidenceTag,
    screening_by_lang: Mapping[str, SelectiveRiskScreeningResult] | None = None,
    cal_b_records_by_lang: Mapping[str, Sequence[ProbabilityRecord]] | None = None,
    cal_a_records_by_lang: Mapping[str, Sequence[ProbabilityRecord]] | None = None,
    frozen_plan: FrozenP0Plan | None = None,
    error_masks_by_lang: Mapping[str, Sequence[bool]] | None = None,
    cal_a_record_ids_by_lang: Mapping[str, Sequence[str]] | None = None,
    pilot_train_ids: Sequence[str] | None = None,
    indic_languages: Sequence[str] = FROZEN_INDIC_LANGUAGES,
    min_recovery_pp: float = FROZEN_COVERAGE_RECOVERY_MIN_PP,
    min_ci_lower_pp: float = FROZEN_COVERAGE_RECOVERY_CI_LOWER_PP,
    min_indic_languages: int = FROZEN_MIN_INDIC_LANGUAGES,
    max_wilson_upper: float = FROZEN_HELD_OUT_WILSON_UPPER,
    risk_target: float = FROZEN_RISK_TARGET,
    expected_taxonomy_id: str | None = None,
    expected_model_id: str | None = None,
    expected_prompt_sha256: str | None = None,
    dataset_version: str | None = None,
    protocol_manifest_sha256: str | None = None,
    seed: int = FROZEN_BOOTSTRAP_SEED,
    n_resamples: int = FROZEN_BOOTSTRAP_RESAMPLES,
) -> P0ClaimEvaluationReport:
    """Evaluate diagnostic gates and require an approved, replayed plan for a P0 claim.

    Invalid masks and explicitly contradictory inputs raise ValueError.
    Missing evidence and failed replay return an unsupported report.
    """
    if not isinstance(evidence_tag, EvidenceTag):
        raise ValueError(f"evidence_tag must be an EvidenceTag enum; got {evidence_tag!r}.")

    # F1: Reject any caller override of frozen protocol claim constants.
    _assert_frozen_float("min_recovery_pp", min_recovery_pp, FROZEN_COVERAGE_RECOVERY_MIN_PP)
    _assert_frozen_float("min_ci_lower_pp", min_ci_lower_pp, FROZEN_COVERAGE_RECOVERY_CI_LOWER_PP)
    _assert_frozen_int("min_indic_languages", min_indic_languages, FROZEN_MIN_INDIC_LANGUAGES)
    _assert_frozen_float("max_wilson_upper", max_wilson_upper, FROZEN_HELD_OUT_WILSON_UPPER)
    _assert_frozen_float("risk_target", risk_target, FROZEN_RISK_TARGET)

    is_claimed_held_out = evidence_tag == EvidenceTag.HELD_OUT_EVAL
    if is_claimed_held_out:
        _assert_frozen_int("seed", seed, FROZEN_BOOTSTRAP_SEED)
        _assert_frozen_int("n_resamples", n_resamples, FROZEN_BOOTSTRAP_RESAMPLES)
    else:
        if isinstance(seed, bool) or not isinstance(seed, int):
            raise ValueError("seed must be an integer.")
        if isinstance(n_resamples, bool) or not isinstance(n_resamples, int) or n_resamples < 100:
            raise ValueError("n_resamples must be an integer >= 100.")

    # F1: Enforce canonical distinct Indic languages; never allow duplicates, en-US, or unsupported codes.
    canonical_indic = _validate_canonical_indic_languages(indic_languages)

    _validate_mapping_language_keys("eval_records_by_lang", eval_records_by_lang)
    _validate_mapping_language_keys("method_a_accepted_by_lang", method_a_accepted_by_lang)
    _validate_mapping_language_keys("baseline_90_accepted_by_lang", baseline_90_accepted_by_lang)
    if screening_by_lang is not None:
        _validate_mapping_language_keys("screening_by_lang", screening_by_lang)
    if cal_b_records_by_lang is not None:
        _validate_mapping_language_keys("cal_b_records_by_lang", cal_b_records_by_lang)
    if cal_a_record_ids_by_lang is not None:
        _validate_mapping_language_keys("cal_a_record_ids_by_lang", cal_a_record_ids_by_lang)

    # F3: Validate optional protocol/dataset bindings when supplied.
    if expected_taxonomy_id is not None:
        _validate_binding_value("expected_taxonomy_id", expected_taxonomy_id)
    if expected_model_id is not None:
        _validate_binding_value("expected_model_id", expected_model_id)
    if expected_prompt_sha256 is not None:
        _validate_binding_value("expected_prompt_sha256", expected_prompt_sha256, require_sha256=True)
    if dataset_version is not None:
        _validate_binding_value("dataset_version", dataset_version)
    if protocol_manifest_sha256 is not None:
        _validate_binding_value("protocol_manifest_sha256", protocol_manifest_sha256, require_sha256=True)

    evidence_blocker = "MISSING_FROZEN_PLAN"
    verified_plan = False
    groups = {}
    if frozen_plan is not None and is_claimed_held_out:
        evidence_blocker = "MISSING_CALIBRATION_EVIDENCE"
        if cal_a_records_by_lang and cal_b_records_by_lang and screening_by_lang:
            try:
                if set(canonical_indic) != set(INDIC_FAMILY):
                    raise ValueError("Incomplete Indic family")
                bindings = (expected_taxonomy_id, expected_model_id, expected_prompt_sha256,
                            dataset_version, protocol_manifest_sha256)
                frozen = ("massive-1.1-intents-60", frozen_plan.model_id, frozen_plan.prompt_sha256,
                          frozen_plan.dataset_version, frozen_plan.protocol_manifest_sha256)
                if any(v is not None and v != f for v, f in zip(bindings, frozen)):
                    raise ValueError("Inconsistent caller bindings")
                if any(set(m) != set(PRIMARY_LOCALES) for m in (
                    method_a_accepted_by_lang, baseline_90_accepted_by_lang
                )) or (error_masks_by_lang is not None and set(error_masks_by_lang) != set(PRIMARY_LOCALES)):
                    raise ValueError("Incomplete paired evaluation masks")
                p0_evidence.replay_p0_evidence(
                    frozen_plan, cal_a_records_by_lang, cal_b_records_by_lang,
                    eval_records_by_lang, screening_by_lang,
                )
                if cal_a_record_ids_by_lang is not None and any(
                    set(cal_a_record_ids_by_lang.get(lang, ())) != {i.record_id for i in frozen_plan.cal_a}
                    for lang in PRIMARY_LOCALES
                ):
                    raise ValueError("Conflicting cal-A IDs")
                if pilot_train_ids:
                    assert_partition_disjointness(
                        [i.record_id for i in frozen_plan.cal_a + frozen_plan.cal_b],
                        [i.record_id for i in frozen_plan.test], pilot_train_ids=pilot_train_ids,
                    )
                english = eval_records_by_lang["en-US"]
                selection = p0_evidence.select_threshold_on_policy_partition(cal_a_records_by_lang["en-US"])
                tau = selection.selected_threshold
                for mapping, cutoff in ((method_a_accepted_by_lang, tau), (baseline_90_accepted_by_lang, 0.90)):
                    mask = _validate_bool_mask("English", mapping["en-US"], len(english))
                    if mask != [cutoff is not None and r.top_probability >= cutoff for r in english]:
                        raise ValueError("English acceptance mask mismatch")
                if error_masks_by_lang is not None and _validate_bool_mask(
                    "English errors", error_masks_by_lang["en-US"], len(english)
                ) != [r.top_label != r.gold_label for r in english]:
                    raise ValueError("English error mask mismatch")
                groups = {i.record_id: i.duplicate_group for i in frozen_plan.test}
                verified_plan = frozen_plan.digest() == p0_evidence.APPROVED_PLAN_SHA256
                evidence_blocker = None if verified_plan else "UNAPPROVED_SAMPLE_POLICY"
            except (ValueError, TypeError, AttributeError, KeyError) as exc:
                return P0ClaimEvaluationReport(
                    evidence_tag=evidence_tag, per_indic_language={}, qualifying_languages=(),
                    qualifying_count=0, min_required_languages=FROZEN_MIN_INDIC_LANGUAGES,
                    claim_supported=False, status="EVIDENCE_REPLAY_FAILED",
                    evidence_blocker=f"EVIDENCE_REPLAY_FAILED: {exc}",
                    claim_wording="Unsupported: frozen evidence could not be replayed.",
                )

    checks: dict[str, LanguageClaimCheck] = {}
    qualifying: list[str] = []
    recovery_only: list[str] = []
    all_eval_empirical = True
    observed_taxonomies: set[str] = set()
    observed_models: set[str] = set()
    all_cal_ids: list[str] = []
    all_test_ids: list[str] = []

    for lang in canonical_indic:
        raw_recs = eval_records_by_lang.get(lang)
        if not raw_recs:
            raise ValueError(f"Missing evaluation records for Indic language {lang!r}.")
        recs = list(raw_recs)
        raw_acc_a = method_a_accepted_by_lang.get(lang)
        raw_acc_b = baseline_90_accepted_by_lang.get(lang)
        if raw_acc_a is None or raw_acc_b is None:
            raise ValueError(f"Missing acceptance mask(s) for Indic language {lang!r}.")

        acc_a = _validate_bool_mask(f"method_a_accepted_by_lang[{lang!r}]", raw_acc_a, len(recs))
        acc_b = _validate_bool_mask(f"baseline_90_accepted_by_lang[{lang!r}]", raw_acc_b, len(recs))

        # F3: Record type, language membership, duplicate IDs, partition, provenance, taxonomy/model binding.
        seen_ids: set[str] = set()
        eval_categories_set: set[str] = set()
        lang_eval_empirical = True
        for r in recs:
            if not isinstance(r, ProbabilityRecord):
                raise ValueError(f"Non-ProbabilityRecord entry in eval_records_by_lang[{lang!r}].")
            if r.language != lang:
                raise ValueError(
                    f"Language membership mismatch in eval_records_by_lang[{lang!r}]: "
                    f"record {r.record_id!r} has language {r.language!r}."
                )
            if r.record_id in seen_ids:
                raise ValueError(
                    f"Duplicate record_id {r.record_id!r} detected in eval_records_by_lang[{lang!r}]."
                )
            seen_ids.add(r.record_id)
            if r.partition is not None and r.partition in _FORBIDDEN_EVAL_PARTITIONS:
                raise PartitionLeakageError(
                    f"Calibration/train partition record {r.record_id!r} (partition={r.partition!r}) "
                    f"leaked into eval_records_by_lang[{lang!r}]."
                )
            if not isinstance(r.provenance, ResponseProvenance):
                raise ValueError(f"Corrupted/missing provenance on record {r.record_id!r}.")
            observed_taxonomies.add(r.taxonomy_id)
            observed_models.add(r.provenance.model_id)

            cat = classify_record_evidence_category(r)
            eval_categories_set.add(cat)
            if not is_claim_eligible_record(r):
                lang_eval_empirical = False

        if not lang_eval_empirical:
            all_eval_empirical = False

        # F3: On empirical held-out records claiming HELD_OUT_EVAL, enforce complete non-placeholder provenance & bindings.
        if is_claimed_held_out and lang_eval_empirical:
            for r in recs:
                if r.partition not in _VALID_HELD_OUT_PARTITIONS:
                    raise ValueError(
                        f"Held-out claim record {r.record_id!r} must declare partition in "
                        f"{sorted(_VALID_HELD_OUT_PARTITIONS)}; got {r.partition!r}."
                    )
                if _is_placeholder_string(r.provenance.provider):
                    raise ValueError(
                        f"Incomplete/placeholder provenance.provider on held-out record {r.record_id!r}."
                    )
                if _is_placeholder_string(r.provenance.model_id):
                    raise ValueError(
                        f"Incomplete/placeholder provenance.model_id on held-out record {r.record_id!r}."
                    )
                if _is_placeholder_string(r.provenance.request_id):
                    raise ValueError(
                        f"Missing or placeholder provenance.request_id on held-out record {r.record_id!r}."
                    )
                if r.is_translated_input:
                    raise ValueError(
                        f"Translated record {r.record_id!r} is disallowed in native P0 held-out claim bar."
                    )
                if expected_taxonomy_id is not None and r.taxonomy_id != expected_taxonomy_id:
                    raise ValueError(
                        f"Taxonomy mismatch on record {r.record_id!r}: expected {expected_taxonomy_id!r}, got {r.taxonomy_id!r}."
                    )
                if expected_model_id is not None and r.provenance.model_id != expected_model_id:
                    raise ValueError(
                        f"Model mismatch on record {r.record_id!r}: expected {expected_model_id!r}, got {r.provenance.model_id!r}."
                    )
                if expected_prompt_sha256 is not None and r.provenance.prompt_sha256 != expected_prompt_sha256:
                    raise ValueError(
                        f"Prompt SHA-256 mismatch on record {r.record_id!r}: expected {expected_prompt_sha256!r}, "
                        f"got {r.provenance.prompt_sha256!r}."
                    )
                meta_dv = r.extra_metadata.get("dataset_version")
                if dataset_version is not None and meta_dv is not None and str(meta_dv) != dataset_version:
                    raise ValueError(
                        f"Dataset version mismatch on record {r.record_id!r}: expected {dataset_version!r}, got {meta_dv!r}."
                    )
                meta_pm = r.extra_metadata.get("protocol_manifest_sha256")
                if protocol_manifest_sha256 is not None and meta_pm is not None and str(meta_pm) != protocol_manifest_sha256:
                    raise ValueError(
                        f"Protocol manifest SHA-256 mismatch on record {r.record_id!r}."
                    )

        # F3: Recompute baseline 0.90 mask from underlying records and reject mismatches.
        recomputed_b90 = [r.top_probability >= FROZEN_BASELINE_FIXED_THRESHOLD for r in recs]
        if acc_b != recomputed_b90:
            raise ValueError(
                f"baseline_90_accepted_by_lang[{lang!r}] disagrees with recomputed "
                f"p_top >= {FROZEN_BASELINE_FIXED_THRESHOLD:.2f} mask on underlying records."
            )

        # F3 & F4: Independent cal-B screening verification and partition disjointness on claim path.
        screening = screening_by_lang.get(lang) if screening_by_lang is not None else None
        cal_b_recs = list(cal_b_records_by_lang[lang]) if (cal_b_records_by_lang and lang in cal_b_records_by_lang) else None
        cal_a_ids = list(cal_a_record_ids_by_lang[lang]) if (cal_a_record_ids_by_lang and lang in cal_a_record_ids_by_lang) else None

        test_ids = [r.record_id for r in recs]
        cal_ids: list[str] = []
        screen_ids_for_lang: list[str] = []
        policy_ids_for_lang: list[str] = []

        if screening is not None:
            if not isinstance(screening, SelectiveRiskScreeningResult):
                raise ValueError(
                    f"screening_by_lang[{lang!r}] must be a SelectiveRiskScreeningResult."
                )
            if screening.language != lang:
                raise ValueError(
                    f"Screening language mismatch for {lang!r}: got {screening.language!r}."
                )
            if screening.taxonomy_id is not None and screening.taxonomy_id != recs[0].taxonomy_id:
                raise ValueError(
                    f"Screening taxonomy {screening.taxonomy_id!r} disagrees with eval taxonomy {recs[0].taxonomy_id!r}."
                )
            if screening.model_id is not None and screening.model_id != recs[0].provenance.model_id:
                raise ValueError(
                    f"Screening model {screening.model_id!r} disagrees with eval model {recs[0].provenance.model_id!r}."
                )
            if screening.threshold is None and any(acc_a):
                raise ValueError("No selected threshold permits acceptance")
            if screening.threshold is not None:
                recomputed_a = [r.top_probability >= float(screening.threshold) for r in recs]
                if acc_a != recomputed_a:
                    raise ValueError(
                        f"method_a_accepted_by_lang[{lang!r}] disagrees with recomputed mask "
                        f"at frozen screening threshold {screening.threshold!r}."
                    )
            screen_ids_for_lang.extend(screening.screen_record_ids)
            policy_ids_for_lang.extend(screening.policy_record_ids)
            cal_ids.extend(screening.screen_record_ids)
            cal_ids.extend(screening.policy_record_ids)

        if cal_b_recs is not None:
            for r in cal_b_recs:
                if not isinstance(r, ProbabilityRecord):
                    raise ValueError(f"Non-ProbabilityRecord entry in cal_b_records_by_lang[{lang!r}].")
                if r.language != lang:
                    raise ValueError(
                        f"Language mismatch in cal_b_records_by_lang[{lang!r}]: got {r.language!r}."
                    )
                if is_claimed_held_out and lang_eval_empirical and is_claim_eligible_record(r):
                    if _is_placeholder_string(r.provenance.request_id):
                        raise ValueError(
                            f"Missing or placeholder provenance.request_id on cal-B record {r.record_id!r}."
                        )
                    if _is_placeholder_string(r.provenance.provider) or _is_placeholder_string(r.provenance.model_id):
                        raise ValueError(
                            f"Incomplete/placeholder provenance on cal-B record {r.record_id!r}."
                        )
            screen_ids_for_lang.extend(r.record_id for r in cal_b_recs)
            cal_ids.extend(r.record_id for r in cal_b_recs)

        if cal_a_ids is not None:
            if len(set(cal_a_ids)) != len(cal_a_ids):
                raise ValueError(f"Duplicate record_id(s) detected in cal_a_record_ids_by_lang[{lang!r}].")
            policy_ids_for_lang.extend(cal_a_ids)
            cal_ids.extend(cal_a_ids)

        all_cal_ids.extend(cal_ids)
        all_test_ids.extend(test_ids)

        # Always enforce cal/test/pilot disjointness on the claim path!
        assert_partition_disjointness(cal_ids, test_ids, pilot_train_ids=pilot_train_ids)
        if policy_ids_for_lang and screen_ids_for_lang:
            assert_partition_disjointness(policy_ids_for_lang, screen_ids_for_lang)

        verif = verify_selective_risk_screening(
            screening,
            expected_language=lang,
            expected_risk_target=FROZEN_RISK_TARGET,
            max_delta=FROZEN_RISK_TARGET,
            expected_taxonomy_id=expected_taxonomy_id or recs[0].taxonomy_id,
            expected_model_id=expected_model_id or recs[0].provenance.model_id,
            eval_record_ids=test_ids,
            policy_record_ids=cal_a_ids,
            cal_b_records=cal_b_recs,
            require_cal_b_partition_tag=(is_claimed_held_out and lang_eval_empirical),
        )

        if error_masks_by_lang is not None:
            errors = _validate_bool_mask("error mask", error_masks_by_lang.get(lang, ()), len(recs))
            if errors != [r.top_label != r.gold_label for r in recs]:
                raise ValueError("Error mask disagrees with record winners")
        order = sorted(range(len(recs)), key=lambda i: recs[i].record_id)
        vals_a = [acc_a[i] for i in order]
        vals_b = [acc_b[i] for i in order]
        group_ids = [groups[recs[i].record_id] for i in order] if groups else None
        inference = dict(n_resamples=n_resamples, seed=seed, groups=group_ids)
        boot = paired_bootstrap_ci(vals_a, vals_b, alpha=INDIC_DELTA, **inference)
        descriptive = paired_bootstrap_ci(vals_a, vals_b, alpha=FROZEN_BOOTSTRAP_ALPHA, **inference)
        n = len(recs)
        gain = sum(vals_a) - sum(vals_b)
        cov_a = sum(vals_a) / n
        cov_b = sum(vals_b) / n
        recovery = gain / n

        test_crit = evaluate_held_out_test_criterion(
            recs,
            acc_a,
            max_wilson_upper=FROZEN_HELD_OUT_WILSON_UPPER,
            alpha=FROZEN_WILSON_ALPHA,
            expected_language=lang,
        )
        recovery_ok = (
            10 * gain >= n
            and boot["ci_lower"] > FROZEN_COVERAGE_RECOVERY_CI_LOWER_PP
            and test_crit.passed
        )
        if recovery_ok:
            recovery_only.append(lang)

        # F2 + F4: Mandatory conjunct of recovery/Wilson AND verified empirical cal-B CP screening.
        diagnostic = is_claimed_held_out and lang_eval_empirical and recovery_ok and verif.verified
        qualifies = bool(
            diagnostic and verified_plan and screening is not None
            and screening.delta == INDIC_DELTA
            and screening.accepted_count >= frozen_plan.min_cal_b_accepted
            and test_crit.n_accepted >= frozen_plan.min_test_accepted
        )
        if qualifies:
            qualifying.append(lang)

        checks[lang] = LanguageClaimCheck(
            language=lang,
            method_a_coverage=cov_a,
            baseline_90_coverage=cov_b,
            coverage_recovery_pp=recovery,
            ci_lower_pp=boot["ci_lower"],
            ci_upper_pp=boot["ci_upper"],
            held_out_test=test_crit,
            qualifies=qualifies,
            descriptive_ci_95=(descriptive["ci_lower"], descriptive["ci_upper"]),
            diagnostic_pass=diagnostic,
            recovery_bar_met=recovery_ok,
            screening_verified=verified_plan and verif.verified,
            screening_result=screening,
            screening_failure_reasons=verif.failure_reasons,
            eval_evidence_categories=tuple(sorted(eval_categories_set)),
        )

    # Cross-language global cal/test/pilot disjointness & taxonomy/model consistency.
    assert_partition_disjointness(all_cal_ids, all_test_ids, pilot_train_ids=pilot_train_ids)
    if len(observed_taxonomies) > 1:
        raise ValueError(
            f"Inconsistent taxonomy_id across evaluated Indic languages: {sorted(observed_taxonomies)}."
        )
    if len(observed_models) > 1:
        raise ValueError(
            f"Inconsistent provenance.model_id across evaluated Indic languages: {sorted(observed_models)}."
        )

    evidence_verified = verified_plan and all_eval_empirical
    qualifying_tuple = tuple(qualifying)
    recovery_only_tuple = tuple(recovery_only)

    if not is_claimed_held_out:
        status = "NON_HELD_OUT_SIMULATION_ONLY"
        claim_supported = False
        claim_wording = (
            f"Non-held-out / simulation evaluation ({evidence_tag.value}) ONLY — "
            "claim_supported=False; NOT empirical Sarvam benchmark evidence and NOT certified."
        )
    elif not all_eval_empirical:
        status = "NON_EMPIRICAL_EVIDENCE_REJECTED"
        claim_supported = False
        claim_wording = (
            "Rejected: synthetic, offline-fixture, or non-held-out records cannot support "
            "a held-out P0 claim even when tagged HELD_OUT_EVAL."
        )
    elif len(qualifying_tuple) >= FROZEN_MIN_INDIC_LANGUAGES:
        status = "CLAIM_BAR_MET"
        claim_supported = True
        claim_wording = (
            f"Screening-supported P0 claim bar MET across {len(qualifying_tuple)} distinct Indic "
            f"languages ({', '.join(qualifying_tuple)}): >=10pp recovery vs 0.90, paired-bootstrap "
            "98.333% CI lower > 5pp, held-out Wilson 95% upper bound <= 7.5% (test-evidence criterion "
            "only, not a 5% guarantee), AND independent cal-B Clopper-Pearson screening passed "
            "(recomputed U <= 5.0%, m > 0)."
        )
    elif len(recovery_only_tuple) >= FROZEN_MIN_INDIC_LANGUAGES:
        status = "RECOVERY_ONLY_SCREENING_NOT_PASSED"
        claim_supported = False
        claim_wording = (
            f"Recovery-only (UNCERTIFIED; claim_supported=False): held-out recovery/Wilson criteria "
            f"met on {', '.join(recovery_only_tuple)}, but fewer than "
            f"{FROZEN_MIN_INDIC_LANGUAGES} languages passed all evidence, sample-size and screening gates."
        )
    else:
        status = "CLAIM_BAR_NOT_MET"
        claim_supported = False
        claim_wording = (
            "P0 claim bar NOT met: fewer than 2 distinct Indic languages satisfied both the "
            "held-out recovery/Wilson criteria and independent cal-B Clopper-Pearson screening."
        )

    return P0ClaimEvaluationReport(
        evidence_tag=evidence_tag,
        per_indic_language=checks,
        qualifying_languages=qualifying_tuple,
        qualifying_count=len(qualifying_tuple),
        min_required_languages=FROZEN_MIN_INDIC_LANGUAGES,
        claim_supported=claim_supported,
        status=status,
        recovery_only_languages=recovery_only_tuple,
        evidence_verified=evidence_verified,
        evidence_blocker=evidence_blocker,
        claim_wording=claim_wording,
    )


@dataclass(frozen=True)
class MonotonicityAuditResult:
    """Method B (temperature scaling) vs Method A monotonicity & equivalence check."""

    n_items: int
    spearman_rho: float
    discordant_pair_fraction: float
    aurc_method_a: float
    aurc_method_b: float
    delta_aurc: float
    coverage_method_a: float
    coverage_method_b: float
    delta_coverage: float
    aurc_margin: float
    coverage_margin: float
    audit_required: bool
    note: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "n_items": self.n_items,
            "spearman_rho": self.spearman_rho,
            "discordant_pair_fraction": self.discordant_pair_fraction,
            "aurc_method_a": self.aurc_method_a,
            "aurc_method_b": self.aurc_method_b,
            "delta_aurc": self.delta_aurc,
            "coverage_method_a": self.coverage_method_a,
            "coverage_method_b": self.coverage_method_b,
            "delta_coverage": self.delta_coverage,
            "aurc_margin": self.aurc_margin,
            "coverage_margin": self.coverage_margin,
            "audit_required": self.audit_required,
            "note": self.note,
        }


def check_monotonicity_b_vs_a(
    raw_records: Sequence[ProbabilityRecord],
    scaled_records: Sequence[ProbabilityRecord],
    *,
    method_a_accepted: Sequence[bool],
    method_b_accepted: Sequence[bool],
    aurc_margin: float = FROZEN_MONOTONICITY_AURC_MARGIN,
    coverage_margin: float = FROZEN_MONOTONICITY_COV_MARGIN,
) -> MonotonicityAuditResult:
    """Audit Method B vs Method A per frozen spec §6 equivalence margins."""
    _assert_frozen_float("aurc_margin", aurc_margin, FROZEN_MONOTONICITY_AURC_MARGIN)
    _assert_frozen_float("coverage_margin", coverage_margin, FROZEN_MONOTONICITY_COV_MARGIN)
    n = len(raw_records)
    if not (n == len(scaled_records) == len(method_a_accepted) == len(method_b_accepted)) or n == 0:
        raise ValueError("All inputs must be non-empty and share equal length.")

    scores_a = np.array([r.top_probability for r in raw_records], dtype=np.float64)
    scores_b = np.array([r.top_probability for r in scaled_records], dtype=np.float64)
    corr = spearmanr(scores_a, scores_b)
    rho = float(corr.statistic) if math.isfinite(float(corr.statistic)) else 1.0

    # Exact discordant-pair fraction between acceptance-score orderings.
    if n < 2:
        discordant_frac = 0.0
    else:
        diff_a = scores_a[:, None] - scores_a[None, :]
        diff_b = scores_b[:, None] - scores_b[None, :]
        iu = np.triu_indices(n, k=1)
        discordant = np.sum((diff_a[iu] * diff_b[iu]) < 0.0)
        discordant_frac = float(discordant) / float(len(iu[0]))

    aurc_a = compute_risk_coverage_curve(raw_records).aurc
    aurc_b = compute_risk_coverage_curve(scaled_records).aurc
    d_aurc = aurc_b - aurc_a
    cov_a = sum(1 for a in method_a_accepted if a) / n
    cov_b = sum(1 for b in method_b_accepted if b) / n
    d_cov = cov_b - cov_a
    audit_req = (abs(d_aurc) > aurc_margin) or (abs(d_cov) > coverage_margin)

    note = (
        "Beyond equivalence margin — positive scalar temperature scaling T > 0 is strictly "
        "order-preserving and cannot re-rank classes or change top-1 accuracy; any divergence "
        "beyond margins indicates grid discretization or a bug."
        if audit_req
        else "Within frozen spec §6 equivalence margins (temperature scaling is order-preserving)."
    )
    return MonotonicityAuditResult(
        n_items=n,
        spearman_rho=rho,
        discordant_pair_fraction=discordant_frac,
        aurc_method_a=aurc_a,
        aurc_method_b=aurc_b,
        delta_aurc=d_aurc,
        coverage_method_a=cov_a,
        coverage_method_b=cov_b,
        delta_coverage=d_cov,
        aurc_margin=aurc_margin,
        coverage_margin=coverage_margin,
        audit_required=audit_req,
        note=note,
    )


def post_hoc_method_bonferroni_delta(
    base_delta: float = FROZEN_RISK_TARGET,
    *,
    num_methods: int = 3,
    num_languages: int = 4,
    joint: bool = False,
) -> float:
    """Bonferroni-adjusted delta for post-hoc method selection (`SPEC-AMENDMENT` §2)."""
    if not _is_finite_number(base_delta) or not (0.0 < float(base_delta) < 1.0):
        raise ValueError("base_delta must be in (0, 1).")
    if isinstance(num_methods, bool) or isinstance(num_languages, bool) or num_methods < 1 or num_languages < 1:
        raise ValueError("num_methods and num_languages must be >= 1.")
    denom = num_methods * num_languages if joint else num_methods
    return float(base_delta) / float(denom)


def format_selective_risk_claim(
    screening_result: SelectiveRiskScreeningResult,
    held_out_result: HeldOutTestCriterionResult | None = None,
) -> str:
    """Generate strict claim wording per frozen spec §5.3 (CP-10).

    Emits `"Thresholds certified at <= ... selective risk"` ONLY when independent
    re-verification of the calibration-partition Clopper-Pearson upper bound passes
    with empirical non-synthetic evidence, `m > 0`, and recomputed `U <= risk_target`.
    A passing held-out Wilson 7.5% check NEVER emits certification wording.
    """
    verif = verify_selective_risk_screening(
        screening_result,
        expected_risk_target=screening_result.risk_target,
        max_delta=max(FROZEN_RISK_TARGET, screening_result.delta) if screening_result.delta <= FROZEN_RISK_TARGET else FROZEN_RISK_TARGET,
    )
    if screening_result.taxonomy_id == "massive-1.1-intents-60":
        return "Uncertified P0 summary. Use the frozen plan and underlying calibration records for replay."
    cp_certified = verif.verified
    target_pct = screening_result.risk_target * 100.0
    if cp_certified:
        msg = (
            f"Thresholds certified at <= {target_pct:.1f}% selective risk "
            f"({(1.0 - screening_result.delta) * 100.0:.2f}% confidence, calibration; "
            f"CP upper bound={verif.recomputed_upper_bound:.4f})."
        )
        if held_out_result is not None and held_out_result.empirical_risk is not None:
            msg += (
                f" On held-out test, observed selective risk was "
                f"{held_out_result.empirical_risk:.4f} "
                f"(95% Wilson CI [{held_out_result.wilson_two_sided_lower:.4f}, "
                f"{held_out_result.wilson_two_sided_upper:.4f}], "
                f"<= {held_out_result.max_wilson_upper * 100.0:.1f}% criterion: "
                f"{'PASS' if held_out_result.passed else 'FAIL'})."
            )
        return msg

    reason_suffix = (
        f"; reasons={','.join(verif.failure_reasons)}" if verif.failure_reasons else ""
    )
    base = (
        f"Uncertified / insufficient evidence at {target_pct:.1f}% selective-risk target "
        f"(CP upper bound={verif.recomputed_upper_bound:.4f}, m={screening_result.accepted_count}"
        f"{reason_suffix})."
    )
    if held_out_result is not None and held_out_result.empirical_risk is not None:
        base += (
            f" Held-out test empirical selective risk was {held_out_result.empirical_risk:.4f} "
            f"(95% Wilson upper={held_out_result.wilson_two_sided_upper:.4f}, "
            f"criterion <= {held_out_result.max_wilson_upper * 100.0:.1f}%: "
            f"{'PASS' if held_out_result.passed else 'FAIL'}; NOT a 5% certification)."
        )
    return base


def assert_partition_disjointness(
    cal_ids: Sequence[str],
    test_ids: Sequence[str],
    *,
    pilot_train_ids: Sequence[str] | None = None,
) -> None:
    """Enforce zero parallel-ID overlap between cal, test, and pilot train partitions (LK-1/LK-2)."""
    cal_set = set(cal_ids)
    test_set = set(test_ids)
    overlap_ct = cal_set & test_set
    if overlap_ct:
        raise PartitionLeakageError(
            f"Partition leakage: {len(overlap_ct)} parallel ID(s) in both cal and test "
            f"(e.g. {sorted(overlap_ct)[:3]})."
        )
    if pilot_train_ids is not None:
        pilot_set = set(pilot_train_ids)
        overlap_p = pilot_set & (cal_set | test_set)
        if overlap_p:
            raise PartitionLeakageError(
                f"Partition leakage: {len(overlap_p)} pilot (train) ID(s) overlap cal/test "
                f"(e.g. {sorted(overlap_p)[:3]})."
            )


def evaluate_frozen_test_once(
    test_records: Sequence[ProbabilityRecord],
    *,
    frozen_contract: Any,
    now_utc: str,
    p0_calibration: p0_evidence.P0Calibration | None = None,
    expected_taxonomy_sha256: str | None = None,
    expected_prompt_sha256: str | None = None,
    expected_protocol_manifest_sha256: str | None = None,
) -> dict[str, Any]:
    """Evaluate a frozen contract on held-out records once (LK-3).

    By design accepts NO `tau`, `threshold`, `alpha`, or `temperature` arguments,
    preventing test-time hyperparameter tuning at the API signature level.
    """
    from conformaindic.governance.decision import decide

    outcomes: dict[str, int] = {"ACCEPT": 0, "REVIEW": 0, "ABSTAIN": 0}
    verdicts = []
    for rec in test_records:
        dec = decide(
            rec,
            frozen_contract,
            now_utc=now_utc,
            p0_calibration=p0_calibration,
            expected_taxonomy_sha256=expected_taxonomy_sha256,
            expected_prompt_sha256=expected_prompt_sha256,
            expected_protocol_manifest_sha256=expected_protocol_manifest_sha256,
        )
        outcomes[dec.outcome.value] += 1
        verdicts.append(dec)
    return {
        "n_total": len(test_records),
        "outcome_counts": outcomes,
        "verdicts": verdicts,
    }
