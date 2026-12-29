"""Viveka offline workflow checks, using only synthetic inputs."""
import copy
import pytest

from conformaindic.web_adapter import dispatch_api
from conformaindic.data.app_examples import get_curated_fixture_examples

ROOT = "/api/v2/"


def post(route, **payload):
    return dispatch_api("POST", ROOT + route, payload)


@pytest.mark.parametrize("payload", [
    {"fixture_id": "ta-IN-default-01", "text": "unrelated message"},
    {"fixture_id": "hi-IN-default-01"},
    {"scenario_id": "transfer-ta", "text": "unrelated message"},
    {"scenario_id": "transfer-ta", "fixture_id": "ta-IN-default-01"},
    {"scenario_id": "transfer-ta", "locale": "hi-IN"},
    {"locale": "fr-FR", "text": "unrelated message"},
    {"scenario_id": "transfer-ta", "allow_live": True},
    {"text": True},
])
def test_never_substitute_or_mix_evidence(payload):
    code, result = post("playground/analyze", **{"locale": "ta-IN", **payload})
    assert code in (400, 409) or result["status"] == "UNAVAILABLE"
    assert not result.get("receipt") and not result.get("candidates")
    assert result.get("raw_top_probability") is None


@pytest.mark.parametrize("locale", ["ta-IN", "kn-IN", "hi-IN", "en-US"])
def test_fixture_clarification_preserves_review(locale):
    fixture = get_curated_fixture_examples(locale)[1]
    status, result = post("playground/analyze", locale=locale, text=fixture.utterance)
    assert status == 200
    assert result["backend_decision"] == "REVIEW" and result["primary_decision"] == "Clarify"
    assert result["clarification_options"] and not result["can_execute_external_action"]
    selector = {"locale": locale, "fixture_id": fixture.fixture_id}
    payload = {**selector, "analysis_sha256": result["receipt"]["sha256"],
               "choice_id": result["clarification_options"][0]["id"], "confirmed": True}
    status, resolved = post("playground/clarify", **payload)
    assert status == 200 and resolved["status"] == "RESOLVED"
    assert resolved["backend_decision"] == "REVIEW" and not resolved["can_execute_external_action"]
    assert resolved["receipt"]["sha256"] != result["receipt"]["sha256"]
    assert post("receipt/verify", receipt=resolved["receipt"])[1]["valid"]
    assert post("playground/clarify", **{**payload, "confirmed": False})[0] == 409
    assert post("playground/clarify", **{**payload, "analysis_sha256": "0"*64})[0] == 409
    assert post("playground/clarify", **{**payload, "choice_id": "unlisted"})[0] == 400


def test_synthetic_receipt_replay_and_tamper():
    _, result = post("playground/analyze", locale="ta-IN", scenario_id="transfer-ta")
    assert result["provenance"] == "SYNTHETIC_DEMONSTRATION"
    assert result["primary_decision"] == "Clarify"
    _, resolved = post("playground/clarify", locale="ta-IN", scenario_id="transfer-ta",
                       analysis_sha256=result["receipt"]["sha256"], confirmed=True, choice_id="unsure")
    assert resolved["primary_decision"] == "Escalate" and resolved["backend_decision"] is None
    assert not resolved["human_reviewer_contacted"] and not resolved["external_action_taken"]
    invalid = copy.deepcopy(resolved["receipt"])
    invalid["body"]["can_execute_external_action"] = True
    from conformaindic.governance.integrity import sha256_canonical
    invalid["sha256"] = sha256_canonical(invalid["body"])
    assert post("receipt/verify", receipt=invalid)[0] == 400


def test_voice_sample_only():
    for lang in ("ta-IN", "kn-IN", "hi-IN", "en-US"):
        status, preview = post("voice/transcribe", locale=lang, sample_id="transfer")
        assert status == 200 and preview["is_live"] is False
        assert preview["transcript"] and not preview["audio_received"]
        assert preview["requires_confirmation"] and preview["clarification_question"]
        request = {"locale": lang, "sample_id": "transfer", "transcript_sha256": preview["transcript_sha256"],
                   "choice_id": "unsure", "confirmed": True}
        assert post("voice/respond", **{**request, "confirmed": False})[0] == 409
        assert post("voice/respond", **{**request, "transcript_sha256": "a"*64})[0] == 409
        status, answer = post("voice/respond", **request)
        assert status == 200 and answer["response_text"] and answer["audio"] is None
        assert not answer["external_action_taken"] and not answer["is_live"]
    status, response = post("voice/transcribe", locale="ta-IN", audio_base64="c2FtcGxl")
    assert status == 200 and response["status"] == "UNAVAILABLE" and response["transcript"] is None


def test_story_requires_choice_before_consequence():
    status, state = dispatch_api("GET", ROOT+"stories/transfer")
    assert status == 200 and state["scene"] == 1
    for scene in range(2, 6):
        status, state = post("stories/transfer/step", state=state, action="next")
        assert status == 200 and state["scene"] == scene
        assert state["duration_seconds"] > 0 and state["narration_track"] is None
        assert all(state["captions"][code] for code in ("en-US", "ta-IN"))
    assert post("stories/transfer/step", state=state, action="next")[0] == 409
    for choice in ("Accept", "Clarify", "Escalate"):
        status, outcome = post("stories/transfer/step", state=state, action="choose", choice=choice)
        assert status == 200 and outcome["scene"] == 6
        assert outcome["choice"] == choice and outcome["consequence"]
        assert not outcome["external_action_taken"] and outcome["is_empirical"] is False
        assert outcome["reliability_explanation"] and outcome["next_scene"] is None
    assert post("stories/transfer/step", state={**state, "scene": 6}, action="next")[0] == 409


@pytest.mark.parametrize("path,field", [("threshold", "threshold"), ("temperature", "temperature"),
                                            ("conformal", "target_coverage")])
def test_lab_rejects_boolean_parameters(path, field):
    assert post("lab/"+path, **{field: True})[0] == 400


def test_lab_does_not_fall_back_to_unrelated_data():
    assert post("lab/policies", scenario_key="unlisted")[0] == 400
    assert post("lab/policies", scenario_key="transfer", locale="fr-FR")[0] == 400


def test_history_lifecycle_collapses_to_newest_confirmation():
    selector = {"locale": "ta-IN", "scenario_id": "transfer-ta"}
    _, original = post("playground/analyze", **selector)
    inputs = {**selector, "analysis_sha256": original["receipt"]["sha256"], "confirmed": True}
    _, resolved = post("playground/clarify", **inputs, choice_id="not_debited")
    receipts = [resolved["receipt"], original["receipt"], resolved["receipt"]]
    status, saved = post("history/restore", receipts=receipts)
    assert status == 200 and len(saved["entries"]) == 1
    assert saved["entries"][0]["stage"] == "clarified"
    assert post("history/restore", receipts=receipts * 7)[0] == 400
    assert post("history/restore", receipts=[{"body": {}}])[0] == 400


def test_all_33_fixtures_replay_and_match_catalog():
    _, catalog = dispatch_api("GET", ROOT + "scenarios")
    assert len(catalog["backend_fixtures"]) == 33
    for ex in catalog["backend_fixtures"]:
        status, result = post("playground/analyze", locale=ex["language_code"], fixture_id=ex["fixture_id"])
        assert status == 200 and result["input_text"] == ex["input_text"]
        assert result["backend_decision"] == "REVIEW" and not result["is_certified_accept"]
        assert post("receipt/verify", receipt=result["receipt"])[1]["valid"]
        assert not result["external_action_taken"]


def test_partial_threshold_bin_accounting_is_exact():
    _, result = post("lab/threshold", locale="ta-IN", threshold=0.913)
    assert sum(b["accepted_count"] for b in result["bins"]) == result["accepted_count"]
    assert sum(b["count"] for b in result["bins"]) == result["total_items"]
    assert post("lab/temperature", temperature=1e-300)[0] == 400
