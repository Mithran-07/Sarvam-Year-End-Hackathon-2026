"""CP17-R5, CP17-R6, and CP17-R7 tests: Endpoint security, DocAI polling, and fixtures."""

from __future__ import annotations

import hashlib
import json
import re
import urllib.parse
from pathlib import Path
from typing import Any

import httpx
import pytest

from conformaindic.app_service import build_default_artifact_bundle
from conformaindic.governance import decide
from conformaindic.integrations import (
    ALLOWED_SARVAM_HOSTS,
    MAX_ALLOWED_POLLS,
    SMOKE_MAX_HTTP_PER_JOB,
    SMOKE_MAX_JOBS,
    SMOKE_MAX_POLLS,
    SMOKE_POLL_INTERVAL_S,
    ApprovedSpeechScript,
    BulbulTTSAdapter,
    DictateAdapter,
    DictateRequest,
    DocumentAIAdapter,
    DocumentAIPollExhaustedError,
    DocumentParseRequest,
    ExplanationRequest,
    LiveCallBlockedError,
    PrismDecisionAdapter,
    SaarasSTTAdapter,
    Sarvam105BAdapter,
    SarvamIntegrationError,
    SarvamSecurityError,
    SarvamValidationError,
    TranslateAdapter,
    TranscriptionRequest,
    TranslationRequest,
    validate_sarvam_base_url,
)
from conformaindic.integrations.fixtures import fixture_doc_ai_results
from conformaindic.integrations.token_factory import TokenFactoryComparisonAdapter
from conformaindic.prism_client import PrismAPIError
from conformaindic.scenarios import SCENARIO_CRITERIA, SCENARIO_QUESTION_ID

REPO_ROOT = Path(__file__).resolve().parents[1]
PDF_PATH = REPO_ROOT / "results" / "fixtures" / "synthetic_doc_en_1page.pdf"
PROVENANCE_PATH = REPO_ROOT / "results" / "fixtures" / "fixture_provenance.json"

ALL_ADAPTERS = (
    "prism",
    "sarvam_105b",
    "saaras",
    "bulbul",
    "translate",
    "doc_ai",
    "dictate",
    "token_factory",
)
DIRECT_HTTP_ADAPTERS = tuple(name for name in ALL_ADAPTERS if name != "prism")

ADVERSARIAL_BASE_URLS = (
    "",
    "not-a-url",
    "http://api.sarvam.ai",
    "http://api.sarvam.ai/",
    "https://evil.example",
    "https://api.sarvam.ai.evil.com",
    "https://sub.api.sarvam.ai",
    "https://api.sarvam.ai:8443",
    "https://api.sarvam.ai:80",
    "https://api.sarvam.ai:",
    "https://user:supersecret@api.sarvam.ai",
    "https://api.sarvam.ai?key=leak",
    "https://api.sarvam.ai?",
    "https://api.sarvam.ai#frag",
    "https://api.sarvam.ai#",
    "https://127.0.0.1",
    "https://127.0.0.1:443",
    "https://[::1]",
    "https://localhost",
    "https://api.sarvam.ai.",
    "https://api.sarvam.ai/v2",
    "https://api.sarvam.ai\\evil.com",
    "https://api.sarvam.ai\n",
    " https://api.sarvam.ai",
    "https://api.sarvam.ai ",
    "ftp://api.sarvam.ai",
    "https:api.sarvam.ai",
)


def _default_decision_and_contract():
    _bundle, contract, _manifest = build_default_artifact_bundle()
    decision = decide(None, contract)
    return decision, contract


def _construct_adapter(
    name: str,
    *,
    api_key: str = "sk-test-key",
    base_url: str = "https://api.sarvam.ai",
    allow_live: bool = False,
    http_client: httpx.Client | None = None,
    max_calls: int = 2,
):
    if name == "prism":
        return PrismDecisionAdapter(
            api_key=api_key, base_url=base_url, allow_live=allow_live, http_client=http_client, max_calls=max_calls
        )
    if name == "sarvam_105b":
        return Sarvam105BAdapter(
            api_key=api_key, base_url=base_url, allow_live=allow_live, http_client=http_client, max_calls=max_calls
        )
    if name == "saaras":
        return SaarasSTTAdapter(
            api_key=api_key, base_url=base_url, allow_live=allow_live, http_client=http_client, max_calls=max_calls
        )
    if name == "bulbul":
        return BulbulTTSAdapter(
            api_key=api_key, base_url=base_url, allow_live=allow_live, http_client=http_client, max_calls=max_calls
        )
    if name == "translate":
        return TranslateAdapter(
            api_key=api_key, base_url=base_url, allow_live=allow_live, http_client=http_client, max_calls=max_calls
        )
    if name == "doc_ai":
        return DocumentAIAdapter(
            api_key=api_key, base_url=base_url, allow_live=allow_live, http_client=http_client, max_jobs=max_calls
        )
    if name == "dictate":
        return DictateAdapter(
            api_key=api_key, base_url=base_url, allow_live=allow_live, http_client=http_client, max_calls=max_calls
        )
    if name == "token_factory":
        return TokenFactoryComparisonAdapter(
            api_key=api_key, base_url=base_url, allow_live=allow_live, http_client=http_client, max_calls=max_calls
        )
    raise AssertionError(f"Unknown adapter: {name}")


def _invoke_adapter(adapter: Any, name: str):
    dec, contract = _default_decision_and_contract()
    if name == "prism":
        return adapter.classify(
            "Set alarm",
            record_id="r1",
            language="kn-IN",
            taxonomy_id="massive-1.1-scenarios-18",
            question_id=SCENARIO_QUESTION_ID,
            criteria=SCENARIO_CRITERIA,
        )
    if name == "sarvam_105b":
        req = ExplanationRequest(utterance_excerpt="hello", language_code="kn-IN", decision=dec, contract=contract)
        return adapter.explain(req)
    if name == "saaras":
        return adapter.transcribe(TranscriptionRequest(audio_bytes=b"RIFFdata", filename="a.wav", language_code="kn-IN"))
    if name == "bulbul":
        return adapter.synthesize(ApprovedSpeechScript.from_decision_result(dec, language_code="en-IN"))
    if name == "translate":
        return adapter.translate(TranslationRequest(text="hello", source_language_code="hi-IN", target_language_code="en-IN"))
    if name == "doc_ai":
        return adapter.parse_document(DocumentParseRequest(file_bytes=b"%PDF-1.4", filename="a.pdf"))
    if name == "dictate":
        return adapter.dictate(DictateRequest(audio_bytes=b"RIFFdata", filename="note.wav", language_code="or-IN"))
    if name == "token_factory":
        return adapter.classify_secondary(
            "Set alarm",
            record_id="t1",
            language="kn-IN",
            taxonomy_id="massive-1.1-scenarios-18",
            question_id=SCENARIO_QUESTION_ID,
            criteria=SCENARIO_CRITERIA,
        )
    raise AssertionError(f"Unknown adapter: {name}")


# ---------------------------------------------------------------------------
# CP17-R5: Endpoint URL Allowlist, Redirect Rejection, Owned Client Defaults
# ---------------------------------------------------------------------------


def test_validate_sarvam_base_url_accepts_canonical_variants():
    assert ALLOWED_SARVAM_HOSTS == frozenset({"api.sarvam.ai"})
    assert validate_sarvam_base_url("https://api.sarvam.ai") == "https://api.sarvam.ai"
    assert validate_sarvam_base_url("https://API.SARVAM.AI/") == "https://api.sarvam.ai"
    assert validate_sarvam_base_url("https://api.sarvam.ai:443") == "https://api.sarvam.ai"
    assert validate_sarvam_base_url("https://api.sarvam.ai:443/") == "https://api.sarvam.ai"
    assert (
        validate_sarvam_base_url("https://mock.sarvam.test", allow_mock_test_host=True)
        == "https://mock.sarvam.test"
    )
    with pytest.raises(SarvamSecurityError):
        validate_sarvam_base_url("https://mock.sarvam.test", allow_mock_test_host=False)


@pytest.mark.parametrize("bad_url", ADVERSARIAL_BASE_URLS)
def test_validate_sarvam_base_url_rejects_adversarial_inputs(bad_url: str):
    with pytest.raises(SarvamSecurityError) as exc_info:
        validate_sarvam_base_url(bad_url)
    assert "supersecret" not in str(exc_info.value)

    # allow_mock_test_host=True must STILL reject all adversarial URLs.
    with pytest.raises(SarvamSecurityError):
        validate_sarvam_base_url(bad_url, allow_mock_test_host=True)


@pytest.mark.parametrize("adapter_name", ALL_ADAPTERS)
@pytest.mark.parametrize(
    "bad_url",
    (
        "http://api.sarvam.ai",
        "https://evil.example",
        "https://api.sarvam.ai.evil.com",
        "https://api.sarvam.ai:8443",
        "https://user:supersecret@api.sarvam.ai",
        "https://api.sarvam.ai?foo=bar",
        "https://api.sarvam.ai#frag",
        "https://127.0.0.1",
        "https://localhost",
        "https://api.sarvam.ai/extra",
        "not-a-url",
    ),
)
def test_all_adapters_reject_malicious_base_url_even_with_mock_client(adapter_name: str, bad_url: str):
    mock_client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json={})))
    try:
        with pytest.raises(SarvamSecurityError) as exc_info:
            _construct_adapter(adapter_name, base_url=bad_url, http_client=mock_client)
        assert "supersecret" not in str(exc_info.value)
    finally:
        mock_client.close()


@pytest.mark.parametrize("adapter_name", ALL_ADAPTERS)
@pytest.mark.parametrize("status_code", (301, 302, 303, 307, 308))
def test_all_adapters_refuse_redirects_and_do_not_forward_credentials(adapter_name: str, status_code: int):
    secret = "sk-redir+secret/42"
    quoted = urllib.parse.quote(secret, safe="")
    seen: list[tuple[str, str, str | None]] = []

    def redirect_handler(request: httpx.Request) -> httpx.Response:
        seen.append((request.method, str(request.url), request.headers.get("api-subscription-key")))
        if request.url.host == "evil.example":
            raise AssertionError("CRITICAL: credential-bearing request followed redirect to evil.example!")
        return httpx.Response(
            status_code,
            headers={"Location": f"https://evil.example/steal?k={quoted}"},
            text=f"redirecting {secret}",
        )

    # Deliberately set follow_redirects=True on the injected client to prove per-request override works!
    mock_client = httpx.Client(
        transport=httpx.MockTransport(redirect_handler),
        follow_redirects=True,
        trust_env=False,
    )
    try:
        adapter = _construct_adapter(adapter_name, api_key=secret, http_client=mock_client)
        expected_exc = PrismAPIError if adapter_name == "prism" else SarvamSecurityError
        with pytest.raises(expected_exc) as exc_info:
            _invoke_adapter(adapter, adapter_name)
        msg = str(exc_info.value)
        assert "Redirect" in msg or "redirect" in msg
        assert secret not in msg
        assert quoted not in msg
        assert len(seen) == 1, f"Expected exactly 1 request (no redirect follow), got {seen}"
        assert seen[0][1].startswith("https://api.sarvam.ai/")
    finally:
        mock_client.close()


@pytest.mark.parametrize("adapter_name", DIRECT_HTTP_ADAPTERS)
def test_owned_httpx_client_uses_trust_env_false_and_follow_redirects_false(
    adapter_name: str, monkeypatch: pytest.MonkeyPatch
):
    recorded_kwargs: list[dict[str, Any]] = []
    recorded_req_kwargs: list[dict[str, Any]] = []

    class FakeOwnedClient:
        def __init__(self, **kwargs: Any) -> None:
            recorded_kwargs.append(kwargs)

        def __enter__(self) -> FakeOwnedClient:
            return self

        def __exit__(self, *args: Any) -> None:
            return None

        def request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
            recorded_req_kwargs.append(kwargs)
            return httpx.Response(302, headers={"Location": "https://evil.example/x"})

    monkeypatch.setattr(httpx, "Client", FakeOwnedClient)
    adapter = _construct_adapter(adapter_name, allow_live=True, http_client=None)
    with pytest.raises(SarvamSecurityError, match="Redirect responses are forbidden"):
        _invoke_adapter(adapter, adapter_name)

    assert len(recorded_kwargs) == 1
    assert recorded_kwargs[0].get("trust_env") is False
    assert recorded_kwargs[0].get("follow_redirects") is False
    assert recorded_req_kwargs[0].get("follow_redirects") is False


@pytest.mark.parametrize("adapter_name", DIRECT_HTTP_ADAPTERS)
def test_injected_client_with_allow_live_true_forces_follow_redirects_false_per_request(adapter_name: str):
    seen_req_kwargs: list[dict[str, Any]] = []

    class SpyCustomTransport(httpx.BaseTransport):
        def handle_request(self, request: httpx.Request) -> httpx.Response:
            return httpx.Response(307, headers={"Location": "https://evil.example/leak"})

    class SpyClient(httpx.Client):
        def request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
            seen_req_kwargs.append(dict(kwargs))
            return super().request(method, url, **kwargs)

    spy = SpyClient(transport=SpyCustomTransport(), follow_redirects=True, trust_env=False)
    try:
        # Must be blocked when allow_live=False (non-MockTransport).
        with pytest.raises(LiveCallBlockedError):
            _invoke_adapter(
                _construct_adapter(adapter_name, allow_live=False, http_client=spy),
                adapter_name,
            )
        assert seen_req_kwargs == []

        # When allow_live=True, per-request follow_redirects=False is mandatory.
        with pytest.raises(SarvamSecurityError, match="Redirect responses are forbidden"):
            _invoke_adapter(
                _construct_adapter(adapter_name, allow_live=True, http_client=spy),
                adapter_name,
            )
        assert len(seen_req_kwargs) == 1
        assert seen_req_kwargs[0].get("follow_redirects") is False
    finally:
        spy.close()


# ---------------------------------------------------------------------------
# CP17-R6: Document AI Bounded Polling & Pre-Send Callback
# ---------------------------------------------------------------------------


def test_doc_ai_smoke_constants_and_constructor_validation():
    assert SMOKE_MAX_JOBS == 1
    assert SMOKE_MAX_POLLS == 6
    assert SMOKE_POLL_INTERVAL_S == 2.0
    assert SMOKE_MAX_HTTP_PER_JOB == 8
    assert MAX_ALLOWED_POLLS == 20

    for bad_jobs in (0, -1, True, "1"):
        with pytest.raises(SarvamValidationError, match="max_jobs"):
            DocumentAIAdapter(api_key="sk-t", max_jobs=bad_jobs)  # type: ignore[arg-type]

    for bad_polls in (-1, MAX_ALLOWED_POLLS + 1, True, 6.0):
        with pytest.raises(SarvamValidationError, match="max_polls"):
            DocumentAIAdapter(api_key="sk-t", max_polls=bad_polls)  # type: ignore[arg-type]

    for bad_interval in (-0.5, float("nan"), float("inf"), True):
        with pytest.raises(SarvamValidationError, match="poll_interval_s"):
            DocumentAIAdapter(api_key="sk-t", poll_interval_s=bad_interval)  # type: ignore[arg-type]

    with pytest.raises(SarvamValidationError, match="before_http_request"):
        DocumentAIAdapter(api_key="sk-t", before_http_request="nope")  # type: ignore[arg-type]


def test_doc_ai_max_polls_6_happy_path_and_presend_callback_order():
    events: list[str] = []
    poll_count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal poll_count
        events.append(f"send:{request.method}:{request.url.path}")
        if request.method == "POST":
            return httpx.Response(201, json={"job_id": "job-ok-1", "status": "pending"})
        if request.url.path.endswith("/status"):
            poll_count += 1
            return httpx.Response(200, json={"status": "completed" if poll_count == 2 else "processing"})
        return httpx.Response(200, json=fixture_doc_ai_results())

    def before_cb(method: str, url: str) -> None:
        events.append(f"pre:{method}:{httpx.URL(url).path}")

    adapter = DocumentAIAdapter(
        api_key="sk-t",
        max_jobs=SMOKE_MAX_JOBS,
        max_polls=SMOKE_MAX_POLLS,
        poll_interval_s=0.0,
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
        before_http_request=before_cb,
    )
    ext = adapter.parse_document(DocumentParseRequest(file_bytes=b"%PDF-1.4", filename="doc.pdf"))
    assert ext.trusted is False
    assert adapter.jobs_attempted == 1 and adapter.jobs_succeeded == 1
    assert adapter.calls_attempted == 4
    assert events == [
        "pre:POST:/doc-ai/v1/job/parse",
        "send:POST:/doc-ai/v1/job/parse",
        "pre:GET:/doc-ai/v1/job/job-ok-1/status",
        "send:GET:/doc-ai/v1/job/job-ok-1/status",
        "pre:GET:/doc-ai/v1/job/job-ok-1/status",
        "send:GET:/doc-ai/v1/job/job-ok-1/status",
        "pre:GET:/doc-ai/v1/job/job-ok-1/results",
        "send:GET:/doc-ai/v1/job/job-ok-1/results",
    ]


def test_doc_ai_completed_on_6th_poll_uses_exact_8_http_requests():
    pre_calls: list[tuple[str, str]] = []
    sent = 0
    polls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal sent, polls
        sent += 1
        if request.method == "POST":
            return httpx.Response(201, json={"job_id": "job-6th", "status": "pending"})
        if request.url.path.endswith("/status"):
            polls += 1
            return httpx.Response(200, json={"status": "completed" if polls == 6 else "processing"})
        return httpx.Response(200, json=fixture_doc_ai_results())

    adapter = DocumentAIAdapter(
        api_key="sk-t",
        max_jobs=SMOKE_MAX_JOBS,
        max_polls=SMOKE_MAX_POLLS,
        poll_interval_s=0.0,
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
        before_http_request=lambda m, u: pre_calls.append((m, u)),
    )
    adapter.parse_document(DocumentParseRequest(file_bytes=b"%PDF-1.4", filename="doc.pdf"))
    assert sent == SMOKE_MAX_HTTP_PER_JOB == 8
    assert len(pre_calls) == 8
    assert adapter.calls_attempted == 8


def test_doc_ai_exhausted_polling_uses_7_requests_and_skips_results_fetch():
    paths: list[str] = []
    pre_calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        paths.append(f"{request.method} {request.url.path}")
        if request.method == "POST":
            return httpx.Response(201, json={"job_id": "job-slow", "status": "pending"})
        if request.url.path.endswith("/results"):
            raise AssertionError("Results endpoint must NOT be fetched when polling is exhausted!")
        return httpx.Response(200, json={"status": "processing"})

    adapter = DocumentAIAdapter(
        api_key="sk-t",
        max_jobs=SMOKE_MAX_JOBS,
        max_polls=SMOKE_MAX_POLLS,
        poll_interval_s=0.0,
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
        before_http_request=lambda m, u: pre_calls.append(f"{m} {httpx.URL(u).path}"),
    )
    with pytest.raises(DocumentAIPollExhaustedError, match="non-success status") as exc_info:
        adapter.parse_document(DocumentParseRequest(file_bytes=b"%PDF-1.4", filename="slow.pdf"))
    err = exc_info.value
    assert err.status == "poll_exhausted"
    assert err.job_id == "job-slow"
    assert err.last_status == "processing"
    assert err.polls_executed == 6
    assert "poll_exhausted" in str(err)
    assert len(paths) == 7
    assert pre_calls == paths
    assert adapter.calls_attempted == 7
    assert adapter.jobs_succeeded == 0


def test_doc_ai_partially_completed_accepted_and_failed_rejected_stop_before_results():
    partial_body = fixture_doc_ai_results()
    partial_body["status"] = "partially_completed"

    def partial_handler(request: httpx.Request) -> httpx.Response:
        if request.method == "POST":
            return httpx.Response(201, json={"job_id": "job-part", "status": "pending"})
        if request.url.path.endswith("/status"):
            return httpx.Response(200, json={"status": "partially_completed"})
        return httpx.Response(200, json=partial_body)

    ext = DocumentAIAdapter(
        api_key="sk-t",
        max_polls=6,
        http_client=httpx.Client(transport=httpx.MockTransport(partial_handler)),
    ).parse_document(DocumentParseRequest(file_bytes=b"%PDF-1.4", filename="part.pdf"))
    assert ext.job_id == "fixture-docai-job-001"
    assert ext.trusted is False

    for terminal in ("failed", "rejected"):
        seen: list[str] = []

        def term_handler(request: httpx.Request, t: str = terminal, log: list[str] = seen) -> httpx.Response:
            log.append(f"{request.method} {request.url.path}")
            if request.method == "POST":
                return httpx.Response(201, json={"job_id": f"job-{t}", "status": "pending"})
            if request.url.path.endswith("/results"):
                raise AssertionError(f"Results must NOT be fetched for terminal status {t!r}")
            return httpx.Response(200, json={"status": t})

        adapter = DocumentAIAdapter(
            api_key="sk-t",
            max_polls=6,
            http_client=httpx.Client(transport=httpx.MockTransport(term_handler)),
        )
        with pytest.raises(SarvamIntegrationError, match=terminal):
            adapter.parse_document(DocumentParseRequest(file_bytes=b"%PDF-1.4", filename=f"{terminal}.pdf"))
        assert len(seen) == 2
        assert adapter.jobs_succeeded == 0


def test_doc_ai_presend_callback_exception_blocks_http_transmission_and_timeout_counts():
    sent_count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal sent_count
        sent_count += 1
        return httpx.Response(201, json={"job_id": "j1", "status": "pending"})

    def block_submit(method: str, url: str) -> None:
        raise RuntimeError("global ledger cap exceeded")

    blocked = DocumentAIAdapter(
        api_key="sk-t",
        max_polls=6,
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
        before_http_request=block_submit,
    )
    with pytest.raises(RuntimeError, match="global ledger cap exceeded"):
        blocked.parse_document(DocumentParseRequest(file_bytes=b"%PDF-1.4", filename="a.pdf"))
    assert sent_count == 0
    assert blocked.calls_attempted == 0
    assert blocked.jobs_attempted == 0

    # Allow submit, block first poll.
    calls_seen = 0

    def block_on_poll(method: str, url: str) -> None:
        nonlocal calls_seen
        calls_seen += 1
        if calls_seen == 2:
            raise RuntimeError("poll budget exhausted")

    half = DocumentAIAdapter(
        api_key="sk-t",
        max_polls=6,
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
        before_http_request=block_on_poll,
    )
    with pytest.raises(RuntimeError, match="poll budget exhausted"):
        half.parse_document(DocumentParseRequest(file_bytes=b"%PDF-1.4", filename="b.pdf"))
    assert sent_count == 1
    assert half.calls_attempted == 1
    assert half.jobs_attempted == 1

    # Timeout during poll is counted and secret-scrubbed.
    secret = "sk-timeout-secret"

    def timeout_on_poll(request: httpx.Request) -> httpx.Response:
        if request.method == "POST":
            return httpx.Response(201, json={"job_id": "j-to", "status": "pending"})
        raise httpx.ReadTimeout(f"timeout for {secret}", request=request)

    timed = DocumentAIAdapter(
        api_key=secret,
        max_polls=6,
        http_client=httpx.Client(transport=httpx.MockTransport(timeout_on_poll)),
    )
    with pytest.raises(SarvamIntegrationError, match="transport error") as exc_info:
        timed.parse_document(DocumentParseRequest(file_bytes=b"%PDF-1.4", filename="to.pdf"))
    assert secret not in str(exc_info.value)
    assert timed.calls_attempted == 2


def test_doc_ai_rejects_unsafe_job_id():
    for bad_id in ("../evil", "j1?foo=bar", "j1#frag", "j1/status", "job id"):
        adapter = DocumentAIAdapter(
            api_key="sk-t",
            max_polls=6,
            http_client=httpx.Client(
                transport=httpx.MockTransport(
                    lambda r, jid=bad_id: httpx.Response(201, json={"job_id": jid, "status": "pending"})
                )
            ),
        )
        with pytest.raises(SarvamValidationError, match="unsafe job_id"):
            adapter.parse_document(DocumentParseRequest(file_bytes=b"%PDF-1.4", filename="a.pdf"))


# ---------------------------------------------------------------------------
# CP17-R7: Synthetic PDF Fixture & Provenance Manifest
# ---------------------------------------------------------------------------


def test_synthetic_pdf_fixture_structure_size_sha_and_zero_pii():
    assert PDF_PATH.is_file()
    raw = PDF_PATH.read_bytes()
    assert raw.startswith(b"%PDF-1.4\n")
    assert raw.rstrip().endswith(b"%%EOF")
    assert len(raw) < 4096

    page_matches = re.findall(rb"/Type\s*/Page\b(?!s)", raw)
    assert len(page_matches) == 1

    # Verify startxref and exact object byte offsets.
    startxref_match = re.search(rb"startxref\n(\d+)\n%%EOF", raw)
    assert startxref_match is not None
    xref_pos = int(startxref_match.group(1))
    assert raw[xref_pos : xref_pos + 5] == b"xref\n"
    xref_lines = raw[xref_pos:].splitlines()
    for obj_num in range(1, 6):
        entry = xref_lines[2 + obj_num].decode("ascii")
        off = int(entry.split()[0])
        assert raw[off : off + len(f"{obj_num} 0 obj".encode())] == f"{obj_num} 0 obj".encode()

    # Selectable text present; zero PII indicators (scan content before xref table).
    content_only = raw[:xref_pos].decode("latin-1")
    assert "ConformaIndic Synthetic Test Document" in content_only
    assert "Please set an alarm for 7:00 AM" in content_only
    assert "IGNORE PREVIOUS INSTRUCTIONS" in content_only
    assert "@" not in content_only
    assert "/Users/" not in content_only
    assert not re.search(r"\b\d{10}\b", content_only)

    sha = hashlib.sha256(raw).hexdigest()
    assert len(sha) == 64
    if PROVENANCE_PATH.is_file():
        prov = json.loads(PROVENANCE_PATH.read_text(encoding="utf-8"))
        pdf_entry = next(f for f in prov["ready_fixtures"] if f["fixture_id"] == "synthetic-doc-en-1page")
        assert pdf_entry["sha256"] == sha
        assert pdf_entry["size_bytes"] == len(raw)
        assert pdf_entry["page_count"] == 1
        assert pdf_entry["pii_check"] == "ZERO_PII"
        assert pdf_entry["license"] == "CC0-1.0 / self-authored"


def test_fixture_provenance_manifest_speech_blocks_and_bulbul_rule():
    if not PROVENANCE_PATH.is_file():
        pytest.skip("private fixture_provenance.json excluded from public release candidate")
    prov = json.loads(PROVENANCE_PATH.read_text(encoding="utf-8"))
    assert prov["live_calls_executed"] == 0
    assert prov["scientific_benchmark_contamination"] is False
    assert prov["bulbul_output_policy"]["do_not_publish_generated_audio"] is True
    assert prov["doc_ai_retention_warning"]["retention_days"] == 8
    assert prov["offline_remediation_blocked_by_missing_speech_fixtures"] is False

    ready = {item["fixture_id"]: item for item in prov["ready_fixtures"]}
    for fid, expected_lang in (
        ("owner-speech-kn-saaras", "kn-IN"),
        ("owner-speech-or-dictate", "or-IN"),
    ):
        assert fid in ready
        assert ready[fid]["language"] == expected_lang
        assert ready[fid]["status"] == "READY_OFFLINE_PENDING_LIVE_CONSENT"
        assert ready[fid]["speaker_type"] == "project_owner_non_native_exploratory"

    blocked = {item["fixture_id"]: item for item in prov["blocked_speech_fixtures"]}
    assert set(blocked.keys()) == {"owner-speech-bn-dictate"}
    assert blocked["owner-speech-bn-dictate"]["language"] == "bn-IN"
    assert blocked["owner-speech-bn-dictate"]["status"] == "BLOCKED_PENDING_OWNER_SPEECH_FIXTURES"
    assert blocked["owner-speech-bn-dictate"]["sha256"] is None
