"""Comprehensive CP8 adversarial tests for Findings F1, F2, F3, F4, and F6.

Every numerical expectation is hard-coded independently from the frozen specification
(specs/FINAL-execution-specification.md & SPEC-AMENDMENT-statistical-and-deployment.md).
"""

from __future__ import annotations

import inspect
import math

import pytest

from conformaindic.science.baselines import (
    GlobalThresholdBaseline,
    LanguageThresholdBaseline,
    RawMondrianConformalBaseline,
    TemperatureScaledMondrianConformalBaseline,
    TemperatureScaledThresholdBaseline,
    UnconditionalTop1Baseline,
)
from conformaindic.science.calibration import apply_temperature_scaling
from conformaindic.science.conformal import (
    COMPARATOR_CONFORMAL_METHOD,
    DEFAULT_CONFORMAL_METHOD,
    MondrianConformalCalibrator,
    construct_prediction_set_from_quantile,
    finite_sample_conformal_quantile,
    nonconformity_scores,
)
from conformaindic.science.metrics import EvidenceTag
from conformaindic.science.p0_protocol import (
    FROZEN_BASELINE_FIXED_THRESHOLD,
    FROZEN_BOOTSTRAP_RESAMPLES,
    FROZEN_BOOTSTRAP_SEED,
    FROZEN_CONFORMAL_ALPHA,
    FROZEN_CONFORMAL_COMPARATOR_METHOD,
    FROZEN_CONFORMAL_PRIMARY_METHOD,
    FROZEN_COVERAGE_RECOVERY_CI_LOWER_PP,
    FROZEN_COVERAGE_RECOVERY_MIN_PP,
    FROZEN_HELD_OUT_WILSON_UPPER,
    FROZEN_INDIC_LANGUAGES,
    FROZEN_MIN_INDIC_LANGUAGES,
    FROZEN_MONOTONICITY_AURC_MARGIN,
    FROZEN_MONOTONICITY_COV_MARGIN,
    FROZEN_PRIMARY_LANGUAGES,
    FROZEN_RISK_TARGET,
    FROZEN_WILSON_ALPHA,
    check_monotonicity_b_vs_a,
    evaluate_held_out_test_criterion,
    evaluate_p0_claim_bar,
    format_selective_risk_claim,
)
from conformaindic.science.probability import (
    ProbabilityRecord,
    ProbabilityValidationError,
    ResponseProvenance,
    validate_probability_record,
)
from conformaindic.science.selective_risk import (
    CERTIFIABLE_EVIDENCE_CATEGORIES,
    CERTIFIABLE_SOURCE_KINDS,
    CLAIM_BEARING_EVIDENCE_CATEGORIES,
    CLAIM_BEARING_SOURCE_KINDS,
    LOCAL_PROVENANCE_TRUST_BOUNDARY_NOTE,
    EvidenceProvenanceError,
    PartitionLeakageError,
    SelectiveRiskScreeningResult,
    classify_record_evidence_category,
    clopper_pearson_upper_bound,
    is_claim_eligible_record,
    is_screening_eligible_record,
    screen_threshold_on_risk_partition,
    select_threshold_on_policy_partition,
    verify_selective_risk_screening,
)
from conformaindic.science.synthetic import (
    SYNTHETIC_PROVENANCE_TRUST_NOTE,
    SyntheticProbabilityRecord,
    generate_synthetic_multilingual_dataset,
)

OPTS4 = ("a", "b", "c", "d")
VALID_SHA = "a" * 64
VALID_PROMPT_SHA = "b" * 64


def _empirical_record(
    rid: str,
    lang: str,
    p_top: float,
    *,
    correct: bool = True,
    partition: str | None = "test",
    source_kind: str = "held_out_eval",
    provider: str = "sarvam-ai",
    model_id: str = "sarvam-prism",
    request_id: str | None = None,
    taxonomy_id: str = "massive-1.1-intents-60-sim4",
    prompt_sha256: str | None = VALID_PROMPT_SHA,
    is_translated_input: bool = False,
    extra_metadata: dict | None = None,
) -> ProbabilityRecord:
    rem = (1.0 - p_top) / 3.0
    probs = {"a": p_top, "b": rem, "c": rem, "d": rem}
    gold = "a" if correct else "b"
    req_id = f"req-{rid}" if request_id is None else request_id
    return validate_probability_record(
        record_id=rid,
        language=lang,
        taxonomy_id=taxonomy_id,
        expected_options=OPTS4,
        probabilities=probs,
        gold_label=gold,
        partition=partition,
        is_translated_input=is_translated_input,
        provenance=ResponseProvenance(
            source_kind=source_kind,  # type: ignore[arg-type]
            provider=provider,
            model_id=model_id,
            request_id=req_id,
            prompt_sha256=prompt_sha256,
        ),
        extra_metadata=extra_metadata,
    )


def _build_valid_claim_fixture(
    languages: tuple[str, ...] = ("kn-IN", "ta-IN", "hi-IN"),
    *,
    n_test: int = 100,
    n_cal_b: int = 100,
    cal_b_errors_by_lang: dict[str, int] | None = None,
    recovery_langs: set[str] | None = None,
    threshold: float = 0.75,
    delta: float = 0.05,
):
    """Build honest disjoint held-out eval + cal-B screening fixtures."""
    err_map = cal_b_errors_by_lang or {l: 1 for l in languages}
    rec_set = recovery_langs if recovery_langs is not None else set(languages)

    eval_by_lang: dict[str, list[ProbabilityRecord]] = {}
    acc_a: dict[str, list[bool]] = {}
    acc_90: dict[str, list[bool]] = {}
    cal_b_by_lang: dict[str, list[ProbabilityRecord]] = {}
    cal_a_ids_by_lang: dict[str, list[str]] = {}
    screening_by_lang: dict[str, SelectiveRiskScreeningResult] = {}

    for lang in languages:
        has_recovery = lang in rec_set
        recs = []
        for i in range(n_test):
            if has_recovery:
                # 30% >= 0.90, 80% >= 0.75 (+50pp recovery); 1 error among 80 accepted -> Wilson UB ~0.0675 <= 0.075
                p_top = 0.92 if i < 30 else (0.80 if i < 80 else 0.50)
            else:
                # Only 32% >= 0.75 vs 30% >= 0.90 (+2pp recovery < 10pp)
                p_top = 0.92 if i < 30 else (0.80 if i < 32 else 0.50)
            recs.append(
                _empirical_record(
                    f"test-{lang}-{i:04d}",
                    lang,
                    p_top,
                    correct=(i != 0),
                    partition="test",
                )
            )
        eval_by_lang[lang] = recs
        acc_a[lang] = [r.top_probability >= threshold for r in recs]
        acc_90[lang] = [r.top_probability >= 0.90 for r in recs]

        n_err = err_map.get(lang, 1)
        cal_b_recs = [
            _empirical_record(
                f"calb-{lang}-{i:04d}",
                lang,
                0.85,
                correct=(i >= n_err),
                partition="cal_b",
            )
            for i in range(n_cal_b)
        ]
        cal_a_ids = [f"cala-{lang}-{i:04d}" for i in range(100)]
        cal_b_by_lang[lang] = cal_b_recs
        cal_a_ids_by_lang[lang] = cal_a_ids
        screening_by_lang[lang] = screen_threshold_on_risk_partition(
            cal_b_recs,
            threshold=threshold,
            language=lang,
            risk_target=0.05,
            delta=delta,
            policy_record_ids=cal_a_ids,
        )

    return eval_by_lang, acc_a, acc_90, screening_by_lang, cal_b_by_lang, cal_a_ids_by_lang


# =============================================================================
# F1: Language canon, duplicate rejection, en-US exclusion, frozen constants
# =============================================================================

def test_f1_frozen_module_constants_match_spec_exact():
    assert FROZEN_RISK_TARGET == 0.05
    assert FROZEN_HELD_OUT_WILSON_UPPER == 0.075
    assert FROZEN_WILSON_ALPHA == 0.05
    assert FROZEN_CONFORMAL_ALPHA == 0.10
    assert FROZEN_CONFORMAL_PRIMARY_METHOD == "aps"
    assert FROZEN_CONFORMAL_COMPARATOR_METHOD == "lac"
    assert FROZEN_PRIMARY_LANGUAGES == ("en-US", "kn-IN", "ta-IN", "hi-IN")
    assert FROZEN_INDIC_LANGUAGES == ("kn-IN", "ta-IN", "hi-IN")
    assert FROZEN_COVERAGE_RECOVERY_MIN_PP == 0.10
    assert FROZEN_COVERAGE_RECOVERY_CI_LOWER_PP == 0.05
    assert FROZEN_MIN_INDIC_LANGUAGES == 2
    assert FROZEN_BASELINE_FIXED_THRESHOLD == 0.90
    assert FROZEN_BOOTSTRAP_SEED == 20261229
    assert FROZEN_BOOTSTRAP_RESAMPLES == 10000
    assert FROZEN_MONOTONICITY_AURC_MARGIN == 0.005
    assert FROZEN_MONOTONICITY_COV_MARGIN == 0.02


@pytest.mark.parametrize(
    "bad_langs,match_pattern",
    [
        (("kn-IN", "kn-IN"), "Duplicate"),
        (("kn-IN", "ta-IN", "kn-IN"), "Duplicate"),
        (("en-US", "kn-IN"), "en-US"),
        (("en-US", "kn-IN", "ta-IN"), "en-US"),
        (("kn-in", "ta-IN"), "Unsupported"),
        (("KN-IN", "TA-IN"), "Unsupported"),
        (("kn-IN ", "ta-IN"), "Non-canonical"),
        (("fr-FR", "de-DE"), "Unsupported"),
        (("te-IN", "ml-IN"), "Unsupported"),
        (("kn-IN",), "At least 2"),
    ],
)
def test_f1_rejects_duplicate_english_noncanonical_and_unsupported_languages(bad_langs, match_pattern):
    eval_by_lang, acc_a, acc_90, screening_by_lang, _, _ = _build_valid_claim_fixture()
    with pytest.raises(ValueError, match=match_pattern):
        evaluate_p0_claim_bar(
            eval_by_lang,
            acc_a,
            acc_90,
            evidence_tag=EvidenceTag.HELD_OUT_EVAL,
            screening_by_lang=screening_by_lang,
            indic_languages=bad_langs,
        )


def test_f1_en_us_in_eval_mapping_never_counted_as_indic():
    eval_by_lang, acc_a, acc_90, screening_by_lang, _, _ = _build_valid_claim_fixture(
        languages=("en-US", "kn-IN", "ta-IN", "hi-IN"),
        recovery_langs={"en-US", "kn-IN"},  # Only 1 Indic language qualifies!
    )
    rep = evaluate_p0_claim_bar(
        eval_by_lang,
        acc_a,
        acc_90,
        evidence_tag=EvidenceTag.HELD_OUT_EVAL,
        screening_by_lang=screening_by_lang,
    )
    assert "en-US" not in rep.per_indic_language
    assert "en-US" not in rep.qualifying_languages
    assert tuple(k for k, v in rep.per_indic_language.items() if v.diagnostic_pass) == ("kn-IN",)
    assert rep.qualifying_count == 0
    assert rep.claim_supported is False
    assert rep.status == "CLAIM_BAR_NOT_MET"


def test_f1_rejects_unsupported_language_keys_in_eval_mapping():
    eval_by_lang, acc_a, acc_90, screening_by_lang, _, _ = _build_valid_claim_fixture()
    eval_by_lang["fr-FR"] = [_empirical_record("fr-0", "fr-FR", 0.95)]
    with pytest.raises(ValueError, match="Unsupported or non-canonical language key"):
        evaluate_p0_claim_bar(
            eval_by_lang,
            acc_a,
            acc_90,
            evidence_tag=EvidenceTag.HELD_OUT_EVAL,
            screening_by_lang=screening_by_lang,
        )


@pytest.mark.parametrize(
    "override_kwargs",
    [
        {"min_recovery_pp": 0.05},
        {"min_recovery_pp": 0.0},
        {"min_ci_lower_pp": 0.01},
        {"min_ci_lower_pp": -0.10},
        {"min_indic_languages": 1},
        {"min_indic_languages": True},
        {"max_wilson_upper": 0.10},
        {"max_wilson_upper": 0.50},
        {"risk_target": 0.10},
        {"seed": 12345},
        {"n_resamples": 500},
    ],
)
def test_f1_rejects_caller_overrides_of_frozen_claim_parameters(override_kwargs):
    eval_by_lang, acc_a, acc_90, screening_by_lang, _, _ = _build_valid_claim_fixture()
    with pytest.raises(ValueError, match="Cannot override frozen protocol parameter"):
        evaluate_p0_claim_bar(
            eval_by_lang,
            acc_a,
            acc_90,
            evidence_tag=EvidenceTag.HELD_OUT_EVAL,
            screening_by_lang=screening_by_lang,
            **override_kwargs,
        )


def test_f1_rejects_overrides_in_held_out_wilson_and_monotonicity():
    recs = [_empirical_record(f"w-{i}", "kn-IN", 0.90) for i in range(20)]
    with pytest.raises(ValueError, match="Cannot override frozen"):
        evaluate_held_out_test_criterion(recs, [True] * 20, max_wilson_upper=0.10)
    with pytest.raises(ValueError, match="Cannot override frozen"):
        evaluate_held_out_test_criterion(recs, [True] * 20, alpha=0.10)
    with pytest.raises(ValueError, match="Cannot override frozen"):
        check_monotonicity_b_vs_a(
            recs, recs, method_a_accepted=[True] * 20, method_b_accepted=[True] * 20, aurc_margin=0.50
        )
    with pytest.raises(ValueError, match="Cannot override frozen"):
        check_monotonicity_b_vs_a(
            recs, recs, method_a_accepted=[True] * 20, method_b_accepted=[True] * 20, coverage_margin=0.50
        )


# =============================================================================
# F2: Structural separation of synthetic/fixture evidence & strict allowlist
# =============================================================================

def test_f2_synthetic_generator_emits_distinct_structural_type_and_trust_note():
    ds = generate_synthetic_multilingual_dataset(
        seed=20261226, n_cal_a_per_lang=15, n_cal_b_per_lang=15, n_test_per_lang=15, languages=("kn-IN",)
    )
    assert all(isinstance(r, SyntheticProbabilityRecord) for r in ds.cal_a + ds.cal_b + ds.test)
    sample = ds.cal_b[0]
    assert sample.is_synthetic_simulation is True
    assert sample.evidence_category == "synthetic_simulation"
    assert sample.to_dict()["record_type"] == "SyntheticProbabilityRecord"
    assert classify_record_evidence_category(sample) == "synthetic_simulation"
    assert is_screening_eligible_record(sample) is False
    assert is_claim_eligible_record(sample) is False

    # Trust-boundary disclosure explicitly warns unsigned provenance cannot stop a malicious producer.
    assert "malicious producer" in SYNTHETIC_PROVENANCE_TRUST_NOTE.lower()
    assert "malicious producer" in LOCAL_PROVENANCE_TRUST_BOUNDARY_NOTE.lower()

    # Allowlists strictly exclude synthetic & offline_fixture.
    assert "synthetic" not in CERTIFIABLE_SOURCE_KINDS
    assert "offline_fixture" not in CERTIFIABLE_SOURCE_KINDS
    assert CERTIFIABLE_EVIDENCE_CATEGORIES == frozenset(
        {"empirical_held_out", "empirical_cached_live", "empirical_live_api"}
    )
    assert CLAIM_BEARING_SOURCE_KINDS == frozenset({"held_out_eval"})
    assert CLAIM_BEARING_EVIDENCE_CATEGORIES == frozenset({"empirical_held_out"})


def test_f2_synthetic_record_type_cannot_be_forged_as_empirical():
    emp = _empirical_record("emp-1", "kn-IN", 0.95, source_kind="held_out_eval")
    with pytest.raises(ProbabilityValidationError):
        SyntheticProbabilityRecord.from_probability_record(emp)


def test_f2_synthetic_and_fixture_records_never_reach_screening_passed():
    # Even with k=0, m=150, delta=0.05 (exact CP U = 1 - 0.05^(1/150) = 0.01977 <= 0.05)
    assert math.isclose(clopper_pearson_upper_bound(0, 150, 0.05), 0.0197736, abs_tol=1e-5)

    syn_cal_b = [
        SyntheticProbabilityRecord.from_probability_record(
            _empirical_record(
                f"syn-b-{i}",
                "kn-IN",
                0.95,
                correct=True,
                partition="cal_b",
                source_kind="synthetic",
                provider="conformaindic-synthetic-generator",
                model_id="synthetic-simulator-v1",
            )
        )
        for i in range(150)
    ]
    res_syn = screen_threshold_on_risk_partition(syn_cal_b, threshold=0.80, risk_target=0.05, delta=0.05)
    assert res_syn.screening_status == "NOT_CERTIFIED"
    assert res_syn.evidence_eligible is False
    assert res_syn.reason == "NON_EMPIRICAL_EVIDENCE_NOT_CERTIFIABLE"
    assert res_syn.upper_bound <= 0.05  # diagnostic bound computed, yet structurally NOT_CERTIFIED!

    # Temperature scaling preserves synthetic taint even though apply_temperature_scaling returns ProbabilityRecord.
    scaled_syn = [apply_temperature_scaling(r, 1.3)[0] for r in syn_cal_b]
    assert all(classify_record_evidence_category(r) == "synthetic_simulation" for r in scaled_syn)
    res_scaled = screen_threshold_on_risk_partition(scaled_syn, threshold=0.50, risk_target=0.05, delta=0.05)
    assert res_scaled.screening_status == "NOT_CERTIFIED"
    assert res_scaled.evidence_eligible is False

    # Offline fixtures are also barred from SCREENING_PASSED.
    fix_cal_b = [
        _empirical_record(
            f"fix-b-{i}",
            "kn-IN",
            0.95,
            correct=True,
            partition="cal_b",
            source_kind="offline_fixture",
            provider="conformaindic-offline-fixture",
        )
        for i in range(150)
    ]
    res_fix = screen_threshold_on_risk_partition(fix_cal_b, threshold=0.80, risk_target=0.05, delta=0.05)
    assert res_fix.screening_status == "NOT_CERTIFIED"
    assert res_fix.evidence_eligible is False

    # Mixed model_id (empirical sarvam-prism + synthetic-simulator-v1) raises ValueError.
    mixed_models = [
        _empirical_record(f"emp-b-{i}", "kn-IN", 0.95, correct=True, partition="cal_b")
        for i in range(149)
    ] + [syn_cal_b[0]]
    with pytest.raises(ValueError, match="single model_id"):
        screen_threshold_on_risk_partition(mixed_models, threshold=0.80, risk_target=0.05, delta=0.05)

    # Single poisoned synthetic record with SAME model_id="sarvam-prism" blocks SCREENING_PASSED!
    same_model_syn = SyntheticProbabilityRecord.from_probability_record(
        _empirical_record(
            "syn-sneak-0",
            "kn-IN",
            0.95,
            correct=True,
            partition="cal_b",
            source_kind="synthetic",
            provider="sarvam-ai",
            model_id="sarvam-prism",
        )
    )
    mixed_same_model = [
        _empirical_record(f"emp-b-{i}", "kn-IN", 0.95, correct=True, partition="cal_b")
        for i in range(149)
    ] + [same_model_syn]
    res_mixed = screen_threshold_on_risk_partition(mixed_same_model, threshold=0.80, risk_target=0.05, delta=0.05)
    assert res_mixed.screening_status == "NOT_CERTIFIED"
    assert res_mixed.evidence_eligible is False
    assert "synthetic_simulation" in res_mixed.evidence_categories


def test_f2_forged_held_out_eval_tag_on_synthetic_records_never_supports_claim():
    _, _, _, valid_screening, _, _ = _build_valid_claim_fixture()
    # Synthetic eval records with high recovery + low errors + forged HELD_OUT_EVAL tag!
    syn_eval_by_lang = {}
    acc_a = {}
    acc_90 = {}
    for lang in ("kn-IN", "ta-IN", "hi-IN"):
        recs = [
            SyntheticProbabilityRecord.from_probability_record(
                _empirical_record(
                    f"syn-test-{lang}-{i:04d}",
                    lang,
                    0.92 if i < 30 else (0.80 if i < 80 else 0.50),
                    correct=(i != 0),
                    partition="test",
                    source_kind="synthetic",
                    provider="conformaindic-synthetic-generator",
                    model_id="synthetic-simulator-v1",
                )
            )
            for i in range(100)
        ]
        syn_eval_by_lang[lang] = recs
        acc_a[lang] = [r.top_probability >= 0.75 for r in recs]
        acc_90[lang] = [r.top_probability >= 0.90 for r in recs]

    # Even with forged HELD_OUT_EVAL tag and even without mismatched screening, claim_supported MUST be False!
    rep = evaluate_p0_claim_bar(
        syn_eval_by_lang,
        acc_a,
        acc_90,
        evidence_tag=EvidenceTag.HELD_OUT_EVAL,
    )
    assert rep.claim_supported is False
    assert rep.evidence_verified is False
    assert rep.status == "NON_EMPIRICAL_EVIDENCE_REJECTED"
    assert rep.qualifying_count == 0
    assert rep.qualifying_languages == ()


def test_f2_direct_forged_screening_result_rejected_at_construction():
    ub = clopper_pearson_upper_bound(0, 100, 0.05)
    with pytest.raises(ValueError, match="evidence_eligible"):
        SelectiveRiskScreeningResult(
            language="kn-IN",
            threshold=0.80,
            screening_status="SCREENING_PASSED",
            risk_target=0.05,
            delta=0.05,
            n_screen=100,
            accepted_count=100,
            error_count=0,
            acceptance_coverage=1.0,
            empirical_risk=0.0,
            upper_bound=ub,
            wilson_two_sided_lower=0.0,
            wilson_two_sided_upper=0.037,
            wilson_one_sided_upper=0.026,
            screen_record_ids_sha256=VALID_SHA,
            reason="FORGED",
            evidence_eligible=False,
            evidence_categories=("synthetic_simulation",),
        )


def test_f2_baselines_reject_synthetic_records_with_forged_held_out_tag():
    ds = generate_synthetic_multilingual_dataset(
        seed=20261226, n_cal_a_per_lang=30, n_cal_b_per_lang=30, n_test_per_lang=30, languages=("kn-IN",)
    )
    with pytest.raises(EvidenceProvenanceError):
        UnconditionalTop1Baseline().evaluate(ds.test, evidence_tag=EvidenceTag.HELD_OUT_EVAL)
    with pytest.raises(EvidenceProvenanceError):
        GlobalThresholdBaseline().fit_and_evaluate(ds.test, evidence_tag=EvidenceTag.HELD_OUT_EVAL)
    with pytest.raises(EvidenceProvenanceError):
        LanguageThresholdBaseline().fit_and_evaluate(
            ds.cal_a, ds.cal_b, ds.test, evidence_tag=EvidenceTag.HELD_OUT_EVAL, min_accepted=5
        )
    with pytest.raises(EvidenceProvenanceError):
        RawMondrianConformalBaseline().fit_and_evaluate(
            ds.cal_a + ds.cal_b, ds.test, evidence_tag=EvidenceTag.HELD_OUT_EVAL
        )


# =============================================================================
# F3: Record IDs, language/partition membership, bindings, disjointness, masks
# =============================================================================

def test_f3_rejects_language_mismatch_and_duplicate_record_ids():
    eval_by_lang, acc_a, acc_90, screening_by_lang, _, _ = _build_valid_claim_fixture()

    # Sneak an en-US record into kn-IN eval bucket.
    bad_lang = {k: list(v) for k, v in eval_by_lang.items()}
    bad_lang["kn-IN"][0] = _empirical_record("test-en-sneak", "en-US", 0.92, partition="test")
    with pytest.raises(ValueError, match="Language membership mismatch"):
        evaluate_p0_claim_bar(
            bad_lang, acc_a, acc_90, evidence_tag=EvidenceTag.HELD_OUT_EVAL, screening_by_lang=screening_by_lang
        )

    # Duplicate record_id inside eval_records_by_lang["kn-IN"].
    dup_eval = {k: list(v) for k, v in eval_by_lang.items()}
    dup_eval["kn-IN"][1] = dup_eval["kn-IN"][0]
    with pytest.raises(ValueError, match="Duplicate record_id"):
        evaluate_p0_claim_bar(
            dup_eval, acc_a, acc_90, evidence_tag=EvidenceTag.HELD_OUT_EVAL, screening_by_lang=screening_by_lang
        )

    # Duplicate record_id in screening partition and policy partition.
    r0 = _empirical_record("dup-0", "kn-IN", 0.90, partition="cal_b")
    with pytest.raises(ValueError, match="Duplicate record_id"):
        screen_threshold_on_risk_partition([r0, r0], threshold=0.80, delta=0.05)
    r_pol = _empirical_record("dup-p", "kn-IN", 0.90, partition="cal_a")
    with pytest.raises(ValueError, match="Duplicate record_id"):
        select_threshold_on_policy_partition([r_pol, r_pol], min_accepted=1)


def test_f3_enforces_partition_disjointness_on_claim_path_and_baselines():
    eval_by_lang, acc_a, acc_90, screening_by_lang, cal_b_by_lang, _ = _build_valid_claim_fixture()

    # Overlap between cal-B and test (same language).
    overlap_eval = {k: list(v) for k, v in eval_by_lang.items()}
    overlap_eval["kn-IN"][0] = _empirical_record("calb-kn-IN-0000", "kn-IN", 0.92, correct=False, partition="test")
    with pytest.raises(PartitionLeakageError, match="Partition leakage"):
        evaluate_p0_claim_bar(
            overlap_eval,
            acc_a,
            acc_90,
            evidence_tag=EvidenceTag.HELD_OUT_EVAL,
            screening_by_lang=screening_by_lang,
        )

    # Overlap between cal-B of kn-IN and test of ta-IN (cross-language parallel ID leakage!).
    cross_overlap = {k: list(v) for k, v in eval_by_lang.items()}
    cross_overlap["ta-IN"][0] = _empirical_record("calb-kn-IN-0005", "ta-IN", 0.92, correct=False, partition="test")
    with pytest.raises(PartitionLeakageError, match="Partition leakage"):
        evaluate_p0_claim_bar(
            cross_overlap,
            acc_a,
            acc_90,
            evidence_tag=EvidenceTag.HELD_OUT_EVAL,
            screening_by_lang=screening_by_lang,
        )

    # Overlap with pilot_train_ids.
    with pytest.raises(PartitionLeakageError, match="pilot"):
        evaluate_p0_claim_bar(
            eval_by_lang,
            acc_a,
            acc_90,
            evidence_tag=EvidenceTag.HELD_OUT_EVAL,
            screening_by_lang=screening_by_lang,
            pilot_train_ids=["test-kn-IN-0003"],
        )

    # Calibration-tagged record placed into test eval.
    cal_tagged_eval = {k: list(v) for k, v in eval_by_lang.items()}
    cal_tagged_eval["kn-IN"][0] = _empirical_record("leaked-tag-0", "kn-IN", 0.92, correct=False, partition="cal_b")
    with pytest.raises(PartitionLeakageError, match="leaked into eval"):
        evaluate_p0_claim_bar(
            cal_tagged_eval, acc_a, acc_90, evidence_tag=EvidenceTag.HELD_OUT_EVAL, screening_by_lang=screening_by_lang
        )

    # Baseline disjointness enforcement across all baseline runners.
    cal_a = [_empirical_record(f"id-{i}", "kn-IN", 0.85, partition="cal_a") for i in range(20)]
    cal_b = [_empirical_record(f"id-b-{i}", "kn-IN", 0.85, partition="cal_b") for i in range(20)]
    leaked_test = [_empirical_record("id-0", "kn-IN", 0.85, partition="test")] + [
        _empirical_record(f"id-t-{i}", "kn-IN", 0.85, partition="test") for i in range(1, 20)
    ]
    with pytest.raises(PartitionLeakageError):
        LanguageThresholdBaseline().fit_and_evaluate(
            cal_a, cal_b, leaked_test, evidence_tag=EvidenceTag.HELD_OUT_EVAL, min_accepted=5
        )
    with pytest.raises(PartitionLeakageError):
        TemperatureScaledThresholdBaseline().fit_and_evaluate(
            cal_a, cal_b, leaked_test, evidence_tag=EvidenceTag.HELD_OUT_EVAL, min_accepted=5
        )
    with pytest.raises(PartitionLeakageError):
        RawMondrianConformalBaseline().fit_and_evaluate(
            cal_a + cal_b, leaked_test, evidence_tag=EvidenceTag.HELD_OUT_EVAL
        )
    with pytest.raises(PartitionLeakageError):
        TemperatureScaledMondrianConformalBaseline().fit_and_evaluate(
            cal_a, cal_b, leaked_test, evidence_tag=EvidenceTag.HELD_OUT_EVAL
        )
    with pytest.raises(PartitionLeakageError):
        GlobalThresholdBaseline(fixed_threshold=None).fit_and_evaluate(
            leaked_test, policy_records=cal_a, evidence_tag=EvidenceTag.HELD_OUT_EVAL, min_accepted=5
        )


def test_f3_rejects_forged_masks_nonbool_masks_and_incomplete_provenance():
    eval_by_lang, acc_a, acc_90, screening_by_lang, cal_b_by_lang, _ = _build_valid_claim_fixture()

    # Forged baseline-0.90 mask (all False to fabricate artificial coverage recovery!).
    forged_b90 = {**acc_90, "kn-IN": [False] * 100}
    with pytest.raises(ValueError, match="baseline_90_accepted_by_lang"):
        evaluate_p0_claim_bar(
            eval_by_lang, acc_a, forged_b90, evidence_tag=EvidenceTag.HELD_OUT_EVAL, screening_by_lang=screening_by_lang
        )

    # Forged Method-A mask (accepting an item with p_top=0.50 < threshold=0.75!).
    forged_a = {k: list(v) for k, v in acc_a.items()}
    forged_a["kn-IN"][99] = True
    with pytest.raises(ValueError, match="method_a_accepted_by_lang"):
        evaluate_p0_claim_bar(
            eval_by_lang, forged_a, acc_90, evidence_tag=EvidenceTag.HELD_OUT_EVAL, screening_by_lang=screening_by_lang
        )

    # Non-bool mask entry rejected.
    bad_bool = {**acc_a, "kn-IN": [1 if x else 0 for x in acc_a["kn-IN"]]}
    with pytest.raises(ValueError, match="strict bool"):
        evaluate_p0_claim_bar(
            eval_by_lang, bad_bool, acc_90, evidence_tag=EvidenceTag.HELD_OUT_EVAL, screening_by_lang=screening_by_lang  # type: ignore[arg-type]
        )

    # Mask length mismatch rejected.
    short_a = {**acc_a, "kn-IN": acc_a["kn-IN"][:-1]}
    with pytest.raises(ValueError, match="Mask length mismatch"):
        evaluate_p0_claim_bar(
            eval_by_lang, short_a, acc_90, evidence_tag=EvidenceTag.HELD_OUT_EVAL, screening_by_lang=screening_by_lang
        )

    # Missing request_id (incomplete provenance) on HELD_OUT_EVAL rejected.
    bad_prov = {k: list(v) for k, v in eval_by_lang.items()}
    bad_prov["kn-IN"][0] = _empirical_record("test-kn-IN-0000", "kn-IN", 0.92, correct=False, partition="test", request_id="")
    with pytest.raises(ValueError, match="request_id"):
        evaluate_p0_claim_bar(
            bad_prov, acc_a, acc_90, evidence_tag=EvidenceTag.HELD_OUT_EVAL, screening_by_lang=screening_by_lang
        )

    # Missing partition tag (None) on HELD_OUT_EVAL rejected.
    no_part = {k: list(v) for k, v in eval_by_lang.items()}
    no_part["kn-IN"][0] = _empirical_record("test-kn-IN-0000", "kn-IN", 0.92, correct=False, partition=None)
    with pytest.raises(ValueError, match="partition"):
        evaluate_p0_claim_bar(
            no_part, acc_a, acc_90, evidence_tag=EvidenceTag.HELD_OUT_EVAL, screening_by_lang=screening_by_lang
        )

    # Placeholder dataset_version / invalid protocol_manifest_sha256 rejected.
    with pytest.raises(ValueError, match="placeholder"):
        evaluate_p0_claim_bar(
            eval_by_lang,
            acc_a,
            acc_90,
            evidence_tag=EvidenceTag.HELD_OUT_EVAL,
            screening_by_lang=screening_by_lang,
            dataset_version="1.1-uncollected-offline",
        )
    with pytest.raises(ValueError, match="64-character"):
        evaluate_p0_claim_bar(
            eval_by_lang,
            acc_a,
            acc_90,
            evidence_tag=EvidenceTag.HELD_OUT_EVAL,
            screening_by_lang=screening_by_lang,
            protocol_manifest_sha256="not-a-valid-sha256",
        )

    # Tampered screening upper_bound via object.__setattr__ caught by recomputation!
    tampered_scr = screening_by_lang["kn-IN"]
    object.__setattr__(tampered_scr, "upper_bound", 0.001)
    verif = verify_selective_risk_screening(tampered_scr, expected_language="kn-IN")
    assert verif.verified is False
    assert "SCREENING_UPPER_BOUND_TAMPERED" in verif.failure_reasons


# =============================================================================
# F4: Mandatory independent cal-B CP screening conjunct & wording separation
# =============================================================================

def test_f4_exact_clopper_pearson_boundaries_hardcoded():
    # Hard-coded exact one-sided Clopper-Pearson upper bounds (delta = 0.05, Beta(k+1, m-k).ppf(0.95))
    assert math.isclose(clopper_pearson_upper_bound(1, 100, 0.05), 0.046560, abs_tol=1e-5)
    assert clopper_pearson_upper_bound(1, 100, 0.05) <= 0.05
    assert math.isclose(clopper_pearson_upper_bound(2, 100, 0.05), 0.061619, abs_tol=1e-5)
    assert clopper_pearson_upper_bound(2, 100, 0.05) > 0.05
    assert math.isclose(clopper_pearson_upper_bound(0, 60, 0.05), 0.048703, abs_tol=1e-5)
    assert clopper_pearson_upper_bound(0, 60, 0.05) <= 0.05
    assert math.isclose(clopper_pearson_upper_bound(0, 50, 0.05), 0.058155, abs_tol=1e-5)
    assert clopper_pearson_upper_bound(0, 50, 0.05) > 0.05
    assert clopper_pearson_upper_bound(0, 0, 0.05) == 1.0


def test_f4_missing_or_failed_screening_blocks_claim_even_with_favorable_held_out():
    eval_by_lang, acc_a, acc_90, _, _, _ = _build_valid_claim_fixture()

    # Case 1: No screening supplied at all -> recovery-only, claim_supported=False!
    rep_none = evaluate_p0_claim_bar(
        eval_by_lang, acc_a, acc_90, evidence_tag=EvidenceTag.HELD_OUT_EVAL
    )
    assert rep_none.claim_supported is False
    assert rep_none.status == "RECOVERY_ONLY_SCREENING_NOT_PASSED"
    assert rep_none.qualifying_count == 0
    assert rep_none.recovery_only_languages == ("kn-IN", "ta-IN", "hi-IN")
    assert "Recovery-only" in rep_none.claim_wording
    assert "UNCERTIFIED" in rep_none.claim_wording
    assert "claim bar MET" not in rep_none.claim_wording

    # Case 2: Only 1 Indic language passes cal-B CP screening (k=1/100); other 2 fail (k=2/100 -> U=0.0615 > 0.05).
    eval_2, acc_a2, acc_902, scr_partial, _, _ = _build_valid_claim_fixture(
        cal_b_errors_by_lang={"kn-IN": 1, "ta-IN": 2, "hi-IN": 3}
    )
    rep_one = evaluate_p0_claim_bar(
        eval_2, acc_a2, acc_902, evidence_tag=EvidenceTag.HELD_OUT_EVAL, screening_by_lang=scr_partial
    )
    assert rep_one.claim_supported is False
    assert tuple(k for k, v in rep_one.per_indic_language.items() if v.diagnostic_pass) == ("kn-IN",)
    assert rep_one.qualifying_count == 0
    assert rep_one.status == "RECOVERY_ONLY_SCREENING_NOT_PASSED"

    # Case 3: Disjoint conjuncts — kn-IN & ta-IN pass screening, ta-IN & hi-IN pass recovery/Wilson.
    # Only ta-IN satisfies BOTH -> qualifying_count == 1 -> claim_supported=False!
    eval_3, acc_a3, acc_903, scr_3, _, _ = _build_valid_claim_fixture(
        cal_b_errors_by_lang={"kn-IN": 1, "ta-IN": 1, "hi-IN": 3},
        recovery_langs={"ta-IN", "hi-IN"},
    )
    rep_disjoint = evaluate_p0_claim_bar(
        eval_3, acc_a3, acc_903, evidence_tag=EvidenceTag.HELD_OUT_EVAL, screening_by_lang=scr_3
    )
    assert tuple(k for k, v in rep_disjoint.per_indic_language.items() if v.diagnostic_pass) == ("ta-IN",)
    assert rep_disjoint.qualifying_count == 0
    assert rep_disjoint.claim_supported is False

    # Case 4: Relaxed screening delta=0.10 (> frozen 0.05) rejected even when U(0, 50, 0.10) = 0.0450 <= 0.05!
    eval_4, acc_a4, acc_904, scr_relaxed, _, _ = _build_valid_claim_fixture(
        n_cal_b=50, cal_b_errors_by_lang={"kn-IN": 0, "ta-IN": 0, "hi-IN": 0}, delta=0.10
    )
    rep_relaxed = evaluate_p0_claim_bar(
        eval_4, acc_a4, acc_904, evidence_tag=EvidenceTag.HELD_OUT_EVAL, screening_by_lang=scr_relaxed
    )
    assert rep_relaxed.claim_supported is False
    assert all("INVALID_SCREENING_DELTA" in c.screening_failure_reasons for c in rep_relaxed.per_indic_language.values())


def test_f4_valid_two_indic_languages_with_cal_b_screening_passes_and_separates_wording():
    eval_by_lang, acc_a, acc_90, screening_by_lang, cal_b_by_lang, cal_a_ids = _build_valid_claim_fixture(
        cal_b_errors_by_lang={"kn-IN": 1, "ta-IN": 1, "hi-IN": 4},
        recovery_langs={"kn-IN", "ta-IN", "hi-IN"},
    )
    rep = evaluate_p0_claim_bar(
        eval_by_lang,
        acc_a,
        acc_90,
        evidence_tag=EvidenceTag.HELD_OUT_EVAL,
        screening_by_lang=screening_by_lang,
        cal_b_records_by_lang=cal_b_by_lang,
        cal_a_record_ids_by_lang=cal_a_ids,
        expected_taxonomy_id="massive-1.1-intents-60-sim4",
        expected_model_id="sarvam-prism",
        expected_prompt_sha256=VALID_PROMPT_SHA,
        dataset_version="massive-1.1",
        protocol_manifest_sha256=VALID_SHA,
    )
    # The old four-option fixture supplies only cal-A IDs. Its two diagnostic
    # passes cannot establish a P0 claim. Full replay is tested in test_p0_science.py.
    assert not rep.claim_supported and not rep.evidence_verified
    assert rep.evidence_blocker == "MISSING_FROZEN_PLAN"
    assert rep.qualifying_count == 0
    assert tuple(k for k, v in rep.per_indic_language.items() if v.diagnostic_pass) == ("kn-IN", "ta-IN")
    assert "UNCERTIFIED" in rep.claim_wording

    # format_selective_risk_claim separates passed empirical CP vs failed/synthetic CP.
    wilson_pass = evaluate_held_out_test_criterion(eval_by_lang["kn-IN"], acc_a["kn-IN"])
    assert wilson_pass.passed is True
    ok_text = format_selective_risk_claim(screening_by_lang["kn-IN"], wilson_pass)
    assert "Thresholds certified at <= 5.0%" in ok_text
    fail_text = format_selective_risk_claim(screening_by_lang["hi-IN"], wilson_pass)
    assert "Uncertified" in fail_text and "NOT a 5% certification" in fail_text
    assert "Thresholds certified" not in fail_text


# =============================================================================
# F6: APS primary default everywhere; LAC explicit comparator only
# =============================================================================

def test_f6_aps_is_primary_default_across_all_conformal_apis():
    assert DEFAULT_CONFORMAL_METHOD == "aps"
    assert COMPARATOR_CONFORMAL_METHOD == "lac"
    assert inspect.signature(nonconformity_scores).parameters["method"].default == "aps"
    assert inspect.signature(construct_prediction_set_from_quantile).parameters["method"].default == "aps"
    assert inspect.signature(MondrianConformalCalibrator.__init__).parameters["method"].default == "aps"
    assert inspect.signature(MondrianConformalCalibrator.fit).parameters["method"].default == "aps"
    assert inspect.signature(RawMondrianConformalBaseline.__init__).parameters["method"].default == "aps"
    assert inspect.signature(TemperatureScaledMondrianConformalBaseline.__init__).parameters["method"].default == "aps"

    raw_b = RawMondrianConformalBaseline()
    cts_b = TemperatureScaledMondrianConformalBaseline()
    assert raw_b.method == "aps"
    assert cts_b.method == "aps"


def test_f6_default_aps_math_deterministic_ties_and_explicit_lac_comparator():
    p = {"c1": 0.5, "c2": 0.3, "c3": 0.2}

    # Default (no method arg) MUST compute inclusive-cumulative Romano et al. (2020) APS scores.
    default_scores = nonconformity_scores(p)
    assert math.isclose(default_scores["c1"], 0.5, abs_tol=1e-12)
    assert math.isclose(default_scores["c2"], 0.8, abs_tol=1e-12)
    assert math.isclose(default_scores["c3"], 1.0, abs_tol=1e-12)

    # Explicit LAC comparator differs cleanly (1 - p(y)).
    lac_scores = nonconformity_scores(p, method="lac")
    assert math.isclose(lac_scores["c1"], 0.5, abs_tol=1e-12)
    assert math.isclose(lac_scores["c2"], 0.7, abs_tol=1e-12)
    assert math.isclose(lac_scores["c3"], 0.8, abs_tol=1e-12)

    # Default prediction set uses APS (non-empty ("c1",) at q=0.30), while explicit LAC gives empty ().
    p_flat = {"c1": 0.4, "c2": 0.35, "c3": 0.25}
    assert construct_prediction_set_from_quantile(p_flat, 0.30) == ("c1",)
    assert construct_prediction_set_from_quantile(p_flat, 0.30, method="lac") == ()

    # Deterministic tie-breaking independent of dictionary insertion order.
    p_tie_1 = {"z_opt": 0.5, "a_opt": 0.5}
    p_tie_2 = {"a_opt": 0.5, "z_opt": 0.5}
    assert nonconformity_scores(p_tie_1) == nonconformity_scores(p_tie_2) == {"a_opt": 0.5, "z_opt": 1.0}
    assert construct_prediction_set_from_quantile(p_tie_1, 0.50) == ("a_opt",)
    assert construct_prediction_set_from_quantile(p_tie_2, 0.50) == ("a_opt",)

    # Finite-sample quantile rank ceil((n+1)(1-alpha)) preserved exactly.
    q9, ok9, k9 = finite_sample_conformal_quantile([i / 10.0 for i in range(1, 10)], alpha=0.10)
    assert ok9 is True and k9 == 9 and math.isclose(q9 or 0.0, 0.9, abs_tol=1e-12)
    q19, ok19, k19 = finite_sample_conformal_quantile([i / 20.0 for i in range(1, 20)], alpha=0.10)
    assert ok19 is True and k19 == 18 and math.isclose(q19 or 0.0, 0.9, abs_tol=1e-12)

    # End-to-end MondrianConformalCalibrator & Baseline default to APS.
    ds = generate_synthetic_multilingual_dataset(
        seed=20261226, n_cal_a_per_lang=20, n_cal_b_per_lang=20, n_test_per_lang=20, languages=("kn-IN",)
    )
    cal = MondrianConformalCalibrator.fit(ds.cal_a)
    assert cal.method == "aps"
    assert cal.models["kn-IN"].method == "aps"
    assert cal.predict_set(ds.test[0]).method == "aps"

    out_raw = RawMondrianConformalBaseline().fit_and_evaluate(
        ds.cal_a + ds.cal_b, ds.test, evidence_tag=EvidenceTag.SYNTHETIC
    )
    assert "APS" in out_raw.method_name
    assert out_raw.conformal_calibrator is not None and out_raw.conformal_calibrator.method == "aps"

    out_cts = TemperatureScaledMondrianConformalBaseline().fit_and_evaluate(
        ds.cal_a, ds.cal_b, ds.test, evidence_tag=EvidenceTag.SYNTHETIC
    )
    assert "APS" in out_cts.method_name
    assert out_cts.conformal_calibrator is not None and out_cts.conformal_calibrator.method == "aps"
