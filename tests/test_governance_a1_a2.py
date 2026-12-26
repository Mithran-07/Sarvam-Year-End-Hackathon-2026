"""Deterministic negative-test catalogue for A1 (Governance) and Minimal A2 (Integrity)."""

from __future__ import annotations

import copy

import pytest

from conformaindic.governance import (
    UNSIGNED_HASH_DISCLAIMER,
    ArtifactBundle,
    DecisionOutcome,
    ExecutionAuthorization,
    LanguagePolicyContract,
    ProtocolManifest,
    StatisticalDecisionContract,
    StoredVerdictRecord,
    build_artifact_bundle,
    canonical_json_bytes,
    decide,
    sha256_canonical,
    verify_artifact_bundle,
)
from conformaindic.science.probability import ResponseProvenance, validate_probability_record

OPTIONS = ("alarm", "weather", "calendar", "transport")
TAXONOMY = {"taxonomy_id": "massive-4-demo", "criteria": {k: f"desc {k}" for k in OPTIONS}}
PROMPT = {"question_id": "q", "instructions": "pick one", "criteria": TAXONOMY["criteria"]}


def _make_passing_setup():
    tax_sha = sha256_canonical(TAXONOMY)
    prompt_sha = sha256_canonical(PROMPT)
    manifest = ProtocolManifest(
        protocol_version="proto-v1",
        model_id="sarvam-prism",
        prompt_sha256=prompt_sha,
        taxonomy_id="massive-4-demo",
        taxonomy_sha256=tax_sha,
        dataset_name="massive-4-demo",
        dataset_version="v1",
        dataset_license="CC-BY-4.0",
        primary_languages=("kn-IN", "ta-IN", "hi-IN", "en-US"),
        exploratory_languages=("te-IN",),
        risk_target=0.05,
        conformal_alpha=0.10,
        conformal_primary_method="lac",
        simultaneous_fwer=0.05,
        master_seed=20261226,
        algorithm_version="alg-v1",
        calibration_version="cal-v1",
    )
    manifest_sha = sha256_canonical(manifest.to_dict())
    # Exact bound for k=0, m=100, delta=0.0125 is ~0.04287 <= 0.05
    from conformaindic.science.selective_risk import clopper_pearson_upper_bound

    ub = clopper_pearson_upper_bound(0, 100, 0.0125)
    kn_screen_sha = sha256_canonical([f"cal-b-kn-{i:04d}" for i in range(100)])
    te_screen_sha = sha256_canonical([f"cal-b-te-{i:04d}" for i in range(100)])
    kn_policy = LanguagePolicyContract(
        language="kn-IN",
        tier="primary_benchmark",
        threshold=0.85,
        screening_status="SCREENING_PASSED",
        screening_upper_bound=ub,
        screening_delta=0.0125,
        screening_accepted_count=100,
        screening_error_count=0,
        conformal_quantile=0.25,
        conformal_n_cal=200,
        conformal_sufficient=True,
        temperature=None,
        evidence_tag="HELD_OUT_EVAL",
        screening_record_ids_sha256=kn_screen_sha,
    )
    te_policy = LanguagePolicyContract(
        language="te-IN",
        tier="exploratory_application",
        threshold=0.80,
        screening_status="SCREENING_PASSED",
        screening_upper_bound=ub,
        screening_delta=0.0125,
        screening_accepted_count=100,
        screening_error_count=0,
        conformal_quantile=0.30,
        conformal_n_cal=200,
        conformal_sufficient=True,
        temperature=None,
        evidence_tag="HELD_OUT_EVAL",
        screening_record_ids_sha256=te_screen_sha,
    )
    cal_art = {
        "model_id": "sarvam-prism",
        "taxonomy_id": "massive-4-demo",
        "dataset_version": "v1",
        "calibration_version": "cal-v1",
        "languages": {
            "kn-IN": {k: v for k, v in kn_policy.to_dict().items() if k != "language"},
            "te-IN": {k: v for k, v in te_policy.to_dict().items() if k != "language"},
        },
    }
    cal_sha = sha256_canonical(cal_art)
    contract = StatisticalDecisionContract(
        contract_version="sdc-v1",
        protocol_manifest_sha256=manifest_sha,
        model_id="sarvam-prism",
        prompt_sha256=prompt_sha,
        taxonomy_id="massive-4-demo",
        taxonomy_sha256=tax_sha,
        dataset_version="v1",
        algorithm_version="alg-v1",
        calibration_version="cal-v1",
        calibration_sha256=cal_sha,
        created_utc="2026-12-26T00:00:00+00:00",
        expires_utc="2026-12-30T00:00:00+00:00",
        risk_target=0.05,
        conformal_alpha=0.10,
        conformal_method="lac",
        simultaneous_fwer=0.05,
        language_policies={
            "kn-IN": kn_policy,
            "te-IN": te_policy,
        },
    )
    record = validate_probability_record(
        record_id="rec-1",
        language="kn-IN",
        taxonomy_id="massive-4-demo",
        expected_options=OPTIONS,
        probabilities={"alarm": 0.92, "weather": 0.04, "calendar": 0.02, "transport": 0.02},
        provenance=ResponseProvenance(
            source_kind="held_out_eval",
            provider="sarvam-ai",
            model_id="sarvam-prism",
            request_id="req-real",
            prompt_sha256=prompt_sha,
        ),
    )
    return manifest, cal_art, contract, record


def test_execution_authorization_cannot_be_true():
    with pytest.raises(ValueError):
        ExecutionAuthorization(can_execute_external_action=True)


def test_decide_pure_accept_still_denies_external_execution():
    manifest, _cal, contract, record = _make_passing_setup()
    res = decide(
        record,
        contract,
        now_utc="2026-12-26T12:00:00+00:00",
        expected_taxonomy_sha256=manifest.taxonomy_sha256,
        expected_prompt_sha256=manifest.prompt_sha256,
        expected_protocol_manifest_sha256=sha256_canonical(manifest.to_dict()),
    )
    assert res.outcome == DecisionOutcome.ACCEPT
    assert res.is_certified_accept is True
    assert res.execution_authorization.can_execute_external_action is False
    assert res.prediction_set == ("alarm",)


def test_a1_negative_catalogue_default_escalates():
    manifest, _cal, contract, record = _make_passing_setup()
    now = "2026-12-26T12:00:00+00:00"

    # Missing record -> ABSTAIN
    r_none = decide(None, contract, now_utc=now)
    assert r_none.outcome == DecisionOutcome.ABSTAIN and not r_none.is_certified_accept

    # Missing contract -> REVIEW
    r_noc = decide(record, None, now_utc=now)
    assert r_noc.outcome == DecisionOutcome.REVIEW and "MISSING_OR_INVALID_CONTRACT" in r_noc.reason_codes

    # Stale contract -> REVIEW
    r_stale = decide(record, contract, now_utc="2027-01-05T00:00:00+00:00")
    assert r_stale.outcome == DecisionOutcome.REVIEW and "STALE_CALIBRATION_CONTRACT" in r_stale.reason_codes

    # Missing timestamp when expires_utc set -> REVIEW
    r_nots = decide(record, contract, now_utc=None)
    assert r_nots.outcome == DecisionOutcome.REVIEW and "MISSING_EVALUATION_TIMESTAMP" in r_nots.reason_codes

    # Mismatched taxonomy hash -> REVIEW
    r_tax = decide(record, contract, now_utc=now, expected_taxonomy_sha256="deadbeef")
    assert r_tax.outcome == DecisionOutcome.REVIEW and "TAXONOMY_HASH_MISMATCH" in r_tax.reason_codes

    # Mismatched prompt hash -> REVIEW
    r_prompt = decide(record, contract, now_utc=now, expected_prompt_sha256="badprompt")
    assert r_prompt.outcome == DecisionOutcome.REVIEW and "PROMPT_HASH_MISMATCH" in r_prompt.reason_codes

    # Synthetic record cannot produce certified ACCEPT
    syn_rec = validate_probability_record(
        record_id="syn-1",
        language="kn-IN",
        taxonomy_id="massive-4-demo",
        expected_options=OPTIONS,
        probabilities={"alarm": 0.99, "weather": 0.005, "calendar": 0.003, "transport": 0.002},
        provenance=ResponseProvenance(source_kind="synthetic", provider="sim", model_id="sarvam-prism"),
    )
    r_syn = decide(syn_rec, contract, now_utc=now)
    assert r_syn.outcome == DecisionOutcome.REVIEW
    assert "NON_VERIFIED_EVIDENCE_CANNOT_CERTIFY_ACCEPT" in r_syn.reason_codes

    # Exploratory language defaults to REVIEW
    te_rec = validate_probability_record(
        record_id="te-1",
        language="te-IN",
        taxonomy_id="massive-4-demo",
        expected_options=OPTIONS,
        probabilities={"alarm": 0.95, "weather": 0.02, "calendar": 0.02, "transport": 0.01},
        provenance=record.provenance,
    )
    r_te = decide(te_rec, contract, now_utc=now)
    assert r_te.outcome == DecisionOutcome.REVIEW
    assert "EXPLORATORY_OR_UNVERIFIED_LANGUAGE" in r_te.reason_codes

    # Unsupported language defaults to REVIEW
    fr_rec = validate_probability_record(
        record_id="fr-1",
        language="fr-FR",
        taxonomy_id="massive-4-demo",
        expected_options=OPTIONS,
        probabilities={"alarm": 0.95, "weather": 0.02, "calendar": 0.02, "transport": 0.01},
        provenance=record.provenance,
    )
    r_fr = decide(fr_rec, contract, now_utc=now)
    assert r_fr.outcome == DecisionOutcome.REVIEW and "UNSUPPORTED_LANGUAGE" in r_fr.reason_codes

    # Translated input blocked under native policy
    tr_rec = validate_probability_record(
        record_id="tr-1",
        language="kn-IN",
        taxonomy_id="massive-4-demo",
        expected_options=OPTIONS,
        probabilities={"alarm": 0.95, "weather": 0.02, "calendar": 0.02, "transport": 0.01},
        provenance=record.provenance,
        is_translated_input=True,
    )
    r_tr = decide(tr_rec, contract, now_utc=now)
    assert r_tr.outcome == DecisionOutcome.REVIEW
    assert "TRANSLATED_INPUT_NOT_CERTIFIED_UNDER_NATIVE_POLICY" in r_tr.reason_codes

    # Empty conformal set triggers ABSTAIN even when p_top high relative to uniform
    flat_rec = validate_probability_record(
        record_id="flat-1",
        language="kn-IN",
        taxonomy_id="massive-4-demo",
        expected_options=OPTIONS,
        probabilities={"alarm": 0.40, "weather": 0.25, "calendar": 0.20, "transport": 0.15},
        provenance=record.provenance,
    )
    r_empty = decide(flat_rec, contract, now_utc=now)
    assert r_empty.outcome == DecisionOutcome.ABSTAIN
    assert "EMPTY_CONFORMAL_PREDICTION_SET" in r_empty.reason_codes


def test_minimal_a2_canonical_json_and_all_tamper_detections():
    assert canonical_json_bytes({"b": 1, "a": -0.0}) == canonical_json_bytes({"a": 0.0, "b": 1})
    assert "do NOT provide cryptographic authentication" in UNSIGNED_HASH_DISCLAIMER

    manifest, cal_art, contract, record = _make_passing_setup()
    now = "2026-12-26T12:00:00+00:00"
    verdict = decide(
        record,
        contract,
        now_utc=now,
        expected_taxonomy_sha256=manifest.taxonomy_sha256,
        expected_prompt_sha256=manifest.prompt_sha256,
        expected_protocol_manifest_sha256=sha256_canonical(manifest.to_dict()),
    )
    bundle = build_artifact_bundle(
        manifest=manifest,
        taxonomy=TAXONOMY,
        prompt=PROMPT,
        calibration_artifact=cal_art,
        contract=contract,
        stored_verdicts=[StoredVerdictRecord(record.to_dict(), verdict.to_dict(), now)],
    )
    clean_rep = verify_artifact_bundle(bundle, now_utc=now)
    assert clean_rep.passed is True
    assert clean_rep.verdicts_matched == 1

    # Modified calibration artifact
    b_cal = ArtifactBundle(
        manifest=copy.deepcopy(bundle.manifest),
        taxonomy=copy.deepcopy(bundle.taxonomy),
        prompt=copy.deepcopy(bundle.prompt),
        calibration_artifact={**bundle.calibration_artifact, "extra": "tampered"},
        contract=copy.deepcopy(bundle.contract),
        artifact_hashes=copy.deepcopy(bundle.artifact_hashes),
        stored_verdicts=bundle.stored_verdicts,
    )
    assert "ARTIFACT_HASH_MISMATCH" in verify_artifact_bundle(b_cal, now_utc=now).summary_codes

    # Changed taxonomy
    bad_tax = copy.deepcopy(bundle.taxonomy)
    bad_tax["criteria"]["alarm"] = "changed"
    b_tax = ArtifactBundle(
        manifest=bundle.manifest,
        taxonomy=bad_tax,
        prompt=bundle.prompt,
        calibration_artifact=bundle.calibration_artifact,
        contract=bundle.contract,
        artifact_hashes=bundle.artifact_hashes,
        stored_verdicts=bundle.stored_verdicts,
    )
    assert "TAXONOMY_HASH_MISMATCH" in verify_artifact_bundle(b_tax, now_utc=now).summary_codes

    # Changed policy threshold
    bad_contract = copy.deepcopy(bundle.contract)
    bad_contract["language_policies"]["kn-IN"]["threshold"] = 0.30
    b_thr = ArtifactBundle(
        manifest=bundle.manifest,
        taxonomy=bundle.taxonomy,
        prompt=bundle.prompt,
        calibration_artifact=bundle.calibration_artifact,
        contract=bad_contract,
        artifact_hashes=bundle.artifact_hashes,
        stored_verdicts=bundle.stored_verdicts,
    )
    assert "POLICY_THRESHOLD_MISMATCH" in verify_artifact_bundle(b_thr, now_utc=now).summary_codes

    # Flipped stored verdict
    bad_sv = copy.deepcopy(bundle.stored_verdicts[0].stored_verdict)
    bad_sv["outcome"] = "REVIEW"
    bad_sv["is_certified_accept"] = False
    b_sv = ArtifactBundle(
        manifest=bundle.manifest,
        taxonomy=bundle.taxonomy,
        prompt=bundle.prompt,
        calibration_artifact=bundle.calibration_artifact,
        contract=bundle.contract,
        artifact_hashes=bundle.artifact_hashes,
        stored_verdicts=(StoredVerdictRecord(record.to_dict(), bad_sv, now),),
    )
    assert "STORED_VERDICT_MISMATCH" in verify_artifact_bundle(b_sv, now_utc=now).summary_codes

    # Missing provenance
    no_prov = record.to_dict()
    no_prov["provenance"] = {}
    b_mp = ArtifactBundle(
        manifest=bundle.manifest,
        taxonomy=bundle.taxonomy,
        prompt=bundle.prompt,
        calibration_artifact=bundle.calibration_artifact,
        contract=bundle.contract,
        artifact_hashes=bundle.artifact_hashes,
        stored_verdicts=(StoredVerdictRecord(no_prov, verdict.to_dict(), now),),
    )
    assert "MISSING_PROVENANCE" in verify_artifact_bundle(b_mp, now_utc=now).summary_codes
