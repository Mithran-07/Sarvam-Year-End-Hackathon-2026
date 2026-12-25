"""Deterministic offline tests for entropy, uncertified baseline, and CLI demo."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from conformaindic.baseline import (
    BASELINE_LABEL,
    assess_preliminary_review,
    normalized_entropy,
    predictive_entropy,
    top_two_margin,
)
from conformaindic.demo import main as demo_main, run_demo
from conformaindic.scenarios import (
    DEMO_EXAMPLES,
    SCENARIO_CRITERIA,
    SCENARIO_QUESTION_ID,
)
from conformaindic.validation import validate_choice_response


def test_predictive_entropy_edge_and_known_values():
    one_hot = {"a": 1.0, "b": 0.0, "c": 0.0}
    assert predictive_entropy(one_hot) == 0.0
    assert normalized_entropy(one_hot) == 0.0
    assert top_two_margin(one_hot) == 1.0

    uniform_18 = {k: 1.0 / 18.0 for k in SCENARIO_CRITERIA}
    assert math.isclose(predictive_entropy(uniform_18), math.log(18.0), rel_tol=1e-9)
    assert math.isclose(normalized_entropy(uniform_18), 1.0, rel_tol=1e-9)
    assert math.isclose(top_two_margin(uniform_18), 0.0, abs_tol=1e-12)

    three_class = {"a": 0.7, "b": 0.2, "c": 0.1}
    expected = -(0.7 * math.log(0.7) + 0.2 * math.log(0.2) + 0.1 * math.log(0.1))
    assert math.isclose(predictive_entropy(three_class), expected, rel_tol=1e-9)
    assert math.isclose(top_two_margin(three_class), 0.5, rel_tol=1e-9)


def test_baseline_thresholds_on_top_probability_not_rescaled_confidence():
    options = list(SCENARIO_CRITERIA.keys())
    # K=18, p_top = 0.9000 -> rescaled confidence = (0.90 - 1/18) / (17/18) = 0.8941 < 0.90.
    probs = {opt: 0.10 / 17.0 for opt in options}
    probs["alarm"] = 0.90
    conf_18 = round((0.90 - (1.0 / 18.0)) / (1.0 - (1.0 / 18.0)), 4)
    assert conf_18 < 0.90

    resp = {
        "model": "sarvam-prism",
        "answers": {
            SCENARIO_QUESTION_ID: {
                "type": "choice",
                "choice": "alarm",
                "confidence": conf_18,
                "probabilities": probs,
            }
        },
        "usage": {"input_tokens": 200, "output_tokens": 0},
    }
    decision = validate_choice_response(
        resp, question_id=SCENARIO_QUESTION_ID, expected_options=options
    )
    assessment = assess_preliminary_review(decision, probability_threshold=0.90)
    assert assessment.label == BASELINE_LABEL
    assert assessment.certified is False
    assert assessment.top_probability >= 0.90
    assert assessment.separate_confidence_field < 0.90
    assert assessment.recommendation == "AUTO_ROUTE_CANDIDATE"


def test_demo_examples_cover_all_four_languages():
    locales = [ex.locale for ex in DEMO_EXAMPLES]
    assert locales == ["kn-IN", "ta-IN", "hi-IN", "en-US"]
    assert all(ex.qualitative_demo_only for ex in DEMO_EXAMPLES)
    assert len(SCENARIO_CRITERIA) == 18


def test_offline_demo_cli_and_json_output(tmp_path: Path, capsys):
    out_file = tmp_path / "demo_out.json"
    code = demo_main(["--mode", "offline-fixture", "--output", str(out_file)])
    assert code == 0

    stdout = capsys.readouterr().out
    assert "OFFLINE FIXTURE MODE" in stdout
    assert "UNCERTIFIED_PRELIMINARY_BASELINE" in stdout
    for locale in ("kn-IN", "ta-IN", "hi-IN", "en-US"):
        assert locale in stdout

    data = json.loads(out_file.read_text(encoding="utf-8"))
    assert data["api_calls_executed"] == 0
    assert data["credits_consumed"] == 0
    assert data["certified"] is False
    assert data["source"] == "OFFLINE_SYNTHETIC_FIXTURE_NOT_LIVE_API"
    recs = {r["locale"]: r["recommendation"] for r in data["results"]}
    assert recs["en-US"] == "AUTO_ROUTE_CANDIDATE"
    assert recs["kn-IN"] == "RECOMMEND_HUMAN_REVIEW"
    assert recs["ta-IN"] == "RECOMMEND_HUMAN_REVIEW"
    assert recs["hi-IN"] == "AUTO_ROUTE_CANDIDATE"


def test_live_demo_fails_closed_without_key(monkeypatch):
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    with pytest.raises(SystemExit) as exc:
        run_demo(
            mode="live",
            balance_before=100.0,
            confirm_manual_credit_check=True,
        )
    assert "SARVAM_API_KEY" in str(exc.value)


def test_live_demo_fails_closed_without_credit_enforcement(monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "sk-dummy-never-used")
    with pytest.raises(SystemExit) as exc1:
        run_demo(mode="live", balance_before=None, confirm_manual_credit_check=True)
    assert "balance-before" in str(exc1.value)

    with pytest.raises(SystemExit) as exc2:
        run_demo(mode="live", balance_before=100.0, confirm_manual_credit_check=False)
    assert "no programmatic credit-balance API" in str(exc2.value)
