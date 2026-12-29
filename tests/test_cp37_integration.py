"""Additional offline boundary checks against the merged React adapter."""
import pytest

from conformaindic import web_adapter as web
from conformaindic.data.app_examples import get_curated_fixture_examples


@pytest.mark.parametrize("body", [b'{"x":1e999}', b'{"x":"\\ud800"}', b'{"x":' + b'[' * 6000 + b']' * 6000 + b'}'], ids=["overflow", "surrogate", "depth"])
def test_invalid_json_values(body):
    with pytest.raises(web.AdapterRequestError):
        web.parse_strict_json_bytes(body)


@pytest.mark.parametrize("args", [
    {"input_pathway": "voice_fixture"},
    {"input_pathway": "document_fixture"},
    {"input_pathway": "document_injection_fixture"},
    {"fixture_id": "ta-IN-default-01", "allow_live": True},
    {"fixture_id": "ta-IN-default-01", "uploaded_doc_bytes": "synthetic"},
    {"fixture_id": "ta-IN-default-01", "text_input": get_curated_fixture_examples("ta-IN")[1].utterance},
])
def test_evaluate_rejects_missing_confirmation_or_inconsistent_input(args):
    status, result = web.dispatch_api("POST", "/api/evaluate", {"language_code": "ta-IN", **args})
    expected = 409 if args.get("input_pathway") else 400
    assert status == expected and result["ok"] is False
    assert not result.get("decision") and not result.get("receipt")


def test_clear_example_does_not_accept_unrequested_clarification():
    _, result = web.dispatch_api("POST", "/api/evaluate", {
        "language_code": "ta-IN", "fixture_id": "ta-IN-high-ptop-03",
    })
    assert not result["clarification"]["recommended"]
    status, reply = web.dispatch_api("POST", "/api/clarify", {
        "language_code": "ta-IN", "fixture_id": result["fixture_id"],
        "selected_choice_key": result["clarification"]["options"][0]["key"],
        "original_text": result["original_text"], "original_receipt_sha256": result["receipt"]["sha256"],
    })
    assert status == 400 and not reply.get("sha256")


def test_source_pathway_is_part_of_receipt_identity():
    identities = set()
    for pathway in ("voice_fixture", "document_fixture", "document_injection_fixture"):
        status, result = web.dispatch_api("POST", "/api/evaluate", {
            "input_pathway": pathway, "language_code": "ta-IN",
            "speech_confirmed": True, "document_confirmed": True,
        })
        assert status == 200 and result["status"] == "EVALUATED"
        assert not result["decision"]["is_certified_accept"]
        assert not result["decision"]["can_execute_external_action"]
        assert not result["external_actions_enabled"]
        identities.add(result["receipt"]["sha256"])
    assert len(identities) == 3


def test_spoofed_fixture_never_replaces_a_sample():
    _, result = web.dispatch_api("POST", "/api/evaluate", {
        "language_code": "ta-IN", "fixture_id": "ta-IN-ambiguous-02",
        "input_pathway": "voice_fixture", "speech_confirmed": True,
    })
    assert not result.get("receipt")
    assert not result.get("decision")
    assert result.get("status") == "UNAVAILABLE" or result.get("error_code") == "INVALID_INPUT"
