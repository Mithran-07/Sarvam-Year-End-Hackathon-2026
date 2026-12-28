"""Private live evidence replay, distinct from the fixed synthetic importer."""
from base64 import b64decode, b64encode
from dataclasses import asdict

import httpx

from conformaindic.data.taxonomy import MASSIVE_60_INTENTS, TAXONOMY_ID_INTENTS_60
from conformaindic.governance.integrity import canonical_json_bytes, sha256_canonical
from conformaindic.science.probability import (
    ResponseProvenance, from_validated_choice_decision, loads_strict_unique_json,
)
from conformaindic.validation import validate_choice_response
from . import approval
from .journal import JOURNAL
from .prism_request import Manifest, QUESTION, worker_digest
from .prism_runner import _check_response
from .prism_view import EvidenceReceipt, Provenance, present


def save_receipt(session, manifest, view, record, raw: bytes) -> None:
    approval.check(view.provenance is Provenance.LIVE_API and record.provenance.source_kind == "live_api")
    payload = canonical_json_bytes({
        "manifest_sha256": manifest.digest, "receipt": asdict(view.receipt),
        "provenance": record.provenance.to_dict(), "response_base64": b64encode(raw).decode("ascii"),
    })
    approval.check(session.key.encode("ascii") not in raw and session.key.encode("ascii") not in payload)
    approval.save(session.root / "prism-result.json", payload)


def read_receipt(manifest: Manifest):
    root, _ = approval._record("prism", manifest.digest, worker_digest())
    approval.check(not (root / "prism.pending").exists())
    approval.check(approval.read_private(root / "prism.completed", 64) == manifest.digest.encode())
    data = approval.read_private(root / "prism-result.json", 131072)
    journal = approval.read_private(root / "prism" / JOURNAL, 4096).splitlines(keepends=True)
    approval.check(len(journal) == 3)
    attempt, end = (loads_strict_unique_json(row) for row in journal[1:])
    approval.check(attempt["manifest_sha256"] == manifest.digest and attempt["attempt"] == 1
                   and attempt["prior"] == approval.digest(journal[0]) and attempt["state"] == "uncertain")
    approval.check(end == {"state": "completed", "prior": approval.digest(b"".join(journal[:2])),
                           "evidence_sha256": approval.digest(data)})
    packet = loads_strict_unique_json(data)
    approval.check(packet["manifest_sha256"] == manifest.digest)
    raw = b64decode(packet["response_base64"], validate=True)
    response = httpx.Response(200, content=raw, headers={"content-type": "application/json"})
    response_hash = _check_response(response)
    parsed = loads_strict_unique_json(raw)
    provenance = ResponseProvenance.from_dict(packet["provenance"])
    approval.check(provenance.source_kind == "live_api" and provenance.provider == "sarvam-ai"
                   and provenance.raw_response_sha256 == sha256_canonical(parsed)
                   and provenance.request_id == parsed.get("request_id"))
    record = from_validated_choice_decision(
        validate_choice_response(parsed, QUESTION, MASSIVE_60_INTENTS),
        record_id=str(manifest.request.request_id), language=manifest.request.language,
        taxonomy_id=TAXONOMY_ID_INTENTS_60, provenance=provenance,
    )
    row = manifest.payload()
    receipt = EvidenceReceipt(row["operation_id"], manifest.digest, row["input_sha256"], row["prompt_sha256"],
                              row["taxonomy_sha256"], response_hash, row["model"], provenance.timestamp_utc,
                              1, Provenance.LIVE_API)
    approval.check(canonical_json_bytes(packet["receipt"]) == canonical_json_bytes(asdict(receipt)))
    return present(manifest.request, record, receipt), provenance
