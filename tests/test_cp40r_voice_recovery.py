"""Regression tests for CP40-R voice recovery, user-friendly errors, and live-server hardening."""

from __future__ import annotations

import json
import os
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import httpx
import pytest

from conformaindic.data.taxonomy import MASSIVE_18_SCENARIO_CRITERIA
from conformaindic.integrations.fixtures import fixture_prism_response
from conformaindic.science.p0_evidence import APPROVED_PLAN_SHA256
from conformaindic.live_server import make_live_handler
from conformaindic.viveka_live import LiveSessionController, dispatch_live_api
from conformaindic.web_adapter import AdapterRequestError, dispatch_api, parse_strict_json_bytes


@pytest.fixture(autouse=True)
def _restore_live_env_vars() -> None:
    """Prevent dispatch_api()'s _strip_live_env() from leaking across tests."""
    prev_offline = os.environ.get("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY")
    prev_key = os.environ.get("SARVAM_API_KEY")
    yield
    if prev_offline is None:
        os.environ.pop("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY", None)
    else:
        os.environ["CONFORMAINDIC_PUBLIC_OFFLINE_ONLY"] = prev_offline
    if prev_key is None:
        os.environ.pop("SARVAM_API_KEY", None)
    else:
        os.environ["SARVAM_API_KEY"] = prev_key

FORBIDDEN_INTERNAL_TERMS = (
    "Unknown V2 POST endpoint",
    "Unknown V2 GET endpoint",
    "Unknown live endpoint",
    "CONFORMAINDIC_LIVE_MODE",
    "live_server",
    "CP38",
    "CP40",
)


def _assert_user_friendly_message(message: str) -> None:
    for term in FORBIDDEN_INTERNAL_TERMS:
        assert term not in message, f"Internal term {term!r} leaked in user message: {message!r}"


@pytest.mark.parametrize("locale", ["ta-IN", "hi-IN", "kn-IN", "en-US"])
def test_cp40r_offline_voice_full_journey(locale: str) -> None:
    status, preview = dispatch_api("POST", "/api/v2/voice/transcribe", {"locale": locale, "sample_id": "transfer"})
    assert status == 200
    assert preview["status"] == "TRANSCRIPT_READY"
    assert preview["audio_received"] is False
    assert preview["is_live"] is False
    assert preview["requires_confirmation"] is True
    assert preview["transcript"]
    assert preview["clarification_options"]

    choice_id = preview["clarification_options"][0]["id"]
    base = {
        "locale": locale,
        "sample_id": preview["sample_id"],
        "transcript_sha256": preview["transcript_sha256"],
        "choice_id": choice_id,
    }
    unconfirmed_status, unconfirmed = dispatch_api("POST", "/api/v2/voice/respond", {**base, "confirmed": False})
    assert unconfirmed_status == 409
    assert unconfirmed["error_code"] == "CONFIRMATION_REQUIRED"

    bad_digest_status, bad_digest = dispatch_api(
        "POST",
        "/api/v2/voice/respond",
        {**base, "transcript_sha256": "0" * 64, "confirmed": True},
    )
    assert bad_digest_status == 409
    assert bad_digest["error_code"] == "STALE_STATE"

    ok_status, reply = dispatch_api("POST", "/api/v2/voice/respond", {**base, "confirmed": True})
    assert ok_status == 200
    assert reply["status"] == "RESPONDED"
    assert reply["response_text"]
    assert reply["audio"] is None
    assert reply["audio_status"] == "UNAVAILABLE"
    assert reply["external_action_taken"] is False
    assert reply["external_execution"] is False

    # Raw audio rejected cleanly without touching any provider
    rej_status, rej = dispatch_api("POST", "/api/v2/voice/transcribe", {"locale": locale, "audio_base64": "c2FtcGxl"})
    assert rej_status == 200
    assert rej["status"] == "UNAVAILABLE"
    assert rej["transcript"] is None
    assert rej["retry_allowed"] is False


def test_cp40r_error_messages_hide_internal_terms() -> None:
    st_get, get_err = dispatch_api("GET", "/api/v2/nonexistent-route")
    assert st_get == 404
    assert get_err["error_code"] == "NOT_FOUND"
    _assert_user_friendly_message(get_err["message"])

    st_post, post_err = dispatch_api("POST", "/api/v2/nonexistent-route", {})
    assert st_post == 404
    assert post_err["error_code"] == "NOT_FOUND"
    _assert_user_friendly_message(post_err["message"])

    st_live_off, live_off = dispatch_api("POST", "/api/v2/live/playground/analyze", {"consent_live_api": True})
    assert st_live_off == 503
    assert live_off["error_code"] == "LIVE_MODE_DISABLED"
    _assert_user_friendly_message(live_off["message"])

    ctrl = LiveSessionController(allow_live_override=False, api_key_override=None)
    st_ctrl_off, ctrl_off = ctrl.analyze_playground({"text": "hi", "locale": "en-US", "consent_live_api": True})
    assert st_ctrl_off == 503
    _assert_user_friendly_message(ctrl_off["message"])

    ctrl_nokey = LiveSessionController(allow_live_override=True, api_key_override="")
    st_nokey, nokey = ctrl_nokey.analyze_playground({"text": "hi", "locale": "en-US", "consent_live_api": True})
    assert st_nokey == 503
    _assert_user_friendly_message(nokey["message"])
    assert "SARVAM_API_KEY" not in nokey["message"]

    st_live_404, live_404 = dispatch_live_api("POST", "/api/v2/live/nonexistent", {}, controller=ctrl) or (0, {})
    assert st_live_404 == 404
    _assert_user_friendly_message(live_404["message"])


def test_cp40r_exhausted_ledger_reports_budget_exhausted_not_ready(tmp_path: Path) -> None:
    ledger = tmp_path / "exhausted.jsonl"
    rows = [
        {"product": "prism", "attempt_index": 1, "limit": 1, "event": "pre_send_reservation"},
        {"product": "sarvam_105b", "attempt_index": 1, "limit": 1, "event": "pre_send_reservation"},
        {"product": "saaras", "attempt_index": 1, "limit": 1, "event": "pre_send_reservation"},
        {"product": "bulbul", "attempt_index": 1, "limit": 1, "event": "pre_send_reservation"},
    ]
    ledger.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    ctrl = LiveSessionController(
        allow_live_override=True,
        api_key_override="sk-dummy-not-used",
        max_prism_calls=1,
        max_105b_calls=1,
        max_stt_calls=1,
        max_tts_calls=1,
        ledger_path=ledger,
    )
    status, caps = ctrl.capabilities()
    assert status == 200
    assert caps["live_ready"] is False
    assert caps["reason"] == "BUDGET_EXHAUSTED"
    assert all(v == 0 for v in caps["calls_remaining"].values())


def test_cp40r_parse_strict_json_supports_custom_max_bytes() -> None:
    large_b64 = "A" * 80_000
    raw = json.dumps({"audio_base64": large_b64}).encode("utf-8")
    with pytest.raises(AdapterRequestError):
        parse_strict_json_bytes(raw)
    parsed = parse_strict_json_bytes(raw, max_bytes=100_000)
    assert len(parsed["audio_base64"]) == 80_000
    with pytest.raises(AdapterRequestError):
        parse_strict_json_bytes(b'{"a":1,"a":2}', max_bytes=100_000)


def test_cp40r_live_server_security_headers_and_content_type() -> None:
    ctrl = LiveSessionController(allow_live_override=False, api_key_override=None)
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        make_live_handler(controller=ctrl, static_dir=None, allowed_origins=("http://localhost:5173",)),
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/v2/live/capabilities", timeout=5) as resp:
            assert resp.status == 200
            assert resp.headers.get("X-Frame-Options") == "DENY"
            assert resp.headers.get("Referrer-Policy") == "no-referrer"
            assert "default-src 'self'" in (resp.headers.get("Content-Security-Policy") or "")
            assert resp.headers.get("X-Content-Type-Options") == "nosniff"
            caps = json.loads(resp.read().decode("utf-8"))
            assert caps["live_ready"] is False
            assert caps["approved_plan_sha256"] is None

        # Reject non-JSON Content-Type on POST
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/v2/voice/transcribe",
            data=b'{"locale":"ta-IN","sample_id":"transfer"}',
            method="POST",
            headers={"Content-Type": "text/plain"},
        )
        with pytest.raises(urllib.error.HTTPError) as exc_info:
            urllib.request.urlopen(req, timeout=5)
        assert exc_info.value.code == 415

        # Scientific hold & offline route delegation still work cleanly
        req_ok = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/v2/voice/transcribe",
            data=b'{"locale":"ta-IN","sample_id":"transfer"}',
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req_ok, timeout=5) as resp_ok:
            assert resp_ok.status == 200
            body_ok = json.loads(resp_ok.read().decode("utf-8"))
            assert body_ok["status"] == "TRANSCRIPT_READY"
            assert body_ok["can_execute_external_action"] is False
    finally:
        server.shutdown()
        server.server_close()


def test_cp40r_partial_entry_point_exhaustion_reports_budget_exhausted(tmp_path: Path) -> None:
    """If both entry points (prism + saaras) are exhausted, live_ready must be False even if bulbul has budget."""
    ledger = tmp_path / "entry_exhausted.jsonl"
    rows = [
        {"product": "prism", "attempt_index": 1, "limit": 1, "event": "pre_send_reservation"},
        {"product": "saaras", "attempt_index": 1, "limit": 1, "event": "pre_send_reservation"},
    ]
    ledger.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    ctrl = LiveSessionController(
        allow_live_override=True,
        api_key_override="sk-dummy-not-used",
        max_prism_calls=1,
        max_105b_calls=1,
        max_stt_calls=1,
        max_tts_calls=1,
        ledger_path=ledger,
    )
    status, caps = ctrl.capabilities()
    assert status == 200
    assert caps["live_ready"] is False
    assert caps["reason"] == "BUDGET_EXHAUSTED"
    assert caps["calls_remaining"]["prism"] == 0
    assert caps["calls_remaining"]["saaras"] == 0
    assert caps["calls_remaining"]["bulbul"] == 1


def test_cp40r_live_server_head_cors_spa_and_mock_ledger(tmp_path: Path) -> None:
    static_dir = tmp_path / "dist"
    static_dir.mkdir()
    (static_dir / "index.html").write_text("<!doctype html><title>Viveka</title>", encoding="utf-8")

    def mock_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v2/systemone":
            return httpx.Response(
                200,
                json=fixture_prism_response(
                    question_id="intent_classification",
                    options=list(MASSIVE_18_SCENARIO_CRITERIA.keys()),
                    winner="calendar",
                    p_top=0.58,
                    runner_up="lists",
                    p_second=0.28,
                ),
            )
        if request.url.path == "/speech-to-text":
            return httpx.Response(200, json={"request_id": "stt-1", "transcript": "test", "language_code": "en-IN"})
        return httpx.Response(404)

    ledger = tmp_path / "mock_ledger.jsonl"
    client = httpx.Client(transport=httpx.MockTransport(mock_handler))
    ctrl = LiveSessionController(
        http_client=client,
        allow_live_override=True,
        api_key_override="sk-mock-key",
        max_prism_calls=1,
        max_stt_calls=1,
        ledger_path=ledger,
    )
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        make_live_handler(controller=ctrl, static_dir=static_dir, allowed_origins=("https://viveka.example",)),
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        # HEAD health check & SPA fallback
        head_api = urllib.request.Request(f"http://127.0.0.1:{port}/api/v2/live/capabilities", method="HEAD")
        with urllib.request.urlopen(head_api, timeout=5) as resp:
            assert resp.status == 200
            assert resp.read() == b""
            assert resp.headers.get("X-Frame-Options") == "DENY"

        head_spa = urllib.request.Request(f"http://127.0.0.1:{port}/voice", method="HEAD")
        with urllib.request.urlopen(head_spa, timeout=5) as resp:
            assert resp.status == 200
            assert resp.read() == b""

        # CORS preflight allows configured origin and omits disallowed origin
        opt_ok = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/v2/live/playground/analyze",
            method="OPTIONS",
            headers={"Origin": "https://viveka.example"},
        )
        with urllib.request.urlopen(opt_ok, timeout=5) as resp:
            assert resp.status == 204
            assert resp.headers.get("Access-Control-Allow-Origin") == "https://viveka.example"

        opt_bad = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/v2/live/playground/analyze",
            method="OPTIONS",
            headers={"Origin": "https://evil.example"},
        )
        with urllib.request.urlopen(opt_bad, timeout=5) as resp:
            assert resp.status == 204
            assert resp.headers.get("Access-Control-Allow-Origin") is None

        # First live analyze succeeds with mock transport and consumes ledger cap
        req1 = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/v2/live/playground/analyze",
            data=json.dumps({"text": "remind me", "locale": "en-US", "consent_live_api": True}).encode("utf-8"),
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req1, timeout=5) as resp:
            assert resp.status == 200
            body1 = json.loads(resp.read().decode("utf-8"))
            assert body1["status"] == "READY"
            assert body1["external_action_taken"] is False

        # Second live analyze hits exhausted cap (429) without touching transport
        req2 = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/v2/live/playground/analyze",
            data=json.dumps({"text": "second try", "locale": "en-US", "consent_live_api": True}).encode("utf-8"),
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with pytest.raises(urllib.error.HTTPError) as exc_info:
            urllib.request.urlopen(req2, timeout=5)
        assert exc_info.value.code == 429
    finally:
        server.shutdown()
        server.server_close()


def test_cp40r_scientific_holds_preserved() -> None:
    assert APPROVED_PLAN_SHA256 is None
    st, evidence = dispatch_api("GET", "/api/v2/research/evidence")
    assert st == 200
    assert evidence["approved_plan_sha256"] is None
    assert evidence["protocol"]["hard_max_calls_pilot"] == 48
