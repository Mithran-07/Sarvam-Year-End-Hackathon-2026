"""Independent Research 5 mathematical acceptance suite (all 43 rows in file 06).

Note on count reconciliation: `01-executive-audit.md` mentions "37" tests, while
`06-mathematical-acceptance-tests.md` actually enumerates **43** rows across 5 tables:
  PV-1..PV-8 (8) + TS-1..TS-6 (6) + CF-1..CF-9 (9) + CP-1..CP-10 (10) + LK-1..LK-10 (10) = 43.

All expected numerical values from Research 5 file 06 are preserved verbatim.
"""

from __future__ import annotations

import copy
import inspect
import math

import numpy as np
import pytest

from conformaindic.data.massive import normalize_utterance
from conformaindic.data.taxonomy import MASSIVE_60_INTENTS, TAXONOMY_ID_INTENTS_60, get_taxonomy_sha256
from conformaindic.governance import (
    ArtifactBundle,
    DecisionOutcome,
    LanguagePolicyContract,
    StatisticalDecisionContract,
    build_artifact_bundle,
    build_frozen_p0_protocol_manifest,
    decide,
    sha256_canonical,
    validate_bulk_manifest_ready,
    verify_artifact_bundle,
)
from conformaindic.science import (
    LanguageConformalModel,
    MondrianConformalCalibrator,
    PartitionLeakageError,
    ProbabilityValidationError,
    ResponseProvenance,
    apply_language_conformal_model,
    apply_temperature_scaling,
    assert_partition_disjointness,
    check_monotonicity_b_vs_a,
    clopper_pearson_upper_bound,
    compute_brier_score,
    compute_nll,
    compute_risk_coverage_curve,
    construct_prediction_set_from_quantile,
    evaluate_frozen_test_once,
    evaluate_held_out_test_criterion,
    expected_rescaled_confidence,
    finite_sample_conformal_quantile,
    format_selective_risk_claim,
    loads_strict_unique_json,
    nonconformity_scores,
    paired_id_bootstrap_ci,
    scale_probabilities_temperature,
    screen_threshold_on_risk_partition,
    validate_pilot_response_json,
    validate_pilot_response_to_record,
    validate_probability_record,
    wilson_score_interval,
)

OPTS3 = ("c1", "c2", "c3")


def _prov(source_kind: str = "held_out_eval", model_id: str = "sarvam-prism", prompt_sha: str | None = None) -> ResponseProvenance:
    return ResponseProvenance(
        source_kind=source_kind,  # type: ignore[arg-type]
        provider="sarvam-ai",
        model_id=model_id,
        request_id="req-r5",
        prompt_sha256=prompt_sha,
    )


def _mk_rec(rid: str, lang: str, probs: dict[str, float], gold: str | None = "c1", *, tax: str = "tax-3", source_kind: str = "held_out_eval", prompt_sha: str | None = None):
    return validate_probability_record(
        record_id=rid,
        language=lang,
        taxonomy_id=tax,
        expected_options=tuple(probs.keys()),
        probabilities=probs,
        provenance=_prov(source_kind=source_kind, prompt_sha=prompt_sha),
        gold_label=gold,
    )


def _mk_60_raw(winner: str = "alarm_set", p_top: float = 0.92, *, override_probs: dict | None = None) -> dict:
    if override_probs is None:
        rest = [o for o in MASSIVE_60_INTENTS if o != winner]
        each = (1.0 - p_top) / len(rest)
        probs = {o: (p_top if o == winner else each) for o in MASSIVE_60_INTENTS}
        tot = math.fsum(probs.values())
        probs = {k: v / tot for k, v in probs.items()}
    else:
        probs = override_probs
    conf = expected_rescaled_confidence(max(float(v) for v in probs.values() if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)), 60)
    return {
        "model": "sarvam-prism",
        "answers": {
            "intent": {
                "type": "choice",
                "choice": winner,
                "confidence": conf,
                "probabilities": probs,
            }
        },
        "usage": {"input_tokens": 900, "output_tokens": 0},
    }


def _mk_contract(
    lang: str = "kn-IN",
    *,
    threshold: float = 0.85,
    q: float = 0.80,
    method: str = "aps",
    m: int = 100,
    k: int = 0,
    taxonomy_id: str = "tax-3",
    options: tuple[str, ...] = OPTS3,
):
    tax = {"taxonomy_id": taxonomy_id, "criteria": {o: f"desc {o}" for o in options}}
    prompt = {"question_id": "q", "instructions": "pick"}
    tax_sha = sha256_canonical(tax)
    prompt_sha = sha256_canonical(prompt)
    manifest = build_frozen_p0_protocol_manifest(prompt_sha256=prompt_sha, taxonomy_sha256=tax_sha)
    manifest = type(manifest)(
        **{**manifest.to_dict(), "taxonomy_id": taxonomy_id, "conformal_primary_method": method}
    )
    m_sha = sha256_canonical(manifest.to_dict())
    ub = clopper_pearson_upper_bound(k, m, 0.0125)
    screen_ids_sha = sha256_canonical([f"cal-b-{lang}-{i:04d}" for i in range(m)]) if m > 0 else None
    policy = LanguagePolicyContract(
        language=lang,
        tier="primary_benchmark",
        threshold=threshold,
        screening_status="SCREENING_PASSED" if (m > 0 and ub <= 0.05) else "NOT_CERTIFIED",
        screening_upper_bound=ub,
        screening_delta=0.0125,
        screening_accepted_count=m,
        screening_error_count=k,
        conformal_quantile=q,
        conformal_n_cal=250,
        conformal_sufficient=True,
        temperature=None,
        evidence_tag="HELD_OUT_EVAL",
        screening_record_ids_sha256=screen_ids_sha,
    )
    cal_art = {
        "model_id": "sarvam-prism",
        "taxonomy_id": taxonomy_id,
        "dataset_version": manifest.dataset_version,
        "calibration_version": manifest.calibration_version,
        "languages": {lang: {f: v for f, v in policy.to_dict().items() if f != "language"}},
    }
    contract = StatisticalDecisionContract(
        contract_version="sdc-r5-v1",
        protocol_manifest_sha256=m_sha,
        model_id="sarvam-prism",
        prompt_sha256=prompt_sha,
        taxonomy_id=taxonomy_id,
        taxonomy_sha256=tax_sha,
        dataset_version=manifest.dataset_version,
        algorithm_version=manifest.algorithm_version,
        calibration_version=manifest.calibration_version,
        calibration_sha256=sha256_canonical(cal_art),
        created_utc="2026-12-26T00:00:00+00:00",
        expires_utc="2026-12-30T00:00:00+00:00",
        risk_target=0.05,
        conformal_alpha=0.10,
        conformal_method=method,  # type: ignore[arg-type]
        simultaneous_fwer=0.05,
        language_policies={lang: policy},
    )
    return manifest, tax, prompt, cal_art, contract


# ==================== PV-1 through PV-8 (8 tests) ====================

def test_pv_1_60_probs_sum_1_accepted():
    rec = validate_pilot_response_to_record(_mk_60_raw(), record_id="pv1", language="kn-IN")
    assert rec.num_options == 60
    assert math.isclose(math.fsum(rec.probabilities.values()), 1.0, abs_tol=1e-12)


def test_pv_2_sum_0998_rejected():
    probs = {o: 0.998 / 60.0 for o in MASSIVE_60_INTENTS}
    with pytest.raises(ProbabilityValidationError, match="sum"):
        validate_probability_record(
            record_id="pv2",
            language="kn-IN",
            taxonomy_id=TAXONOMY_ID_INTENTS_60,
            expected_options=MASSIVE_60_INTENTS,
            probabilities=probs,
            provenance=_prov(),
        )


@pytest.mark.parametrize("bad_val", [float("nan"), float("inf"), -0.01, 1.01])
def test_pv_3_invalid_entry_quarantined_never_accept(bad_val):
    probs = {o: 1.0 / 60.0 for o in MASSIVE_60_INTENTS}
    probs["alarm_set"] = bad_val
    with pytest.raises(ProbabilityValidationError):
        validate_probability_record(
            record_id="pv3",
            language="kn-IN",
            taxonomy_id=TAXONOMY_ID_INTENTS_60,
            expected_options=MASSIVE_60_INTENTS,
            probabilities=probs,
            provenance=_prov(),
        )


def test_pv_4_wrong_option_count_and_duplicate_labels_rejected():
    probs59 = {o: 1.0 / 59.0 for o in MASSIVE_60_INTENTS[:59]}
    with pytest.raises(ProbabilityValidationError):
        validate_probability_record(
            record_id="pv4-59", language="kn-IN", taxonomy_id=TAXONOMY_ID_INTENTS_60,
            expected_options=MASSIVE_60_INTENTS, probabilities=probs59, provenance=_prov(),
        )
    probs61 = {**{o: 1.0 / 61.0 for o in MASSIVE_60_INTENTS}, "extra_intent": 1.0 / 61.0}
    with pytest.raises(ProbabilityValidationError):
        validate_probability_record(
            record_id="pv4-61", language="kn-IN", taxonomy_id=TAXONOMY_ID_INTENTS_60,
            expected_options=MASSIVE_60_INTENTS, probabilities=probs61, provenance=_prov(),
        )
    dup_opts = list(MASSIVE_60_INTENTS[:59]) + [MASSIVE_60_INTENTS[0]]
    with pytest.raises(ProbabilityValidationError, match="duplicate"):
        validate_probability_record(
            record_id="pv4-dup", language="kn-IN", taxonomy_id=TAXONOMY_ID_INTENTS_60,
            expected_options=dup_opts, probabilities={o: 1.0 / 59.0 for o in MASSIVE_60_INTENTS[:59]}, provenance=_prov(),
        )
    # Missing gold label rejected by NLL computation
    rec_no_gold = _mk_rec("pv4-nogold", "kn-IN", {"c1": 0.8, "c2": 0.1, "c3": 0.1}, gold=None)
    with pytest.raises(ValueError, match="gold_label"):
        compute_nll([rec_no_gold])


def test_pv_5_one_hot_distribution_valid_and_clips_at_1e_12():
    rec = _mk_rec("pv5", "kn-IN", {"c1": 1.0, "c2": 0.0, "c3": 0.0}, gold="c1")
    assert rec.top_probability == 1.0
    _scaled, clipped = scale_probabilities_temperature(rec.probabilities, temperature=2.0)
    assert clipped == 2


def test_pv_6_zero_prob_on_true_label_nll_clip_27_631():
    rec = _mk_rec("pv6", "kn-IN", {"c1": 1.0, "c2": 0.0, "c3": 0.0}, gold="c2")
    nll, clipped = compute_nll([rec])
    brier = compute_brier_score([rec])
    assert clipped == 1
    assert math.isclose(nll, -math.log(1e-12), abs_tol=1e-6)
    assert math.isclose(nll, 27.631021, abs_tol=1e-4)
    assert math.isfinite(brier) and math.isclose(brier, 2.0, abs_tol=1e-6)


def test_pv_7_threshold_uses_p_top_only_ignores_rescaled_confidence():
    # K=18, p_top=0.9000 -> rescaled confidence=(0.90 - 1/18)/(17/18)=0.8941176... < 0.90
    opts18 = tuple(f"o{i:02d}" for i in range(18))
    manifest, _tax, _prompt, _cal, contract = _mk_contract(
        "kn-IN",
        threshold=0.90,
        q=0.95,
        method="aps",
        m=100,
        k=0,
        taxonomy_id="tax-18",
        options=opts18,
    )
    now = "2026-12-26T12:00:00+00:00"
    manifest_sha = sha256_canonical(manifest.to_dict())

    probs_accept = {o: (0.90 if i == 0 else 0.10 / 17.0) for i, o in enumerate(opts18)}
    conf_accept = expected_rescaled_confidence(0.90, 18)
    assert math.isclose(conf_accept, 0.894117647, abs_tol=1e-6)
    assert conf_accept < 0.90
    rec_accept = validate_probability_record(
        record_id="pv7-accept",
        language="kn-IN",
        taxonomy_id="tax-18",
        expected_options=opts18,
        probabilities=probs_accept,
        rescaled_confidence=conf_accept,
        provenance=_prov(prompt_sha=contract.prompt_sha256),
    )
    assert rec_accept.top_probability >= 0.90 and (rec_accept.rescaled_confidence or 0.0) < 0.90

    # Exercise decide() directly: must ACCEPT using raw p_top >= 0.90 despite rescaled_confidence < 0.90.
    dec_accept = decide(
        rec_accept,
        contract,
        now_utc=now,
        expected_taxonomy_sha256=manifest.taxonomy_sha256,
        expected_prompt_sha256=manifest.prompt_sha256,
        expected_protocol_manifest_sha256=manifest_sha,
    )
    assert dec_accept.outcome == DecisionOutcome.ACCEPT
    assert dec_accept.is_certified_accept is True
    assert dec_accept.top_probability is not None and dec_accept.top_probability >= 0.90
    assert dec_accept.rescaled_confidence is not None and dec_accept.rescaled_confidence < 0.90
    assert dec_accept.execution_authorization.can_execute_external_action is False

    # Converse: p_top just below threshold (0.8999 < 0.90) must escalate to REVIEW.
    probs_below = {o: (0.8999 if i == 0 else (1.0 - 0.8999) / 17.0) for i, o in enumerate(opts18)}
    conf_below = expected_rescaled_confidence(0.8999, 18)
    rec_below = validate_probability_record(
        record_id="pv7-below",
        language="kn-IN",
        taxonomy_id="tax-18",
        expected_options=opts18,
        probabilities=probs_below,
        rescaled_confidence=conf_below,
        provenance=_prov(prompt_sha=contract.prompt_sha256),
    )
    dec_below = decide(
        rec_below,
        contract,
        now_utc=now,
        expected_taxonomy_sha256=manifest.taxonomy_sha256,
        expected_prompt_sha256=manifest.prompt_sha256,
        expected_protocol_manifest_sha256=manifest_sha,
    )
    assert dec_below.outcome == DecisionOutcome.REVIEW
    assert dec_below.is_certified_accept is False
    assert "BELOW_SCREENED_PROBABILITY_THRESHOLD" in dec_below.reason_codes


def test_pv_8_duplicate_json_keys_and_wrong_types_rejected():
    dup_json = '{"model":"sarvam-prism","model":"sarvam-prism","answers":{},"usage":{"input_tokens":10,"output_tokens":0}}'
    with pytest.raises(ProbabilityValidationError, match="Duplicate JSON key"):
        loads_strict_unique_json(dup_json)
    nested_dup = '{"model":"sarvam-prism","answers":{"intent":{"type":"choice","choice":"alarm_set","choice":"alarm_set","confidence":0.9,"probabilities":{}}},"usage":{"input_tokens":10,"output_tokens":0}}'
    with pytest.raises(ProbabilityValidationError, match="Duplicate JSON key"):
        validate_pilot_response_json(nested_dup, record_id="pv8", language="kn-IN")


# ==================== TS-1 through TS-6 (6 tests) ====================

def test_ts_1_t_equals_1_identity():
    p = {"c1": 0.5, "c2": 0.3, "c3": 0.2}
    q, _ = scale_probabilities_temperature(p, temperature=1.0)
    for k in OPTS3:
        assert math.isclose(q[k], p[k], abs_tol=1e-6)


def test_ts_2_t_equals_0_5():
    q, _ = scale_probabilities_temperature({"c1": 0.5, "c2": 0.3, "c3": 0.2}, temperature=0.5)
    assert [round(q[k], 4) for k in OPTS3] == [0.6579, 0.2368, 0.1053]


def test_ts_3_t_equals_2_0():
    q, _ = scale_probabilities_temperature({"c1": 0.5, "c2": 0.3, "c3": 0.2}, temperature=2.0)
    assert [round(q[k], 4) for k in OPTS3] == [0.4154, 0.3218, 0.2628]


def test_ts_4_t_equals_5_0_and_ranking_invariance_property():
    q, _ = scale_probabilities_temperature({"c1": 0.5, "c2": 0.3, "c3": 0.2}, temperature=5.0)
    assert [round(q[k], 4) for k in OPTS3] == [0.3656, 0.3301, 0.3044]

    rng = np.random.default_rng(20261226)
    for _ in range(40):
        vec = rng.dirichlet(np.ones(6))
        p_map = {f"k{i}": float(vec[i]) for i in range(6)}
        orig_order = [k for k, _v in sorted(p_map.items(), key=lambda kv: (-kv[1], kv[0]))]
        for t in (0.1, 0.5, 1.0, 2.0, 5.0, 10.0):
            scaled, _ = scale_probabilities_temperature(p_map, temperature=t)
            new_order = [k for k, _v in sorted(scaled.items(), key=lambda kv: (-kv[1], kv[0]))]
            assert new_order == orig_order


@pytest.mark.parametrize("bad_t", [0.0, -1.0, float("nan"), float("inf")])
def test_ts_5_invalid_temperature_rejected(bad_t):
    with pytest.raises(ValueError):
        scale_probabilities_temperature({"c1": 0.5, "c2": 0.3, "c3": 0.2}, temperature=bad_t)


def test_ts_6_b_vs_a_risk_coverage_identical_within_margin():
    raw = [
        _mk_rec(f"ts6-{i}", "kn-IN", {"c1": 0.45 + 0.02 * i, "c2": 0.35 - 0.01 * i, "c3": 0.20 - 0.01 * i}, gold=("c1" if i >= 5 else "c2"))
        for i in range(20)
    ]
    scaled = [apply_temperature_scaling(r, 1.8)[0] for r in raw]
    mono = check_monotonicity_b_vs_a(raw, scaled, method_a_accepted=[True] * 20, method_b_accepted=[True] * 20)
    assert abs(mono.delta_aurc) <= 0.005
    assert math.isclose(compute_risk_coverage_curve(raw).aurc, compute_risk_coverage_curve(scaled).aurc, abs_tol=1e-12)


# ==================== CF-1 through CF-9 (9 tests) ====================

def test_cf_1_n500_alpha_010_rank_451():
    scores = [i / 500.0 for i in range(1, 501)]
    q, ok, rank = finite_sample_conformal_quantile(scores, alpha=0.10)
    assert ok is True and rank == 451
    assert math.isclose(q or 0.0, 451 / 500.0, abs_tol=1e-12)
    assert math.isclose(rank / 500.0, 0.9020, abs_tol=1e-4)


def test_cf_2_n250_and_n1000_ranks():
    _, ok250, r250 = finite_sample_conformal_quantile([0.1] * 250, alpha=0.10)
    _, ok1000, r1000 = finite_sample_conformal_quantile([0.1] * 1000, alpha=0.10)
    assert ok250 and r250 == 226 and math.isclose(r250 / 250.0, 0.9040, abs_tol=1e-4)
    assert ok1000 and r1000 == 901 and math.isclose(r1000 / 1000.0, 0.9010, abs_tol=1e-4)


def test_cf_3_aps_and_lac_scores_for_second_ranked():
    p = {"c1": 0.5, "c2": 0.3, "c3": 0.2}
    aps = nonconformity_scores(p, method="aps")
    lac = nonconformity_scores(p, method="lac")
    assert math.isclose(aps["c2"], 0.8, abs_tol=1e-6)
    assert math.isclose(lac["c2"], 0.7, abs_tol=1e-6)


def test_cf_4_quantile_075_sets():
    p = {"c1": 0.5, "c2": 0.3, "c3": 0.2}
    assert construct_prediction_set_from_quantile(p, 0.75, method="aps") == ("c1", "c2")
    assert construct_prediction_set_from_quantile(p, 0.75, method="lac") == ("c1", "c2")


def test_cf_5_quantile_085_sets_all_three():
    p = {"c1": 0.5, "c2": 0.3, "c3": 0.2}
    assert construct_prediction_set_from_quantile(p, 0.85, method="aps") == ("c1", "c2", "c3")
    assert construct_prediction_set_from_quantile(p, 0.85, method="lac") == ("c1", "c2", "c3")


def test_cf_6_empty_lac_set_allowed_and_escalates():
    p = {"c1": 0.4, "c2": 0.35, "c3": 0.25}
    assert construct_prediction_set_from_quantile(p, 0.30, method="lac") == ()
    _m, _t, _p, _c, contract = _mk_contract("kn-IN", threshold=0.30, q=0.30, method="lac")
    rec = _mk_rec("cf6", "kn-IN", p, prompt_sha=contract.prompt_sha256)
    dec = decide(rec, contract, now_utc="2026-12-26T12:00:00+00:00")
    assert dec.outcome == DecisionOutcome.ABSTAIN
    assert "EMPTY_CONFORMAL_PREDICTION_SET" in dec.reason_codes


def test_cf_7_singleton_aps_set_with_low_p_top_still_escalates():
    _m, _t, _p, _c, contract = _mk_contract("kn-IN", threshold=0.85, q=0.40, method="aps")
    rec = _mk_rec("cf7", "kn-IN", {"c1": 0.60, "c2": 0.25, "c3": 0.15}, prompt_sha=contract.prompt_sha256)
    dec = decide(rec, contract, now_utc="2026-12-26T12:00:00+00:00")
    assert dec.prediction_set == ("c1",)
    assert dec.outcome == DecisionOutcome.REVIEW
    assert "BELOW_SCREENED_PROBABILITY_THRESHOLD" in dec.reason_codes


def test_cf_8_cross_language_quantile_refused():
    model = LanguageConformalModel(
        language="kn-IN", alpha=0.10, method="aps", quantile=0.8,
        n_cal=250, quantile_rank_k=226, min_required_samples=9,
        sufficient_samples=True, status="CALIBRATED", cal_record_ids_sha256="abc",
    )
    ta_rec = _mk_rec("cf8", "ta-IN", {"c1": 0.5, "c2": 0.3, "c3": 0.2})
    with pytest.raises(ValueError, match="Language mismatch"):
        apply_language_conformal_model(model, ta_rec)


def test_cf_9_cts_requires_disjoint_cal_a_and_cal_b():
    recs = [_mk_rec(f"cf9-{i}", "kn-IN", {"c1": 0.7, "c2": 0.2, "c3": 0.1}) for i in range(15)]
    with pytest.raises(ValueError, match="Partition leakage"):
        MondrianConformalCalibrator.fit(
            recs,
            alpha=0.10,
            method="aps",
            temperature_by_language={"kn-IN": 1.2},
            temperature_fit_ids_by_language={"kn-IN": ["cf9-0"]},
        )


# ==================== CP-1 through CP-10 (10 tests) ====================

def test_cp_1_k1_m100_delta_005_certifies():
    u = clopper_pearson_upper_bound(1, 100, 0.05)
    assert math.isclose(u, 0.0466, abs_tol=1e-4)
    assert u <= 0.05


def test_cp_2_k2_m100_fails():
    assert clopper_pearson_upper_bound(2, 100, 0.05) > 0.05


def test_cp_3_k0_m50_impossible():
    u = clopper_pearson_upper_bound(0, 50, 0.05)
    assert math.isclose(u, 0.0582, abs_tol=1e-4)
    assert u > 0.05


def test_cp_4_k6_m250_certifies_k7_fails():
    u6 = clopper_pearson_upper_bound(6, 250, 0.05)
    u7 = clopper_pearson_upper_bound(7, 250, 0.05)
    assert math.isclose(u6, 0.0468, abs_tol=1e-4) and u6 <= 0.05
    assert u7 > 0.05


def test_cp_5_m500_delta_005_and_bonferroni():
    u16 = clopper_pearson_upper_bound(16, 500, 0.05)
    assert math.isclose(u16, 0.0482, abs_tol=1e-4) and u16 <= 0.05
    assert clopper_pearson_upper_bound(14, 500, 0.0125) <= 0.05
    assert clopper_pearson_upper_bound(15, 500, 0.0125) > 0.05


def test_cp_6_zero_accepted_no_bound_never_zero_risk():
    recs = [_mk_rec(f"cp6-{i}", "kn-IN", {"c1": 0.4, "c2": 0.3, "c3": 0.3}) for i in range(10)]
    res = screen_threshold_on_risk_partition(recs, threshold=0.95, delta=0.05)
    assert res.screening_status == "NOT_CERTIFIED"
    assert res.empirical_risk is None
    assert res.upper_bound == 1.0


def test_cp_7_cal_b_used_for_selection_rejected():
    recs = [_mk_rec(f"cp7-{i}", "kn-IN", {"c1": 0.9, "c2": 0.05, "c3": 0.05}) for i in range(10)]
    with pytest.raises(PartitionLeakageError):
        screen_threshold_on_risk_partition(recs, threshold=0.80, policy_record_ids=["cp7-0"])


def test_cp_8_wilson_25_500_vs_26_500():
    _, hi25, _ = wilson_score_interval(25, 500)
    _, hi26, _ = wilson_score_interval(26, 500)
    assert math.isclose(hi25, 0.0728, abs_tol=1e-4) and hi25 <= 0.075
    assert hi26 > 0.075


def test_cp_9_wilson_7_192_vs_8_192():
    _, hi7, _ = wilson_score_interval(7, 192)
    _, hi8, _ = wilson_score_interval(8, 192)
    assert math.isclose(hi7, 0.0733, abs_tol=1e-4) and hi7 <= 0.075
    assert hi8 > 0.075


def test_cp_10_claim_wording_never_emits_certified_from_wilson_alone():
    recs = [_mk_rec(f"cp10-{i}", "kn-IN", {"c1": 0.9, "c2": 0.05, "c3": 0.05}, gold=("c1" if i != 0 else "c2")) for i in range(100)]
    wilson_pass = evaluate_held_out_test_criterion(recs, [True] * 100)
    assert wilson_pass.passed is True
    # CP failed (e.g. m=50, k=0)
    cp_fail = screen_threshold_on_risk_partition(recs[:50], threshold=0.80, delta=0.05)
    assert cp_fail.screening_status == "NOT_CERTIFIED"
    wording_fail = format_selective_risk_claim(cp_fail, wilson_pass)
    assert "Uncertified" in wording_fail and "NOT a 5% certification" in wording_fail
    assert "Thresholds certified" not in wording_fail

    # CP passed (k=1, m=100, delta=0.05)
    cp_pass = screen_threshold_on_risk_partition(recs, threshold=0.80, delta=0.05)
    assert cp_pass.screening_status == "SCREENING_PASSED"
    wording_pass = format_selective_risk_claim(cp_pass, wilson_pass)
    assert "Thresholds certified at <= 5.0%" in wording_pass


# ==================== LK-1 through LK-10 (10 tests) ====================

def test_lk_1_parallel_id_in_cal_and_test_fails():
    with pytest.raises(PartitionLeakageError):
        assert_partition_disjointness(["id1", "id2"], ["id2", "id3"])


def test_lk_2_pilot_train_id_in_cal_or_test_fails():
    with pytest.raises(PartitionLeakageError):
        assert_partition_disjointness(["id1", "id2"], ["id3", "id4"], pilot_train_ids=["id4"])


def test_lk_3_frozen_evaluator_rejects_tuning_args():
    sig = inspect.signature(evaluate_frozen_test_once)
    for forbidden in ("tau", "threshold", "alpha", "temperature"):
        assert forbidden not in sig.parameters
    with pytest.raises(TypeError):
        evaluate_frozen_test_once([], frozen_contract=None, now_utc="2026-12-26T00:00:00+00:00", tau=0.8)  # type: ignore[call-arg]


def test_lk_4_stale_or_mismatched_binding_escalates_all():
    manifest, _t, _p, _c, contract = _mk_contract("kn-IN", threshold=0.80)
    rec = _mk_rec("lk4", "kn-IN", {"c1": 0.95, "c2": 0.03, "c3": 0.02}, prompt_sha=contract.prompt_sha256)
    now = "2026-12-26T12:00:00+00:00"
    assert decide(rec, contract, now_utc="2027-01-10T00:00:00+00:00").outcome == DecisionOutcome.REVIEW
    assert decide(rec, contract, now_utc=now, expected_taxonomy_sha256="bad").outcome == DecisionOutcome.REVIEW
    assert decide(rec, contract, now_utc=now, expected_prompt_sha256="bad").outcome == DecisionOutcome.REVIEW
    assert decide(rec, contract, now_utc=now, expected_protocol_manifest_sha256="bad").outcome == DecisionOutcome.REVIEW
    bad_model = _mk_rec("lk4m", "kn-IN", {"c1": 0.95, "c2": 0.03, "c3": 0.02}, source_kind="held_out_eval")
    bad_model = validate_probability_record(
        record_id="lk4m2", language="kn-IN", taxonomy_id="tax-3", expected_options=OPTS3,
        probabilities={"c1": 0.95, "c2": 0.03, "c3": 0.02}, provenance=_prov(model_id="other-model"),
    )
    assert decide(bad_model, contract, now_utc=now).outcome == DecisionOutcome.REVIEW


def test_lk_5_one_byte_artifact_tamper_fails_closed():
    manifest, tax, prompt, cal_art, contract = _mk_contract("kn-IN")
    bundle = build_artifact_bundle(
        manifest=manifest, taxonomy=tax, prompt=prompt, calibration_artifact=cal_art, contract=contract
    )
    assert verify_artifact_bundle(bundle, now_utc="2026-12-26T12:00:00+00:00").passed is True
    tampered = copy.deepcopy(bundle.calibration_artifact)
    tampered["dataset_version"] = "1.2"
    bad_bundle = ArtifactBundle(
        manifest=bundle.manifest, taxonomy=bundle.taxonomy, prompt=bundle.prompt,
        calibration_artifact=tampered, contract=bundle.contract, artifact_hashes=bundle.artifact_hashes,
    )
    assert verify_artifact_bundle(bad_bundle, now_utc="2026-12-26T12:00:00+00:00").passed is False


def test_lk_6_high_p_top_with_invalid_vector_never_accepts():
    with pytest.raises(ProbabilityValidationError):
        validate_probability_record(
            record_id="lk6", language="kn-IN", taxonomy_id="tax-3", expected_options=OPTS3,
            probabilities={"c1": 0.99, "c2": float("nan"), "c3": 0.01}, provenance=_prov(),
        )


def test_lk_7_valid_accept_grants_no_execution_authority():
    manifest, _t, _p, _c, contract = _mk_contract("kn-IN", threshold=0.80, q=0.60, method="aps")
    rec = _mk_rec("lk7", "kn-IN", {"c1": 0.95, "c2": 0.03, "c3": 0.02}, prompt_sha=contract.prompt_sha256)
    res = decide(
        rec, contract, now_utc="2026-12-26T12:00:00+00:00",
        expected_taxonomy_sha256=manifest.taxonomy_sha256,
        expected_prompt_sha256=manifest.prompt_sha256,
        expected_protocol_manifest_sha256=sha256_canonical(manifest.to_dict()),
    )
    assert res.outcome == DecisionOutcome.ACCEPT
    assert res.is_certified_accept is True
    assert res.execution_authorization.can_execute_external_action is False
    assert res.execution_authorization.requires_external_policy_gate is True


def test_lk_8_duplicate_utterances_normalized_and_counted():
    samples = ["Set alarm", "  set   alarm  ", "Weather today"]
    normed = [normalize_utterance(s) for s in samples]
    dup_count = len(normed) - len(set(normed))
    assert dup_count == 1


def test_lk_9_bulk_manifest_missing_seeds_or_ids_refused():
    with pytest.raises(ValueError, match="missing required fields"):
        validate_bulk_manifest_ready({"pilot_audit_passed": True})
    with pytest.raises(ValueError, match="cal_a"):
        validate_bulk_manifest_ready(
            {"master_seed": 20261226, "dataset_version": "1.1", "prompt_sha256": "a" * 64, "taxonomy_sha256": "b" * 64, "pilot_audit_passed": True}
        )
    # Valid minimal bulk manifest passes
    validate_bulk_manifest_ready(
        {
            "master_seed": 20261226,
            "dataset_version": "1.1",
            "prompt_sha256": "a" * 64,
            "taxonomy_sha256": "b" * 64,
            "partition_hashes": {"cal_a": "c" * 64, "cal_b": "d" * 64, "test": "e" * 64},
            "pilot_audit_passed": True,
        }
    )


def test_lk_10_paired_id_bootstrap_enforces_aligned_ids():
    a = {"id1": 1.0, "id2": 1.0, "id3": 0.0, "id4": 1.0}
    b = {"id1": 1.0, "id2": 0.0, "id3": 0.0, "id4": 0.0}
    res = paired_id_bootstrap_ci(a, b, n_resamples=500, seed=20261229)
    assert math.isclose(res["mean_diff"], 0.5, abs_tol=1e-9)
    with pytest.raises(ValueError, match="identical non-empty ID sets"):
        paired_id_bootstrap_ci(a, {"id1": 1.0, "id2": 0.0, "id3": 0.0, "id999": 0.0}, n_resamples=200)
