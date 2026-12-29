"""CP44 production packaging, security hardening, and deployment-readiness tests.

All provider interactions use ``httpx.MockTransport`` — zero outbound network calls.
"""

from __future__ import annotations

import base64
import io
import json
import os
import subprocess
import sys
import threading
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from http.server import ThreadingHTTPServer
from pathlib import Path

import httpx
import pytest

from conformaindic.data.taxonomy import MASSIVE_18_SCENARIO_CRITERIA
from conformaindic.integrations.fixtures import fixture_prism_response
from conformaindic.live_server import (
    _origin_matches_allowed,
    make_live_handler,
    parse_expires_at_utc,
    validate_remote_live_config,
)
from conformaindic.viveka_live import LiveSessionController, LIVE_PRISM_QUESTION_ID
from conformaindic.web_adapter import create_server

REPO_ROOT = Path(__file__).resolve().parents[1]
ENTRYPOINT = REPO_ROOT / "scripts" / "production_entrypoint.py"

ALL_APP_ROUTES = (
    "/",
    "/playground",
    "/stories",
    "/stories/transfer",
    "/lab",
    "/showcase",
    "/voice",
    "/languages",
    "/research",
    "/demo",
)


def _mock_prism_and_doc_client() -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v2/systemone":
            return httpx.Response(
                200,
                json=fixture_prism_response(
                    question_id=LIVE_PRISM_QUESTION_ID,
                    options=list(MASSIVE_18_SCENARIO_CRITERIA.keys()),
                    winner="calendar",
                    p_top=0.61,
                    runner_up="lists",
                    p_second=0.25,
                ),
            )
        if request.url.path.endswith("/parse"):
            return httpx.Response(200, json={"job_id": "job-cp44", "status": "pending"})
        if request.url.path.endswith("/status"):
            return httpx.Response(200, json={"status": "completed"})
        if request.url.path.endswith("/results"):
            return httpx.Response(
                200,
                json={
                    "job_id": "job-cp44",
                    "type": "digitise",
                    "status": "completed",
                    "usage": {"pages_processed": 1},
                    "documents": [
                        {"pages": [{"page_num": 1, "blocks": [{"text": "Schedule meeting", "reading_order": 1}]}]}
                    ],
                },
            )
        return httpx.Response(404, json={"error": "unexpected"})

    return httpx.Client(transport=httpx.MockTransport(handler))


def _make_png_b64() -> str:
    image = pytest.importorskip("PIL.Image")
    buf = io.BytesIO()
    image.new("RGB", (8, 8)).save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _http_get(url: str) -> tuple[int, dict[str, str], bytes]:
    try:
        with urllib.request.urlopen(url, timeout=5) as resp:
            return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read()
    except urllib.error.HTTPError as err:
        return err.code, {k.lower(): v for k, v in err.headers.items()}, err.read()


def _http_post(url: str, body: dict, headers: dict[str, str] | None = None) -> tuple[int, dict]:
    hdrs = {"Content-Type": "application/json"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        method="POST",
        headers=hdrs,
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read().decode("utf-8"))


def test_parse_expires_at_utc_and_remote_config(tmp_path: Path) -> None:
    future = (datetime.now(timezone.utc) + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    epoch = parse_expires_at_utc(future)
    assert epoch > datetime.now(timezone.utc).timestamp()

    for bad in ("", "   ", "not-a-date", "2026-12-30T12:00:00"):
        with pytest.raises(ValueError, match="LIVE_EXPIRES_AT_UTC"):
            parse_expires_at_utc(bad)

    validate_remote_live_config(
        host="0.0.0.0",
        allow_remote=True,
        access_token="t" * 24,
        ledger_path=str(tmp_path / "judge.jsonl"),
        max_global_est_inr="15.00",
        expires_at_utc=future,
    )
    with pytest.raises(ValueError, match="LIVE_EXPIRES_AT_UTC"):
        validate_remote_live_config(
            host="0.0.0.0",
            allow_remote=True,
            access_token="t" * 24,
            ledger_path=str(tmp_path / "judge.jsonl"),
            max_global_est_inr="15.00",
            expires_at_utc="2026-12-30T12:00:00",
        )


def test_origin_matches_allowed_loopback_and_https() -> None:
    # Loopback exact http match preserved
    assert _origin_matches_allowed(
        "http://127.0.0.1:8795", "127.0.0.1:8795", ("127.0.0.1:8795",), operational=True, require_origin=True
    )
    assert not _origin_matches_allowed(
        "https://evil.example", "127.0.0.1:8795", ("127.0.0.1:8795",), operational=True, require_origin=True
    )
    # Public HTTPS exact origin match
    assert _origin_matches_allowed(
        "https://viveka.onrender.com",
        "viveka.onrender.com",
        ("https://viveka.onrender.com",),
        operational=False,
        require_origin=True,
    )
    # HTTP downgrade rejected for public host
    assert not _origin_matches_allowed(
        "http://viveka.onrender.com",
        "viveka.onrender.com",
        ("https://viveka.onrender.com",),
        operational=False,
        require_origin=True,
    )
    # Case-insensitive scheme/host match permitted
    assert _origin_matches_allowed(
        "HTTPS://Viveka.OnRender.COM/",
        "VIVEKA.onrender.com",
        ("https://viveka.onrender.com",),
        operational=False,
        require_origin=True,
    )
    # Missing Origin rejected when require_origin=True
    assert not _origin_matches_allowed(
        None,
        "viveka.onrender.com",
        ("https://viveka.onrender.com",),
        operational=False,
        require_origin=True,
    )
    # Missing Origin permitted when require_origin=False (e.g. non-browser API tests)
    assert _origin_matches_allowed(
        None,
        "viveka.onrender.com",
        ("https://viveka.onrender.com",),
        operational=False,
        require_origin=False,
    )


def test_offline_server_health_spa_routes_and_live_block(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CONFORMAINDIC_ENABLE_HSTS", "1")
    fake_dist = tmp_path / "dist"
    fake_dist.mkdir()
    (fake_dist / "index.html").write_text("<!doctype html><html><body>viveka-v2</body></html>", encoding="utf-8")
    (fake_dist / "assets").mkdir()
    (fake_dist / "assets" / "app.js").write_text("console.log('ok');", encoding="utf-8")

    server = create_server(host="127.0.0.1", port=0, static_dir=fake_dist)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{server.server_address[1]}"
        st_h, hdrs_h, body_h = _http_get(f"{base}/healthz")
        assert st_h == 200 and json.loads(body_h)["ok"] is True
        assert hdrs_h.get("strict-transport-security") == "max-age=31536000; includeSubDomains"
        assert hdrs_h.get("x-content-type-options") == "nosniff"
        assert hdrs_h.get("permissions-policy") == "microphone=(), camera=(), geolocation=()"

        st_r, _hdrs_r, body_r = _http_get(f"{base}/readyz")
        ready = json.loads(body_r)
        assert st_r == 200 and ready["ok"] is True and ready["live_ready"] is False

        for route in ALL_APP_ROUTES:
            st_p, _hdrs_p, body_p = _http_get(f"{base}{route}")
            assert st_p == 200 and b"viveka-v2" in body_p, f"SPA route failed: {route}"

        st_miss, _h_m, _b_m = _http_get(f"{base}/assets/missing.js")
        assert st_miss == 404

        st_live, live_body = _http_post(
            f"{base}/api/v2/live/playground/analyze",
            {"text": "hello", "locale": "en-US", "consent_live_api": True},
        )
        assert st_live == 503 and live_body["error_code"] == "LIVE_MODE_DISABLED"
    finally:
        server.shutdown()
        server.server_close()


def test_live_server_origin_expiry_strict_media_and_doc_error_codes(tmp_path: Path) -> None:
    token = "cp44-judge-token-0123456789abcdef"
    ledger = tmp_path / "judge_ledger.jsonl"
    ctrl = LiveSessionController(
        http_client=_mock_prism_and_doc_client(),
        allow_live_override=True,
        api_key_override="sk-cp44-never-leak",
        access_token_override=token,
        expires_at=datetime.now(timezone.utc).timestamp() + 3600,
        max_prism_calls=3,
        max_doc_ai_calls=2,
        max_tts_calls=2,
        max_global_est_inr=0.50,  # Below ₹1.00 doc_ai reserve, above ₹0.05 prism reserve
        ledger_path=ledger,
        enforce_doc_validation=True,
        max_tts_chars_override=250,
    )
    # Missing ledger reset branch includes doc_ai key
    ctrl._sync_from_ledger_locked()
    assert "doc_ai" in ctrl.calls_used and ctrl.calls_used["doc_ai"] == 0

    # doc_ai blocked by global spend cap reports GLOBAL_SPEND_CAP (not SESSION_BUDGET_CAP)
    png_b64 = _make_png_b64()
    st_cap, r_cap = ctrl.extract_document(
        {
            "file_base64": png_b64,
            "filename": "note.png",
            "content_type": "image/png",
            "language": "en-US",
            "consent_live_api": True,
            "consent_document_processing": True,
        }
    )
    assert st_cap == 429 and r_cap["error_code"] == "GLOBAL_SPEND_CAP"

    # Strict TTS length cap enforced when max_tts_chars_override=250
    st_tts, r_tts = ctrl.synthesize_voice(
        {
            "language_code": "en-IN",
            "approved_text": "Advisory note: " + ("x" * 260),
            "consent_live_api": True,
        }
    )
    assert st_tts == 400 and r_tts["error_code"] == "SPEECH_SCRIPT_TOO_LONG"

    # HTTPS Origin enforcement via live_server handler
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        make_live_handler(
            controller=ctrl,
            static_dir=None,
            allowed_origins=("https://viveka.onrender.com",),
            require_origin=True,
        ),
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{server.server_address[1]}"
        st_r, _h, body_r = _http_get(f"{base}/readyz")
        ready = json.loads(body_r)
        assert st_r == 200 and ready["mode"] == "LIVE_CAPABLE" and ready["live_ready"] is True
        assert token not in body_r.decode()
        assert "sk-cp44-never-leak" not in body_r.decode()

        # Cross-origin rejected before auth/body
        st_xo, r_xo = _http_post(
            f"{base}/api/v2/live/playground/analyze",
            {"text": "hi", "locale": "en-US", "consent_live_api": True},
            headers={"Authorization": f"Bearer {token}", "Origin": "https://attacker.example"},
        )
        assert st_xo == 403 and r_xo["error_code"] == "ORIGIN_DENIED"

        # Missing Origin rejected when require_origin=True
        st_no_o, r_no_o = _http_post(
            f"{base}/api/v2/live/playground/analyze",
            {"text": "hi", "locale": "en-US", "consent_live_api": True},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert st_no_o == 403 and r_no_o["error_code"] == "ORIGIN_DENIED"

        # Exact matching HTTPS Origin + Host allowed
        st_ok, r_ok = _http_post(
            f"{base}/api/v2/live/playground/analyze",
            {"text": "book meeting", "locale": "en-US", "consent_live_api": True},
            headers={
                "Authorization": f"Bearer {token}",
                "Origin": "https://viveka.onrender.com",
                "Host": "viveka.onrender.com",
            },
        )
        assert st_ok == 200 and r_ok["status"] == "READY"

        # Concurrent requests respect shared global cap across restarted controllers
        ctrl2 = LiveSessionController(
            http_client=_mock_prism_and_doc_client(),
            allow_live_override=True,
            api_key_override="sk-cp44-never-leak",
            access_token_override=token,
            expires_at=datetime.now(timezone.utc).timestamp() + 3600,
            max_prism_calls=3,
            max_global_est_inr=5.0,
            ledger_path=ledger,
        )
        assert ctrl2.capabilities()[1]["calls_used"]["prism"] == 1
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(
                pool.map(
                    lambda c: c.analyze_playground({"text": "race", "locale": "en-US", "consent_live_api": True})[0],
                    [ctrl, ctrl2, ctrl, ctrl2],
                )
            )
        assert results.count(200) == 2
        assert results.count(429) == 2

        # Expired authorization keeps /readyz healthy (offline fallback) with live_ready=False
        ctrl.expires_at = datetime.now(timezone.utc).timestamp() - 10
        st_exp_r, _h2, body_exp_r = _http_get(f"{base}/readyz")
        ready_exp = json.loads(body_exp_r)
        assert st_exp_r == 200 and ready_exp["live_ready"] is False and ready_exp["reason"] == "AUTHORIZATION_EXPIRED"

        # Expired doc_ai fails closed with 403 AUTHORIZATION_EXPIRED
        st_doc_exp, r_doc_exp = ctrl.extract_document(
            {
                "file_base64": png_b64,
                "filename": "note.png",
                "content_type": "image/png",
                "language": "en-US",
                "consent_live_api": True,
                "consent_document_processing": True,
            }
        )
        assert st_doc_exp == 403 and r_doc_exp["error_code"] == "AUTHORIZATION_EXPIRED"
    finally:
        server.shutdown()
        server.server_close()


def test_production_entrypoint_fail_closed_guards(tmp_path: Path) -> None:
    base_env = {"PATH": os.environ.get("PATH", ""), "HOME": str(tmp_path)}

    # Contradictory offline + live flag rejected
    p1 = subprocess.run(
        [sys.executable, str(ENTRYPOINT)],
        env={**base_env, "VIVEKA_DEPLOY_MODE": "offline", "CONFORMAINDIC_LIVE_MODE": "1"},
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert p1.returncode == 2 and "contradictory" in p1.stderr

    # Live mode without expiry rejected
    p2 = subprocess.run(
        [sys.executable, str(ENTRYPOINT)],
        env={
            **base_env,
            "VIVEKA_DEPLOY_MODE": "live",
            "CONFORMAINDIC_LIVE_MODE": "1",
            "CONFORMAINDIC_ALLOW_REMOTE_LIVE": "1",
            "SARVAM_API_KEY": "placeholder-not-real",
            "LIVE_ACCESS_TOKEN": "a" * 24,
            "LIVE_SESSION_LEDGER_PATH": str(tmp_path / "ledger.jsonl"),
            "LIVE_GLOBAL_MAX_EST_INR": "5.00",
        },
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert p2.returncode == 2 and "LIVE_EXPIRES_AT_UTC" in p2.stderr

    # Live mode with missing ledger dir rejected
    future = (datetime.now(timezone.utc) + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    p3 = subprocess.run(
        [sys.executable, str(ENTRYPOINT)],
        env={
            **base_env,
            "VIVEKA_DEPLOY_MODE": "live",
            "CONFORMAINDIC_LIVE_MODE": "1",
            "CONFORMAINDIC_ALLOW_REMOTE_LIVE": "1",
            "SARVAM_API_KEY": "placeholder-not-real",
            "LIVE_ACCESS_TOKEN": "a" * 24,
            "LIVE_SESSION_LEDGER_PATH": str(tmp_path / "missing-dir" / "ledger.jsonl"),
            "LIVE_GLOBAL_MAX_EST_INR": "5.00",
            "LIVE_EXPIRES_AT_UTC": future,
            "CONFORMAINDIC_CORS_ORIGINS": "https://viveka.onrender.com",
        },
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert p3.returncode == 2 and "ledger directory" in p3.stderr

    # Unknown mode rejected
    p4 = subprocess.run(
        [sys.executable, str(ENTRYPOINT)],
        env={**base_env, "VIVEKA_DEPLOY_MODE": "staging"},
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert p4.returncode == 2 and "unknown VIVEKA_DEPLOY_MODE" in p4.stderr

    # Live mode without CONFORMAINDIC_CORS_ORIGINS rejected (prevents silent 403 outage)
    p5 = subprocess.run(
        [sys.executable, str(ENTRYPOINT)],
        env={
            **base_env,
            "VIVEKA_DEPLOY_MODE": "live",
            "CONFORMAINDIC_LIVE_MODE": "1",
            "CONFORMAINDIC_ALLOW_REMOTE_LIVE": "1",
            "SARVAM_API_KEY": "placeholder-not-real",
            "LIVE_ACCESS_TOKEN": "a" * 24,
            "LIVE_SESSION_LEDGER_PATH": str(tmp_path / "ledger.jsonl"),
            "LIVE_GLOBAL_MAX_EST_INR": "5.00",
            "LIVE_EXPIRES_AT_UTC": future,
        },
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert p5.returncode == 2 and "CONFORMAINDIC_CORS_ORIGINS" in p5.stderr

    # Wildcard and non-HTTPS CORS origins rejected
    for bad_origin in ("*", "https://*.onrender.com", "http://viveka.onrender.com", "https://viveka.onrender.com/path"):
        p_bad = subprocess.run(
            [sys.executable, str(ENTRYPOINT)],
            env={
                **base_env,
                "VIVEKA_DEPLOY_MODE": "live",
                "CONFORMAINDIC_LIVE_MODE": "1",
                "CONFORMAINDIC_ALLOW_REMOTE_LIVE": "1",
                "SARVAM_API_KEY": "placeholder-not-real",
                "LIVE_ACCESS_TOKEN": "a" * 24,
                "LIVE_SESSION_LEDGER_PATH": str(tmp_path / "ledger.jsonl"),
                "LIVE_GLOBAL_MAX_EST_INR": "5.00",
                "LIVE_EXPIRES_AT_UTC": future,
                "CONFORMAINDIC_CORS_ORIGINS": bad_origin,
            },
            capture_output=True,
            text=True,
            timeout=10,
        )
        assert p_bad.returncode == 2 and "CONFORMAINDIC_CORS_ORIGINS" in p_bad.stderr, bad_origin

    # Invalid PORT and non-integer/out-of-range quota rejected
    p_port = subprocess.run(
        [sys.executable, str(ENTRYPOINT)],
        env={**base_env, "VIVEKA_DEPLOY_MODE": "offline", "PORT": "not-a-port"},
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert p_port.returncode == 2 and "PORT" in p_port.stderr

    p_cap = subprocess.run(
        [sys.executable, str(ENTRYPOINT)],
        env={
            **base_env,
            "VIVEKA_DEPLOY_MODE": "live",
            "CONFORMAINDIC_LIVE_MODE": "1",
            "CONFORMAINDIC_ALLOW_REMOTE_LIVE": "1",
            "SARVAM_API_KEY": "placeholder-not-real",
            "LIVE_ACCESS_TOKEN": "a" * 24,
            "LIVE_SESSION_LEDGER_PATH": str(tmp_path / "ledger.jsonl"),
            "LIVE_GLOBAL_MAX_EST_INR": "5.00",
            "LIVE_EXPIRES_AT_UTC": future,
            "CONFORMAINDIC_CORS_ORIGINS": "https://viveka.onrender.com",
            "LIVE_SESSION_MAX_PRISM_CALLS": "abc",
        },
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert p_cap.returncode == 2 and "LIVE_SESSION_MAX_PRISM_CALLS" in p_cap.stderr

    # Symlink ledger path rejected
    link = tmp_path / "link.jsonl"
    link.symlink_to(tmp_path / "real.jsonl")
    p_sym = subprocess.run(
        [sys.executable, str(ENTRYPOINT)],
        env={
            **base_env,
            "VIVEKA_DEPLOY_MODE": "live",
            "CONFORMAINDIC_LIVE_MODE": "1",
            "CONFORMAINDIC_ALLOW_REMOTE_LIVE": "1",
            "SARVAM_API_KEY": "placeholder-not-real",
            "LIVE_ACCESS_TOKEN": "a" * 24,
            "LIVE_SESSION_LEDGER_PATH": str(link),
            "LIVE_GLOBAL_MAX_EST_INR": "5.00",
            "LIVE_EXPIRES_AT_UTC": future,
            "CONFORMAINDIC_CORS_ORIGINS": "https://viveka.onrender.com",
        },
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert p_sym.returncode == 2 and "regular file path" in p_sym.stderr


def test_expiry_race_returns_403_across_all_products_and_105b_advisory() -> None:
    import time

    ctrl = LiveSessionController(
        http_client=_mock_prism_and_doc_client(),
        allow_live_override=True,
        api_key_override="sk-cp44-never-leak",
        max_prism_calls=5,
        max_105b_calls=5,
        max_stt_calls=5,
        max_tts_calls=5,
        max_doc_ai_calls=5,
        expires_at=time.time() + 60,
    )
    # Simulate expiry crossing right between _check_gate() and _reserve_call().
    ctrl._check_gate = lambda **_kw: None  # type: ignore[method-assign]
    ctrl.expires_at = time.time() - 1

    st_p, r_p = ctrl.analyze_playground({"text": "hi", "locale": "en-US", "consent_live_api": True})
    assert st_p == 403 and r_p["error_code"] == "AUTHORIZATION_EXPIRED"

    st_stt, r_stt = ctrl.transcribe_voice(
        {"language_code": "en-IN", "audio_base64": "UklGRg==", "consent_live_api": True, "consent_audio_processing": True}
    )
    assert st_stt == 403 and r_stt["error_code"] == "AUTHORIZATION_EXPIRED"

    st_tts, r_tts = ctrl.synthesize_voice(
        {"language_code": "en-IN", "approved_text": "Advisory check note", "consent_live_api": True}
    )
    assert st_tts == 403 and r_tts["error_code"] == "AUTHORIZATION_EXPIRED"

    # Also verify 105B advisory note reports expiry rather than session cap.
    orig_reserve = ctrl._reserve_call

    def expire_on_105b(product: str, limit: int, *, estimated_inr: float | None = None):
        if product == "sarvam_105b":
            return False, "AUTHORIZATION_EXPIRED"
        return orig_reserve(product, limit, estimated_inr=estimated_inr)

    ctrl.expires_at = time.time() + 60
    ctrl._reserve_call = expire_on_105b  # type: ignore[method-assign]
    st_adv, r_adv = ctrl.analyze_playground(
        {"text": "book meeting", "locale": "en-US", "request_advisory": True, "consent_live_api": True}
    )
    assert st_adv == 200 and r_adv["advisory_error"] == "Live authorization expired."


def test_readyz_fails_closed_when_expected_static_dir_missing(tmp_path: Path) -> None:
    missing_dist = tmp_path / "does-not-exist"
    off_server = create_server(host="127.0.0.1", port=0, static_dir=missing_dist)
    off_thread = threading.Thread(target=off_server.serve_forever, daemon=True)
    off_thread.start()
    try:
        base = f"http://127.0.0.1:{off_server.server_address[1]}"
        st_r, _h, body_r = _http_get(f"{base}/readyz")
        ready = json.loads(body_r)
        assert st_r == 503 and ready["ok"] is False and ready["static_assets_ready"] is False
    finally:
        off_server.shutdown()
        off_server.server_close()

    ctrl = LiveSessionController(allow_live_override=True, api_key_override="k", expires_at=datetime.now(timezone.utc).timestamp() + 3600)
    live_srv = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        make_live_handler(controller=ctrl, static_dir=missing_dist),
    )
    live_thread = threading.Thread(target=live_srv.serve_forever, daemon=True)
    live_thread.start()
    try:
        base = f"http://127.0.0.1:{live_srv.server_address[1]}"
        st_r, _h, body_r = _http_get(f"{base}/readyz")
        ready = json.loads(body_r)
        assert st_r == 503 and ready["ok"] is False and ready["static_assets_ready"] is False
    finally:
        live_srv.shutdown()
        live_srv.server_close()


def test_live_post_serialized_against_offline_env_strip_in_non_operational_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    import time

    from conformaindic.integrations.common import enforce_live_gate
    from conformaindic.live_server import _dispatch_offline_preserving_live_env

    monkeypatch.delenv("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY", raising=False)
    monkeypatch.setenv("SARVAM_API_KEY", "sk-cp44-race-guard-dummy")

    gate_errors: list[str] = []
    entered = threading.Event()
    release = threading.Event()

    def slow_live_dispatch(method: str, path: str, body: dict | None = None, **_kw):
        entered.set()
        release.wait(timeout=3)
        try:
            enforce_live_gate(product_name="RaceGuard", allow_live=True, http_client=None, api_key="sk-cp44-race-guard-dummy")
        except Exception as exc:
            gate_errors.append(str(exc))
        return 200, {"status": "READY"}

    monkeypatch.setattr("conformaindic.live_server.dispatch_live_api", slow_live_dispatch)

    ctrl = LiveSessionController(
        allow_live_override=True,
        api_key_override="sk-cp44-race-guard-dummy",
        access_token_override="t" * 24,
        operational=False,
        expires_at=time.time() + 3600,
    )
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        make_live_handler(controller=ctrl, static_dir=None),
    )
    srv_thread = threading.Thread(target=server.serve_forever, daemon=True)
    srv_thread.start()
    try:
        base = f"http://127.0.0.1:{server.server_address[1]}"
        post_result: list[int] = []

        def run_live_post() -> None:
            st, _b = _http_post(
                f"{base}/api/v2/live/playground/analyze",
                {"text": "hi", "locale": "en-US", "consent_live_api": True},
                headers={"Authorization": f"Bearer {'t' * 24}"},
            )
            post_result.append(st)

        def run_offline_get() -> None:
            entered.wait(timeout=2)
            _dispatch_offline_preserving_live_env("GET", "/api/v2/capabilities")

        t1 = threading.Thread(target=run_live_post)
        t2 = threading.Thread(target=run_offline_get)
        t1.start()
        t2.start()
        assert entered.wait(timeout=2)
        time.sleep(0.1)
        # GET /readyz must stay unlocked even while a live POST holds _ENV_GUARD_LOCK.
        st_r, _hr, body_r = _http_get(f"{base}/readyz")
        assert st_r == 200 and json.loads(body_r)["ok"] is True
        release.set()
        t1.join(timeout=5)
        t2.join(timeout=5)
        assert post_result == [200]
        assert gate_errors == []
    finally:
        release.set()
        server.shutdown()
        server.server_close()
