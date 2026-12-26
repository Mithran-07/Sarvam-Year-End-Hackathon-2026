"""Focused tests for CP17-VR VR3 future-only evidence integrity refinements.

Zero live API calls, zero outbound sockets, zero writes to `results/`.
"""

from __future__ import annotations

import hashlib
import json
import math
import socket
import sys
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
    PersistentBudgetLedger,
    SarvamPrismClient,
    make_offline_mock_client,
)


@pytest.fixture(autouse=True)
def _block_outbound_sockets(monkeypatch):
    def _forbidden(*args, **kwargs):
        raise AssertionError(f"Outbound socket forbidden in VR3 tests: {args!r}")

    monkeypatch.setattr(socket, "create_connection", _forbidden)
    monkeypatch.setattr(socket.socket, "connect", _forbidden)


def _make_60_intent_response(
    winner: str = "recommendation_events",
    p_top: float = 0.85,
    *,
    raw_sum_delta: float = 0.0,
    body_request_id: str | None = None,
) -> dict[str, Any]:
    k = len(MASSIVE_60_INTENTS)
    rem = (1.0 - p_top) / (k - 1)
    probs = {opt: (p_top if opt == winner else rem) for opt in MASSIVE_60_INTENTS}
    if raw_sum_delta != 0.0:
        other = next(opt for opt in MASSIVE_60_INTENTS if opt != winner)
        probs[other] = max(0.0, min(1.0, probs[other] + raw_sum_delta))
    conf = (p_top - (1.0 / k)) / (1.0 - (1.0 / k))
    body: dict[str, Any] = {
        "model": "sarvam-prism",
        "answers": {
            pilot.QUESTION_ID: {
                "type": "choice",
                "choice": winner,
                "confidence": round(conf, 6),
                "probabilities": probs,
            }
        },
        "usage": {"input_tokens": 400, "output_tokens": 0},
    }
    if body_request_id is not None:
        body["request_id"] = body_request_id
    return body


def _make_inline_manifest(path: Path) -> Path:
    sample_intents = [
        ("recommendation", "recommendation_events"),
        ("calendar", "calendar_set"),
        ("social", "social_post"),
        ("audio", "audio_volume_mute"),
        ("alarm", "alarm_query"),
        ("lists", "lists_query"),
    ]
    items_by_lang = {
        lang: [
            {
                "id": f"train-{idx:02d}",
                "locale": lang,
                "partition": "train",
                "scenario": sc,
                "intent": intent,
                "repeat_count": 3 if idx == 0 else 1,
                "extra_repeats": 2 if idx == 0 else 0,
                "utt": f"synthetic train utterance {lang} #{idx}",
            }
            for idx, (sc, intent) in enumerate(sample_intents)
        ]
        for lang in pilot.PRIMARY_LANGUAGES
    }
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


def test_next_checkpoint_batch_index_monotonic_and_ignores_invalid():
    assert pilot.next_checkpoint_batch_index([]) == 1
    hist = [{"batch_index": i} for i in (0, 1, 3, 4, 5)]
    snapshot_before = json.dumps(hist)
    assert pilot.next_checkpoint_batch_index(hist) == 6
    assert json.dumps(hist) == snapshot_before  # Historical entries untouched

    noisy = [
        {"batch_index": True},
        {"batch_index": False},
        {"batch_index": "99"},
        {"batch_index": None},
        "bad-entry",
        {"batch_index": 2},
    ]
    assert pilot.next_checkpoint_batch_index(noisy) == 3
    assert pilot.next_checkpoint_batch_index([{"batch_index": True}, {"batch_index": "5"}]) == 1


def test_versioned_session_report_snapshot_o_excl_and_non_immutability_note(tmp_path: Path):
    report_path = tmp_path / "pilot-report.json"
    summary = {"report_scope": "session_only", "calls_executed_session": 8}

    snap_path, snap_sha = pilot._write_versioned_session_report_snapshot(
        report_path, summary, session_index=6, utc_compact="20261226T150000Z"
    )
    assert snap_path.name == "pilot-report.session-006-20261226T150000Z.json"
    assert snap_path.is_file()
    assert snap_sha == hashlib.sha256(snap_path.read_bytes()).hexdigest()

    # Second write to exact same snapshot path MUST fail closed with FileExistsError (O_EXCL)
    with pytest.raises(FileExistsError):
        pilot._write_versioned_session_report_snapshot(
            report_path, summary, session_index=6, utc_compact="20261226T150000Z"
        )

    doc = pilot._write_versioned_session_report_snapshot.__doc__ or ""
    assert "NOT cryptographic immutability" in doc


def test_build_artifact_digest_pair_distinct_and_unsigned():
    orig = b'{"utt":"raw","secret":"x"}\n'
    san = b'{"utt":"[REDACTED]","secret":"[REDACTED]"}\n'
    pair = pilot.build_artifact_digest_pair(orig, san)
    assert pair["original_sha256"] == hashlib.sha256(orig).hexdigest()
    assert pair["sanitized_sha256"] == hashlib.sha256(san).hexdigest()
    assert pair["original_sha256"] != pair["sanitized_sha256"]
    assert pair["origin_authenticated"] is False
    assert pair["trust_model"] == "unsigned_local_sha256_not_provider_authenticated"
    assert "not verified wire bytes" in pair["hash_scope_note"]


@pytest.mark.parametrize(
    ("headers", "body_req_id", "expected_id", "expected_source"),
    [
        ({"x-request-id": "hdr-123"}, "body-456", "hdr-123", "http_header_x_request_id"),
        ({}, "body-456", "body-456", "json_body_fallback"),
        ({}, None, None, "none"),
    ],
)
def test_prism_client_request_id_source_tracking(headers, body_req_id, expected_id, expected_source):
    def handler(req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json=_make_60_intent_response(body_request_id=body_req_id),
            headers=headers,
        )

    client = SarvamPrismClient(api_key="sk-vr3", http_client=make_offline_mock_client(handler))
    client.classify_choice("hi", question_id=pilot.QUESTION_ID, criteria=MASSIVE_60_INTENT_CRITERIA)
    meta = client.last_call_metadata
    assert meta is not None
    assert meta.request_id == expected_id
    assert meta.request_id_source == expected_source
    assert meta.to_dict()["request_id_source"] == expected_source


def test_run_pilot_vr3_residuals_scope_closure_snapshot_and_batch_index(tmp_path: Path):
    manifest_path = _make_inline_manifest(tmp_path / "manifest.json")
    ledger_path = tmp_path / "ledger.json"
    log_path = tmp_path / "attempts.jsonl"
    report_path = tmp_path / "pilot-report.json"
    ckpt_path = tmp_path / "pilot_checkpoint.json"
    lock_path = tmp_path / "account.lock"
    PersistentBudgetLedger(ledger_path, jsonl_log_path=log_path).initialize_ledger()

    # Seed historical closed checkpoint with gapped batch_index [0, 1, 3, 4, 5] -> next MUST be 6!
    prior_history = [
        {
            "batch_index": idx,
            "balance_before": "100.00",
            "balance_after": "100.00",
            "credits_consumed": "0.00",
        }
        for idx in (0, 1, 3, 4, 5)
    ]
    prior_snapshot = json.dumps(prior_history, sort_keys=True)
    ckpt_path.write_text(
        json.dumps(
            {
                "schema_version": pilot.CHECKPOINT_SCHEMA_VERSION,
                "status": "closed",
                "batch_index": 5,
                "balance_before": "100.00",
                "balance_after": "100.00",
                "cumulative_credits_consumed": "0.00",
                "history": prior_history,
            }
        ),
        encoding="utf-8",
    )

    calls = 0

    def handler(req: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        # Mix header, body fallback, and missing request_id; include non-zero wire residual (~0.0005)
        if calls == 1:
            return httpx.Response(
                200,
                json=_make_60_intent_response(raw_sum_delta=0.0005, body_request_id="body-fallback"),
                headers={"x-request-id": "hdr-1"},
            )
        if calls == 2:
            return httpx.Response(
                200,
                json=_make_60_intent_response(raw_sum_delta=0.0004, body_request_id="body-only-2"),
            )
        return httpx.Response(200, json=_make_60_intent_response())

    summary = pilot.run_pilot(
        balance_before="100.00",
        confirm_2dp_balance=True,
        ack_detection_only_budget=True,
        batch_max_new_attempts=3,
        checkpoint_file=ckpt_path,
        items_manifest=manifest_path,
        log_path=log_path,
        report_path=report_path,
        budget_ledger_path=ledger_path,
        account_lock_path=lock_path,
        api_key="sk-vr3-e2e",
        http_client=make_offline_mock_client(handler),
    )

    assert calls == 3
    # L1: Session-only scope vs aggregate billing closure
    assert summary["report_scope"] == "session_only"
    assert summary["session_status"] == "completed_calls_awaiting_balance"
    assert summary["aggregate_billing_closure_source"] == str(ckpt_path)
    assert "pilot_checkpoint.json" in summary["closure_note"]

    # M4: Trust model & request_id labeling
    assert summary["origin_authenticated"] is False
    assert summary["hash_trust_model"] == "unsigned_local_sha256_not_provider_authenticated"
    assert summary["request_id_label"] == "recorded_request_id"
    assert "matching recorded hashes, not verified wire bytes" in summary["hash_scope_note"]
    assert "Original pre-normalization wire sums cannot be reconstructed" in summary["residual_note"]

    # M3: Overwrite-resistant session snapshot created and wired into summary & checkpoint
    snap_path = Path(summary["session_report_snapshot"])
    assert snap_path.is_file()
    assert snap_path.name.startswith("pilot-report.session-006-")
    assert summary["session_report_snapshot_sha256"] == hashlib.sha256(snap_path.read_bytes()).hexdigest()

    # M2: Next batch_index is 6 and historical entries untouched
    ckpt_after = json.loads(ckpt_path.read_text(encoding="utf-8"))
    assert ckpt_after["batch_index"] == 6
    assert ckpt_after["session_report_snapshot"] == str(snap_path)
    assert ckpt_after["session_report_snapshot_sha256"] == summary["session_report_snapshot_sha256"]
    assert json.dumps(ckpt_after["history"], sort_keys=True) == prior_snapshot

    # M1 & M4 in JSONL records
    rows = [json.loads(ln) for ln in log_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(rows) == 3
    assert rows[0]["request_id_source"] == "http_header_x_request_id"
    assert rows[0]["request_id"] == "hdr-1"
    assert rows[1]["request_id_source"] == "json_body_fallback"
    assert rows[1]["request_id"] == "body-only-2"
    assert rows[2]["request_id_source"] == "none"
    assert rows[2]["request_id"] is None
    for row in rows:
        assert row["request_id_label"] == "recorded_request_id"
        assert row["origin_authenticated"] is False
        assert row["hash_trust_model"] == "unsigned_local_sha256_not_provider_authenticated"
        assert row["recorded_wire_sum_residual"] == row["sum_residual"]
        assert math.isclose(
            row["stored_normalized_sum_residual"],
            abs(math.fsum(row["probabilities"].values()) - 1.0),
            abs_tol=1e-15,
        )
        assert "cannot be reconstructed" in row["residual_note"]
    assert rows[0]["recorded_wire_sum_residual"] > 1e-4
