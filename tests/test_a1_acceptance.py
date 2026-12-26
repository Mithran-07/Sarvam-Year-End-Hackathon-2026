"""Explicit A1 acceptance tests A1-1 through A1-7 against verified pilot schema.

Required by `21 — Approval Record (2026-12-26)`.
"""

from __future__ import annotations

import copy
import json
import math
from pathlib import Path

import pytest

from conformaindic.data.taxonomy import (
    MASSIVE_60_INTENTS,
    TAXONOMY_ID_INTENTS_60,
    TAXONOMY_ID_SCENARIOS_18,
    get_taxonomy_sha256,
)
from conformaindic.governance import (
    DecisionOutcome,
    LanguagePolicyContract,
    StatisticalDecisionContract,
    build_frozen_p0_protocol_manifest,
    decide,
    sha256_canonical,
)
from conformaindic.science import (
    ProbabilityValidationError,
    ResponseProvenance,
    clopper_pearson_upper_bound,
    expected_rescaled_confidence,
    validate_pilot_response_to_record,
    validate_probability_record,
)


from p0_fixtures import approved, complete


def _valid_60_intent_pilot_response(
    *,
    winner: str = "alarm_set",
    p_top: float = 0.94,
    runner_up: str = "alarm_query",
    p_second: float = 0.03,
) -> dict:
    rest = [o for o in MASSIVE_60_INTENTS if o not in (winner, runner_up)]
    each = (1.0 - p_top - p_second) / len(rest)
    probs = {o: each for o in MASSIVE_60_INTENTS}
    probs[winner] = p_top
    probs[runner_up] = p_second
    total = math.fsum(probs.values())
    probs = {k: v / total for k, v in probs.items()}
    conf = expected_rescaled_confidence(probs[winner], 60)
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
        "usage": {"input_tokens": 942, "output_tokens": 0},
    }


def _make_p0_contract(*, screening_status: str = "SCREENING_PASSED", m: int = 100, k: int = 0, evidence_tag: str = "HELD_OUT_EVAL"):
    tax_sha = get_taxonomy_sha256(TAXONOMY_ID_INTENTS_60)
    prompt_sha = sha256_canonical({"question_id": "intent", "taxonomy_id": TAXONOMY_ID_INTENTS_60})
    manifest = build_frozen_p0_protocol_manifest(
        prompt_sha256=prompt_sha,
        taxonomy_sha256=tax_sha,
        calibration_version="p0-cal-v1",
    )
    ub = clopper_pearson_upper_bound(k, m, 0.0125)
    screen_ids_sha = sha256_canonical([f"cal-b-kn-{i:04d}" for i in range(m)]) if m > 0 else None
    cal_sha = sha256_canonical(
        {
            "calibration_version": "p0-cal-v1",
            "taxonomy_id": TAXONOMY_ID_INTENTS_60,
            "kn-IN": {"m": m, "k": k, "delta": 0.0125, "screening_record_ids_sha256": screen_ids_sha},
        }
    )
    contract = StatisticalDecisionContract(
        contract_version="sdc-p0-v1",
        protocol_manifest_sha256=sha256_canonical(manifest.to_dict()),
        model_id="sarvam-prism",
        prompt_sha256=prompt_sha,
        taxonomy_id=TAXONOMY_ID_INTENTS_60,
        taxonomy_sha256=tax_sha,
        dataset_version="1.1",
        algorithm_version=manifest.algorithm_version,
        calibration_version="p0-cal-v1",
        calibration_sha256=cal_sha,
        created_utc="2026-12-26T00:00:00+00:00",
        expires_utc="2026-12-30T00:00:00+00:00",
        risk_target=0.05,
        conformal_alpha=0.10,
        conformal_method="aps",
        simultaneous_fwer=0.05,
        language_policies={
            "kn-IN": LanguagePolicyContract(
                language="kn-IN",
                tier="primary_benchmark",
                threshold=0.85,
                screening_status=screening_status,  # type: ignore[arg-type]
                screening_upper_bound=ub,
                screening_delta=0.0125,
                screening_accepted_count=m,
                screening_error_count=k,
                conformal_quantile=0.25,
                conformal_n_cal=250,
                conformal_sufficient=True,
                temperature=None,
                evidence_tag=evidence_tag,
                screening_record_ids_sha256=screen_ids_sha,
            ),
        },
    )
    return manifest, contract, prompt_sha


def test_a1_1_valid_60_intent_pilot_response_to_record():
    raw = _valid_60_intent_pilot_response(winner="alarm_set", p_top=0.94)
    rec = validate_pilot_response_to_record(
        raw,
        record_id="pilot-kn-001",
        language="kn-IN",
        taxonomy_id=TAXONOMY_ID_INTENTS_60,
        question_id="intent",
        source_kind="held_out_eval",
        request_id="req-pilot-001",
    )
    assert rec.num_options == 60
    assert rec.top_label == "alarm_set"
    assert math.isclose(rec.top_probability, 0.94, abs_tol=1e-6)
    assert rec.rescaled_confidence is not None
    assert rec.top_probability != rec.rescaled_confidence
    assert rec.provenance.raw_response_sha256 is not None and len(rec.provenance.raw_response_sha256) == 64
    assert rec.provenance.input_tokens == 942
    assert rec.provenance.output_tokens == 0
    assert rec.provenance.request_id == "req-pilot-001"


@pytest.mark.parametrize(
    "mutator",
    [
        lambda r: {**r, "model": "wrong-model"},
        lambda r: {**r, "answers": {"intent": {**r["answers"]["intent"], "type": "noul"}}},
        lambda r: {
            **r,
            "answers": {
                "intent": {
                    **r["answers"]["intent"],
                    "probabilities": {k: v for i, (k, v) in enumerate(r["answers"]["intent"]["probabilities"].items()) if i > 0},
                }
            },
        },
        lambda r: {
            **r,
            "answers": {
                "intent": {
                    **r["answers"]["intent"],
                    "probabilities": {**r["answers"]["intent"]["probabilities"], "alarm_set": True},
                }
            },
        },
        lambda r: {
            **r,
            "answers": {
                "intent": {
                    **r["answers"]["intent"],
                    "probabilities": {**r["answers"]["intent"]["probabilities"], "alarm_set": float("nan")},
                }
            },
        },
        lambda r: {
            **r,
            "answers": {
                "intent": {
                    **r["answers"]["intent"],
                    "probabilities": {**r["answers"]["intent"]["probabilities"], "alarm_set": float("inf")},
                }
            },
        },
        lambda r: {
            **r,
            "answers": {
                "intent": {
                    **r["answers"]["intent"],
                    "probabilities": {**r["answers"]["intent"]["probabilities"], "alarm_set": -0.01},
                }
            },
        },
        lambda r: {
            **r,
            "answers": {
                "intent": {
                    **r["answers"]["intent"],
                    "choice": "weather_query",
                }
            },
        },
        lambda r: {**r, "usage": {"input_tokens": 942, "output_tokens": 5}},
        lambda r: {**r, "usage": {"input_tokens": 0, "output_tokens": 0}},
    ],
)
def test_a1_2_rejects_malformed_pilot_responses(mutator):
    bad = mutator(copy.deepcopy(_valid_60_intent_pilot_response()))
    with pytest.raises(ProbabilityValidationError):
        validate_pilot_response_to_record(
            bad,
            record_id="pilot-bad",
            language="kn-IN",
            taxonomy_id=TAXONOMY_ID_INTENTS_60,
            question_id="intent",
        )


def test_a1_3_separates_raw_p_top_from_rescaled_confidence():
    raw = _valid_60_intent_pilot_response(winner="alarm_set", p_top=0.80)
    # Passing raw p_top as confidence (when K=60, expected conf = (0.80 - 1/60)/(59/60) = 0.7966)
    raw_bad = _valid_60_intent_pilot_response(winner="alarm_set", p_top=0.50)
    # At p_top=0.50, expected conf = 0.4915, diff=0.0085; use p_top=0.20 where conf=0.1864 (diff=0.0136 > 1e-2)
    raw_bad["answers"]["intent"]["confidence"] = raw_bad["answers"]["intent"]["probabilities"]["alarm_set"]
    raw_conf_wrong = _valid_60_intent_pilot_response(winner="alarm_set", p_top=0.20)
    raw_conf_wrong["answers"]["intent"]["confidence"] = raw_conf_wrong["answers"]["intent"]["probabilities"]["alarm_set"]
    with pytest.raises(ProbabilityValidationError, match="confidence"):
        validate_pilot_response_to_record(
            raw_conf_wrong,
            record_id="pilot-conf-mismatch",
            language="kn-IN",
            taxonomy_id=TAXONOMY_ID_INTENTS_60,
            question_id="intent",
        )
    rec = validate_pilot_response_to_record(
        raw, record_id="ok", language="kn-IN", taxonomy_id=TAXONOMY_ID_INTENTS_60, question_id="intent"
    )
    assert rec.top_probability > rec.rescaled_confidence  # type: ignore[operator]




def _replayed_decision_inputs(approved):
    from dataclasses import replace
    from conformaindic.science import P0Calibration, MondrianConformalCalibrator

    _, contract, _ = _make_p0_contract()
    a, b = approved["cal_a_records_by_lang"], approved["cal_b_records_by_lang"]
    plan = approved["frozen_plan"]
    screens = approved["screening_by_lang"]
    calibration = P0Calibration(plan, a, b, screens)
    screen = screens["kn-IN"]
    model = MondrianConformalCalibrator.fit(a["kn-IN"] + b["kn-IN"]).models["kn-IN"]
    policy = replace(contract.language_policies["kn-IN"], threshold=screen.threshold,
                     screening_delta=screen.delta, screening_accepted_count=screen.accepted_count,
                     screening_upper_bound=screen.upper_bound, screening_record_ids_sha256=screen.screen_record_ids_sha256,
                     conformal_quantile=model.quantile, conformal_n_cal=model.n_cal)
    contract = replace(contract, prompt_sha256=plan.prompt_sha256,
                       protocol_manifest_sha256=plan.protocol_manifest_sha256,
                       language_policies={"kn-IN": policy})
    rec = approved["eval_records_by_lang"]["kn-IN"][0]
    return rec, contract, dict(now_utc="2026-12-26T12:00:00+00:00", p0_calibration=calibration,
                               expected_taxonomy_sha256=contract.taxonomy_sha256,
                               expected_prompt_sha256=plan.prompt_sha256,
                               expected_protocol_manifest_sha256=plan.protocol_manifest_sha256)


def test_a1_4_pure_deterministic_decide_is_repeatable(approved):
    rec, contract, kwargs = _replayed_decision_inputs(approved)
    assert not decide(rec, contract, now_utc=kwargs["now_utc"]).is_certified_accept
    from dataclasses import replace
    policy = replace(contract.language_policies["kn-IN"], threshold=.76)
    different = replace(contract, language_policies={"kn-IN": policy})
    assert not decide(rec, different, **kwargs).is_certified_accept
    d1 = decide(rec, contract, **kwargs)
    d2 = decide(rec, contract, **kwargs)
    assert d1.to_dict() == d2.to_dict()
    assert d1.outcome == DecisionOutcome.ACCEPT


def test_a1_5_default_escalate_blocks_uncertified_accept():
    manifest, contract, prompt_sha = _make_p0_contract()
    now = "2026-12-26T12:00:00+00:00"
    raw = _valid_60_intent_pilot_response(p_top=0.95)

    # Synthetic/offline source cannot certify ACCEPT
    syn_rec = validate_pilot_response_to_record(
        raw, record_id="syn", language="kn-IN", source_kind="synthetic", prompt_sha256=prompt_sha
    )
    assert decide(syn_rec, contract, now_utc=now).outcome == DecisionOutcome.REVIEW

    # Unscreened / NOT_CERTIFIED contract cannot ACCEPT
    _m2, unscreened, _p2 = _make_p0_contract(screening_status="NOT_CERTIFIED", m=0, k=0)
    live_rec = validate_pilot_response_to_record(
        raw, record_id="live", language="kn-IN", source_kind="held_out_eval", prompt_sha256=prompt_sha
    )
    assert decide(live_rec, unscreened, now_utc=now).outcome == DecisionOutcome.REVIEW

    # Language outside frozen P0 (e.g. te-IN) automatically triggers UNSUPPORTED_LANGUAGE -> REVIEW
    te_rec = validate_pilot_response_to_record(
        raw, record_id="te", language="te-IN", source_kind="held_out_eval", prompt_sha256=prompt_sha
    )
    te_dec = decide(te_rec, contract, now_utc=now)
    assert te_dec.outcome == DecisionOutcome.REVIEW
    assert "UNSUPPORTED_LANGUAGE" in te_dec.reason_codes

    # Stale contract -> REVIEW
    assert decide(live_rec, contract, now_utc="2027-02-01T00:00:00+00:00").outcome == DecisionOutcome.REVIEW

    # Missing record -> ABSTAIN
    assert decide(None, contract, now_utc=now).outcome == DecisionOutcome.ABSTAIN


def test_a1_6_accept_never_authorizes_external_execution(approved):
    rec, contract, kwargs = _replayed_decision_inputs(approved)
    res = decide(rec, contract, **kwargs)
    assert res.outcome == DecisionOutcome.ACCEPT
    assert res.is_certified_accept is True
    assert res.execution_authorization.can_execute_external_action is False
    assert res.execution_authorization.requires_external_policy_gate is True


def test_a1_7_day1_live_kannada_record_validates_and_escalates():
    raw_path = Path(__file__).resolve().parents[1] / "results" / "live_day1_raw_sanitized.json"
    if not raw_path.is_file():
        pytest.skip("Gitignored Day 1 live cache not present in this checkout.")
    payload = json.loads(raw_path.read_text(encoding="utf-8"))
    rec = validate_pilot_response_to_record(
        payload["body"],
        record_id="demo-kn-01",
        language="kn-IN",
        taxonomy_id=TAXONOMY_ID_SCENARIOS_18,
        question_id="scenario",
        source_kind="cached_live",
        request_id=payload.get("request_id_header"),
        timestamp_utc=payload.get("utc_timestamp"),
        latency_s=float(payload.get("latency_s", 0.0)),
    )
    assert rec.top_label == "alarm"
    assert rec.num_options == 18
    assert rec.provenance.input_tokens == 403
    assert rec.provenance.output_tokens == 0
    assert rec.provenance.raw_response_sha256 is not None

    # Under frozen P0 60-intent contract, 18-scenario record MUST escalate safely.
    _manifest, contract, _prompt_sha = _make_p0_contract()
    res = decide(rec, contract, now_utc="2026-12-26T12:00:00+00:00")
    assert res.outcome == DecisionOutcome.REVIEW
    assert "TAXONOMY_ID_MISMATCH" in res.reason_codes
    assert res.is_certified_accept is False
