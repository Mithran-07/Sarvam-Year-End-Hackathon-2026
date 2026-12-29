import base64
import io
import json
import time

import httpx
import pytest

from conformaindic.operational import owner_controller, valid_document
from conformaindic.viveka_live import dispatch_live_api

@pytest.fixture
def owner(tmp_path, monkeypatch):
    monkeypatch.delenv("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY", raising=False)
    tmp_path.chmod(0o700)
    key = tmp_path / "provider.key"
    key.write_text("test-key")
    key.chmod(0o600)
    return owner_controller(tmp_path, activate=True)


def test_owner_resume_keeps_usage_and_never_replaces_history(owner, tmp_path):
    old = tmp_path / "cp41p_live_ledger.jsonl"
    old.write_text("frozen")
    assert owner._reserve_call("prism", 10) == (True, "OK")
    assert owner_controller(tmp_path, activate=False).capabilities()[1]["calls_remaining"]["prism"] == 9
    with pytest.raises(FileExistsError):
        owner_controller(tmp_path, activate=True)
    assert old.read_text() == "frozen"
    owner.ledger_path.unlink()
    with pytest.raises(FileNotFoundError):
        owner_controller(tmp_path, activate=False)
    with pytest.raises(FileNotFoundError):
        owner._reserve_call("prism", 10)


def test_unauthorized_and_expired_requests_never_reserve(owner):
    body = {"text": "Check my request", "locale": "en-US", "consent_live_api": True}
    path = "/api/v2/live/playground/analyze"
    assert dispatch_live_api("POST", path, body, controller=owner)[0] == 401
    owner.expires_at = time.time() - 1
    assert dispatch_live_api("POST", path, body, controller=owner,
                             provided_token=owner.access_token_override)[0] == 403
    assert owner.capabilities()[1]["reason"] == "AUTHORIZATION_EXPIRED"
    assert owner.ledger_path.read_bytes() == b""


def test_mixed_product_counts_and_spend(owner):
    for _ in range(10):
        assert owner._reserve_call("prism", 10)[0]
    assert not owner._reserve_call("prism", 10)[0]
    caps = owner.capabilities()[1]
    assert not caps["product_available"]["prism"]
    assert caps["product_available"]["doc_ai"]
    assert caps["product_available"]["saaras"]
    owner.max_global_est_inr = 0.8
    caps = owner.capabilities()[1]
    assert not caps["product_available"]["doc_ai"]
    assert caps["product_available"]["saaras"]


def test_document_rejects_unbounded_bytes_before_reservation(owner):
    pdf = pytest.importorskip("pypdf")
    for count in (1, 2, 3):
        writer = pdf.PdfWriter()
        for _ in range(count):
            writer.add_blank_page(width=100, height=100)
        buf = io.BytesIO()
        writer.write(buf)
        assert valid_document(buf.getvalue(), "application/pdf") == (count <= 2)
    assert not valid_document(buf.getvalue(), "image/png")
    assert not valid_document(b"%PDF-malformed", "application/pdf")
    status, payload = owner.extract_document({
        "file_base64": base64.b64encode(buf.getvalue()).decode(), "filename": "x.pdf",
        "content_type": "application/pdf", "language": "en-US",
        "consent_live_api": True, "consent_document_processing": True,
    })
    assert (status, payload["error_code"]) == (400, "INVALID_DOCUMENT_REQUEST")
    assert owner.ledger_path.read_bytes() == b""


def test_operational_document_roundtrip(owner):
    image = pytest.importorskip("PIL.Image")
    buf = io.BytesIO()
    image.new("RGB", (10, 10)).save(buf, format="PNG")
    calls = []
    def handler(request):
        calls.append(request.url.path)
        if request.url.path.endswith("/parse"):
            return httpx.Response(200, json={"job_id": "demo", "status": "pending"})
        if request.url.path.endswith("/status"):
            return httpx.Response(200, json={"status": "completed"})
        return httpx.Response(200, json={
            "job_id": "demo", "type": "digitise", "status": "completed",
            "usage": {"pages_processed": 1},
            "documents": [{"pages": [{"page_num": 1, "blocks": [{"text": "Hello", "reading_order": 1}]}]}],
        })
    owner.http_client = httpx.Client(transport=httpx.MockTransport(handler))
    status, payload = owner.extract_document({
        "file_base64": base64.b64encode(buf.getvalue()).decode(), "filename": "x.png",
        "content_type": "image/png", "language": "en-US",
        "consent_live_api": True, "consent_document_processing": True,
    })
    assert status == 200 and len(calls) == 3
    assert payload["requires_user_confirmation"] and not payload["trusted"]
    assert not payload["is_live"]
    assert json.loads(owner.ledger_path.read_text())["product"] == "doc_ai"
    assert "Hello" not in owner.ledger_path.read_text()
