"""Comprehensive offline tests for CP17-R1 (--probe), CP17-R2 (ledger lock/anchor/URL/redirects),
and CP17-R3 (incremental 8-attempt billing checkpoints + crash safety + shared AccountExecutionLock).

All tests run with outbound network sockets explicitly forbidden and `MockTransport` + `trust_env=False`.
Zero live API calls, zero credits, zero network egress.
"""

from __future__ import annotations

import fcntl
import json
import os
import re
import socket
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
from conformaindic.execution_lock import (
    ACCOUNT_LOCK_TRUST_BOUNDARY_NOTE,
    AccountExecutionLock,
    AccountExecutionLockError,
)
from conformaindic.prism_client import (
    HARD_MAX_CALLS,
    LOCAL_LEDGER_TRUST_BOUNDARY_NOTE,
    BudgetCapError,
    BudgetLedgerError,
    BudgetLedgerLockError,
    PersistentBudgetLedger,
    PrismAPIError,
    PrismAuthError,
    PrismClientError,
    PrismQuotaError,
    PrismSecurityError,
    SarvamPrismClient,
    make_offline_mock_client,
    validate_sarvam_live_url,
)
from conformaindic.validation import PrismValidationError


@pytest.fixture(autouse=True)
def _block_outbound_sockets(monkeypatch):
    """Guarantee zero outbound network sockets can open during any test in this module."""

    def _forbidden_socket(*args, **kwargs):
        raise AssertionError(f"Outbound socket creation forbidden during offline CP17-R tests: {args!r}")

    monkeypatch.setattr(socket, "create_connection", _forbidden_socket)
    monkeypatch.setattr(socket.socket, "connect", _forbidden_socket)


def _make_60_intent_response(
    winner: str = "recommendation_events",
    p_top: float = 0.85,
    *,
    input_tokens: int = 400,
    request_id: str = "req-cp17r-ok",
) -> dict[str, Any]:
    k = len(MASSIVE_60_INTENTS)
    rem = (1.0 - p_top) / (k - 1)
    probs = {opt: (p_top if opt == winner else rem) for opt in MASSIVE_60_INTENTS}
    conf = (p_top - (1.0 / k)) / (1.0 - (1.0 / k))
    return {
        "model": "sarvam-prism",
        "request_id": request_id,
        "answers": {
            pilot.QUESTION_ID: {
                "type": "choice",
                "choice": winner,
                "confidence": round(conf, 6),
                "probabilities": probs,
            }
        },
        "usage": {"input_tokens": input_tokens, "output_tokens": 0},
    }


def _make_inline_manifest(path: Path) -> Path:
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
        items_by_lang[lang] = [
            {
                "id": f"train-{idx:02d}",
                "locale": lang,
                "partition": "train",
                "scenario": sc,
                "intent": intent,
                "repeat_count": 3 if idx == 0 else 1,
                "extra_repeats": 2 if idx == 0 else 0,
                "utt": f"synthetic clean train utterance {lang} #{idx} ({intent})",
            }
            for idx, (sc, intent) in enumerate(sample_intents)
        ]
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


def _hold_flock_in_subprocess(lock_path: Path) -> subprocess.Popen[str]:
    """Spawn a helper subprocess holding an exclusive `fcntl.flock` until stdin closes."""
    code = (
        "import fcntl, os, sys\n"
        f"fd = os.open({str(lock_path)!r}, os.O_CREAT | os.O_RDWR, 0o600)\n"
        "fcntl.flock(fd, fcntl.LOCK_EX)\n"
        "os.write(fd, b'{\"runner\":\"other_proc\"}\\n')\n"
        "sys.stdout.write('LOCKED\\n'); sys.stdout.flush()\n"
        "sys.stdin.read()\n"
    )
    proc = subprocess.Popen(
        [sys.executable, "-c", code],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    assert proc.stdout is not None
    ready = proc.stdout.readline().strip()
    assert ready == "LOCKED", f"Subprocess failed to lock: {proc.stderr.read() if proc.stderr else ''}"
    return proc


def _release_flock_subprocess(proc: subprocess.Popen[str]) -> None:
    if proc.stdin is not None and not proc.stdin.closed:
        proc.stdin.close()
    proc.wait(timeout=5)


# ---------------------------------------------------------------------------
# CP17-R1: Single-call --probe tests
# ---------------------------------------------------------------------------


def test_probe_happy_path_single_call_full_60_vector_and_resume_dedup(tmp_path: Path):
    manifest_path = _make_inline_manifest(tmp_path / "manifest.json")
    ledger_path = tmp_path / "ledger.json"
    log_path = tmp_path / "attempts.jsonl"
    receipt_path = tmp_path / "probe_receipt.json"
    lock_path = tmp_path / "account.lock"

    PersistentBudgetLedger(ledger_path, jsonl_log_path=log_path).initialize_ledger()

    sent = 0

    def handler(req: httpx.Request) -> httpx.Response:
        nonlocal sent
        sent += 1
        assert str(req.url) == "https://api.sarvam.ai/v2/systemone"
        return httpx.Response(200, json=_make_60_intent_response(request_id="req-probe-1"))

    receipt = pilot.run_prism_probe(
        balance_before="500.00",
        balance_after="499.99",
        confirm_2dp_balance=True,
        ack_detection_only_budget=True,
        items_manifest=manifest_path,
        log_path=log_path,
        receipt_path=receipt_path,
        budget_ledger_path=ledger_path,
        account_lock_path=lock_path,
        api_key="sk-probe-offline",
        http_client=make_offline_mock_client(handler),
    )

    assert sent == 1
    assert receipt["mode"] == "prism_probe"
    assert receipt["status"] == "ok"
    assert receipt["max_new_attempts"] == 1
    assert receipt["max_retries"] == 0
    assert receipt["calls_executed_session"] == 1
    assert receipt["attempts_made_session"] == 1
    assert receipt["cumulative_attempts_total"] == 2  # 1 Day 1 + 1 probe
    assert receipt["full_probabilities_count"] == 60
    assert receipt["probe_item"]["language"] == pilot.PRIMARY_LANGUAGES[0]
    assert receipt["probe_item"]["item_id"] == "train-00"
    assert receipt["probe_item"]["partition"] == "train"
    assert receipt["request_cap_enforcement"] == "hard_enforced_pre_send"
    assert "detection_only" in receipt["credit_check_enforcement"]
    assert "NEVER establishes an INR-to-credit conversion rate" in receipt["sub_resolution_note"]
    assert "connectivity, response-schema, and billing-observation smoke probe" in receipt["purpose_note"]
    assert receipt["balance_accounting"]["credits_consumed"] == "0.01"
    assert receipt["balance_accounting"]["inr_credit_equivalence_verified"] is False
    assert _strip_iso_timestamps(json.dumps(receipt)).find("1.5") == -1
    assert receipt_path.is_file()

    # Second run of --probe MUST dedup cleanly via request_key with 0 HTTP calls!
    receipt2 = pilot.run_prism_probe(
        balance_before="499.99",
        confirm_2dp_balance=True,
        ack_detection_only_budget=True,
        items_manifest=manifest_path,
        log_path=log_path,
        receipt_path=receipt_path,
        budget_ledger_path=ledger_path,
        account_lock_path=lock_path,
        api_key="sk-probe-offline",
        http_client=make_offline_mock_client(handler),
    )
    assert sent == 1
    assert receipt2["status"] == "skipped_already_completed"
    assert receipt2["calls_executed_session"] == 0
    assert receipt2["calls_skipped_resume"] == 1


_ISO_TS_RE = re.compile(
    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})"
)


def _strip_iso_timestamps(serialized: str) -> str:
    """Scrub ISO-8601 UTC timestamps only so fractional seconds cannot false-match '1.5'."""
    return _ISO_TS_RE.sub("<TS>", serialized)


def test_probe_receipt_inr_equivalence_check_ignores_timestamps_but_catches_payload_values() -> None:
    """Verify the anti-fabrication '1.5' check still fails on non-timestamp fields."""
    clean = {
        "created_at": "2026-12-28T07:34:51.546951+00:00",
        "balance_accounting": {"credits_consumed": "0.01", "inr_credit_equivalence_verified": False},
    }
    assert "1.5" not in _strip_iso_timestamps(json.dumps(clean))

    tainted = {
        "created_at": "2026-12-28T07:34:51.546951+00:00",
        "balance_accounting": {"credits_consumed": "0.01", "implied_inr": "1.5"},
    }
    assert "1.5" in _strip_iso_timestamps(json.dumps(tainted))


def test_probe_schema_failure_stops_immediately_and_sub_resolution_gate(tmp_path: Path):
    manifest_path = _make_inline_manifest(tmp_path / "manifest.json")
    ledger_path = tmp_path / "ledger.json"
    log_path = tmp_path / "attempts.jsonl"
    receipt_path = tmp_path / "probe_receipt.json"
    lock_path = tmp_path / "account.lock"
    PersistentBudgetLedger(ledger_path, jsonl_log_path=log_path).initialize_ledger()

    # 0.00 debit without ack_sub_resolution_debit MUST fail before any HTTP send
    sent = 0

    def bad_schema(req: httpx.Request) -> httpx.Response:
        nonlocal sent
        sent += 1
        return httpx.Response(200, json={"model": "wrong-model", "answers": {}, "usage": {"input_tokens": 5, "output_tokens": 0}})

    with pytest.raises(ValueError, match="--ack-sub-resolution-debit"):
        pilot.run_prism_probe(
            balance_before="500.00",
            balance_after="500.00",
            confirm_2dp_balance=True,
            ack_detection_only_budget=True,
            ack_sub_resolution_debit=False,
            items_manifest=manifest_path,
            log_path=log_path,
            receipt_path=receipt_path,
            budget_ledger_path=ledger_path,
            account_lock_path=lock_path,
            api_key="sk-probe-bad",
            http_client=make_offline_mock_client(bad_schema),
        )
    assert sent == 0

    # Schema failure stops after 1 pre-send attempt, 0 retries, sanitized receipt
    with pytest.raises(PrismValidationError):
        pilot.run_prism_probe(
            balance_before="500.00",
            confirm_2dp_balance=True,
            ack_detection_only_budget=True,
            items_manifest=manifest_path,
            log_path=log_path,
            receipt_path=receipt_path,
            budget_ledger_path=ledger_path,
            account_lock_path=lock_path,
            api_key="sk-probe-bad",
            http_client=make_offline_mock_client(bad_schema),
        )
    assert sent == 1
    assert PersistentBudgetLedger(ledger_path, jsonl_log_path=log_path).read_state()["total_attempts"] == 2
    saved_receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    assert saved_receipt["status"] == "failed"
    assert saved_receipt["ambiguous_in_flight"] is False


def test_probe_cli_dry_run_and_cannot_launch_32_call_pilot():
    proc = subprocess.run(
        [sys.executable, "src/pilot.py", "--probe", "--balance-before", "100.00", "--dry-run"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert "max_new_attempts=1" in proc.stdout
    assert "max_retries=0" in proc.stdout
    assert "NEVER establishes an INR-to-credit conversion rate" in proc.stdout
    assert "Dry run: no calls made." in proc.stdout

    # Reject combining --probe with --batch-max-new-attempts or --max-retries 1
    bad_batch = subprocess.run(
        [
            sys.executable, "src/pilot.py", "--probe",
            "--balance-before", "100.00", "--batch-max-new-attempts", "8", "--dry-run",
        ],
        cwd=REPO_ROOT, capture_output=True, text=True, check=False,
    )
    assert bad_batch.returncode != 0

    bad_retry = subprocess.run(
        [
            sys.executable, "src/pilot.py", "--probe",
            "--balance-before", "100.00", "--max-retries", "1", "--dry-run",
        ],
        cwd=REPO_ROOT, capture_output=True, text=True, check=False,
    )
    assert bad_retry.returncode != 0


# ---------------------------------------------------------------------------
# CP17-R2: Ledger lock, shared AccountExecutionLock, explicit init & anchor
# ---------------------------------------------------------------------------


def test_shared_account_execution_lock_contention_and_exception_release(tmp_path: Path):
    lock_path = tmp_path / ".sarvam_account_live.lock"
    manifest_path = _make_inline_manifest(tmp_path / "manifest.json")
    ledger_path = tmp_path / "ledger.json"
    log_path = tmp_path / "attempts.jsonl"
    PersistentBudgetLedger(ledger_path, jsonl_log_path=log_path).initialize_ledger()

    # Subprocess holds shared lock -> both run_prism_probe and run_pilot MUST fail closed before HTTP!
    holder = _hold_flock_in_subprocess(lock_path)
    try:
        def forbid_http(req: httpx.Request) -> httpx.Response:
            raise AssertionError("HTTP must not be called while account lock is held!")

        with pytest.raises(AccountExecutionLockError) as exc_info:
            pilot.run_prism_probe(
                balance_before="500.00",
                confirm_2dp_balance=True,
                ack_detection_only_budget=True,
                items_manifest=manifest_path,
                log_path=log_path,
                receipt_path=tmp_path / "probe.json",
                budget_ledger_path=ledger_path,
                account_lock_path=lock_path,
                api_key="sk-lock-test",
                http_client=make_offline_mock_client(forbid_http),
            )
        assert "external account activity" in str(exc_info.value).lower()
        assert "local filesystem" in ACCOUNT_LOCK_TRUST_BOUNDARY_NOTE.lower()

        with pytest.raises(AccountExecutionLockError):
            pilot.run_pilot(
                balance_before="500.00",
                confirm_2dp_balance=True,
                ack_detection_only_budget=True,
                batch_max_new_attempts=8,
                items_manifest=manifest_path,
                log_path=log_path,
                report_path=tmp_path / "report.json",
                budget_ledger_path=ledger_path,
                account_lock_path=lock_path,
                api_key="sk-lock-test",
                http_client=make_offline_mock_client(forbid_http),
            )
    finally:
        _release_flock_subprocess(holder)

    # Safe release on exception: lock MUST be released after raising inside `with` block
    with pytest.raises(RuntimeError, match="boom"):
        with AccountExecutionLock(path=lock_path, runner="test-crash") as lk:
            assert lk.is_locked is True
            assert lk.holder_info is not None
            assert lk.holder_info["pid"] == os.getpid()
            raise RuntimeError("boom")

    with AccountExecutionLock(path=lock_path, runner="test-reacquire") as lk2:
        assert lk2.is_locked is True


def test_ledger_flock_interprocess_contention(tmp_path: Path):
    ledger_path = tmp_path / "ledger.json"
    ledger = PersistentBudgetLedger(ledger_path)
    ledger.initialize_ledger()

    holder = _hold_flock_in_subprocess(ledger.lock_path)
    try:
        with pytest.raises(BudgetLedgerLockError):
            ledger.reserve_attempt(request_key="rk-contended")
        with pytest.raises(BudgetLedgerLockError):
            ledger.read_state()
    finally:
        _release_flock_subprocess(holder)

    # After release, ledger works cleanly again
    st = ledger.reserve_attempt(request_key="rk-after-release")
    assert st["total_attempts"] == 2


def test_explicit_init_ledger_anchor_and_deletion_rollback_detection(tmp_path: Path):
    ledger_path = tmp_path / "ledger.json"
    log_path = tmp_path / "attempts.jsonl"
    ledger = PersistentBudgetLedger(ledger_path, jsonl_log_path=log_path)

    # 1. Uninitialized ledger MUST fail closed (no silent auto-creation!)
    with pytest.raises(BudgetLedgerError, match="uninitialized"):
        ledger.ensure_initialized()
    with pytest.raises(BudgetLedgerError, match="uninitialized"):
        ledger.reserve_attempt(request_key="rk-uninit")
    assert not ledger_path.exists()
    assert not ledger.anchor_path.exists()

    # 2. Explicit CLI --init-ledger creates both ledger AND anchor
    proc_init = subprocess.run(
        [
            sys.executable, "src/pilot.py", "--init-ledger",
            "--budget-ledger", str(ledger_path),
            "--log-path", str(log_path),
        ],
        cwd=REPO_ROOT, capture_output=True, text=True, check=False,
    )
    assert proc_init.returncode == 0
    assert ledger_path.is_file()
    assert ledger.anchor_path.is_file()
    assert "filesystem" in LOCAL_LEDGER_TRUST_BOUNDARY_NOTE.lower()

    # 3. Refuses overwrite on second --init-ledger
    proc_init2 = subprocess.run(
        [
            sys.executable, "src/pilot.py", "--init-ledger",
            "--budget-ledger", str(ledger_path),
            "--log-path", str(log_path),
        ],
        cwd=REPO_ROOT, capture_output=True, text=True, check=False,
    )
    assert proc_init2.returncode != 0

    # Reserve 3 attempts -> total_attempts = 4, anchor.max_attempts_seen = 4
    for i in range(3):
        st = ledger.reserve_attempt(request_key=f"rk-{i}")
        ledger.mark_attempt_finished(st["last_attempt_id"], status="completed")
        pilot.append_jsonl_record(log_path, {"request_key": f"rk-{i}", "status": "ok"})

    # 4. Restart persistence across fresh instance
    restarted = PersistentBudgetLedger(ledger_path, jsonl_log_path=log_path)
    assert restarted.read_state()["total_attempts"] == 4
    assert restarted.read_anchor()["max_attempts_seen"] == 4

    # 5. Rollback total_attempts below anchor.max_attempts_seen -> fail closed!
    saved_ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    rolled = dict(saved_ledger)
    rolled["attempts_recorded"] = 0
    rolled["total_attempts"] = 1
    ledger_path.write_text(json.dumps(rolled), encoding="utf-8")
    with pytest.raises(BudgetLedgerError, match="max_attempts_seen"):
        restarted.read_state()

    # 6. Deleting ledger while anchor sidecar exists -> fail closed AND refuse re-init!
    ledger_path.unlink()
    with pytest.raises(BudgetLedgerError, match="anchor sidecar"):
        restarted.read_state()
    with pytest.raises(BudgetLedgerError, match="anchor sidecar"):
        restarted.initialize_ledger()

    # 7. Deleting both ledger AND anchor while JSONL exists -> fail closed AND refuse re-init!
    ledger.anchor_path.unlink()
    with pytest.raises(BudgetLedgerError, match="attempt log"):
        restarted.read_state()
    with pytest.raises(BudgetLedgerError, match="attempt log"):
        restarted.initialize_ledger()

    # 8. Restore ledger + anchor with mismatched ledger_id -> fail closed!
    ledger_path.write_text(json.dumps(saved_ledger), encoding="utf-8")
    bad_anchor = {
        "schema_version": "pilot-budget-anchor-v1",
        "ledger_id": "different-id-tampered",
        "historical_calls": 1,
        "max_attempts_seen": 4,
    }
    ledger.anchor_path.write_text(json.dumps(bad_anchor), encoding="utf-8")
    with pytest.raises(BudgetLedgerError, match="ledger_id mismatch"):
        restarted.read_state()

    # 9. Missing anchor sidecar while ledger exists -> fail closed!
    ledger.anchor_path.unlink()
    with pytest.raises(BudgetLedgerError, match="anchor sidecar"):
        restarted.read_state()

    # 10. Anchor raised lower than JSONL count -> caught by JSONL cross-check!
    matching_anchor = {
        "schema_version": "pilot-budget-anchor-v1",
        "ledger_id": saved_ledger["ledger_id"],
        "historical_calls": 1,
        "max_attempts_seen": 1,
    }
    ledger.anchor_path.write_text(json.dumps(matching_anchor), encoding="utf-8")
    low_ledger = dict(saved_ledger)
    low_ledger["attempts_recorded"] = 1
    low_ledger["total_attempts"] = 2  # JSONL has 3 distinct keys -> min_expected = 4!
    ledger_path.write_text(json.dumps(low_ledger), encoding="utf-8")
    with pytest.raises(BudgetLedgerError, match="JSONL"):
        restarted.read_state()


# ---------------------------------------------------------------------------
# Crash safety windows: ambiguous in_flight treated as CONSUMED, NEVER replayed
# ---------------------------------------------------------------------------


def test_crash_window_1_reservation_before_send_never_auto_replayed(tmp_path: Path):
    manifest_path = _make_inline_manifest(tmp_path / "manifest.json")
    ledger_path = tmp_path / "ledger.json"
    log_path = tmp_path / "attempts.jsonl"
    lock_path = tmp_path / "account.lock"
    ledger = PersistentBudgetLedger(ledger_path, jsonl_log_path=log_path)
    ledger.initialize_ledger()

    # Simulate crash immediately AFTER pre-send ledger reservation & JSONL in_flight (before HTTP send)
    st = ledger.reserve_attempt(request_key="rk-crashed-w1")
    pilot.append_jsonl_record(
        log_path,
        {"request_key": "rk-crashed-w1", "status": "in_flight", "attempt_id": st["last_attempt_id"]},
    )

    sent = 0

    def forbid(req: httpx.Request) -> httpx.Response:
        nonlocal sent
        sent += 1
        return httpx.Response(200, json=_make_60_intent_response())

    with pytest.raises(BudgetLedgerError, match="CONSUMED"):
        pilot.run_prism_probe(
            balance_before="500.00",
            confirm_2dp_balance=True,
            ack_detection_only_budget=True,
            items_manifest=manifest_path,
            log_path=log_path,
            receipt_path=tmp_path / "probe.json",
            budget_ledger_path=ledger_path,
            account_lock_path=lock_path,
            api_key="sk-w1",
            http_client=make_offline_mock_client(forbid),
        )
    assert sent == 0
    assert ledger.read_state()["total_attempts"] == 2  # Ambiguous attempt stays counted!


def test_crash_window_2_send_to_response_timeout_never_auto_replayed(tmp_path: Path):
    manifest_path = _make_inline_manifest(tmp_path / "manifest.json")
    ledger_path = tmp_path / "ledger.json"
    log_path = tmp_path / "attempts.jsonl"
    lock_path = tmp_path / "account.lock"
    ledger = PersistentBudgetLedger(ledger_path, jsonl_log_path=log_path)
    ledger.initialize_ledger()

    sent = 0

    def timeout_handler(req: httpx.Request) -> httpx.Response:
        nonlocal sent
        sent += 1
        raise httpx.ReadTimeout("network dropped mid-flight", request=req)

    with pytest.raises(PrismClientError):
        pilot.run_prism_probe(
            balance_before="500.00",
            confirm_2dp_balance=True,
            ack_detection_only_budget=True,
            items_manifest=manifest_path,
            log_path=log_path,
            receipt_path=tmp_path / "probe.json",
            budget_ledger_path=ledger_path,
            account_lock_path=lock_path,
            api_key="sk-w2",
            http_client=make_offline_mock_client(timeout_handler),
        )
    assert sent == 1
    assert len(ledger.get_in_flight_requests()) == 1
    assert ledger.read_state()["total_attempts"] == 2

    # Resume attempt MUST fail closed and NEVER replay the request!
    with pytest.raises(BudgetLedgerError, match="CONSUMED"):
        pilot.run_prism_probe(
            balance_before="500.00",
            confirm_2dp_balance=True,
            ack_detection_only_budget=True,
            items_manifest=manifest_path,
            log_path=log_path,
            receipt_path=tmp_path / "probe.json",
            budget_ledger_path=ledger_path,
            account_lock_path=lock_path,
            api_key="sk-w2",
            http_client=make_offline_mock_client(timeout_handler),
        )
    assert sent == 1


def test_crash_window_3_response_received_before_receipt_persisted_never_auto_replayed(tmp_path: Path, monkeypatch):
    manifest_path = _make_inline_manifest(tmp_path / "manifest.json")
    ledger_path = tmp_path / "ledger.json"
    log_path = tmp_path / "attempts.jsonl"
    lock_path = tmp_path / "account.lock"
    ledger = PersistentBudgetLedger(ledger_path, jsonl_log_path=log_path)
    ledger.initialize_ledger()

    real_append = pilot.append_jsonl_record

    def crash_on_ok_write(path: Path, record: Any) -> None:
        if record.get("status") == "ok":
            raise OSError("Simulated disk/power loss before persisting ok receipt")
        real_append(path, record)

    monkeypatch.setattr(pilot, "append_jsonl_record", crash_on_ok_write)
    sent = 0

    def ok_handler(req: httpx.Request) -> httpx.Response:
        nonlocal sent
        sent += 1
        return httpx.Response(200, json=_make_60_intent_response())

    with pytest.raises(OSError, match="Simulated disk/power loss"):
        pilot.run_prism_probe(
            balance_before="500.00",
            confirm_2dp_balance=True,
            ack_detection_only_budget=True,
            items_manifest=manifest_path,
            log_path=log_path,
            receipt_path=tmp_path / "probe.json",
            budget_ledger_path=ledger_path,
            account_lock_path=lock_path,
            api_key="sk-w3",
            http_client=make_offline_mock_client(ok_handler),
        )
    assert sent == 1
    assert len(ledger.get_in_flight_requests()) == 1
    assert ledger.read_state()["total_attempts"] == 2

    # Restore append_jsonl_record and attempt resume -> MUST STILL fail closed (no auto-replay)!
    monkeypatch.setattr(pilot, "append_jsonl_record", real_append)
    with pytest.raises(BudgetLedgerError, match="CONSUMED"):
        pilot.run_prism_probe(
            balance_before="500.00",
            confirm_2dp_balance=True,
            ack_detection_only_budget=True,
            items_manifest=manifest_path,
            log_path=log_path,
            receipt_path=tmp_path / "probe.json",
            budget_ledger_path=ledger_path,
            account_lock_path=lock_path,
            api_key="sk-w3",
            http_client=make_offline_mock_client(ok_handler),
        )
    assert sent == 1


# ---------------------------------------------------------------------------
# CP17-R3: Incremental 8-attempt billing checkpoints & NO INR-vs-credit comparison
# ---------------------------------------------------------------------------


def test_cp17r3_8_attempt_batch_pause_unresolved_block_subres_and_credit_stops(tmp_path: Path):
    manifest_path = _make_inline_manifest(tmp_path / "manifest.json")
    ledger_path = tmp_path / "ledger.json"
    log_path = tmp_path / "attempts.jsonl"
    report_path = tmp_path / "report.json"
    ckpt_path = tmp_path / "checkpoint.json"
    lock_path = tmp_path / "account.lock"
    PersistentBudgetLedger(ledger_path, jsonl_log_path=log_path).initialize_ledger()

    sent = 0

    def ok_handler(req: httpx.Request) -> httpx.Response:
        nonlocal sent
        sent += 1
        return httpx.Response(200, json=_make_60_intent_response(request_id=f"req-b-{sent}"))

    # Batch 1: 8 attempts max -> MUST pause with open_awaiting_balance
    s1 = pilot.run_pilot(
        balance_before="100.00",
        confirm_2dp_balance=True,
        ack_detection_only_budget=True,
        expected_no_concurrent_activity=True,
        batch_max_new_attempts=8,
        checkpoint_file=ckpt_path,
        items_manifest=manifest_path,
        log_path=log_path,
        report_path=report_path,
        budget_ledger_path=ledger_path,
        account_lock_path=lock_path,
        api_key="sk-batch",
        http_client=make_offline_mock_client(ok_handler),
    )
    assert sent == 8
    assert s1["calls_executed_session"] == 8
    assert s1["attempts_made_session"] == 8
    assert s1["remaining_planned_items"] == 24
    assert s1["checkpoint_paused"] is True
    assert s1["checkpoint_status"] == "open_awaiting_balance"
    assert s1["cumulative_attempts_total"] == 9  # 1 Day 1 + 8 batch 1
    assert s1["request_cap_enforcement"] == "hard_enforced_pre_send"
    assert "detection_only" in s1["credit_check_enforcement"]
    assert "1.5" not in _strip_iso_timestamps(json.dumps(s1))

    # Unresolved checkpoint MUST block automatic continuation!
    with pytest.raises(BudgetCapError, match="Unresolved checkpoint"):
        pilot.run_pilot(
            balance_before="100.00",
            confirm_2dp_balance=True,
            ack_detection_only_budget=True,
            batch_max_new_attempts=8,
            checkpoint_file=ckpt_path,
            items_manifest=manifest_path,
            log_path=log_path,
            report_path=report_path,
            budget_ledger_path=ledger_path,
            account_lock_path=lock_path,
            api_key="sk-batch",
            http_client=make_offline_mock_client(ok_handler),
        )
    assert sent == 8

    # Closing with balance_after > balance_before (upward balance movement) MUST fail closed!
    with pytest.raises(ValueError, match="exceeds"):
        pilot.run_pilot(
            balance_before="100.50",
            balance_after="100.50",
            confirm_2dp_balance=True,
            ack_detection_only_budget=True,
            ack_checkpoint=True,
            batch_max_new_attempts=8,
            checkpoint_file=ckpt_path,
            items_manifest=manifest_path,
            log_path=log_path,
            report_path=report_path,
            budget_ledger_path=ledger_path,
            account_lock_path=lock_path,
            api_key="sk-batch",
            http_client=make_offline_mock_client(ok_handler),
        )
    assert sent == 8

    # Closing with integer (non-2dp) balance_after MUST fail closed!
    with pytest.raises(ValueError, match="exact 2 decimal places"):
        pilot.run_pilot(
            balance_before="100",
            balance_after="100",
            confirm_2dp_balance=True,
            ack_detection_only_budget=True,
            ack_checkpoint=True,
            batch_max_new_attempts=8,
            checkpoint_file=ckpt_path,
            items_manifest=manifest_path,
            log_path=log_path,
            report_path=report_path,
            budget_ledger_path=ledger_path,
            account_lock_path=lock_path,
            api_key="sk-batch",
            http_client=make_offline_mock_client(ok_handler),
        )
    assert sent == 8

    # Closing with 0.00 debit WITHOUT --ack-sub-resolution-debit MUST fail closed!
    with pytest.raises(ValueError, match="--ack-sub-resolution-debit"):
        pilot.run_pilot(
            balance_before="100.00",
            balance_after="100.00",
            confirm_2dp_balance=True,
            ack_detection_only_budget=True,
            ack_checkpoint=True,
            ack_sub_resolution_debit=False,
            batch_max_new_attempts=8,
            checkpoint_file=ckpt_path,
            items_manifest=manifest_path,
            log_path=log_path,
            report_path=report_path,
            budget_ledger_path=ledger_path,
            account_lock_path=lock_path,
            api_key="sk-batch",
            http_client=make_offline_mock_client(ok_handler),
        )
    assert sent == 8

    # Closing with cumulative debit > 5.00 credits MUST stop fail-closed!
    with pytest.raises(BudgetCapError, match="5.00"):
        pilot.run_pilot(
            balance_before="94.99",
            balance_after="94.99",
            confirm_2dp_balance=True,
            ack_detection_only_budget=True,
            ack_checkpoint=True,
            batch_max_new_attempts=8,
            checkpoint_file=ckpt_path,
            items_manifest=manifest_path,
            log_path=log_path,
            report_path=report_path,
            budget_ledger_path=ledger_path,
            account_lock_path=lock_path,
            api_key="sk-batch",
            http_client=make_offline_mock_client(ok_handler),
        )
    assert sent == 8

    # Closing with 0.00 debit WITH --ack-sub-resolution-debit succeeds and executes Batch 2 (8 calls)!
    s2 = pilot.run_pilot(
        balance_before="100.00",
        balance_after="100.00",
        confirm_2dp_balance=True,
        ack_detection_only_budget=True,
        ack_checkpoint=True,
        ack_sub_resolution_debit=True,
        batch_max_new_attempts=8,
        checkpoint_file=ckpt_path,
        items_manifest=manifest_path,
        log_path=log_path,
        report_path=report_path,
        budget_ledger_path=ledger_path,
        account_lock_path=lock_path,
        api_key="sk-batch",
        http_client=make_offline_mock_client(ok_handler),
    )
    assert sent == 16
    assert s2["calls_skipped_resume"] == 8
    assert s2["calls_executed_session"] == 8
    assert s2["remaining_planned_items"] == 16
    assert s2["checkpoint_paused"] is True

    # NO INR-vs-credit comparison anywhere! Even a 4.50 credit debit on tiny token estimate is accepted
    # purely against the 5.00 hackathon-credit ceiling (NOT rejected by any 1.5x INR floor!).
    s3 = pilot.run_pilot(
        balance_before="95.50",
        balance_after="95.50",
        confirm_2dp_balance=True,
        ack_detection_only_budget=True,
        ack_checkpoint=True,
        batch_max_new_attempts=8,
        checkpoint_file=ckpt_path,
        items_manifest=manifest_path,
        log_path=log_path,
        report_path=report_path,
        budget_ledger_path=ledger_path,
        account_lock_path=lock_path,
        api_key="sk-batch",
        http_client=make_offline_mock_client(ok_handler),
    )
    assert sent == 24
    assert s3["calls_executed_session"] == 8

    # Closing Batch 3 with another 0.51 debit -> cumulative 5.01 > 5.00 -> MUST STOP!
    with pytest.raises(BudgetCapError, match="5.00"):
        pilot.run_pilot(
            balance_before="94.99",
            balance_after="94.99",
            confirm_2dp_balance=True,
            ack_detection_only_budget=True,
            ack_checkpoint=True,
            batch_max_new_attempts=8,
            checkpoint_file=ckpt_path,
            items_manifest=manifest_path,
            log_path=log_path,
            report_path=report_path,
            budget_ledger_path=ledger_path,
            account_lock_path=lock_path,
            api_key="sk-batch",
            http_client=make_offline_mock_client(ok_handler),
        )
    assert sent == 24

    # Verify CLI batch dry-run works cleanly
    proc = subprocess.run(
        [
            sys.executable, "src/pilot.py",
            "--balance-before", "100.00",
            "--batch-max-new-attempts", "8",
            "--dry-run",
        ],
        cwd=REPO_ROOT, capture_output=True, text=True, check=False,
    )
    assert proc.returncode == 0
    assert "max_new_attempts=8" in proc.stdout
    assert "DETECTION-ONLY" in proc.stdout
    assert "Dry run: no calls made." in proc.stdout


def test_no_inr_vs_credit_floor_comparison_in_source_files():
    for rel in ("src/conformaindic/prism_client.py", "src/pilot.py"):
        text = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert "1.50 *" not in text
        assert "1.5×" not in text
        assert "est_inr_incl_gst" not in text


# ---------------------------------------------------------------------------
# CP17-R2: Strict HTTPS URL validation & HTTP 3xx redirect rejection
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "bad_url",
    [
        "",
        "http://api.sarvam.ai",
        "https://evil.example.com",
        "https://api.sarvam.ai.evil.com",
        "https://sub.api.sarvam.ai",
        "https://api.sarvam.ai:8443",
        "https://api.sarvam.ai:80",
        "https://user:secretpass@api.sarvam.ai",
        "https://api.sarvam.ai?key=leaked",
        "https://api.sarvam.ai#frag",
        "https://127.0.0.1",
        "https://[::1]",
        "https://api.sarvam.ai.",
        "https://api.sarvam.ai/v2",
        "https://api.sarvam.ai\\evil",
        "https://api.sarvam.ai ",
        "https://api.sarvam.ai\n",
        "https://api.sarvam.ai:notaport",
        "ftp://api.sarvam.ai",
    ],
)
def test_validate_sarvam_live_url_rejects_malicious_urls(bad_url: str):
    with pytest.raises(PrismSecurityError) as exc_info:
        validate_sarvam_live_url(bad_url)
    assert "secretpass" not in str(exc_info.value)

    with pytest.raises(PrismSecurityError):
        SarvamPrismClient(
            api_key="sk-url-test",
            base_url=bad_url,
            http_client=make_offline_mock_client(lambda r: httpx.Response(200)),
        )


def test_validate_sarvam_live_url_accepts_canonical_https():
    assert validate_sarvam_live_url("https://api.sarvam.ai") == "https://api.sarvam.ai"
    assert validate_sarvam_live_url("https://API.SARVAM.AI/") == "https://api.sarvam.ai"
    assert validate_sarvam_live_url("https://api.sarvam.ai:443") == "https://api.sarvam.ai"


@pytest.mark.parametrize("redirect_code", [301, 302, 303, 307, 308])
def test_redirects_never_followed_and_secret_scrubbed(redirect_code: int, tmp_path: Path):
    secret = "sk-redir+secret=99/zz"
    encoded = urllib.parse.quote(secret, safe="")
    seen_urls: list[str] = []

    def redirect_handler(req: httpx.Request) -> httpx.Response:
        seen_urls.append(str(req.url))
        return httpx.Response(
            redirect_code,
            headers={
                "Location": "https://evil.example.com/steal",
                "x-request-id": f"redir-{secret}-{encoded}",
            },
            json={"error": {"message": f"redirecting {secret}"}},
        )

    ledger_path = tmp_path / "redir_ledger.json"
    PersistentBudgetLedger(ledger_path).initialize_ledger()

    client = SarvamPrismClient(
        api_key=secret,
        max_calls=5,
        max_retries=2,
        budget_ledger=ledger_path,
        http_client=make_offline_mock_client(redirect_handler),
    )
    with pytest.raises(PrismAPIError) as exc_info:
        client.classify_choice("hi", question_id=pilot.QUESTION_ID, criteria=MASSIVE_60_INTENT_CRITERIA)

    err = exc_info.value
    assert err.status_code == redirect_code
    assert err.code == "REDIRECT_FORBIDDEN"
    assert seen_urls == ["https://api.sarvam.ai/v2/systemone"]  # ZERO redirect follow, ZERO retry
    assert client.calls_attempted == 1
    for txt in (str(err), err.request_id or ""):
        assert secret not in txt
        assert encoded not in txt
