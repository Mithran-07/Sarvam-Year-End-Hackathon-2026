"""CP15 reviewed integration & candidate FrozenP0Plan tests.

All tests are strictly offline, make zero live API calls, and verify fail-closed
behavior while `p0_evidence.APPROVED_PLAN_SHA256` remains `None`.
"""

from __future__ import annotations

import json
import re
from dataclasses import replace
from pathlib import Path

import pytest

from conformaindic.app_service import (
    REASON_CODE_EXPLANATIONS,
    build_default_artifact_bundle,
    build_prompt_spec,
    run_synthetic_evaluation_dashboard,
)
from conformaindic.data import (
    APP_LANGUAGES,
    EXPLORATORY_LANGUAGE_CODES,
    INTENT_60_INSTRUCTIONS,
    INTENT_60_QUESTION_ID,
    PRIMARY_LANGUAGE_CODES,
    TAXONOMY_ID_INTENTS_60,
    build_candidate_frozen_p0_plan,
    build_candidate_frozen_p0_plan_artifact,
    get_taxonomy_criteria,
    get_taxonomy_sha256,
)
from conformaindic.governance import (
    ArtifactBundle,
    DecisionOutcome,
    LanguagePolicyContract,
    StoredVerdictRecord,
    StatisticalDecisionContract,
    build_artifact_bundle,
    build_frozen_p0_protocol_manifest,
    decide,
    sha256_canonical,
    verify_artifact_bundle,
)
from p0_fixtures import complete  # noqa: F401
from conformaindic.science import (
    EvidenceTag,
    FrozenP0Plan,
    MondrianConformalCalibrator,
    P0Calibration,
    ParallelItem,
    RawMondrianConformalBaseline,
    ResponseProvenance,
    evaluate_p0_claim_bar,
    p0_evidence,
    validate_probability_record,
)
from conformaindic.science.selective_risk import screen_threshold_on_risk_partition

REPO_ROOT = Path(__file__).resolve().parents[1]
LOCAL_MASSIVE_DIR = REPO_ROOT / "data" / "massive-1.1"
OPTION3_MANIFEST_PATH = REPO_ROOT / "results" / "massive_1_1_option3_manifest.json"
CANDIDATE_PLAN_PATH = REPO_ROOT / "results" / "candidate_frozen_p0_plan.json"
LABELS_60 = tuple(get_taxonomy_criteria(TAXONOMY_ID_INTENTS_60))


def _load_plan_from_artifact(data: dict) -> FrozenP0Plan:
    def _items(part: str) -> tuple[ParallelItem, ...]:
        return tuple(
            ParallelItem(
                record_id=entry["record_id"],
                gold_label=entry["gold_label"],
                duplicate_group=entry["duplicate_group"],
            )
            for entry in data["plan_items"][part]
        )

    return FrozenP0Plan(
        prompt_sha256=data["prompt_sha256"],
        protocol_manifest_sha256=data["protocol_manifest_sha256"],
        cal_a=_items("cal_a"),
        cal_b=_items("cal_b"),
        test=_items("test"),
        min_cal_b_accepted=data["proposed_sample_policy"]["min_cal_b_accepted"],
        min_test_accepted=data["proposed_sample_policy"]["min_test_accepted"],
        dataset_version=data["dataset_version"],
        model_id=data["model_id"],
    )


def _make_approved_p0_contract_and_calibration(complete_fixture: dict):
    a = complete_fixture["cal_a_records_by_lang"]
    b = complete_fixture["cal_b_records_by_lang"]
    plan = complete_fixture["frozen_plan"]
    screens = complete_fixture["screening_by_lang"]
    calibration = P0Calibration(plan, a, b, screens)
    screen = screens["kn-IN"]
    model = MondrianConformalCalibrator.fit(a["kn-IN"] + b["kn-IN"]).models["kn-IN"]
    tax_sha = get_taxonomy_sha256(TAXONOMY_ID_INTENTS_60)
    manifest = build_frozen_p0_protocol_manifest(
        prompt_sha256=plan.prompt_sha256,
        taxonomy_sha256=tax_sha,
        dataset_version="1.1",
        calibration_version="cp15-cal-v1",
    )
    policy = LanguagePolicyContract(
        language="kn-IN",
        tier="primary_benchmark",
        threshold=screen.threshold,
        screening_status="SCREENING_PASSED",
        screening_upper_bound=screen.upper_bound,
        screening_delta=screen.delta,
        screening_accepted_count=screen.accepted_count,
        screening_error_count=screen.error_count,
        screening_record_ids_sha256=screen.screen_record_ids_sha256,
        conformal_quantile=model.quantile,
        conformal_n_cal=model.n_cal,
        conformal_sufficient=True,
        temperature=None,
        evidence_tag=EvidenceTag.HELD_OUT_EVAL.value,
    )
    contract = StatisticalDecisionContract(
        contract_version="sdc-p0-v1",
        protocol_manifest_sha256=plan.protocol_manifest_sha256,
        model_id=plan.model_id,
        prompt_sha256=plan.prompt_sha256,
        taxonomy_id=TAXONOMY_ID_INTENTS_60,
        taxonomy_sha256=tax_sha,
        dataset_version=plan.dataset_version,
        algorithm_version="conformaindic-science-0.2.0",
        calibration_version="cp15-cal-v1",
        calibration_sha256=sha256_canonical({"calibration_version": "cp15-cal-v1"}),
        created_utc="2026-12-26T00:00:00+00:00",
        expires_utc="2027-01-26T00:00:00+00:00",
        risk_target=0.05,
        conformal_alpha=0.10,
        conformal_method="aps",
        simultaneous_fwer=0.05,
        language_policies={"kn-IN": policy},
    )
    rec = complete_fixture["eval_records_by_lang"]["kn-IN"][0]
    return manifest, contract, calibration, rec


def test_approved_plan_sha256_remains_none():
    assert p0_evidence.APPROVED_PLAN_SHA256 is None


def test_candidate_plan_artifact_utterance_free_and_validates_round_trip():
    assert CANDIDATE_PLAN_PATH.is_file()
    raw_text = CANDIDATE_PLAN_PATH.read_text(encoding="utf-8")
    data = json.loads(raw_text)

    assert data["status"] == "CANDIDATE_UNAPPROVED"
    assert data["approved_plan_sha256"] is None
    assert data["empirical_certification_enabled"] is False
    assert data["utterance_free"] is True
    assert '"utt"' not in raw_text
    assert data["proposed_sample_policy"]["min_cal_b_accepted"] == 363
    assert data["proposed_sample_policy"]["min_cal_b_accepted_indic_only_alternative"] == 353
    assert data["proposed_sample_policy"]["min_test_accepted"] == 750
    assert data["proposed_sample_policy"]["status"] == "CANDIDATE_UNAPPROVED_PENDING_OWNER_REVIEW"

    # Round-trip into FrozenP0Plan & exact digest verification.
    plan = _load_plan_from_artifact(data)
    plan.validate()
    assert plan.digest() == data["candidate_plan_digest"]
    assert plan.digest() != p0_evidence.APPROVED_PLAN_SHA256

    # Canonical decimal IDs, sorted order, disjoint IDs & duplicate groups across partitions.
    all_ids: set[str] = set()
    id_to_part: dict[str, str] = {}
    group_to_part: dict[str, str] = {}
    for part, expected_len in (("cal_a", 500), ("cal_b", 500), ("test", 1000)):
        items = getattr(plan, part)
        assert len(items) == expected_len
        rec_ids = [it.record_id for it in items]
        assert rec_ids == sorted(rec_ids)
        for it in items:
            assert re.fullmatch(r"0|[1-9][0-9]*", it.record_id)
            assert it.gold_label in LABELS_60
            assert it.duplicate_group.startswith("grp-")
            assert it.record_id not in all_ids
            all_ids.add(it.record_id)
            id_to_part[it.record_id] = part
            prev_part = group_to_part.setdefault(it.duplicate_group, part)
            assert prev_part == part

    assert len(all_ids) == 2000
    assert data["statistics"]["cross_partition_groups"] == 0
    assert data["statistics"]["option3_manifest_sha256"] == json.loads(
        OPTION3_MANIFEST_PATH.read_text(encoding="utf-8")
    )["manifest_sha256"]


def test_candidate_plan_reproduces_from_local_massive_option3():
    if not LOCAL_MASSIVE_DIR.is_dir():
        pytest.skip("Local MASSIVE 1.1 directory absent in standalone extract.")

    artifact_data = json.loads(CANDIDATE_PLAN_PATH.read_text(encoding="utf-8"))
    rebuilt_plan = build_candidate_frozen_p0_plan(
        LOCAL_MASSIVE_DIR,
        option3_manifest_path=OPTION3_MANIFEST_PATH,
    )
    assert rebuilt_plan.digest() == artifact_data["candidate_plan_digest"]
    rebuilt_artifact = build_candidate_frozen_p0_plan_artifact(
        LOCAL_MASSIVE_DIR,
        option3_manifest_path=OPTION3_MANIFEST_PATH,
    )
    assert rebuilt_artifact == artifact_data


def test_prompt_spec_60_intent_aligned_with_pilot():
    spec = build_prompt_spec(TAXONOMY_ID_INTENTS_60)
    assert spec["question_id"] == INTENT_60_QUESTION_ID
    assert spec["instructions"] == INTENT_60_INSTRUCTIONS
    artifact_data = json.loads(CANDIDATE_PLAN_PATH.read_text(encoding="utf-8"))
    assert sha256_canonical(spec) == artifact_data["prompt_sha256"]
    assert "P0_CALIBRATION_REPLAY_REQUIRED" in REASON_CODE_EXPLANATIONS


def test_certified_p0_decide_blocked_without_calibration_or_approved_plan(complete, monkeypatch):
    manifest, contract, calibration, rec = _make_approved_p0_contract_and_calibration(complete)
    kwargs = dict(
        now_utc="2026-12-26T12:00:00+00:00",
        expected_taxonomy_sha256=contract.taxonomy_sha256,
        expected_prompt_sha256=contract.prompt_sha256,
        expected_protocol_manifest_sha256=contract.protocol_manifest_sha256,
    )

    # 1. With APPROVED_PLAN_SHA256 = None, even passing full P0Calibration MUST block.
    assert p0_evidence.APPROVED_PLAN_SHA256 is None
    blocked_unapproved = decide(rec, contract, p0_calibration=calibration, **kwargs)
    assert blocked_unapproved.outcome == DecisionOutcome.REVIEW
    assert blocked_unapproved.is_certified_accept is False
    assert "P0_CALIBRATION_REPLAY_REQUIRED" in blocked_unapproved.reason_codes
    assert blocked_unapproved.execution_authorization.can_execute_external_action is False

    # 2. Even if plan digest is pinned to a DIFFERENT hash, decide() MUST block.
    monkeypatch.setattr(p0_evidence, "APPROVED_PLAN_SHA256", "f" * 64)
    blocked_mismatch = decide(rec, contract, p0_calibration=calibration, **kwargs)
    assert blocked_mismatch.outcome == DecisionOutcome.REVIEW
    assert blocked_mismatch.is_certified_accept is False
    assert "P0_CALIBRATION_REPLAY_REQUIRED" in blocked_mismatch.reason_codes

    # 3. Even if plan digest matches APPROVED_PLAN_SHA256, omitting p0_calibration MUST block.
    monkeypatch.setattr(p0_evidence, "APPROVED_PLAN_SHA256", complete["frozen_plan"].digest())
    blocked_no_cal = decide(rec, contract, **kwargs)
    assert blocked_no_cal.outcome == DecisionOutcome.REVIEW
    assert blocked_no_cal.is_certified_accept is False
    assert "P0_CALIBRATION_REPLAY_REQUIRED" in blocked_no_cal.reason_codes

    # 4. Positive control: matching digest + full P0Calibration permits routing-only ACCEPT.
    accepted = decide(rec, contract, p0_calibration=calibration, **kwargs)
    assert accepted.outcome == DecisionOutcome.ACCEPT
    assert accepted.is_certified_accept is True
    assert accepted.execution_authorization.can_execute_external_action is False


def test_verify_artifact_bundle_blocks_certified_p0_verdict_without_replay(complete, monkeypatch):
    _, contract, calibration, rec = _make_approved_p0_contract_and_calibration(complete)
    plan = complete["frozen_plan"]
    # Simulate an exported certified P0 verdict produced when APPROVED_PLAN_SHA256 matched.
    monkeypatch.setattr(p0_evidence, "APPROVED_PLAN_SHA256", plan.digest())
    certified_verdict = decide(
        rec,
        contract,
        now_utc="2026-12-26T12:00:00+00:00",
        expected_taxonomy_sha256=contract.taxonomy_sha256,
        expected_prompt_sha256=plan.prompt_sha256,
        expected_protocol_manifest_sha256=plan.protocol_manifest_sha256,
        p0_calibration=calibration,
    )
    assert certified_verdict.is_certified_accept is True

    prompt_obj = {
        "question_id": INTENT_60_QUESTION_ID,
        "instructions": INTENT_60_INSTRUCTIONS,
        "criteria": get_taxonomy_criteria(TAXONOMY_ID_INTENTS_60),
    }
    tax_obj = {"taxonomy_id": TAXONOMY_ID_INTENTS_60, "criteria": get_taxonomy_criteria(TAXONOMY_ID_INTENTS_60)}
    manifest_obj = build_frozen_p0_protocol_manifest(
        prompt_sha256=sha256_canonical(prompt_obj),
        taxonomy_sha256=sha256_canonical(tax_obj),
        dataset_version="1.1",
        calibration_version="cp15-cal-v1",
    )
    cal_art = {
        "model_id": "sarvam-prism",
        "taxonomy_id": TAXONOMY_ID_INTENTS_60,
        "dataset_version": "1.1",
        "calibration_version": "cp15-cal-v1",
        "languages": {
            "kn-IN": {
                "tier": contract.language_policies["kn-IN"].tier,
                "threshold": contract.language_policies["kn-IN"].threshold,
                "screening_status": contract.language_policies["kn-IN"].screening_status,
                "screening_upper_bound": contract.language_policies["kn-IN"].screening_upper_bound,
                "screening_delta": contract.language_policies["kn-IN"].screening_delta,
                "screening_accepted_count": contract.language_policies["kn-IN"].screening_accepted_count,
                "screening_error_count": contract.language_policies["kn-IN"].screening_error_count,
                "screening_record_ids_sha256": contract.language_policies["kn-IN"].screening_record_ids_sha256,
                "conformal_quantile": contract.language_policies["kn-IN"].conformal_quantile,
                "conformal_n_cal": contract.language_policies["kn-IN"].conformal_n_cal,
                "conformal_sufficient": contract.language_policies["kn-IN"].conformal_sufficient,
                "temperature": None,
                "evidence_tag": contract.language_policies["kn-IN"].evidence_tag,
            }
        },
    }
    bound_contract = replace(
        contract,
        prompt_sha256=sha256_canonical(prompt_obj),
        protocol_manifest_sha256=sha256_canonical(manifest_obj.to_dict()),
        calibration_sha256=sha256_canonical(cal_art),
    )
    bundle = build_artifact_bundle(
        manifest=manifest_obj,
        taxonomy=tax_obj,
        prompt=prompt_obj,
        calibration_artifact=cal_art,
        contract=bound_contract,
        stored_verdicts=[
            StoredVerdictRecord(
                record_dict=rec.to_dict(),
                stored_verdict=certified_verdict.to_dict(),
                evaluated_at_utc="2026-12-26T12:00:00+00:00",
            )
        ],
    )
    report = verify_artifact_bundle(bundle, now_utc="2026-12-26T12:00:00+00:00")
    assert report.passed is False
    assert report.verdicts_matched == 0
    assert "STORED_VERDICT_MISMATCH" in report.summary_codes


def test_p0_claim_bar_blocked_with_candidate_plan_while_unapproved(complete):
    rep = evaluate_p0_claim_bar(
        complete["eval_records_by_lang"],
        complete["method_a_accepted_by_lang"],
        complete["baseline_90_accepted_by_lang"],
        evidence_tag=EvidenceTag.HELD_OUT_EVAL,
        screening_by_lang=complete["screening_by_lang"],
        cal_a_records_by_lang=complete["cal_a_records_by_lang"],
        cal_b_records_by_lang=complete["cal_b_records_by_lang"],
        frozen_plan=complete["frozen_plan"],
    )
    assert rep.claim_supported is False
    assert rep.evidence_blocker == "UNAPPROVED_SAMPLE_POLICY"


def test_synthetic_dashboard_aps_primary_lac_secondary_and_all_11_languages():
    sim = run_synthetic_evaluation_dashboard()
    assert sim["p0_claim_report"]["claim_supported"] is False
    assert sim["p0_claim_report"]["evidence_blocker"] == "MISSING_FROZEN_PLAN"
    assert any("Secondary" in row["method_name"] and "LAC" in row["method_name"] for row in sim["baseline_rows"])
    assert any("APS" in row["method_name"] and "Secondary" not in row["method_name"] for row in sim["baseline_rows"])
    # Secondary LAC still permitted when explicitly requested; primary enforces APS/0.10.
    lac = RawMondrianConformalBaseline(alpha=0.10, method="lac")
    assert lac.secondary is True
    with pytest.raises(ValueError):
        RawMondrianConformalBaseline(alpha=0.05, method="aps", secondary=False)

    assert len(APP_LANGUAGES) == 11
    assert set(PRIMARY_LANGUAGE_CODES) == {"en-US", "kn-IN", "ta-IN", "hi-IN"}
    assert len(EXPLORATORY_LANGUAGE_CODES) == 7

    default_bundle, _, _ = build_default_artifact_bundle()
    assert verify_artifact_bundle(default_bundle, now_utc="2026-12-26T12:00:00+00:00").passed is True
