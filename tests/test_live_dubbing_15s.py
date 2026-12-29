"""Offline tests for the dedicated CP35 15s Content Studio runner."""

from __future__ import annotations

import json
import re
from dataclasses import replace
from pathlib import Path

import httpx
import pytest

from conformaindic import content_studio_runner, live_dubbing_15s
from conformaindic.integrations.common import LiveCallBlockedError
from conformaindic.live_dubbing_15s import (
    PRE_APPROVAL_MANIFEST_SHA256_15S,
    SOURCE_BYTES_15S,
    SOURCE_SHA256_15S,
    build_15s_manifest,
    run_15s_with_client,
    verify_15s_manifest_authorization,
    worker_digest_15s,
)
from conformaindic.live_voice import worker_digest as voice_worker_digest
from conformaindic.private_demo import approval_pins, prism_request

EXPECTED_PRISM_WORKER = "22d194a1758dc29c3cfb403eaf1423029dc31bcc3287b47e73503e7097e99080"
EXPECTED_VOICE_WORKER = "8703bc8cf4b0bb03a32e562eb6f3609df3bcd9e51eed4b57140bb5cb1dd72ace"
EXPECTED_DUBBING_WORKER = "eaefb50a035074b1baa774423b3fb57ba61ed8538e689bb9e00866125cfcdf39"

REPO_ROOT = Path(__file__).resolve().parents[1]


def _synthetic_mp4_bytes() -> bytes:
    """Create placeholder bytes? No — tests use monkeypatched digest check for mocked transport."""
    return b"\x00\x00\x00\x18ftypisom" + b"0" * 64


def test_15s_manifest_preserves_truthful_unverified_allowance_and_blocks_live() -> None:
    man = build_15s_manifest(fresh_balance_2dp="500.00", web_dubbing_allowance_remaining="29:42")
    assert man.pre_approval_manifest_sha256 == PRE_APPROVAL_MANIFEST_SHA256_15S
    assert man.rest_api_free_allowance_eligibility == "UNVERIFIED"
    assert man.free_allowance_conflict_resolved is False
    assert man.conservative_rest_exposure_inr_excl_gst == 10.0
    assert man.max_jobs == 1
    assert man.max_http_requests == 23
    assert man.max_retries == 0
    assert man.wire_payload["editor_flow"] is False
    assert man.wire_payload["voice_cloning"] is False
    assert man.wire_payload["target_langs"] == ["ta-IN"]

    digest = verify_15s_manifest_authorization(man, expected_sha256=None, allow_offline_mock=True)
    assert len(digest) == 64

    # Live check MUST fail closed while APPROVED_DUBBING_15S_MANIFEST_SHA256 is None.
    with pytest.raises(LiveCallBlockedError):
        verify_15s_manifest_authorization(man, expected_sha256=digest)


def test_15s_manifest_rejects_falsely_resolved_allowance_or_payment_flags() -> None:
    man = build_15s_manifest(fresh_balance_2dp="500.00")

    bad_resolved = replace(man, free_allowance_conflict_resolved=True)  # type: ignore[arg-type]
    with pytest.raises(LiveCallBlockedError, match="UNVERIFIED"):
        verify_15s_manifest_authorization(bad_resolved, expected_sha256=None, allow_offline_mock=True)

    bad_elig = replace(man, rest_api_free_allowance_eligibility="VERIFIED")  # type: ignore[arg-type]
    with pytest.raises(LiveCallBlockedError, match="UNVERIFIED"):
        verify_15s_manifest_authorization(bad_elig, expected_sha256=None, allow_offline_mock=True)

    bad_pay = replace(man, no_payment_method_or_topup_required=False)
    with pytest.raises(LiveCallBlockedError, match="payment method"):
        verify_15s_manifest_authorization(bad_pay, expected_sha256=None, allow_offline_mock=True)

    bad_exp = replace(man, conservative_rest_exposure_accepted=False)
    with pytest.raises(LiveCallBlockedError, match="conservative"):
        verify_15s_manifest_authorization(bad_exp, expected_sha256=None, allow_offline_mock=True)

    bad_src = replace(man, source_video_sha256="0" * 64)
    with pytest.raises(LiveCallBlockedError, match="Source video pin"):
        verify_15s_manifest_authorization(bad_src, expected_sha256=None, allow_offline_mock=True)


def test_15s_mocked_pipeline_runs_all_6_rest_steps_offline(tmp_path: Path, monkeypatch) -> None:
    fake_media = _synthetic_mp4_bytes()
    monkeypatch.setattr(live_dubbing_15s, "SOURCE_SHA256_15S", live_dubbing_15s.approval.digest(fake_media))
    monkeypatch.setattr(live_dubbing_15s, "SOURCE_BYTES_15S", len(fake_media))
    man = build_15s_manifest(fresh_balance_2dp="500.00")

    tamil_srt = (
        "1\n00:00:00,000 --> 00:00:15,000\n"
        "ConformaIndic இந்திய மொழிகளில் தெளிவான விளக்கம் கேட்கிறது. "
        "எந்த வெளிப்புற செயலும் செய்யப்படவில்லை.\n"
    ).encode("utf-8")
    calls: list[str] = []

    def handler(req: httpx.Request) -> httpx.Response:
        calls.append(f"{req.method} {req.url.path}")
        if req.method == "POST" and req.url.path == "/dubbing/jobs":
            return httpx.Response(
                200,
                json={
                    "job_id": "dub_15s_mock",
                    "upload_url": "https://mock.sarvam.test/upload/15s?sig=secret",
                },
            )
        if req.method == "PUT":
            return httpx.Response(200, json={"ok": True})
        if req.method == "POST" and req.url.path.endswith("/start"):
            return httpx.Response(200, json={"job_id": "dub_15s_mock", "status": "processing"})
        if req.url.path.endswith("/live-status"):
            return httpx.Response(200, json={"job_id": "dub_15s_mock", "status": "completed"})
        if req.url.path.endswith("/export-status"):
            return httpx.Response(
                200,
                json={
                    "data": {
                        "exports": [
                            {
                                "export_id": "exp_v",
                                "export_type": "video",
                                "target_language": "ta-IN",
                                "status": "completed",
                                "is_stale": False,
                                "download_url": "https://mock.sarvam.test/dl/v.mp4?sig=s1",
                            },
                            {
                                "export_id": "exp_s",
                                "export_type": "srt",
                                "target_language": "ta-IN",
                                "status": "completed",
                                "is_stale": False,
                                "download_url": "https://mock.sarvam.test/dl/v.srt?sig=s2",
                            },
                        ]
                    }
                },
            )
        if req.url.path == "/dl/v.mp4":
            return httpx.Response(200, content=fake_media)
        if req.url.path == "/dl/v.srt":
            return httpx.Response(200, content=tamil_srt)
        raise AssertionError(f"Unexpected call: {req.method} {req.url}")

    ledger = live_dubbing_15s.ContentStudioDubbingLedger(
        tmp_path / "dubbing_ledger.json", tmp_path / "dubbing_attempts.jsonl"
    )
    client = httpx.Client(
        transport=httpx.MockTransport(handler), trust_env=False, follow_redirects=False
    )
    result, receipt = run_15s_with_client(
        manifest=man,
        media_bytes=fake_media,
        http_client=client,
        ledger=ledger,
        api_key="sk-mock-offline",
        allow_live=False,
        allow_mock_test_host=True,
        sleep_fn=lambda _s: None,
    )
    assert len(calls) == 7  # create, upload, start, live-status, export-status, dl mp4, dl srt
    assert result.job_id == "dub_15s_mock"
    assert result.source_kind == "offline_fixture"
    assert result.http_requests_used == 7
    assert receipt["content_preservation"]["passed"] is True
    assert receipt["rest_api_free_allowance_eligibility"] == "UNVERIFIED"
    assert receipt["human_tamil_review"] == "pending"
    assert receipt["media_rights_review"] == "pending"
    assert receipt["publication"] == "blocked"
    assert "sk-mock-offline" not in json.dumps(receipt)
    assert "sig=secret" not in json.dumps(receipt)


def test_existing_worker_digests_and_holds_unchanged() -> None:
    assert prism_request.worker_digest() == EXPECTED_PRISM_WORKER
    assert voice_worker_digest() == EXPECTED_VOICE_WORKER
    # content_studio.py was intentionally updated for the exact S3 host allowlist + job-ID ordering.
    assert len(content_studio_runner.worker_digest()) == 64
    assert content_studio_runner.worker_digest() != EXPECTED_DUBBING_WORKER
    assert live_dubbing_15s.APPROVED_DUBBING_15S_MANIFEST_SHA256 is None
    assert approval_pins.DUBBING_RECORD_SHA256 is None
    assert len(worker_digest_15s()) == 64

    src_text = (REPO_ROOT / "src" / "conformaindic" / "live_dubbing_15s.py").read_text(encoding="utf-8")
    assert not re.search(r"/Us" + r"ers/", src_text)
    assert not re.search(r"\b109" + r"[089]\.\d{2}\b", src_text)
    assert not re.search(r"\.gem" + r"ini/|anti" + r"gravity/brain", src_text)


def test_exact_s3_host_allowlist_and_lookalike_rejection() -> None:
    from conformaindic.integrations.common import SarvamSecurityError
    from conformaindic.integrations.content_studio import redact_signed_url, validate_signed_media_url

    good_s3 = "https://saas-prod-studio-app.s3.amazonaws.com/uploads/job123.mp4?X-Amz-Signature=deadbeef"
    assert validate_signed_media_url(good_s3) == good_s3
    assert "deadbeef" not in redact_signed_url(good_s3)
    assert "[REDACTED_SIGNED_QUERY]" in redact_signed_url(good_s3)

    bad_urls = [
        "https://other-bucket.s3.amazonaws.com/uploads/a.mp4",
        "https://saas-prod-studio-app.s3.amazonaws.com.evil.example/uploads/a.mp4",
        "https://evil-saas-prod-studio-app.s3.amazonaws.com/uploads/a.mp4",
        "http://saas-prod-studio-app.s3.amazonaws.com/uploads/a.mp4",
        "https://user:pass@saas-prod-studio-app.s3.amazonaws.com/uploads/a.mp4",
        "https://saas-prod-studio-app.s3.amazonaws.com:8443/uploads/a.mp4",
        "https://saas-prod-studio-app.s3.amazonaws.com./uploads/a.mp4",
    ]
    for bad in bad_urls:
        with pytest.raises(SarvamSecurityError):
            validate_signed_media_url(bad)


def test_create_job_persists_job_id_before_upload_url_validation_and_s3_headers(tmp_path: Path) -> None:
    from conformaindic.content_studio_runner import DubbingDuplicateJobBlockedError
    from conformaindic.integrations.common import SarvamSecurityError
    from conformaindic.integrations.content_studio import (
        ContentStudioDubbingAdapter,
        DubbingJobRequest,
    )

    ledger = live_dubbing_15s.ContentStudioDubbingLedger(
        tmp_path / "dub_job.json", tmp_path / "dub_attempts.jsonl"
    )
    ledger.initialize()
    ledger.reserve_job_slot("slot-1", estimated_inr_excl_gst=10.0)

    def bad_host_handler(req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "job_id": "dub_persisted_before_err",
                "upload_url": "https://evil-bucket.s3.amazonaws.com/x.mp4?sig=1",
            },
        )

    adapter = ContentStudioDubbingAdapter(
        api_key="sk-test-offline",
        allow_live=False,
        http_client=httpx.Client(transport=httpx.MockTransport(bad_host_handler), trust_env=False),
    )
    req = DubbingJobRequest(job_name="slot-1", original_filename="clip.mp4")
    with pytest.raises(SarvamSecurityError):
        adapter.run_dubbing_job(req, _synthetic_mp4_bytes(), on_job_created=ledger.record_remote_job_id)

    # Validated job_id MUST be durably recorded even though URL validation failed!
    assert ledger.load()["remote_job_id"] == "dub_persisted_before_err"
    with pytest.raises(DubbingDuplicateJobBlockedError):
        ledger.reserve_job_slot("slot-2", estimated_inr_excl_gst=10.0)

    # S3 upload MUST withhold both api-subscription-key and Azure x-ms-blob-type header.
    captured_headers: dict[str, str] = {}

    def s3_put_handler(req: httpx.Request) -> httpx.Response:
        captured_headers.update({k.lower(): v for k, v in req.headers.items()})
        return httpx.Response(200)

    s3_adapter = ContentStudioDubbingAdapter(
        api_key="sk-test-offline",
        allow_live=False,
        http_client=httpx.Client(transport=httpx.MockTransport(s3_put_handler), trust_env=False),
    )
    s3_adapter.upload_media(
        "https://saas-prod-studio-app.s3.amazonaws.com/uploads/clip.mp4?X-Amz-Signature=abc",
        _synthetic_mp4_bytes(),
    )
    assert "api-subscription-key" not in captured_headers
    assert "x-ms-blob-type" not in captured_headers


def test_dynamic_approval_pin_binding_not_stale_at_import(monkeypatch) -> None:
    man = build_15s_manifest(fresh_balance_2dp="500.00")
    digest = man.canonical_sha256()

    # Still blocked when module pin is None
    monkeypatch.setattr(live_dubbing_15s, "APPROVED_DUBBING_15S_MANIFEST_SHA256", None)
    with pytest.raises(LiveCallBlockedError):
        verify_15s_manifest_authorization(man, expected_sha256=digest)

    # Takes effect immediately when pin is set dynamically (no stale default arg!)
    monkeypatch.delenv("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY", raising=False)
    monkeypatch.setattr(live_dubbing_15s, "APPROVED_DUBBING_15S_MANIFEST_SHA256", digest)
    assert verify_15s_manifest_authorization(man, expected_sha256=digest) == digest

    # Still rejects wrong digest
    with pytest.raises(LiveCallBlockedError):
        verify_15s_manifest_authorization(man, expected_sha256="0" * 64)
