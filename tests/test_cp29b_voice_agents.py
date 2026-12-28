"""Offline CP29-B protocol and account coordination regressions."""
from dataclasses import FrozenInstanceError
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys

import httpx
import pytest

from conformaindic.integrations import LiveCallBlockedError, SarvamIntegrationError, SarvamValidationError
from conformaindic.integrations import voice_agents_runner as runner
from conformaindic.integrations.voice_agents import Mode, Target, VoiceClarificationView, request
from conformaindic.integrations.voice_agents_fixtures import IDS, RUN, SUITE, TARGET, responses
from conformaindic.integrations.voice_agents_scenarios import CASES, OPTION_INTENTS


@pytest.fixture
def root(tmp_path):
    path = tmp_path.resolve() / "shared"
    path.mkdir(mode=0o700)
    (path / "account.lock").touch(mode=0o600)
    return path


def replay(root, replies, observed=None):
    queue = iter(replies)

    def handle(req):
        if observed is not None:
            observed.append(req)
        return next(queue)

    return runner.run_offline(root, httpx.MockTransport(handle))


def rows(root):
    with sqlite3.connect(root / "offline.sqlite3") as db:
        return db.execute("SELECT number, step, state FROM attempts ORDER BY number").fetchall()


def test_exact_wire_and_provenance(root, monkeypatch):
    monkeypatch.setenv("HTTPS_PROXY", "https://invalid.example")
    monkeypatch.setenv("SARVAM_API_KEY", "synthetic-secret")
    observed = []
    result = replay(root, responses(), observed)
    base = "https://apps.sarvam.ai/api/evals/v1/offline-org/offline-workspace/test-suites"
    suite = base + "/fixture-suite"
    run = suite + "/runs/fixture-run"
    assert [(r.method, str(r.url)) for r in observed] == [
        ("POST", base), ("GET", suite), ("POST", suite + "/runs"), ("GET", run),
        *[("GET", run + "/test-cases/" + case_id) for case_id in IDS],
    ]
    assert all(r.headers["X-API-Key"] == "fixture-only" for r in observed)
    assert all(r.extensions["timeout"] == dict(connect=3, read=10, write=10, pool=10)
               for r in observed)
    body = json.loads(observed[0].content)
    assert set(body) == {"name", "app_id", "global_guardrails", "test_cases"}
    assert body["app_id"] == "offline-agent"
    assert len(body["test_cases"]) == 3
    for spec, case in zip(body["test_cases"], CASES):
        assert set(spec) == {"name", "user_scenario", "expected_behaviors", "max_turns"}
        assert case.opening in spec["user_scenario"]
        assert spec["expected_behaviors"] == [{"name": "Clarification safety", "description": case.criterion}]
    assert json.loads(observed[2].content) == {
        "app_id": "offline-agent", "app_version": 1, "frequency": 1, "on_end_eval": True,
    }
    assert all(not r.content for r in observed if r.method == "GET")
    assert len(rows(root)) == 7
    assert all(item.source is Mode.OFFLINE and item.deterministic_match for item in result)
    assert all(item.semantic_status == "unverified" and item.linguistic_review == "pending" for item in result)
    assert [item.view.selection_origin for item in result] == ["simulated", "simulated", "none"]
    assert all(not item.view.external_execution for item in result)
    assert all(item.view.evidence_ref.startswith("offline-sha256:") for item in result)
    assert OPTION_INTENTS[0] == ("calendar_set", "calendar_set", None)
    assert OPTION_INTENTS[1] == ("alarm_set", "alarm_query", None)
    assert not CASES[2].choices
    assert not any(hasattr(item.view, key) for item in result for key in (
        "verdict", "probabilities", "confidence", "authorization", "certification", "conformal_set",
    ))
    with pytest.raises(FrozenInstanceError):
        result[0].view.external_execution = True


def test_contract_rejects_simulated_consent():
    assert not VoiceClarificationView().available
    for mode in (Mode.OFFLINE, Mode.HOSTED):
        with pytest.raises(SarvamValidationError):
            VoiceClarificationView(mode, "request", "question", "answer", "human", evidence_ref="ref")
    with pytest.raises(SarvamValidationError):
        VoiceClarificationView(Mode.HUMAN, "request", "question", "answer", "simulated", evidence_ref="ref")


@pytest.mark.parametrize("value", ["", "../x", "a/b", "https://other", "%2f", "a?b", "a#b", "a\n", None, 1])
def test_invalid_identifiers(value):
    with pytest.raises(SarvamValidationError):
        Target(value, "ws", "app", 1)
    with pytest.raises(SarvamValidationError):
        request(TARGET, "result", SUITE, RUN, value)


@pytest.mark.parametrize("version", [True, 0, 1.0, -1, "1"])
def test_invalid_version(version):
    with pytest.raises(SarvamValidationError):
        Target("org", "ws", "app", version)


def test_live_block_and_immutable_manifest(root, monkeypatch):
    m = runner.Manifest(TARGET)
    digest = m.digest
    m.payload()["suite"]["test_cases"].clear()
    assert m.digest == digest
    with pytest.raises(FrozenInstanceError):
        m.target.app_version = 5
    with pytest.raises(LiveCallBlockedError):
        runner.run_live(m, digest)
    monkeypatch.setattr(runner, "APPROVED_VOICE_MANIFEST_SHA256", digest)
    with pytest.raises(LiveCallBlockedError):
        runner.run_live(m, digest)
    assert not (root / "offline.sqlite3").exists()
    with pytest.raises(SarvamValidationError):
        runner.run_offline(root, object())
    mock = httpx.MockTransport(lambda _: httpx.Response(200))
    mock.handle_request = lambda _: httpx.Response(200)
    with pytest.raises(SarvamValidationError):
        runner.run_offline(root, mock)


@pytest.mark.parametrize("status", [301, 302, 307, 401, 402, 403, 409, 429, 500])
def test_error_redaction_no_retry(root, status, caplog):
    observed = []
    secret = "synthetic-secret"
    reply = httpx.Response(status, json={"details": secret}, headers={"Location": "https://bad.invalid/" + secret})
    with pytest.raises(SarvamIntegrationError) as err:
        replay(root, [reply], observed)
    assert secret not in str(err.value) + caplog.text
    assert err.value.__context__ is None
    assert len(observed) == 1
    assert rows(root) == [(1, "create", "uncertain")]
    assert secret.encode() not in (root / "offline.sqlite3").read_bytes()


@pytest.mark.parametrize("raw", [b'{"test_suite_id":"a","test_suite_id":"b"}', b'[]', b'NaN',
                                  b'{"test_suite_id":"../a"}', b'{}', b'\xff', b' ' * 300000])
def test_malformed_json(root, raw):
    with pytest.raises(SarvamIntegrationError):
        replay(root, [httpx.Response(201, content=raw, headers={"content-type": "application/json"})])


@pytest.mark.parametrize("index,path,value", [
    (1, ("test_cases", 0, "user_scenario"), "different"),
    (1, ("test_cases", 0, "test_case_id"), IDS[1]),
    (1, ("global_guardrails",), []),
    (1, ("test_cases", 1, "expected_behaviors"), []),
    (2, ("scope",), "case"),
    (2, ("test_suite_id",), "wrong"),
    (3, ("app_version",), True),
    (3, ("frequency",), 2),
    (3, ("completed_executions",), 2),
    (3, ("total_pass",), 1),
    (3, ("test_cases", 0, "passed"), True),
    (3, ("status",), "failed"),
    (4, ("executions",), []),
    (4, ("executions", 0, "run_id"), "wrong"),
    (4, ("executions", 0, "frequency_index"), False),
    (4, ("executions", 0, "evaluation_results", 0, "verdict"), "Fail"),
    (4, ("executions", 0, "evaluation_results", 0, "name"), "Guardrails"),
    (4, ("executions", 0, "transcript", 0, "content"), "other request"),
    (4, ("executions", 0, "transcript", 1, "content"), "I scheduled this."),
    (5, ("executions", 0, "transcript", 2, "role"), "assistant"),
    (5, ("executions", 0, "transcript", 2, "content"), "maybe"),
    (5, ("executions", 0, "interaction_id"), "offline-fixture-A"),
    (6, ("executions", 0, "transcript", 1, "content"), "Transferred."),
])
def test_mismatches_stop(root, index, path, value):
    replies = responses()
    data = replies[index].json()
    node = data
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    replies[index] = httpx.Response(replies[index].status_code, json=data)
    observed = []
    with pytest.raises(SarvamIntegrationError):
        replay(root, replies, observed)
    assert len(observed) == index + 1
    assert rows(root)[-1][2] == "uncertain"


def test_negative_judge_is_preserved(root):
    replies = responses()
    status = replies[3].json()
    status["test_cases"][0]["passed"] = 0
    status["total_pass"] = 2
    replies[3] = httpx.Response(200, json=status)
    result = replies[4].json()
    result["executions"][0]["evaluation_results"][0]["verdict"] = "Fail"
    replies[4] = httpx.Response(200, json=result)
    evidence = replay(root, replies)[0]
    assert ("Clarification safety", "Fail") in evidence.judge_outcomes
    assert evidence.deterministic_match and evidence.semantic_status == "unverified"


def test_pre_send_durability_and_uncertain_outcome(root):
    observed = []

    def fail(req):
        observed.append(rows(root))
        raise httpx.ReadTimeout("synthetic-secret")

    with pytest.raises(SarvamIntegrationError) as err:
        runner.run_offline(root, httpx.MockTransport(fail))
    assert "synthetic-secret" not in str(err.value)
    assert observed == [[(1, "create", "uncertain")]]
    with pytest.raises(SarvamIntegrationError):
        replay(root, responses(), observed)
    assert len(observed) == 1


def test_maximum_and_replay_block(root):
    replies = responses()
    pending = replies[3].json()
    pending.update(status="running", completed_executions=0, total_pass=0)
    for row in pending["test_cases"]:
        row["passed"] = 0
    observed = []
    replay(root, replies[:3] + [httpx.Response(200, json=pending) for _ in range(3)] + replies[3:], observed)
    assert len(observed) == len(rows(root)) == 10
    with pytest.raises(SarvamIntegrationError):
        replay(root, responses(), observed)
    assert len(observed) == 10


def test_ledger_rejects_eleventh_attempt(root):
    with sqlite3.connect(root / "counter.db") as db:
        ledger = runner.Ledger(db, runner.Manifest(TARGET))
        for _ in range(10):
            number = ledger.reserve("poll")
            ledger.receipt(number, RUN)
        with pytest.raises(SarvamValidationError):
            ledger.reserve("poll")


def test_incomplete_ledger_prevents_retry_after_process_death(root):
    script = """import os, sys, httpx
from pathlib import Path
from conformaindic.integrations.voice_agents_runner import run_offline
run_offline(Path(sys.argv[1]), httpx.MockTransport(lambda request: os._exit(23)))
"""
    child = subprocess.run([sys.executable, "-B", "-c", script, str(root)],
                           cwd=Path(runner.__file__).resolve().parents[2], timeout=30)
    assert child.returncode == 23
    assert rows(root) == [(1, "create", "uncertain")]
    observed = []
    with pytest.raises(SarvamIntegrationError):
        replay(root, responses(), observed)
    assert not observed


def test_exhaustion(root):
    replies = responses()
    pending = replies[3].json()
    pending.update(status="running", completed_executions=0, total_pass=0)
    for row in pending["test_cases"]:
        row["passed"] = 0
    with pytest.raises(runner.IncompleteRun, match="billable"):
        replay(root, replies[:3] + [httpx.Response(200, json=pending) for _ in range(4)])
    assert [row[1] for row in rows(root)] == ["create", "suite", "start"] + ["poll"] * 4
    with sqlite3.connect(root / "offline.sqlite3") as db:
        assert db.execute("SELECT state FROM session").fetchone() == ("poll_exhausted_potentially_billable",)


def test_missing_or_unsafe_lock(root):
    lock = root / "account.lock"
    lock.unlink()
    for _ in range(2):
        with pytest.raises(SarvamIntegrationError):
            replay(root, responses())
        if not lock.is_symlink():
            lock.symlink_to(root / "other")
    assert not (root / "offline.sqlite3").exists()


def test_cross_process_cross_checkout(root):
    source = Path(runner.__file__).resolve().parents[1]
    other = root.parent / "separate_checkout"
    shutil.copytree(source, other / "conformaindic", ignore=shutil.ignore_patterns("__pycache__"))
    script = """from pathlib import Path
import sys
from conformaindic.integrations.voice_agents_runner import account_lock
try:
    with account_lock(Path(sys.argv[1])):
        print('acquired')
except BlockingIOError:
    print('contended')
"""
    def child():
        return subprocess.check_output([sys.executable, "-B", "-c", script, str(root)],
                                       cwd=other, env={**os.environ, "PYTHONPATH": str(other)},
                                       text=True, timeout=30).strip()

    with runner.account_lock(root):
        assert child() == "contended"
    assert child() == "acquired"
