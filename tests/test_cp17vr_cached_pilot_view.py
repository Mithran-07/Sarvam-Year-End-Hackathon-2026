"""Focused offline tests for CP17-VR cached exploratory Prism pilot view."""

from __future__ import annotations

import copy
import hashlib
import json
import math
import pathlib
import statistics

import pytest
from streamlit.testing.v1 import AppTest

from conformaindic.data import cached_pilot_view as cpv
from conformaindic.data.cached_pilot_view import (
    AUDITED_ATTEMPTS_JSONL_SHA256,
    AUDITED_MANIFEST_CORE_SHA256,
    AUDITED_MANIFEST_FILE_SHA256,
    CACHED_PILOT_BANNER,
    load_cached_pilot_view,
)
from conformaindic.data.taxonomy import MASSIVE_60_INTENTS, TAXONOMY_ID_INTENTS_60

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
ATTEMPTS_PATH = REPO_ROOT / "results" / "pilot_attempts.jsonl"
MANIFEST_PATH = REPO_ROOT / "results" / "pilot_train_manifest.json"
METRIC_KEYS = (
    "matched_items",
    "errors",
    "case_highlights",
    "threshold_diagnostics",
    "denominators",
    "repeatability",
    "latency_stats",
    "token_stats",
)


def _collect_apptest_text(at: AppTest) -> str:
    parts: list[str] = []
    for attr in ("subheader", "header", "title", "markdown", "caption", "text", "write", "info", "warning", "error", "success"):
        for elem in getattr(at, attr, ()):
            parts.append(str(getattr(elem, "value", "")))
    for elem in getattr(at, "metric", ()):
        parts.append(str(getattr(elem, "label", "")))
        parts.append(str(getattr(elem, "value", "")))
    for elem in getattr(at, "dataframe", ()):
        parts.append(str(elem.value.to_dict(orient="records")))
    return "\n".join(parts)


def _assert_redacted(text: str) -> None:
    for forbidden in ("20261226_", "20261225_", "1099.", "/Users/"):
        assert forbidden not in text, f"Forbidden literal found: {forbidden!r}"

    # Dynamically verify no recorded request_id leaks without printing it on failure.
    if ATTEMPTS_PATH.is_file():
        raw_lines = [line for line in ATTEMPTS_PATH.read_text("utf-8").splitlines() if line.strip()]
        for idx, line in enumerate(raw_lines):
            row = json.loads(line)
            rid = row.get("request_id")
            if rid:
                assert str(rid) not in text, f"Leaked request_id from row {idx}"
            prov = row.get("provenance")
            if isinstance(prov, dict) and prov.get("request_id"):
                assert str(prov["request_id"]) not in text, f"Leaked provenance.request_id from row {idx}"


def _build_synthetic_32_rows(manifest_obj: dict) -> list[dict]:
    """Build 32 schema-valid synthetic rows solely from public pilot_train_manifest.json."""
    intents = tuple(MASSIVE_60_INTENTS)
    k = len(intents)
    rows: list[dict] = []
    plan_index = 1
    for locale in manifest_obj["primary_locales"]:
        for item in manifest_obj["items_by_language"][locale]:
            item_id = item["id"]
            gold_intent = item["intent"]
            repeat_count = int(item["repeat_count"])
            for rep_idx in range(repeat_count):
                if item_id == "10533":
                    winner = "calendar_query" if locale != "en-US" else "recommendation_events"
                    runner_up = gold_intent if gold_intent != winner else "lists_query"
                    p_top = 0.87 if locale == "en-US" else 0.72
                    p_runner = 0.05
                elif item_id == "15353":
                    winner = gold_intent
                    runner_up = "email_sendemail"
                    p_top = 0.91
                    p_runner = 0.04
                else:
                    winner = gold_intent
                    runner_up = intents[0] if intents[0] != winner else intents[1]
                    p_top = 0.94
                    p_runner = 0.02

                rem_each = (1.0 - p_top - p_runner) / (k - 2)
                probs = {}
                for intent in intents:
                    if intent == winner:
                        probs[intent] = p_top
                    elif intent == runner_up:
                        probs[intent] = p_runner
                    else:
                        probs[intent] = rem_each
                total_prob = math.fsum(probs.values())
                sum_residual = abs(total_prob - 1.0)
                confidence = (k * p_top - 1.0) / (k - 1)
                digest_tag = f"synthetic-{plan_index}-{locale}-{item_id}-{rep_idx}".encode("utf-8")
                rows.append(
                    {
                        "status": "ok",
                        "partition": "train",
                        "taxonomy_id": TAXONOMY_ID_INTENTS_60,
                        "model": "sarvam-prism",
                        "mode": "prism_probe",
                        "dataset_manifest_file_sha256": AUDITED_MANIFEST_FILE_SHA256,
                        "dataset_manifest_sha256": AUDITED_MANIFEST_CORE_SHA256,
                        "plan_index": plan_index,
                        "language": locale,
                        "item_id": item_id,
                        "repeat_index": rep_idx,
                        "gold_intent": gold_intent,
                        "choice": winner,
                        "p_top": p_top,
                        "confidence": confidence,
                        "sum_residual": sum_residual,
                        "latency_s": 0.25 + 0.01 * plan_index,
                        "input_tokens": 1000,
                        "output_tokens": 0,
                        "probabilities": probs,
                        "raw_response_sha256": hashlib.sha256(b"raw:" + digest_tag).hexdigest(),
                        "prompt_sha256": hashlib.sha256(b"prompt:" + digest_tag).hexdigest(),
                        "option_order_sha256": hashlib.sha256(b"order:" + digest_tag).hexdigest(),
                        "request_contract_sha256": hashlib.sha256(b"contract:" + digest_tag).hexdigest(),
                    }
                )
                plan_index += 1
    return rows


def _assert_fail_closed(result: dict, expected_status: str | None = None) -> None:
    assert result["available"] is False
    assert result["banner"] == CACHED_PILOT_BANNER
    assert result["audit_status"] is None
    assert result["integrity"]["verified"] is False
    if expected_status is not None:
        assert result["integrity_status"] == expected_status
    else:
        assert result["integrity_status"] in {"MISSING", "DIGEST_MISMATCH", "VALIDATION_FAILED"}
    for key in METRIC_KEYS:
        assert key not in result, f"Fail-closed result must not expose {key!r}"


def test_verified_loader_banner_denominators_items_errors_and_highlights():
    if not ATTEMPTS_PATH.is_file():
        view = load_cached_pilot_view()
        _assert_fail_closed(view, expected_status="MISSING")
        assert view["unavailable_reason"] == "PRIVATE_EVIDENCE_NOT_INCLUDED"

        # Exercise _validate_pilot_payload and _build_verified_view on synthetic 32 rows
        man_text = MANIFEST_PATH.read_text("utf-8")
        synth_rows = _build_synthetic_32_rows(json.loads(man_text))
        validated = cpv._validate_pilot_payload(man_text, "\n".join(json.dumps(r) for r in synth_rows))
        synth_view = cpv._build_verified_view(validated)
        assert synth_view["denominators"]["unique_pairs"]["total"] == 24
        assert synth_view["denominators"]["all_requests"]["total"] == 32
        assert len(synth_view["matched_items"]) == 6
        assert len(synth_view["errors"]) == 4
        assert len(synth_view["threshold_diagnostics"]) == 4
        assert synth_view["repeatability"]["item_id"] == "11977"
        return

    view = load_cached_pilot_view()
    assert view["available"] is True
    assert view["banner"] == CACHED_PILOT_BANNER
    assert view["integrity_status"] == "VERIFIED_AUDITED_DIGEST"
    assert view["integrity"]["attempts_jsonl_sha256"] == AUDITED_ATTEMPTS_JSONL_SHA256
    assert view["integrity"]["manifest_file_sha256"] == AUDITED_MANIFEST_FILE_SHA256
    assert view["integrity"]["manifest_core_sha256"] == AUDITED_MANIFEST_CORE_SHA256
    assert "do NOT authenticate provider origin" in view["integrity"]["trust_disclosure"]

    # Strict denominator separation: unique 20/24 vs request-level 28/32
    uniq = view["denominators"]["unique_pairs"]
    all_req = view["denominators"]["all_requests"]
    assert uniq["correct"] == 20 and uniq["total"] == 24
    assert uniq["repeats_excluded"] is True
    assert all_req["correct"] == 28 and all_req["total"] == 32
    for loc in ("kn-IN", "ta-IN", "hi-IN", "en-US"):
        assert uniq["per_locale"][loc]["correct"] == 5
        assert uniq["per_locale"][loc]["total"] == 6
        assert all_req["per_locale"][loc]["correct"] == 7
        assert all_req["per_locale"][loc]["total"] == 8

    # 6 matched items × 4 locales
    assert [it["item_id"] for it in view["matched_items"]] == [
        "11977",
        "8424",
        "15353",
        "1508",
        "6019",
        "10533",
    ]
    assert sum(1 for it in view["matched_items"] if it["all_correct"]) == 5

    # All 4 errors on 10533 lists_query
    assert len(view["errors"]) == 4
    assert {err["item_id"] for err in view["errors"]} == {"10533"}
    assert {err["gold_intent"] for err in view["errors"]} == {"lists_query"}
    assert {err["locale"] for err in view["errors"]} == {"kn-IN", "ta-IN", "hi-IN", "en-US"}
    err_by_loc = {err["locale"]: err for err in view["errors"]}
    assert err_by_loc["kn-IN"]["winner"] == "calendar_query" and err_by_loc["kn-IN"]["gold_rank"] == 3
    assert err_by_loc["ta-IN"]["winner"] == "calendar_query" and err_by_loc["ta-IN"]["gold_rank"] == 5
    assert err_by_loc["hi-IN"]["winner"] == "calendar_query" and err_by_loc["hi-IN"]["gold_rank"] == 2
    assert (
        err_by_loc["en-US"]["winner"] == "recommendation_events"
        and err_by_loc["en-US"]["gold_rank"] == 5
        and err_by_loc["en-US"]["p_top"] > 0.85
    )

    # Case 15353 highlight (runner-up email_sendemail across all 4 locales)
    c15353 = view["case_highlights"]["15353"]
    assert c15353["gold_intent"] == "social_post"
    assert c15353["n_correct"] == 4
    assert c15353["runner_up_consistent"] is True
    assert c15353["runner_up_labels"] == ["email_sendemail"]
    assert math.isclose(c15353["p_top_range"], c15353["p_top_max"] - c15353["p_top_min"])

    # 4 fixed-threshold diagnostics on 24 unique pairs ONLY
    assert view["threshold_selected"] is False
    diags = view["threshold_diagnostics"]
    assert [d["threshold"] for d in diags] == [0.80, 0.85, 0.90, 0.95]
    assert all(d["denominator"] == 24 and d["diagnostic_only"] is True for d in diags)
    by_t = {d["threshold"]: d for d in diags}
    assert by_t[0.85]["accepted"] == 18 and by_t[0.85]["accepted_errors"] == 1
    assert by_t[0.90]["accepted"] == 17 and by_t[0.90]["accepted_errors"] == 0
    assert by_t[0.95]["accepted"] == 9 and by_t[0.95]["accepted_errors"] == 0
    assert by_t[0.95]["rejected_correct"] == 11

    # Repeatability on 11977×3
    rep = view["repeatability"]
    assert rep["item_id"] == "11977"
    assert rep["repeats_per_locale"] == 3
    assert rep["all_winners_stable"] is True
    assert rep["all_within_0_02"] is True
    assert rep["overall_max_abs_delta_p_top"] < 0.02
    assert rep["overall_max_tvd"] < 0.02
    assert "matching recorded hashes, not verified wire bytes" in rep["verification_note"].lower()
    assert rep["per_locale"]["kn-IN"]["matching_recorded_hashes"] is True
    assert rep["per_locale"]["en-US"]["matching_recorded_hashes"] is False
    assert rep["per_locale"]["en-US"]["unique_recorded_hash_count"] == 2

    # Latency linear interpolation p95 & token totals across 32 calls
    raw_rows = [json.loads(line) for line in ATTEMPTS_PATH.read_text("utf-8").splitlines() if line.strip()]
    lats = sorted(float(r["latency_s"]) for r in raw_rows)
    pos = 0.95 * (len(lats) - 1)
    expected_p95 = lats[math.floor(pos)] + (pos - math.floor(pos)) * (lats[math.ceil(pos)] - lats[math.floor(pos)])
    lat = view["latency_stats"]
    assert lat["n_calls"] == 32
    assert math.isclose(lat["min_s"], lats[0])
    assert math.isclose(lat["max_s"], lats[-1])
    assert math.isclose(lat["median_s"], statistics.median(lats))
    assert math.isclose(lat["mean_s"], statistics.fmean(lats))
    assert math.isclose(lat["p95_s"], expected_p95)
    assert "no sla" in lat["claim_boundary"].lower()

    tok = view["token_stats"]
    assert tok["n_calls"] == 32
    assert tok["total_input_tokens"] == 35055
    assert tok["total_output_tokens"] == 0
    assert sum(v["input_tokens"] for v in tok["per_locale"].values()) == 35055

    # CP17-V audit status & limitations
    audit = view["audit_status"]
    assert audit["overall"] == "PASS_WITH_LIMITATIONS"
    assert audit["H1_H2"] == "BLOCKED"
    assert audit["M1_M4_L1_L2"] == "PASS_WITH_LIMITATIONS"
    assert audit["APPROVED_PLAN_SHA256"] is None
    assert audit["certified"] is False
    assert audit["automated_routing_enabled"] is False
    assert audit["live_requests_allowed"] is False
    assert "cannot be reconstructed from normalized vectors alone" in audit["wire_sum_limitation"]
    assert audit["recomputed_max_normalized_sum_residual"] == 0.0
    assert audit["recorded_max_wire_sum_residual"] > 0.0

    # Redaction check on full serialized view
    serialized = json.dumps(view)
    _assert_redacted(serialized)
    for forbidden_key in ('"request_id"', '"provenance"', '"utterance"'):
        assert forbidden_key not in serialized


def test_streamlit_apptest_renders_banner_tabs_and_redacts_secrets():
    app_path = str(pathlib.Path(__file__).resolve().parents[1] / "src" / "conformaindic" / "app.py")
    at = AppTest.from_file(app_path, default_timeout=30)
    at.run()
    assert not at.exception
    at.button(key="nav_advanced").click().run()
    assert not at.exception
    assert len(at.tabs) == 8

    rendered = _collect_apptest_text(at)
    assert CACHED_PILOT_BANNER in rendered
    if ATTEMPTS_PATH.is_file():
        assert "20/24" in rendered
        assert "28/32" in rendered
        assert "PASS_WITH_LIMITATIONS" in rendered
        assert "BLOCKED" in rendered
        assert "email_sendemail" in rendered
        assert "lists_query" in rendered
    else:
        assert "Private pilot evidence not included in public checkout" in rendered
        assert not at.error
        assert "20/24" not in rendered
        assert "28/32" not in rendered
        assert "CP17-V Audit Status:" not in rendered
    _assert_redacted(rendered)


def test_fail_closed_missing_and_tampered_files(tmp_path: pathlib.Path):
    # Missing attempts file
    missing_att_res = load_cached_pilot_view(
        attempts_path=tmp_path / "missing.jsonl",
        manifest_path=MANIFEST_PATH,
    )
    _assert_fail_closed(missing_att_res, expected_status="MISSING")
    assert missing_att_res["unavailable_reason"] == "PRIVATE_EVIDENCE_NOT_INCLUDED"

    # Missing manifest file (always tested using dummy attempts file when private file absent)
    dummy_att = tmp_path / "dummy_attempts.jsonl"
    dummy_att.write_text('{"status":"ok"}\n', encoding="utf-8")
    missing_man_res = load_cached_pilot_view(
        attempts_path=ATTEMPTS_PATH if ATTEMPTS_PATH.is_file() else dummy_att,
        manifest_path=tmp_path / "missing.json",
    )
    _assert_fail_closed(missing_man_res, expected_status="MISSING")
    assert missing_man_res["unavailable_reason"] == "MANIFEST_MISSING"

    # 1-byte tampered manifest + non-matching dummy attempts file (always runs in clean checkout)
    man_copy = tmp_path / "pilot_train_manifest.json"
    mraw = MANIFEST_PATH.read_bytes() + b"\n"
    man_copy.write_bytes(mraw)
    _assert_fail_closed(
        load_cached_pilot_view(attempts_path=dummy_att, manifest_path=man_copy),
        expected_status="DIGEST_MISMATCH",
    )

    if ATTEMPTS_PATH.is_file():
        # 1-byte tampered real JSONL
        att_copy = tmp_path / "pilot_attempts.jsonl"
        raw = bytearray(ATTEMPTS_PATH.read_bytes())
        raw[0] = ord(" ") if raw[0] != ord(" ") else ord("\t")
        att_copy.write_bytes(bytes(raw))
        _assert_fail_closed(
            load_cached_pilot_view(attempts_path=att_copy, manifest_path=MANIFEST_PATH),
            expected_status="DIGEST_MISMATCH",
        )

        # Real JSONL with 1-byte tampered manifest
        _assert_fail_closed(
            load_cached_pilot_view(attempts_path=ATTEMPTS_PATH, manifest_path=man_copy),
            expected_status="DIGEST_MISMATCH",
        )


def test_fail_closed_duplicate_keys_bad_vectors_and_wrong_manifest():
    man_text = MANIFEST_PATH.read_text("utf-8")
    if ATTEMPTS_PATH.is_file():
        att_lines = [line for line in ATTEMPTS_PATH.read_text("utf-8").splitlines() if line.strip()]
        base_rows = [json.loads(line) for line in att_lines]
    else:
        base_rows = _build_synthetic_32_rows(json.loads(man_text))
        att_lines = [json.dumps(r) for r in base_rows]

    # Duplicate JSON key in manifest
    dup_man = man_text.replace('"schema_version": "1.0",', '"schema_version": "1.0", "schema_version": "1.0",', 1)
    with pytest.raises(ValueError, match="Duplicate JSON key"):
        cpv._validate_pilot_payload(dup_man, "\n".join(att_lines))

    # Duplicate JSON key in attempts row
    dup_row_line = att_lines[0].replace('"status": "ok",', '"status": "ok", "status": "ok",', 1)
    if dup_row_line == att_lines[0]:
        dup_row_line = att_lines[0].replace('"status":"ok",', '"status":"ok","status":"ok",', 1)
    with pytest.raises(ValueError, match="Duplicate JSON key"):
        cpv._validate_pilot_payload(man_text, "\n".join([dup_row_line] + att_lines[1:]))

    # Wrong manifest core SHA-256
    bad_man = json.loads(man_text)
    bad_man["manifest_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="core SHA-256"):
        cpv._validate_pilot_payload(json.dumps(bad_man), "\n".join(att_lines))

    # Bad probability vector: sum residual > 1e-3
    bad_rows = copy.deepcopy(base_rows)
    first_intent = bad_rows[0]["choice"]
    bad_rows[0]["probabilities"][first_intent] = 0.5
    with pytest.raises(ValueError, match="sum residual"):
        cpv._validate_pilot_payload(man_text, "\n".join(json.dumps(r) for r in bad_rows))

    # Bad probability vector: bool value
    bad_rows = copy.deepcopy(base_rows)
    bad_rows[0]["probabilities"][first_intent] = True
    with pytest.raises(ValueError, match="non-finite or bool"):
        cpv._validate_pilot_payload(man_text, "\n".join(json.dumps(r) for r in bad_rows))

    # Bad probability vector: non-unique argmax
    bad_rows = copy.deepcopy(base_rows)
    keys = list(bad_rows[0]["probabilities"].keys())
    for k in keys:
        bad_rows[0]["probabilities"][k] = 0.0
    bad_rows[0]["probabilities"][keys[0]] = 0.5
    bad_rows[0]["probabilities"][keys[1]] = 0.5
    with pytest.raises(ValueError, match="unique argmax"):
        cpv._validate_pilot_payload(man_text, "\n".join(json.dumps(r) for r in bad_rows))

    # Wrong confidence formula
    bad_rows = copy.deepcopy(base_rows)
    bad_rows[0]["confidence"] = 0.1
    with pytest.raises(ValueError, match="confidence"):
        cpv._validate_pilot_payload(man_text, "\n".join(json.dumps(r) for r in bad_rows))

    # Missing row (wrong denominator)
    with pytest.raises(ValueError, match="Expected 32"):
        cpv._validate_pilot_payload(man_text, "\n".join(att_lines[:-1]))


def test_streamlit_apptest_fails_closed_without_metrics_or_audit_badge(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
):
    bad_att = tmp_path / "tampered.jsonl"
    bad_att.write_text('{"duplicate": 1, "duplicate": 2}\n', encoding="utf-8")
    monkeypatch.setattr(cpv, "_DEFAULT_ATTEMPTS_PATH", bad_att)

    app_path = str(pathlib.Path(__file__).resolve().parents[1] / "src" / "conformaindic" / "app.py")
    at = AppTest.from_file(app_path, default_timeout=30)
    at.run()
    assert not at.exception
    at.button(key="nav_advanced").click().run()
    assert not at.exception
    assert len(at.tabs) == 8

    rendered = _collect_apptest_text(at)
    assert CACHED_PILOT_BANNER in rendered
    assert "DIGEST_MISMATCH" in rendered
    assert "CP17-V Audit Status:" not in rendered
    assert "20/24" not in rendered
    assert "28/32" not in rendered
    _assert_redacted(rendered)
