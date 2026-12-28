"""Hosted protocol checks with an intercepted transport and disposable approvals."""
from datetime import datetime, timedelta, timezone
import sqlite3

import httpx
import pytest

from conformaindic import live_voice
from conformaindic.integrations import voice_agents_runner as runner
from conformaindic.integrations.voice_agents import Mode, Target
from conformaindic.integrations.voice_agents_fixtures import responses
from conformaindic.private_demo import approval
from test_cp33l_prism import pin, private_root


@pytest.fixture
def plan():
    return live_voice.HostedPlan(Target("test-org", "test-workspace", "test-app", 3), "b" * 64)


def test_unapproved(plan, monkeypatch):
    monkeypatch.setattr(httpx, "HTTPTransport", lambda **kw: pytest.fail("Unexpected client"))
    with pytest.raises(approval.Blocked):
        live_voice.run_hosted(plan)


def wire_replies(plan):
    replies = responses()
    for index in (1, 3):
        body = replies[index].json()
        body["app_id"] = plan.target.app_id
        if index == 3:
            body["app_version"] = plan.target.app_version
        replies[index] = httpx.Response(200, json=body)
    return replies


@pytest.mark.parametrize("mode", ["completed", "exhausted", "timeout", "conflict", "paraphrase", "wrong_version"])
def test_bounded_suite(plan, private_root, monkeypatch, mode):
    root = private_root
    expiry = (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat()
    pin(root, monkeypatch, "voice", plan.digest, live_voice.worker_digest(), expiry)
    replies = wire_replies(plan)
    poll = replies[3].json()
    poll.update(status="running", completed_executions=0, total_pass=0)
    for row in poll["test_cases"]:
        row["passed"] = 0
    if mode in ("completed", "exhausted"):
        replies[3:3] = [httpx.Response(200, json=poll) for _ in range(4 if mode == "exhausted" else 3)]
    elif mode == "conflict":
        replies[0] = httpx.Response(409, json={"detail": "synthetic-only"})
    elif mode == "wrong_version":
        poll["app_version"] = 2
        replies[3] = httpx.Response(200, json=poll)
    elif mode == "paraphrase":
        body = replies[4].json()
        item = body["executions"][0]
        item["transcript"].insert(0, {"role": "assistant", "content": "வணக்கம்!"})
        item["evaluation_results"][0]["verdict"] = "Fail"
        replies[4] = httpx.Response(200, json=body)
        status = replies[3].json()
        status["test_cases"][0]["passed"] = 0
        status["total_pass"] = 2
        replies[3] = httpx.Response(200, json=status)
    sent = []
    delays = []
    monkeypatch.setattr(runner.time, "sleep", delays.append)
    monkeypatch.setattr(runner.time, "monotonic", lambda: 100.0)

    def intercept(self, req):
        assert str(req.url).startswith(plan.target.base)
        assert req.headers["X-API-Key"] == "synthetic-only"
        with sqlite3.connect(root / "voice/attempts.sqlite3") as db:
            assert db.execute("SELECT state FROM attempts ORDER BY number DESC LIMIT 1").fetchone()[0] == "uncertain"
        sent.append(req)
        if mode == "timeout" and len(sent) == 3:
            raise httpx.ReadTimeout("synthetic-only")
        return replies[len(sent) - 1]

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", intercept)
    if mode in ("completed", "paraphrase"):
        evidence = live_voice.run_hosted(plan)
        assert len(evidence) == 3 and all(x.source is Mode.HOSTED for x in evidence)
        assert all(x.linguistic_review == "pending" and not x.view.external_execution for x in evidence)
        assert all(x.view.selection_origin != "human" for x in evidence)
        assert (root / "voice.completed").exists()
        assert len(sent) == (10 if mode == "completed" else 7)
        if mode == "paraphrase":
            assert not evidence[0].deterministic_match
            assert ("Clarification safety", "Fail") in evidence[0].judge_outcomes
            assert evidence[0].view.user_response is None
            assert (root / "voice/05-result.json").read_bytes() == replies[4].content
    else:
        with pytest.raises((runner.IncompleteRun, httpx.ReadTimeout, runner.SarvamIntegrationError, ValueError)):
            live_voice.run_hosted(plan)
        assert len(sent) == {"timeout": 3, "conflict": 1, "exhausted": 7, "wrong_version": 4}[mode]
        assert (root / "voice.pending").exists()
    if mode in ("completed", "exhausted"):
        assert delays == [30, 60, 120, 240]
    with pytest.raises(approval.Blocked):
        live_voice.run_hosted(plan)
    assert len(sent) <= 10 and all(b"synthetic-only" not in p.read_bytes() for p in (root / "voice").iterdir())
