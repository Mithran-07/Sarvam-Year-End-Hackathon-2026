import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pilot import (
    INTENTS,
    MAX_CALLS,
    MAX_CREDITS,
    MODEL,
    QUESTION_ID,
    SMOKE,
    build_payload,
    check_vector,
    parse_probabilities,
)


def _valid_pilot_response():
    probs = {k: 1.0 / 60.0 for k in INTENTS}
    return {
        "model": MODEL,
        "answers": {
            QUESTION_ID: {
                "type": "choice",
                "choice": INTENTS[0],
                "confidence": 0.0,
                "probabilities": probs,
            }
        },
        "usage": {"input_tokens": 310, "output_tokens": 0},
    }


def test_caps():
    assert MAX_CALLS == 48
    assert MAX_CREDITS == 5


def test_plan_size_under_cap():
    plan = 0
    for utts in SMOKE.values():
        for i, _ in enumerate(utts):
            plan += 1 + (2 if i < 2 else 0)
    assert plan == 36
    assert plan <= MAX_CALLS


def test_good_vector_passes():
    assert check_vector({k: 1 / 60 for k in INTENTS}) == []


def test_bad_sum_fails():
    probs = {k: 1 / 60 for k in INTENTS}
    probs[INTENTS[0]] = 0.5
    assert check_vector(probs)


def test_missing_option_fails():
    probs = {k: 1 / 59 for k in INTENTS[:-1]}
    assert check_vector(probs)


def test_repaired_build_payload_matches_systemone_schema():
    payload = build_payload("Where is my refund?")
    assert payload["model"] == "sarvam-prism"
    assert payload["state"] == "Where is my refund?"
    assert isinstance(payload["questions"], dict)
    assert QUESTION_ID in payload["questions"]
    q = payload["questions"][QUESTION_ID]
    assert q["type"] == "choice"
    assert "options" not in q
    assert isinstance(q["criteria"], dict)
    assert set(q["criteria"].keys()) == set(INTENTS)
    assert len(q["criteria"]) == 60


def test_parse_probabilities_valid_response():
    resp = _valid_pilot_response()
    probs = parse_probabilities(resp)
    assert set(probs.keys()) == set(INTENTS)
    assert check_vector(probs) == []


def test_parse_probabilities_rejects_malformed_responses():
    bad_model = _valid_pilot_response()
    bad_model["model"] = "wrong-model"
    with pytest.raises(ValueError):
        parse_probabilities(bad_model)

    bad_type = _valid_pilot_response()
    bad_type["answers"][QUESTION_ID]["type"] = "noul"
    with pytest.raises(ValueError):
        parse_probabilities(bad_type)

    bad_winner = _valid_pilot_response()
    bad_winner["answers"][QUESTION_ID]["probabilities"][INTENTS[0]] = 0.0
    bad_winner["answers"][QUESTION_ID]["probabilities"][INTENTS[1]] = 0.5
    with pytest.raises(ValueError):
        parse_probabilities(bad_winner)

    bool_prob = _valid_pilot_response()
    bool_prob["answers"][QUESTION_ID]["probabilities"][INTENTS[0]] = True
    with pytest.raises(ValueError):
        parse_probabilities(bool_prob)

    nan_prob = _valid_pilot_response()
    nan_prob["answers"][QUESTION_ID]["probabilities"][INTENTS[0]] = float("nan")
    with pytest.raises(ValueError):
        parse_probabilities(nan_prob)

    nonzero_out = _valid_pilot_response()
    nonzero_out["usage"]["output_tokens"] = 1
    with pytest.raises(ValueError):
        parse_probabilities(nonzero_out)


def test_check_vector_rejects_bool_and_nan():
    probs = {k: 1 / 60 for k in INTENTS}
    probs[INTENTS[0]] = True
    assert check_vector(probs)

    probs_nan = {k: 1 / 60 for k in INTENTS}
    probs_nan[INTENTS[0]] = float("nan")
    assert check_vector(probs_nan)
