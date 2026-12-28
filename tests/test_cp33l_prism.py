"""All approvals, keys and transport responses here are synthetic and temporary."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import httpx
import pytest

from conformaindic.governance.integrity import canonical_json_bytes
from conformaindic.private_demo import approval, approval_pins, prism_runner
from conformaindic.private_demo.prism_handoff import export_request, import_request
from conformaindic.private_demo.prism_preview import fixture
from conformaindic.private_demo.prism_receipt import read_receipt
from conformaindic.private_demo.prism_request import Manifest, worker_digest, wire_bytes
from conformaindic.private_demo.prism_view import PrismDemoRequest


@pytest.fixture
def private_root(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY", raising=False)
    root = Path.home() / ".conformaindic-cp33l"
    root.mkdir(mode=0o700)
    (root / "account.lock").touch(mode=0o600)
    approval.save(root / "provider.key", b"synthetic-only")
    return root


def pin(root, monkeypatch, operation, manifest_hash, worker_hash, expiry):
    state = root / operation
    state.mkdir(mode=0o700)
    record = {
        "operation": operation, "manifest_sha256": manifest_hash, "worker_sha256": worker_hash,
        "account_sha256": approval.digest(b"synthetic-account"), "operator_sha256": approval.digest(b"operator"),
        "expires_utc": expiry, "root": approval._identity(root, True), "state": approval._identity(state, True),
        "lock": approval._identity(root / "account.lock"), "key_sha256": approval.digest(b"synthetic-only"),
        "owner_approval": True, "spending_exposure": "offline test", "external_inactivity": True,
        "retention_approved": True,
    }
    raw = canonical_json_bytes(record)
    approval.save(root / (operation + ".approval.json"), raw)
    monkeypatch.setattr(approval_pins, operation.upper() + "_RECORD_SHA256", approval.digest(raw))


@pytest.fixture
def manifest():
    return Manifest(PrismDemoRequest(uuid4(), "ta-IN", "நாளை மழை வருமா?"),
                    approval.digest(b"synthetic-account"), approval.digest(b"operator"),
                    (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat())


def test_blocked_before_key_or_transport(manifest, monkeypatch):
    def fail(*args, **kwargs):
        pytest.fail("Unexpected access")
    monkeypatch.setattr(approval, "read_private", fail)
    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", fail)
    with pytest.raises(prism_runner.ExecutionBlocked):
        prism_runner.execute_private(manifest)


@pytest.mark.parametrize("problem", ["public", "modified", "expired", "wrong_key", "pending", "symlink", "wrong_worker"])
def test_invalid_approval(private_root, monkeypatch, manifest, problem):
    root = private_root
    expiry = manifest.expires_utc if problem != "expired" else "2000-01-01T00:00:00+00:00"
    pin(root, monkeypatch, "prism", manifest.digest, worker_digest() if problem != "wrong_worker" else "a"*64, expiry)
    if problem == "public":
        monkeypatch.setenv("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY", "1")
    if problem == "modified":
        (root / "prism.approval.json").write_bytes(b"{}")
    if problem == "wrong_key":
        (root / "provider.key").write_bytes(b"different")
    if problem == "pending":
        (root / "voice.pending").touch()
    if problem == "symlink":
        (root / "account.lock").rename(root / "old")
        (root / "account.lock").symlink_to(root / "old")
    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", lambda *a: pytest.fail("Unexpected dispatch"))
    with pytest.raises(prism_runner.ExecutionBlocked):
        prism_runner.execute_private(manifest)
    assert not list((root / "prism").iterdir())


@pytest.mark.parametrize("outcome", ["ok", "timeout", "error", "bad_evidence"])
def test_bounded_worker_and_private_receipt(private_root, monkeypatch, manifest, outcome):
    root = private_root
    pin(root, monkeypatch, "prism", manifest.digest, worker_digest(), manifest.expires_utc)
    calls = []

    def synthetic(self, request):
        calls.append(request)
        assert request.content == wire_bytes(manifest.request)
        assert b"uncertain" in (root / "prism/cp32-attempts.jsonl").read_bytes()
        if outcome == "timeout":
            raise httpx.ReadTimeout("synthetic-only")
        if outcome == "error":
            return httpx.Response(429, json={"detail": "synthetic-only"})
        raw = fixture("clear")[1]
        if outcome == "bad_evidence":
            raw["answers"]["intent"]["choice"] = "alarm_set"
        return httpx.Response(200, json=raw)

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", synthetic)
    assert import_request(export_request(manifest)) == manifest
    if outcome == "ok":
        result = prism_runner.execute_private(manifest)
        view, _ = read_receipt(manifest)
        assert result == view and view.decision.outcome == "REVIEW"
        assert not view.decision.certified and not view.decision.execution_allowed
        assert len(view.probabilities) == 60
        assert (root / "prism.completed").exists()
        (root / "prism-result.json").write_bytes(b"{}")
        with pytest.raises(approval.Blocked):
            read_receipt(manifest)
    else:
        with pytest.raises(prism_runner.ExecutionBlocked) as error:
            prism_runner.execute_private(manifest)
        assert "synthetic-only" not in str(error.value) and (root / "prism.pending").exists()
        assert not (root / "prism-result.json").exists()
    with pytest.raises(prism_runner.ExecutionBlocked):
        prism_runner.execute_private(manifest)
    assert len(calls) == 1
