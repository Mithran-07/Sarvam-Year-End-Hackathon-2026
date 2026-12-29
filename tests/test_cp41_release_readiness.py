"""CP41 release-readiness, security, spending-control, and canonical-contract tests.

Zero real outbound HTTP calls — uses strictly ``httpx.MockTransport``.
"""

from __future__ import annotations

import base64
import json
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import ThreadingHTTPServer
from pathlib import Path

import httpx
import pytest

from conformaindic import HARD_MAX_CALLS
from conformaindic.data.taxonomy import MASSIVE_18_SCENARIO_CRITERIA, TAXONOMY_ID_SCENARIOS_18
from conformaindic.integrations.fixtures import fixture_prism_response
from conformaindic.live_server import make_live_handler, validate_remote_live_config
from conformaindic.science.p0_evidence import APPROVED_PLAN_SHA256
from conformaindic.viveka_live import (
    LIVE_PRISM_INSTRUCTIONS,
    LIVE_PRISM_QUESTION_ID,
    LiveSessionController,
    _build_uncertified_live_contract,
    dispatch_live_api,
)
from conformaindic.web_adapter import dispatch_api


def _mock_client(
    *,
    prism_delay_s: float = 0.0,
    prism_timeout: bool = False,
    prism_status: int = 200,
    secret_echo: str = "",
) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v2/systemone":
            if prism_delay_s > 0:
                time.sleep(prism_delay_s)
            if prism_timeout:
                raise httpx.ReadTimeout("provider timed out reading response")
            if prism_status != 200:
                return httpx.Response(prism_status, json={"error": {"message": f"Fail {secret_echo}"}})
            return httpx.Response(
                200,
                json=fixture_prism_response(
                    question_id=LIVE_PRISM_QUESTION_ID,
                    options=list(MASSIVE_18_SCENARIO_CRITERIA.keys()),
                    winner="calendar",
                    p_top=0.58,
                    runner_up="lists",
                    p_second=0.31,
                ),
            )
        if request.url.path == "/v2/chat/completions":
            return httpx.Response(
                200,
                json={
                    "id": "chat-cp41-1",
                    "model": "sarvam-105b",
                    "choices": [
                        {
                            "finish_reason": "stop",
                            "message": {
                                "role": "assistant",
                                "content": (
                                    "Under contract sdc-cp40-live-uncertified, the bound outcome is REVIEW. "
                                    "This is uncertified exploratory statistical screening requiring human confirmation "
                                    "and external actions remain blocked."
                                ),
                            },
                        }
                    ],
                    "usage": {"prompt_tokens": 90, "completion_tokens": 40},
                },
            )
        if request.url.path == "/speech-to-text":
            return httpx.Response(
                200,
                json={
                    "request_id": "stt-cp41-1",
                    "transcript": "ಬೆಂಗಳೂರು ಮತ್ತು ಮೈಸೂರು",
                    "language_code": "kn-IN",
                    "language_probability": 0.96,
                },
            )
        if request.url.path == "/text-to-speech":
            return httpx.Response(
                200,
                json={"request_id": "tts-cp41-1", "audios": [base64.b64encode(b"RIFFcp41wav").decode("ascii")]},
            )
        return httpx.Response(404, json={"error": "unexpected_path"})

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_cp41_canonical_contract_eliminates_hash_and_expiry_warnings() -> None:
    contract, prompt_sha = _build_uncertified_live_contract(TAXONOMY_ID_SCENARIOS_18)
    assert contract.expires_utc is not None
    assert contract.prompt_sha256 == prompt_sha

    ctrl = LiveSessionController(http_client=_mock_client(), api_key_override="sk-cp41-test")
    st, res = ctrl.analyze_playground(
        {
            "text": "Remind me at 6 PM and add milk to my list",
            "locale": "en-US",
            "taxonomy_id": TAXONOMY_ID_SCENARIOS_18,
            "request_advisory": True,
            "consent_live_api": True,
        }
    )
    assert st == 200
    assert res["status"] == "READY"
    assert res["inference_succeeded"] is True
    assert res["backend_decision"] == "REVIEW"
    assert res["is_certified"] is False
    assert res["can_execute_external_action"] is False
    codes = {rc["code"] for rc in res["reason_codes"]}
    assert "PROMPT_HASH_MISMATCH" not in codes
    assert "MISSING_CONTRACT_EXPIRY" not in codes
    assert "LANGUAGE_RISK_SCREENING_NOT_CERTIFIED" in codes or "NON_VERIFIED_EVIDENCE_CANNOT_CERTIFY_ACCEPT" in codes

    # Receipt honesty check
    receipt = res["receipt"]
    assert receipt["provider_authenticated"] is False
    assert "NOT provider-authenticated" in receipt["trust_description"]
    assert "LOCAL" in receipt["trust"]


def test_cp41_offline_receipt_and_unavailable_semantics() -> None:
    st, ok_res = dispatch_api("POST", "/api/v2/playground/analyze", {"locale": "ta-IN", "scenario_id": "transfer-ta"})
    assert st == 200
    assert ok_res["receipt"]["provider_authenticated"] is False
    assert "NOT provider-authenticated" in ok_res["receipt"]["trust_description"]

    st_unm, unm_res = dispatch_api("POST", "/api/v2/playground/analyze", {"locale": "ta-IN", "text": "unknown custom cp41 text"})
    assert st_unm == 200
    assert unm_res["status"] == "UNAVAILABLE"
    assert unm_res["inference_succeeded"] is False
    assert unm_res["raw_top_probability"] is None


def test_cp41_judge_access_token_and_rate_limit(tmp_path: Path) -> None:
    token = "judge-token-very-secret-12345"
    ctrl = LiveSessionController(
        http_client=_mock_client(prism_status=500, secret_echo=token),
        api_key_override="sk-cp41-key",
        access_token_override=token,
        rate_limit_per_min=2,
        ledger_path=tmp_path / "ledger.jsonl",
    )
    _, caps = ctrl.capabilities()
    assert caps["auth_required"] is True
    assert token not in json.dumps(caps)

    # Missing token -> 401
    st1, r1 = dispatch_live_api(
        "POST",
        "/api/v2/live/playground/analyze",
        {"text": "hi", "locale": "en-US", "consent_live_api": True},
        controller=ctrl,
        provided_token=None,
    ) or (0, {})
    assert st1 == 401
    assert r1["error_code"] == "UNAUTHORIZED"
    assert r1["inference_succeeded"] is False

    # Wrong token -> 401
    st2, r2 = dispatch_live_api(
        "POST",
        "/api/v2/live/playground/analyze",
        {"text": "hi", "locale": "en-US", "consent_live_api": True},
        controller=ctrl,
        provided_token="wrong-token",
    ) or (0, {})
    assert st2 == 401

    # Valid token passes auth, hits mocked 500, scrubs token from error message
    st3, r3 = dispatch_live_api(
        "POST",
        "/api/v2/live/playground/analyze",
        {"text": "hi", "locale": "en-US", "consent_live_api": True},
        controller=ctrl,
        provided_token=token,
        client_key="client-a",
    ) or (0, {})
    assert st3 == 502
    assert token not in json.dumps(r3)
    assert r3["inference_succeeded"] is False

    # Second call consumes rate limit (2/min)
    st4, _ = dispatch_live_api(
        "POST",
        "/api/v2/live/playground/analyze",
        {"text": "hi2", "locale": "en-US", "consent_live_api": True},
        controller=ctrl,
        provided_token=token,
        client_key="client-a",
    ) or (0, {})
    assert st4 == 502

    # Third call within 60s -> 429 RATE_LIMIT_EXCEEDED
    st5, r5 = dispatch_live_api(
        "POST",
        "/api/v2/live/playground/analyze",
        {"text": "hi3", "locale": "en-US", "consent_live_api": True},
        controller=ctrl,
        provided_token=token,
        client_key="client-a",
    ) or (0, {})
    assert st5 == 429
    assert r5["error_code"] == "RATE_LIMIT_EXCEEDED"
    assert r5["retry_after_s"] >= 1


def test_cp41_concurrency_limit_and_timeout_semantics(tmp_path: Path) -> None:
    slow_client = _mock_client(prism_delay_s=0.25)
    ctrl_conc = LiveSessionController(
        http_client=slow_client,
        api_key_override="sk-cp41-key",
        max_concurrent_requests=1,
        rate_limit_per_min=20,
        max_prism_calls=4,
        ledger_path=tmp_path / "conc.jsonl",
    )

    def _call() -> tuple[int, dict]:
        return dispatch_live_api(
            "POST",
            "/api/v2/live/playground/analyze",
            {"text": "hello", "locale": "en-US", "consent_live_api": True},
            controller=ctrl_conc,
        ) or (0, {})

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(_call)
        time.sleep(0.05)
        f2 = pool.submit(_call)
        results = [f1.result(), f2.result()]
    statuses = sorted(r[0] for r in results)
    assert statuses == [200, 429]
    blocked = next(r[1] for r in results if r[0] == 429)
    assert blocked["error_code"] == "CONCURRENCY_LIMIT_REACHED"

    # After concurrency slot releases, subsequent call succeeds
    st_after, _ = _call()
    assert st_after == 200

    # Timeout returns 504 PROVIDER_TIMEOUT and retains pre-send ledger reservation
    timeout_ledger = tmp_path / "timeout.jsonl"
    ctrl_to = LiveSessionController(
        http_client=_mock_client(prism_timeout=True),
        api_key_override="sk-cp41-key",
        max_prism_calls=1,
        ledger_path=timeout_ledger,
    )
    st_to, r_to = ctrl_to.analyze_playground({"text": "timeout test", "locale": "en-US", "consent_live_api": True})
    assert st_to == 504
    assert r_to["error_code"] == "PROVIDER_TIMEOUT"
    assert r_to["inference_succeeded"] is False
    assert r_to["fallback_used"] is False
    assert r_to["raw_top_probability"] is None
    assert len(timeout_ledger.read_text(encoding="utf-8").splitlines()) == 1

    # Retrying after timeout is blocked by retained pre-send reservation
    st_retry, r_retry = ctrl_to.analyze_playground({"text": "retry", "locale": "en-US", "consent_live_api": True})
    assert st_retry == 429
    assert r_retry["error_code"] == "SESSION_BUDGET_CAP"


def test_cp41_concurrent_global_budget_and_inr_spend_cap(tmp_path: Path) -> None:
    ledger = tmp_path / "global_budget.jsonl"
    client = _mock_client()
    # Two separate controller instances ("sessions" / "workers") share one durable ledger with max=2
    c1 = LiveSessionController(http_client=client, api_key_override="sk-1", max_prism_calls=2, ledger_path=ledger)
    c2 = LiveSessionController(http_client=client, api_key_override="sk-1", max_prism_calls=2, ledger_path=ledger)

    def _run(ctrl: LiveSessionController) -> int:
        st, _ = ctrl.analyze_playground({"text": "race", "locale": "en-US", "consent_live_api": True})
        return st

    with ThreadPoolExecutor(max_workers=6) as pool:
        outcomes = list(pool.map(_run, [c1, c2, c1, c2, c1, c2]))
    assert outcomes.count(200) == 2
    assert outcomes.count(429) == 4
    lines = [ln for ln in ledger.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) == 2

    # Global INR spend cap blocks pre-send even if call count allows more
    spend_ledger = tmp_path / "spend.jsonl"
    c_spend = LiveSessionController(
        http_client=client,
        api_key_override="sk-1",
        max_prism_calls=10,
        max_global_est_inr=0.06,  # Allows 1 prism call (0.05 INR), blocks 2nd (0.10 > 0.06)
        ledger_path=spend_ledger,
    )
    assert c_spend.analyze_playground({"text": "one", "locale": "en-US", "consent_live_api": True})[0] == 200
    st_cap, r_cap = c_spend.analyze_playground({"text": "two", "locale": "en-US", "consent_live_api": True})
    assert st_cap == 429
    assert r_cap["error_code"] == "GLOBAL_SPEND_CAP"

    # Restarting with the same ledger cannot reset budget or spend cap
    c_restart = LiveSessionController(
        http_client=client,
        api_key_override="sk-1",
        max_prism_calls=10,
        max_global_est_inr=0.06,
        ledger_path=spend_ledger,
    )
    st_after_restart, r_after_restart = c_restart.analyze_playground(
        {"text": "three", "locale": "en-US", "consent_live_api": True}
    )
    assert st_after_restart == 429
    assert r_after_restart["error_code"] == "GLOBAL_SPEND_CAP"


def test_cp41_malformed_ledger_fails_closed(tmp_path: Path) -> None:
    bad_ledger = tmp_path / "bad.jsonl"
    bad_ledger.write_text("{not-valid-json\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Malformed durable live ledger"):
        LiveSessionController(ledger_path=bad_ledger)

    bad_inr = tmp_path / "bad_inr.jsonl"
    bad_inr.write_text(
        json.dumps({"product": "prism", "attempt_index": 1, "limit": 2, "estimated_inr_reserved": -5}) + "\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="estimated_inr_reserved"):
        LiveSessionController(ledger_path=bad_inr)


def test_cp41_remote_bind_guard_and_live_server_end_to_end(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    # Loopback always allowed
    validate_remote_live_config(host="127.0.0.1", allow_remote=False, access_token=None, ledger_path=None, max_global_est_inr=None)
    # Non-loopback refused without controls
    with pytest.raises(ValueError, match="CONFORMAINDIC_ALLOW_REMOTE_LIVE=1"):
        validate_remote_live_config(host="0.0.0.0", allow_remote=False, access_token=None, ledger_path=None, max_global_est_inr=None)
    # Non-loopback passes with all mandatory controls
    validate_remote_live_config(
        host="0.0.0.0",
        allow_remote=True,
        access_token="a" * 24,
        ledger_path=str(tmp_path / "global.jsonl"),
        max_global_est_inr="2.00",
    )

    token = "cp41-e2e-judge-secret-token"
    ledger = tmp_path / "e2e.jsonl"
    ctrl = LiveSessionController(
        http_client=_mock_client(),
        allow_live_override=True,
        api_key_override="sk-cp41-secret-api-key",
        access_token_override=token,
        max_prism_calls=1,
        max_105b_calls=1,
        max_stt_calls=1,
        max_tts_calls=1,
        max_global_est_inr=5.0,
        ledger_path=ledger,
    )
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        make_live_handler(controller=ctrl, static_dir=None, allowed_origins=("https://judge.viveka.example",)),
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        base = f"http://127.0.0.1:{port}"
        with urllib.request.urlopen(f"{base}/api/v2/live/capabilities", timeout=5) as resp:
            assert resp.headers.get("Permissions-Policy") == "microphone=(self), camera=(), geolocation=()"
            caps = json.loads(resp.read().decode("utf-8"))
            assert caps["auth_required"] is True
            assert caps["durable_ledger_configured"] is True
            assert caps["data_retention"]["durable_ledger_pii"] is False
            assert token not in json.dumps(caps)

        def _post(path: str, payload: dict, auth: str | None = None) -> tuple[int, dict]:
            headers = {"Content-Type": "application/json"}
            if auth:
                headers["Authorization"] = f"Bearer {auth}"
            req = urllib.request.Request(
                f"{base}{path}",
                data=json.dumps(payload).encode("utf-8"),
                method="POST",
                headers=headers,
            )
            try:
                with urllib.request.urlopen(req, timeout=5) as r:
                    return r.status, json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                return e.code, json.loads(e.read().decode("utf-8"))

        # Blocked without token
        st_noauth, _ = _post("/api/v2/live/voice/transcribe?leak=secret123", {"audio_base64": "YWJj", "language_code": "kn-IN", "consent_live_api": True, "consent_audio_processing": True})
        assert st_noauth == 401

        # Full Voice -> Prism+105B -> Clarify -> Bulbul flow with token
        st_stt, stt = _post(
            "/api/v2/live/voice/transcribe",
            {"audio_base64": base64.b64encode(b"RIFFtest").decode("ascii"), "filename": "clip.wav", "content_type": "audio/wav", "language_code": "kn-IN", "consent_live_api": True, "consent_audio_processing": True},
            auth=token,
        )
        assert st_stt == 200 and stt["status"] == "TRANSCRIPT_READY" and stt["inference_succeeded"] is True

        st_an, an = _post(
            "/api/v2/live/playground/analyze",
            {"text": stt["transcript"], "locale": "kn-IN", "request_advisory": True, "consent_live_api": True},
            auth=token,
        )
        assert st_an == 200 and an["status"] == "READY" and an["backend_decision"] == "REVIEW"
        assert "PROMPT_HASH_MISMATCH" not in {rc["code"] for rc in an["reason_codes"]}
        assert "MISSING_CONTRACT_EXPIRY" not in {rc["code"] for rc in an["reason_codes"]}

        st_cl, cl = _post(
            "/api/v2/live/playground/clarify",
            {"choice_id": "both", "confirmed": True, "analysis_sha256": an["receipt"]["sha256"], "locale": "kn-IN", "backend_decision": "REVIEW"},
            auth=token,
        )
        assert st_cl == 200 and cl["preserved_backend_decision"] == "REVIEW"

        st_tts, tts = _post(
            "/api/v2/live/voice/synthesize",
            {"language_code": "kn-IN", "outcome": "REVIEW", "top_label": an["top_intent_id"], "top_probability": an["raw_top_probability"], "consent_live_api": True},
            auth=token,
        )
        assert st_tts == 200 and tts["status"] == "AUDIO_READY" and tts["inference_succeeded"] is True

        # Budget now exhausted
        st_ex, ex = _post("/api/v2/live/playground/analyze", {"text": "again", "locale": "kn-IN", "consent_live_api": True}, auth=token)
        assert st_ex == 429 and ex["error_code"] == "SESSION_BUDGET_CAP"

        # Logs must contain zero secrets, query strings, or transcripts
        err_log = capsys.readouterr().err
        assert "leak=secret123" not in err_log
        assert token not in err_log
        assert "sk-cp41-secret-api-key" not in err_log
        assert stt["transcript"] not in err_log
    finally:
        server.shutdown()
        server.server_close()

    # Scientific holds intact
    assert APPROVED_PLAN_SHA256 is None
    assert HARD_MAX_CALLS == 48
    assert LIVE_PRISM_INSTRUCTIONS


def test_cp41_review_fixes_locales_nan_spoof_timeout_auth_bruteforce_and_caps(tmp_path: Path) -> None:
    import subprocess
    import sys

    # 1. validate_remote_live_config rejects non-finite INR caps
    for bad in ("nan", "inf", "-inf", "NaN"):
        with pytest.raises(ValueError, match="LIVE_GLOBAL_MAX_EST_INR"):
            validate_remote_live_config(
                host="0.0.0.0",
                allow_remote=True,
                access_token="a" * 24,
                ledger_path=str(tmp_path / "global.jsonl"),
                max_global_est_inr=bad,
            )

    # 2. Unsupported locale on live voice routes returns 400 UNSUPPORTED_LOCALE (no ValueError crash)
    ctrl = LiveSessionController(api_key_override="sk-cp41-key", allow_live_override=True)
    st_stt_loc, r_stt_loc = dispatch_live_api(
        "POST",
        "/api/v2/live/voice/transcribe",
        {"audio_base64": "UklGRg==", "language_code": "xx-ZZ", "consent_live_api": True, "consent_audio_processing": True},
        controller=ctrl,
    ) or (0, {})
    assert st_stt_loc == 400 and r_stt_loc["error_code"] == "UNSUPPORTED_LOCALE"

    st_tts_loc, r_tts_loc = dispatch_live_api(
        "POST",
        "/api/v2/live/voice/synthesize",
        {"language_code": "xx-ZZ", "outcome": "REVIEW", "consent_live_api": True},
        controller=ctrl,
    ) or (0, {})
    assert st_tts_loc == 400 and r_tts_loc["error_code"] == "UNSUPPORTED_LOCALE"

    # 3. Non-dict body returns 400 INVALID_INPUT instead of AttributeError
    st_nd, r_nd = dispatch_live_api(
        "POST",
        "/api/v2/live/playground/analyze",
        ["not", "a", "dict"],  # type: ignore[arg-type]
        controller=ctrl,
    ) or (0, {})
    assert st_nd == 400 and r_nd["error_code"] == "INVALID_INPUT"

    # 4. clarify_playground refuses spoofed backend_decision='ACCEPT'
    st_spoof, r_spoof = dispatch_live_api(
        "POST",
        "/api/v2/live/playground/clarify",
        {
            "choice_id": "top_only",
            "confirmed": True,
            "analysis_sha256": "a" * 64,
            "locale": "en-US",
            "backend_decision": "ACCEPT",
        },
        controller=ctrl,
    ) or (0, {})
    assert st_spoof == 400 and r_spoof["error_code"] == "INVALID_DECISION"

    # 5. Empty-message ReadTimeout maps to 504 PROVIDER_TIMEOUT across Prism, Saaras, Bulbul
    def _empty_timeout_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("")

    ctrl_to = LiveSessionController(
        http_client=httpx.Client(transport=httpx.MockTransport(_empty_timeout_handler)),
        api_key_override="sk-cp41-key",
    )
    assert ctrl_to.analyze_playground({"text": "hi", "locale": "en-US", "consent_live_api": True})[0] == 504
    assert (
        ctrl_to.transcribe_voice(
            {"audio_base64": "UklGRg==", "language_code": "en-IN", "consent_live_api": True, "consent_audio_processing": True}
        )[0]
        == 504
    )
    assert ctrl_to.synthesize_voice({"language_code": "en-IN", "outcome": "REVIEW", "consent_live_api": True})[0] == 504

    # 6. Rotating invalid tokens from same IP are throttled with 429 + Retry-After,
    # while a legitimate judge behind the same IP with the valid token still passes.
    valid_token = "valid-judge-token-1234567890"
    ctrl_bf = LiveSessionController(
        http_client=_mock_client(),
        api_key_override="sk-cp41-key",
        access_token_override=valid_token,
        rate_limit_per_min=2,
        ledger_path=tmp_path / "bf.jsonl",
    )
    bf_statuses = [
        (
            dispatch_live_api(
                "POST",
                "/api/v2/live/playground/analyze",
                {"text": "hi", "locale": "en-US", "consent_live_api": True},
                controller=ctrl_bf,
                provided_token=f"wrong-token-{i}",
                client_key=f"same-ip:wrong-{i}",
                client_ip_key="same-ip",
            )
            or (0, {})
        )[0]
        for i in range(4)
    ]
    assert bf_statuses == [401, 401, 429, 429]
    st_valid, _ = dispatch_live_api(
        "POST",
        "/api/v2/live/playground/analyze",
        {"text": "hi", "locale": "en-US", "consent_live_api": True},
        controller=ctrl_bf,
        provided_token=valid_token,
        client_key="same-ip:valid",
        client_ip_key="same-ip",
    ) or (0, {})
    assert st_valid == 200

    # 7. capabilities() reports live_ready=False when remaining INR cannot afford Prism or Saaras
    cap_ledger = tmp_path / "spend_caps.jsonl"
    cap_ledger.write_text(
        json.dumps({"product": "prism", "attempt_index": 1, "limit": 10, "estimated_inr_reserved": 0.05}) + "\n",
        encoding="utf-8",
    )
    ctrl_cap = LiveSessionController(
        http_client=_mock_client(),
        api_key_override="sk-cp41-key",
        max_prism_calls=10,
        max_stt_calls=10,
        max_global_est_inr=0.06,
        ledger_path=cap_ledger,
    )
    _, caps = ctrl_cap.capabilities()
    assert caps["live_ready"] is False
    assert caps["reason"] == "BUDGET_EXHAUSTED"

    # 8. live_server rejects unauthenticated POST BEFORE reading a large body
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        make_live_handler(controller=ctrl_bf, static_dir=None),
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        import http.client

        port = server.server_address[1]
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        conn.putrequest("POST", "/api/v2/live/voice/transcribe")
        conn.putheader("Content-Type", "application/json")
        conn.putheader("Content-Length", str(5 * 1024 * 1024))
        conn.endheaders()
        # Send zero body bytes — server must reply 401 immediately without waiting for 5 MB!
        resp = conn.getresponse()
        body = json.loads(resp.read().decode("utf-8"))
        assert resp.status == 401
        assert body["error_code"] == "UNAUTHORIZED"
        conn.close()
    finally:
        server.shutdown()
        server.server_close()

    # 9. Multi-process fcntl.flock durable ledger contention across real OS subprocesses
    mp_ledger = tmp_path / "mp_ledger.jsonl"
    mp_code = (
        "import sys, httpx; from pathlib import Path; "
        "from conformaindic.viveka_live import LiveSessionController; "
        "from conformaindic.data.taxonomy import MASSIVE_18_SCENARIO_CRITERIA; "
        "from conformaindic.integrations.fixtures import fixture_prism_response; "
        "h = lambda r: httpx.Response(200, json=fixture_prism_response("
        "question_id='intent_classification', options=list(MASSIVE_18_SCENARIO_CRITERIA.keys()), "
        "winner='calendar', p_top=0.6, runner_up='lists', p_second=0.25)); "
        "c = LiveSessionController(http_client=httpx.Client(transport=httpx.MockTransport(h)), "
        "api_key_override='sk-mp', max_prism_calls=2, ledger_path=Path(sys.argv[1])); "
        "print(c.analyze_playground({'text':'hello','locale':'en-US','consent_live_api':True})[0])"
    )
    import os

    env = dict(os.environ)
    env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1] / "src")
    procs = [
        subprocess.Popen([sys.executable, "-c", mp_code, str(mp_ledger)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
        for _ in range(6)
    ]
    outs = [p.communicate(timeout=15) for p in procs]
    statuses = [o[0].strip() for o in outs]
    assert statuses.count("200") == 2
    assert statuses.count("429") == 4
    assert all(not o[1].strip() for o in outs)
    assert len([ln for ln in mp_ledger.read_text(encoding="utf-8").splitlines() if ln.strip()]) == 2
