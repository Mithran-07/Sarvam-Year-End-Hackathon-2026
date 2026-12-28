"""Synthetic, no-network job lifecycle checks and native ledger regressions."""
from datetime import datetime, timedelta, timezone
import json

import httpx
import pytest

from conformaindic import content_studio_runner as runner
from conformaindic.integrations import content_studio as studio
from conformaindic.private_demo import approval
from test_cp29a_content_studio import FAKE_MP4, FAKE_SRT_TA
from test_cp33l_prism import pin, private_root


@pytest.mark.parametrize("state", [
    {"in_flight_requests": {"a": {"status": "in_flight"}}},
    {"phases": {"p": {"in_flight_requests": {"a": {}}, "pending_checkpoint": None}}},
    {"phases": {"p": {"ambiguous_consumed_requests": [{"id": "a"}]}}},
    {"phases": {"p": {"pending_checkpoint": {"job_id": "a"}}}},
    {"phases": {"p": None}}, {"phases": []}, {}, {"in_flight_requests": []},
])
def test_nested_ledger_must_hold(tmp_path, state):
    file = tmp_path / "ledger.json"
    file.write_text(json.dumps(state))
    with pytest.raises(runner.DubbingLedgerError):
        runner.check_cross_ledger_clear((file,))


def test_consistent_native_shapes(tmp_path):
    pilot, exploratory = tmp_path / "pilot.json", tmp_path / "exploratory.json"
    pilot.write_text('{"in_flight_requests":{}}')
    exploratory.write_text('{"phases":{"p":{"in_flight_requests":{},"pending_checkpoint":null}}}')
    runner.check_cross_ledger_clear((pilot, exploratory))


@pytest.fixture
def proposal(tmp_path, monkeypatch):
    video = tmp_path / "ConformaIndic-7Product-Demo.mp4"
    video.write_bytes(FAKE_MP4)
    meta = studio.validate_source_video(video, probe_media=False, fallback_duration_s=98.8)
    monkeypatch.setattr(runner, "SOURCE_SHA256", meta.sha256)
    manifest = studio.build_proposed_execution_manifest(
        meta, studio.DubbingJobRequest(job_name="conformaindic-demo-en-ta", original_filename=video.name),
        fresh_balance_2dp="100.00", free_allowance_conflict_resolved=True, owner_approval_statement="test",
    )
    return video, manifest


def test_unapproved_command_never_dispatches(private_root, proposal, monkeypatch):
    video, manifest = proposal
    monkeypatch.setattr(httpx, "HTTPTransport", lambda **kw: pytest.fail("Unexpected HTTP client"))
    with pytest.raises(approval.Blocked):
        runner.run_private(video, manifest, manifest.canonical_sha256())


@pytest.mark.parametrize("mode", ["ok", "max", "wrong_lang", "stale", "timeout", "partial", "missing", "bad_url"])
def test_one_job_with_durable_attempts(private_root, proposal, monkeypatch, mode):
    root = private_root
    video, manifest = proposal
    expiry = (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat()
    pin(root, monkeypatch, "dubbing", manifest.canonical_sha256(), runner.worker_digest(), expiry)
    monkeypatch.setattr(studio.time, "sleep", lambda _: None)
    monkeypatch.setattr(runner, "validate_dubbed_output_media", lambda *a, **kw: studio.DubbingOutputValidation(
        True, len(FAKE_MP4), approval.digest(FAKE_MP4), 98.8, 0,
        studio.AudioSilenceAnalysis(-10, -2, 0, 0, False), True, True, (),
    ))
    sent = []
    counts = {"status": 0, "exports": 0}
    storage = "https://mockaccount.blob.core.windows.net/data/"
    state = root / "dubbing"

    def intercept(self, request):
        sent.append(request)
        native = json.loads((state / "job.json").read_bytes())
        assert native["in_flight_step"] and native["http_requests_consumed"] == len(sent)
        host = request.url.host
        if host == "api.sarvam.ai":
            assert request.headers["api-subscription-key"] == "synthetic-only"
        else:
            assert "api-subscription-key" not in request.headers and "authorization" not in request.headers
        path = request.url.path
        if path == "/dubbing/jobs":
            assert json.loads(request.content) == manifest.wire_payload
            return httpx.Response(201, json={"data": {
                "job_id": "fixture_job", "upload_url": (storage if mode != "bad_url" else "https://other.invalid/")
                + "input.mp4?sig=PRIVATE",
            }})
        assert native["remote_job_id"] == "fixture_job"
        if request.method == "PUT":
            assert request.content == FAKE_MP4
            return httpx.Response(201)
        if path.endswith("/start"):
            if mode == "timeout":
                raise httpx.ReadTimeout("synthetic-only")
            return httpx.Response(202, json={"status": "success"})
        if path.endswith("/live-status"):
            counts["status"] += 1
            status = "completed"
            if mode == "max" and counts["status"] < 16:
                status = "queued"
            if mode == "partial":
                status = "partial_failure"
            return httpx.Response(200, json={"data": {"status": status}})
        if path.endswith("/export-status"):
            counts["exports"] += 1
            complete = mode != "missing" and (mode != "max" or counts["exports"] == 2)
            return httpx.Response(200, json={"data": {"exports": [
                {"id": kind, "export_type": kind, "target_language": "en-IN" if mode == "wrong_lang" else "ta-IN",
                 "is_stale": mode == "stale", "status": "completed" if complete else "running",
                 "download_url": storage + kind + "?sig=PRIVATE"} for kind in ("video", "srt")
            ]}})
        return httpx.Response(200, content=FAKE_MP4 if path.endswith("video") else FAKE_SRT_TA)

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", intercept)
    if mode in ("ok", "max"):
        runner.run_private(video, manifest, manifest.canonical_sha256())
        assert len(sent) == (23 if mode == "max" else 7)
        assert (root / "dubbing.completed").exists()
        assert json.loads((state / "job.json").read_bytes())["in_flight_step"] is None
        assert (state / "tamil.srt").read_bytes() == FAKE_SRT_TA
        assert (state / "tamil.mp4").read_bytes() == FAKE_MP4
    else:
        with pytest.raises((studio.SarvamIntegrationError, studio.SarvamValidationError,
                            httpx.ReadTimeout, studio.SarvamSecurityError)):
            runner.run_private(video, manifest, manifest.canonical_sha256())
        assert (root / "dubbing.pending").exists()
        assert not (state / "receipt.json").exists()
    with pytest.raises(approval.Blocked):
        runner.run_private(video, manifest, manifest.canonical_sha256())
    for file in state.iterdir():
        assert b"PRIVATE" not in file.read_bytes() and b"synthetic-only" not in file.read_bytes()
