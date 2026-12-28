"""Offline, keyless request and fixed-example receipt exchange. No worker or network imports."""
from dataclasses import asdict, replace
from datetime import datetime, timedelta
from uuid import UUID

from conformaindic.governance.integrity import canonical_json_bytes, sha256_canonical
from conformaindic.science.probability import loads_strict_unique_json

from .prism_preview import EXAMPLES, preview
from .prism_request import Manifest
from .prism_view import ExecutionState, PrismDemoRequest, PrismDemoView, Provenance

MAX_PACKET_BYTES = 16384
FIXTURE_ACCOUNT = sha256_canonical("cp32-r1-local-synthetic-account")
FIXTURE_OPERATOR = sha256_canonical("cp32-r1-local-synthetic-operator")


def _read(data: bytes) -> dict:
    if type(data) is not bytes or not 0 < len(data) <= MAX_PACKET_BYTES:
        raise ValueError("Invalid handoff size.")
    value = loads_strict_unique_json(data)
    if type(value) is not dict or canonical_json_bytes(value) != data:
        raise ValueError("Expected canonical JSON.")
    return value


def export_request(manifest: Manifest) -> bytes:
    """The private packet contains the exact text. It carries no execution authority."""
    return canonical_json_bytes({
        "kind": "cp32-r1-private-draft", "text": manifest.request.text,
        "manifest": manifest.payload(), "manifest_sha256": manifest.digest,
    })


def import_request(data: bytes) -> Manifest:
    try:
        packet = _read(data)
        payload = packet["manifest"]
        request = PrismDemoRequest(UUID(payload["operation_id"]), payload["language"], packet["text"])
        manifest = Manifest(request, payload["account_sha256"], payload["operator_sha256"], payload["expires_utc"])
        if export_request(manifest) != data:
            raise ValueError("Manifest changed.")
        return manifest
    except Exception:
        raise ValueError("Invalid or stale private draft.") from None


def fixture_manifest(name: str) -> Manifest:
    return Manifest(EXAMPLES[name][0], FIXTURE_ACCOUNT, FIXTURE_OPERATOR)


def export_result(view: PrismDemoView) -> bytes:
    if (view.provenance is not Provenance.OFFLINE_FIXTURE or view.state is not ExecutionState.COMPLETED
            or view.receipt is None or view.receipt.attempt != 1 or view.decision is None
            or view.probabilities is None):
        raise ValueError("No completed synthetic attempt.")
    packet = {
        "kind": "cp32-r1-synthetic-result", "receipt": asdict(view.receipt),
        "decision": asdict(view.decision), "interpretation": view.interpretation.value,
        "probabilities": [asdict(score) for score in view.probabilities],
    }
    return canonical_json_bytes({"result": packet, "sha256": sha256_canonical(packet)})


def import_result(name: str, data: bytes) -> PrismDemoView:
    """Reconstruct from the fixed fixture and compare every field, including provenance.

    This verifies consistency, not the identity of the local worker.
    """
    try:
        packet = _read(data)
        timestamp = packet["result"]["receipt"]["timestamp_utc"]
        instant = datetime.fromisoformat(timestamp)
        if instant.utcoffset() != timedelta(0) or instant.isoformat() != timestamp:
            raise ValueError("Invalid timestamp.")
        expected = preview(name)
        receipt = replace(expected.receipt, attempt=1, timestamp_utc=timestamp,
                          manifest_sha256=fixture_manifest(name).digest)
        verified = replace(expected, receipt=receipt)
        if export_result(verified) != data:
            raise ValueError("Result mismatch.")
        return verified
    except Exception:
        raise ValueError("Receipt does not match the selected offline example and worker version.") from None
