"""Deterministic offline tests for D2-CP1 scientific intelligence engine."""

from __future__ import annotations

import math

import pytest
from scipy.stats import beta

from conformaindic.science import (
    EvidenceTag,
    GlobalThresholdBaseline,
    LanguageThresholdBaseline,
    MondrianConformalCalibrator,
    PartitionLeakageError,
    ProbabilityValidationError,
    RawMondrianConformalBaseline,
    ResponseProvenance,
    TemperatureScaledMondrianConformalBaseline,
    TemperatureScaledThresholdBaseline,
    UnconditionalTop1Baseline,
    apply_temperature_scaling,
    clopper_pearson_upper_bound,
    compute_accuracy,
    compute_brier_score,
    compute_ece,
    compute_nll,
    compute_risk_coverage_curve,
    construct_prediction_set_from_quantile,
    evaluate_predictions,
    exact_screening_power,
    expected_rescaled_confidence,
    finite_sample_conformal_quantile,
    fit_temperature_scaling,
    generate_synthetic_multilingual_dataset,
    min_calibration_samples,
    paired_bootstrap_ci,
    scale_probabilities_temperature,
    screen_multilingual_simultaneous,
    screen_threshold_on_risk_partition,
    select_threshold_on_policy_partition,
    validate_probability_record,
    wilson_score_interval,
)

OPTS = ("a", "b", "c", "d")


def _prov(source_kind: str = "synthetic", model_id: str = "sarvam-prism") -> ResponseProvenance:
    return ResponseProvenance(
        source_kind=source_kind,  # type: ignore[arg-type]
        provider="test-provider",
        model_id=model_id,
        request_id="req-1",
    )


def _rec(rid: str, lang: str, probs: dict[str, float], gold: str | None = "a", partition: str = "cal_a"):
    return validate_probability_record(
        record_id=rid,
        language=lang,
        taxonomy_id="tax-4",
        expected_options=OPTS,
        probabilities=probs,
        provenance=_prov(),
        gold_label=gold,
        partition=partition,
    )


# --- ProbabilityRecord validation ---

def test_probability_record_valid_and_separates_confidence():
    p = {"a": 0.70, "b": 0.20, "c": 0.05, "d": 0.05}
    exp_conf = expected_rescaled_confidence(0.70, 4)
    rec = validate_probability_record(
        record_id="r1",
        language="kn-IN",
        taxonomy_id="tax-4",
        expected_options=OPTS,
        probabilities=p,
        provenance=_prov(),
        rescaled_confidence=exp_conf,
    )
    assert rec.top_label == "a"
    assert math.isclose(rec.top_probability, 0.70)
    assert math.isclose(rec.rescaled_confidence, 0.60)
    assert rec.top_probability != rec.rescaled_confidence
    with pytest.raises(TypeError):
        rec.probabilities["a"] = 0.1  # type: ignore[index]


@pytest.mark.parametrize(
    "bad_probs",
    [
        {"a": 0.8, "b": 0.2, "c": 0.0},  # missing option
        {"a": 0.7, "b": 0.1, "c": 0.1, "d": 0.05, "e": 0.05},  # extra option
        {"a": True, "b": 0.0, "c": 0.0, "d": 0.0},  # bool rejected
        {"a": float("nan"), "b": 0.5, "c": 0.5, "d": 0.0},  # NaN rejected
        {"a": float("inf"), "b": 0.0, "c": 0.0, "d": 0.0},  # inf rejected
        {"a": float("-inf"), "b": 0.5, "c": 0.5, "d": 0.0},  # -inf rejected
        {"a": 1.1, "b": -0.1, "c": 0.0, "d": 0.0},  # negative & >1 rejected
        {"a": 0.5, "b": 0.2, "c": 0.1, "d": 0.1},  # bad sum
        {"a": "0.7", "b": 0.1, "c": 0.1, "d": 0.1},  # string rejected
    ],
)
def test_probability_record_rejects_invalid_vectors(bad_probs):
    with pytest.raises(ProbabilityValidationError):
        validate_probability_record(
            record_id="bad",
            language="kn-IN",
            taxonomy_id="tax-4",
            expected_options=OPTS,
            probabilities=bad_probs,
            provenance=_prov(),
        )


def test_probability_record_rejects_raw_prob_passed_as_confidence():
    with pytest.raises(ProbabilityValidationError):
        validate_probability_record(
            record_id="r-conf",
            language="kn-IN",
            taxonomy_id="tax-4",
            expected_options=OPTS,
            probabilities={"a": 0.7, "b": 0.1, "c": 0.1, "d": 0.1},
            rescaled_confidence=0.7,  # should be (0.7 - 0.25)/0.75 = 0.6
            provenance=_prov(),
        )


# --- Temperature scaling ---

def test_temperature_scaling_zero_prob_clipping_and_stability():
    scaled, clipped = scale_probabilities_temperature(
        {"a": 0.9, "b": 0.1, "c": 0.0, "d": 0.0}, temperature=2.0
    )
    assert clipped == 2
    assert math.isclose(sum(scaled.values()), 1.0, abs_tol=1e-12)
    assert scaled["a"] < 0.9  # T > 1 flattens
    assert scaled["c"] > 0.0

    # Extreme temperature remains finite.
    sharp, _ = scale_probabilities_temperature(
        {"a": 0.7, "b": 0.2, "c": 0.1, "d": 0.0}, temperature=0.05
    )
    assert all(math.isfinite(v) for v in sharp.values())
    assert math.isclose(sum(sharp.values()), 1.0, abs_tol=1e-12)

    with pytest.raises(ValueError):
        scale_probabilities_temperature({"a": 0.5, "b": 0.5}, temperature=0.0)
    with pytest.raises(ValueError):
        scale_probabilities_temperature({"a": 0.5, "b": 0.5}, temperature=True)  # type: ignore[arg-type]


def test_fit_temperature_scaling_improves_underconfident_nll():
    ds = generate_synthetic_multilingual_dataset(
        seed=42, n_cal_a_per_lang=150, n_cal_b_per_lang=10, n_test_per_lang=10, languages=("kn-IN",)
    )
    res = fit_temperature_scaling(ds.cal_a)
    assert res.language == "kn-IN"
    assert res.temperature < 1.0  # underconfident synthetic kn-IN should sharpen
    assert res.nll_after <= res.nll_before + 1e-9
    assert res.converged is True

    scaled_rec, _ = apply_temperature_scaling(ds.cal_a[0], res.temperature)
    assert scaled_rec.calibration_applied is not None
    assert scaled_rec.calibration_applied["method"] == "temperature_scaling"


# --- Conformal prediction (LAC, APS, RAPS) ---

def test_finite_sample_conformal_quantile_and_insufficient_samples():
    assert min_calibration_samples(0.10) == 9
    assert min_calibration_samples(0.05) == 19

    q_none, ok_none, k_req = finite_sample_conformal_quantile([0.1] * 8, alpha=0.10)
    assert q_none is None and not ok_none and k_req == 9

    scores = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
    q, ok, k = finite_sample_conformal_quantile(scores, alpha=0.10)
    assert ok is True and k == 9 and math.isclose(q or 0.0, 0.9)


def test_lac_preserves_empty_and_multilabel_sets():
    # Empty set when max p(y) < 1 - q (i.e. 1 - p(y) > q)
    flat = {"a": 0.30, "b": 0.25, "c": 0.25, "d": 0.20}
    empty = construct_prediction_set_from_quantile(flat, quantile=0.50, method="lac")
    assert empty == ()

    # Multi-label set when several options have 1 - p(y) <= q
    multi = construct_prediction_set_from_quantile(flat, quantile=0.76, method="lac")
    assert set(multi) == {"a", "b", "c"}

    aps_set = construct_prediction_set_from_quantile(flat, quantile=0.60, method="aps")
    assert len(aps_set) >= 2
    raps_set = construct_prediction_set_from_quantile(flat, quantile=0.60, method="raps", raps_lambda=0.05, raps_k_reg=1)
    assert len(raps_set) >= 1


def test_mondrian_conformal_no_pooling_and_leakage_rejection():
    cal_kn = [_rec(f"kn-{i}", "kn-IN", {"a": 0.8, "b": 0.1, "c": 0.05, "d": 0.05}, "a") for i in range(15)]
    cal_ta = [_rec(f"ta-{i}", "ta-IN", {"a": 0.6, "b": 0.2, "c": 0.1, "d": 0.1}, "a") for i in range(5)]  # insufficient

    cal = MondrianConformalCalibrator.fit(cal_kn + cal_ta, alpha=0.10, method="lac")
    p_kn = cal.predict_set(cal_kn[0])
    p_ta = cal.predict_set(cal_ta[0])
    p_hi = cal.predict_set(_rec("hi-0", "hi-IN", {"a": 0.9, "b": 0.05, "c": 0.03, "d": 0.02}))

    assert p_kn.calibrated is True
    assert p_ta.calibrated is False and p_ta.status == "INSUFFICIENT_CALIBRATION_SAMPLES"
    assert p_hi.calibrated is False and p_hi.status == "UNSUPPORTED_OR_UNCALIBRATED_LANGUAGE"

    # Overlapping temperature-fit and conformal-cal IDs must raise ValueError.
    with pytest.raises(ValueError, match="Partition leakage"):
        MondrianConformalCalibrator.fit(
            cal_kn,
            alpha=0.10,
            method="lac",
            temperature_by_language={"kn-IN": 1.2},
            temperature_fit_ids_by_language={"kn-IN": ["kn-0", "kn-1"]},
        )


# --- Selective-risk screening ---

def test_clopper_pearson_exact_and_zero_accepted_never_passes():
    assert clopper_pearson_upper_bound(0, 0, 0.05) == 1.0
    assert clopper_pearson_upper_bound(10, 10, 0.05) == 1.0
    expected = float(beta.ppf(1.0 - 0.0125, 4, 197))
    assert math.isclose(clopper_pearson_upper_bound(3, 200, 0.0125), expected, abs_tol=1e-12)
    assert expected <= 0.05

    w_lo, w_hi2, w_hi1 = wilson_score_interval(0, 0)
    assert (w_lo, w_hi2, w_hi1) == (0.0, 1.0, 1.0)

    # Zero accepted observations MUST result in NOT_CERTIFIED.
    low_recs = [_rec(f"r-{i}", "kn-IN", {"a": 0.4, "b": 0.3, "c": 0.2, "d": 0.1}, "a", "cal_b") for i in range(20)]
    res = screen_threshold_on_risk_partition(low_recs, threshold=0.95, risk_target=0.05, delta=0.0125)
    assert res.screening_status == "NOT_CERTIFIED"
    assert res.accepted_count == 0
    assert res.reason == "ZERO_ACCEPTED_OBSERVATIONS"
    assert res.is_production_certification is False

    # Leakage between policy and screening partition must fail loudly.
    with pytest.raises(PartitionLeakageError):
        screen_threshold_on_risk_partition(
            low_recs, threshold=0.30, policy_record_ids=["r-0"]
        )


def test_exact_power_matches_bonferroni_min_samples():
    p85 = exact_screening_power(85, 0.01, risk_target=0.05, delta=0.0125)
    p86 = exact_screening_power(86, 0.01, risk_target=0.05, delta=0.0125)
    assert p85["max_allowed_errors"] == -1 and p85["power"] == 0.0
    assert p86["max_allowed_errors"] == 0 and p86["power"] > 0.0


def test_simultaneous_screening_and_all_baselines_run_cleanly():
    ds = generate_synthetic_multilingual_dataset(
        seed=20261226, n_cal_a_per_lang=120, n_cal_b_per_lang=120, n_test_per_lang=120
    )
    tag = EvidenceTag.SYNTHETIC

    sim = screen_multilingual_simultaneous(ds.cal_a, ds.cal_b, min_accepted=40)
    assert sim.delta_simultaneous == pytest.approx(0.0125)
    assert set(sim.simultaneous_results.keys()) == {"en-US", "kn-IN", "ta-IN", "hi-IN"}

    b1 = UnconditionalTop1Baseline().evaluate(ds.test, evidence_tag=tag)
    b2 = GlobalThresholdBaseline(fixed_threshold=0.90).fit_and_evaluate(ds.test, evidence_tag=tag)
    b3 = LanguageThresholdBaseline().fit_and_evaluate(ds.cal_a, ds.cal_b, ds.test, evidence_tag=tag, min_accepted=40)
    b4 = TemperatureScaledThresholdBaseline().fit_and_evaluate(ds.cal_a, ds.cal_b, ds.test, evidence_tag=tag, min_accepted=40)
    b5 = RawMondrianConformalBaseline(alpha=0.10, method="lac").fit_and_evaluate(ds.cal_a + ds.cal_b, ds.test, evidence_tag=tag)
    b6 = TemperatureScaledMondrianConformalBaseline(alpha=0.10, method="aps").fit_and_evaluate(ds.cal_a, ds.cal_b, ds.test, evidence_tag=tag)

    for b in (b1, b2, b3, b4, b5, b6):
        assert b.overall.evidence_tag == EvidenceTag.SYNTHETIC
        assert 0.0 <= b.overall.accuracy <= 1.0
        assert 0.0 <= b.overall.ece_equal_mass <= 1.0
        assert b.overall.brier_score >= 0.0
        assert b.overall.nll >= 0.0
        assert 0.0 <= b.overall.aurc <= 1.0

    # Metrics helpers
    assert compute_accuracy(ds.test) == b1.overall.accuracy
    assert compute_brier_score(ds.test) == b1.overall.brier_score
    nll, _ = compute_nll(ds.test)
    assert math.isclose(nll, b1.overall.nll)
    assert math.isclose(compute_ece(ds.test), b1.overall.ece_equal_mass)
    curve = compute_risk_coverage_curve(ds.test)
    assert curve.points[-1].coverage == pytest.approx(1.0)
    boot = paired_bootstrap_ci([1.0, 0.0, 1.0, 1.0], [0.0, 0.0, 1.0, 0.0], n_resamples=200)
    assert boot["ci_lower"] <= boot["mean_diff"] <= boot["ci_upper"]
    summary = evaluate_predictions(ds.test[:10], [False] * 10, evidence_tag=tag, method_name="all-abstain")
    assert summary.accepted_error is None


def test_mondrian_conformal_empirical_coverage_on_synthetic():
    ds = generate_synthetic_multilingual_dataset(
        seed=99, n_cal_a_per_lang=200, n_cal_b_per_lang=200, n_test_per_lang=200
    )
    for method in ("lac", "aps"):
        b = RawMondrianConformalBaseline(alpha=0.10, method=method).fit_and_evaluate(  # type: ignore[arg-type]
            ds.cal_a + ds.cal_b, ds.test, evidence_tag=EvidenceTag.SYNTHETIC
        )
        for lang, lang_sum in b.per_language.items():
            assert lang_sum.conformal_set_coverage is not None
            # Finite-sample nominal 90% coverage (generous margin for 200 test items)
            assert lang_sum.conformal_set_coverage >= 0.83, f"{method}/{lang}: {lang_sum.conformal_set_coverage}"
            assert lang_sum.mean_prediction_set_size is not None
            if method == "aps":
                assert lang_sum.mean_prediction_set_size >= 1.0
            else:
                # LAC preserves empty sets, so mean set size can legitimately be < 1.0.
                assert lang_sum.mean_prediction_set_size >= 0.0


def test_policy_selection_returns_no_qualifying_threshold_when_noisy():
    noisy_cal_a = [
        _rec(f"n-a-{i}", "kn-IN", {"a": 0.95, "b": 0.02, "c": 0.02, "d": 0.01}, gold=("b" if i % 2 == 0 else "a"), partition="cal_a")
        for i in range(50)
    ]
    noisy_cal_b = [
        _rec(f"n-b-{i}", "kn-IN", {"a": 0.95, "b": 0.02, "c": 0.02, "d": 0.01}, gold=("b" if i % 2 == 0 else "a"), partition="cal_b")
        for i in range(50)
    ]
    sel = select_threshold_on_policy_partition(noisy_cal_a, selection_risk_cap=0.04, min_accepted=10)
    assert sel.status == "NO_QUALIFYING_THRESHOLD"
    assert sel.selected_threshold is None
    scr = screen_threshold_on_risk_partition(
        noisy_cal_b, threshold=sel.selected_threshold, delta=0.05, policy_record_ids=sel.policy_record_ids
    )
    assert scr.screening_status == "NOT_CERTIFIED"
    assert scr.reason == "NO_THRESHOLD_SELECTED"

