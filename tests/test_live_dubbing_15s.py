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
    man = build_15s_manifest(fresh_balance_2dp="500.00")
    fake_media = _synthetic_mp4_bytes()
    monkeypatch.setattr(live_dubbing_15s.approval, "digest", lambda b: SOURCE_SHA256_15S)
    monkeypatch.setattr(live_dubbing_15s, "SOURCE_BYTES_15S", len(fake_media))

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
    assert content_studio_runner.worker_digest() == EXPECTED_DUBBING_WORKER
    assert live_dubbing_15s.APPROVED_DUBBING_15S_MANIFEST_SHA256 is None
    assert approval_pins.DUBBING_RECORD_SHA256 is None
    assert len(worker_digest_15s()) == 64

    src_text = (REPO_ROOT / "src" / "conformaindic" / "live_dubbing_15s.py").read_text(encoding="utf-8")
    assert not re.search(r"/Us" + r"ers/", src_text)
    assert not re.search(r"\b109" + r"[089]\.\d{2}\b", src_text)
    assert not re.search(r"\.gem" + r"ini/|anti" + r"gravity/brain", src_text)
