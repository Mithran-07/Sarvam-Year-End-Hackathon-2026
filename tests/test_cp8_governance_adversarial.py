"""Adversarial governance & integrity test suite (CP8 F5 + PV-7 + CP11 F10).

Tests fail-closed behavior against contract forgery, fabricated SCREENING_PASSED,
claimed-vs-recomputed Clopper-Pearson mismatches, delta inflation, placeholder hashes
and version bindings, stale/unexpiring contracts, synthetic/fixture/unknown provenance
in decide(), PV-7 raw p_top vs rescaled confidence directly via decide(), altered
execution_authorization and missing fields in verify_artifact_bundle(), unsigned trust
model disclosure, and independent known-answer SHA-256 test vectors.
"""

from __future__ import annotations

import copy
import hashlib
import math
from types import MappingProxyType
from typing import Any

import pytest

from conformaindic.governance.contracts import (
    CERTIFIABLE_POLICY_EVIDENCE_TAGS,
    CERTIFIABLE_RECORD_SOURCE_KINDS,
    FROZEN_RISK_TARGET,
    DecisionOutcome,
    ExecutionAuthorization,
    LanguagePolicyContract,
    StatisticalDecisionContract,
)
from conformaindic.governance.decision import decide
from conformaindic.governance.integrity import (
    INTEGRITY_MESSAGE_PASSED,
    INTEGRITY_STATUS_FAILED,
    INTEGRITY_STATUS_PASSED,
    UNSIGNED_HASH_DISCLAIMER,
    ArtifactBundle,
    ProtocolManifest,
    StoredVerdictRecord,
    build_artifact_bundle,
    canonical_json_bytes,
    sha256_canonical,
    verify_artifact_bundle,
)
from conformaindic.science.probability import (
    ProbabilityRecord,
    ResponseProvenance,
    expected_rescaled_confidence,
    validate_probability_record,
)
from conformaindic.science.selective_risk import clopper_pearson_upper_bound
from conformaindic.science.synthetic import (
    SyntheticProbabilityRecord,
    generate_synthetic_multilingual_dataset,
)

OPTIONS = ("alarm_set", "weather_query", "calendar_set", "transport_query")
TAXONOMY = {"taxonomy_id": "massive-4-adv", "criteria": {k: f"intent {k}" for k in OPTIONS}}
PROMPT = {"question_id": "intent", "instructions": "classify utterance", "criteria": TAXONOMY["criteria"]}
NOW_UTC = "2026-12-26T12:00:00+00:00"
CREATED_UTC = "2026-12-26T00:00:00+00:00"
EXPIRES_UTC = "2026-12-30T00:00:00+00:00"


def _build_valid_fixture(
    *,
    threshold: float = 0.85,
    m: int = 100,
    k: int = 0,
    delta: float = 0.0125,
    claimed_ub: float | None = None,
    screening_status: str = "SCREENING_PASSED",
    evidence_tag: str = "HELD_OUT_EVAL",
    screening_record_ids_sha256: str | None = "AUTO",
    expires_utc: str | None = EXPIRES_UTC,
    source_kind: str = "held_out_eval",
    record_prompt_sha: str | None = "AUTO",
    p_top: float = 0.93,
) -> tuple[ProtocolManifest, dict[str, Any], StatisticalDecisionContract, ProbabilityRecord, str]:
    tax_sha = sha256_canonical(TAXONOMY)
    prompt_sha = sha256_canonical(PROMPT)
    manifest = ProtocolManifest(
        protocol_version="conformaindic-frozen-p0-v1",
        model_id="sarvam-prism",
        prompt_sha256=prompt_sha,
        taxonomy_id="massive-4-adv",
        taxonomy_sha256=tax_sha,
        dataset_name="Amazon MASSIVE 1.1",
        dataset_version="1.1",
        dataset_license="CC-BY-4.0",
        primary_languages=("en-US", "kn-IN", "ta-IN", "hi-IN"),
        exploratory_languages=(),
        risk_target=0.05,
        conformal_alpha=0.10,
        conformal_primary_method="aps",
        simultaneous_fwer=0.05,
        master_seed=20261226,
        algorithm_version="conformaindic-science-0.2.0",
        calibration_version="cal-p0-v1",
    )
    manifest_sha = sha256_canonical(manifest.to_dict())
    ub = clopper_pearson_upper_bound(k, m, delta) if claimed_ub is None else claimed_ub
    if screening_record_ids_sha256 == "AUTO":
        screen_ids_sha = sha256_canonical([f"cal-b-kn-{i:04d}" for i in range(max(m, 1))])
    else:
        screen_ids_sha = screening_record_ids_sha256

    policy = LanguagePolicyContract(
        language="kn-IN",
        tier="primary_benchmark",
        threshold=threshold,
        screening_status=screening_status,  # type: ignore[arg-type]
        screening_upper_bound=ub,
        screening_delta=delta,
        screening_accepted_count=m,
        screening_error_count=k,
        conformal_quantile=0.90,
        conformal_n_cal=250,
        conformal_sufficient=True,
        temperature=None,
        evidence_tag=evidence_tag,
        screening_record_ids_sha256=screen_ids_sha,
    )
    cal_art = {
        "model_id": "sarvam-prism",
        "taxonomy_id": "massive-4-adv",
        "dataset_version": "1.1",
        "calibration_version": "cal-p0-v1",
        "languages": {"kn-IN": {f: v for f, v in policy.to_dict().items() if f != "language"}},
    }
    contract = StatisticalDecisionContract(
        contract_version="sdc-p0-v1",
        protocol_manifest_sha256=manifest_sha,
        model_id="sarvam-prism",
        prompt_sha256=prompt_sha,
        taxonomy_id="massive-4-adv",
        taxonomy_sha256=tax_sha,
        dataset_version="1.1",
        algorithm_version="conformaindic-science-0.2.0",
        calibration_version="cal-p0-v1",
        calibration_sha256=sha256_canonical(cal_art),
        created_utc=CREATED_UTC,
        expires_utc=expires_utc,
        risk_target=0.05,
        conformal_alpha=0.10,
        conformal_method="aps",
        simultaneous_fwer=0.05,
        language_policies={"kn-IN": policy},
    )
    rem = (1.0 - p_top) / 3.0
    probs = {
        "alarm_set": p_top,
        "weather_query": rem,
        "calendar_set": rem,
        "transport_query": rem,
    }
    rec = validate_probability_record(
        record_id="adv-kn-001",
        language="kn-IN",
        taxonomy_id="massive-4-adv",
        expected_options=OPTIONS,
        probabilities=probs,
        rescaled_confidence=expected_rescaled_confidence(p_top, len(OPTIONS)),
        provenance=ResponseProvenance(
            source_kind=source_kind,  # type: ignore[arg-type]
            provider="sarvam-ai",
            model_id="sarvam-prism",
            request_id="req-adv-001",
            prompt_sha256=prompt_sha if record_prompt_sha == "AUTO" else record_prompt_sha,
        ),
    )
    return manifest, cal_art, contract, rec, manifest_sha


def _bypass_contract_attr(contract: StatisticalDecisionContract, **overrides: Any) -> StatisticalDecisionContract:
    """Simulate a hostile caller bypassing __post_init__ via object.__new__ + __setattr__."""
    forged = object.__new__(StatisticalDecisionContract)
    for field_name in contract.__dataclass_fields__:
        val = overrides.get(field_name, getattr(contract, field_name))
        if field_name == "language_policies" and not isinstance(val, MappingProxyType):
            val = MappingProxyType(dict(val))
        object.__setattr__(forged, field_name, val)
    return forged


# ==================== F5: Contract Invariants & Forgery ====================


@pytest.mark.parametrize("bad_target", [0.0, 0.049, 0.051, 0.075, 0.10, 0.50, -0.05, float("nan"), float("inf"), True])
def test_f5_rejects_non_frozen_risk_target_at_construction_and_decide(bad_target: Any):
    manifest, _cal, contract, rec, manifest_sha = _build_valid_fixture()
    data = contract.to_dict()
    data["risk_target"] = bad_target
    with pytest.raises(ValueError):
        StatisticalDecisionContract.from_dict(data)

    # Even if constructor invariants are bypassed, decide() MUST fail closed.
    forged = _bypass_contract_attr(contract, risk_target=bad_target)
    res = decide(
        rec,
        forged,
        now_utc=NOW_UTC,
        expected_taxonomy_sha256=manifest.taxonomy_sha256,
        expected_prompt_sha256=manifest.prompt_sha256,
        expected_protocol_manifest_sha256=manifest_sha,
    )
    assert res.outcome == DecisionOutcome.REVIEW
    assert res.is_certified_accept is False
    assert "INVALID_RISK_TARGET" in res.reason_codes


@pytest.mark.parametrize(
    "hash_field",
    ["protocol_manifest_sha256", "prompt_sha256", "taxonomy_sha256", "calibration_sha256"],
)
@pytest.mark.parametrize(
    "bad_hash",
    [
        "",
        "   ",
        "placeholder",
        "cal-sha-placeholder",
        "todo",
        "test",
        "deadbeef",
        "0" * 64,
        "A" * 64,  # uppercase non-canonical hex
        "a" * 63,  # wrong length
        "g" * 64,  # non-hex
    ],
)
def test_f5_rejects_placeholder_or_malformed_hashes(hash_field: str, bad_hash: str):
    manifest, _cal, contract, rec, manifest_sha = _build_valid_fixture()
    data = contract.to_dict()
    data[hash_field] = bad_hash
    with pytest.raises(ValueError):
        StatisticalDecisionContract.from_dict(data)

    forged = _bypass_contract_attr(contract, **{hash_field: bad_hash})
    res = decide(
        rec,
        forged,
        now_utc=NOW_UTC,
        expected_taxonomy_sha256=manifest.taxonomy_sha256,
        expected_prompt_sha256=manifest.prompt_sha256,
        expected_protocol_manifest_sha256=manifest_sha,
    )
    assert res.outcome == DecisionOutcome.REVIEW
    assert res.is_certified_accept is False
    assert "INVALID_OR_PLACEHOLDER_ARTIFACT_HASH" in res.reason_codes


@pytest.mark.parametrize(
    "binding_field",
    [
        "contract_version",
        "model_id",
        "taxonomy_id",
        "dataset_version",
        "algorithm_version",
        "calibration_version",
    ],
)
@pytest.mark.parametrize(
    "placeholder_val",
    ["", "   ", "placeholder", "v1-placeholder", "todo", "TODO-1", "test", "sdc-test-v1", "dummy", "fake", "tbd", "unknown", "N/A"],
)
def test_f5_rejects_placeholder_version_and_id_bindings(binding_field: str, placeholder_val: str):
    manifest, _cal, contract, rec, manifest_sha = _build_valid_fixture()
    data = contract.to_dict()
    data[binding_field] = placeholder_val
    with pytest.raises(ValueError):
        StatisticalDecisionContract.from_dict(data)

    forged = _bypass_contract_attr(contract, **{binding_field: placeholder_val})
    res = decide(
        rec,
        forged,
        now_utc=NOW_UTC,
        expected_taxonomy_sha256=manifest.taxonomy_sha256,
        expected_prompt_sha256=manifest.prompt_sha256,
        expected_protocol_manifest_sha256=manifest_sha,
    )
    assert res.outcome == DecisionOutcome.REVIEW
    assert res.is_certified_accept is False
    assert "INVALID_OR_PLACEHOLDER_CONTRACT_BINDING" in res.reason_codes


def test_f5_rejects_invalid_delta_fwer_alpha_threshold_and_timestamps():
    _m, _cal, contract, _rec, _msha = _build_valid_fixture()
    base = contract.to_dict()

    for bad_fwer in (0.0, -0.01, 0.06, 0.50, 1.0, float("nan"), True):
        d = copy.deepcopy(base)
        d["simultaneous_fwer"] = bad_fwer
        with pytest.raises(ValueError):
            StatisticalDecisionContract.from_dict(d)

    for bad_alpha in (0.0, 1.0, -0.1, 1.2, float("inf")):
        d = copy.deepcopy(base)
        d["conformal_alpha"] = bad_alpha
        with pytest.raises(ValueError):
            StatisticalDecisionContract.from_dict(d)

    for bad_thr in (-0.01, 1.01, float("nan"), True):
        d = copy.deepcopy(base)
        d["language_policies"]["kn-IN"]["threshold"] = bad_thr
        with pytest.raises(ValueError):
            StatisticalDecisionContract.from_dict(d)

    # Naive timestamp without timezone rejected; expires_utc < created_utc rejected.
    d_naive = copy.deepcopy(base)
    d_naive["created_utc"] = "2026-12-26T00:00:00"
    with pytest.raises(ValueError):
        StatisticalDecisionContract.from_dict(d_naive)

    d_rev = copy.deepcopy(base)
    d_rev["expires_utc"] = "2026-12-25T00:00:00+00:00"
    with pytest.raises(ValueError):
        StatisticalDecisionContract.from_dict(d_rev)


# ==================== F5: Fabricated SCREENING_PASSED & Recomputed Clopper-Pearson ====================


def test_f5_rejects_fabricated_screening_passed_with_m_zero():
    manifest, _cal, contract, rec, manifest_sha = _build_valid_fixture(
        m=0, k=0, delta=0.0125, claimed_ub=0.01, screening_status="SCREENING_PASSED"
    )
    res = decide(
        rec,
        contract,
        now_utc=NOW_UTC,
        expected_taxonomy_sha256=manifest.taxonomy_sha256,
        expected_prompt_sha256=manifest.prompt_sha256,
        expected_protocol_manifest_sha256=manifest_sha,
    )
    assert res.outcome == DecisionOutcome.REVIEW
    assert res.is_certified_accept is False
    assert "SCREENING_ZERO_ACCEPTED_OBSERVATIONS" in res.reason_codes
    assert res.evidence_references["recomputed_screening_upper_bound"] == 1.0


def test_f5_rejects_forged_low_upper_bound_when_recomputed_exceeds_target():
    # k=5, m=20, delta=0.05 -> exact CP upper bound is ~0.4556 >> 0.05, but caller claims 0.02.
    manifest, _cal, contract, rec, manifest_sha = _build_valid_fixture(
        m=20, k=5, delta=0.05, claimed_ub=0.02, screening_status="SCREENING_PASSED"
    )
    res = decide(
        rec,
        contract,
        now_utc=NOW_UTC,
        expected_taxonomy_sha256=manifest.taxonomy_sha256,
        expected_prompt_sha256=manifest.prompt_sha256,
        expected_protocol_manifest_sha256=manifest_sha,
    )
    assert res.outcome == DecisionOutcome.REVIEW
    assert res.is_certified_accept is False
    assert "CLAIMED_SCREENING_BOUND_MISMATCH" in res.reason_codes
    assert "RECOMPUTED_SCREENING_BOUND_EXCEEDS_RISK_TARGET" in res.reason_codes
    assert math.isclose(
        res.evidence_references["recomputed_screening_upper_bound"],
        clopper_pearson_upper_bound(5, 20, 0.05),
        abs_tol=1e-9,
    )


def test_f5_rejects_honest_bound_above_5pct_with_forged_screening_passed():
    # CP-3: k=0, m=50, delta=0.05 -> exact CP upper bound ~0.0582 > 0.05.
    manifest, _cal, contract, rec, manifest_sha = _build_valid_fixture(
        m=50, k=0, delta=0.05, claimed_ub=None, screening_status="SCREENING_PASSED"
    )
    res = decide(
        rec,
        contract,
        now_utc=NOW_UTC,
        expected_taxonomy_sha256=manifest.taxonomy_sha256,
        expected_prompt_sha256=manifest.prompt_sha256,
        expected_protocol_manifest_sha256=manifest_sha,
    )
    assert res.outcome == DecisionOutcome.REVIEW
    assert res.is_certified_accept is False
    assert "RECOMPUTED_SCREENING_BOUND_EXCEEDS_RISK_TARGET" in res.reason_codes


def test_f5_rejects_claimed_bound_mismatch_even_when_recomputed_passes():
    # k=0, m=100, delta=0.0125 -> actual U ~ 0.04287 <= 0.05, caller falsely claims 0.0100.
    manifest, _cal, contract, rec, manifest_sha = _build_valid_fixture(
        m=100, k=0, delta=0.0125, claimed_ub=0.01, screening_status="SCREENING_PASSED"
    )
    res = decide(
        rec,
        contract,
        now_utc=NOW_UTC,
        expected_taxonomy_sha256=manifest.taxonomy_sha256,
        expected_prompt_sha256=manifest.prompt_sha256,
        expected_protocol_manifest_sha256=manifest_sha,
    )
    assert res.outcome == DecisionOutcome.REVIEW
    assert res.is_certified_accept is False
    assert "CLAIMED_SCREENING_BOUND_MISMATCH" in res.reason_codes


def test_f5_rejects_delta_inflation_attack():
    # At k=0, m=20, delta=0.65 yields U=0.0213 <= 0.05, trying to fake a pass with 35% confidence!
    manifest, _cal, contract, rec, manifest_sha = _build_valid_fixture(
        m=20, k=0, delta=0.65, claimed_ub=None, screening_status="SCREENING_PASSED"
    )
    res = decide(
        rec,
        contract,
        now_utc=NOW_UTC,
        expected_taxonomy_sha256=manifest.taxonomy_sha256,
        expected_prompt_sha256=manifest.prompt_sha256,
        expected_protocol_manifest_sha256=manifest_sha,
    )
    assert res.outcome == DecisionOutcome.REVIEW
    assert res.is_certified_accept is False
    assert "INVALID_SCREENING_DELTA" in res.reason_codes


def test_f5_rejects_missing_cal_b_evidence_binding_and_stale_or_unexpiring_contracts():
    manifest, _cal, contract_no_ids, rec, manifest_sha = _build_valid_fixture(
        screening_record_ids_sha256=None
    )
    r_noid = decide(
        rec,
        contract_no_ids,
        now_utc=NOW_UTC,
        expected_taxonomy_sha256=manifest.taxonomy_sha256,
        expected_prompt_sha256=manifest.prompt_sha256,
        expected_protocol_manifest_sha256=manifest_sha,
    )
    assert r_noid.outcome == DecisionOutcome.REVIEW
    assert "MISSING_OR_INVALID_SCREENING_EVIDENCE_BINDING" in r_noid.reason_codes

    # Unexpiring contract (expires_utc=None) fails closed.
    manifest2, _cal2, contract_no_exp, rec2, manifest_sha2 = _build_valid_fixture(expires_utc=None)
    r_noexp = decide(
        rec2,
        contract_no_exp,
        now_utc=NOW_UTC,
        expected_taxonomy_sha256=manifest2.taxonomy_sha256,
        expected_prompt_sha256=manifest2.prompt_sha256,
        expected_protocol_manifest_sha256=manifest_sha2,
    )
    assert r_noexp.outcome == DecisionOutcome.REVIEW
    assert "MISSING_CONTRACT_EXPIRY" in r_noexp.reason_codes

    # Evaluation timestamp before contract creation fails closed.
    manifest3, _cal3, contract3, rec3, manifest_sha3 = _build_valid_fixture()
    r_early = decide(
        rec3,
        contract3,
        now_utc="2026-12-25T23:59:59+00:00",
        expected_taxonomy_sha256=manifest3.taxonomy_sha256,
        expected_prompt_sha256=manifest3.prompt_sha256,
        expected_protocol_manifest_sha256=manifest_sha3,
    )
    assert r_early.outcome == DecisionOutcome.REVIEW
    assert "EVALUATION_BEFORE_CONTRACT_CREATION" in r_early.reason_codes

    # Missing prompt_sha256 on record provenance fails closed.
    manifest4, _cal4, contract4, rec_no_prompt, manifest_sha4 = _build_valid_fixture(record_prompt_sha=None)
    r_noprompt = decide(
        rec_no_prompt,
        contract4,
        now_utc=NOW_UTC,
        expected_taxonomy_sha256=manifest4.taxonomy_sha256,
        expected_prompt_sha256=manifest4.prompt_sha256,
        expected_protocol_manifest_sha256=manifest_sha4,
    )
    assert r_noprompt.outcome == DecisionOutcome.REVIEW
    assert "MISSING_PROMPT_HASH_PROVENANCE" in r_noprompt.reason_codes


# ==================== F5: Explicit Allowlist & Synthetic Provenance in decide() ====================


@pytest.mark.parametrize(
    "bad_policy_tag",
    ["SYNTHETIC", "OFFLINE_FIXTURE", "CACHED_LIVE", "LIVE_API", "UNKNOWN", "FORGED_ALLOW", "held_out_eval"],
)
def test_f5_allowlist_blocks_non_held_out_policy_evidence_tags(bad_policy_tag: str):
    assert bad_policy_tag not in CERTIFIABLE_POLICY_EVIDENCE_TAGS
    manifest, _cal, contract, rec, manifest_sha = _build_valid_fixture(evidence_tag=bad_policy_tag)
    res = decide(
        rec,
        contract,
        now_utc=NOW_UTC,
        expected_taxonomy_sha256=manifest.taxonomy_sha256,
        expected_prompt_sha256=manifest.prompt_sha256,
        expected_protocol_manifest_sha256=manifest_sha,
    )
    assert res.outcome == DecisionOutcome.REVIEW
    assert res.is_certified_accept is False
    assert "NON_VERIFIED_EVIDENCE_CANNOT_CERTIFY_ACCEPT" in res.reason_codes


def test_f5_synthetic_probability_record_and_spoofed_metadata_never_accept():
    # 1. Real SyntheticProbabilityRecord from generator -> MUST NEVER ACCEPT.
    ds = generate_synthetic_multilingual_dataset(seed=20261226, n_cal_a_per_lang=2, n_cal_b_per_lang=2, n_test_per_lang=2)
    syn_rec = next(r for r in ds.test if r.language == "kn-IN")
    assert isinstance(syn_rec, SyntheticProbabilityRecord)

    manifest, _cal, contract, _rec, manifest_sha = _build_valid_fixture()
    res_syn = decide(
        syn_rec,
        contract,
        now_utc=NOW_UTC,
        expected_taxonomy_sha256=manifest.taxonomy_sha256,
        expected_prompt_sha256=manifest.prompt_sha256,
        expected_protocol_manifest_sha256=manifest_sha,
    )
    assert res_syn.outcome == DecisionOutcome.REVIEW
    assert res_syn.is_certified_accept is False
    assert "NON_VERIFIED_EVIDENCE_CANNOT_CERTIFY_ACCEPT" in res_syn.reason_codes

    # 2. Caller spoofs source_kind="held_out_eval" on a record with synthetic metadata or synthetic provider.
    spoof_meta_rec = validate_probability_record(
        record_id="spoof-meta",
        language="kn-IN",
        taxonomy_id="massive-4-adv",
        expected_options=OPTIONS,
        probabilities={"alarm_set": 0.96, "weather_query": 0.02, "calendar_set": 0.01, "transport_query": 0.01},
        provenance=ResponseProvenance(
            source_kind="held_out_eval",
            provider="sarvam-ai",
            model_id="sarvam-prism",
            prompt_sha256=contract.prompt_sha256,
        ),
        extra_metadata={"synthetic_generator": True},
    )
    r_meta = decide(spoof_meta_rec, contract, now_utc=NOW_UTC)
    assert r_meta.outcome == DecisionOutcome.REVIEW
    assert "NON_VERIFIED_EVIDENCE_CANNOT_CERTIFY_ACCEPT" in r_meta.reason_codes

    spoof_prov_rec = validate_probability_record(
        record_id="spoof-prov",
        language="kn-IN",
        taxonomy_id="massive-4-adv",
        expected_options=OPTIONS,
        probabilities={"alarm_set": 0.96, "weather_query": 0.02, "calendar_set": 0.01, "transport_query": 0.01},
        provenance=ResponseProvenance(
            source_kind="held_out_eval",
            provider="conformaindic-synthetic-generator",
            model_id="sarvam-prism",
            prompt_sha256=contract.prompt_sha256,
        ),
    )
    r_prov = decide(spoof_prov_rec, contract, now_utc=NOW_UTC)
    assert r_prov.outcome == DecisionOutcome.REVIEW
    assert "NON_VERIFIED_EVIDENCE_CANNOT_CERTIFY_ACCEPT" in r_prov.reason_codes

    # 3. Unknown source_kind injected by bypassing ResponseProvenance.__post_init__ -> fails allowlist.
    assert "custom_untrusted" not in CERTIFIABLE_RECORD_SOURCE_KINDS
    bad_prov = object.__new__(ResponseProvenance)
    for f_name in spoof_prov_rec.provenance.__dataclass_fields__:
        val = "custom_untrusted" if f_name == "source_kind" else getattr(spoof_prov_rec.provenance, f_name)
        if f_name == "provider":
            val = "sarvam-ai"
        object.__setattr__(bad_prov, f_name, val)
    bad_rec = object.__new__(ProbabilityRecord)
    for f_name in spoof_prov_rec.__dataclass_fields__:
        val = bad_prov if f_name == "provenance" else getattr(spoof_prov_rec, f_name)
        object.__setattr__(bad_rec, f_name, val)
    r_unk = decide(bad_rec, contract, now_utc=NOW_UTC)
    assert r_unk.outcome == DecisionOutcome.REVIEW
    assert "NON_VERIFIED_EVIDENCE_CANNOT_CERTIFY_ACCEPT" in r_unk.reason_codes


    # 4. Tampered ProbabilityRecord state (NaN top_probability or mismatch with probabilities map) -> ABSTAIN.
    tampered_rec = object.__new__(ProbabilityRecord)
    for f_name in spoof_prov_rec.__dataclass_fields__:
        val = float("nan") if f_name == "top_probability" else getattr(spoof_prov_rec, f_name)
        object.__setattr__(tampered_rec, f_name, val)
    r_nan = decide(tampered_rec, contract, now_utc=NOW_UTC)
    assert r_nan.outcome == DecisionOutcome.ABSTAIN
    assert r_nan.is_certified_accept is False
    assert "INVALID_OR_MISSING_PROBABILITY_RECORD" in r_nan.reason_codes


def test_f5_execution_authorization_boundary_cannot_be_weakened():
    with pytest.raises(ValueError):
        ExecutionAuthorization(can_execute_external_action=True)
    with pytest.raises(ValueError):
        ExecutionAuthorization(can_execute_external_action=False, requires_external_policy_gate=False)

    manifest, _cal, contract, rec, manifest_sha = _build_valid_fixture()
    res = decide(
        rec,
        contract,
        now_utc=NOW_UTC,
        expected_taxonomy_sha256=manifest.taxonomy_sha256,
        expected_prompt_sha256=manifest.prompt_sha256,
        expected_protocol_manifest_sha256=manifest_sha,
    )
    assert res.outcome == DecisionOutcome.ACCEPT
    assert res.is_certified_accept is True
    assert res.execution_authorization.can_execute_external_action is False
    assert res.execution_authorization.requires_external_policy_gate is True


# ==================== PV-7 via decide() ====================


def test_pv7_decide_thresholds_raw_p_top_not_rescaled_confidence():
    # K=4, threshold=0.85: p_top=0.8500 -> rescaled_confidence=(0.85 - 0.25)/0.75 = 0.8000 < 0.85.
    manifest, _cal, contract, rec_at_boundary, manifest_sha = _build_valid_fixture(
        threshold=0.85, p_top=0.85
    )
    assert math.isclose(rec_at_boundary.top_probability, 0.85, abs_tol=1e-12)
    assert rec_at_boundary.rescaled_confidence is not None
    assert math.isclose(rec_at_boundary.rescaled_confidence, 0.80, abs_tol=1e-9)

    dec_accept = decide(
        rec_at_boundary,
        contract,
        now_utc=NOW_UTC,
        expected_taxonomy_sha256=manifest.taxonomy_sha256,
        expected_prompt_sha256=manifest.prompt_sha256,
        expected_protocol_manifest_sha256=manifest_sha,
    )
    assert dec_accept.outcome == DecisionOutcome.ACCEPT
    assert dec_accept.is_certified_accept is True
    assert dec_accept.execution_authorization.can_execute_external_action is False

    # Just below raw p_top threshold (0.849 < 0.85) escalates to REVIEW.
    manifest2, _cal2, contract2, rec_below, manifest_sha2 = _build_valid_fixture(
        threshold=0.85, p_top=0.849
    )
    dec_review = decide(
        rec_below,
        contract2,
        now_utc=NOW_UTC,
        expected_taxonomy_sha256=manifest2.taxonomy_sha256,
        expected_prompt_sha256=manifest2.prompt_sha256,
        expected_protocol_manifest_sha256=manifest_sha2,
    )
    assert dec_review.outcome == DecisionOutcome.REVIEW
    assert "BELOW_SCREENED_PROBABILITY_THRESHOLD" in dec_review.reason_codes


# ==================== F10: Integrity Verifier & Unsigned Trust Model ====================


def _build_clean_bundle():
    manifest, cal_art, contract, rec, manifest_sha = _build_valid_fixture()
    verdict = decide(
        rec,
        contract,
        now_utc=NOW_UTC,
        expected_taxonomy_sha256=manifest.taxonomy_sha256,
        expected_prompt_sha256=manifest.prompt_sha256,
        expected_protocol_manifest_sha256=manifest_sha,
    )
    assert verdict.outcome == DecisionOutcome.ACCEPT
    bundle = build_artifact_bundle(
        manifest=manifest,
        taxonomy=TAXONOMY,
        prompt=PROMPT,
        calibration_artifact=cal_art,
        contract=contract,
        stored_verdicts=(StoredVerdictRecord(rec.to_dict(), verdict.to_dict(), NOW_UTC),),
    )
    return bundle, rec, verdict


@pytest.mark.parametrize(
    "exec_mutator",
    [
        lambda sv: sv["execution_authorization"].update({"can_execute_external_action": True}),
        lambda sv: sv["execution_authorization"].update({"requires_external_policy_gate": False}),
        lambda sv: sv["execution_authorization"].update({"boundary_note": "auto-execute approved"}),
        lambda sv: sv["execution_authorization"].update({"extra_bypass_flag": True}),
        lambda sv: sv.pop("execution_authorization"),
    ],
)
def test_f10_rejects_all_execution_authorization_tampering(exec_mutator):
    bundle, rec, verdict = _build_clean_bundle()
    clean_rep = verify_artifact_bundle(bundle, now_utc=NOW_UTC)
    assert clean_rep.passed is True
    assert clean_rep.verdicts_matched == 1

    tampered_sv = copy.deepcopy(verdict.to_dict())
    exec_mutator(tampered_sv)
    bad_bundle = ArtifactBundle(
        manifest=bundle.manifest,
        taxonomy=bundle.taxonomy,
        prompt=bundle.prompt,
        calibration_artifact=bundle.calibration_artifact,
        contract=bundle.contract,
        artifact_hashes=bundle.artifact_hashes,
        stored_verdicts=(StoredVerdictRecord(rec.to_dict(), tampered_sv, NOW_UTC),),
    )
    rep = verify_artifact_bundle(bad_bundle, now_utc=NOW_UTC)
    assert rep.passed is False
    assert rep.verdicts_matched == 0
    assert "EXECUTION_AUTHORIZATION_VIOLATION" in rep.summary_codes
    assert rep.integrity_status == INTEGRITY_STATUS_FAILED


def test_f10_rejects_altered_verdict_fields_and_missing_required_artifact_fields():
    bundle, rec, verdict = _build_clean_bundle()

    # 1. Subtle verdict tamper: alter evidence_references while keeping outcome/cert identical.
    sv_refs = copy.deepcopy(verdict.to_dict())
    sv_refs["evidence_references"]["model_id"] = "tampered-model"
    b_refs = ArtifactBundle(
        manifest=bundle.manifest,
        taxonomy=bundle.taxonomy,
        prompt=bundle.prompt,
        calibration_artifact=bundle.calibration_artifact,
        contract=bundle.contract,
        artifact_hashes=bundle.artifact_hashes,
        stored_verdicts=(StoredVerdictRecord(rec.to_dict(), sv_refs, NOW_UTC),),
    )
    rep_refs = verify_artifact_bundle(b_refs, now_utc=NOW_UTC)
    assert rep_refs.passed is False
    assert "STORED_VERDICT_MISMATCH" in rep_refs.summary_codes

    # 2. Missing required field in calibration_artifact (even with freshly recomputed hashes!).
    cal_missing = copy.deepcopy(bundle.calibration_artifact)
    cal_missing.pop("model_id")
    bad_contract = copy.deepcopy(bundle.contract)
    bad_contract["calibration_sha256"] = sha256_canonical(cal_missing)
    rehashed = dict(bundle.artifact_hashes)
    rehashed["calibration_artifact"] = sha256_canonical(cal_missing)
    rehashed["contract"] = sha256_canonical(bad_contract)
    b_cal_missing = ArtifactBundle(
        manifest=bundle.manifest,
        taxonomy=bundle.taxonomy,
        prompt=bundle.prompt,
        calibration_artifact=cal_missing,
        contract=bad_contract,
        artifact_hashes=rehashed,
        stored_verdicts=bundle.stored_verdicts,
    )
    rep_missing = verify_artifact_bundle(b_cal_missing, now_utc=NOW_UTC)
    assert rep_missing.passed is False
    assert "MISSING_REQUIRED_FIELD" in rep_missing.summary_codes
    assert "VERSION_BINDING_MISMATCH" in rep_missing.summary_codes

    # 3. Missing language entry in calibration_artifact.languages (even if re-hashed).
    cal_no_lang = copy.deepcopy(bundle.calibration_artifact)
    cal_no_lang["languages"] = {}
    c_no_lang = copy.deepcopy(bundle.contract)
    c_no_lang["calibration_sha256"] = sha256_canonical(cal_no_lang)
    rh2 = dict(bundle.artifact_hashes)
    rh2["calibration_artifact"] = sha256_canonical(cal_no_lang)
    rh2["contract"] = sha256_canonical(c_no_lang)
    b_no_lang = ArtifactBundle(
        manifest=bundle.manifest,
        taxonomy=bundle.taxonomy,
        prompt=bundle.prompt,
        calibration_artifact=cal_no_lang,
        contract=c_no_lang,
        artifact_hashes=rh2,
        stored_verdicts=bundle.stored_verdicts,
    )
    rep_no_lang = verify_artifact_bundle(b_no_lang, now_utc=NOW_UTC)
    assert rep_no_lang.passed is False
    assert "MISSING_CALIBRATION_BINDING" in rep_no_lang.summary_codes

    # 4. Self-consistent re-hashed bundle claiming SCREENING_PASSED on SYNTHETIC evidence MUST fail.
    cal_syn = copy.deepcopy(bundle.calibration_artifact)
    cal_syn["languages"]["kn-IN"]["evidence_tag"] = "SYNTHETIC"
    c_syn = copy.deepcopy(bundle.contract)
    c_syn["language_policies"]["kn-IN"]["evidence_tag"] = "SYNTHETIC"
    c_syn["calibration_sha256"] = sha256_canonical(cal_syn)
    rh3 = dict(bundle.artifact_hashes)
    rh3["calibration_artifact"] = sha256_canonical(cal_syn)
    rh3["contract"] = sha256_canonical(c_syn)
    b_syn = ArtifactBundle(
        manifest=bundle.manifest,
        taxonomy=bundle.taxonomy,
        prompt=bundle.prompt,
        calibration_artifact=cal_syn,
        contract=c_syn,
        artifact_hashes=rh3,
        stored_verdicts=(),
    )
    rep_syn = verify_artifact_bundle(b_syn, now_utc=NOW_UTC)
    assert rep_syn.passed is False
    assert "NON_VERIFIED_EVIDENCE_SCREENING_PASSED" in rep_syn.summary_codes

    # 5. Missing now_utc when contract expires_utc is set -> fail closed.
    rep_nots = verify_artifact_bundle(bundle, now_utc=None)
    assert rep_nots.passed is False
    assert "MISSING_EVALUATION_TIMESTAMP" in rep_nots.summary_codes

    # 6. Stored verdict missing a required field or adding an unexpected field -> fail closed.
    sv_missing = copy.deepcopy(verdict.to_dict())
    sv_missing.pop("is_certified_accept")
    b_sv_missing = ArtifactBundle(
        manifest=bundle.manifest,
        taxonomy=bundle.taxonomy,
        prompt=bundle.prompt,
        calibration_artifact=bundle.calibration_artifact,
        contract=bundle.contract,
        artifact_hashes=bundle.artifact_hashes,
        stored_verdicts=(StoredVerdictRecord(rec.to_dict(), sv_missing, NOW_UTC),),
    )
    rep_sv_missing = verify_artifact_bundle(b_sv_missing, now_utc=NOW_UTC)
    assert rep_sv_missing.passed is False
    assert "STORED_VERDICT_MISSING_FIELDS" in rep_sv_missing.summary_codes

    sv_extra = copy.deepcopy(verdict.to_dict())
    sv_extra["injected_bypass"] = True
    b_sv_extra = ArtifactBundle(
        manifest=bundle.manifest,
        taxonomy=bundle.taxonomy,
        prompt=bundle.prompt,
        calibration_artifact=bundle.calibration_artifact,
        contract=bundle.contract,
        artifact_hashes=bundle.artifact_hashes,
        stored_verdicts=(StoredVerdictRecord(rec.to_dict(), sv_extra, NOW_UTC),),
    )
    rep_sv_extra = verify_artifact_bundle(b_sv_extra, now_utc=NOW_UTC)
    assert rep_sv_extra.passed is False
    assert "STORED_VERDICT_UNEXPECTED_FIELDS" in rep_sv_extra.summary_codes

    # 7. Altered protocol risk_target (0.10) even if freshly re-hashed -> fail closed.
    m_bad_rt = copy.deepcopy(bundle.manifest)
    m_bad_rt["risk_target"] = 0.10
    c_bad_rt = copy.deepcopy(bundle.contract)
    c_bad_rt["risk_target"] = 0.10
    c_bad_rt["protocol_manifest_sha256"] = sha256_canonical(m_bad_rt)
    rh4 = dict(bundle.artifact_hashes)
    rh4["manifest"] = sha256_canonical(m_bad_rt)
    rh4["contract"] = sha256_canonical(c_bad_rt)
    b_bad_rt = ArtifactBundle(
        manifest=m_bad_rt,
        taxonomy=bundle.taxonomy,
        prompt=bundle.prompt,
        calibration_artifact=bundle.calibration_artifact,
        contract=c_bad_rt,
        artifact_hashes=rh4,
        stored_verdicts=(),
    )
    rep_bad_rt = verify_artifact_bundle(b_bad_rt, now_utc=NOW_UTC)
    assert rep_bad_rt.passed is False
    assert "INVALID_RISK_TARGET" in rep_bad_rt.summary_codes
    assert "CONTRACT_DESERIALIZATION_FAILED" in rep_bad_rt.summary_codes


def test_f10_unsigned_trust_model_wording_explicit_and_honest():
    bundle, _rec, _verdict = _build_clean_bundle()
    rep = verify_artifact_bundle(bundle, now_utc=NOW_UTC)
    assert rep.passed is True
    assert rep.integrity_status == INTEGRITY_STATUS_PASSED
    assert rep.integrity_message == INTEGRITY_MESSAGE_PASSED
    assert "internal consistency verified" in rep.integrity_message.lower()
    assert "origin unauthenticated" in rep.integrity_message.lower()
    assert "malicious producer" in rep.integrity_message.lower()
    assert "origin unauthenticated" in UNSIGNED_HASH_DISCLAIMER.lower()
    assert "malicious producer" in UNSIGNED_HASH_DISCLAIMER.lower()
    assert "do NOT provide cryptographic authentication" in UNSIGNED_HASH_DISCLAIMER
    rep_dict = rep.to_dict()
    assert rep_dict["integrity_status"] == INTEGRITY_STATUS_PASSED
    assert rep_dict["integrity_message"] == INTEGRITY_MESSAGE_PASSED


# ==================== Known-Answer SHA-256 Test Vectors ====================


def test_f10_known_answer_sha256_canonical_vectors():
    # NIST / RFC standard SHA-256 of exact 2-byte UTF-8 canonical JSON "{}"
    assert canonical_json_bytes({}) == b"{}"
    assert (
        sha256_canonical({})
        == "44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a"
    )

    # Sorted keys, compact separators, -0.0 -> 0.0, UTF-8 Kannada text preserved verbatim
    obj_a = {"z": -0.0, "a": [1, True, "ಕನ್ನಡ"]}
    obj_b = {"a": [1, True, "ಕನ್ನಡ"], "z": 0.0}
    expected_bytes = '{"a":[1,true,"ಕನ್ನಡ"],"z":0.0}'.encode("utf-8")
    expected_digest = hashlib.sha256(expected_bytes).hexdigest()
    assert canonical_json_bytes(obj_a) == expected_bytes
    assert canonical_json_bytes(obj_b) == expected_bytes
    assert sha256_canonical(obj_a) == expected_digest
    assert sha256_canonical(obj_b) == expected_digest
    # Independently verified via OS `shasum -a 256` on canonical UTF-8 JSON payloads
    assert (
        sha256_canonical({"b": "hello", "a": 1})
        == "d84ab9f85753473707229d00b92623f0f9a1b8b9bf69763fc5cfc692b56c236b"
    )
    assert (
        sha256_canonical("abc")
        == "6cc43f858fbb763301637b5af970e2a46b46f461f27e5a0f41e009c59b827b25"
    )
