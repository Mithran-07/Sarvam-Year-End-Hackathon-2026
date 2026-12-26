"""Fail-closed read-only loader for the cached exploratory Prism pilot dataset.

Binds strictly to audited SHA-256 digests from CP17-V, validates schema,
ordered 32-row manifest membership, canonical 60-intent probability vectors,
and exact denominators on every load. Returns redacted summaries only — never
exposes request IDs, credit balances, local paths, raw utterances, or prompts.
"""

from __future__ import annotations

import hashlib
import json
import math
import statistics
from pathlib import Path
from typing import Any

from conformaindic.data.taxonomy import MASSIVE_60_INTENT_CRITERIA, TAXONOMY_ID_INTENTS_60

CACHED_PILOT_BANNER = (
    "Cached exploratory Prism pilot — MASSIVE 1.1 train — six matched items — no certification."
)

AUDITED_ATTEMPTS_JSONL_SHA256 = (
    "1a0b595f21fdf47860b412bb4ec61ccb42830dc8de47e4c054c27da3c2cb17b9"
)
AUDITED_MANIFEST_FILE_SHA256 = (
    "7c27a094d73dc310c4c3aef17a0d1fdc5e3a34549455161e0f8d0177e30992e1"
)
AUDITED_MANIFEST_CORE_SHA256 = (
    "46a0a543300461c69255321fd72b5c94bef961c4b711b4fa90a8226cca4f130d"
)

EXPECTED_LOCALES: tuple[str, ...] = ("kn-IN", "ta-IN", "hi-IN", "en-US")
EXPECTED_ITEM_ORDER: tuple[str, ...] = ("11977", "8424", "15353", "1508", "6019", "10533")
REPEATED_ITEM_ID = "11977"
REPEATED_ITEM_COUNT = 3
EXPECTED_UNIQUE_PAIRS = 24
EXPECTED_TOTAL_REQUESTS = 32
FIXED_THRESHOLDS: tuple[float, ...] = (0.80, 0.85, 0.90, 0.95)
REPEATABILITY_TOLERANCE = 0.02
SUM_RESIDUAL_TOLERANCE = 1e-3
CONFIDENCE_TOLERANCE = 1e-5
MAX_FILE_BYTES = 5 * 1024 * 1024

_CANONICAL_INTENTS: tuple[str, ...] = tuple(MASSIVE_60_INTENT_CRITERIA.keys())
_CANONICAL_INTENT_SET: frozenset[str] = frozenset(_CANONICAL_INTENTS)
_INTENT_COUNT = len(_CANONICAL_INTENTS)
_HEX_LOWER = frozenset("0123456789abcdef")

_REPO_ROOT = Path(__file__).resolve().parents[3]
_DEFAULT_ATTEMPTS_PATH = _REPO_ROOT / "results" / "pilot_attempts.jsonl"
_DEFAULT_MANIFEST_PATH = _REPO_ROOT / "results" / "pilot_train_manifest.json"


def _is_finite_real(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def _is_nonneg_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _is_sha256_hex(value: Any) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(ch in _HEX_LOWER for ch in value)


def _no_duplicate_keys_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"Duplicate JSON key rejected: {key!r}")
        obj[key] = value
    return obj


def _reject_json_constant(token: str) -> Any:
    raise ValueError(f"Non-finite JSON constant rejected: {token!r}")


def _strict_json_loads(text: str) -> Any:
    return json.loads(
        text,
        object_pairs_hook=_no_duplicate_keys_hook,
        parse_constant=_reject_json_constant,
    )


def _linear_percentile(values: list[float], quantile: float) -> float:
    ordered = sorted(values)
    n = len(ordered)
    if n == 0:
        raise ValueError("Cannot compute percentile of an empty sequence.")
    if n == 1:
        return ordered[0]
    pos = quantile * (n - 1)
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return ordered[lo]
    return ordered[lo] + (pos - lo) * (ordered[hi] - ordered[lo])


def _fail_closed(
    integrity_status: str,
    error_message: str,
    *,
    unavailable_reason: str | None = None,
    attempts_sha256_match: bool = False,
    manifest_file_sha256_match: bool = False,
    manifest_core_sha256_match: bool = False,
) -> dict[str, Any]:
    return {
        "available": False,
        "banner": CACHED_PILOT_BANNER,
        "integrity_status": integrity_status,
        "unavailable_reason": unavailable_reason,
        "error_message": error_message,
        "integrity": {
            "verified": False,
            "status": integrity_status,
            "attempts_sha256_match": attempts_sha256_match,
            "manifest_file_sha256_match": manifest_file_sha256_match,
            "manifest_core_sha256_match": manifest_core_sha256_match,
        },
        "audit_status": None,
    }


def _validate_manifest(manifest: Any) -> list[dict[str, Any]]:
    if not isinstance(manifest, dict):
        raise ValueError("Manifest JSON root must be an object.")
    if manifest.get("schema_version") != "1.0":
        raise ValueError("Unexpected manifest schema_version.")
    if manifest.get("dataset_version") != "1.1":
        raise ValueError("Unexpected manifest dataset_version.")
    if manifest.get("source_partition") != "train":
        raise ValueError("Unexpected manifest source_partition.")
    if manifest.get("include_utterances") is not False:
        raise ValueError("Manifest must have include_utterances=False.")
    if manifest.get("parallel_ids") is not True:
        raise ValueError("Manifest must have parallel_ids=True.")

    core_sha = manifest.get("manifest_sha256")
    hashes = manifest.get("hashes")
    if (
        core_sha != AUDITED_MANIFEST_CORE_SHA256
        or not isinstance(hashes, dict)
        or hashes.get("manifest_sha256") != AUDITED_MANIFEST_CORE_SHA256
    ):
        raise ValueError("Manifest core SHA-256 mismatch.")

    locales = manifest.get("primary_locales")
    if not isinstance(locales, list) or tuple(locales) != EXPECTED_LOCALES:
        raise ValueError("Manifest primary_locales mismatch.")

    selected_ids = manifest.get("selected_unique_ids")
    if not isinstance(selected_ids, list) or sorted(selected_ids) != sorted(EXPECTED_ITEM_ORDER):
        raise ValueError("Manifest selected_unique_ids mismatch.")

    budget = manifest.get("call_budget")
    if (
        not isinstance(budget, dict)
        or budget.get("primary_calls") != EXPECTED_UNIQUE_PAIRS
        or budget.get("repeatability_calls") != (EXPECTED_TOTAL_REQUESTS - EXPECTED_UNIQUE_PAIRS)
        or budget.get("planned_total_calls") != EXPECTED_TOTAL_REQUESTS
    ):
        raise ValueError("Manifest call_budget denominator mismatch.")

    ids_by_lang = manifest.get("ids_by_language")
    items_by_lang = manifest.get("items_by_language")
    if not isinstance(ids_by_lang, dict) or not isinstance(items_by_lang, dict):
        raise ValueError("Manifest ids_by_language/items_by_language missing.")
    if set(ids_by_lang.keys()) != set(EXPECTED_LOCALES) or set(items_by_lang.keys()) != set(
        EXPECTED_LOCALES
    ):
        raise ValueError("Manifest locale keys mismatch.")

    expected_plan: list[dict[str, Any]] = []
    plan_index = 1
    intent_by_item: dict[str, str] = {}
    scenario_by_item: dict[str, str] = {}

    for locale in EXPECTED_LOCALES:
        ids = ids_by_lang[locale]
        items = items_by_lang[locale]
        if not isinstance(ids, list) or tuple(ids) != EXPECTED_ITEM_ORDER:
            raise ValueError(f"Manifest ordered IDs mismatch for {locale}.")
        if not isinstance(items, list) or len(items) != len(EXPECTED_ITEM_ORDER):
            raise ValueError(f"Manifest items length mismatch for {locale}.")
        for idx, item in enumerate(items):
            if not isinstance(item, dict):
                raise ValueError(f"Manifest item entry must be an object for {locale}.")
            item_id = item.get("id")
            if item_id != EXPECTED_ITEM_ORDER[idx]:
                raise ValueError(f"Manifest item order mismatch for {locale}.")
            if item.get("locale") != locale or item.get("partition") != "train":
                raise ValueError(f"Manifest item locale/partition mismatch for {locale}/{item_id}.")
            intent = item.get("intent")
            scenario = item.get("scenario")
            if intent not in _CANONICAL_INTENT_SET or not isinstance(scenario, str) or not scenario:
                raise ValueError(f"Manifest item intent/scenario invalid for {locale}/{item_id}.")
            if item_id in intent_by_item:
                if intent_by_item[item_id] != intent or scenario_by_item[item_id] != scenario:
                    raise ValueError(f"Manifest cross-locale label mismatch for {item_id}.")
            else:
                intent_by_item[item_id] = intent
                scenario_by_item[item_id] = scenario

            repeat_count = item.get("repeat_count")
            extra_repeats = item.get("extra_repeats")
            expected_repeats = REPEATED_ITEM_COUNT if item_id == REPEATED_ITEM_ID else 1
            if (
                not _is_nonneg_int(repeat_count)
                or not _is_nonneg_int(extra_repeats)
                or repeat_count != expected_repeats
                or extra_repeats != expected_repeats - 1
            ):
                raise ValueError(f"Manifest repeat count mismatch for {locale}/{item_id}.")

            for rep_idx in range(repeat_count):
                expected_plan.append(
                    {
                        "plan_index": plan_index,
                        "language": locale,
                        "item_id": item_id,
                        "repeat_index": rep_idx,
                        "gold_intent": intent,
                        "scenario": scenario,
                    }
                )
                plan_index += 1

    if len(expected_plan) != EXPECTED_TOTAL_REQUESTS:
        raise ValueError("Manifest expected plan length is not 32.")
    return expected_plan


def _validate_attempt_row(
    row: Any,
    expected: dict[str, Any],
) -> dict[str, Any]:
    if not isinstance(row, dict):
        raise ValueError("Attempt row must be a JSON object.")
    if row.get("status") != "ok":
        raise ValueError("Attempt row status must be 'ok'.")
    if row.get("partition") != "train":
        raise ValueError("Attempt row partition must be 'train'.")
    if row.get("taxonomy_id") != TAXONOMY_ID_INTENTS_60:
        raise ValueError("Attempt row taxonomy_id mismatch.")
    if row.get("model") != "sarvam-prism":
        raise ValueError("Attempt row model mismatch.")
    if row.get("mode") not in (None, "prism_probe"):
        raise ValueError("Attempt row mode mismatch.")
    if row.get("dataset_manifest_file_sha256") != AUDITED_MANIFEST_FILE_SHA256:
        raise ValueError("Attempt row manifest file SHA-256 mismatch.")
    if row.get("dataset_manifest_sha256") != AUDITED_MANIFEST_CORE_SHA256:
        raise ValueError("Attempt row manifest core SHA-256 mismatch.")

    for key in ("plan_index", "language", "item_id", "repeat_index", "gold_intent"):
        if row.get(key) != expected[key]:
            raise ValueError(f"Attempt row {key} mismatch against manifest plan.")

    probs_raw = row.get("probabilities")
    if not isinstance(probs_raw, dict) or set(probs_raw.keys()) != _CANONICAL_INTENT_SET:
        raise ValueError("Probability vector keys do not match canonical 60 intents.")

    probs: dict[str, float] = {}
    for intent in _CANONICAL_INTENTS:
        val = probs_raw[intent]
        if not _is_finite_real(val):
            raise ValueError("Probability vector contains non-finite or bool value.")
        fval = float(val)
        if fval < 0.0 or fval > 1.0:
            raise ValueError("Probability value outside [0, 1].")
        probs[intent] = fval

    total_prob = math.fsum(probs.values())
    norm_residual = abs(total_prob - 1.0)
    if norm_residual > SUM_RESIDUAL_TOLERANCE:
        raise ValueError("Probability vector sum residual exceeds 1e-3.")

    max_prob = max(probs.values())
    winners = [intent for intent in _CANONICAL_INTENTS if probs[intent] == max_prob]
    if len(winners) != 1:
        raise ValueError("Probability vector must have a unique argmax.")
    argmax_intent = winners[0]

    stored_choice = row.get("choice")
    if stored_choice != argmax_intent:
        raise ValueError("Stored winner does not match probability argmax.")

    p_top_raw = row.get("p_top")
    if not _is_finite_real(p_top_raw):
        raise ValueError("Stored p_top must be a finite real number.")
    p_top = float(p_top_raw)
    if p_top < 0.0 or p_top > 1.0 or abs(p_top - max_prob) > 1e-9:
        raise ValueError("Stored p_top does not match max probability.")

    conf_raw = row.get("confidence")
    if not _is_finite_real(conf_raw):
        raise ValueError("Stored confidence must be a finite real number.")
    confidence = float(conf_raw)
    expected_confidence = (_INTENT_COUNT * p_top - 1.0) / (_INTENT_COUNT - 1)
    conf_discrepancy = abs(confidence - expected_confidence)
    if conf_discrepancy > CONFIDENCE_TOLERANCE:
        raise ValueError("Stored confidence does not match (60 * p_top - 1) / 59.")

    sum_residual_raw = row.get("sum_residual")
    if not _is_finite_real(sum_residual_raw) or float(sum_residual_raw) < 0.0:
        raise ValueError("Stored sum_residual must be finite and non-negative.")

    latency_raw = row.get("latency_s")
    if not _is_finite_real(latency_raw) or float(latency_raw) < 0.0:
        raise ValueError("Stored latency_s must be finite and non-negative.")

    input_tokens = row.get("input_tokens")
    output_tokens = row.get("output_tokens")
    if not _is_nonneg_int(input_tokens) or not _is_nonneg_int(output_tokens):
        raise ValueError("Stored token counts must be non-negative integers.")

    raw_response_sha256 = row.get("raw_response_sha256")
    if not _is_sha256_hex(raw_response_sha256):
        raise ValueError("Stored raw_response_sha256 must be 64 lowercase hex characters.")

    for hash_key in ("prompt_sha256", "option_order_sha256", "request_contract_sha256"):
        if not _is_sha256_hex(row.get(hash_key)):
            raise ValueError(f"Stored {hash_key} must be 64 lowercase hex characters.")

    return {
        "plan_index": expected["plan_index"],
        "language": expected["language"],
        "item_id": expected["item_id"],
        "repeat_index": expected["repeat_index"],
        "gold_intent": expected["gold_intent"],
        "scenario": expected["scenario"],
        "choice": stored_choice,
        "p_top": p_top,
        "confidence": confidence,
        "confidence_discrepancy": conf_discrepancy,
        "stored_sum_residual": float(sum_residual_raw),
        "normalized_sum_residual": norm_residual,
        "latency_s": float(latency_raw),
        "input_tokens": int(input_tokens),
        "output_tokens": int(output_tokens),
        "raw_response_sha256": raw_response_sha256,
        "probabilities": probs,
    }


def _rank_intents(probs: dict[str, float]) -> list[tuple[str, float]]:
    return sorted(probs.items(), key=lambda item: (-item[1], item[0]))


def _validate_pilot_payload(manifest_text: str, attempts_text: str) -> list[dict[str, Any]]:
    """Parse with strict duplicate-key/constant checks and validate full schema."""
    manifest = _strict_json_loads(manifest_text)
    expected_plan = _validate_manifest(manifest)

    lines = [line for line in attempts_text.splitlines() if line.strip() != ""]
    if len(lines) != EXPECTED_TOTAL_REQUESTS:
        raise ValueError(f"Expected {EXPECTED_TOTAL_REQUESTS} attempt rows, found {len(lines)}.")

    validated_rows: list[dict[str, Any]] = []
    for line, expected in zip(lines, expected_plan, strict=True):
        parsed = _strict_json_loads(line)
        validated_rows.append(_validate_attempt_row(parsed, expected))

    unique_keys = {
        (row["language"], row["item_id"]) for row in validated_rows if row["repeat_index"] == 0
    }
    if len(unique_keys) != EXPECTED_UNIQUE_PAIRS:
        raise ValueError("Unique language-item pair denominator is not 24.")
    if len(validated_rows) != EXPECTED_TOTAL_REQUESTS:
        raise ValueError("Total request denominator is not 32.")
    return validated_rows


def _build_verified_view(rows: list[dict[str, Any]]) -> dict[str, Any]:
    unique_rows = [row for row in rows if row["repeat_index"] == 0]
    unique_by_key = {(row["language"], row["item_id"]): row for row in unique_rows}

    # 1. Six matched items × 4 locales
    matched_items: list[dict[str, Any]] = []
    for item_id in EXPECTED_ITEM_ORDER:
        sample = unique_by_key[(EXPECTED_LOCALES[0], item_id)]
        per_locale: dict[str, dict[str, Any]] = {}
        winners: list[str] = []
        n_correct = 0
        for locale in EXPECTED_LOCALES:
            row = unique_by_key[(locale, item_id)]
            correct = row["choice"] == row["gold_intent"]
            if correct:
                n_correct += 1
            winners.append(row["choice"])
            per_locale[locale] = {
                "winner": row["choice"],
                "p_top": row["p_top"],
                "confidence": row["confidence"],
                "correct": correct,
            }
        matched_items.append(
            {
                "item_id": item_id,
                "gold_intent": sample["gold_intent"],
                "scenario": sample["scenario"],
                "per_locale": per_locale,
                "all_agree": len(set(winners)) == 1,
                "all_correct": n_correct == len(EXPECTED_LOCALES),
                "n_correct": n_correct,
                "unique_winners": list(dict.fromkeys(winners)),
            }
        )

    # 2. All errors on unique language-item pairs
    errors: list[dict[str, Any]] = []
    for row in unique_rows:
        if row["choice"] != row["gold_intent"]:
            ranked = _rank_intents(row["probabilities"])
            gold_rank = next(
                idx for idx, (intent, _) in enumerate(ranked, start=1) if intent == row["gold_intent"]
            )
            errors.append(
                {
                    "item_id": row["item_id"],
                    "locale": row["language"],
                    "gold_intent": row["gold_intent"],
                    "winner": row["choice"],
                    "p_top": row["p_top"],
                    "confidence": row["confidence"],
                    "gold_rank": gold_rank,
                    "gold_prob": row["probabilities"][row["gold_intent"]],
                }
            )

    # 3. Case highlights: 10533 and 15353
    def _case_highlight(item_id: str) -> dict[str, Any]:
        per_locale: dict[str, dict[str, Any]] = {}
        p_tops: list[float] = []
        runner_ups: list[str] = []
        sample = unique_by_key[(EXPECTED_LOCALES[0], item_id)]
        n_correct = 0
        for locale in EXPECTED_LOCALES:
            row = unique_by_key[(locale, item_id)]
            ranked = _rank_intents(row["probabilities"])
            gold_rank = next(
                idx for idx, (intent, _) in enumerate(ranked, start=1) if intent == row["gold_intent"]
            )
            runner_up, runner_up_prob = ranked[1]
            runner_ups.append(runner_up)
            p_tops.append(row["p_top"])
            correct = row["choice"] == row["gold_intent"]
            if correct:
                n_correct += 1
            per_locale[locale] = {
                "winner": row["choice"],
                "p_top": row["p_top"],
                "confidence": row["confidence"],
                "correct": correct,
                "gold_rank": gold_rank,
                "gold_prob": row["probabilities"][row["gold_intent"]],
                "runner_up": runner_up,
                "runner_up_prob": runner_up_prob,
                "margin_top2": row["p_top"] - runner_up_prob,
            }
        unique_runner_ups = list(dict.fromkeys(runner_ups))
        return {
            "item_id": item_id,
            "gold_intent": sample["gold_intent"],
            "scenario": sample["scenario"],
            "n_correct": n_correct,
            "n_errors": len(EXPECTED_LOCALES) - n_correct,
            "p_top_min": min(p_tops),
            "p_top_max": max(p_tops),
            "p_top_range": max(p_tops) - min(p_tops),
            "runner_up_consistent": len(unique_runner_ups) == 1,
            "runner_up_labels": unique_runner_ups,
            "per_locale": per_locale,
        }

    case_highlights = {
        "10533": _case_highlight("10533"),
        "15353": _case_highlight("15353"),
    }

    # 4. Fixed-threshold diagnostics on 24 unique language-item pairs ONLY
    threshold_diagnostics: list[dict[str, Any]] = []
    for threshold in FIXED_THRESHOLDS:
        accepted = 0
        accepted_errors = 0
        rejected_correct = 0
        rejected_errors = 0
        for row in unique_rows:
            is_correct = row["choice"] == row["gold_intent"]
            if row["p_top"] >= threshold:
                accepted += 1
                if not is_correct:
                    accepted_errors += 1
            else:
                if is_correct:
                    rejected_correct += 1
                else:
                    rejected_errors += 1
        threshold_diagnostics.append(
            {
                "threshold": threshold,
                "denominator": len(unique_rows),
                "accepted": accepted,
                "accepted_errors": accepted_errors,
                "rejected": len(unique_rows) - accepted,
                "rejected_correct": rejected_correct,
                "rejected_errors": rejected_errors,
                "diagnostic_only": True,
                "note": "Diagnostic only on 24 unique pairs — no threshold selected.",
            }
        )

    # 5. Strict denominator separation: unique 24 vs request-level 32
    def _denominator_stats(subset: list[dict[str, Any]]) -> dict[str, Any]:
        correct = sum(1 for row in subset if row["choice"] == row["gold_intent"])
        per_locale: dict[str, dict[str, Any]] = {}
        for locale in EXPECTED_LOCALES:
            loc_rows = [row for row in subset if row["language"] == locale]
            loc_correct = sum(1 for row in loc_rows if row["choice"] == row["gold_intent"])
            per_locale[locale] = {
                "correct": loc_correct,
                "total": len(loc_rows),
                "accuracy": loc_correct / len(loc_rows),
            }
        return {
            "correct": correct,
            "total": len(subset),
            "accuracy": correct / len(subset),
            "per_locale": per_locale,
        }

    denominators = {
        "unique_pairs": {
            **_denominator_stats(unique_rows),
            "repeats_excluded": True,
            "note": "Extra repeats (repeat_index > 0) explicitly excluded from unique-pair metrics.",
        },
        "all_requests": {
            **_denominator_stats(rows),
            "repeats_included": True,
            "note": "Includes 2 extra repeatability calls of item 11977 per locale (32 total requests).",
        },
    }

    # 6. Repeatability on 11977×3 and client latency / token usage (32 calls)
    rep_per_locale: dict[str, dict[str, Any]] = {}
    max_dp_overall = 0.0
    max_tvd_overall = 0.0
    all_winners_stable = True
    all_within_tol = True
    for locale in EXPECTED_LOCALES:
        group = [
            row
            for row in rows
            if row["language"] == locale and row["item_id"] == REPEATED_ITEM_ID
        ]
        winners = [row["choice"] for row in group]
        winner_stable = len(set(winners)) == 1
        max_dp = 0.0
        max_tvd = 0.0
        for i in range(len(group)):
            for j in range(i + 1, len(group)):
                dp = abs(group[i]["p_top"] - group[j]["p_top"])
                tvd = 0.5 * math.fsum(
                    abs(group[i]["probabilities"][k] - group[j]["probabilities"][k])
                    for k in _CANONICAL_INTENTS
                )
                if dp > max_dp:
                    max_dp = dp
                if tvd > max_tvd:
                    max_tvd = tvd
        within_tol = max_dp < REPEATABILITY_TOLERANCE and max_tvd < REPEATABILITY_TOLERANCE
        hashes = [row["raw_response_sha256"] for row in group]
        unique_hash_count = len(set(hashes))
        max_dp_overall = max(max_dp_overall, max_dp)
        max_tvd_overall = max(max_tvd_overall, max_tvd)
        all_winners_stable = all_winners_stable and winner_stable
        all_within_tol = all_within_tol and within_tol
        rep_per_locale[locale] = {
            "n_repeats": len(group),
            "winner_stable": winner_stable,
            "winner": winners[0],
            "max_abs_delta_p_top": max_dp,
            "max_tvd": max_tvd,
            "within_0_02": within_tol,
            "matching_recorded_hashes": unique_hash_count == 1,
            "unique_recorded_hash_count": unique_hash_count,
            "hash_note": "Matching recorded hashes, not verified wire bytes.",
        }

    repeatability = {
        "item_id": REPEATED_ITEM_ID,
        "repeats_per_locale": REPEATED_ITEM_COUNT,
        "tolerance": REPEATABILITY_TOLERANCE,
        "all_winners_stable": all_winners_stable,
        "all_within_0_02": all_within_tol,
        "overall_max_abs_delta_p_top": max_dp_overall,
        "overall_max_tvd": max_tvd_overall,
        "per_locale": rep_per_locale,
        "verification_note": "Matching recorded hashes, not verified wire bytes.",
    }

    latencies = [row["latency_s"] for row in rows]
    latency_stats = {
        "n_calls": len(latencies),
        "min_s": min(latencies),
        "median_s": statistics.median(latencies),
        "mean_s": statistics.fmean(latencies),
        "p95_s": _linear_percentile(latencies, 0.95),
        "max_s": max(latencies),
        "p95_method": "linear interpolation at 0.95 * (n - 1)",
        "claim_boundary": "Client-observed sequential latency; no SLA or concurrency claim.",
    }

    tokens_per_locale: dict[str, dict[str, int]] = {}
    for locale in EXPECTED_LOCALES:
        loc_rows = [row for row in rows if row["language"] == locale]
        tokens_per_locale[locale] = {
            "n_calls": len(loc_rows),
            "input_tokens": sum(row["input_tokens"] for row in loc_rows),
            "output_tokens": sum(row["output_tokens"] for row in loc_rows),
        }
    token_stats = {
        "n_calls": len(rows),
        "total_input_tokens": sum(row["input_tokens"] for row in rows),
        "total_output_tokens": sum(row["output_tokens"] for row in rows),
        "per_locale": tokens_per_locale,
    }

    # 7. CP17-V audit status & explicit limitations (ONLY attached after integrity verification)
    max_recorded_wire_residual = max(row["stored_sum_residual"] for row in rows)
    max_normalized_residual = max(row["normalized_sum_residual"] for row in rows)
    max_conf_discrepancy = max(row["confidence_discrepancy"] for row in rows)

    audit_status = {
        "overall": "PASS_WITH_LIMITATIONS",
        "H1_H2": "BLOCKED",
        "M1_M4_L1_L2": "PASS_WITH_LIMITATIONS",
        "APPROVED_PLAN_SHA256": None,
        "certified": False,
        "automated_routing_enabled": False,
        "live_requests_allowed": False,
        "hash_trust_model": "Unsigned local SHA-256 digests do NOT authenticate provider origin.",
        "wire_sum_limitation": (
            "Original pre-normalization wire sums cannot be reconstructed from normalized vectors alone."
        ),
        "recorded_max_wire_sum_residual": max_recorded_wire_residual,
        "recomputed_max_normalized_sum_residual": max_normalized_residual,
        "max_confidence_discrepancy": max_conf_discrepancy,
        "limitations": [
            "Exploratory MASSIVE 1.1 train sample (6 matched items × 4 locales = 24 unique pairs; 32 requests): no certification.",
            "H1/H2 remain BLOCKED; M1-M4/L1-L2 are PASS_WITH_LIMITATIONS; APPROVED_PLAN_SHA256 is None.",
            "Unsigned local SHA-256 digests do NOT authenticate provider origin.",
            "Original pre-normalization wire sums cannot be reconstructed from normalized vectors alone "
            f"(recorded wire max residual = {max_recorded_wire_residual:.3e} vs normalized residual = {max_normalized_residual:.1f}).",
            "Repeatability compares matching recorded hashes, not verified wire bytes.",
            "Threshold diagnostics are descriptive only on 24 unique pairs; no threshold is selected.",
            "No automated routing, no live API requests, and no SLA or concurrency claim.",
        ],
    }

    return {
        "available": True,
        "banner": CACHED_PILOT_BANNER,
        "integrity_status": "VERIFIED_AUDITED_DIGEST",
        "error_message": None,
        "integrity": {
            "verified": True,
            "status": "VERIFIED_AUDITED_DIGEST",
            "attempts_sha256_match": True,
            "manifest_file_sha256_match": True,
            "manifest_core_sha256_match": True,
            "attempts_jsonl_sha256": AUDITED_ATTEMPTS_JSONL_SHA256,
            "manifest_file_sha256": AUDITED_MANIFEST_FILE_SHA256,
            "manifest_core_sha256": AUDITED_MANIFEST_CORE_SHA256,
            "trust_disclosure": "Unsigned local SHA-256 digests do NOT authenticate provider origin.",
        },
        "matched_items": matched_items,
        "errors": errors,
        "case_highlights": case_highlights,
        "threshold_diagnostics": threshold_diagnostics,
        "threshold_selected": False,
        "denominators": denominators,
        "repeatability": repeatability,
        "latency_stats": latency_stats,
        "token_stats": token_stats,
        "audit_status": audit_status,
    }


def load_cached_pilot_view(
    *,
    attempts_path: Path | str | None = None,
    manifest_path: Path | str | None = None,
) -> dict[str, Any]:
    """Load and fail-closed verify the cached exploratory Prism pilot dataset."""
    att_p = _DEFAULT_ATTEMPTS_PATH if attempts_path is None else Path(attempts_path)
    man_p = _DEFAULT_MANIFEST_PATH if manifest_path is None else Path(manifest_path)

    if not man_p.is_file():
        return _fail_closed(
            "MISSING",
            "Required cached pilot manifest file (results/pilot_train_manifest.json) is missing. "
            "No pilot metrics or audit badges are displayed.",
            unavailable_reason="MANIFEST_MISSING",
        )

    if not att_p.is_file():
        return _fail_closed(
            "MISSING",
            "Private pilot evidence file (results/pilot_attempts.jsonl) is intentionally excluded "
            "from this public checkout to protect provider request IDs and raw utterances. "
            "No pilot metrics or audit badges are displayed.",
            unavailable_reason="PRIVATE_EVIDENCE_NOT_INCLUDED",
        )

    try:
        att_size = att_p.stat().st_size
        man_size = man_p.stat().st_size
        if att_size > MAX_FILE_BYTES or man_size > MAX_FILE_BYTES:
            return _fail_closed(
                "VALIDATION_FAILED",
                "Cached pilot file exceeds maximum allowed size. No metrics or audit status loaded.",
                unavailable_reason="MALFORMED_OR_INVALID",
            )
        att_bytes = att_p.read_bytes()
        man_bytes = man_p.read_bytes()
    except OSError:
        return _fail_closed(
            "MISSING",
            "Cached pilot file(s) could not be read. No metrics or audit status loaded.",
            unavailable_reason=(
                "PRIVATE_EVIDENCE_NOT_INCLUDED" if man_p.is_file() else "MANIFEST_MISSING"
            ),
        )

    att_sha = hashlib.sha256(att_bytes).hexdigest()
    man_sha = hashlib.sha256(man_bytes).hexdigest()
    att_match = att_sha == AUDITED_ATTEMPTS_JSONL_SHA256
    man_match = man_sha == AUDITED_MANIFEST_FILE_SHA256

    if not att_match or not man_match:
        return _fail_closed(
            "DIGEST_MISMATCH",
            "Cached pilot file SHA-256 does not match the audited CP17-V digest. "
            "Fail-closed: no metrics or CP17-V audit status attached.",
            unavailable_reason="TAMPERED_OR_MODIFIED",
            attempts_sha256_match=att_match,
            manifest_file_sha256_match=man_match,
        )

    try:
        man_text = man_bytes.decode("utf-8")
        att_text = att_bytes.decode("utf-8")
        manifest_obj = _strict_json_loads(man_text)
        manifest_core_match = (
            isinstance(manifest_obj, dict)
            and manifest_obj.get("manifest_sha256") == AUDITED_MANIFEST_CORE_SHA256
        )
        validated_rows = _validate_pilot_payload(man_text, att_text)
    except (UnicodeDecodeError, ValueError) as exc:
        return _fail_closed(
            "VALIDATION_FAILED",
            f"Cached pilot schema/probability validation failed: {exc}",
            unavailable_reason="MALFORMED_OR_INVALID",
            attempts_sha256_match=att_match,
            manifest_file_sha256_match=man_match,
            manifest_core_sha256_match=locals().get("manifest_core_match", False),
        )

    return _build_verified_view(validated_rows)
