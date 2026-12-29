"""No real transports or provider credentials. Every send is counted in memory."""
import httpx
import pytest

from conformaindic import live_dubbing_15s as studio
from conformaindic.integrations import voice_agent_bridge as voice
from conformaindic.integrations.common import LiveCallBlockedError


class CountingTransport(httpx.BaseTransport):
    def __init__(self):
        self.calls = 0

    def handle_request(self, request):
        self.calls += 1
        raise AssertionError("Unexpected send")


@pytest.mark.parametrize("allow_live, mock", [(True, False), (False, False), (True, True)])
def test_injected_client_never_reserves_or_sends(monkeypatch, allow_live, mock):
    monkeypatch.delenv("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY", raising=False)
    media = b"synthetic"
    monkeypatch.setattr(studio, "SOURCE_BYTES_15S", len(media))
    monkeypatch.setattr(studio, "SOURCE_SHA256_15S", studio.approval.digest(media))
    manifest = studio.build_15s_manifest(fresh_balance_2dp="500.00")
    ledger_calls = []

    class Ledger:
        def initialize(self):
            ledger_calls.append("initialize")

        def reserve_job_slot(self, *args, **kwargs):
            ledger_calls.append("slot")
            raise AssertionError("Unexpected reservation")

    counter = CountingTransport()
    transport = httpx.MockTransport(counter.handle_request) if mock else counter
    with httpx.Client(transport=transport, trust_env=False) as client:
        with pytest.raises(LiveCallBlockedError):
            studio.run_15s_with_client(
                manifest=manifest, media_bytes=media, ledger=Ledger(), http_client=client,
                api_key="synthetic", allow_live=allow_live,
            )
    assert ledger_calls == []
    assert counter.calls == 0


@pytest.mark.parametrize("digest", ["x", "a" * 64])
def test_caller_supplied_digest_cannot_enable_voice(digest):
    config = voice.build_voice_embed_config(
        env={"SARVAM_VOICE_AGENT_WIDGET_ID": "test-only"}, approved_manifest_sha256=digest,
    )
    assert not config.embed_enabled
    assert "APPROVED_VOICE_MANIFEST_SHA256=None" in config.block_reasons


def test_voice_digest_must_match_trusted_value(monkeypatch):
    monkeypatch.setattr(voice, "APPROVED_VOICE_MANIFEST_SHA256", "b" * 64)
    config = voice.build_voice_embed_config(
        env={"SARVAM_VOICE_AGENT_WIDGET_ID": "test-only"}, approved_manifest_sha256="a" * 64,
    )
    assert not config.embed_enabled


@pytest.mark.parametrize("gate", ["no_pin", "no_record", "wrong_manifest", "wrong_session", "offline"])
def test_private_boundary_fails_before_reservation(monkeypatch, tmp_path, gate):
    monkeypatch.delenv("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY", raising=False)
    manifest = studio.build_15s_manifest(fresh_balance_2dp="500.00")
    approved = manifest.canonical_sha256()
    if gate != "no_pin":
        monkeypatch.setattr(studio, "APPROVED_DUBBING_15S_MANIFEST_SHA256", approved)
    if gate == "wrong_manifest":
        monkeypatch.setattr(studio, "APPROVED_DUBBING_15S_MANIFEST_SHA256", "0" * 64)
    if gate == "offline":
        monkeypatch.setenv("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY", "1")
    session = studio.approval.Session(
        "dubbing", tmp_path, {"manifest_sha256": approved, "worker_sha256": studio.worker_digest_15s()},
        "synthetic",
    )
    if gate == "wrong_session":
        monkeypatch.setattr(studio.approval.Session, "verify", lambda self: None)
        session.record["manifest_sha256"] = "0" * 64
    counter = CountingTransport()
    ledger = studio.ContentStudioDubbingLedger(tmp_path / "job.json", tmp_path / "attempts.jsonl")
    with httpx.Client(transport=counter, trust_env=False) as client:
        with pytest.raises((studio.approval.Blocked, LiveCallBlockedError)):
            studio._run_15s_job(
                manifest=manifest, media_bytes=b"synthetic", ledger=ledger, http_client=client,
                api_key="synthetic", allow_mock_test_host=False, sleep_fn=lambda _: None, session=session,
            )
    assert not list(tmp_path.iterdir())
    assert counter.calls == 0


def test_voice_trusted_match_still_respects_public_hold(monkeypatch):
    digest = "b" * 64
    monkeypatch.setattr(voice, "APPROVED_VOICE_MANIFEST_SHA256", digest)
    env = {"SARVAM_VOICE_AGENT_WIDGET_ID": "test-only"}
    assert voice.build_voice_embed_config(env=env, approved_manifest_sha256=digest).embed_enabled
    env["CONFORMAINDIC_PUBLIC_OFFLINE_ONLY"] = "1"
    assert not voice.build_voice_embed_config(env=env, approved_manifest_sha256=digest).embed_enabled
