"""Tests for frozen P0 statistical criteria and Minimal A2 canonical receipts."""

from __future__ import annotations

import math

import pytest

from conformaindic.data.taxonomy import TAXONOMY_ID_INTENTS_60, get_taxonomy_sha256
from conformaindic.governance import (
    UNSIGNED_HASH_DISCLAIMER,
    build_canonical_receipt,
    build_frozen_p0_protocol_manifest,
    sha256_canonical,
    verify_canonical_receipt,
)
from conformaindic.science import (
    FROZEN_CONFORMAL_ALPHA,
    FROZEN_CONFORMAL_COMPARATOR_METHOD,
    FROZEN_CONFORMAL_PRIMARY_METHOD,
    FROZEN_HELD_OUT_WILSON_UPPER,
    FROZEN_PILOT_MAX_CALLS,
    FROZEN_PILOT_MAX_CREDITS,
    FROZEN_PRIMARY_LANGUAGES,
    FROZEN_RISK_TARGET,
    EvidenceTag,
    ResponseProvenance,
    check_monotonicity_b_vs_a,
    evaluate_held_out_test_criterion,
    evaluate_p0_claim_bar,
    post_hoc_method_bonferroni_delta,
    screen_threshold_on_risk_partition,
    validate_probability_record,
)

OPTS = ("a", "b", "c", "d")


def _mk_rec(rid: str, lang: str, p_top: float, correct: bool, *, partition: str = "test"):
    winner = "a"
    gold = "a" if correct else "b"
    rem = (1.0 - p_top) / 3.0
    probs = {"a": p_top, "b": rem, "c": rem, "d": rem}
    return validate_probability_record(
        record_id=rid,
        language=lang,
        taxonomy_id="tax-4",
        expected_options=OPTS,
        probabilities=probs,
        gold_label=gold,
        partition=partition,
        provenance=ResponseProvenance(
            source_kind="held_out_eval",
            provider="sarvam-ai",
            model_id="sarvam-prism",
            request_id=f"req-{rid}",
        ),
    )


def test_frozen_p0_manifest_and_canonical_receipt_verification():
    tax_sha = get_taxonomy_sha256(TAXONOMY_ID_INTENTS_60)
    prompt_sha = sha256_canonical({"question_id": "intent", "taxonomy_id": TAXONOMY_ID_INTENTS_60})
    manifest = build_frozen_p0_protocol_manifest(prompt_sha256=prompt_sha, taxonomy_sha256=tax_sha)
    assert manifest.taxonomy_id == TAXONOMY_ID_INTENTS_60
    assert manifest.primary_languages == FROZEN_PRIMARY_LANGUAGES
    assert manifest.exploratory_languages == ()
    assert manifest.risk_target == FROZEN_RISK_TARGET == 0.05
    assert manifest.held_out_wilson_upper_criterion == FROZEN_HELD_OUT_WILSON_UPPER == 0.075
    assert manifest.conformal_alpha == FROZEN_CONFORMAL_ALPHA == 0.10
    assert manifest.conformal_primary_method == FROZEN_CONFORMAL_PRIMARY_METHOD == "aps"
    assert manifest.conformal_comparator_method == FROZEN_CONFORMAL_COMPARATOR_METHOD == "lac"
    assert manifest.pilot_max_calls == FROZEN_PILOT_MAX_CALLS == 48
    assert manifest.pilot_max_credits == FROZEN_PILOT_MAX_CREDITS == 5.0
    assert manifest.unsigned_hash_disclaimer == UNSIGNED_HASH_DISCLAIMER

    payload = {"calibration_version": "v0", "status": "NOT_CERTIFIED"}
    rcpt = build_canonical_receipt(
        receipt_id="rcpt-1",
        artifact_kind="calibration_artifact",
        protocol_manifest=manifest,
        payload=payload,
        created_utc="2026-12-26T00:00:00+00:00",
        source_kind="offline_fixture",
    )
    ok, codes = verify_canonical_receipt(
        rcpt,
        payload=payload,
        expected_protocol_manifest_sha256=sha256_canonical(manifest.to_dict()),
    )
    assert ok is True and codes == ()

    bad_ok, bad_codes = verify_canonical_receipt(
        rcpt,
        payload={"calibration_version": "v0", "status": "TAMPERED"},
        expected_protocol_manifest_sha256="deadbeef",
    )
    assert bad_ok is False
    assert "RECEIPT_PAYLOAD_HASH_MISMATCH" in bad_codes
    assert "RECEIPT_MANIFEST_HASH_MISMATCH" in bad_codes


def test_held_out_wilson_criterion_and_claim_bar():
    # 100 accepted, 1 error -> Wilson 95% two-sided upper ~0.0545 <= 0.075 (pass)
    recs_good = [_mk_rec(f"g-{i}", "kn-IN", 0.85, correct=(i != 0)) for i in range(100)]
    res_good = evaluate_held_out_test_criterion(recs_good, [True] * 100)
    assert res_good.passed is True
    assert res_good.wilson_two_sided_upper <= 0.075

    # Zero accepted MUST fail
    res_zero = evaluate_held_out_test_criterion(recs_good, [False] * 100)
    assert res_zero.passed is False and res_zero.reason == "ZERO_ACCEPTED_OBSERVATIONS"

    # Build strong recovery across 3 Indic langs (0.90 accepts 30%, Method A accepts 80%)
    # plus disjoint independent cal-B screening passing CP U <= 0.05 (k=1, m=100, delta=0.05 -> U=0.0466)
    eval_by_lang = {}
    acc_a = {}
    acc_90 = {}
    screening_by_lang = {}
    for lang in ("kn-IN", "ta-IN", "hi-IN"):
        recs = [
            _mk_rec(f"test-{lang}-{i}", lang, 0.92 if i < 30 else (0.80 if i < 80 else 0.50), correct=(i != 0), partition="test")
            for i in range(100)
        ]
        cal_b = [
            _mk_rec(f"calb-{lang}-{i}", lang, 0.85, correct=(i != 0), partition="cal_b")
            for i in range(100)
        ]
        eval_by_lang[lang] = recs
        acc_a[lang] = [r.top_probability >= 0.75 for r in recs]
        acc_90[lang] = [r.top_probability >= 0.90 for r in recs]
        screening_by_lang[lang] = screen_threshold_on_risk_partition(
            cal_b,
            threshold=0.75,
            language=lang,
            risk_target=0.05,
            delta=0.05,
            policy_record_ids=[f"cala-{lang}-{i}" for i in range(100)],
        )

    # Non-held-out data MUST NEVER report claim_supported=True
    syn_rep = evaluate_p0_claim_bar(
        eval_by_lang,
        acc_a,
        acc_90,
        evidence_tag=EvidenceTag.SYNTHETIC,
        screening_by_lang=screening_by_lang,
        n_resamples=300,
    )
    assert syn_rep.claim_supported is False
    assert syn_rep.status == "NON_HELD_OUT_SIMULATION_ONLY"
    assert syn_rep.qualifying_count == 0
    assert len(syn_rep.recovery_only_languages) == 3

    # Held-out data WITHOUT cal-B CP screening MUST NOT support claim (recovery-only)
    rec_only_rep = evaluate_p0_claim_bar(
        eval_by_lang, acc_a, acc_90, evidence_tag=EvidenceTag.HELD_OUT_EVAL
    )
    assert rec_only_rep.claim_supported is False
    assert rec_only_rep.status == "RECOVERY_ONLY_SCREENING_NOT_PASSED"
    assert rec_only_rep.qualifying_count == 0
    assert len(rec_only_rep.recovery_only_languages) == 3

    # A screening summary alone cannot establish independent calibration.
    real_rep = evaluate_p0_claim_bar(
        eval_by_lang,
        acc_a,
        acc_90,
        evidence_tag=EvidenceTag.HELD_OUT_EVAL,
        screening_by_lang=screening_by_lang,
    )
    assert real_rep.claim_supported is False
    assert real_rep.evidence_blocker == "MISSING_FROZEN_PLAN"
    assert real_rep.qualifying_count == 0
    assert all(check.diagnostic_pass for check in real_rep.per_indic_language.values())


def test_monotonicity_audit_and_bonferroni_helper():
    raw = [_mk_rec(f"r-{i}", "kn-IN", 0.50 + 0.04 * i, correct=True) for i in range(10)]
    scaled = [_mk_rec(f"r-{i}", "kn-IN", 0.55 + 0.035 * i, correct=True) for i in range(10)]
    mono = check_monotonicity_b_vs_a(
        raw, scaled, method_a_accepted=[True] * 10, method_b_accepted=[True] * 10
    )
    assert math.isclose(mono.spearman_rho, 1.0, abs_tol=1e-9)
    assert mono.discordant_pair_fraction == 0.0
    assert mono.audit_required is False

    assert math.isclose(post_hoc_method_bonferroni_delta(0.05, num_methods=3, joint=False), 0.05 / 3.0)
    assert math.isclose(post_hoc_method_bonferroni_delta(0.05, num_methods=3, num_languages=4, joint=True), 0.05 / 12.0)
