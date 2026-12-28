"""CP32 offline tests. No live client, credentials or pilot ledger."""
from dataclasses import FrozenInstanceError, replace
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

import httpx
import pytest

from conformaindic.data.taxonomy import MASSIVE_60_INTENTS, TAXONOMY_ID_INTENTS_60
from conformaindic.governance.integrity import canonical_json_bytes
from conformaindic.integrations.prism import PrismDecisionAdapter
from conformaindic.private_demo import journal, prism_runner as runner
from conformaindic.private_demo.prism_preview import fixture, preview
from conformaindic.private_demo.prism_request import Manifest, MAX_WIRE_BYTES, sha, wire_bytes
from conformaindic.private_demo.prism_view import (
    ExecutionState, Interpretation, PrismDemoRequest, Provenance, select, unsupported,
)
from conformaindic.science.p0_evidence import APPROVED_PLAN_SHA256


@pytest.mark.parametrize("language,text", [
    ("kn-IN", "  ನಾಳೆ ಬೆಳಿಗ್ಗೆ ಎಂಟಕ್ಕೆ ಅಲಾರಂ ಇಡು  "),
    ("ta-IN", "நாளை மதியம் வானிலை எப்படி இருக்கும்?"),
    ("hi-IN", "मेरी अगली बैठक कब है?"),
    ("en-US", "Tell me about the train to Pune\nat noon."),
])
def test_unseen_text_exact_wire_and_approval(language, text):
    request = PrismDemoRequest(uuid4(), language, text)
    manifest = Manifest(request)
    wire = wire_bytes(request)
    assert len(wire) <= MAX_WIRE_BYTES
    body = json.loads(wire)
    assert body["state"] == text and body["model"] == "sarvam-prism"
    assert list(body["questions"]) == ["intent"]
    question = body["questions"]["intent"]
    assert question["type"] == "choice" and tuple(question["criteria"]) == MASSIVE_60_INTENTS
    assert len(question["criteria"]) == 60
    assert manifest.payload()["wire_sha256"] == sha(wire)
    assert manifest.payload()["input_sha256"] == sha(text.encode())
    assert manifest.digest != replace(manifest, request=replace(request, text=text + " ")).digest
    with pytest.raises(FrozenInstanceError):
        request.text = "changed"
    with pytest.raises(runner.ExecutionBlocked):
        runner.execute_private(manifest)


@pytest.mark.parametrize("value", ["", "   ", "x" * 501, "\0", "\ud800", None, 100])
def test_invalid_input(value):
    with pytest.raises(ValueError):
        PrismDemoRequest(uuid4(), "en-US", value)


def test_limits_and_scope(monkeypatch):
    request = PrismDemoRequest(uuid4(), "ta-IN", "க" * 500)
    assert len(wire_bytes(request)) <= MAX_WIRE_BYTES
    monkeypatch.setattr("conformaindic.private_demo.prism_request.MAX_WIRE_BYTES", 3000)
    with pytest.raises(ValueError, match="serialized"):
        Manifest(request)
    with pytest.raises(ValueError):
        PrismDemoRequest(uuid4(), "unsupported", "Text")
    view = unsupported(request)
    assert view.interpretation is Interpretation.UNSUPPORTED and view.probabilities is None


@pytest.mark.parametrize("kind", ["clear", "ambiguous"])
def test_offline_adapter_actually_invoked(kind, monkeypatch):
    manifest, data = fixture(kind)
    calls = []
    original = PrismDecisionAdapter.classify

    def observe(self, *args, **kwargs):
        calls.append((self.max_calls, self.allow_live, kwargs["taxonomy_id"], args[0]))
        return original(self, *args, **kwargs)

    monkeypatch.setattr(PrismDecisionAdapter, "classify", observe)
    view = runner._classify(manifest, mock_response=canonical_json_bytes(data))
    assert calls == [(1, False, TAXONOMY_ID_INTENTS_60, manifest.request.text)]
    assert view.provenance is Provenance.OFFLINE_FIXTURE
    assert view.receipt.response_sha256 == sha(canonical_json_bytes(data))
    assert view.receipt.input_sha256 == manifest.payload()["input_sha256"]
    assert view.decision.outcome == "REVIEW"
    assert not view.decision.certified and not view.decision.execution_allowed
    assert len(view.probabilities) == 60 and view.probabilities == preview(kind).probabilities
    assert view.clarification is None if kind == "clear" else view.clarification is not None


def test_selection_is_advisory():
    view = preview("ambiguous")
    assert view.interpretation is Interpretation.AMBIGUOUS
    for key in ("alarm_query", "alarm_set", "neither", "unresolved"):
        selected = select(view, key)
        assert selected.clarification.human_selection == key
        assert selected.decision == view.decision and selected.probabilities == view.probabilities
        assert selected.receipt is view.receipt and view.clarification.human_selection is None
    with pytest.raises(ValueError):
        select(view, "calendar_set")
    with pytest.raises(ValueError):
        select(preview("clear"), "neither")


def test_unseen_text_never_receives_fixture_evidence(session):
    manifest, binding, raw = session
    changed = replace(manifest, request=replace(manifest.request, text="New request"))
    with pytest.raises(runner.ExecutionBlocked):
        runner._attempt(changed, binding, mock_response=canonical_json_bytes(raw))
    assert len((binding.root / journal.JOURNAL).read_bytes().splitlines()) == 1


def test_irrelevant_leaders_not_offered():
    m, data = fixture("ambiguous")
    answer = data["answers"]["intent"]
    answer["probabilities"]["weather_query"], answer["probabilities"]["alarm_set"] = (
        answer["probabilities"]["alarm_set"], answer["probabilities"]["weather_query"])
    view = runner._classify(m, mock_response=canonical_json_bytes(data))
    assert view.interpretation is Interpretation.UNRESOLVED and view.clarification is None


@pytest.fixture
def session(tmp_path):
    manifest, raw = fixture("clear")
    manifest = replace(manifest, account_sha256=sha(b"test account"), operator_sha256=sha(b"operator"),
                       expires_utc=(datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat())
    root = tmp_path.resolve() / "account"
    root.mkdir(mode=0o700)
    return manifest, journal.provision_fixture(root, manifest), raw


def test_live_gate_before_client_and_journal(session, monkeypatch):
    manifest, binding, _ = session
    def fail(*args, **kwargs):
        pytest.fail("Live client construction attempted")
    monkeypatch.setattr(httpx, "HTTPTransport", fail)
    assert runner.APPROVED_CP32_MANIFEST_SHA256 is None and APPROVED_PLAN_SHA256 is None
    with pytest.raises(runner.ExecutionBlocked):
        runner.execute_private(manifest)
    monkeypatch.setattr(runner, "APPROVED_CP32_MANIFEST_SHA256", manifest.digest)
    with pytest.raises(runner.ExecutionBlocked):
        runner.execute_private(manifest)
    monkeypatch.setattr(runner, "APPROVED_PRIVATE_BINDING", binding)
    with pytest.raises(runner.ExecutionBlocked):
        runner.execute_private(replace(manifest, request=replace(manifest.request, text="other")))
    expired = replace(manifest, expires_utc="2000-01-01T00:00:00+00:00")
    monkeypatch.setattr(runner, "APPROVED_CP32_MANIFEST_SHA256", expired.digest)
    with pytest.raises(runner.ExecutionBlocked):
        runner.execute_private(expired)
    assert len((binding.root / journal.JOURNAL).read_bytes().splitlines()) == 1


@pytest.mark.parametrize("case", [
    "duplicate", "missing", "extra", "nan", "infinite", "boolean", "negative", "sum", "winner",
    "model", "question", "extra_answer", "confidence", "usage", "malformed", "oversize",
])
def test_bad_evidence_abstains_without_scores(session, case):
    manifest, binding, data = session
    answer = data["answers"]["intent"]
    values = answer["probabilities"]
    if case == "missing":
        del values["alarm_set"]
    elif case == "extra":
        values["unknown"] = 0
    elif case in ("nan", "infinite", "boolean", "negative", "sum"):
        values["alarm_set"] = {"nan": float("nan"), "infinite": float("inf"), "boolean": True,
                               "negative": -0.1, "sum": 0.002}[case]
    elif case == "winner":
        answer["choice"] = "alarm_set"
    elif case == "model":
        data["model"] = "wrong"
    elif case == "question":
        data["answers"] = {"other": answer}
    elif case == "extra_answer":
        data["answers"]["other"] = answer
    elif case == "confidence":
        answer["confidence"] = 0
    elif case == "usage":
        data["usage"]["output_tokens"] = 1
    raw = json.dumps(data).encode()
    if case == "duplicate":
        raw = raw.replace(b'"alarm_set":', b'"alarm_set": 0, "alarm_set":')
    elif case == "malformed":
        raw = b"invalid"
    elif case == "oversize":
        raw += b" " * 66000
    result = runner._attempt(manifest, binding, mock_response=raw)
    assert result.state is ExecutionState.FAILED and result.interpretation is Interpretation.INVALID
    assert result.decision.outcome == "ABSTAIN" and result.probabilities is None
    assert result.error.consumed and result.receipt is None


def test_durable_pre_send_and_replay(session, monkeypatch):
    manifest, binding, raw = session
    log = binding.root / journal.JOURNAL
    sent = []
    original = PrismDecisionAdapter.classify

    def trace(self, *args, **kwargs):
        sent.append(json.loads(log.read_bytes().splitlines()[-1]))
        return original(self, *args, **kwargs)

    monkeypatch.setattr(PrismDecisionAdapter, "classify", trace)
    for index in range(3):
        result = runner._attempt(manifest, binding, mock_response=canonical_json_bytes(raw))
        assert result.state is (ExecutionState.COMPLETED if index == 0 else ExecutionState.FAILED)
    assert len(sent) == 1 and sent[0]["state"] == "uncertain"
    assert sent[0]["manifest_sha256"] == manifest.digest
    assert json.loads(log.read_bytes().splitlines()[-1])["state"] == "completed"
    assert manifest.request.text.encode() not in log.read_bytes()


@pytest.mark.parametrize("problem", ["replace", "delete", "symlink", "hardlink", "corrupt", "permissions"])
def test_bad_account_paths_block(session, problem):
    manifest, binding, raw = session
    path = binding.root / journal.JOURNAL
    other = binding.root.parent / "other"
    if problem == "hardlink":
        os.link(path, other)
    elif problem == "permissions":
        path.chmod(0o644)
    elif problem == "corrupt":
        path.write_bytes(b"junk")
    else:
        path.rename(other)
        if problem == "replace":
            path.write_bytes(other.read_bytes())
            path.chmod(0o600)
        elif problem == "symlink":
            path.symlink_to(other)
    result = runner._attempt(manifest, binding, mock_response=canonical_json_bytes(raw))
    assert result.state is ExecutionState.FAILED and result.probabilities is None


def test_interruption_survives_process_exit(session):
    manifest, binding, raw = session
    script = """import os,sys,json
from pathlib import Path
from uuid import UUID
from conformaindic.private_demo.journal import Binding, reserve
from conformaindic.private_demo.prism_request import Manifest
from conformaindic.private_demo.prism_view import PrismDemoRequest
binding = Binding(Path(sys.argv[1]), sys.argv[2], sys.argv[3], tuple(map(tuple, json.loads(sys.argv[4]))))
m = Manifest(PrismDemoRequest(UUID(sys.argv[5]), 'en-US', 'What is the weather tomorrow?'),
             binding.account_sha256, binding.operator_sha256, sys.argv[6])
with reserve(binding,m):
    os._exit(23)
"""
    cmd = [sys.executable, "-B", "-c", script, str(binding.root), binding.account_sha256,
           binding.operator_sha256, json.dumps(binding.identities), str(manifest.request.request_id), manifest.expires_utc]
    process = subprocess.run(cmd, capture_output=True, timeout=20)
    assert process.returncode == 23, process.stderr
    assert json.loads((binding.root / journal.JOURNAL).read_bytes().splitlines()[-1])["state"] == "uncertain"
    result = runner._attempt(manifest, binding, mock_response=canonical_json_bytes(raw))
    assert result.state is ExecutionState.FAILED and result.probabilities is None


def test_two_processes_contend_on_same_lock(session):
    manifest, binding, raw = session
    script = """import fcntl, sys
with open(sys.argv[1], 'rb') as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    print('locked', flush=True)
    sys.stdin.readline()
"""
    with subprocess.Popen([sys.executable, "-B", "-c", script, str(binding.root / journal.LOCK)],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as child:
        try:
            assert child.stdout.readline().strip() == "locked"
            result = runner._attempt(manifest, binding, mock_response=canonical_json_bytes(raw))
            assert result.state is ExecutionState.FAILED and not result.error.consumed
        finally:
            child.stdin.close()
            child.wait(timeout=10)
    result = runner._attempt(manifest, binding, mock_response=canonical_json_bytes(raw))
    assert result.state is ExecutionState.COMPLETED


def test_failed_durability_prevents_mock_send(session, monkeypatch):
    manifest, binding, raw = session
    def fail(fd):
        raise OSError("incomplete commit")
    def no_send(*args, **kwargs):
        pytest.fail("Dispatch attempted before durable write")
    monkeypatch.setattr(os, "fsync", fail)
    monkeypatch.setattr(PrismDecisionAdapter, "classify", no_send)
    result = runner._attempt(manifest, binding, mock_response=canonical_json_bytes(raw))
    assert result.state is ExecutionState.FAILED
    assert len((binding.root / journal.JOURNAL).read_bytes().splitlines()) == 2
    assert runner._attempt(manifest, binding, mock_response=canonical_json_bytes(raw)).probabilities is None


def test_transport_error_is_redacted_and_not_retried(session, monkeypatch):
    manifest, binding, raw = session
    calls = []
    def fail(*args, **kwargs):
        calls.append(1)
        raise httpx.ReadTimeout("synthetic-secret")
    monkeypatch.setattr(PrismDecisionAdapter, "classify", fail)
    result = runner._attempt(manifest, binding, mock_response=canonical_json_bytes(raw))
    assert result.state is ExecutionState.UNCERTAIN and result.error.consumed
    assert "synthetic-secret" not in repr(result)
    assert result.probabilities is None
    runner._attempt(manifest, binding, mock_response=canonical_json_bytes(raw))
    assert len(calls) == 1
