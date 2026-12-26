"""P3 verification tests: Dictate adapter, ratified 7-product safeguards, and 11-language mappings.

All tests are strictly offline (`httpx.MockTransport` + `trust_env=False`).
Zero live API calls, zero credits.
"""

from __future__ import annotations

import inspect
import io
import json
import urllib.parse
import wave
from pathlib import Path

import httpx
import pytest

import conformaindic.integrations as integrations_pkg
from conformaindic.app_service import build_default_artifact_bundle
from conformaindic.data.languages import APP_LANGUAGES, sarvam_locale_for
from conformaindic.governance import DecisionOutcome, decide
from conformaindic.integrations import (
    EXCLUDED_AUDIT_ONLY_PRODUCTS,
    PRODUCT_REGISTRY,
    ApprovedSpeechScript,
    BulbulTTSAdapter,
    DictateAdapter,
    DictateRequest,
    DictateResponse,
    DocumentAIAdapter,
    DocumentParseRequest,
    ExplanationRequest,
    LiveCallBlockedError,
    PrismDecisionAdapter,
    ReviewerDictationNote,
    SaarasSTTAdapter,
    Sarvam105BAdapter,
    SarvamAPIError,
    SarvamAuthError,
    SarvamBudgetCapError,
    SarvamIntegrationError,
    SarvamQuotaError,
    SarvamValidationError,
    TranslateAdapter,
    TranscriptionRequest,
    TranslationRequest,
    build_reviewer_dictation_note,
    get_product_status_map,
)
from conformaindic.integrations.dictate import (
    DICTATE_PATH,
    MAX_AUDIO_BYTES,
    MAX_CLIP_DURATION_S,
    MAX_VOCABULARY_TERMS,
    parse_dictate_response,
)
from conformaindic.integrations.doc_ai import UntrustedDocumentExtract
from conformaindic.integrations.fixtures import (
    FIXTURE_UTTERANCES_11_LANGS,
    fixture_dictate_response,
    make_bulbul_mock_client,
    make_dictate_mock_client,
    make_doc_ai_mock_client,
    make_prism_mock_client,
    make_saaras_mock_client,
    make_sarvam_105b_mock_client,
    make_translate_mock_client,
)
from conformaindic.integrations.saaras import TranscriptResult
from conformaindic.integrations.sarvam_105b import AdvisoryExplanation
from conformaindic.integrations.translate import TranslationResult
from conformaindic.scenarios import SCENARIO_CRITERIA, SCENARIO_QUESTION_ID


def _make_wav_bytes(duration_s: float, sample_rate: int = 8000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(b"\x00\x00" * int(duration_s * sample_rate))
    return buf.getvalue()


def _default_decision_and_contract():
    _b, contract, _m = build_default_artifact_bundle()
    return decide(None, contract), contract


def test_dictate_happy_path_multipart_schema_and_provenance():
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["method"] = request.method
        captured["path"] = request.url.path
        captured["auth"] = request.headers.get("api-subscription-key")
        captured["content_type"] = request.headers.get("content-type", "")
        captured["body"] = request.content.decode("utf-8", errors="ignore")
        return httpx.Response(
            200,
            json=fixture_dictate_response(
                "ସମୀକ୍ଷକ ଟିପ୍ପଣୀ",
                "or-IN",
                text="ସମୀକ୍ଷକ ଟିପ୍ପଣୀ: ନିଶ୍ଚିତକରଣ ଆବଶ୍ୟକ।",
                model="dictate-v1-2026-11-05",
                audio_duration_s=6.0,
                request_id="dict-hdr-001",
            ),
            headers={"x-request-id": "dict-hdr-001"},
        )

    audio = _make_wav_bytes(1.0)
    req = DictateRequest(
        audio_bytes=audio,
        filename="reviewer_note.wav",
        language_code=sarvam_locale_for("od-IN", "dictate"),
        model="dictate-v1-2026-11-05",
        mode="dictate",
        style="formal",
        vocabulary=("ConformaIndic", "MASSIVE"),
        context="Reviewer note on REVIEW decision",
        output_rules="Preserve English acronyms",
        duration_s=6.0,
    )
    adapter = DictateAdapter(api_key="sk-dictate-ok", http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    resp = adapter.dictate(req)

    assert captured["method"] == "POST"
    assert captured["path"] == DICTATE_PATH == "/v2/dictate"
    assert captured["auth"] == "sk-dictate-ok"
    assert "multipart/form-data" in str(captured["content_type"])
    assert "or-IN" in str(captured["body"])
    assert "ConformaIndic" in str(captured["body"])
    assert adapter.calls_attempted == 1
    assert adapter.calls_made == 1
    assert adapter.calls_succeeded == 1

    assert isinstance(resp, DictateResponse)
    assert resp.language_code == "or-IN"
    assert resp.model == "dictate-v1-2026-11-05"
    assert resp.audio_duration_s == pytest.approx(6.0)
    assert resp.estimated_inr == pytest.approx(0.05)  # 6s / 60s * ₹0.50
    assert resp.request_id == "dict-hdr-001"
    assert resp.requires_user_confirmation is True
    assert resp.can_override_decision is False
    assert resp.can_execute_external_action is False
    assert resp.source_kind == "offline_fixture"
    assert len(resp.audio_sha256) == 64

    prov = resp.to_provenance()
    assert prov["source_product"] == "dictate"
    assert prov["requires_user_confirmation"] is True
    assert prov["can_override_decision"] is False
    assert prov["can_execute_external_action"] is False


def test_dictate_odia_or_in_vs_od_in_and_locale_guards():
    assert sarvam_locale_for("od-IN", "dictate") == "or-IN"
    assert sarvam_locale_for("bn-IN", "dictate") == "bn-IN"
    assert sarvam_locale_for("en-US", "dictate") == "en-IN"

    with pytest.raises(SarvamValidationError, match="sarvam_locale_for"):
        DictateRequest(audio_bytes=b"wav", filename="a.wav", language_code="od-IN")
    with pytest.raises(SarvamValidationError, match="Unsupported Dictate language_code"):
        DictateRequest(audio_bytes=b"wav", filename="a.wav", language_code="en-US")
    with pytest.raises(SarvamValidationError, match="Unsupported Dictate language_code"):
        DictateRequest(audio_bytes=b"wav", filename="a.wav", language_code="fr-FR")

    # Response returning legacy od-IN must also fail closed.
    req = DictateRequest(audio_bytes=b"wav", filename="a.wav", language_code="or-IN")
    bad_body = fixture_dictate_response("hi", "od-IN")
    with pytest.raises(SarvamValidationError, match="od-IN"):
        parse_dictate_response(bad_body, request=req, latency_s=0.0)


def test_dictate_clip_limits_vocabulary_and_model_bounds():
    # Over 10 MB rejected
    with pytest.raises(SarvamBudgetCapError, match="10 MB"):
        DictateRequest(audio_bytes=b"\x00" * (MAX_AUDIO_BYTES + 1), filename="big.wav", language_code="en-IN")
    # Over 30s explicit duration rejected
    with pytest.raises(SarvamBudgetCapError, match="30s"):
        DictateRequest(audio_bytes=b"wav", filename="long.wav", language_code="en-IN", duration_s=MAX_CLIP_DURATION_S + 0.1)
    # Over 30s real WAV header rejected even when duration_s is omitted
    long_wav = _make_wav_bytes(31.0, sample_rate=100)
    with pytest.raises(SarvamBudgetCapError, match="30s"):
        DictateRequest(audio_bytes=long_wav, filename="long_hdr.wav", language_code="en-IN")
    # Invalid duration values
    with pytest.raises(SarvamValidationError):
        DictateRequest(audio_bytes=b"wav", filename="a.wav", language_code="en-IN", duration_s=0.0)
    with pytest.raises(SarvamValidationError):
        DictateRequest(audio_bytes=b"wav", filename="a.wav", language_code="en-IN", duration_s=True)  # type: ignore[arg-type]
    # Vocabulary > 1000 rejected
    with pytest.raises(SarvamValidationError, match="1000"):
        DictateRequest(
            audio_bytes=b"wav",
            filename="a.wav",
            language_code="en-IN",
            vocabulary=tuple(f"term{i}" for i in range(MAX_VOCABULARY_TERMS + 1)),
        )
    # Invalid model rejected
    with pytest.raises(SarvamValidationError, match="Unsupported Dictate model"):
        DictateRequest(audio_bytes=b"wav", filename="a.wav", language_code="en-IN", model="dictate-v0")
    # dictate-v1 alias accepted
    ok = DictateRequest(audio_bytes=b"wav", filename="a.wav", language_code="bn-IN", model="dictate-v1")
    assert ok.model == "dictate-v1" and ok.language_code == "bn-IN"


def test_dictate_malformed_json_and_schema_validation():
    req = DictateRequest(audio_bytes=b"wav", filename="note.wav", language_code="en-IN")
    bad_json = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, text="not-json")))
    ad = DictateAdapter(api_key="sk-t", http_client=bad_json)
    with pytest.raises(SarvamValidationError, match="invalid JSON"):
        ad.dictate(req)
    assert ad.calls_attempted == 1 and ad.calls_succeeded == 0

    for bad_payload in (
        [],
        {"text": "x", "language_code": "en-IN", "model": "dictate-v1", "usage": {"audio_duration_s": 1.0}},
        {"transcript": "x", "language_code": "en-IN", "model": "dictate-v1", "usage": {"audio_duration_s": 1.0}},
        {"transcript": "x", "text": "x", "language_code": "en-IN", "model": "dictate-v1"},
        {"transcript": "x", "text": "x", "language_code": "en-IN", "model": "dictate-v1", "usage": {"audio_duration_s": -1.0}},
        {"transcript": "x", "text": "x", "language_code": "en-IN", "model": "dictate-v1", "usage": {"audio_duration_s": 31.0}},
        {"transcript": "x", "text": "x", "language_code": "en-IN", "model": "dictate-v1", "usage": {"audio_duration_s": True}},
    ):
        with pytest.raises(SarvamValidationError):
            parse_dictate_response(bad_payload, request=req, latency_s=0.0)


def test_dictate_live_gate_attempt_counting_and_secret_scrubbing():
    req = DictateRequest(audio_bytes=b"wav", filename="note.wav", language_code="en-IN")

    # Default blocks live network
    with pytest.raises(LiveCallBlockedError):
        DictateAdapter(api_key="sk-t").dictate(req)

    # Real httpx.Client cannot bypass allow_live=False
    with httpx.Client() as real_client:
        with pytest.raises(LiveCallBlockedError, match="MockTransport"):
            DictateAdapter(api_key="sk-t", allow_live=False, http_client=real_client).dictate(req)

    # Pre-send attempt count on 403, 402, 500, and transport error + secret scrubbing
    secret = "sk-dict+secret/42=z"
    quoted = urllib.parse.quote(secret, safe="")

    for status, expected_exc in ((403, SarvamAuthError), (402, SarvamQuotaError), (500, SarvamAPIError)):
        client = httpx.Client(
            transport=httpx.MockTransport(
                lambda r, st=status: httpx.Response(
                    st,
                    json={
                        "error": {
                            "code": f"ERR_{secret}",
                            "request_id": f"rid_{quoted}",
                            "param": f"p_{secret}",
                            "message": f"failed {secret} {quoted}",
                        }
                    },
                )
            )
        )
        ad = DictateAdapter(api_key=secret, max_calls=1, http_client=client)
        with pytest.raises(expected_exc) as exc_info:
            ad.dictate(req)
        assert ad.calls_attempted == 1 and ad.calls_made == 1 and ad.calls_succeeded == 0
        assert secret not in str(exc_info.value)
        assert quoted not in str(exc_info.value)
        if expected_exc is SarvamAPIError:
            err = exc_info.value
            assert secret not in (err.code or "") and quoted not in (err.request_id or "") and secret not in (err.param or "")
        with pytest.raises(SarvamBudgetCapError):
            ad.dictate(req)

    # Transport error scrubs secret and counts attempt
    def boom(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"conn leak {secret}", request=request)

    ad_err = DictateAdapter(api_key=secret, max_calls=1, http_client=httpx.Client(transport=httpx.MockTransport(boom)))
    with pytest.raises(SarvamIntegrationError) as tr_exc:
        ad_err.dictate(req)
    assert ad_err.calls_attempted == 1 and ad_err.calls_succeeded == 0
    assert secret not in str(tr_exc.value)


def test_reviewer_dictation_note_workflow_e_invariants():
    req = DictateRequest(audio_bytes=b"wav", filename="rev.wav", language_code="kn-IN")
    resp = DictateAdapter(
        api_key="sk-t",
        http_client=make_dictate_mock_client("ಮಾನವ ಪರಿಶೀಲನೆ", "kn-IN"),
    ).dictate(req)

    note = build_reviewer_dictation_note(
        resp,
        bound_decision_outcome="REVIEW",
        contract_version="sdc-p0-v0.2-offline",
        reviewer_label_suggestion="alarm",
    )
    assert isinstance(note, ReviewerDictationNote)
    assert note.requires_user_confirmation is True
    assert note.can_override_decision is False
    assert note.can_execute_external_action is False
    assert note.to_dict()["dictation_provenance"]["source_product"] == "dictate"

    # ABSTAIN allowed
    abstain_note = build_reviewer_dictation_note(resp, bound_decision_outcome="ABSTAIN")
    assert abstain_note.bound_decision_outcome == "ABSTAIN"

    # ACCEPT rejected
    with pytest.raises(SarvamValidationError, match="ABSTAIN"):
        build_reviewer_dictation_note(resp, bound_decision_outcome="ACCEPT")

    # Cannot disable safety flags
    with pytest.raises(SarvamValidationError):
        ReviewerDictationNote(
            bound_decision_outcome="REVIEW",
            dictation=resp,
            note_text="x",
            can_override_decision=True,
        )
    with pytest.raises(SarvamValidationError):
        ReviewerDictationNote(
            bound_decision_outcome="REVIEW",
            dictation=resp,
            note_text="x",
            requires_user_confirmation=False,
        )
    with pytest.raises(SarvamValidationError):
        ReviewerDictationNote(
            bound_decision_outcome="REVIEW",
            dictation=resp,
            note_text="x",
            can_execute_external_action=True,
        )


def test_all_owned_httpx_clients_pass_trust_env_false():
    integrations_dir = Path(__file__).resolve().parents[1] / "src" / "conformaindic" / "integrations"
    for filename in ("dictate.py", "sarvam_105b.py", "saaras.py", "bulbul.py", "translate.py", "doc_ai.py", "token_factory.py"):
        src = (integrations_dir / filename).read_text(encoding="utf-8")
        assert "httpx.Client(timeout=self.timeout_s, trust_env=False, follow_redirects=False)" in src, (
            f"{filename} must construct owned httpx.Client with trust_env=False"
        )
    prism_src = (integrations_dir / "prism.py").read_text(encoding="utf-8")
    assert "trust_env=False" in prism_src
    assert "allow_live=self.allow_live" in prism_src


def test_user_confirmation_and_isolation_flags_cannot_be_disabled():
    with pytest.raises(SarvamValidationError, match="requires_user_confirmation"):
        TranscriptResult(
            transcript="hi",
            language_code="en-IN",
            language_probability=0.9,
            model="saaras:v4",
            mode="transcribe",
            audio_sha256="0" * 64,
            filename="a.wav",
            request_id=None,
            latency_s=0.0,
            requires_user_confirmation=False,
        )
    with pytest.raises(SarvamValidationError, match="requires_user_confirmation"):
        UntrustedDocumentExtract(
            job_id="j",
            filename="a.pdf",
            language="en-IN",
            document_sha256="0" * 64,
            pages_processed=1,
            raw_text_length=2,
            sanitized_text="hi",
            truncated=False,
            injection_flags=(),
            requires_user_confirmation=False,
        )
    with pytest.raises(SarvamValidationError, match="is_translated_input"):
        TranslationResult(
            original_text="a",
            translated_text="b",
            source_language_code="hi-IN",
            target_language_code="en-IN",
            model="mayura:v1",
            mode="formal",
            request_id=None,
            latency_s=0.0,
            estimated_inr=0.0,
            is_translated_input=False,
        )
    with pytest.raises(SarvamValidationError, match="TRANSLATED_ROBUSTNESS_PATH"):
        TranslationResult(
            original_text="a",
            translated_text="b",
            source_language_code="hi-IN",
            target_language_code="en-IN",
            model="mayura:v1",
            mode="formal",
            request_id=None,
            latency_s=0.0,
            estimated_inr=0.0,
            path_tag="NATIVE_PATH",
        )
    with pytest.raises(SarvamValidationError, match="never_overrides_verdict"):
        AdvisoryExplanation(
            model="sarvam-105b",
            text="ok",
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
            never_overrides_verdict=False,
        )


def test_all_7_adapters_across_all_11_application_languages_offline():
    assert len(APP_LANGUAGES) == 11
    assert set(FIXTURE_UTTERANCES_11_LANGS.keys()) == {spec.code for spec in APP_LANGUAGES}
    dec, contract = _default_decision_and_contract()
    assert dec.outcome in (DecisionOutcome.REVIEW, DecisionOutcome.ABSTAIN)
    opts = list(SCENARIO_CRITERIA.keys())

    for spec in APP_LANGUAGES:
        sample = FIXTURE_UTTERANCES_11_LANGS[spec.code]
        rest_code = sarvam_locale_for(spec.code, "stt_rest")
        tts_code = sarvam_locale_for(spec.code, "tts")
        tr_code = sarvam_locale_for(spec.code, "translate")
        doc_code = sarvam_locale_for(spec.code, "doc_ai")
        dict_code = sarvam_locale_for(spec.code, "dictate")

        # Critical locale checks: Bengali=bn-IN, English=en-IN, Odia=od-IN vs or-IN
        if spec.code == "bn-IN":
            assert rest_code == tts_code == tr_code == doc_code == dict_code == "bn-IN"
        elif spec.code == "en-US":
            assert rest_code == tts_code == tr_code == doc_code == dict_code == "en-IN"
        elif spec.code == "od-IN":
            assert rest_code == tts_code == tr_code == doc_code == "od-IN"
            assert dict_code == "or-IN"

        # 1. Prism
        prism_rec = PrismDecisionAdapter(
            api_key="sk-t",
            http_client=make_prism_mock_client(
                question_id=SCENARIO_QUESTION_ID, options=opts, winner="alarm"
            ),
        ).classify(
            sample["native"],
            record_id=f"p3-{spec.code}",
            language=spec.code,
            taxonomy_id="massive-1.1-scenarios-18",
            question_id=SCENARIO_QUESTION_ID,
            criteria=SCENARIO_CRITERIA,
        )
        assert prism_rec.provenance.source_kind == "offline_fixture"

        # 2. Sarvam 105B
        exp = Sarvam105BAdapter(
            api_key="sk-t",
            http_client=make_sarvam_105b_mock_client(
                contract_version=contract.contract_version,
                outcome=dec.outcome.value,
                recommended_label=dec.recommended_label,
                top_probability=dec.top_probability,
                reason_codes=dec.reason_codes,
                language_code=rest_code,
            ),
        ).explain(ExplanationRequest(utterance_excerpt=sample["native"], language_code=rest_code, decision=dec, contract=contract))
        assert exp.never_overrides_verdict is True

        # 3. Saaras
        stt = SaarasSTTAdapter(
            api_key="sk-t",
            http_client=make_saaras_mock_client(sample["native"], rest_code),
        ).transcribe(TranscriptionRequest(audio_bytes=b"RIFFwav", filename=f"{spec.code}.wav", language_code=rest_code))
        assert stt.requires_user_confirmation is True
        assert stt.to_provenance()["requires_user_confirmation"] is True

        # 4. Bulbul
        script = ApprovedSpeechScript.from_decision_result(dec, language_code=tts_code)
        tts = BulbulTTSAdapter(api_key="sk-t", http_client=make_bulbul_mock_client()).synthesize(script)
        assert tts.audio_bytes.startswith(b"RIFF")

        # 5. Mayura / Translate (skip self-translation en-IN -> en-IN? No, verify non-en -> en-IN & en-IN -> hi-IN)
        target_code = "hi-IN" if tr_code == "en-IN" else "en-IN"
        tr = TranslateAdapter(
            api_key="sk-t",
            http_client=make_translate_mock_client(sample["en"], tr_code),
        ).translate(TranslationRequest(text=sample["native"], source_language_code=tr_code, target_language_code=target_code))
        assert tr.is_translated_input is True
        assert tr.path_tag == "TRANSLATED_ROBUSTNESS_PATH"
        assert tr.to_provenance()["is_translated_input"] is True

        # 6. Document AI
        doc = DocumentAIAdapter(
            api_key="sk-t",
            http_client=make_doc_ai_mock_client(filename=f"{spec.code}.pdf", language=doc_code, blocks=[sample["native"]]),
        ).parse_document(DocumentParseRequest(file_bytes=b"%PDF-1.4", filename=f"{spec.code}.pdf", language=doc_code))
        assert doc.trusted is False
        assert doc.requires_user_confirmation is True
        assert doc.to_prism_state()["requires_user_confirmation"] is True
        assert doc.to_provenance()["requires_user_confirmation"] is True

        # 7. Dictate
        dic = DictateAdapter(
            api_key="sk-t",
            http_client=make_dictate_mock_client(sample["dictation_note"], dict_code),
        ).dictate(DictateRequest(audio_bytes=b"RIFFwav", filename=f"note_{spec.code}.wav", language_code=dict_code))
        assert dic.language_code == dict_code
        assert dic.requires_user_confirmation is True
        assert dic.can_override_decision is False
        assert dic.can_execute_external_action is False


def test_registry_exports_and_doc_ai_unsupported_language_guard():
    for sym in ("DictateAdapter", "DictateRequest", "DictateResponse", "ReviewerDictationNote", "build_reviewer_dictation_note"):
        assert sym in integrations_pkg.__all__
        assert hasattr(integrations_pkg, sym)
    status_map = get_product_status_map()
    assert len(PRODUCT_REGISTRY) == 7
    assert "token-factory" not in status_map
    assert "token-factory" in EXCLUDED_AUDIT_ONLY_PRODUCTS
    assert all(p.adapter_status == "OFFLINE_ADAPTER_VERIFIED" for p in PRODUCT_REGISTRY)
    assert all(p.live_verification_status == "LIVE_SMOKE_VERIFIED" for p in PRODUCT_REGISTRY)
    assert status_map["sarvam-prism"].live_calls_executed == 40
    assert status_map["dictate"].live_calls_executed == 1
    assert "or-IN only" in status_map["dictate"].eligibility_note
    assert "requires_user_confirmation=True" in status_map["dictate"].eligibility_note

    with pytest.raises(SarvamValidationError, match="Unsupported Document AI language"):
        DocumentParseRequest(file_bytes=b"%PDF", filename="fr.pdf", language="fr-FR")
    with pytest.raises(SarvamValidationError, match="sarvam_locale_for"):
        DocumentParseRequest(file_bytes=b"%PDF", filename="od.pdf", language="or-IN")
    with pytest.raises(SarvamValidationError, match="sarvam_locale_for"):
        TranscriptionRequest(audio_bytes=b"wav", filename="od.wav", language_code="or-IN")
    with pytest.raises(SarvamValidationError, match="sarvam_locale_for"):
        TranslationRequest(text="hi", source_language_code="or-IN", target_language_code="en-IN")
    with pytest.raises(SarvamValidationError, match="sarvam_locale_for"):
        ApprovedSpeechScript.from_decision_result(_default_decision_and_contract()[0], language_code="or-IN")

    # Verify parse_dictate_response signature stays stable for app_service integration
    sig = inspect.signature(parse_dictate_response)
    assert {"body", "request", "latency_s", "source_kind", "request_id"}.issubset(sig.parameters)
