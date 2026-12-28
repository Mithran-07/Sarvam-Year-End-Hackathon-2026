"""Synthetic file exchange and public/private isolation. No provider access."""
import json
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

import httpx
import pytest
from streamlit.testing.v1 import AppTest

from conformaindic.governance.integrity import canonical_json_bytes, sha256_canonical
from conformaindic.integrations.prism import PrismDecisionAdapter
from conformaindic.private_demo import prism_runner as runner
from conformaindic.private_demo.offline_worker import replay_example
from conformaindic.private_demo.prism_handoff import (
    export_request, fixture_manifest, import_request, import_result,
)
from conformaindic.private_demo.prism_request import Manifest
from conformaindic.private_demo.prism_view import PrismDemoRequest, Provenance

APP = Path(__file__).resolve().parents[1] / "private_prism_app.py"


@pytest.mark.parametrize("language,text", [
    ("en-US", "  New train details  "), ("kn-IN", "ನಾಳೆ ರೈಲು ಯಾವಾಗ?"),
    ("hi-IN", "बैठक कब है?"), ("ta-IN", "இன்றைய வானிலை என்ன?"),
])
def test_unseen_draft_preserves_exact_text_and_never_scores(tmp_path, language, text):
    original = Manifest(PrismDemoRequest(uuid4(), language, text))
    data = export_request(original)
    restored = import_request(data)
    assert restored == original and restored.digest == original.digest
    with pytest.raises(ValueError):
        replay_example(data, tmp_path.resolve())
    assert not list(tmp_path.iterdir())
    with pytest.raises(runner.ExecutionBlocked):
        runner.execute_private(restored)


@pytest.mark.parametrize("name", ["clear", "ambiguous"])
def test_real_adapter_roundtrip_and_duplicate_hold(tmp_path, monkeypatch, name):
    calls = []
    original = PrismDecisionAdapter.classify

    def record(self, *args, **kwargs):
        calls.append((self.max_calls, self.allow_live))
        return original(self, *args, **kwargs)

    monkeypatch.setattr(PrismDecisionAdapter, "classify", record)
    data = export_request(fixture_manifest(name))
    path = replay_example(data, tmp_path.resolve())
    restored = import_result(name, path.read_bytes())
    assert restored.provenance is Provenance.OFFLINE_FIXTURE and restored.receipt.attempt == 1
    assert len(restored.probabilities) == 60 and restored.decision.outcome == "REVIEW"
    assert not restored.decision.certified and not restored.decision.execution_allowed
    with pytest.raises(Exception):
        replay_example(data, tmp_path.resolve())
    assert calls == [(1, False)]
    ledger = [json.loads(row) for row in (tmp_path / "cp32-attempts.jsonl").read_bytes().splitlines()]
    assert [row["state"] for row in ledger[1:]] == ["uncertain", "completed"]
    assert ledger[1]["manifest_sha256"] == restored.receipt.manifest_sha256


def test_draft_mutation_and_duplicate_json_blocked():
    raw = export_request(fixture_manifest("clear"))
    packet = json.loads(raw)
    packet["text"] += " "
    with pytest.raises(ValueError):
        import_request(canonical_json_bytes(packet))
    for bad in (raw + b" ", b"{}" * 9000, raw.replace(b'"kind":', b'"kind":1,"kind":')):
        with pytest.raises(ValueError):
            import_request(bad)


@pytest.mark.parametrize("mutation", ["source", "score", "operation", "approval", "version", "example"])
def test_forged_or_mismatched_receipt_blocked(tmp_path, mutation):
    raw = replay_example(export_request(fixture_manifest("clear")), tmp_path.resolve()).read_bytes()
    packet = json.loads(raw)
    result = packet["result"]
    if mutation == "source":
        result["receipt"]["provenance"] = "live_api"
    elif mutation == "score":
        result["probabilities"][0]["probability"] = 0.99
    elif mutation == "operation":
        result["receipt"]["operation_id"] = str(uuid4())
    elif mutation == "approval":
        result["decision"]["certified"] = True
    elif mutation == "version":
        result["receipt"]["manifest_sha256"] = "a" * 64
    packet["sha256"] = sha256_canonical(result)
    with pytest.raises(ValueError):
        import_result("ambiguous" if mutation == "example" else "clear", canonical_json_bytes(packet))


def test_public_switch_stops_private_worker_before_credentials(monkeypatch):
    monkeypatch.setenv("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY", "1")
    def fail(*args, **kwargs):
        pytest.fail("Unexpected outbound transport")
    monkeypatch.setattr(httpx, "HTTPTransport", fail)
    with pytest.raises(runner.ExecutionBlocked, match="Public offline mode"):
        runner.execute_private(fixture_manifest("clear"))
    assert runner.APPROVED_CP32_MANIFEST_SHA256 is None and runner.APPROVED_PRIVATE_BINDING is None


def test_browser_upload_does_not_invoke_worker(tmp_path, monkeypatch):
    data = replay_example(export_request(fixture_manifest("clear")), tmp_path.resolve()).read_bytes()

    def fail(*args, **kwargs):
        pytest.fail("Frontend invoked worker")

    monkeypatch.setattr(PrismDecisionAdapter, "classify", fail)
    monkeypatch.setattr(runner, "execute_private", fail)
    at = AppTest.from_file(str(APP)).run()
    at.radio[0].set_value("Offline examples").run()
    at.file_uploader[0].upload("result.json", data, "application/json").run()
    assert not at.exception and "Synthetic receipt matched" in at.info[0].value
    at.run()
    assert not at.exception and len(at.table[0].value) == 60
    at.file_uploader[0].clear().upload("result.json", b"{}", "application/json").run()
    assert not at.exception and at.error and not at.table
    at.radio[0].set_value("New request").run()
    assert not at.table and not at.exception


def test_cli_has_no_live_mode_and_replays_once(tmp_path):
    root = tmp_path.resolve() / "test"
    root.mkdir(mode=0o700)
    packet = tmp_path / "draft.json"
    packet.write_bytes(export_request(fixture_manifest("ambiguous")))
    cmd = [sys.executable, "-B", "-m", "conformaindic.private_demo.offline_worker"]
    def run(*args):
        return subprocess.run([*cmd, *args], capture_output=True, timeout=20)
    assert run("live", str(packet)).returncode == 2
    assert run("inspect", str(packet)).returncode == 0 and not list(root.iterdir())
    assert run("synthetic", str(packet), "--root", str(root)).returncode == 0
    assert run("synthetic", str(packet), "--root", str(root)).returncode == 2
    assert import_result("ambiguous", (root / "synthetic-result.json").read_bytes()).clarification
