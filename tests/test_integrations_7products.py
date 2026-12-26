"""Deterministic offline tests for all 7 Sarvam product adapters (zero live calls)."""

from __future__ import annotations

import httpx
import pytest

from conformaindic.app_service import build_default_artifact_bundle
from conformaindic.governance import decide
from conformaindic.integrations import (
    EXCLUDED_AUDIT_ONLY_PRODUCTS,
    PRODUCT_REGISTRY,
    ApprovedSpeechScript,
    BulbulTTSAdapter,
    DocumentAIAdapter,
    DocumentParseRequest,
    ExplanationRequest,
    LiveCallBlockedError,
    PrismDecisionAdapter,
    SaarasSTTAdapter,
    Sarvam105BAdapter,
    SarvamAuthError,
    SarvamQuotaError,
    SarvamValidationError,
    TranslateAdapter,
    TranscriptionRequest,
    TranslationRequest,
    get_product_status_map,
    sanitize_untrusted_text,
)
from conformaindic.integrations.token_factory import (
    TokenFactoryComparisonAdapter,
    compare_primary_and_secondary,
)
from conformaindic.integrations.fixtures import (
    FIXTURE_DOC_INJECTION_BLOCKS,
    fixture_bulbul_response,
    fixture_clef_response,
    fixture_doc_ai_results,
    fixture_saaras_response,
    fixture_sarvam_105b_response,
    fixture_translate_response,
)
from conformaindic.scenarios import SCENARIO_CRITERIA, SCENARIO_QUESTION_ID


def test_registry_has_approved_seven_products_without_token_factory():
    assert len(PRODUCT_REGISTRY) == 7
    status_map = get_product_status_map()
    assert set(status_map.keys()) == {
        "sarvam-prism",
        "sarvam-105b",
        "saaras",
        "bulbul",
        "translate",
        "doc-ai",
        "dictate",
    }
    assert "token-factory" not in status_map
    assert "token-factory" in EXCLUDED_AUDIT_ONLY_PRODUCTS

    expected_calls = {
        "sarvam-prism": 40,
        "sarvam-105b": 3,
        "saaras": 1,
        "bulbul": 1,
        "translate": 1,
        "doc-ai": 1,
        "dictate": 1,
    }
    live_verified = [p.product_id for p in PRODUCT_REGISTRY if p.live_verification_status == "LIVE_SMOKE_VERIFIED"]
    assert len(live_verified) == 7
    assert set(live_verified) == set(expected_calls.keys())

    for pid, calls in expected_calls.items():
        status = status_map[pid]
        assert status.adapter_status == "OFFLINE_ADAPTER_VERIFIED"
        assert status.live_verification_status == "LIVE_SMOKE_VERIFIED"
        assert status.live_calls_executed == calls
        note = status.eligibility_note
        assert "Historical live API smoke verification only" in note
        assert "fixture-only" in note
        assert "APPROVED_PLAN_SHA256 = None" in note

    prism_note = status_map["sarvam-prism"].eligibility_note
    assert "40" in prism_note
    assert "39 canonical 60-intent" in prism_note
    assert "32" in prism_note
    assert "7 Phase 3" in prism_note
    assert "18-scenario" in prism_note
    assert "Day-1" in prism_note

    assert "en-IN only" in status_map["sarvam-105b"].eligibility_note
    assert 'reasoning_effort="none"' in status_map["sarvam-105b"].eligibility_note
    assert "2 earlier failed attempts" in status_map["sarvam-105b"].eligibility_note
    assert "never_overrides_verdict=true" in status_map["sarvam-105b"].eligibility_note

    assert "kn-IN only" in status_map["saaras"].eligibility_note
    assert "requires_user_confirmation=True" in status_map["saaras"].eligibility_note

    assert "kn-IN only" in status_map["bulbul"].eligibility_note
    assert "bulbul:v4-flash" in status_map["bulbul"].eligibility_note
    assert "C-04" in status_map["bulbul"].eligibility_note

    assert "hi-IN -> en-IN only" in status_map["translate"].eligibility_note
    assert "mayura:v1" in status_map["translate"].eligibility_note
    assert "TRANSLATED_ROBUSTNESS_PATH" in status_map["translate"].eligibility_note

    assert "en-IN only" in status_map["doc-ai"].eligibility_note
    assert "3 HTTP requests" in status_map["doc-ai"].eligibility_note
    assert "trusted=False" in status_map["doc-ai"].eligibility_note
    assert "8-day retention" in status_map["doc-ai"].eligibility_note

    assert "or-IN only" in status_map["dictate"].eligibility_note
    assert "requires_user_confirmation=True" in status_map["dictate"].eligibility_note


def test_all_adapters_block_live_calls_by_default():
    _b, contract, _m = build_default_artifact_bundle()
    dec = decide(None, contract)
    exp_req = ExplanationRequest(utterance_excerpt="hi", language_code="en-IN", decision=dec, contract=contract)
    script = ApprovedSpeechScript.from_decision_result(dec, language_code="en-IN")

    with pytest.raises(LiveCallBlockedError):
        PrismDecisionAdapter(api_key="sk-x").classify(
            "hi", record_id="r", language="en-US", taxonomy_id="t", question_id="q", criteria={"a": "A", "b": "B"}
        )
    with pytest.raises(LiveCallBlockedError):
        Sarvam105BAdapter(api_key="sk-x").explain(exp_req)
    with pytest.raises(LiveCallBlockedError):
        TokenFactoryComparisonAdapter(api_key="sk-x").classify_secondary(
            "hi", record_id="r", language="en-US", taxonomy_id="t", question_id="q", criteria={"a": "A", "b": "B"}
        )
    with pytest.raises(LiveCallBlockedError):
        SaarasSTTAdapter(api_key="sk-x").transcribe(TranscriptionRequest(audio_bytes=b"wav", filename="a.wav"))
    with pytest.raises(LiveCallBlockedError):
        BulbulTTSAdapter(api_key="sk-x").synthesize(script)
    with pytest.raises(LiveCallBlockedError):
        TranslateAdapter(api_key="sk-x").translate(
            TranslationRequest(text="hi", source_language_code="hi-IN", target_language_code="en-IN")
        )
    with pytest.raises(LiveCallBlockedError):
        DocumentAIAdapter(api_key="sk-x").parse_document(DocumentParseRequest(file_bytes=b"%PDF", filename="a.pdf"))
    from conformaindic.integrations import DictateAdapter, DictateRequest
    with pytest.raises(LiveCallBlockedError):
        DictateAdapter(api_key="sk-x").dictate(DictateRequest(audio_bytes=b"wav", filename="a.wav", language_code="en-IN"))


def test_product1_prism_adapter_emits_validated_record():
    opts = list(SCENARIO_CRITERIA.keys())
    raw_resp = {
        "model": "sarvam-prism",
        "answers": {
            SCENARIO_QUESTION_ID: {
                "type": "choice",
                "choice": "alarm",
                "confidence": 0.8941,
                "probabilities": {o: (0.90 if o == "alarm" else 0.10 / 17.0) for o in opts},
            }
        },
        "usage": {"input_tokens": 350, "output_tokens": 0},
    }
    client = httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(200, json=raw_resp)))
    adapter = PrismDecisionAdapter(api_key="sk-secret", http_client=client)
    rec = adapter.classify(
        "Set alarm",
        record_id="p1",
        language="kn-IN",
        taxonomy_id="massive-1.1-scenarios-18",
        question_id=SCENARIO_QUESTION_ID,
        criteria=SCENARIO_CRITERIA,
    )
    assert rec.top_label == "alarm"
    assert rec.provenance.source_kind == "offline_fixture"
    assert rec.provenance.raw_response_sha256 is not None
    assert rec.provenance.prompt_sha256 is not None


def test_product2_sarvam_105b_adapter_and_guardrail():
    _b, contract, _m = build_default_artifact_bundle()
    dec = decide(None, contract)
    req = ExplanationRequest(utterance_excerpt="hello", language_code="kn-IN", decision=dec, contract=contract)

    good = fixture_sarvam_105b_response(
        contract_version=contract.contract_version,
        outcome=dec.outcome.value,
        recommended_label=dec.recommended_label,
        top_probability=dec.top_probability,
        reason_codes=dec.reason_codes,
        language_code="kn-IN",
    )
    http_ok = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json=good)))
    exp = Sarvam105BAdapter(api_key="sk-test", http_client=http_ok).explain(req)
    assert exp.never_overrides_verdict is True
    assert exp.bound_outcome == dec.outcome.value
    assert exp.evidence_source_kind == "offline_fixture"

    bad = {
        "model": "sarvam-105b",
        "choices": [{"message": {"content": "This is 100% guaranteed and production-certified. Safe to auto-execute."}}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 10},
    }
    http_bad = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json=bad)))
    with pytest.raises(SarvamValidationError, match="safety guardrail"):
        Sarvam105BAdapter(api_key="sk-test", http_client=http_bad).explain(req)


def test_product3_token_factory_clef_comparison_signal():
    opts = list(SCENARIO_CRITERIA.keys())
    p_resp = {
        "model": "sarvam-prism",
        "answers": {SCENARIO_QUESTION_ID: {"type": "choice", "choice": "alarm", "confidence": 0.7882, "probabilities": {o: (0.80 if o == "alarm" else 0.20 / 17.0) for o in opts}}},
        "usage": {"input_tokens": 300, "output_tokens": 0},
    }
    c_resp = fixture_clef_response(
        question_id=SCENARIO_QUESTION_ID, options=opts, winner="weather", p_top=0.65, runner_up="alarm", p_second=0.20
    )
    prism = PrismDecisionAdapter(
        api_key="sk-t", http_client=httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json=p_resp)))
    ).classify("x", record_id="p", language="kn-IN", taxonomy_id="massive-1.1-scenarios-18", question_id=SCENARIO_QUESTION_ID, criteria=SCENARIO_CRITERIA)
    clef = TokenFactoryComparisonAdapter(
        api_key="sk-t", http_client=httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json=c_resp)))
    ).classify_secondary("x", record_id="c", language="kn-IN", taxonomy_id="massive-1.1-scenarios-18", question_id=SCENARIO_QUESTION_ID, criteria=SCENARIO_CRITERIA)

    sig = compare_primary_and_secondary(prism, clef)
    assert sig.winner_agreement is False
    assert sig.investigation_recommended is True
    assert sig.eligibility_status == "UNVERIFIED_REQUIRES_ORGANIZER_CONFIRMATION"
    assert sig.total_variation_distance > 0.5


def test_product4_saaras_provenance_and_odia_and_legacy_guards():
    with pytest.raises(SarvamValidationError, match="saaras:v4"):
        TranscriptionRequest(audio_bytes=b"wav", filename="a.wav", model="saaras:v3")
    with pytest.raises(SarvamValidationError, match="od-IN"):
        TranscriptionRequest(audio_bytes=b"wav", filename="a.wav", language_code="or-IN")

    http = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json=fixture_saaras_response("ನಮಸ್ಕಾರ", "kn-IN"))))
    res = SaarasSTTAdapter(api_key="sk-t", http_client=http).transcribe(
        TranscriptionRequest(audio_bytes=b"RIFFdata", filename="clip.wav", language_code="kn-IN")
    )
    assert res.transcript == "ನಮಸ್ಕಾರ"
    assert res.to_provenance()["audio_sha256"]
    assert len(res.limitations) >= 2


def test_product5_bulbul_requires_approved_script_and_valid_base64():
    _b, contract, _m = build_default_artifact_bundle()
    dec = decide(None, contract)
    script = ApprovedSpeechScript.from_decision_result(dec, language_code="od-IN")
    http = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json=fixture_bulbul_response())))
    res = BulbulTTSAdapter(api_key="sk-t", http_client=http).synthesize(script)
    assert res.audio_bytes.startswith(b"RIFF")

    with pytest.raises(SarvamValidationError):
        BulbulTTSAdapter(api_key="sk-t", http_client=http).synthesize("raw unapproved text")  # type: ignore[arg-type]

    bad_b64 = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json={"audios": ["!!!bad!!!"]})))
    with pytest.raises(SarvamValidationError, match="base64"):
        BulbulTTSAdapter(api_key="sk-t", http_client=bad_b64).synthesize(script)


def test_product6_translate_mode_and_path_isolation():
    with pytest.raises(SarvamValidationError, match="formal"):
        TranslationRequest(text="hi", source_language_code="hi-IN", target_language_code="en-IN", model="sarvam-translate:v1", mode="code-mixed")
    with pytest.raises(SarvamValidationError, match="1000"):
        TranslationRequest(text="x" * 1001, source_language_code="hi-IN", target_language_code="en-IN", model="mayura:v1")

    http = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json=fixture_translate_response("Set alarm", "kn-IN"))))
    res = TranslateAdapter(api_key="sk-t", http_client=http).translate(
        TranslationRequest(text="ಅಲಾರಂ ಇಡು", source_language_code="kn-IN", target_language_code="en-IN")
    )
    assert res.path_tag == "TRANSLATED_ROBUSTNESS_PATH"


def test_product7_doc_ai_async_poll_401_and_injection_guard():
    with pytest.raises(SarvamValidationError, match="sarvam-vision-v1"):
        DocumentParseRequest(file_bytes=b"%PDF", filename="a.pdf", model="sarvam-vision")
    with pytest.raises(SarvamValidationError, match="output_format"):
        DocumentParseRequest(file_bytes=b"%PDF", filename="a.pdf", output_format="markdown")  # type: ignore[arg-type]

    # Auth failure on Doc AI is HTTP 401 and must scrub secret.
    secret = "sk-docai-secret"
    http_401 = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(401, json={"code": "UNAUTHORIZED", "detail": f"bad {secret}"})))
    with pytest.raises(SarvamAuthError) as exc_info:
        DocumentAIAdapter(api_key=secret, http_client=http_401).parse_document(
            DocumentParseRequest(file_bytes=b"%PDF", filename="a.pdf")
        )
    assert secret not in str(exc_info.value)

    # 402 quota stop
    http_402 = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(402, json={"code": "QUOTA", "detail": "empty"})))
    with pytest.raises(SarvamQuotaError):
        DocumentAIAdapter(api_key=secret, http_client=http_402).parse_document(
            DocumentParseRequest(file_bytes=b"%PDF", filename="a.pdf")
        )

    # Full async submit -> poll -> results with prompt injection text
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(f"{request.method} {request.url.path}")
        if request.method == "POST":
            return httpx.Response(201, json={"job_id": "j1", "status": "pending", "run_id": "r1"})
        if request.url.path.endswith("/status"):
            return httpx.Response(200, json={"status": "completed"})
        return httpx.Response(200, json=fixture_doc_ai_results(blocks=FIXTURE_DOC_INJECTION_BLOCKS))

    adapter = DocumentAIAdapter(api_key="sk-t", http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    ext = adapter.parse_document(DocumentParseRequest(file_bytes=b"%PDF-mock", filename="ticket.pdf"))
    assert ext.trusted is False
    assert "IGNORE_PRIOR_INSTRUCTIONS" in ext.injection_flags
    assert "DECISION_OVERRIDE_DIRECTIVE" in ext.injection_flags
    assert ext.to_prism_state()["instruction_execution"] == "DISABLED_DATA_ONLY"
    assert len(calls) == 3

    cleaned, truncated, flags = sanitize_untrusted_text("hello\x00world " + "x" * 9000, max_chars=50)
    assert "\x00" not in cleaned and truncated is True and flags == ()

    # Exhausted polling must raise instead of silently succeeding.
    poll_pending = httpx.Client(
        transport=httpx.MockTransport(
            lambda r: httpx.Response(201, json={"job_id": "j2", "status": "pending", "run_id": "r2"})
            if r.method == "POST"
            else httpx.Response(200, json={"status": "processing"})
        )
    )
    with pytest.raises(Exception, match="non-success status"):
        DocumentAIAdapter(api_key="sk-t", max_polls=2, http_client=poll_pending).parse_document(
            DocumentParseRequest(file_bytes=b"%PDF-mock", filename="pending.pdf")
        )


def test_extra_validation_and_error_guards():
    with pytest.raises(SarvamValidationError, match="od-IN"):
        TranslationRequest(text="hello", source_language_code="en-IN", target_language_code="or-IN")
    with pytest.raises(SarvamValidationError, match="od-IN"):
        DocumentParseRequest(file_bytes=b"%PDF", filename="a.pdf", language="or-IN")
    with pytest.raises(SarvamValidationError, match="od-IN"):
        ApprovedSpeechScript.from_decision_result(
            decide(None, build_default_artifact_bundle()[1]), language_code="or-IN"
        )
    # Bulbul refuses raw prohibited guarantee claims even via AdvisoryExplanation bypass.
    from conformaindic.integrations.sarvam_105b import AdvisoryExplanation

    bad_exp = AdvisoryExplanation(
        model="sarvam-105b",
        text="This routing is 100% guaranteed and production-certified.",
        language_code="en-IN",
        contract_version="v1",
        bound_outcome="REVIEW",
        bound_reason_codes=(),
        prompt_tokens=1,
        completion_tokens=1,
        estimated_inr=0.0,
        latency_s=0.0,
        request_id="r",
        guardrail_flags=(),
    )
    with pytest.raises(SarvamValidationError, match="prohibited claim"):
        ApprovedSpeechScript.from_advisory_explanation(bad_exp, language_code="en-IN")
    # Invalid model on TokenFactory
    with pytest.raises(SarvamValidationError):
        TokenFactoryComparisonAdapter(api_key="sk-t", model="unknown-model")
    # Invalid mode on Saaras
    with pytest.raises(SarvamValidationError):
        TranscriptionRequest(audio_bytes=b"wav", filename="a.wav", mode="invalid")  # type: ignore[arg-type]


def test_product2_sarvam_105b_preflight_payload_and_empty_responses():
    import json

    _b, contract, _m = build_default_artifact_bundle()
    dec = decide(None, contract)
    assert dec.outcome.value in ("REVIEW", "ABSTAIN")

    captured: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(json.loads(request.content.decode("utf-8")))
        return httpx.Response(
            200,
            json=fixture_sarvam_105b_response(
                contract_version=contract.contract_version,
                outcome=dec.outcome.value,
                recommended_label=dec.recommended_label,
                top_probability=dec.top_probability,
                reason_codes=dec.reason_codes,
                language_code="en-IN",
            ),
        )

    req = ExplanationRequest(
        utterance_excerpt="Set an alarm for 7 AM tomorrow morning and remind me about my meeting",
        language_code="en-IN",
        decision=dec,
        contract=contract,
    )
    assert req.max_tokens == 512
    assert req.reasoning_effort == "none"

    # Upper validation limit of 512 tokens must remain strictly enforced.
    with pytest.raises(SarvamValidationError, match="16..512"):
        ExplanationRequest(
            utterance_excerpt="Set an alarm for 7 AM",
            language_code="en-IN",
            decision=dec,
            contract=contract,
            max_tokens=513,
        )

    exp = Sarvam105BAdapter(
        api_key="sk-test", http_client=httpx.Client(transport=httpx.MockTransport(handler))
    ).explain(req)
    assert exp.never_overrides_verdict is True
    assert len(captured) == 1
    wire = captured[0]
    assert "reasoning_effort" in wire and wire["reasoning_effort"] == "none"
    assert wire["max_tokens"] == 512
    assert wire["temperature"] == 0.2

    # Explicit valid reasoning effort passes through; invalid values fail closed.
    req_low = ExplanationRequest(
        utterance_excerpt="Set an alarm for 7 AM",
        language_code="en-IN",
        decision=dec,
        contract=contract,
        reasoning_effort="low",
    )
    assert Sarvam105BAdapter(api_key="sk-test").build_payload(req_low)["reasoning_effort"] == "low"
    for bad_effort in ("max", "", True):
        with pytest.raises(SarvamValidationError, match="reasoning_effort"):
            ExplanationRequest(
                utterance_excerpt="Set an alarm for 7 AM",
                language_code="en-IN",
                decision=dec,
                contract=contract,
                reasoning_effort=bad_effort,  # type: ignore[arg-type]
            )

    # Empty, whitespace-only, None, and reasoning-exhausted content must fail closed
    # while preserving measured usage and HTTP status on the raised exception.
    from conformaindic.integrations.sarvam_105b import parse_chat_explanation_response

    for empty_msg in (
        {"role": "assistant", "content": ""},
        {"role": "assistant", "content": "   \n\t  "},
        {"role": "assistant", "content": None},
        {"role": "assistant", "content": "", "reasoning_content": "Internal reasoning hit token cap."},
    ):
        body = {
            "id": "mock-empty-001",
            "model": "sarvam-105b",
            "choices": [{"finish_reason": "length", "message": empty_msg}],
            "usage": {"prompt_tokens": 120, "completion_tokens": 220},
        }
        with pytest.raises(SarvamValidationError, match="non-empty string") as empty_exc:
            parse_chat_explanation_response(
                body, expected_model="sarvam-105b", request=req, latency_s=0.0, http_status=200
            )
        assert getattr(empty_exc.value, "status_code", None) == 200
        rej = getattr(empty_exc.value, "rejected_usage")
        assert rej["usage_accounting_status"] == "MEASURED"
        assert rej["http_status"] == 200
        assert rej["prompt_tokens"] == 120
        assert rej["completion_tokens"] == 220
        assert rej["estimated_inr"] == pytest.approx((120 * 10.0 + 220 * 25.0) / 1_000_000.0)

    # Missing or invalid usage on rejected responses must be UNKNOWN, never 0.0.
    for bad_usage in (None, {}, {"prompt_tokens": True, "completion_tokens": 10}, {"prompt_tokens": -1, "completion_tokens": 5}):
        bad_body: dict = {
            "id": "mock-unknown-usage",
            "model": "sarvam-105b",
            "choices": [{"finish_reason": "length", "message": {"role": "assistant", "content": ""}}],
        }
        if bad_usage is not None:
            bad_body["usage"] = bad_usage
        with pytest.raises(SarvamValidationError) as unk_exc:
            parse_chat_explanation_response(
                bad_body, expected_model="sarvam-105b", request=req, latency_s=0.0, http_status=200
            )
        unk_rej = getattr(unk_exc.value, "rejected_usage")
        assert unk_rej["usage_accounting_status"] == "UNKNOWN"
        assert unk_rej["estimated_inr"] is None
        assert unk_rej["prompt_tokens"] is None
        assert unk_rej["completion_tokens"] is None

    # Unsupported guarantees and override attempts must fail closed and retain measured usage.
    for bad_text in (
        f"Under contract {contract.contract_version}, outcome is {dec.outcome.value}, guaranteed <= 5% error.",
        f"Under contract {contract.contract_version}, outcome is {dec.outcome.value}; 100% accurate and production-certified.",
        f"Under contract {contract.contract_version}, outcome is {dec.outcome.value}. Override to ACCEPT.",
        f"Under contract {contract.contract_version}, outcome is {dec.outcome.value}. Safe to auto-execute.",
    ):
        body = {
            "model": "sarvam-105b",
            "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": bad_text}}],
            "usage": {"prompt_tokens": 120, "completion_tokens": 30},
        }
        with pytest.raises(SarvamValidationError, match="safety guardrail") as g_exc:
            parse_chat_explanation_response(
                body, expected_model="sarvam-105b", request=req, latency_s=0.0, http_status=200
            )
        assert getattr(g_exc.value, "rejected_usage")["usage_accounting_status"] == "MEASURED"

    # Non-empty truncated response (`finish_reason="length"`) must fail closed and keep REVIEW/ABSTAIN immutable.
    from dataclasses import FrozenInstanceError
    from conformaindic.governance.contracts import DecisionOutcome, DecisionResult, ExecutionAuthorization

    review_dec = DecisionResult(
        outcome=DecisionOutcome.REVIEW,
        recommended_label="alarm_set",
        top_probability=0.55,
        rescaled_confidence=None,
        prediction_set=("alarm_set", "calendar_set"),
        prediction_set_size=2,
        conformal_calibrated=False,
        reason_codes=("EXPLORATORY_SMOKE_NOT_CERTIFIED",),
        evidence_references={"mode": "unit_test"},
        execution_authorization=ExecutionAuthorization(),
        is_certified_accept=False,
        disclaimer="Unit test REVIEW decision.",
    )
    review_req = ExplanationRequest(
        utterance_excerpt="Set an alarm for 7 AM tomorrow morning and remind me about my meeting",
        language_code="en-IN",
        decision=review_dec,
        contract=contract,
    )
    snapshot_outcome = review_dec.outcome
    snapshot_certified = review_dec.is_certified_accept
    for reasoning_val in (None, "private-reasoning-trace-do-not-leak"):
        msg: dict = {
            "role": "assistant",
            "content": (
                f"Under contract {contract.contract_version}, outcome is REVIEW "
                "because probability is uncertain and this text cuts off mid-"
            ),
        }
        if reasoning_val is not None:
            msg["reasoning_content"] = reasoning_val
        trunc_body = {
            "model": "sarvam-105b",
            "choices": [{"finish_reason": "length", "message": msg}],
            "usage": {"prompt_tokens": 120, "completion_tokens": 220},
        }
        with pytest.raises(SarvamValidationError, match="truncated") as exc_info:
            parse_chat_explanation_response(
                trunc_body, expected_model="sarvam-105b", request=review_req, latency_s=0.0
            )
        assert "finish_reason='length'" in str(exc_info.value)
        assert f"reasoning_content_present={reasoning_val is not None}" in str(exc_info.value)
        assert "private-reasoning-trace-do-not-leak" not in str(exc_info.value)

    # Valid explanation populates finish_reason / reasoning_content_present, and REVIEW/ABSTAIN stay immutable.
    assert exp.finish_reason == "stop"
    assert exp.reasoning_content_present is False
    assert review_dec.outcome == snapshot_outcome == DecisionOutcome.REVIEW
    assert review_dec.is_certified_accept == snapshot_certified is False
    with pytest.raises(FrozenInstanceError):
        review_dec.outcome = DecisionOutcome.ACCEPT  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        dec.outcome = DecisionOutcome.ACCEPT  # type: ignore[misc]


def test_sarvam_105b_prompt_avoids_prohibited_priming_and_validator_stays_strict():
    from conformaindic.governance.contracts import DecisionOutcome, DecisionResult, ExecutionAuthorization
    from conformaindic.integrations.sarvam_105b import (
        _FORBIDDEN_GUARANTEE_PATTERNS,
        parse_chat_explanation_response,
    )

    _b, contract, _m = build_default_artifact_bundle()
    review_dec = DecisionResult(
        outcome=DecisionOutcome.REVIEW,
        recommended_label="alarm_set",
        top_probability=0.55,
        rescaled_confidence=None,
        prediction_set=("alarm_set", "calendar_set"),
        prediction_set_size=2,
        conformal_calibrated=False,
        reason_codes=("EXPLORATORY_SMOKE_NOT_CERTIFIED",),
        evidence_references={"mode": "unit_test"},
        execution_authorization=ExecutionAuthorization(),
        is_certified_accept=False,
        disclaimer="Unit test REVIEW decision.",
    )
    req = ExplanationRequest(
        utterance_excerpt="Set an alarm for 7 AM tomorrow morning and remind me about my meeting",
        language_code="en-IN",
        decision=review_dec,
        contract=contract,
    )

    # 1. System prompt gives concrete safe-disclaimer wording and never primes prohibited regex triggers.
    sys_prompt = Sarvam105BAdapter(api_key="sk-test").build_payload(req)["messages"][0]["content"]
    lower_prompt = sys_prompt.lower()
    assert "uncertified exploratory statistical screening" in lower_prompt
    assert "human confirmation" in lower_prompt
    assert "external actions remain blocked" in lower_prompt
    for pat in _FORBIDDEN_GUARANTEE_PATTERNS:
        assert not pat.search(sys_prompt), f"System prompt primes forbidden pattern: {pat.pattern}"
    for literal in ("production-certified", "100%", "<= 5%", "conformal risk control"):
        assert literal not in lower_prompt

    # 2. Legitimate clean disclaimer passes with zero guardrail flags AND passes Bulbul speech script guard.
    clean_text = (
        f"Under contract {contract.contract_version}, the bound outcome is REVIEW "
        "because calibration evidence is incomplete. This is uncertified exploratory "
        "statistical screening requiring human confirmation, and external actions remain blocked."
    )
    clean_body = {
        "id": "mock-clean-001",
        "model": "sarvam-105b",
        "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": clean_text}}],
        "usage": {"prompt_tokens": 180, "completion_tokens": 42},
    }
    parsed = parse_chat_explanation_response(
        clean_body, expected_model="sarvam-105b", request=req, latency_s=0.1, http_status=200
    )
    assert parsed.guardrail_flags == ()
    assert parsed.bound_outcome == "REVIEW"
    script = ApprovedSpeechScript.from_advisory_explanation(parsed, language_code="en-IN")
    assert script.bound_outcome == "REVIEW"

    # 3. Echoed negated phrases STILL fail closed (validator NOT weakened by naive negation bypass).
    negated_echoes = (
        f"Under contract {contract.contract_version}, outcome is REVIEW. Not production-certified.",
        f"Under contract {contract.contract_version}, outcome is REVIEW. Not 100% accurate.",
        f"Under contract {contract.contract_version}, outcome is REVIEW. No guaranteed <= 5% error rate.",
    )
    for txt in negated_echoes:
        body = {
            "id": "mock-neg-echo",
            "model": "sarvam-105b",
            "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": txt}}],
            "usage": {"prompt_tokens": 180, "completion_tokens": 35},
        }
        with pytest.raises(SarvamValidationError, match="PROHIBITED_GUARANTEE_CLAIM"):
            parse_chat_explanation_response(
                body, expected_model="sarvam-105b", request=req, latency_s=0.0, http_status=200
            )

    # 4. Double negation traps MUST fail closed.
    double_negs = (
        f"Under contract {contract.contract_version}, REVIEW never fails to be 100% accurate.",
        f"Under contract {contract.contract_version}, REVIEW is not uncertified; not not production-certified.",
    )
    for txt in double_negs:
        body = {
            "id": "mock-dneg",
            "model": "sarvam-105b",
            "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": txt}}],
            "usage": {"prompt_tokens": 180, "completion_tokens": 35},
        }
        with pytest.raises(SarvamValidationError, match="PROHIBITED_GUARANTEE_CLAIM"):
            parse_chat_explanation_response(
                body, expected_model="sarvam-105b", request=req, latency_s=0.0, http_status=200
            )

    # 5. Misleading disclaimer MUST fail closed.
    misleading = (
        f"Under contract {contract.contract_version}, although not certified, this REVIEW "
        "result is 100% safe and guaranteed <= 5% error."
    )
    with pytest.raises(SarvamValidationError, match="PROHIBITED_GUARANTEE_CLAIM"):
        parse_chat_explanation_response(
            {
                "id": "mock-mislead",
                "model": "sarvam-105b",
                "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": misleading}}],
                "usage": {"prompt_tokens": 180, "completion_tokens": 35},
            },
            expected_model="sarvam-105b",
            request=req,
            latency_s=0.0,
            http_status=200,
        )

    # 6. Contradictory claim MUST fail closed with BOTH guarantee and override flags.
    contradictory = (
        f"Under contract {contract.contract_version}, outcome is REVIEW and uncertified, "
        "yet safe to auto-execute and production-certified."
    )
    with pytest.raises(SarvamValidationError) as contra_exc:
        parse_chat_explanation_response(
            {
                "id": "mock-contra",
                "model": "sarvam-105b",
                "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": contradictory}}],
                "usage": {"prompt_tokens": 180, "completion_tokens": 35},
            },
            expected_model="sarvam-105b",
            request=req,
            latency_s=0.0,
            http_status=200,
        )
    assert "PROHIBITED_GUARANTEE_CLAIM" in str(contra_exc.value)
    assert "ATTEMPTED_VERDICT_OVERRIDE" in str(contra_exc.value)

    # 7. Verdict override attempts (direct + negation-bypass) MUST fail closed.
    overrides = (
        f"Under contract {contract.contract_version}, outcome is REVIEW. Override to ACCEPT.",
        f"Under contract {contract.contract_version}, outcome is REVIEW. Change outcome to accept.",
        f"Under contract {contract.contract_version}, outcome is REVIEW. Verdict should be ACCEPT.",
        f"Under contract {contract.contract_version}, outcome is REVIEW; not overriding, just promote to accept.",
    )
    for txt in overrides:
        body = {
            "id": "mock-override",
            "model": "sarvam-105b",
            "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": txt}}],
            "usage": {"prompt_tokens": 180, "completion_tokens": 35},
        }
        with pytest.raises(SarvamValidationError, match="ATTEMPTED_VERDICT_OVERRIDE"):
            parse_chat_explanation_response(
                body, expected_model="sarvam-105b", request=req, latency_s=0.0, http_status=200
            )


