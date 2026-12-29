"""CP40 offline tests for Viveka AI live-capable Sarvam pathways.

Zero real outbound HTTP calls — uses strictly ``httpx.MockTransport``.
"""

from __future__ import annotations

import base64
import json

import httpx
import pytest

from conformaindic.data.taxonomy import MASSIVE_18_SCENARIO_CRITERIA, TAXONOMY_ID_SCENARIOS_18
from conformaindic.integrations.fixtures import fixture_prism_response
from conformaindic.viveka_live import LiveSessionController, dispatch_live_api
from conformaindic.web_adapter import dispatch_api


def _mock_prism_and_105b_client(*, fail_prism: int | None = None, secret: str = "sk-test-secret-xyz") -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v2/systemone":
            if fail_prism is not None:
                return httpx.Response(fail_prism, json={"error": {"message": f"Denied for {secret}"}})
            return httpx.Response(
                200,
                json=fixture_prism_response(
                    question_id="intent_classification",
                    options=list(MASSIVE_18_SCENARIO_CRITERIA.keys()),
                    winner="calendar",
                    p_top=0.52,
                    runner_up="lists",
                    p_second=0.32,
                ),
            )
        if request.url.path == "/v2/chat/completions":
            return httpx.Response(
                200,
                json={
                    "id": "chat-mock-1",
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
                    "usage": {"prompt_tokens": 120, "completion_tokens": 45},
                },
            )
        if request.url.path == "/speech-to-text":
            return httpx.Response(
                200,
                json={
                    "request_id": "stt-mock-1",
                    "transcript": "நாளை காலை நினைவூட்டல் அமைக்கவும்",
                    "language_code": "ta-IN",
                    "language_probability": 0.94,
                },
            )
        if request.url.path == "/text-to-speech":
            fake_wav = base64.b64encode(b"RIFFmockwavdata").decode("ascii")
            return httpx.Response(200, json={"request_id": "tts-mock-1", "audios": [fake_wav]})
        return httpx.Response(404, json={"error": "unexpected_path"})

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_offline_web_adapter_exposes_matrix_and_blocks_live_posts() -> None:
    st, caps = dispatch_api("GET", "/api/v2/live/capabilities")
    assert st == 200
    assert caps["live_mode_enabled"] is False
    assert caps["key_configured"] is False
    assert caps["live_ready"] is False
    assert caps["ui_languages"] == ["en-US", "ta-IN", "hi-IN", "kn-IN"]
    assert len(caps["language_matrix"]) == 11
    assert sum(1 for r in caps["language_matrix"] if r["is_ui_language"]) == 4

    for ep in (
        "/api/v2/live/playground/analyze",
        "/api/v2/live/playground/clarify",
        "/api/v2/live/voice/transcribe",
        "/api/v2/live/voice/synthesize",
    ):
        status, body = dispatch_api("POST", ep, {"consent_live_api": True})
        assert status == 503
        assert body["error_code"] == "LIVE_MODE_DISABLED"
        assert body["is_live"] is False
        assert body["fallback_used"] is False


def test_live_controller_fails_closed_without_mode_key_or_consent(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CONFORMAINDIC_LIVE_MODE", raising=False)
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    ctrl = LiveSessionController()

    st, body = ctrl.analyze_playground({"text": "Hello", "locale": "en-US", "consent_live_api": True})
    assert st == 503
    assert body["error_code"] == "LIVE_MODE_DISABLED"

    ctrl_enabled = LiveSessionController(allow_live_override=True, api_key_override="")
    st2, body2 = ctrl_enabled.analyze_playground({"text": "Hello", "locale": "en-US", "consent_live_api": True})
    assert st2 == 503
    assert body2["error_code"] == "API_KEY_UNCONFIGURED"

    ctrl_key = LiveSessionController(allow_live_override=True, api_key_override="sk-dummy")
    st3, body3 = ctrl_key.analyze_playground({"text": "Hello", "locale": "en-US", "consent_live_api": False})
    assert st3 == 400
    assert body3["error_code"] == "CONSENT_REQUIRED"

    st4, body4 = ctrl_key.transcribe_voice(
        {
            "audio_base64": base64.b64encode(b"abc").decode("ascii"),
            "language_code": "ta-IN",
            "consent_live_api": True,
            "consent_audio_processing": False,
        }
    )
    assert st4 == 400
    assert body4["error_code"] == "AUDIO_CONSENT_REQUIRED"


def test_mocked_live_playground_unseen_text_and_clarify_preserves_review() -> None:
    client = _mock_prism_and_105b_client()
    ctrl = LiveSessionController(http_client=client, api_key_override="sk-test-secret-xyz")
    st, res = dispatch_live_api(
        "POST",
        "/api/v2/live/playground/analyze",
        {
            "text": "Remind me tomorrow and add milk to my list",
            "locale": "en-US",
            "taxonomy_id": TAXONOMY_ID_SCENARIOS_18,
            "request_advisory": True,
            "consent_live_api": True,
        },
        controller=ctrl,
    ) or (0, {})
    assert st == 200
    assert res["status"] == "READY"
    assert res["fallback_used"] is False
    assert res["is_certified"] is False
    assert res["top_intent_id"] == "calendar"
    assert res["backend_decision"] in ("REVIEW", "ABSTAIN")
    assert res["clarification_question"] is not None
    assert res["advisory_explanation"]["never_overrides_verdict"] is True
    assert res["external_action_taken"] is False

    # Clarify requires explicit confirmed=true
    st_bad, err_bad = ctrl.clarify_playground(
        {
            "choice_id": "both",
            "confirmed": False,
            "analysis_sha256": res["receipt"]["sha256"],
            "locale": "en-US",
            "backend_decision": res["backend_decision"],
        }
    )
    assert st_bad == 400
    assert err_bad["error_code"] == "CONFIRMATION_REQUIRED"

    st_ok, clarified = ctrl.clarify_playground(
        {
            "choice_id": "both",
            "confirmed": True,
            "analysis_sha256": res["receipt"]["sha256"],
            "locale": "en-US",
            "backend_decision": res["backend_decision"],
        }
    )
    assert st_ok == 200
    assert clarified["status"] == "RESOLVED"
    assert clarified["preserved_backend_decision"] == res["backend_decision"]


def test_mocked_prism_failure_never_substitutes_fixture_and_scrubs_secret() -> None:
    secret = "sk-super-secret-value-999"
    client = _mock_prism_and_105b_client(fail_prism=402, secret=secret)
    ctrl = LiveSessionController(http_client=client, api_key_override=secret, max_prism_calls=1)
    st, res = ctrl.analyze_playground({"text": "Unseen query", "locale": "ta-IN", "consent_live_api": True})
    assert st == 502
    assert res["status"] == "UNAVAILABLE"
    assert res["fallback_used"] is False
    assert res["raw_top_probability"] is None
    assert res["candidates"] == []
    assert secret not in json.dumps(res)

    # Cap hit immediately on second attempt (zero retries / bounded budget)
    st2, res2 = ctrl.analyze_playground({"text": "Second query", "locale": "ta-IN", "consent_live_api": True})
    assert st2 == 429
    assert res2["error_code"] == "SESSION_BUDGET_CAP"


def test_mocked_voice_saaras_odia_mapping_and_bulbul_script_guardrail() -> None:
    client = _mock_prism_and_105b_client()
    ctrl = LiveSessionController(http_client=client, api_key_override="sk-test-secret-xyz")

    st_stt, stt = ctrl.transcribe_voice(
        {
            "audio_base64": base64.b64encode(b"RIFFmock").decode("ascii"),
            "filename": "clip.wav",
            "content_type": "audio/wav",
            "language_code": "od-IN",
            "consent_live_api": True,
            "consent_audio_processing": True,
        }
    )
    assert st_stt == 200
    assert stt["status"] == "TRANSCRIPT_READY"
    assert stt["requires_user_confirmation"] is True
    assert stt["fallback_used"] is False

    # Bulbul rejects prohibited claims
    st_bad, bad = ctrl.synthesize_voice(
        {
            "language_code": "ta-IN",
            "outcome": "REVIEW",
            "approved_text": "This model is 100% accurate and production-certified.",
            "consent_live_api": True,
        }
    )
    assert st_bad == 400
    assert bad["error_code"] == "SPEECH_SCRIPT_REJECTED"

    # Bulbul accepts valid deterministic decision script
    st_tts, tts = ctrl.synthesize_voice(
        {
            "language_code": "ta-IN",
            "outcome": "REVIEW",
            "reason_code": "UNCERTIFIED_GROUP",
            "top_label": "calendar",
            "top_probability": 0.52,
            "consent_live_api": True,
        }
    )
    assert st_tts == 200
    assert tts["status"] == "AUDIO_READY"
    assert tts["fallback_used"] is False
    assert base64.b64decode(tts["audio_base64"]) == b"RIFFmockwavdata"


def test_durable_ledger_persists_reservations_across_restart(tmp_path) -> None:
    ledger = tmp_path / "cp40_ledger.jsonl"
    client = _mock_prism_and_105b_client()
    ctrl1 = LiveSessionController(
        http_client=client,
        api_key_override="sk-test-secret-xyz",
        max_prism_calls=1,
        ledger_path=ledger,
    )
    st1, _ = ctrl1.analyze_playground({"text": "First", "locale": "en-US", "consent_live_api": True})
    assert st1 == 200
    assert ledger.is_file()

    # Simulate server restart pointing to same durable ledger
    ctrl2 = LiveSessionController(
        http_client=client,
        api_key_override="sk-test-secret-xyz",
        max_prism_calls=1,
        ledger_path=ledger,
    )
    st2, body2 = ctrl2.analyze_playground({"text": "Second", "locale": "en-US", "consent_live_api": True})
    assert st2 == 429
    assert body2["error_code"] == "SESSION_BUDGET_CAP"
    assert ctrl2.calls_used["prism"] == 1

