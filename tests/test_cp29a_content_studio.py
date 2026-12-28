"""Focused offline mocked tests for CP29-A Content Studio Accessibility Integration.

Zero live API calls, zero uploads, zero external network access.
"""

from __future__ import annotations

import json
import os
import pathlib
import socket
from typing import Any

import httpx
import pytest
from streamlit.testing.v1 import AppTest

from conformaindic.content_studio_runner import (
    ContentStudioDubbingLedger,
    DubbingDuplicateJobBlockedError,
    DubbingLedgerError,
    build_dry_run_summary,
    check_cross_ledger_clear,
    main as runner_main,
)
from conformaindic.execution_lock import AccountExecutionLock, AccountExecutionLockError
from conformaindic.integrations.common import (
    LiveCallBlockedError,
    SarvamBudgetCapError,
    SarvamQuotaError,
    SarvamSecurityError,
    SarvamValidationError,
    SarvamAPIError,
)
from conformaindic.integrations.content_studio import (
    APPROVED_DUBBING_MANIFEST_SHA256,
    DUBBING_STATUS_LABEL,
    MAX_HTTP_REQUESTS,
    ContentStudioDubbingAdapter,
    ContentStudioPollExhaustedError,
    DubbingJobRequest,
    DubbingResumeManifest,
    build_offline_dubbing_preview,
    build_proposed_execution_manifest,
    estimate_provider_charge_inr,
    parse_ffmpeg_audio_analysis,
    redact_signed_url,
    validate_dubbed_output_media,
    validate_signed_media_url,
    validate_source_video,
    validate_tamil_srt,
    verify_live_manifest_authorization,
)

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
STREAMLIT_APP_PATH = str(REPO_ROOT / "streamlit_app.py")

FAKE_MP4 = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom" + b"\x00" * 64
FAKE_SRT_TA = (
    "1\n00:00:00,000 --> 00:00:03,000\nConformaIndic தமிழ் அறிமுகம்\n"
).encode("utf-8")


def _write_fake_mp4(tmp_path: pathlib.Path, name: str = "demo.mp4") -> pathlib.Path:
    p = tmp_path / name
    p.write_bytes(FAKE_MP4)
    return p


def _make_mock_client(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=False)


# ---------------------------------------------------------------------------
# 1. Source video validation & billing estimate
# ---------------------------------------------------------------------------


def test_source_video_validation_and_estimate(tmp_path: pathlib.Path) -> None:
    vid = _write_fake_mp4(tmp_path)
    meta = validate_source_video(vid, probe_media=False, fallback_duration_s=98.8)
    assert meta.billed_whole_seconds == 99
    assert meta.estimated_provider_charge_inr == 66.0
    assert estimate_provider_charge_inr(98.8, num_languages=1) == (99, 66.0)

    with pytest.raises(SarvamValidationError, match="SHA-256 mismatch"):
        validate_source_video(
            vid, expected_sha256="0" * 64, probe_media=False, fallback_duration_s=98.8
        )

    bad = tmp_path / "not_mp4.mp4"
    bad.write_bytes(b"not an mp4 container at all")
    with pytest.raises(SarvamValidationError, match="ftyp"):
        validate_source_video(bad, probe_media=False, fallback_duration_s=10.0)


# ---------------------------------------------------------------------------
# 2. Request schema lock-down & no unsupported fields
# ---------------------------------------------------------------------------


def test_request_schema_enforces_exact_verified_fields_and_safety_locks() -> None:
    req = DubbingJobRequest(
        job_name="conformaindic-demo-en-ta",
        original_filename="demo.mp4",
        voice_id=" Ishita ",
    )
    payload = req.to_wire_payload()
    assert payload == {
        "job_name": "conformaindic-demo-en-ta",
        "original_filename": "demo.mp4",
        "src_lang": "en-IN",
        "target_langs": ["ta-IN"],
        "num_speakers": 1,
        "voice_cloning": False,
        "voice_id": "ishita",
        "pace_preset": "normal",
        "editor_flow": False,
        "export_options": ["video", "srt"],
    }

    with pytest.raises(SarvamValidationError, match="voice_cloning"):
        DubbingJobRequest(job_name="j", original_filename="a.mp4", voice_cloning=True)
    with pytest.raises(SarvamValidationError, match="editor_flow"):
        DubbingJobRequest(job_name="j", original_filename="a.mp4", editor_flow=True)
    with pytest.raises(SarvamValidationError, match="num_speakers"):
        DubbingJobRequest(job_name="j", original_filename="a.mp4", num_speakers=2)
    with pytest.raises(SarvamValidationError, match="target"):
        DubbingJobRequest(job_name="j", original_filename="a.mp4", target_langs=("ta-IN", "hi-IN"))
    with pytest.raises(SarvamValidationError, match="voice_id"):
        DubbingJobRequest(job_name="j", original_filename="a.mp4", voice_id="cloned_unknown")


# ---------------------------------------------------------------------------
# 3. Signed URL validation & SAS token redaction
# ---------------------------------------------------------------------------


def test_signed_url_validation_and_redaction() -> None:
    blob_url = "https://sarvamprod.blob.core.windows.net/jobs/demo.mp4?sv=2025&sig=SECRET_SAS"
    assert validate_signed_media_url(blob_url) == blob_url
    redacted = redact_signed_url(blob_url)
    assert "SECRET_SAS" not in redacted
    assert "REDACTED_SIGNED_QUERY" in redacted

    for bad in (
        "http://sarvamprod.blob.core.windows.net/jobs/demo.mp4",
        "https://localhost/jobs/demo.mp4",
        "https://127.0.0.1/jobs/demo.mp4",
        "https://evil.example.com/jobs/demo.mp4",
        "https://user:pass@sarvamprod.blob.core.windows.net/jobs/demo.mp4",
        "https://sarvamprod.blob.core.windows.net:8443/jobs/demo.mp4",
    ):
        with pytest.raises(SarvamSecurityError):
            validate_signed_media_url(bad)


# ---------------------------------------------------------------------------
# 4. Full 6-stage mocked async lifecycle & API-key isolation on Blob upload
# ---------------------------------------------------------------------------


def test_full_mocked_async_dubbing_lifecycle_zero_retries_and_redaction() -> None:
    calls: list[tuple[str, str, dict[str, str]]] = []
    live_seq = iter(["queued", "in_progress", "completed"])
    reserved_steps: list[tuple[str, str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, str(request.url), dict(request.headers)))
        url = str(request.url)
        if request.method == "POST" and url.endswith("/dubbing/jobs"):
            body = json.loads(request.content.decode())
            assert body["voice_cloning"] is False
            assert body["editor_flow"] is False
            assert body["voice_id"] == "ishita"
            return httpx.Response(
                200,
                json={
                    "data": {
                        "job_id": "dub_test_001",
                        "upload_url": "https://mock.sarvam.test/upload/dub_test_001.mp4?sig=TOPSECRET_UP",
                    }
                },
            )
        if request.method == "PUT" and "mock.sarvam.test/upload/" in url:
            # External signed storage MUST NOT receive API key.
            assert "api-subscription-key" not in {k.lower() for k in request.headers}
            assert request.headers.get("x-ms-blob-type") == "BlockBlob"
            assert request.headers.get("content-type") == "video/mp4"
            return httpx.Response(201)
        if request.method == "POST" and url.endswith("/dubbing/jobs/dub_test_001/start"):
            return httpx.Response(200, json={"status": "success"})
        if request.method == "GET" and url.endswith("/live-status"):
            return httpx.Response(200, json={"data": {"status": next(live_seq), "progress": 60}})
        if request.method == "GET" and "/export-status" in url:
            return httpx.Response(
                200,
                json={
                    "data": {
                        "exports": [
                            {
                                "id": "exp_v",
                                "export_type": "video",
                                "target_language": "ta-IN",
                                "status": "completed",
                                "is_stale": False,
                                "download_url": "https://mock.sarvam.test/dl/out.mp4?sig=TOPSECRET_V",
                            },
                            {
                                "id": "exp_s",
                                "export_type": "srt",
                                "target_language": "ta-IN",
                                "status": "completed",
                                "is_stale": False,
                                "download_url": "https://mock.sarvam.test/dl/out.srt?sig=TOPSECRET_S",
                            },
                        ]
                    }
                },
            )
        if request.method == "GET" and "mock.sarvam.test/dl/out.mp4" in url:
            assert "api-subscription-key" not in {k.lower() for k in request.headers}
            return httpx.Response(200, content=FAKE_MP4)
        if request.method == "GET" and "mock.sarvam.test/dl/out.srt" in url:
            assert "api-subscription-key" not in {k.lower() for k in request.headers}
            return httpx.Response(200, content=FAKE_SRT_TA)
        return httpx.Response(500, json={"error": {"message": f"unexpected {request.method} {url}"}})

    adapter = ContentStudioDubbingAdapter(
        api_key="dummy-offline-test-key",
        base_url="https://mock.sarvam.test",
        http_client=_make_mock_client(handler),
        allow_mock_test_host=True,
        poll_interval_s=0.0,
        pre_send_hook=lambda step, method, target: reserved_steps.append((step, method, target)),
    )
    req = DubbingJobRequest(job_name="cp29a-test", original_filename="demo.mp4")
    result = adapter.run_dubbing_job(req, FAKE_MP4, estimated_provider_charge_inr=66.0)

    assert result.job_id == "dub_test_001"
    assert result.final_status == "completed"
    assert result.source_kind == "offline_fixture"
    assert result.live_polls_executed == 3
    assert result.export_polls_executed == 1
    assert result.downloads_completed == 2
    assert result.http_requests_used == 9
    assert len(calls) == 9
    assert len(reserved_steps) == 9
    assert result.video_bytes == FAKE_MP4
    assert result.srt_bytes == FAKE_SRT_TA

    serialized = json.dumps(
        {"assets": result.exported_assets, "reserved": reserved_steps}, default=str
    )
    for secret in ("TOPSECRET_UP", "TOPSECRET_V", "TOPSECRET_S", "dummy-offline-test-key"):
        assert secret not in serialized


# ---------------------------------------------------------------------------
# 5. Error handling (402 / 429 / poll exhaustion / redirect / cap)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("status_code", "exc_type"),
    [
        (402, SarvamQuotaError),
        (429, SarvamAPIError),
        (302, SarvamSecurityError),
    ],
)
def test_errors_fail_closed_with_zero_retries(status_code: int, exc_type: type[Exception]) -> None:
    attempts = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(status_code, json={"error": {"code": "err", "message": "boom"}})

    adapter = ContentStudioDubbingAdapter(
        api_key="dummy-key",
        base_url="https://mock.sarvam.test",
        http_client=_make_mock_client(handler),
        allow_mock_test_host=True,
    )
    with pytest.raises(exc_type):
        adapter.create_job(DubbingJobRequest(job_name="j", original_filename="a.mp4"))
    assert attempts == 1


def test_poll_exhaustion_preserves_job_id_and_blocks_over_cap() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"data": {"status": "in_progress", "progress": 20}})

    adapter = ContentStudioDubbingAdapter(
        api_key="dummy-key",
        base_url="https://mock.sarvam.test",
        http_client=_make_mock_client(handler),
        allow_mock_test_host=True,
        max_live_polls=3,
        poll_interval_s=0.0,
    )
    with pytest.raises(ContentStudioPollExhaustedError) as exc_info:
        adapter.poll_and_retrieve_outputs("dub_hang_01")
    assert exc_info.value.job_id == "dub_hang_01"
    assert exc_info.value.polls_executed == 3

    cap_adapter = ContentStudioDubbingAdapter(
        api_key="dummy-key",
        base_url="https://mock.sarvam.test",
        http_client=_make_mock_client(handler),
        allow_mock_test_host=True,
        max_http_requests=1,
    )
    cap_adapter.get_live_status("dub_cap_01")
    with pytest.raises(SarvamBudgetCapError):
        cap_adapter.get_live_status("dub_cap_01")


# ---------------------------------------------------------------------------
# 6. Output validation: silence detection + Tamil SRT + mandatory human review
# ---------------------------------------------------------------------------


def test_audio_silence_detection_and_tamil_srt_validation(tmp_path: pathlib.Path) -> None:
    silent_stderr = (
        "[silencedetect @ 0x1] silence_end: 95.0 | silence_duration: 95.0\n"
        "[Parsed_volumedetect_1 @ 0x2] mean_volume: -62.4 dB\n"
        "[Parsed_volumedetect_1 @ 0x2] max_volume: -48.1 dB\n"
    )
    s_metrics = parse_ffmpeg_audio_analysis(silent_stderr, duration_s=98.8)
    assert s_metrics.flagged_silent is True
    assert s_metrics.silence_ratio is not None and s_metrics.silence_ratio > 0.85

    speech_stderr = (
        "[silencedetect @ 0x1] silence_end: 2.5 | silence_duration: 2.5\n"
        "[Parsed_volumedetect_1 @ 0x2] mean_volume: -18.2 dB\n"
        "[Parsed_volumedetect_1 @ 0x2] max_volume: -1.4 dB\n"
    )
    ok_metrics = parse_ffmpeg_audio_analysis(speech_stderr, duration_s=98.8)
    assert ok_metrics.flagged_silent is False

    srt_ok, srt_ta, srt_warn = validate_tamil_srt(FAKE_SRT_TA)
    assert srt_ok is True and srt_ta is True and srt_warn == ()

    srt_en_ok, srt_en_ta, srt_en_warn = validate_tamil_srt(b"1\n00:00:00,000 --> 00:00:02,000\nEnglish only\n")
    assert srt_en_ok is True and srt_en_ta is False and "SRT_NO_TAMIL_UNICODE" in srt_en_warn

    vid = _write_fake_mp4(tmp_path, "out.mp4")
    val = validate_dubbed_output_media(vid, source_duration_s=98.8, srt_bytes=FAKE_SRT_TA, run_media_probes=False)
    assert val.valid_container is True
    assert val.requires_human_tamil_review is True
    assert len(val.human_review_checklist) >= 4


# ---------------------------------------------------------------------------
# 7. Dedicated ledger, duplicate-job block, resume budget & lock isolation
# ---------------------------------------------------------------------------


def test_dedicated_ledger_duplicate_block_resume_and_cross_ledger(tmp_path: pathlib.Path) -> None:
    with pytest.raises(DubbingLedgerError, match="Refusing to share"):
        ContentStudioDubbingLedger(tmp_path / "pilot_budget_ledger.json", tmp_path / "a.jsonl")

    ledger = ContentStudioDubbingLedger(
        tmp_path / "content_studio_dubbing_ledger.json",
        tmp_path / "content_studio_dubbing_attempts.jsonl",
    )
    state = ledger.initialize()
    assert state["max_http_requests"] == MAX_HTTP_REQUESTS
    assert state["separate_from_pilot_48_cap"] is True

    ledger.reserve_job_slot("cp29a-dubbing-en-ta-v1", estimated_inr_excl_gst=66.0)
    ledger.reserve_http_request("create_job", "POST", "https://api.sarvam.ai/dubbing/jobs")
    ledger.record_remote_job_id("dub_int_01")
    ledger.mark_http_completed("create_job")

    with pytest.raises(DubbingDuplicateJobBlockedError):
        ledger.reserve_job_slot("cp29a-dubbing-en-ta-v2", estimated_inr_excl_gst=66.0)

    rm = DubbingResumeManifest(
        remote_job_id="dub_int_01",
        job_slot_id="cp29a-dubbing-en-ta-v1",
        remaining_http_budget=10,
        owner_approval_statement="Owner approves polling remaining 10 requests only.",
    )
    assert ledger.authorize_resume_poll(rm) == 10

    rm_over = DubbingResumeManifest(
        remote_job_id="dub_int_01",
        job_slot_id="cp29a-dubbing-en-ta-v1",
        remaining_http_budget=23,
        owner_approval_statement="Too large",
    )
    with pytest.raises(DubbingLedgerError, match="exceeds remaining"):
        ledger.authorize_resume_poll(rm_over)

    # Cross-ledger pending checkpoint blocks dispatch.
    sib = tmp_path / "sib.json"
    sib.write_text(json.dumps({"phases": {"p2": {"pending_checkpoint": {"job_id": "j1"}}}}))
    with pytest.raises(DubbingLedgerError, match="unresolved checkpoint"):
        check_cross_ledger_clear((sib,))

    # Account lock blocks concurrent local runner.
    lock_path = tmp_path / ".sarvam_account_live.lock"
    with AccountExecutionLock(path=lock_path, runner="test-a"):
        with pytest.raises(AccountExecutionLockError):
            with AccountExecutionLock(path=lock_path, runner="test-b"):
                pass


# ---------------------------------------------------------------------------
# 8. Immutable manifest authorization & dummy-key offline safety
# ---------------------------------------------------------------------------


def test_manifest_binding_and_dummy_key_cannot_trigger_live(
    tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert APPROVED_DUBBING_MANIFEST_SHA256 is None
    vid = _write_fake_mp4(tmp_path)
    meta = validate_source_video(vid, probe_media=False, fallback_duration_s=98.8)
    req = DubbingJobRequest(job_name="j", original_filename="demo.mp4")
    manifest = build_proposed_execution_manifest(
        meta,
        req,
        fresh_balance_2dp="500.00",
        free_allowance_conflict_resolved=False,
        owner_approval_statement="test",
    )

    monkeypatch.delenv("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY", raising=False)
    monkeypatch.setenv("SARVAM_API_KEY", "dummy-cp29a-offline-key")

    # Even with matching fake approved digest, unresolved 30 vs 60 min conflict blocks live!
    with pytest.raises(LiveCallBlockedError, match="30-minute vs 60-minute"):
        verify_live_manifest_authorization(
            manifest,
            expected_sha256=manifest.canonical_sha256(),
            approved_sha256=manifest.canonical_sha256(),
        )

    # Default module constant (None) blocks live execution even with manifest digest + dummy key.
    with pytest.raises(LiveCallBlockedError, match="APPROVED_DUBBING_MANIFEST_SHA256 is None"):
        verify_live_manifest_authorization(
            manifest, expected_sha256=manifest.canonical_sha256()
        )

    dry = build_dry_run_summary(vid, probe_media=False, fallback_duration_s=98.8)
    assert dry["http_requests_sent"] == 0
    assert dry["status_label"] == DUBBING_STATUS_LABEL
    assert dry["estimated_provider_charge_inr_excl_gst"] == 66.0


def test_streamlit_readiness_accessibility_section_offline_with_dummy_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    preview = build_offline_dubbing_preview()
    assert preview["status_label"] == "OFFLINE_PREPARED_NOT_LIVE_VERIFIED"
    assert preview["counted_in_verified_7"] is False
    assert preview["live_calls_executed"] == 0

    orig_key = os.environ.get("SARVAM_API_KEY")
    orig_off = os.environ.get("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY")
    attempts: list[str] = []

    def _block(label: str):
        def _raiser(*args: Any, **kwargs: Any) -> Any:
            attempts.append(label)
            raise AssertionError(f"Unexpected network call: {label}")
        return _raiser

    try:
        os.environ["SARVAM_API_KEY"] = "sk-dummy-cp29a-ui-test"
        os.environ.pop("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY", None)
        monkeypatch.setattr(socket.socket, "connect", _block("connect"))
        monkeypatch.setattr(socket, "create_connection", _block("create_connection"))
        monkeypatch.setattr(socket, "getaddrinfo", _block("getaddrinfo"))

        at = AppTest.from_file(STREAMLIT_APP_PATH, default_timeout=30)
        at.run()
        assert not at.exception
        at.button(key="nav_advanced").click().run()
        assert not at.exception
        assert len(at.tabs) == 8
        at.button(key="sidebar_nav_product_readiness").click().run()
        assert not at.exception
        joined = "\n".join(str(m.value) for m in at.markdown)
        assert "OFFLINE_PREPARED_NOT_LIVE_VERIFIED" in joined
        assert "Content Studio Accessibility" in joined
        assert "APPROVED_DUBBING_MANIFEST_SHA256 = None" in joined
        assert "sk-dummy-cp29a-ui-test" not in joined
        assert attempts == []
    finally:
        if orig_key is None:
            os.environ.pop("SARVAM_API_KEY", None)
        else:
            os.environ["SARVAM_API_KEY"] = orig_key
        if orig_off is None:
            os.environ.pop("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY", None)
        else:
            os.environ["CONFORMAINDIC_PUBLIC_OFFLINE_ONLY"] = orig_off
