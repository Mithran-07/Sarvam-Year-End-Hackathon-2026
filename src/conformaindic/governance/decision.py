"""Pure deterministic fail-closed decision function (Research 4 A1 / CP8 F5)."""

from __future__ import annotations

import math
from typing import Any, Mapping

from conformaindic.governance.contracts import (
    ALLOWED_CONFORMAL_METHODS,
    CERTIFIABLE_POLICY_EVIDENCE_TAGS,
    CERTIFIABLE_RECORD_SOURCE_KINDS,
    FROZEN_MAX_SCREENING_DELTA,
    FROZEN_RISK_TARGET,
    DecisionOutcome,
    DecisionResult,
    ExecutionAuthorization,
    LanguagePolicyContract,
    StatisticalDecisionContract,
    classify_governance_record_provenance,
    is_certifiable_policy_evidence,
    is_finite_real,
    is_strict_int,
    is_valid_sha256_hex,
    parse_iso_utc,
    validate_contract_invariants,
    validate_language_policy_invariants,
)
from conformaindic.science import p0_evidence
from conformaindic.science.conformal import MondrianConformalCalibrator, construct_prediction_set_from_quantile
from conformaindic.science.probability import ProbabilityRecord, ResponseProvenance
from conformaindic.science.selective_risk import clopper_pearson_upper_bound

DECISION_DISCLAIMER = (
    "Statistical screening decision recommendation only — NOT production certification "
    "and NOT authorization to execute external actions."
)
SCREENING_BOUND_TOLERANCE: float = 1e-6


def _is_valid_probability_record_state(record: ProbabilityRecord) -> bool:
    """Re-verify critical ProbabilityRecord invariants fail-closed inside decide()."""
    if not isinstance(record.top_label, str) or not record.top_label:
        return False
    if not is_finite_real(record.top_probability) or not (0.0 <= float(record.top_probability) <= 1.0):
        return False
    if not isinstance(record.probabilities, Mapping) or record.top_label not in record.probabilities:
        return False
    total = 0.0
    for val in record.probabilities.values():
        if not is_finite_real(val) or not (0.0 <= float(val) <= 1.0):
            return False
        total += float(val)
    if abs(total - 1.0) > 1e-3:
        return False
    if abs(float(record.probabilities[record.top_label]) - float(record.top_probability)) > 1e-6:
        return False
    return True


def _verify_p0_calibration(
    record: ProbabilityRecord, contract: StatisticalDecisionContract,
    policy: LanguagePolicyContract, calibration: p0_evidence.P0Calibration | None,
) -> None:
    if not isinstance(calibration, p0_evidence.P0Calibration):
        raise ValueError("Missing P0 calibration")
    plan = calibration.plan
    if (plan.digest() != p0_evidence.APPROVED_PLAN_SHA256
            or plan.prompt_sha256 != contract.prompt_sha256
            or plan.protocol_manifest_sha256 != contract.protocol_manifest_sha256
            or record.extra_metadata.get("p0_plan_sha256") != plan.digest()):
        raise ValueError("Unapproved or inconsistent P0 plan")
    result = calibration.replay()[record.language]
    if (result.screening_status != "SCREENING_PASSED" or result.accepted_count < plan.min_cal_b_accepted
            or (policy.threshold, policy.screening_delta, policy.screening_accepted_count,
                policy.screening_error_count, policy.screening_upper_bound, policy.screening_record_ids_sha256)
            != (result.threshold, result.delta, result.accepted_count, result.error_count,
                result.upper_bound, result.screen_record_ids_sha256)):
        raise ValueError("P0 policy differs from calibration replay")
    if record.record_id in {i.record_id for i in plan.cal_a + plan.cal_b}:
        raise ValueError("Calibration row reused for decision")
    if record.partition == "test" and record.record_id not in {i.record_id for i in plan.test}:
        raise ValueError("Unregistered test item")
    if policy.conformal_sufficient:
        rows = [*calibration.cal_a[record.language], *calibration.cal_b[record.language]]
        model = MondrianConformalCalibrator.fit(rows).models[record.language]
        if policy.conformal_n_cal != model.n_cal or policy.conformal_quantile != model.quantile:
            raise ValueError("P0 conformal policy differs from calibration replay")


def decide(
    record: ProbabilityRecord | None,
    contract: StatisticalDecisionContract | None,
    *,
    now_utc: str | None = None,
    expected_taxonomy_sha256: str | None = None,
    expected_prompt_sha256: str | None = None,
    expected_protocol_manifest_sha256: str | None = None,
    allow_translated_accept: bool = False,
    p0_calibration: p0_evidence.P0Calibration | None = None,
) -> DecisionResult:
    """Pure, deterministic, fail-closed decision policy with default-escalate semantics.

    Never trusts caller-supplied `SCREENING_PASSED`, certification status, or upper bounds
    at face value: contract invariants, explicit evidence-category allowlists, version/hash
    bindings, and the exact one-sided Clopper-Pearson upper bound are independently
    recomputed and verified before certified `ACCEPT` is ever permitted.

    External execution authorization is ALWAYS False (routing-only boundary).
    """
    auth = ExecutionAuthorization(
        can_execute_external_action=False,
        requires_external_policy_gate=True,
    )

    # Gate 1: Validated ProbabilityRecord must be present and structurally intact.
    if not isinstance(record, ProbabilityRecord) or not _is_valid_probability_record_state(record):
        return DecisionResult(
            outcome=DecisionOutcome.ABSTAIN,
            recommended_label=None,
            top_probability=None,
            rescaled_confidence=None,
            prediction_set=(),
            prediction_set_size=0,
            conformal_calibrated=False,
            reason_codes=("INVALID_OR_MISSING_PROBABILITY_RECORD",),
            evidence_references={
                "contract_version": (
                    contract.contract_version
                    if isinstance(contract, StatisticalDecisionContract)
                    else None
                )
            },
            execution_authorization=auth,
            is_certified_accept=False,
            disclaimer=DECISION_DISCLAIMER,
        )

    prov = record.provenance
    rec_certifiable, rec_evidence_category, rec_prov_reason = classify_governance_record_provenance(
        record
    )

    evidence_refs: dict[str, Any] = {
        "record_id": record.record_id,
        "language": record.language,
        "taxonomy_id": record.taxonomy_id,
        "source_kind": prov.source_kind if isinstance(prov, ResponseProvenance) else None,
        "record_evidence_category": rec_evidence_category,
        "model_id": prov.model_id if isinstance(prov, ResponseProvenance) else None,
        "request_id": prov.request_id if isinstance(prov, ResponseProvenance) else None,
        "prompt_sha256": prov.prompt_sha256 if isinstance(prov, ResponseProvenance) else None,
        "is_translated_input": record.is_translated_input,
    }

    # Gate 2: Validated StatisticalDecisionContract must be present.
    if not isinstance(contract, StatisticalDecisionContract):
        return DecisionResult(
            outcome=DecisionOutcome.REVIEW,
            recommended_label=record.top_label,
            top_probability=record.top_probability,
            rescaled_confidence=record.rescaled_confidence,
            prediction_set=(),
            prediction_set_size=0,
            conformal_calibrated=False,
            reason_codes=("MISSING_OR_INVALID_CONTRACT",),
            evidence_references=evidence_refs,
            execution_authorization=auth,
            is_certified_accept=False,
            disclaimer=DECISION_DISCLAIMER,
        )

    evidence_refs.update(
        {
            "contract_version": contract.contract_version,
            "protocol_manifest_sha256": contract.protocol_manifest_sha256,
            "calibration_version": contract.calibration_version,
            "calibration_sha256": contract.calibration_sha256,
            "taxonomy_sha256": contract.taxonomy_sha256,
        }
    )

    blockers: list[str] = []

    # Gate 2b: Independently re-verify all contract invariants (defends against bypassed __post_init__).
    contract_violations = validate_contract_invariants(contract)
    blockers.extend(contract_violations)

    if contract.taxonomy_id == "massive-1.1-intents-60":
        from conformaindic.data.taxonomy import get_taxonomy_sha256
        from conformaindic.science.probability import validate_p0_record

        try:
            validate_p0_record(record)
        except ValueError:
            blockers.append("INVALID_P0_PROBABILITY_RECORD")
        if contract.taxonomy_sha256 != get_taxonomy_sha256(contract.taxonomy_id):
            blockers.append("TAXONOMY_HASH_MISMATCH")
        if (record.language not in ("en-US", "kn-IN", "ta-IN", "hi-IN")
                or contract.model_id != "sarvam-prism" or contract.dataset_version != "1.1"
                or record.extra_metadata.get("dataset_version") != contract.dataset_version
                or record.extra_metadata.get("protocol_manifest_sha256") != contract.protocol_manifest_sha256
                or not isinstance(prov.request_id, str) or not prov.request_id.strip()):
            blockers.append("MISSING_P0_EVIDENCE_BINDING")
        if record.calibration_applied is not None or record.partition in ("cal_a", "cal_b", "train", "pilot"):
            blockers.append("INVALID_P0_DECISION_INPUT")

    # Gate 3: Provenance completeness & explicit evidence-category allowlist on record.
    if not isinstance(prov, ResponseProvenance) or not prov.model_id.strip() or not prov.source_kind:
        blockers.append("MISSING_PROVENANCE")
    if not rec_certifiable:
        blockers.append(rec_prov_reason or "NON_VERIFIED_EVIDENCE_CANNOT_CERTIFY_ACCEPT")

    # Gate 4: Version and hash bindings.
    if isinstance(prov, ResponseProvenance):
        if prov.model_id != contract.model_id:
            blockers.append("MODEL_VERSION_MISMATCH")
        if prov.prompt_sha256 is None:
            blockers.append("MISSING_PROMPT_HASH_PROVENANCE")
        elif not is_valid_sha256_hex(prov.prompt_sha256) or prov.prompt_sha256 != contract.prompt_sha256:
            blockers.append("PROMPT_HASH_MISMATCH")
    if record.taxonomy_id != contract.taxonomy_id:
        blockers.append("TAXONOMY_ID_MISMATCH")
    if expected_taxonomy_sha256 is not None and expected_taxonomy_sha256 != contract.taxonomy_sha256:
        blockers.append("TAXONOMY_HASH_MISMATCH")
    if expected_prompt_sha256 is not None and expected_prompt_sha256 != contract.prompt_sha256:
        blockers.append("PROMPT_HASH_MISMATCH")
    if (
        expected_protocol_manifest_sha256 is not None
        and expected_protocol_manifest_sha256 != contract.protocol_manifest_sha256
    ):
        blockers.append("PROTOCOL_MANIFEST_MISMATCH")

    # Gate 5: Staleness / expiry check (fail closed if expires_utc or now_utc missing).
    if contract.expires_utc is None:
        blockers.append("MISSING_CONTRACT_EXPIRY")
    elif now_utc is None:
        blockers.append("MISSING_EVALUATION_TIMESTAMP")
    else:
        try:
            now_dt = parse_iso_utc(now_utc)
            exp_dt = parse_iso_utc(contract.expires_utc)
            created_dt = parse_iso_utc(contract.created_utc)
            if now_dt > exp_dt:
                blockers.append("STALE_CALIBRATION_CONTRACT")
            elif now_dt < created_dt:
                blockers.append("EVALUATION_BEFORE_CONTRACT_CREATION")
        except ValueError:
            blockers.append("INVALID_TIMESTAMP_FORMAT")

    # Gate 6: Language tier & policy presence + policy invariant checks.
    policy: LanguagePolicyContract | None = (
        contract.language_policies.get(record.language)
        if isinstance(contract.language_policies, Mapping)
        else None
    )
    if not isinstance(policy, LanguagePolicyContract):
        blockers.append("UNSUPPORTED_LANGUAGE")
        policy = None
    else:
        blockers.extend(validate_language_policy_invariants(policy))
        evidence_refs["policy_tier"] = policy.tier
        evidence_refs["policy_threshold"] = policy.threshold
        evidence_refs["policy_screening_status"] = policy.screening_status
        evidence_refs["policy_upper_bound"] = policy.screening_upper_bound
        evidence_refs["policy_evidence_tag"] = policy.evidence_tag
        evidence_refs["policy_screening_record_ids_sha256"] = policy.screening_record_ids_sha256
        if contract.taxonomy_id == "massive-1.1-intents-60":
            from conformaindic.science.selective_risk import DEFAULT_THRESHOLD_GRID
            from conformaindic.science.p0_evidence import INDIC_DELTA, JOINT_DELTA

            try:
                _verify_p0_calibration(record, contract, policy, p0_calibration)
            except (ValueError, TypeError, AttributeError, KeyError):
                blockers.append("P0_CALIBRATION_REPLAY_REQUIRED")
            if policy.temperature is not None:
                blockers.append("P0_PRIMARY_REQUIRES_RAW_PROBABILITIES")
            if policy.threshold not in DEFAULT_THRESHOLD_GRID:
                blockers.append("INVALID_P0_THRESHOLD")
            if policy.screening_delta != JOINT_DELTA and (
                record.language == "en-US" or policy.screening_delta != INDIC_DELTA
            ):
                blockers.append("INVALID_P0_SCREENING_DELTA")
            if policy.conformal_sufficient and policy.conformal_n_cal < 9:
                blockers.append("INSUFFICIENT_CONFORMAL_CALIBRATION")
        if policy.tier != "primary_benchmark":
            blockers.append("EXPLORATORY_OR_UNVERIFIED_LANGUAGE")

    # Gate 7: Translated-input path isolation.
    if record.is_translated_input and (not allow_translated_accept or contract.taxonomy_id == "massive-1.1-intents-60"):
        blockers.append("TRANSLATED_INPUT_NOT_CERTIFIED_UNDER_NATIVE_POLICY")

    # Gate 8: Policy evidence-category allowlist (synthetic/fixture/unknown NEVER certifies ACCEPT).
    if policy is not None and not is_certifiable_policy_evidence(policy):
        blockers.append("NON_VERIFIED_EVIDENCE_CANNOT_CERTIFY_ACCEPT")

    # Gate 9: Trusted selective-risk screening verification.
    # NEVER trust caller-supplied `SCREENING_PASSED` or `screening_upper_bound` at face value.
    if policy is not None:
        m = policy.screening_accepted_count
        k = policy.screening_error_count
        delta = policy.screening_delta
        claimed_ub = policy.screening_upper_bound

        if policy.screening_status != "SCREENING_PASSED":
            blockers.append("LANGUAGE_RISK_SCREENING_NOT_CERTIFIED")

        if policy.threshold is None or not is_finite_real(policy.threshold) or not (
            0.0 <= float(policy.threshold) <= 1.0
        ):
            blockers.append("LANGUAGE_RISK_SCREENING_NOT_CERTIFIED")

        if not is_valid_sha256_hex(policy.screening_record_ids_sha256):
            blockers.append("MISSING_OR_INVALID_SCREENING_EVIDENCE_BINDING")

        valid_counts = is_strict_int(m) and is_strict_int(k) and m >= 0 and 0 <= k <= m
        valid_delta = (
            is_finite_real(delta)
            and (0.0 < float(delta) <= FROZEN_MAX_SCREENING_DELTA)
            and (
                not is_finite_real(contract.simultaneous_fwer)
                or float(delta) <= float(contract.simultaneous_fwer) + 1e-12
            )
        )
        if not valid_counts:
            blockers.append("INVALID_SCREENING_COUNTS")
            blockers.append("LANGUAGE_RISK_SCREENING_NOT_CERTIFIED")
        elif m == 0:
            evidence_refs["recomputed_screening_upper_bound"] = 1.0
            blockers.append("SCREENING_ZERO_ACCEPTED_OBSERVATIONS")
            blockers.append("LANGUAGE_RISK_SCREENING_NOT_CERTIFIED")

        if not valid_delta:
            blockers.append("INVALID_SCREENING_DELTA")
            blockers.append("LANGUAGE_RISK_SCREENING_NOT_CERTIFIED")

        if valid_counts and valid_delta and m > 0:
            recomputed_ub = clopper_pearson_upper_bound(k, m, float(delta))
            evidence_refs["recomputed_screening_upper_bound"] = recomputed_ub
            if not is_finite_real(claimed_ub) or abs(float(claimed_ub) - recomputed_ub) > SCREENING_BOUND_TOLERANCE:
                blockers.append("CLAIMED_SCREENING_BOUND_MISMATCH")
                blockers.append("LANGUAGE_RISK_SCREENING_NOT_CERTIFIED")
            effective_target = (
                min(FROZEN_RISK_TARGET, float(contract.risk_target))
                if is_finite_real(contract.risk_target)
                else FROZEN_RISK_TARGET
            )
            if recomputed_ub > effective_target:
                blockers.append("RECOMPUTED_SCREENING_BOUND_EXCEEDS_RISK_TARGET")
                blockers.append("LANGUAGE_RISK_SCREENING_NOT_CERTIFIED")

    # Gate 10: Compute conformal prediction set when policy carries a valid quantile.
    pset: tuple[str, ...] = ()
    conformal_calibrated = False
    if policy is not None and policy.conformal_sufficient and policy.conformal_quantile is not None:
        if (
            is_strict_int(policy.conformal_n_cal)
            and policy.conformal_n_cal > 0
            and is_finite_real(policy.conformal_quantile)
            and (0.0 <= float(policy.conformal_quantile) <= 1.0)
            and contract.conformal_method in ALLOWED_CONFORMAL_METHODS
        ):
            pset = construct_prediction_set_from_quantile(
                record.probabilities,
                float(policy.conformal_quantile),
                method=contract.conformal_method,
            )
            conformal_calibrated = True
            evidence_refs["conformal_quantile"] = float(policy.conformal_quantile)
            evidence_refs["conformal_method"] = contract.conformal_method
            evidence_refs["conformal_n_cal"] = policy.conformal_n_cal
        else:
            blockers.append("INVALID_CONFORMAL_POLICY_PARAMETERS")

    # Deduplicate reason codes preserving deterministic order.
    dedup_blockers = tuple(dict.fromkeys(blockers))

    # Empty calibrated conformal set triggers ABSTAIN (preserving uncertainty honesty).
    if conformal_calibrated and len(pset) == 0:
        reasons = ("EMPTY_CONFORMAL_PREDICTION_SET",) + dedup_blockers
        return DecisionResult(
            outcome=DecisionOutcome.ABSTAIN,
            recommended_label=record.top_label,
            top_probability=record.top_probability,
            rescaled_confidence=record.rescaled_confidence,
            prediction_set=(),
            prediction_set_size=0,
            conformal_calibrated=True,
            reason_codes=reasons,
            evidence_references=evidence_refs,
            execution_authorization=auth,
            is_certified_accept=False,
            disclaimer=DECISION_DISCLAIMER,
        )

    # Default-escalate if ANY governance, provenance, invariant, or screening gate failed.
    if dedup_blockers:
        return DecisionResult(
            outcome=DecisionOutcome.REVIEW,
            recommended_label=record.top_label,
            top_probability=record.top_probability,
            rescaled_confidence=record.rescaled_confidence,
            prediction_set=pset,
            prediction_set_size=len(pset),
            conformal_calibrated=conformal_calibrated,
            reason_codes=dedup_blockers,
            evidence_references=evidence_refs,
            execution_authorization=auth,
            is_certified_accept=False,
            disclaimer=DECISION_DISCLAIMER,
        )

    # Gate 11: Compare raw top_probability (NEVER rescaled_confidence) against policy.threshold.
    assert policy is not None and policy.threshold is not None
    if record.top_probability < float(policy.threshold):
        return DecisionResult(
            outcome=DecisionOutcome.REVIEW,
            recommended_label=record.top_label,
            top_probability=record.top_probability,
            rescaled_confidence=record.rescaled_confidence,
            prediction_set=pset,
            prediction_set_size=len(pset),
            conformal_calibrated=conformal_calibrated,
            reason_codes=("BELOW_SCREENED_PROBABILITY_THRESHOLD",),
            evidence_references=evidence_refs,
            execution_authorization=auth,
            is_certified_accept=False,
            disclaimer=DECISION_DISCLAIMER,
        )

    return DecisionResult(
        outcome=DecisionOutcome.ACCEPT,
        recommended_label=record.top_label,
        top_probability=record.top_probability,
        rescaled_confidence=record.rescaled_confidence,
        prediction_set=pset,
        prediction_set_size=len(pset),
        conformal_calibrated=conformal_calibrated,
        reason_codes=("CERTIFIED_SCREENING_THRESHOLD_MET",),
        evidence_references=evidence_refs,
        execution_authorization=auth,
        is_certified_accept=True,
        disclaimer=DECISION_DISCLAIMER,
    )


__all__ = [
    "DECISION_DISCLAIMER",
    "CERTIFIABLE_RECORD_SOURCE_KINDS",
    "CERTIFIABLE_POLICY_EVIDENCE_TAGS",
    "SCREENING_BOUND_TOLERANCE",
    "decide",
]
