"""Offline protocol fixtures. Only these tests simulate approval of a frozen plan."""

from dataclasses import replace
import math

import pytest

from conformaindic.science import p0_evidence
from conformaindic.science.baselines import RawMondrianConformalBaseline, TemperatureScaledMondrianConformalBaseline
from conformaindic.science.metrics import paired_bootstrap_ci
from conformaindic.science.p0_evidence import PRIMARY_LOCALES, INDIC_FAMILY
from conformaindic.science.p0_protocol import evaluate_p0_claim_bar
from conformaindic.science.probability import validate_probability_record
from conformaindic.science.selective_risk import screen_threshold_on_risk_partition
from test_a1_acceptance import _make_p0_contract

from p0_fixtures import LABELS, approved, complete


def test_unapproved_policy_blocks_complete_evidence(complete):
    result = evaluate_p0_claim_bar(**complete)
    assert not result.claim_supported
    assert result.evidence_blocker == "UNAPPROVED_SAMPLE_POLICY"


def test_exact_recovery_and_same_two_languages(approved):
    result = evaluate_p0_claim_bar(**approved)
    assert result.claim_supported and result.evidence_verified
    assert result.qualifying_languages == ("kn-IN", "ta-IN")
    assert result.status == "CLAIM_BAR_MET"
    check = result.per_indic_language["kn-IN"]
    assert check.coverage_recovery_pp == .10
    assert check.ci_lower_pp > .05
    assert check.ci_lower_pp < check.descriptive_ci_95[0]
    assert check.ci_upper_pp > check.descriptive_ci_95[1]
    assert check.screening_result.upper_bound == pytest.approx(1 - (.05 / 3) ** (1 / 500))
    assert result.per_indic_language["hi-IN"].recovery_bar_met
    assert not result.per_indic_language["hi-IN"].qualifies


def test_three_qualify_with_complete_evidence(approved):
    b = dict(approved["cal_b_records_by_lang"])
    b["hi-IN"] = [replace(r, probabilities=approved["cal_b_records_by_lang"]["kn-IN"][i].probabilities,
                          top_label=LABELS[0]) for i, r in enumerate(b["hi-IN"])]
    screens = dict(approved["screening_by_lang"])
    screens["hi-IN"] = screen_threshold_on_risk_partition(
        b["hi-IN"], threshold=.75, delta=.05 / 3, policy_record_ids=screens["hi-IN"].policy_record_ids
    )
    report = evaluate_p0_claim_bar(**{**approved, "cal_b_records_by_lang": b, "screening_by_lang": screens})
    assert report.claim_supported and report.qualifying_languages == INDIC_FAMILY


def test_just_below_ten_points_fails(approved):
    rows = dict(approved["eval_records_by_lang"])
    rows["kn-IN"] = list(rows["kn-IN"])
    rows["kn-IN"][700] = replace(rows["kn-IN"][700], probabilities=rows["kn-IN"][0].probabilities,
                                top_probability=rows["kn-IN"][0].top_probability)
    baseline = dict(approved["baseline_90_accepted_by_lang"])
    baseline["kn-IN"] = [r.top_probability >= .9 for r in rows["kn-IN"]]
    result = evaluate_p0_claim_bar(**{**approved, "eval_records_by_lang": rows,
                                      "baseline_90_accepted_by_lang": baseline})
    assert result.per_indic_language["kn-IN"].coverage_recovery_pp == .099
    assert result.qualifying_languages == ("ta-IN",) and not result.claim_supported


def test_strict_ci_boundary(approved, monkeypatch):
    monkeypatch.setattr("conformaindic.science.p0_protocol.paired_bootstrap_ci",
                        lambda *a, **kw: {"ci_lower": .05, "ci_upper": .15})
    result = evaluate_p0_claim_bar(**approved)
    assert result.qualifying_count == 0 and not result.claim_supported


def test_row_permutation(approved):
    shuffled = dict(approved)
    for key in ("cal_a_records_by_lang", "cal_b_records_by_lang", "eval_records_by_lang",
                "method_a_accepted_by_lang", "baseline_90_accepted_by_lang"):
        shuffled[key] = {lang: rows[::-1] for lang, rows in approved[key].items()}
    assert evaluate_p0_claim_bar(**shuffled).to_dict() == evaluate_p0_claim_bar(**approved).to_dict()


def test_group_bootstrap_preserves_whole_clusters():
    result = paired_bootstrap_ci([1, 1, 0, 0], [0] * 4, groups=["a", "a", "b", "b"])
    assert (result["ci_lower"], result["ci_upper"]) == (0, 1)
    with pytest.raises(ValueError):
        paired_bootstrap_ci([1, 0], [0])


@pytest.mark.parametrize("key", ["cal_a_records_by_lang", "cal_b_records_by_lang", "screening_by_lang", "frozen_plan"])
def test_required_evidence(approved, key):
    report = evaluate_p0_claim_bar(**{**approved, key: None})
    assert not report.claim_supported and not report.evidence_verified


@pytest.mark.parametrize("field", ["model_id", "prompt_sha256", "dataset_version", "protocol_manifest_sha256",
                                   "p0_plan_sha256", "request_id", "gold_label", "record_id"])
def test_inconsistent_calibration(approved, field):
    b = dict(approved["cal_b_records_by_lang"])
    b["ta-IN"] = list(b["ta-IN"])
    row = b["ta-IN"][0]
    if field in ("model_id", "prompt_sha256", "request_id"):
        row = replace(row, provenance=replace(row.provenance, **{field: "wrong" if field != "request_id" else b["ta-IN"][1].provenance.request_id}))
    elif field in ("gold_label", "record_id"):
        row = replace(row, **{field: LABELS[1] if field == "gold_label" else "0"})
    else:
        row = replace(row, extra_metadata={**row.extra_metadata, field: "wrong"})
    b["ta-IN"][0] = row
    result = evaluate_p0_claim_bar(**{**approved, "cal_b_records_by_lang": b})
    assert not result.claim_supported and result.evidence_blocker.startswith("EVIDENCE_REPLAY_FAILED")


def test_replay_rejects_changed_threshold_and_delta(approved):
    for delta, cutoff in ((.05, .75), (.05 / 3, .76)):
        screens = dict(approved["screening_by_lang"])
        screens["kn-IN"] = screen_threshold_on_risk_partition(
            approved["cal_b_records_by_lang"]["kn-IN"], threshold=cutoff, delta=delta,
            policy_record_ids=screens["kn-IN"].policy_record_ids,
        )
        assert not evaluate_p0_claim_bar(**{**approved, "screening_by_lang": screens}).claim_supported


def test_wrong_error_mask_and_denominator(approved):
    errors = {lang: [False] * 1000 for lang in PRIMARY_LOCALES}
    errors["kn-IN"][0] = True
    with pytest.raises(ValueError, match="Error mask"):
        evaluate_p0_claim_bar(**approved, error_masks_by_lang=errors)
    masks = dict(approved["method_a_accepted_by_lang"])
    masks["kn-IN"] = masks["kn-IN"][:-1]
    with pytest.raises(ValueError, match="Mask length"):
        evaluate_p0_claim_bar(**{**approved, "method_a_accepted_by_lang": masks})


def test_joint_family_uses_quarter_alpha(approved):
    complete = approved
    a, b = complete["cal_a_records_by_lang"], complete["cal_b_records_by_lang"]
    screens = {l: screen_threshold_on_risk_partition(
        b[l], threshold=.75, delta=.0125, policy_record_ids=[r.record_id for r in a[l]]
    ) for l in PRIMARY_LOCALES}
    results = p0_evidence.replay_p0_evidence(complete["frozen_plan"], a, b,
                                             complete["eval_records_by_lang"], screens, joint_four=True)
    assert all(s.delta == .0125 for s in results.values())
    assert results["en-US"].upper_bound == pytest.approx(1 - .0125 ** (1 / 500))
    joint = p0_evidence.P0Calibration(complete["frozen_plan"], a, b, screens, joint_four=True)
    assert not p0_evidence.joint_screening_supported(joint)
    b = dict(b)
    b["hi-IN"] = [replace(row, probabilities=other.probabilities, top_label=other.top_label)
                  for row, other in zip(b["hi-IN"], b["kn-IN"])]
    screens["hi-IN"] = screen_threshold_on_risk_partition(
        b["hi-IN"], threshold=.75, delta=.0125, policy_record_ids=[r.record_id for r in a["hi-IN"]]
    )
    assert p0_evidence.joint_screening_supported(replace(joint, cal_b=b))


@pytest.mark.parametrize("change", [
    {"top_label": LABELS[1]}, {"top_probability": .9}, {"sum_residual": .2},
    {"expected_options": LABELS[:-1]}, {"expected_options": LABELS[:-1] + (LABELS[0],)},
])
def test_direct_record_validation(complete, change):
    with pytest.raises(ValueError):
        replace(complete["eval_records_by_lang"]["kn-IN"][0], **change)


def test_canonical_label_set_ties_and_tolerance(complete):
    r = complete["eval_records_by_lang"]["kn-IN"][0]
    with pytest.raises(ValueError):
        replace(r, probabilities={**r.probabilities, LABELS[0]: math.nan})
    with pytest.raises(ValueError):
        replace(r, probabilities={**r.probabilities, "extra": 0.0})
    args = dict(record_id="9", language="kn-IN", taxonomy_id=r.taxonomy_id,
                expected_options=LABELS, probabilities={k: 1 / 60 for k in LABELS}, provenance=r.provenance)
    assert validate_probability_record(**args).top_label == min(LABELS)
    with pytest.raises(ValueError):
        validate_probability_record(**args, reported_winner=LABELS[1])
    with pytest.raises(ValueError):
        validate_probability_record(**args, sum_tolerance=.1)


@pytest.mark.parametrize("options", [{"method": "lac"}, {"alpha": .2}])
def test_primary_conformal_enforced(options):
    for cls in (RawMondrianConformalBaseline, TemperatureScaledMondrianConformalBaseline):
        with pytest.raises(ValueError):
            cls(**options, secondary=False)
        assert cls(**options, secondary=True).secondary
        assert cls(method="lac").secondary
    _, contract, _ = _make_p0_contract()
    with pytest.raises(ValueError):
        replace(contract, **{"conformal_" + k: v for k, v in options.items()})


def test_count_boundary_and_row_order_on_500_items():
    from test_cp8_statistical_adversarial import _build_valid_claim_fixture, _empirical_record
    from conformaindic.science.metrics import EvidenceTag

    rows, a, b, screens, _, _ = _build_valid_claim_fixture(languages=("kn-IN", "ta-IN"))
    for lang in rows:
        rows[lang] = [_empirical_record(f"test-{lang}-{i:03d}", lang, .95 if i < 200 else .8 if i < 250 else .5)
                      for i in range(500)]
        a[lang] = [r.top_probability >= .75 for r in rows[lang]]
        b[lang] = [r.top_probability >= .90 for r in rows[lang]]
    result = evaluate_p0_claim_bar(rows, a, b, evidence_tag=EvidenceTag.HELD_OUT_EVAL,
                                   indic_languages=tuple(rows), screening_by_lang=screens)
    assert all(v.recovery_bar_met and v.coverage_recovery_pp == .10 for v in result.per_indic_language.values())
    assert not result.claim_supported


def test_plan_rejects_cross_partition_duplicate_group(complete):
    plan = complete["frozen_plan"]
    item = replace(plan.cal_a[0], duplicate_group=plan.test[0].duplicate_group)
    with pytest.raises(ValueError, match="crosses partitions"):
        replace(plan, cal_a=(item, *plan.cal_a[1:])).validate()


def test_partial_family_and_incorrect_english_mask(approved):
    assert not evaluate_p0_claim_bar(**approved, indic_languages=("kn-IN", "ta-IN")).claim_supported
    masks = dict(approved["baseline_90_accepted_by_lang"])
    masks["en-US"] = [False] * 1000
    assert not evaluate_p0_claim_bar(**{**approved, "baseline_90_accepted_by_lang": masks}).claim_supported


def test_summary_only_cannot_certify_p0(complete):
    from conformaindic.science.p0_protocol import format_selective_risk_claim
    assert "Uncertified" in format_selective_risk_claim(complete["screening_by_lang"]["kn-IN"])


def test_primary_fit_and_serialized_record_validation(complete):
    from conformaindic.science.conformal import MondrianConformalCalibrator
    from conformaindic.science.probability import ProbabilityRecord

    rows = complete["cal_a_records_by_lang"]["kn-IN"]
    for options in ({"alpha": .2}, {"method": "lac"}):
        with pytest.raises(ValueError, match="Primary"):
            MondrianConformalCalibrator.fit(rows, **options)
    with pytest.raises(ValueError, match="calibration"):
        MondrianConformalCalibrator.fit(complete["eval_records_by_lang"]["kn-IN"])
    raw = rows[0].to_dict()
    with pytest.raises(ValueError):
        ProbabilityRecord.from_dict({**raw, "top_probability": .99})
    with pytest.raises(ValueError):
        ProbabilityRecord.from_dict({**raw, "raw_probability_sum": .9, "sum_residual": .1})
