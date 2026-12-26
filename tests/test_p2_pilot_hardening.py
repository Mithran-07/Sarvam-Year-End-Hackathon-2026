"""Comprehensive offline tests for P2 pilot hardening (Approved Diff A & Diff B).

All tests use controlled offline `httpx.MockTransport` with `trust_env=False`.
Zero live API calls, zero credits, zero network egress.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.parse
from pathlib import Path
from typing import Any

import httpx
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import pilot
from conformaindic.data.taxonomy import MASSIVE_60_INTENT_CRITERIA, MASSIVE_60_INTENTS
from conformaindic.prism_client import (
    DEFAULT_HISTORICAL_CALLS,
    HARD_MAX_CALLS,
    MAX_BOUNDED_RETRIES,
    BudgetCapError,
    BudgetLedgerError,
    PersistentBudgetLedger,
    PrismAPIError,
    PrismAuthError,
    PrismClientError,
    PrismLiveBlockedError,
    PrismQuotaError,
    SarvamPrismClient,
    compute_request_hashes,
    is_mock_http_client,
    make_offline_mock_client,
)
from conformaindic.validation import PrismValidationError

LOCAL_MASSIVE_DIR = REPO_ROOT / "data" / "massive-1.1" / "1.1"
PILOT_MANIFEST_PATH = REPO_ROOT / "results" / "pilot_train_manifest.json"


def _make_60_intent_response(
    winner: str = "alarm_query",
    p_top: float = 0.85,
    *,
    input_tokens: int = 412,
    request_id: str | None = "req-60-ok",
) -> dict[str, Any]:
    k = len(MASSIVE_60_INTENTS)
    rem = (1.0 - p_top) / (k - 1)
    probs = {opt: (p_top if opt == winner else rem) for opt in MASSIVE_60_INTENTS}
    expected_conf = (p_top - (1.0 / k)) / (1.0 - (1.0 / k))
    body: dict[str, Any] = {
        "model": "sarvam-prism",
        "answers": {
            pilot.QUESTION_ID: {
                "type": "choice",
                "choice": winner,
                "confidence": round(expected_conf, 6),
                "probabilities": probs,
            }
        },
        "usage": {"input_tokens": input_tokens, "output_tokens": 0},
    }
    if request_id is not None:
        body["request_id"] = request_id
    return body


def _make_inline_train_manifest(path: Path) -> Path:
    """Create a valid 24-primary + 8-repeat (32-call) clean train manifest with inline test utterances."""
    sample_intents = [
        ("recommendation", "recommendation_events"),
        ("calendar", "calendar_set"),
        ("social", "social_post"),
        ("audio", "audio_volume_mute"),
        ("alarm", "alarm_query"),
        ("lists", "lists_query"),
    ]
    items_by_lang: dict[str, list[dict[str, Any]]] = {}
    for lang in pilot.PRIMARY_LANGUAGES:
        lang_items = []
        for idx, (sc, intent) in enumerate(sample_intents):
            lang_items.append(
                {
                    "id": f"train-{idx:02d}",
                    "locale": lang,
                    "partition": "train",
                    "scenario": sc,
                    "intent": intent,
                    "repeat_count": 3 if idx == 0 else 1,
                    "extra_repeats": 2 if idx == 0 else 0,
                    "utt": f"synthetic train utterance {lang} #{idx} ({intent})",
                }
            )
        items_by_lang[lang] = lang_items

    manifest = {
        "schema_version": "1.0",
        "dataset_version": "1.1",
        "source_partition": "train",
        "primary_locales": list(pilot.PRIMARY_LANGUAGES),
        "items_by_language": items_by_lang,
        "clean_train_pool": {
            "disjoint_from_raw_dev_test_verified": True,
            "total_train_ids": 11514,
            "clean_train_count": 10841,
            "observed_intent_count": 60,
        },
        "call_budget": {
            "primary_per_lang": 6,
            "repeated_per_lang": 1,
            "extra_repeats_per_item": 2,
            "primary_calls": 24,
            "repeatability_calls": 8,
            "planned_total_calls": 32,
            "historical_day1_calls": 1,
            "reserve_calls": 15,
            "max_cumulative_calls": 48,
        },
        "include_utterances": True,
    }
    path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return path


# ---------------------------------------------------------------------------
# Diff A: SarvamPrismClient hardening tests
# ---------------------------------------------------------------------------


def test_presend_attempt_counting_on_http_500_transport_and_validation_failures():
    # 1. HTTP 500 counts pre-send and exhausts max_calls=1
    sent = 0

    def handler_500(req: httpx.Request) -> httpx.Response:
        nonlocal sent
        sent += 1
        return httpx.Response(500, json={"error": {"code": "INTERNAL", "message": "server boom"}})

    client = SarvamPrismClient(
        api_key="sk-test-presend",
        max_calls=1,
        http_client=make_offline_mock_client(handler_500),
    )
    with pytest.raises(PrismAPIError):
        client.classify_choice("hi", question_id=pilot.QUESTION_ID, criteria=MASSIVE_60_INTENT_CRITERIA)
    assert sent == 1
    assert client.calls_attempted == 1
    assert client.attempts_made == 1
    assert client.calls_made == 1
    assert client.calls_succeeded == 0

    # Second attempt refused BEFORE transport
    with pytest.raises(BudgetCapError):
        client.classify_choice("hi2", question_id=pilot.QUESTION_ID, criteria=MASSIVE_60_INTENT_CRITERIA)
    assert sent == 1

    # 2. Transport error counts pre-send
    def handler_conn(req: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down", request=req)

    client2 = SarvamPrismClient(
        api_key="sk-test-presend",
        max_calls=1,
        http_client=make_offline_mock_client(handler_conn),
    )
    with pytest.raises(PrismClientError):
        client2.classify_choice("hi", question_id=pilot.QUESTION_ID, criteria=MASSIVE_60_INTENT_CRITERIA)
    assert client2.calls_attempted == 1
    assert client2.calls_made == 1
    assert client2.calls_succeeded == 0
    with pytest.raises(BudgetCapError):
        client2.classify_choice("hi2", question_id=pilot.QUESTION_ID, criteria=MASSIVE_60_INTENT_CRITERIA)

    # 3. Schema validation failure counts pre-send and never increments calls_succeeded
    bad_200 = make_offline_mock_client(lambda req: httpx.Response(200, json={"model": "wrong"}))
    client3 = SarvamPrismClient(api_key="sk-test-presend", max_calls=1, http_client=bad_200)
    with pytest.raises(PrismValidationError):
        client3.classify_choice("hi", question_id=pilot.QUESTION_ID, criteria=MASSIVE_60_INTENT_CRITERIA)
    assert client3.calls_attempted == 1
    assert client3.calls_made == 1
    assert client3.calls_succeeded == 0


def test_bounded_retry_only_on_429_502_503_and_counts_each_retry_presend(tmp_path: Path):
    ledger_path = tmp_path / "ledger.json"
    statuses = [429, 503, 200]
    seen = 0
    sleeps: list[float] = []

    def handler(req: httpx.Request) -> httpx.Response:
        nonlocal seen
        code = statuses[seen]
        seen += 1
        if code == 200:
            return httpx.Response(
                200,
                json=_make_60_intent_response("weather_query", 0.91),
                headers={"x-request-id": "hdr-retry-ok"},
            )
        return httpx.Response(code, json={"error": {"code": f"ERR_{code}", "message": "transient"}})

    PersistentBudgetLedger(ledger_path).initialize_ledger()
    client = SarvamPrismClient(
        api_key="sk-retry-test",
        max_calls=5,
        max_retries=2,
        retry_backoff_s=0.25,
        sleep_fn=sleeps.append,
        budget_ledger=ledger_path,
        http_client=make_offline_mock_client(handler),
    )
    decision, _lat, _raw = client.classify_choice(
        "What is the weather?",
        question_id=pilot.QUESTION_ID,
        criteria=MASSIVE_60_INTENT_CRITERIA,
        instructions=pilot.INSTRUCTIONS,
    )
    assert decision.winner == "weather_query"
    assert len(decision.probabilities) == 60
    assert seen == 3
    assert client.calls_attempted == 3
    assert client.calls_made == 3
    assert client.calls_succeeded == 1
    assert sleeps == [0.25, 0.5]
    assert client.last_call_metadata is not None
    assert client.last_call_metadata.request_id == "hdr-retry-ok"
    assert client.last_call_metadata.attempts_used_for_call == 3
    assert client.last_call_metadata.cumulative_attempts == 1 + 3  # Day 1 historical + 3 attempts

    # Retry stops at max_calls cap before transmitting excess retry
    calls_502 = 0

    def always_502(req: httpx.Request) -> httpx.Response:
        nonlocal calls_502
        calls_502 += 1
        return httpx.Response(502, json={"error": {"code": "BAD_GATEWAY", "message": "down"}})

    capped_client = SarvamPrismClient(
        api_key="sk-retry-cap",
        max_calls=2,
        max_retries=2,
        http_client=make_offline_mock_client(always_502),
    )
    with pytest.raises(BudgetCapError):
        capped_client.classify_choice("test", question_id=pilot.QUESTION_ID, criteria=MASSIVE_60_INTENT_CRITERIA)
    assert calls_502 == 2
    assert capped_client.calls_attempted == 2

    with pytest.raises(ValueError):
        SarvamPrismClient(api_key="sk-x", max_retries=MAX_BOUNDED_RETRIES + 1)


@pytest.mark.parametrize(
    ("status_code", "expected_exc"),
    [
        (401, PrismAuthError),
        (402, PrismQuotaError),
        (403, PrismAuthError),
        (422, PrismAPIError),
        (500, PrismAPIError),
    ],
)
def test_fatal_statuses_and_schema_errors_never_retry_even_with_max_retries(status_code: int, expected_exc):
    attempts = 0

    def handler(req: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(status_code, json={"error": {"code": "FATAL", "message": "stop now"}})

    client = SarvamPrismClient(
        api_key="sk-no-retry",
        max_calls=5,
        max_retries=2,
        http_client=make_offline_mock_client(handler),
    )
    with pytest.raises(expected_exc):
        client.classify_choice("test", question_id=pilot.QUESTION_ID, criteria=MASSIVE_60_INTENT_CRITERIA)
    assert attempts == 1
    assert client.calls_attempted == 1

    # Schema validation failure also must NEVER retry
    val_attempts = 0

    def bad_schema(req: httpx.Request) -> httpx.Response:
        nonlocal val_attempts
        val_attempts += 1
        return httpx.Response(200, json={"model": "sarvam-prism", "answers": {}, "usage": {"input_tokens": 10, "output_tokens": 0}})

    client_val = SarvamPrismClient(
        api_key="sk-no-retry-val",
        max_calls=5,
        max_retries=2,
        http_client=make_offline_mock_client(bad_schema),
    )
    with pytest.raises(PrismValidationError):
        client_val.classify_choice("test", question_id=pilot.QUESTION_ID, criteria=MASSIVE_60_INTENT_CRITERIA)
    assert val_attempts == 1


def test_persistent_budget_ledger_48_ceiling_incl_day1_and_fail_closed_corruption(tmp_path: Path, monkeypatch):
    ledger_path = tmp_path / "budget_ledger.json"
    fsync_calls: list[int] = []
    real_fsync = os.fsync

    def spy_fsync(fd: int) -> None:
        fsync_calls.append(fd)
        real_fsync(fd)

    monkeypatch.setattr(os, "fsync", spy_fsync)

    ledger = PersistentBudgetLedger(ledger_path)
    init_state = ledger.initialize_ledger()
    assert init_state["historical_calls"] == DEFAULT_HISTORICAL_CALLS == 1
    assert init_state["attempts_recorded"] == 0
    assert init_state["total_attempts"] == 1
    assert init_state["hard_cap_calls"] == HARD_MAX_CALLS == 48
    assert ledger.remaining_calls() == 47
    assert len(fsync_calls) >= 1

    # Reserve 47 attempts across two separate client instances -> reaches exact 48 cumulative cap
    def ok_handler(req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=_make_60_intent_response())

    client_a = SarvamPrismClient(
        api_key="sk-ledger",
        max_calls=48,
        budget_ledger=ledger_path,
        http_client=make_offline_mock_client(ok_handler),
    )
    for i in range(25):
        client_a.classify_choice(f"utt-{i}", question_id=pilot.QUESTION_ID, criteria=MASSIVE_60_INTENT_CRITERIA)

    client_b = SarvamPrismClient(
        api_key="sk-ledger",
        max_calls=48,
        budget_ledger=ledger_path,
        http_client=make_offline_mock_client(ok_handler),
    )
    for i in range(22):
        client_b.classify_choice(f"utt-b-{i}", question_id=pilot.QUESTION_ID, criteria=MASSIVE_60_INTENT_CRITERIA)

    state_at_cap = ledger.read_state()
    assert state_at_cap["historical_calls"] == 1
    assert state_at_cap["attempts_recorded"] == 47
    assert state_at_cap["total_attempts"] == 48
    assert ledger.remaining_calls() == 0

    # 49th cumulative attempt MUST fail closed before sending HTTP
    extra_sent = False

    def should_not_fire(req: httpx.Request) -> httpx.Response:
        nonlocal extra_sent
        extra_sent = True
        return httpx.Response(200, json=_make_60_intent_response())

    client_c = SarvamPrismClient(
        api_key="sk-ledger",
        max_calls=48,
        budget_ledger=ledger_path,
        http_client=make_offline_mock_client(should_not_fire),
    )
    with pytest.raises(BudgetCapError, match="48/48"):
        client_c.classify_choice("over-cap", question_id=pilot.QUESTION_ID, criteria=MASSIVE_60_INTENT_CRITERIA)
    assert extra_sent is False

    # Corrupted / tampered ledgers MUST fail closed with BudgetLedgerError
    corrupt_cases = [
        "{not valid json",
        json.dumps({"schema_version": "wrong", "hard_cap_calls": 48, "historical_calls": 1, "attempts_recorded": 0, "total_attempts": 1}),
        json.dumps({"schema_version": "pilot-budget-ledger-v1", "hard_cap_calls": 48, "historical_calls": 1, "attempts_recorded": 5, "total_attempts": 2}),  # sum mismatch
        json.dumps({"schema_version": "pilot-budget-ledger-v1", "hard_cap_calls": 48, "historical_calls": 0, "attempts_recorded": 0, "total_attempts": 0}),  # erased Day 1 call
        json.dumps({"schema_version": "pilot-budget-ledger-v1", "hard_cap_calls": 99, "historical_calls": 1, "attempts_recorded": 0, "total_attempts": 1}),  # raised hard cap
        json.dumps({"schema_version": "pilot-budget-ledger-v1", "hard_cap_calls": 48, "historical_calls": True, "attempts_recorded": 0, "total_attempts": 1}),  # bool tamper
    ]
    for idx, payload in enumerate(corrupt_cases):
        bad_path = tmp_path / f"bad_ledger_{idx}.json"
        bad_path.write_text(payload, encoding="utf-8")
        bad_client = SarvamPrismClient(
            api_key="sk-corrupt",
            max_calls=1,
            budget_ledger=bad_path,
            http_client=make_offline_mock_client(should_not_fire),
        )
        with pytest.raises(BudgetLedgerError):
            bad_client.classify_choice("x", question_id=pilot.QUESTION_ID, criteria=MASSIVE_60_INTENT_CRITERIA)
    assert extra_sent is False


def test_allow_live_gate_trust_env_false_and_secret_scrubbing(monkeypatch):
    # 1. Mock client uses trust_env=False
    mock_http = make_offline_mock_client(lambda req: httpx.Response(200, json=_make_60_intent_response()))
    assert is_mock_http_client(mock_http) is True
    assert mock_http._trust_env is False

    # 2. Live gate blocks None, real httpx.Client, and mounted real transport when allow_live=False
    c_none = SarvamPrismClient(api_key="sk-blocked", allow_live=False)
    with pytest.raises(PrismLiveBlockedError):
        c_none.classify_choice("hi", question_id=pilot.QUESTION_ID, criteria=MASSIVE_60_INTENT_CRITERIA)
    assert c_none.calls_attempted == 0

    with httpx.Client(trust_env=False) as real_http:
        c_real = SarvamPrismClient(api_key="sk-blocked", allow_live=False, http_client=real_http)
        with pytest.raises(PrismLiveBlockedError):
            c_real.classify_choice("hi", question_id=pilot.QUESTION_ID, criteria=MASSIVE_60_INTENT_CRITERIA)
        assert c_real.calls_attempted == 0

    with httpx.Client(
        transport=httpx.MockTransport(lambda r: httpx.Response(200)),
        mounts={"https://api.sarvam.ai": httpx.HTTPTransport()},
        trust_env=False,
    ) as mounted_real:
        assert is_mock_http_client(mounted_real) is False
        c_mount = SarvamPrismClient(api_key="sk-blocked", allow_live=False, http_client=mounted_real)
        with pytest.raises(PrismLiveBlockedError):
            c_mount.classify_choice("hi", question_id=pilot.QUESTION_ID, criteria=MASSIVE_60_INTENT_CRITERIA)

    # 3. Internal httpx.Client constructed with trust_env=False (even if proxy env vars set)
    seen_trust_env: list[bool] = []
    seen_follow_redirects: list[bool] = []
    real_httpx_client = httpx.Client

    class FakeOwnedClient:
        def __init__(self, *, timeout: float, trust_env: bool = True, follow_redirects: bool = True):
            seen_trust_env.append(trust_env)
            seen_follow_redirects.append(follow_redirects)
            self._inner = real_httpx_client(
                transport=httpx.MockTransport(lambda req: httpx.Response(200, json=_make_60_intent_response())),
                trust_env=False,
                follow_redirects=False,
            )

        def __enter__(self):
            return self._inner.__enter__()

        def __exit__(self, *args):
            return self._inner.__exit__(*args)

    monkeypatch.setenv("HTTPS_PROXY", "http://127.0.0.1:9")
    monkeypatch.setattr(httpx, "Client", FakeOwnedClient)
    c_owned = SarvamPrismClient(api_key="sk-trust-env", allow_live=True, trust_env=False)
    c_owned.classify_choice("hi", question_id=pilot.QUESTION_ID, criteria=MASSIVE_60_INTENT_CRITERIA)
    assert seen_trust_env == [False]
    assert seen_follow_redirects == [False]
    monkeypatch.setattr(httpx, "Client", real_httpx_client)

    # 4. Raw and URL-encoded secret scrubbing across error messages AND structured attributes
    secret = "sk-p2+super/secret=value&99"
    encoded_secret = urllib.parse.quote(secret, safe="")

    def leak_500(req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            500,
            json={
                "error": {
                    "code": f"CODE_{secret}_{encoded_secret}",
                    "request_id": f"REQ_{secret}_{encoded_secret}",
                    "param": f"PARAM_{encoded_secret}_{secret}",
                    "message": f"failed with {secret} and {encoded_secret}",
                }
            },
            headers={"x-request-id": f"HDR_{secret}"},
        )

    c_leak = SarvamPrismClient(api_key=secret, http_client=make_offline_mock_client(leak_500))
    assert secret not in repr(c_leak)
    assert encoded_secret not in repr(c_leak)
    with pytest.raises(PrismAPIError) as exc_info:
        c_leak.classify_choice("hi", question_id=pilot.QUESTION_ID, criteria=MASSIVE_60_INTENT_CRITERIA)
    err = exc_info.value
    for text in (str(err), err.code or "", err.request_id or "", err.param or ""):
        assert secret not in text
        assert encoded_secret not in text
        assert "[REDACTED]" in text


def test_canonical_request_hashes_detect_prompt_criteria_model_and_option_order_changes():
    base = compute_request_hashes(
        model="sarvam-prism",
        question_id=pilot.QUESTION_ID,
        instructions=pilot.INSTRUCTIONS,
        criteria=MASSIVE_60_INTENT_CRITERIA,
    )
    diff_prompt = compute_request_hashes(
        model="sarvam-prism",
        question_id=pilot.QUESTION_ID,
        instructions="Different instructions.",
        criteria=MASSIVE_60_INTENT_CRITERIA,
    )
    assert diff_prompt.prompt_sha256 != base.prompt_sha256
    assert diff_prompt.taxonomy_criteria_sha256 == base.taxonomy_criteria_sha256
    assert diff_prompt.option_order_sha256 == base.option_order_sha256
    assert diff_prompt.request_contract_sha256 != base.request_contract_sha256

    mod_criteria = dict(MASSIVE_60_INTENT_CRITERIA)
    mod_criteria["alarm_query"] = "Modified criterion description"
    diff_criteria = compute_request_hashes(
        model="sarvam-prism",
        question_id=pilot.QUESTION_ID,
        instructions=pilot.INSTRUCTIONS,
        criteria=mod_criteria,
    )
    assert diff_criteria.taxonomy_criteria_sha256 != base.taxonomy_criteria_sha256
    assert diff_criteria.option_order_sha256 == base.option_order_sha256

    diff_model = compute_request_hashes(
        model="sarvam-prism-v2",
        question_id=pilot.QUESTION_ID,
        instructions=pilot.INSTRUCTIONS,
        criteria=MASSIVE_60_INTENT_CRITERIA,
    )
    assert diff_model.model_sha256 != base.model_sha256
    assert diff_model.request_contract_sha256 != base.request_contract_sha256

    # Reversed option order (identical criteria dict equality, different key order!)
    rev_criteria = {k: MASSIVE_60_INTENT_CRITERIA[k] for k in reversed(list(MASSIVE_60_INTENT_CRITERIA.keys()))}
    diff_order = compute_request_hashes(
        model="sarvam-prism",
        question_id=pilot.QUESTION_ID,
        instructions=pilot.INSTRUCTIONS,
        criteria=rev_criteria,
    )
    assert diff_order.taxonomy_criteria_sha256 == base.taxonomy_criteria_sha256
    assert diff_order.option_order_sha256 != base.option_order_sha256
    assert diff_order.request_contract_sha256 != base.request_contract_sha256


# ---------------------------------------------------------------------------
# Diff B: src/pilot.py hardening & clean MASSIVE train manifest tests
# ---------------------------------------------------------------------------


def test_pilot_build_payload_uses_canonical_60_intent_taxonomy_criteria():
    payload = pilot.build_payload("Set an alarm for 6am")
    q = payload["questions"][pilot.QUESTION_ID]
    assert q["criteria"] == MASSIVE_60_INTENT_CRITERIA
    assert list(q["criteria"].keys()) == list(MASSIVE_60_INTENTS)
    assert pilot.TOKEN_FACTORY_PHASE == "STRUCK"


def test_two_decimal_balance_validation_and_inr_credit_separation():
    assert str(pilot.validate_balance_2dp("500.00")) == "500.00"
    assert str(pilot.validate_balance_2dp("0.00")) == "0.00"
    for bad in ("500", "100", "100.5", "100.123", "-1.00", "nan", "", "1,500.00"):
        with pytest.raises(ValueError):
            pilot.validate_balance_2dp(bad)

    delta = pilot.compute_credit_delta("500.00", "498.50")
    assert delta["credits_consumed"] == "1.50"
    assert delta["unit"] == "hackathon_credits"
    assert delta["inr_credit_equivalence_verified"] is False

    # Reject negative delta (e.g. truncated before reading)
    with pytest.raises(ValueError, match="Indeterminate/invalid"):
        pilot.compute_credit_delta("499.00", "499.61")

    # Reject > 5.00 hackathon credits historical ceiling
    with pytest.raises(BudgetCapError, match="5.00"):
        pilot.compute_credit_delta("500.00", "494.99")


def test_pilot_run_rejects_bad_balance_and_missing_confirm_before_network(tmp_path: Path):
    manifest_path = _make_inline_train_manifest(tmp_path / "manifest.json")
    called = False

    def forbid(req: httpx.Request) -> httpx.Response:
        nonlocal called
        called = True
        return httpx.Response(200, json=_make_60_intent_response())

    # Integer balance rejected in non-dry-run
    with pytest.raises(ValueError, match="exact 2 decimal places"):
        pilot.run_pilot(
            balance_before="500",
            confirm_2dp_balance=True,
            items_manifest=manifest_path,
            log_path=tmp_path / "log.jsonl",
            report_path=tmp_path / "report.json",
            budget_ledger_path=tmp_path / "ledger.json",
            api_key="sk-test",
            http_client=make_offline_mock_client(forbid),
        )

    # Missing confirm_2dp_balance rejected
    with pytest.raises(ValueError, match="--confirm-2dp-balance"):
        pilot.run_pilot(
            balance_before="500.00",
            confirm_2dp_balance=False,
            items_manifest=manifest_path,
            log_path=tmp_path / "log.jsonl",
            report_path=tmp_path / "report.json",
            budget_ledger_path=tmp_path / "ledger.json",
            api_key="sk-test",
            http_client=make_offline_mock_client(forbid),
        )
    assert called is False


def test_pilot_jsonl_fsync_full_60_vectors_crash_and_resume_deduplication(tmp_path: Path, monkeypatch):
    manifest_path = _make_inline_train_manifest(tmp_path / "manifest.json")
    log_path = tmp_path / "pilot_attempts.jsonl"
    report_path = tmp_path / "pilot_report.json"
    ledger_path = tmp_path / "pilot_ledger.json"
    PersistentBudgetLedger(ledger_path, jsonl_log_path=log_path).initialize_ledger()
    secret = "sk-pilot+secret/key=77"

    fsync_count = 0
    real_fsync = os.fsync

    def spy_fsync(fd: int) -> None:
        nonlocal fsync_count
        fsync_count += 1
        real_fsync(fd)

    monkeypatch.setattr(os, "fsync", spy_fsync)

    # Run 1: First 5 calls succeed, 6th call crashes with HTTP 500 echoing secret!
    run1_calls = 0

    def handler_partial_crash(req: httpx.Request) -> httpx.Response:
        nonlocal run1_calls
        run1_calls += 1
        if run1_calls == 6:
            return httpx.Response(
                500,
                json={"error": {"code": f"ERR_{secret}", "message": f"crash {secret}", "request_id": f"req-{secret}"}},
            )
        return httpx.Response(
            200,
            json=_make_60_intent_response("alarm_query", 0.88, request_id=f"req-run1-{run1_calls}"),
            headers={"x-request-id": f"hdr-run1-{run1_calls}"},
        )

    with pytest.raises(PrismAPIError) as exc_info:
        pilot.run_pilot(
            balance_before="500.00",
            confirm_2dp_balance=True,
            items_manifest=manifest_path,
            log_path=log_path,
            report_path=report_path,
            budget_ledger_path=ledger_path,
            account_lock_path=tmp_path / ".sarvam_account_live.lock",
            api_key=secret,
            http_client=make_offline_mock_client(handler_partial_crash),
        )
    assert secret not in str(exc_info.value)
    assert run1_calls == 6
    assert fsync_count >= 6  # Every attempt (and ledger write) flushed + fsynced

    # Verify JSONL persisted all 5 completed items + 1 scrubbed failure record
    lines_after_crash = [json.loads(ln) for ln in log_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines_after_crash) == 6
    assert sum(1 for r in lines_after_crash if r["status"] == "ok") == 5
    assert lines_after_crash[-1]["status"] == "error"
    assert secret not in log_path.read_text(encoding="utf-8")

    # Verify full 60-option probability vector and canonical hashes on saved ok records
    rec0 = lines_after_crash[0]
    assert set(rec0["probabilities"].keys()) == set(MASSIVE_60_INTENTS)
    assert len(rec0["probabilities"]) == 60
    for hash_key in (
        "request_key",
        "prompt_sha256",
        "taxonomy_criteria_sha256",
        "taxonomy_sha256",
        "model_sha256",
        "option_order_sha256",
        "request_contract_sha256",
        "dataset_manifest_sha256",
        "raw_response_sha256",
    ):
        assert isinstance(rec0[hash_key], str) and len(rec0[hash_key]) == 64
    assert rec0["provenance"]["request_id"] == "hdr-run1-1"
    assert rec0["provenance"]["input_tokens"] == 412
    assert rec0["provenance"]["output_tokens"] == 0

    # Verify persistent ledger recorded 1 historical + 6 attempts = 7 total
    ledger_mid = PersistentBudgetLedger(ledger_path).read_state()
    assert ledger_mid["total_attempts"] == 7

    # Run 2 (Resume): must SKIP the 5 completed request_keys and run only the remaining 27!
    run2_calls = 0

    def handler_resume_ok(req: httpx.Request) -> httpx.Response:
        nonlocal run2_calls
        run2_calls += 1
        return httpx.Response(
            200,
            json=_make_60_intent_response("calendar_set", 0.87, request_id=f"req-run2-{run2_calls}"),
            headers={"x-request-id": f"hdr-run2-{run2_calls}"},
        )

    summary = pilot.run_pilot(
        balance_before="500.00",
        balance_after="499.50",
        confirm_2dp_balance=True,
        items_manifest=manifest_path,
        log_path=log_path,
        report_path=report_path,
        budget_ledger_path=ledger_path,
        account_lock_path=tmp_path / ".sarvam_account_live.lock",
        api_key=secret,
        http_client=make_offline_mock_client(handler_resume_ok),
    )
    assert run2_calls == 27
    assert summary["calls_skipped_resume"] == 5
    assert summary["calls_executed_session"] == 27
    assert summary["attempts_made_session"] == 27
    assert summary["cumulative_attempts_total"] == 1 + 6 + 27  # 1 Day 1 + 6 run1 + 27 run2 = 34 <= 48
    assert summary["remaining_calls_after_run"] == 48 - 34
    assert summary["token_factory_phase"] == "STRUCK"
    assert summary["balance_accounting"]["credits_consumed"] == "0.50"
    assert summary["balance_accounting"]["inr_credit_equivalence_verified"] is False
    assert report_path.is_file()

    # Re-running a 3rd time must skip ALL 32 items with ZERO HTTP calls!
    run3_calls = 0

    def forbid_run3(req: httpx.Request) -> httpx.Response:
        nonlocal run3_calls
        run3_calls += 1
        return httpx.Response(200, json=_make_60_intent_response())

    summary3 = pilot.run_pilot(
        balance_before="499.50",
        confirm_2dp_balance=True,
        items_manifest=manifest_path,
        log_path=log_path,
        report_path=report_path,
        budget_ledger_path=ledger_path,
        account_lock_path=tmp_path / ".sarvam_account_live.lock",
        api_key=secret,
        http_client=make_offline_mock_client(forbid_run3),
    )
    assert run3_calls == 0
    assert summary3["calls_skipped_resume"] == 32
    assert summary3["calls_executed_session"] == 0


def test_request_key_determinism_and_corrupted_jsonl_fail_closed(tmp_path: Path):
    k1 = pilot.compute_request_key(
        item_id="11977",
        language="kn-IN",
        repeat_index=0,
        model="sarvam-prism",
        prompt_hash="a" * 64,
        option_order_hash="b" * 64,
    )
    k2 = pilot.compute_request_key(
        item_id="11977",
        language="kn-IN",
        repeat_index=0,
        model="sarvam-prism",
        prompt_hash="a" * 64,
        option_order_hash="b" * 64,
    )
    assert k1 == k2 and len(k1) == 64
    assert k1 != pilot.compute_request_key(
        item_id="11977", language="kn-IN", repeat_index=1, model="sarvam-prism", prompt_hash="a" * 64, option_order_hash="b" * 64
    )
    assert k1 != pilot.compute_request_key(
        item_id="11977", language="ta-IN", repeat_index=0, model="sarvam-prism", prompt_hash="a" * 64, option_order_hash="b" * 64
    )
    assert k1 != pilot.compute_request_key(
        item_id="11977", language="kn-IN", repeat_index=0, model="sarvam-prism", prompt_hash="a" * 64, option_order_hash="c" * 64
    )

    bad_jsonl = tmp_path / "corrupt.jsonl"
    bad_jsonl.write_text('{"status":"ok","request_key":"abc"}\n{broken json\n', encoding="utf-8")
    with pytest.raises(ValueError, match="Corrupted JSONL"):
        pilot.load_completed_request_keys(bad_jsonl)


def test_pilot_train_manifest_artifact_and_dry_run_cli(tmp_path: Path):
    assert PILOT_MANIFEST_PATH.is_file()
    plan, manifest_sha, manifest = pilot.load_pilot_manifest(PILOT_MANIFEST_PATH, require_utterances=False)
    assert len(plan) == 32
    assert len(manifest_sha) == 64
    assert manifest["source_partition"] == "train"
    assert manifest["include_utterances"] is False
    assert manifest["clean_train_pool"]["disjoint_from_raw_dev_test_verified"] is True
    assert manifest["clean_train_pool"]["clean_train_count"] == 10841
    assert manifest["call_budget"]["primary_calls"] == 24
    assert manifest["call_budget"]["repeatability_calls"] == 8
    assert manifest["call_budget"]["planned_total_calls"] == 32
    assert manifest["call_budget"]["historical_day1_calls"] == 1
    assert manifest["call_budget"]["reserve_calls"] == 15
    assert manifest["call_budget"]["max_cumulative_calls"] == 48

    # Reject non-train manifest item fail-closed
    bad_manifest = json.loads(PILOT_MANIFEST_PATH.read_text(encoding="utf-8"))
    bad_manifest["items_by_language"]["kn-IN"][0]["partition"] = "dev"
    bad_path = tmp_path / "bad_manifest.json"
    bad_path.write_text(json.dumps(bad_manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="Non-train item rejected"):
        pilot.load_pilot_manifest(bad_path, require_utterances=False)

    # CLI --dry-run with exact 2dp exits 0 with zero network calls
    proc = subprocess.run(
        [sys.executable, "src/pilot.py", "--balance-before", "100.00", "--dry-run"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert "32 calls" in proc.stdout
    assert "prior=1, reserve=15, cap 48" in proc.stdout
    assert "token_factory=STRUCK" in proc.stdout
    assert "ceiling (48 cumulative calls / 5 hackathon credits) != live execution permission" in proc.stdout.lower()
    assert "Dry run: no calls made." in proc.stdout


@pytest.mark.skipif(not LOCAL_MASSIVE_DIR.is_dir(), reason="Local raw MASSIVE 1.1 directory not present")
def test_real_utterance_free_pilot_train_manifest_hydrates_and_executes_offline_mock(tmp_path: Path):
    calls = 0

    def handler(req: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(
            200,
            json=_make_60_intent_response("recommendation_events", 0.90, request_id=f"mock-real-{calls}"),
            headers={"x-request-id": f"hdr-real-{calls}"},
        )

    ledger_path = tmp_path / "real_manifest_ledger.json"
    log_path = tmp_path / "real_manifest_attempts.jsonl"
    PersistentBudgetLedger(ledger_path, jsonl_log_path=log_path).initialize_ledger()
    summary = pilot.run_pilot(
        balance_before="500.00",
        confirm_2dp_balance=True,
        items_manifest=PILOT_MANIFEST_PATH,
        massive_data_dir=LOCAL_MASSIVE_DIR,
        log_path=log_path,
        report_path=tmp_path / "real_manifest_report.json",
        budget_ledger_path=ledger_path,
        account_lock_path=tmp_path / ".sarvam_account_live.lock",
        api_key="sk-offline-mock",
        http_client=make_offline_mock_client(handler),
    )
    assert calls == 32
    assert summary["calls_executed_session"] == 32
    assert summary["cumulative_attempts_total"] == 33  # 1 Day 1 + 32 pilot
    assert summary["remaining_calls_after_run"] == 15
    assert summary["dataset_manifest_sha256"] == json.loads(PILOT_MANIFEST_PATH.read_text(encoding="utf-8"))["manifest_sha256"]
