#!/usr/bin/env python3
"""ConformaIndic controlled API pilot (Approved Diff B + CP17-R1/R2/R3 Hardening).

Hard caps: 48 cumulative outbound attempts (including 1 historical Day 1 smoke call),
5 hackathon credits historical ceiling (ceiling != live execution permission).
Token Factory phase is STRUCK and completely excluded.

Verified against POST /v2/systemone (`sarvam-prism`) with canonical 60-intent
Amazon MASSIVE 1.1 taxonomy criteria aligned with `src/conformaindic/data/taxonomy.py`.

Billing unit separation:
- Observed hackathon-credit debits (`credits_consumed`, exact 2dp dashboard balance)
  and INR token estimates (`estimated_inr_excl_gst`, documented ₹4 / 1M input tokens)
  are tracked strictly separately and are NEVER compared or equated unless a verified
  conversion factor exists.

Enforcement distinction:
- Request caps (e.g. `--probe` hard cap = 1, `--batch-max-new-attempts`, cumulative 48)
  are HARD ENFORCED pre-send against the persistent locked ledger + anchor sidecar.
- Post-request credit balance checks are DETECTION-ONLY and CANNOT guarantee a
  monetary ceiling was not breached mid-request or by external account activity.

Usage:
  python3 src/pilot.py --init-ledger
  python3 src/pilot.py --probe --balance-before 100.00 --dry-run
  python3 src/pilot.py --balance-before 100.00 --batch-max-new-attempts 8 --dry-run
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sys
import time
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

import httpx

# Ensure `src/` is importable when executed directly as `python3 src/pilot.py`.
_SRC_DIR = Path(__file__).resolve().parent
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from conformaindic.data.taxonomy import (
    MASSIVE_60_INTENT_CRITERIA,
    MASSIVE_60_INTENTS,
    TAXONOMY_ID_INTENTS_60,
    get_taxonomy_sha256,
)
from conformaindic.execution_lock import (
    ACCOUNT_LOCK_TRUST_BOUNDARY_NOTE,
    DEFAULT_ACCOUNT_LOCK_PATH,
    AccountExecutionLock,
    AccountExecutionLockError,
)
from conformaindic.prism_client import (
    DEFAULT_HISTORICAL_CALLS,
    DEFAULT_MODEL,
    HARD_MAX_CALLS,
    LOCAL_LEDGER_TRUST_BOUNDARY_NOTE,
    MAX_BOUNDED_RETRIES,
    BudgetCapError,
    BudgetLedgerError,
    BudgetLedgerLockError,
    PersistentBudgetLedger,
    PrismAPIError,
    PrismAuthError,
    PrismClientError,
    PrismLiveBlockedError,
    PrismQuotaError,
    PrismSecurityError,
    SarvamPrismClient,
    build_choice_request,
    canonical_sha256,
    compute_request_hashes,
    scrub_secret_value,
)
from conformaindic.validation import PrismValidationError

MAX_CALLS = HARD_MAX_CALLS  # 48 cumulative outbound attempts (1 Day 1 + 32 pilot + 15 reserve)
MAX_CREDITS = 5  # Historical ceiling (hackathon credits; INR equivalence unresolved)
MAX_CREDITS_DECIMAL = Decimal("5.00")
DEFAULT_ALREADY_USED_CALLS = DEFAULT_HISTORICAL_CALLS  # 1 Day 1 live smoke call
PRIMARY_LANGUAGES: tuple[str, ...] = ("kn-IN", "ta-IN", "hi-IN", "en-US")
PRIMARY_PER_LANG = 6
REPEATED_ITEMS_PER_LANG = 1
EXTRA_REPEATS_PER_ITEM = 2  # 24 primary + 8 repeat = 32 planned calls
PLANNED_PILOT_CALLS = len(PRIMARY_LANGUAGES) * (
    PRIMARY_PER_LANG + REPEATED_ITEMS_PER_LANG * EXTRA_REPEATS_PER_ITEM
)  # 32
RESERVE_CALLS = MAX_CALLS - DEFAULT_ALREADY_USED_CALLS - PLANNED_PILOT_CALLS  # 15
DEFAULT_CHECKPOINT_BATCH_SIZE = 8

API_URL = "https://api.sarvam.ai/v2/systemone"
MODEL = DEFAULT_MODEL
QUESTION_ID = "intent"
TAXONOMY_ID = TAXONOMY_ID_INTENTS_60
INSTRUCTIONS = "Classify the user utterance into the single best matching assistant intent."
TOKEN_FACTORY_PHASE = "STRUCK"
CHECKPOINT_SCHEMA_VERSION = "pilot-checkpoint-v1"
PROBE_RECEIPT_SCHEMA_VERSION = "pilot-probe-receipt-v1"
HASH_TRUST_MODEL = "unsigned_local_sha256_not_provider_authenticated"
HASH_SCOPE_NOTE = "matching recorded hashes, not verified wire bytes"
RESIDUAL_NOTE = "Original pre-normalization wire sums cannot be reconstructed from normalized vectors alone."
CLOSURE_NOTE = "Use pilot_checkpoint.json for final aggregate billing closure; do not infer closure from a session report."
VERIFICATION_SCOPE_NOTE = (
    "Checks canonical 60-intent taxonomy membership, manifest plan membership, and local recorded "
    "observation chain only; does not authenticate provider origin or wire bytes."
)

CEILING_POLICY_NOTE = (
    "Historical ceiling (48 cumulative calls / 5 hackathon credits) != live execution permission. "
    "INR token estimates and hackathon credits are tracked separately and are NOT compared or equated "
    "unless a verified conversion factor exists."
)
DETECTION_ONLY_BUDGET_NOTE = (
    "ENFORCEMENT DISTINCTION: Request count caps are HARD ENFORCED pre-send against the locked "
    "persistent ledger + anchor sidecar. Post-request credit balance checks are DETECTION-ONLY "
    "and CANNOT guarantee a monetary ceiling was not breached mid-request or by external account activity."
)
SUB_RESOLUTION_DEBIT_NOTE = (
    "A 0.00 credit debit is sub-resolution only and NEVER establishes an INR-to-credit conversion rate."
)
PROBE_PURPOSE_NOTE = (
    "Single-call connectivity, response-schema, and billing-observation smoke probe only. "
    "Does NOT launch the 32-call pilot and NEVER establishes an INR-to-credit conversion rate."
)

BALANCE_2DP_RE = re.compile(r"^\d+\.\d{2}$")
BALANCE_NUMERIC_RE = re.compile(r"^\d+(?:\.\d+)?$")

_REPO_ROOT = _SRC_DIR.parent
DEFAULT_MANIFEST_PATH = _REPO_ROOT / "results" / "pilot_train_manifest.json"
DEFAULT_MASSIVE_DATA_DIR = _REPO_ROOT / "data" / "massive-1.1" / "1.1"
DEFAULT_LOG_PATH = _REPO_ROOT / "results" / "pilot_attempts.jsonl"
DEFAULT_REPORT_PATH = _REPO_ROOT / "results" / "pilot-report.json"
DEFAULT_LEDGER_PATH = _REPO_ROOT / "results" / "pilot_budget_ledger.json"
DEFAULT_PROBE_RECEIPT_PATH = _REPO_ROOT / "results" / "pilot_probe_receipt.json"
DEFAULT_CHECKPOINT_PATH = _REPO_ROOT / "results" / "pilot_checkpoint.json"

# Legacy qualitative SMOKE scaffold preserved strictly for backward-compatible unit tests
# and dry-run fallback when no manifest is supplied. NEVER permitted for live execution.
SMOKE = {
    "en": [
        "I want to change my delivery address",
        "Where is my refund?",
        "Book a cab to the airport tomorrow",
        "Turn off the bedroom lights",
        "What is the weather in Bengaluru today?",
    ],
    "kn": [
        "ನನ್ನ ಡೆಲಿವರಿ ವಿಳಾಸವನ್ನು ಬದಲಾಯಿಸಬೇಕು",
        "ನನ್ನ ಹಣ ಮರಳಿ ಎಲ್ಲಿ?",
        "ನಾಳೆ ವಿಮಾನ ನಿಲ್ದಾಣಕ್ಕೆ ಕ್ಯಾಬ್ ಬುಕ್ ಮಾಡಿ",
        "ಮಲಗುವ ಕೋಣೆಯ ದೀಪಗಳನ್ನು ಆಫ್ ಮಾಡಿ",
        "ಇಂದು ಬೆಂಗಳೂರಿನಲ್ಲಿ ಹವಾಮಾನ ಹೇಗಿದೆ?",
    ],
    "ta": [
        "என் டெலிவரி முகவரியை மாற்ற வேண்டும்",
        "என் பணம் திரும்ப எங்கே?",
        "நாளை விமான நிலையத்திற்கு கேப் பதிவு செய்",
        "படுக்கையறை விளக்குகளை அணை",
        "இன்று பெங்களூரில் வானிலை எப்படி?",
    ],
    "hi": [
        "मुझे अपना डिलीवरी पता बदलना है",
        "मेरा रिफंड कहाँ है?",
        "कल हवाई अड्डे के लिए कैब बुक करो",
        "बेडरूम की लाइट बंद करो",
        "आज बेंगलुरु में मौसम कैसा है?",
    ],
}

# Exact 60 Amazon MASSIVE 1.1 intents and canonical criteria text aligned with taxonomy.py.
INTENTS: list[str] = list(MASSIVE_60_INTENTS)
CRITERIA: dict[str, str] = dict(MASSIVE_60_INTENT_CRITERIA)


@dataclass(frozen=True)
class PilotPlanItem:
    """Single planned pilot request item (primary or repeatability repeat)."""

    language: str
    item_id: str
    utterance: str | None
    repeat_index: int
    gold_intent: str | None = None
    partition: str = "train"


def _is_finite_real(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def build_payload(utterance: str) -> dict[str, Any]:
    """Build a verified POST /v2/systemone choice request using canonical 60-intent criteria."""
    return build_choice_request(
        utterance,
        question_id=QUESTION_ID,
        criteria=CRITERIA,
        instructions=INSTRUCTIONS,
        model=MODEL,
    )


def parse_probabilities(resp: dict[str, Any]) -> dict[str, float]:
    """Validate a POST /v2/systemone response and return the full {option_id: probability} map."""
    if not isinstance(resp, dict):
        raise ValueError("Response must be a JSON object.")
    if resp.get("model") != MODEL:
        raise ValueError(f"Unexpected model {resp.get('model')!r}; expected {MODEL!r}.")

    answers = resp.get("answers")
    if not isinstance(answers, dict) or QUESTION_ID not in answers:
        raise ValueError(f"Response missing answers[{QUESTION_ID!r}].")

    ans = answers[QUESTION_ID]
    if not isinstance(ans, dict) or ans.get("type") != "choice":
        raise ValueError(f"answers[{QUESTION_ID!r}] must be a choice object.")

    probs = ans.get("probabilities")
    if not isinstance(probs, dict) or not probs:
        raise ValueError("choice answer missing non-empty probabilities map.")

    parsed: dict[str, float] = {}
    for opt_id, val in probs.items():
        if not isinstance(opt_id, str):
            raise ValueError("Probability option ID must be a string.")
        if not _is_finite_real(val):
            raise ValueError(f"Probability for {opt_id!r} must be a finite number (not bool).")
        parsed[opt_id] = float(val)

    choice = ans.get("choice")
    if not isinstance(choice, str) or choice not in parsed:
        raise ValueError(f"choice winner {choice!r} is missing from probabilities.")
    max_prob = max(parsed.values())
    if parsed[choice] + 1e-9 < max_prob:
        raise ValueError(
            f"choice winner {choice!r} ({parsed[choice]}) does not match max probability ({max_prob})."
        )

    confidence = ans.get("confidence")
    if not _is_finite_real(confidence) or not (0.0 <= float(confidence) <= 1.0):
        raise ValueError("choice answer confidence must be a finite number in [0, 1].")

    usage = resp.get("usage")
    if not isinstance(usage, dict):
        raise ValueError("Response missing usage object.")
    input_tokens = usage.get("input_tokens")
    output_tokens = usage.get("output_tokens")
    if not _is_strict_int(input_tokens) or input_tokens <= 0:
        raise ValueError("usage.input_tokens must be a positive integer.")
    if not _is_strict_int(output_tokens) or output_tokens != 0:
        raise ValueError("usage.output_tokens must be integer 0 for sarvam-prism.")

    return parsed


def check_vector(probs: dict[str, Any]) -> list[str]:
    """Validate full 60-option probability vector integrity."""
    problems: list[str] = []
    if not isinstance(probs, dict):
        return ["probabilities must be a mapping"]
    if set(probs) != set(INTENTS):
        problems.append(f"option set mismatch: got {len(probs)} options")
    vals = list(probs.values())
    if any(not _is_finite_real(v) for v in vals):
        problems.append("probability non-numeric, bool, or non-finite")
        return problems
    fvals = [float(v) for v in vals]
    if any(v < 0.0 or v > 1.0 for v in fvals):
        problems.append("probability out of [0,1] or NaN")
    total = math.fsum(fvals)
    if abs(total - 1.0) > 1e-3:
        problems.append(f"probabilities sum to {total:.6f}")
    return problems


def validate_balance_2dp(raw: str, *, field_name: str = "balance") -> Decimal:
    """Strictly require an exact two-decimal-place non-negative balance string (e.g. '100.00')."""
    if not isinstance(raw, str):
        raise ValueError(f"{field_name} must be a string with exact 2 decimal places (e.g. '100.00').")
    cleaned = raw.strip()
    if not BALANCE_2DP_RE.fullmatch(cleaned):
        raise ValueError(
            f"{field_name}={raw!r} must have exact 2 decimal places matching ^\\d+\\.\\d{{2}}$ "
            "(integer readings like '100' cause sub-resolution accounting failures)."
        )
    return Decimal(cleaned)


def compute_credit_delta(
    balance_before: str,
    balance_after: str,
    *,
    max_credits: Decimal = MAX_CREDITS_DECIMAL,
) -> dict[str, Any]:
    """Validate matching 2dp dashboard balances and credit ceiling without comparing INR to credits."""
    before_dec = validate_balance_2dp(balance_before, field_name="balance_before")
    after_dec = validate_balance_2dp(balance_after, field_name="balance_after")
    consumed = before_dec - after_dec
    if consumed < Decimal("0.00"):
        raise ValueError(
            f"Indeterminate/invalid balance delta: balance_after ({after_dec:.2f}) exceeds "
            f"balance_before ({before_dec:.2f}). Refusing accounting."
        )
    if consumed > max_credits:
        raise BudgetCapError(
            f"Credits consumed ({consumed:.2f}) exceed ceiling ({max_credits:.2f} hackathon credits). "
            "Note: post-request credit checks are detection-only."
        )
    is_sub_resolution = consumed == Decimal("0.00")
    return {
        "balance_before": f"{before_dec:.2f}",
        "balance_after": f"{after_dec:.2f}",
        "credits_consumed": f"{consumed:.2f}",
        "max_credits_ceiling": f"{max_credits:.2f}",
        "unit": "hackathon_credits",
        "sub_resolution_debit": is_sub_resolution,
        "inr_credit_equivalence_verified": False,
        "credit_check_enforcement": "detection_only_post_request",
        "sub_resolution_note": SUB_RESOLUTION_DEBIT_NOTE if is_sub_resolution else None,
        "accounting_note": (
            "Hackathon credits are tracked strictly separately from INR token estimates; "
            "INR and hackathon credits are NEVER compared or equated unless a verified conversion factor exists."
        ),
    }


def compute_pilot_contract_hashes(
    *,
    model: str = MODEL,
    question_id: str = QUESTION_ID,
    instructions: str = INSTRUCTIONS,
    criteria: Mapping[str, str] = CRITERIA,
    option_order: Sequence[str] = INTENTS,
) -> dict[str, str]:
    """Compute all canonical SHA-256 hashes for prompt, taxonomy criteria, model, and option order."""
    hashes = compute_request_hashes(
        model=model,
        question_id=question_id,
        instructions=instructions,
        criteria=criteria,
        option_order=option_order,
    )
    out = hashes.to_dict()
    out["taxonomy_id"] = TAXONOMY_ID
    out["taxonomy_sha256"] = get_taxonomy_sha256(TAXONOMY_ID)
    return out


def compute_request_key(
    *,
    item_id: str,
    language: str,
    repeat_index: int,
    model: str,
    prompt_hash: str,
    option_order_hash: str,
) -> str:
    """Compute deterministic SHA-256 deduplication key for a pilot request."""
    return canonical_sha256(
        {
            "item_id": str(item_id),
            "language": str(language),
            "repeat_index": int(repeat_index),
            "model": str(model),
            "prompt_hash": str(prompt_hash),
            "option_order_hash": str(option_order_hash),
        }
    )


def append_jsonl_record(path: Path, record: Mapping[str, Any]) -> None:
    """Append one canonical JSONL record with explicit flush() + os.fsync() for crash safety."""
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n"
    with path.open("a", encoding="utf-8") as fh:
        fh.write(line)
        fh.flush()
        os.fsync(fh.fileno())


def load_completed_request_keys(path: Path) -> set[str]:
    """Load already-completed (`status == 'ok'`) request keys from append-only JSONL.

    Fails closed on corrupted JSONL lines so partial corruption cannot silently cause
    duplicate spend or lost records.
    """
    if not path.is_file():
        return set()
    completed: set[str] = set()
    with path.open("r", encoding="utf-8") as fh:
        for lineno, raw_line in enumerate(fh, 1):
            stripped = raw_line.strip()
            if not stripped:
                continue
            try:
                row = json.loads(stripped)
            except ValueError as exc:
                raise ValueError(
                    f"Corrupted JSONL record at {path}:{lineno} (fail-closed): {exc}"
                ) from None
            if not isinstance(row, dict):
                raise ValueError(f"JSONL line {path}:{lineno} must be a JSON object.")
            if row.get("status") == "ok" and isinstance(row.get("request_key"), str):
                completed.add(row["request_key"])
    return completed


def _is_valid_sha256_hex(value: Any) -> bool:
    return isinstance(value, str) and bool(re.fullmatch(r"[0-9a-f]{64}", value))


def _resolve_massive_utterances(
    massive_data_dir: Path,
    locales: Sequence[str],
) -> dict[str, dict[str, dict[str, Any]]]:
    """Load local MASSIVE 1.1 aligned records to hydrate an utterance-free train manifest."""
    from conformaindic.data.massive import _load_aligned_primary_rows

    if not massive_data_dir.exists():
        raise FileNotFoundError(
            f"Utterance-free pilot manifest requires local MASSIVE 1.1 dataset at {massive_data_dir} "
            "(or a manifest containing inline utterances)."
        )
    return _load_aligned_primary_rows(massive_data_dir, tuple(locales))


def load_pilot_manifest(
    path: Path,
    *,
    require_utterances: bool = False,
    massive_data_dir: Path | None = None,
) -> tuple[list[PilotPlanItem], str, dict[str, Any]]:
    """Load and strictly validate a clean MASSIVE `train` pilot manifest (24 primary + 8 repeats = 32)."""
    manifest_path = Path(path)
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Pilot manifest not found: {manifest_path}")
    raw_bytes = manifest_path.read_bytes()
    file_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    manifest = json.loads(raw_bytes.decode("utf-8"))
    if not isinstance(manifest, dict):
        raise ValueError("Pilot manifest must be a JSON object.")

    clean_pool = manifest.get("clean_train_pool")
    clean_pool_verified = isinstance(clean_pool, dict) and (
        clean_pool.get("disjoint_from_raw_dev_test_verified") is True
    )
    direct_verified = manifest.get("disjoint_from_dev_test_strict") is True
    if not (clean_pool_verified or direct_verified):
        raise ValueError(
            "Pilot manifest must assert clean train disjointness from raw dev ∪ test "
            "(clean_train_pool.disjoint_from_raw_dev_test_verified=true or "
            "disjoint_from_dev_test_strict=true)."
        )

    embedded_sha = manifest.get("manifest_sha256")
    if embedded_sha is not None and not _is_valid_sha256_hex(embedded_sha):
        raise ValueError(f"Invalid manifest_sha256 in pilot manifest: {embedded_sha!r}.")
    dataset_manifest_sha256 = embedded_sha if isinstance(embedded_sha, str) else file_sha256

    call_budget = manifest.get("call_budget")
    if isinstance(call_budget, dict):
        if call_budget.get("max_cumulative_calls") not in (None, MAX_CALLS):
            raise ValueError(
                f"Manifest max_cumulative_calls={call_budget.get('max_cumulative_calls')!r} != {MAX_CALLS}."
            )
        if call_budget.get("planned_total_calls") not in (None, PLANNED_PILOT_CALLS):
            raise ValueError(
                f"Manifest planned_total_calls={call_budget.get('planned_total_calls')!r} != {PLANNED_PILOT_CALLS}."
            )

    items_by_lang = manifest.get("items_by_language")
    if not isinstance(items_by_lang, dict):
        raise ValueError("Pilot manifest missing 'items_by_language' object.")
    if set(items_by_lang.keys()) != set(PRIMARY_LANGUAGES):
        raise ValueError(
            f"Pilot manifest languages {sorted(items_by_lang.keys())} must match "
            f"exact primary languages {list(PRIMARY_LANGUAGES)}."
        )

    needs_hydration = any(
        not isinstance(item, dict) or not isinstance(item.get("utt"), str) or not item["utt"].strip()
        for lang in PRIMARY_LANGUAGES
        if isinstance(items_by_lang.get(lang), list)
        for item in items_by_lang[lang]
    )
    hydrated_rows: dict[str, dict[str, dict[str, Any]]] | None = None
    if require_utterances and needs_hydration:
        data_root = massive_data_dir if massive_data_dir is not None else DEFAULT_MASSIVE_DATA_DIR
        hydrated_rows = _resolve_massive_utterances(data_root, PRIMARY_LANGUAGES)

    plan: list[PilotPlanItem] = []
    seen_lang_ids: set[tuple[str, str]] = set()
    intent_set = set(INTENTS)

    for lang in PRIMARY_LANGUAGES:
        items = items_by_lang[lang]
        if not isinstance(items, list) or len(items) != PRIMARY_PER_LANG:
            raise ValueError(
                f"Expected exactly {PRIMARY_PER_LANG} clean train items for {lang}; "
                f"got {len(items) if isinstance(items, list) else type(items).__name__}."
            )
        for idx, item in enumerate(items):
            if not isinstance(item, dict):
                raise ValueError(f"Manifest item {lang}[{idx}] must be an object.")
            if item.get("partition") != "train":
                raise ValueError(
                    f"Non-train item rejected in pilot manifest: {lang} id={item.get('id')!r} "
                    f"partition={item.get('partition')!r}."
                )
            item_id = str(item.get("id", "")).strip()
            if not item_id:
                raise ValueError(f"Missing item id in manifest item {lang}[{idx}].")
            if (lang, item_id) in seen_lang_ids:
                raise ValueError(f"Duplicate item ({lang}, {item_id}) in pilot manifest.")
            seen_lang_ids.add((lang, item_id))
            gold_intent = item.get("intent")
            if gold_intent is not None and gold_intent not in intent_set:
                raise ValueError(f"Unknown intent {gold_intent!r} in manifest item {lang}/{item_id}.")

            raw_utt = item.get("utt")
            if isinstance(raw_utt, str) and raw_utt.strip():
                utt: str | None = raw_utt
            elif hydrated_rows is not None:
                row = hydrated_rows[lang].get(item_id)
                if row is None or row.get("partition") != "train":
                    raise ValueError(
                        f"Manifest item {lang}/{item_id} missing or non-train in local MASSIVE data."
                    )
                if gold_intent is not None and row.get("intent") != gold_intent:
                    raise ValueError(
                        f"Manifest intent mismatch for {lang}/{item_id}: "
                        f"manifest={gold_intent!r} vs dataset={row.get('intent')!r}."
                    )
                utt = str(row["utt"])
            elif require_utterances:
                raise ValueError(f"Missing utterance text for manifest item {lang}/{item_id}.")
            else:
                utt = None

            extra_repeats = item.get("extra_repeats")
            if extra_repeats is None:
                extra_repeats = EXTRA_REPEATS_PER_ITEM if idx < REPEATED_ITEMS_PER_LANG else 0
            if not _is_strict_int(extra_repeats) or extra_repeats < 0:
                raise ValueError(f"Invalid extra_repeats={extra_repeats!r} on {lang}/{item_id}.")

            plan.append(
                PilotPlanItem(
                    language=lang,
                    item_id=item_id,
                    utterance=utt,
                    repeat_index=0,
                    gold_intent=gold_intent,
                    partition="train",
                )
            )
            for rep in range(1, extra_repeats + 1):
                plan.append(
                    PilotPlanItem(
                        language=lang,
                        item_id=item_id,
                        utterance=utt,
                        repeat_index=rep,
                        gold_intent=gold_intent,
                        partition="train",
                    )
                )

    if len(plan) != PLANNED_PILOT_CALLS:
        raise ValueError(f"Expected {PLANNED_PILOT_CALLS} planned calls, built {len(plan)}.")

    manifest_meta = dict(manifest)
    manifest_meta["_file_sha256"] = file_sha256
    return plan, dataset_manifest_sha256, manifest_meta


def _build_dry_run_fallback_plan() -> list[PilotPlanItem]:
    """Dry-run-only fallback when no manifest file exists (never allowed for live execution)."""
    plan: list[PilotPlanItem] = []
    for lang, utts in SMOKE.items():
        for i, u in enumerate(utts):
            item_id = f"smoke-{lang}-{i}"
            plan.append(PilotPlanItem(language=lang, item_id=item_id, utterance=u, repeat_index=0, partition="smoke"))
            if i < 2:
                plan.append(PilotPlanItem(language=lang, item_id=item_id, utterance=u, repeat_index=1, partition="smoke"))
                plan.append(PilotPlanItem(language=lang, item_id=item_id, utterance=u, repeat_index=2, partition="smoke"))
    return plan


def call_api(key: str, utterance: str):
    """Legacy low-level single-call helper (prefer `SarvamPrismClient` / `run_pilot`)."""
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(build_payload(utterance), ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "api-subscription-key": key,
        },
        method="POST",
    )
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=60) as r:
        raw_bytes = r.read()
        request_id = r.headers.get("x-request-id") if r.headers else None
        body = json.loads(raw_bytes.decode("utf-8"))
    return body, time.time() - t0, raw_bytes, request_id


def _atomic_write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.{time.monotonic_ns()}.tmp")
    encoded = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    try:
        with tmp.open("w", encoding="utf-8") as fh:
            fh.write(encoded)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    except Exception:
        try:
            if tmp.exists():
                tmp.unlink()
        except OSError:
            pass
        raise


def _atomic_write_report(path: Path, report: Mapping[str, Any]) -> None:
    _atomic_write_json(path, report)


def build_artifact_digest_pair(original_bytes: bytes, sanitized_bytes: bytes) -> dict[str, Any]:
    """Return distinct SHA-256 digests for original vs sanitized artifact bytes (unsigned local)."""
    return {
        "original_sha256": hashlib.sha256(original_bytes).hexdigest(),
        "sanitized_sha256": hashlib.sha256(sanitized_bytes).hexdigest(),
        "origin_authenticated": False,
        "trust_model": HASH_TRUST_MODEL,
        "hash_scope_note": HASH_SCOPE_NOTE,
    }


def next_checkpoint_batch_index(history: Sequence[Any]) -> int:
    """Return strictly monotonic next batch_index (`max(valid strict-int batch_index) + 1`, or 1 if empty).

    Never rewrites historical checkpoint entries. Ignores bools, strings, and non-dict entries.
    """
    valid_indices: list[int] = []
    for entry in history:
        if not isinstance(entry, dict):
            continue
        raw_idx = entry.get("batch_index")
        if _is_strict_int(raw_idx):
            valid_indices.append(raw_idx)
    return (max(valid_indices) + 1) if valid_indices else 1


def _write_versioned_session_report_snapshot(
    report_path: Path,
    summary: Mapping[str, Any],
    *,
    session_index: int,
    utc_compact: str | None = None,
) -> tuple[Path, str]:
    """Write an overwrite-resistant (`O_CREAT | O_EXCL`) versioned session report snapshot.

    Note: `O_EXCL` prevents accidental overwrite of an existing snapshot path on disk;
    it is NOT cryptographic immutability and does NOT defend against a filesystem admin.
    """
    if not _is_strict_int(session_index) or session_index < 0:
        raise ValueError(f"session_index must be a non-negative integer; got {session_index!r}.")
    stamp = utc_compact or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    stem = report_path.stem
    suffix = report_path.suffix or ".json"
    snapshot_path = report_path.with_name(f"{stem}.session-{session_index:03d}-{stamp}{suffix}")
    snapshot_path.parent.mkdir(parents=True, exist_ok=True)
    encoded = (json.dumps(summary, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
    fd = os.open(str(snapshot_path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(encoded)
            fh.flush()
            os.fsync(fh.fileno())
    except Exception:
        try:
            if snapshot_path.exists():
                snapshot_path.unlink()
        except OSError:
            pass
        raise
    return snapshot_path, hashlib.sha256(encoded).hexdigest()


def _read_checkpoint(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        parsed = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise BudgetLedgerError(f"Failed to read/parse checkpoint file {path}: {exc}") from None
    if not isinstance(parsed, dict):
        raise BudgetLedgerError(f"Checkpoint file {path} must be a JSON object.")
    if parsed.get("schema_version") != CHECKPOINT_SCHEMA_VERSION:
        raise BudgetLedgerError(
            f"Unsupported checkpoint schema_version={parsed.get('schema_version')!r} at {path}."
        )
    if parsed.get("status") not in ("open_awaiting_balance", "closed"):
        raise BudgetLedgerError(
            f"Invalid checkpoint status={parsed.get('status')!r} at {path}."
        )
    return parsed


def _resolve_checkpoint_before_run(
    *,
    checkpoint_path: Path,
    balance_before: str,
    balance_after: str | None,
    ack_checkpoint: bool,
    ack_sub_resolution_debit: bool,
) -> tuple[Decimal, list[dict[str, Any]]]:
    """Validate and optionally close an existing checkpoint before starting a new batch.

    Returns `(cumulative_credits_consumed_before_batch, closed_history)`.
    Fails closed when an unresolved checkpoint exists without explicit acknowledgement
    and exact 2dp balance readings.
    """
    existing = _read_checkpoint(checkpoint_path)
    if existing is None:
        return Decimal("0.00"), []

    history = list(existing.get("history", []))
    prev_cum_raw = existing.get("cumulative_credits_consumed", "0.00")
    prev_cum = validate_balance_2dp(str(prev_cum_raw), field_name="checkpoint.cumulative_credits_consumed")

    if existing["status"] == "open_awaiting_balance":
        if not ack_checkpoint:
            raise BudgetCapError(
                f"Unresolved checkpoint exists at {checkpoint_path} "
                f"(status='open_awaiting_balance', opened_balance_before={existing.get('balance_before')!r}). "
                "Automatic continuation is forbidden. Re-run with exact 2dp --balance-after and "
                "--ack-checkpoint (plus --ack-sub-resolution-debit if delta is 0.00)."
            )
        if balance_after is None:
            raise ValueError(
                "Closing an unresolved checkpoint requires exact 2dp --balance-after alongside --ack-checkpoint."
            )
        open_before = validate_balance_2dp(
            str(existing.get("balance_before")),
            field_name="checkpoint.balance_before",
        )
        delta_info = compute_credit_delta(
            f"{open_before:.2f}",
            balance_after,
            max_credits=MAX_CREDITS_DECIMAL,
        )
        batch_consumed = Decimal(delta_info["credits_consumed"])
        if batch_consumed == Decimal("0.00") and not ack_sub_resolution_debit:
            raise ValueError(
                "Checkpoint balance delta is 0.00 credits (sub-resolution). "
                "Explicit --ack-sub-resolution-debit is required to close this checkpoint. "
                f"{SUB_RESOLUTION_DEBIT_NOTE}"
            )
        new_cum = prev_cum + batch_consumed
        if new_cum > MAX_CREDITS_DECIMAL:
            raise BudgetCapError(
                f"Cumulative credits consumed ({new_cum:.2f}) exceed ceiling "
                f"({MAX_CREDITS_DECIMAL:.2f} hackathon credits). Stopping fail-closed."
            )
        # Require new batch's balance_before to match closed checkpoint's balance_after.
        closed_after = validate_balance_2dp(balance_after, field_name="balance_after")
        next_before = validate_balance_2dp(balance_before, field_name="balance_before")
        if next_before != closed_after:
            raise ValueError(
                f"balance_before ({next_before:.2f}) must match closed checkpoint balance_after "
                f"({closed_after:.2f}) to prevent masking unattributed credit movement."
            )
        resolved_batch_index = existing.get("batch_index")
        if not _is_strict_int(resolved_batch_index):
            resolved_batch_index = next_checkpoint_batch_index(history)
        closed_entry = {
            "batch_index": resolved_batch_index,
            "balance_before": f"{open_before:.2f}",
            "balance_after": f"{closed_after:.2f}",
            "credits_consumed": f"{batch_consumed:.2f}",
            "sub_resolution_debit": batch_consumed == Decimal("0.00"),
            "sub_resolution_acknowledged": ack_sub_resolution_debit if batch_consumed == Decimal("0.00") else False,
            "attempts_made_batch": existing.get("batch_attempts_made"),
            "estimated_inr_excl_gst_batch": existing.get("estimated_inr_excl_gst_session"),
            "session_report_snapshot": existing.get("session_report_snapshot"),
            "session_report_snapshot_sha256": existing.get("session_report_snapshot_sha256"),
            "unit": "hackathon_credits",
            "inr_credit_equivalence_verified": False,
            "origin_authenticated": False,
            "hash_trust_model": HASH_TRUST_MODEL,
            "closed_utc": datetime.now(timezone.utc).isoformat(),
        }
        history.append(closed_entry)
        closed_state = {
            "schema_version": CHECKPOINT_SCHEMA_VERSION,
            "status": "closed",
            "batch_index": resolved_batch_index,
            "balance_before": f"{open_before:.2f}",
            "balance_after": f"{closed_after:.2f}",
            "cumulative_credits_consumed": f"{new_cum:.2f}",
            "max_credits_ceiling": f"{MAX_CREDITS_DECIMAL:.2f}",
            "history": history,
            "unit": "hackathon_credits",
            "inr_credit_equivalence_verified": False,
            "origin_authenticated": False,
            "hash_trust_model": HASH_TRUST_MODEL,
            "credit_check_enforcement": "detection_only_post_request",
            "detection_only_note": DETECTION_ONLY_BUDGET_NOTE,
            "updated_utc": datetime.now(timezone.utc).isoformat(),
        }
        _atomic_write_json(checkpoint_path, closed_state)
        return new_cum, history

    return prev_cum, history


def init_pilot_ledger(
    *,
    budget_ledger_path: Path = DEFAULT_LEDGER_PATH,
    log_path: Path = DEFAULT_LOG_PATH,
    already_used_calls: int = DEFAULT_ALREADY_USED_CALLS,
) -> dict[str, Any]:
    """Explicitly initialize the persistent pilot budget ledger and anchor sidecar (CP17-R2)."""
    if not _is_strict_int(already_used_calls) or not (0 <= already_used_calls <= MAX_CALLS):
        raise ValueError(f"already_used_calls must be an integer in 0..{MAX_CALLS}; got {already_used_calls!r}.")
    ledger = PersistentBudgetLedger(
        budget_ledger_path,
        hard_cap_calls=MAX_CALLS,
        historical_calls=already_used_calls,
        jsonl_log_path=log_path,
    )
    return ledger.initialize_ledger(overwrite=False)


def run_prism_probe(
    *,
    balance_before: str,
    balance_after: str | None = None,
    confirm_2dp_balance: bool = False,
    ack_detection_only_budget: bool = False,
    ack_sub_resolution_debit: bool = False,
    allow_live: bool = False,
    dry_run: bool = False,
    already_used_calls: int = DEFAULT_ALREADY_USED_CALLS,
    items_manifest: Path | None = None,
    massive_data_dir: Path | None = None,
    log_path: Path = DEFAULT_LOG_PATH,
    receipt_path: Path | None = DEFAULT_PROBE_RECEIPT_PATH,
    budget_ledger_path: Path = DEFAULT_LEDGER_PATH,
    account_lock_path: Path = DEFAULT_ACCOUNT_LOCK_PATH,
    api_key: str | None = None,
    http_client: httpx.Client | None = None,
) -> dict[str, Any]:
    """Execute or dry-run the single-call CP17-R1 Prism smoke probe (`max_new_attempts=1`, `max_retries=0`).

    Deterministically selects the first clean MASSIVE `train` item (`plan[0]`).
    Strictly CANNOT trigger the 32-call pilot.
    """
    if not _is_strict_int(already_used_calls) or not (0 <= already_used_calls <= MAX_CALLS):
        raise ValueError(f"already_used_calls must be an integer in 0..{MAX_CALLS}; got {already_used_calls!r}.")

    balance_2dp_valid = isinstance(balance_before, str) and bool(BALANCE_2DP_RE.fullmatch(balance_before.strip()))
    if dry_run:
        if not isinstance(balance_before, str) or not BALANCE_NUMERIC_RE.fullmatch(balance_before.strip()):
            raise ValueError(f"Invalid --balance-before={balance_before!r}: must be a non-negative number.")
        if balance_after is not None:
            validate_balance_2dp(balance_after, field_name="balance_after")
            if balance_2dp_valid:
                compute_credit_delta(balance_before, balance_after)
    else:
        validate_balance_2dp(balance_before, field_name="balance_before")
        if not confirm_2dp_balance:
            raise ValueError(
                "Non-dry-run --probe requires --confirm-2dp-balance confirming exact 2-decimal dashboard balance."
            )
        if not ack_detection_only_budget:
            raise ValueError(
                "Non-dry-run --probe requires --ack-detection-only-budget acknowledging that post-request "
                "credit checks are detection-only."
            )
        if balance_after is not None:
            delta_check = compute_credit_delta(balance_before, balance_after)
            if delta_check["sub_resolution_debit"] and not ack_sub_resolution_debit:
                raise ValueError(
                    "Observed 0.00 credit debit requires explicit --ack-sub-resolution-debit. "
                    f"{SUB_RESOLUTION_DEBIT_NOTE}"
                )

    manifest_candidate = items_manifest
    if manifest_candidate is None and DEFAULT_MANIFEST_PATH.is_file():
        manifest_candidate = DEFAULT_MANIFEST_PATH

    if manifest_candidate is None:
        if not dry_run:
            raise ValueError(
                "Non-dry-run --probe requires --items-manifest pointing to a clean MASSIVE train manifest."
            )
        plan = _build_dry_run_fallback_plan()
        dataset_manifest_sha256 = None
        dataset_manifest_file_sha256 = None
        manifest_source = "dry_run_fallback_smoke"
    else:
        plan, dataset_manifest_sha256, manifest_obj = load_pilot_manifest(
            manifest_candidate,
            require_utterances=not dry_run,
            massive_data_dir=massive_data_dir,
        )
        dataset_manifest_file_sha256 = manifest_obj.get("_file_sha256")
        manifest_source = str(manifest_candidate)

    probe_item = plan[0]
    contract_hashes = compute_pilot_contract_hashes()
    request_key = compute_request_key(
        item_id=probe_item.item_id,
        language=probe_item.language,
        repeat_index=probe_item.repeat_index,
        model=MODEL,
        prompt_hash=contract_hashes["prompt_sha256"],
        option_order_hash=contract_hashes["option_order_sha256"],
    )

    remaining_cap = MAX_CALLS - already_used_calls
    if remaining_cap < 1:
        raise BudgetCapError(
            f"Cannot run --probe: cumulative cap already exhausted ({already_used_calls}/{MAX_CALLS})."
        )

    probe_summary: dict[str, Any] = {
        "schema_version": PROBE_RECEIPT_SCHEMA_VERSION,
        "mode": "dry_run" if dry_run else "prism_probe",
        "purpose": "connectivity_response_schema_billing_observation_smoke_probe",
        "purpose_note": PROBE_PURPOSE_NOTE,
        "model": MODEL,
        "taxonomy_id": TAXONOMY_ID,
        "token_factory_phase": TOKEN_FACTORY_PHASE,
        "max_new_attempts": 1,
        "max_retries": 0,
        "planned_calls": 1,
        "request_cap_enforcement": "hard_enforced_pre_send",
        "credit_check_enforcement": "detection_only_post_request_cannot_prevent_mid_request_overspend",
        "detection_only_note": DETECTION_ONLY_BUDGET_NOTE,
        "sub_resolution_note": SUB_RESOLUTION_DEBIT_NOTE,
        "inr_credit_equivalence_verified": False,
        "ceiling_policy_note": CEILING_POLICY_NOTE,
        "ledger_trust_boundary_note": LOCAL_LEDGER_TRUST_BOUNDARY_NOTE,
        "account_lock_trust_boundary_note": ACCOUNT_LOCK_TRUST_BOUNDARY_NOTE,
        "historical_calls_already_used": already_used_calls,
        "max_cumulative_calls_cap": MAX_CALLS,
        "max_credits_ceiling": MAX_CREDITS,
        "balance_before": balance_before.strip(),
        "balance_before_is_exact_2dp": balance_2dp_valid,
        "balance_after": balance_after.strip() if balance_after is not None else None,
        "manifest_source": manifest_source,
        "dataset_manifest_sha256": dataset_manifest_sha256,
        "dataset_manifest_file_sha256": dataset_manifest_file_sha256,
        "probe_item": {
            "language": probe_item.language,
            "item_id": probe_item.item_id,
            "partition": probe_item.partition,
            "repeat_index": probe_item.repeat_index,
            "gold_intent": probe_item.gold_intent,
            "request_key": request_key,
        },
        **contract_hashes,
    }

    if dry_run:
        probe_summary["calls_executed_session"] = 0
        probe_summary["attempts_made_session"] = 0
        probe_summary["calls_skipped_resume"] = 0
        return probe_summary

    with AccountExecutionLock(
        path=account_lock_path,
        runner="pilot.py --probe",
        metadata={"request_key": request_key, "model": MODEL},
    ):
        ledger = PersistentBudgetLedger(
            budget_ledger_path,
            hard_cap_calls=MAX_CALLS,
            historical_calls=already_used_calls,
            jsonl_log_path=log_path,
        )
        ledger_state = ledger.ensure_initialized()
        ledger.check_no_ambiguous_in_flight()

        completed_keys = load_completed_request_keys(log_path)
        if request_key in completed_keys:
            dedup_receipt = {
                **probe_summary,
                "status": "skipped_already_completed",
                "calls_executed_session": 0,
                "attempts_made_session": 0,
                "calls_skipped_resume": 1,
                "cumulative_attempts_total": ledger_state["total_attempts"],
                "remaining_calls_after_run": ledger.remaining_calls(),
                "completed_at_utc": datetime.now(timezone.utc).isoformat(),
            }
            if receipt_path is not None:
                _atomic_write_json(receipt_path, dedup_receipt)
            return dedup_receipt

        remaining_in_ledger = ledger.remaining_calls()
        if remaining_in_ledger < 1:
            raise BudgetCapError(
                f"Persistent budget ledger cap already exhausted "
                f"({ledger_state['total_attempts']}/{ledger_state['hard_cap_calls']})."
            )

        if probe_item.utterance is None:
            raise ValueError(f"Utterance text missing for probe item {probe_item.language}/{probe_item.item_id}.")

        resolved_key = os.environ.get("SARVAM_API_KEY") if api_key is None else api_key
        resolved_key = resolved_key.strip() if isinstance(resolved_key, str) else None

        client = SarvamPrismClient(
            api_key=resolved_key,
            model=MODEL,
            max_calls=1,
            http_client=http_client,
            allow_live=allow_live,
            trust_env=False,
            max_retries=0,
            budget_ledger=ledger,
            historical_calls=already_used_calls,
        )

        utc_ts = datetime.now(timezone.utc).isoformat()
        base_record: dict[str, Any] = {
            "request_key": request_key,
            "utc_timestamp": utc_ts,
            "mode": "prism_probe",
            "plan_index": 1,
            "model": MODEL,
            "taxonomy_id": TAXONOMY_ID,
            "language": probe_item.language,
            "item_id": probe_item.item_id,
            "repeat_index": probe_item.repeat_index,
            "partition": probe_item.partition,
            "gold_intent": probe_item.gold_intent,
            "dataset_manifest_sha256": dataset_manifest_sha256,
            "dataset_manifest_file_sha256": dataset_manifest_file_sha256,
            **contract_hashes,
        }

        # Pre-send persistent in_flight record (ONLY after live gate & key checks pass — wait: write right before send!).
        if not resolved_key:
            raise PrismAuthError("SARVAM_API_KEY is missing or empty in the environment.")
        client._enforce_live_safety()

        try:
            decision, latency_s, _raw = client.classify_choice(
                probe_item.utterance,
                question_id=QUESTION_ID,
                criteria=CRITERIA,
                instructions=INSTRUCTIONS,
                request_key=request_key,
                defer_completion=True,
            )
        except (
            PrismLiveBlockedError,
            PrismSecurityError,
            PrismAuthError,
            PrismQuotaError,
            BudgetLedgerError,
            BudgetCapError,
            PrismAPIError,
            PrismClientError,
            PrismValidationError,
            ValueError,
        ) as exc:
            err_msg = scrub_secret_value(str(exc), resolved_key)
            # Definite HTTP/validation failures get terminal JSONL records;
            # transport errors stay `in_flight` so they are treated as CONSUMED and NEVER auto-replayed!
            is_definite = isinstance(exc, (PrismAPIError, PrismAuthError, PrismQuotaError, PrismValidationError))
            if is_definite:
                status_label = "invalid_response" if isinstance(exc, PrismValidationError) else "error"
                err_record: dict[str, Any] = {
                    **base_record,
                    "status": status_label,
                    "error_type": type(exc).__name__,
                    "error": err_msg,
                    "attempts_made_session": client.calls_attempted,
                }
                if isinstance(exc, PrismAPIError):
                    err_record["http_status"] = exc.status_code
                    err_record["error_code"] = scrub_secret_value(exc.code, resolved_key) if exc.code else None
                    err_record["request_id"] = scrub_secret_value(exc.request_id, resolved_key) if exc.request_id else None
                append_jsonl_record(log_path, err_record)
            if receipt_path is not None:
                _atomic_write_json(
                    receipt_path,
                    {
                        **probe_summary,
                        "status": "failed",
                        "error_type": type(exc).__name__,
                        "error": err_msg,
                        "ambiguous_in_flight": not is_definite,
                        "calls_executed_session": 0,
                        "attempts_made_session": client.calls_attempted,
                        "failed_at_utc": datetime.now(timezone.utc).isoformat(),
                    },
                )
            raise

        full_probs = {opt: float(decision.probabilities[opt]) for opt in INTENTS}
        problems = check_vector(full_probs)
        meta = client.last_call_metadata
        if problems:
            append_jsonl_record(
                log_path,
                {
                    **base_record,
                    "status": "invalid_vector",
                    "problems": problems,
                    "request_id": client.last_request_id,
                },
            )
            if meta is not None and meta.attempt_id is not None:
                ledger.mark_attempt_finished(meta.attempt_id, status="invalid_vector", request_id=meta.request_id)
            raise PrismValidationError(f"Probability integrity failure on probe {probe_item.item_id}: {problems}")

        req_id_source = meta.request_id_source if meta is not None else "none"
        stored_normalized_residual = abs(math.fsum(full_probs.values()) - 1.0)
        provenance = {
            "source_kind": meta.source_kind if meta is not None else "unknown",
            "request_id": meta.request_id if meta is not None else client.last_request_id,
            "request_id_label": "recorded_request_id",
            "request_id_source": req_id_source,
            "raw_response_sha256": meta.raw_response_sha256 if meta is not None else None,
            "origin_authenticated": False,
            "hash_trust_model": HASH_TRUST_MODEL,
            "hash_scope_note": HASH_SCOPE_NOTE,
            "utc_timestamp": meta.utc_timestamp if meta is not None else utc_ts,
            "latency_s": round(latency_s, 4),
            "input_tokens": decision.usage.input_tokens,
            "output_tokens": decision.usage.output_tokens,
            "attempts_used_for_call": meta.attempts_used_for_call if meta is not None else 1,
            "cumulative_attempts": meta.cumulative_attempts if meta is not None else (already_used_calls + 1),
            "full_probabilities_count": len(full_probs),
        }

        ok_record: dict[str, Any] = {
            **base_record,
            "status": "ok",
            "choice": decision.winner,
            "p_top": decision.top_probability,
            "confidence": decision.confidence,
            "expected_confidence": decision.expected_confidence,
            "confidence_discrepancy": decision.confidence_discrepancy,
            "probability_sum": decision.probability_sum,
            "sum_residual": decision.sum_residual,
            "recorded_wire_sum_residual": decision.sum_residual,
            "stored_normalized_sum_residual": stored_normalized_residual,
            "residual_note": RESIDUAL_NOTE,
            "probabilities": full_probs,
            "latency_s": round(latency_s, 4),
            "input_tokens": decision.usage.input_tokens,
            "output_tokens": decision.usage.output_tokens,
            "request_id": provenance["request_id"],
            "request_id_label": "recorded_request_id",
            "request_id_source": req_id_source,
            "raw_response_sha256": provenance["raw_response_sha256"],
            "origin_authenticated": False,
            "hash_trust_model": HASH_TRUST_MODEL,
            "hash_scope_note": HASH_SCOPE_NOTE,
            "verification_scope_note": VERIFICATION_SCOPE_NOTE,
            "provenance": provenance,
        }
        # Persist final JSONL receipt BEFORE clearing `in_flight` in the ledger.
        append_jsonl_record(log_path, ok_record)
        if meta is not None and meta.attempt_id is not None:
            ledger.mark_attempt_finished(meta.attempt_id, status="completed", request_id=meta.request_id)

        final_ledger = ledger.read_state()
        balance_accounting = (
            compute_credit_delta(balance_before, balance_after)
            if balance_after is not None
            else {
                "balance_before": balance_before.strip(),
                "balance_after": None,
                "credits_consumed": None,
                "max_credits_ceiling": f"{MAX_CREDITS_DECIMAL:.2f}",
                "unit": "hackathon_credits",
                "sub_resolution_debit": None,
                "inr_credit_equivalence_verified": False,
                "credit_check_enforcement": "detection_only_post_request",
                "sub_resolution_note": SUB_RESOLUTION_DEBIT_NOTE,
                "accounting_note": (
                    "Record exact 2dp balance_after from dashboard immediately after probe. "
                    "Do NOT compare or equate INR token estimates with hackathon credits."
                ),
            }
        )

        receipt: dict[str, Any] = {
            **probe_summary,
            "status": "ok",
            "calls_executed_session": client.calls_succeeded,
            "attempts_made_session": client.calls_attempted,
            "calls_skipped_resume": 0,
            "cumulative_attempts_total": final_ledger["total_attempts"],
            "remaining_calls_after_run": ledger.remaining_calls(),
            "choice": decision.winner,
            "p_top": decision.top_probability,
            "full_probabilities_count": len(full_probs),
            "input_tokens_session": decision.usage.input_tokens,
            "output_tokens_session": decision.usage.output_tokens,
            "estimated_inr_excl_gst_session": round(client.estimated_inr_cost, 6),
            "balance_accounting": balance_accounting,
            "request_id": provenance["request_id"],
            "request_id_label": "recorded_request_id",
            "request_id_source": req_id_source,
            "raw_response_sha256": provenance["raw_response_sha256"],
            "origin_authenticated": False,
            "hash_trust_model": HASH_TRUST_MODEL,
            "hash_scope_note": HASH_SCOPE_NOTE,
            "recorded_wire_sum_residual": decision.sum_residual,
            "stored_normalized_sum_residual": stored_normalized_residual,
            "residual_note": RESIDUAL_NOTE,
            "verification_scope_note": VERIFICATION_SCOPE_NOTE,
            "latency_s": provenance["latency_s"],
            "log_path": str(log_path),
            "budget_ledger_path": str(budget_ledger_path),
            "completed_at_utc": datetime.now(timezone.utc).isoformat(),
        }
        if receipt_path is not None:
            _atomic_write_json(receipt_path, receipt)
        return receipt


def run_pilot(
    *,
    balance_before: str,
    balance_after: str | None = None,
    confirm_2dp_balance: bool = False,
    allow_live: bool = False,
    dry_run: bool = False,
    already_used_calls: int = DEFAULT_ALREADY_USED_CALLS,
    items_manifest: Path | None = None,
    massive_data_dir: Path | None = None,
    log_path: Path = DEFAULT_LOG_PATH,
    report_path: Path | None = DEFAULT_REPORT_PATH,
    budget_ledger_path: Path = DEFAULT_LEDGER_PATH,
    account_lock_path: Path = DEFAULT_ACCOUNT_LOCK_PATH,
    batch_max_new_attempts: int | None = None,
    checkpoint_file: Path | None = None,
    ack_checkpoint: bool = False,
    ack_sub_resolution_debit: bool = False,
    ack_detection_only_budget: bool = False,
    expected_no_concurrent_activity: bool = False,
    api_key: str | None = None,
    http_client: httpx.Client | None = None,
    max_retries: int = 0,
    retry_backoff_s: float = 0.0,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    """Execute or dry-run the hardened ConformaIndic pilot with strict offline/budget/checkpoint safety."""
    if not _is_strict_int(already_used_calls) or not (0 <= already_used_calls <= MAX_CALLS):
        raise ValueError(f"already_used_calls must be an integer in 0..{MAX_CALLS}; got {already_used_calls!r}.")
    if not _is_strict_int(max_retries) or not (0 <= max_retries <= MAX_BOUNDED_RETRIES):
        raise ValueError(f"max_retries must be an integer in 0..{MAX_BOUNDED_RETRIES}.")
    if batch_max_new_attempts is not None:
        if not _is_strict_int(batch_max_new_attempts) or not (1 <= batch_max_new_attempts <= MAX_CALLS):
            raise ValueError(
                f"batch_max_new_attempts must be an integer in 1..{MAX_CALLS}; got {batch_max_new_attempts!r}."
            )

    # Validate balance inputs.
    balance_2dp_valid = isinstance(balance_before, str) and bool(BALANCE_2DP_RE.fullmatch(balance_before.strip()))
    if dry_run:
        if not isinstance(balance_before, str) or not BALANCE_NUMERIC_RE.fullmatch(balance_before.strip()):
            raise ValueError(f"Invalid --balance-before={balance_before!r}: must be a non-negative number.")
        if balance_after is not None:
            validate_balance_2dp(balance_after, field_name="balance_after")
            if balance_2dp_valid:
                compute_credit_delta(balance_before, balance_after)
    else:
        validate_balance_2dp(balance_before, field_name="balance_before")
        if not confirm_2dp_balance:
            raise ValueError(
                "Non-dry-run pilot requires --confirm-2dp-balance confirming exact 2-decimal "
                "dashboard balance reading."
            )
        if batch_max_new_attempts is not None and not ack_detection_only_budget:
            raise ValueError(
                "Batched checkpoint execution requires --ack-detection-only-budget acknowledging that "
                "post-request credit checks are detection-only."
            )

    # Resolve manifest.
    manifest_candidate = items_manifest
    if manifest_candidate is None and DEFAULT_MANIFEST_PATH.is_file():
        manifest_candidate = DEFAULT_MANIFEST_PATH

    if manifest_candidate is not None:
        plan, dataset_manifest_sha256, manifest_obj = load_pilot_manifest(
            manifest_candidate,
            require_utterances=not dry_run,
            massive_data_dir=massive_data_dir,
        )
        dataset_manifest_file_sha256 = manifest_obj.get("_file_sha256")
        manifest_source = str(manifest_candidate)
    else:
        if not dry_run:
            raise ValueError(
                "Non-dry-run pilot requires --items-manifest pointing to a clean MASSIVE train manifest."
            )
        plan = _build_dry_run_fallback_plan()
        dataset_manifest_sha256 = None
        dataset_manifest_file_sha256 = None
        manifest_obj = None
        manifest_source = "dry_run_fallback_smoke"

    contract_hashes = compute_pilot_contract_hashes()
    remaining_cap = MAX_CALLS - already_used_calls
    if len(plan) > remaining_cap:
        raise BudgetCapError(
            f"Pilot plan ({len(plan)} calls) exceeds remaining cap ({remaining_cap} = {MAX_CALLS} - {already_used_calls})."
        )

    plan_summary: dict[str, Any] = {
        "mode": "dry_run" if dry_run else "execute",
        "model": MODEL,
        "taxonomy_id": TAXONOMY_ID,
        "token_factory_phase": TOKEN_FACTORY_PHASE,
        "planned_calls": len(plan),
        "primary_calls": len(PRIMARY_LANGUAGES) * PRIMARY_PER_LANG if manifest_obj is not None else None,
        "repeatability_calls": (
            len(PRIMARY_LANGUAGES) * REPEATED_ITEMS_PER_LANG * EXTRA_REPEATS_PER_ITEM
            if manifest_obj is not None
            else None
        ),
        "historical_calls_already_used": already_used_calls,
        "remaining_cap_before_run": remaining_cap,
        "reserve_calls_after_plan": remaining_cap - len(plan),
        "max_cumulative_calls_cap": MAX_CALLS,
        "max_credits_ceiling": MAX_CREDITS,
        "batch_max_new_attempts": batch_max_new_attempts,
        "expected_no_concurrent_activity": bool(expected_no_concurrent_activity),
        "request_cap_enforcement": "hard_enforced_pre_send",
        "credit_check_enforcement": "detection_only_post_request_cannot_prevent_mid_request_overspend",
        "detection_only_note": DETECTION_ONLY_BUDGET_NOTE,
        "balance_before": balance_before.strip(),
        "balance_before_is_exact_2dp": balance_2dp_valid,
        "balance_after": balance_after.strip() if balance_after is not None else None,
        "inr_credit_equivalence_verified": False,
        "ceiling_policy_note": CEILING_POLICY_NOTE,
        "ledger_trust_boundary_note": LOCAL_LEDGER_TRUST_BOUNDARY_NOTE,
        "account_lock_trust_boundary_note": ACCOUNT_LOCK_TRUST_BOUNDARY_NOTE,
        "manifest_source": manifest_source,
        "dataset_manifest_sha256": dataset_manifest_sha256,
        "dataset_manifest_file_sha256": dataset_manifest_file_sha256,
        **contract_hashes,
    }

    if dry_run:
        plan_summary["calls_executed"] = 0
        plan_summary["calls_skipped_resume"] = 0
        if batch_max_new_attempts is not None:
            plan_summary["first_batch_planned_attempts"] = min(batch_max_new_attempts, len(plan))
            plan_summary["checkpoint_batches_estimate"] = math.ceil(len(plan) / batch_max_new_attempts)
        return plan_summary

    resolved_checkpoint_path = checkpoint_file if checkpoint_file is not None else None

    with AccountExecutionLock(
        path=account_lock_path,
        runner="pilot.py",
        metadata={"batch_max_new_attempts": batch_max_new_attempts, "model": MODEL},
    ):
        # Resolve any existing checkpoint BEFORE making a single API call.
        cumulative_credits_prior = Decimal("0.00")
        checkpoint_history: list[dict[str, Any]] = []
        if resolved_checkpoint_path is not None:
            cumulative_credits_prior, checkpoint_history = _resolve_checkpoint_before_run(
                checkpoint_path=resolved_checkpoint_path,
                balance_before=balance_before,
                balance_after=balance_after,
                ack_checkpoint=ack_checkpoint,
                ack_sub_resolution_debit=ack_sub_resolution_debit,
            )
            # When balance_after was consumed to CLOSE an open checkpoint, don't re-apply it to the new batch!
            effective_balance_after = None if ack_checkpoint else balance_after
        else:
            effective_balance_after = balance_after

        if effective_balance_after is not None:
            compute_credit_delta(
                balance_before,
                effective_balance_after,
                max_credits=MAX_CREDITS_DECIMAL - cumulative_credits_prior,
            )

        # Require an explicitly initialized persistent budget ledger (fail-closed).
        ledger = PersistentBudgetLedger(
            budget_ledger_path,
            hard_cap_calls=MAX_CALLS,
            historical_calls=already_used_calls,
            jsonl_log_path=log_path,
        )
        ledger_state = ledger.ensure_initialized()
        ledger.check_no_ambiguous_in_flight()
        remaining_in_ledger = ledger.remaining_calls()
        if remaining_in_ledger <= 0:
            raise BudgetCapError(
                f"Persistent budget ledger cap already exhausted "
                f"({ledger_state['total_attempts']}/{ledger_state['hard_cap_calls']})."
            )

        effective_session_cap = remaining_in_ledger
        if batch_max_new_attempts is not None:
            effective_session_cap = min(remaining_in_ledger, batch_max_new_attempts)

        resolved_key = os.environ.get("SARVAM_API_KEY") if api_key is None else api_key
        resolved_key = resolved_key.strip() if isinstance(resolved_key, str) else None

        client = SarvamPrismClient(
            api_key=resolved_key,
            model=MODEL,
            max_calls=effective_session_cap,
            http_client=http_client,
            allow_live=allow_live,
            trust_env=False,
            max_retries=max_retries,
            retry_backoff_s=retry_backoff_s,
            budget_ledger=ledger,
            historical_calls=already_used_calls,
            sleep_fn=sleep_fn,
        )

        completed_keys = load_completed_request_keys(log_path)
        results: list[dict[str, Any]] = []
        skipped_count = 0
        checkpoint_paused = False
        remaining_planned_items = 0

        for idx, item in enumerate(plan, 1):
            request_key = compute_request_key(
                item_id=item.item_id,
                language=item.language,
                repeat_index=item.repeat_index,
                model=MODEL,
                prompt_hash=contract_hashes["prompt_sha256"],
                option_order_hash=contract_hashes["option_order_sha256"],
            )
            if request_key in completed_keys:
                skipped_count += 1
                continue

            if batch_max_new_attempts is not None and client.calls_attempted >= batch_max_new_attempts:
                checkpoint_paused = True
                # Count how many uncompleted items remain.
                for rem_item in plan[idx - 1 :]:
                    rk = compute_request_key(
                        item_id=rem_item.item_id,
                        language=rem_item.language,
                        repeat_index=rem_item.repeat_index,
                        model=MODEL,
                        prompt_hash=contract_hashes["prompt_sha256"],
                        option_order_hash=contract_hashes["option_order_sha256"],
                    )
                    if rk not in completed_keys:
                        remaining_planned_items += 1
                break

            utc_ts = datetime.now(timezone.utc).isoformat()
            base_record: dict[str, Any] = {
                "request_key": request_key,
                "utc_timestamp": utc_ts,
                "plan_index": idx,
                "model": MODEL,
                "taxonomy_id": TAXONOMY_ID,
                "language": item.language,
                "item_id": item.item_id,
                "repeat_index": item.repeat_index,
                "partition": item.partition,
                "gold_intent": item.gold_intent,
                "dataset_manifest_sha256": dataset_manifest_sha256,
                "dataset_manifest_file_sha256": dataset_manifest_file_sha256,
                **contract_hashes,
            }

            if item.utterance is None:
                raise ValueError(f"Utterance text missing for {item.language}/{item.item_id}.")

            # Check live safety & key presence before writing an in_flight JSONL entry.
            if not resolved_key:
                raise PrismAuthError("SARVAM_API_KEY is missing or empty in the environment.")
            client._enforce_live_safety()

            try:
                decision, latency_s, _raw = client.classify_choice(
                    item.utterance,
                    question_id=QUESTION_ID,
                    criteria=CRITERIA,
                    instructions=INSTRUCTIONS,
                    request_key=request_key,
                    defer_completion=True,
                )
            except (
                PrismLiveBlockedError,
                PrismSecurityError,
                PrismAuthError,
                PrismQuotaError,
                BudgetLedgerError,
                BudgetCapError,
                PrismAPIError,
                PrismClientError,
                PrismValidationError,
                ValueError,
            ) as exc:
                err_msg = scrub_secret_value(str(exc), resolved_key)
                is_definite = isinstance(
                    exc,
                    (PrismAPIError, PrismAuthError, PrismQuotaError, PrismValidationError, BudgetCapError),
                )
                if is_definite:
                    status_label = "invalid_response" if isinstance(exc, (PrismValidationError, ValueError)) else "error"
                    if isinstance(exc, BudgetCapError):
                        status_label = "budget_cap_reached"
                    err_record: dict[str, Any] = {
                        **base_record,
                        "status": status_label,
                        "error_type": type(exc).__name__,
                        "error": err_msg,
                        "attempts_made_session": client.calls_attempted,
                    }
                    if isinstance(exc, PrismAPIError):
                        err_record["http_status"] = exc.status_code
                        err_record["error_code"] = scrub_secret_value(exc.code, resolved_key) if exc.code else None
                        err_record["request_id"] = scrub_secret_value(exc.request_id, resolved_key) if exc.request_id else None
                        err_record["param"] = scrub_secret_value(exc.param, resolved_key) if exc.param else None
                    append_jsonl_record(log_path, err_record)
                # Transport / ambiguous errors deliberately leave `in_flight` in both JSONL and ledger!
                raise

            full_probs = {opt: float(decision.probabilities[opt]) for opt in INTENTS}
            problems = check_vector(full_probs)
            meta = client.last_call_metadata
            if problems:
                append_jsonl_record(
                    log_path,
                    {
                        **base_record,
                        "status": "invalid_vector",
                        "problems": problems,
                        "request_id": client.last_request_id,
                    },
                )
                if meta is not None and meta.attempt_id is not None:
                    ledger.mark_attempt_finished(meta.attempt_id, status="invalid_vector", request_id=meta.request_id)
                raise PrismValidationError(f"Probability integrity failure on {item.item_id}: {problems}")

            req_id_source = meta.request_id_source if meta is not None else "none"
            stored_normalized_residual = abs(math.fsum(full_probs.values()) - 1.0)
            provenance = {
                "source_kind": meta.source_kind if meta is not None else "unknown",
                "request_id": meta.request_id if meta is not None else client.last_request_id,
                "request_id_label": "recorded_request_id",
                "request_id_source": req_id_source,
                "raw_response_sha256": meta.raw_response_sha256 if meta is not None else None,
                "origin_authenticated": False,
                "hash_trust_model": HASH_TRUST_MODEL,
                "hash_scope_note": HASH_SCOPE_NOTE,
                "utc_timestamp": meta.utc_timestamp if meta is not None else utc_ts,
                "latency_s": round(latency_s, 4),
                "input_tokens": decision.usage.input_tokens,
                "output_tokens": decision.usage.output_tokens,
                "attempts_used_for_call": meta.attempts_used_for_call if meta is not None else 1,
                "cumulative_attempts": meta.cumulative_attempts if meta is not None else (already_used_calls + client.calls_attempted),
                "full_probabilities_count": len(full_probs),
            }

            ok_record: dict[str, Any] = {
                **base_record,
                "status": "ok",
                "choice": decision.winner,
                "p_top": decision.top_probability,
                "confidence": decision.confidence,
                "expected_confidence": decision.expected_confidence,
                "confidence_discrepancy": decision.confidence_discrepancy,
                "probability_sum": decision.probability_sum,
                "sum_residual": decision.sum_residual,
                "recorded_wire_sum_residual": decision.sum_residual,
                "stored_normalized_sum_residual": stored_normalized_residual,
                "residual_note": RESIDUAL_NOTE,
                "probabilities": full_probs,  # Full 60-option probability vector preserved
                "latency_s": round(latency_s, 4),
                "input_tokens": decision.usage.input_tokens,
                "output_tokens": decision.usage.output_tokens,
                "request_id": provenance["request_id"],
                "request_id_label": "recorded_request_id",
                "request_id_source": req_id_source,
                "raw_response_sha256": provenance["raw_response_sha256"],
                "origin_authenticated": False,
                "hash_trust_model": HASH_TRUST_MODEL,
                "hash_scope_note": HASH_SCOPE_NOTE,
                "verification_scope_note": VERIFICATION_SCOPE_NOTE,
                "provenance": provenance,
            }
            # Persist final JSONL receipt BEFORE clearing `in_flight` in the ledger.
            append_jsonl_record(log_path, ok_record)
            if meta is not None and meta.attempt_id is not None:
                ledger.mark_attempt_finished(meta.attempt_id, status="completed", request_id=meta.request_id)
            completed_keys.add(request_key)
            results.append(ok_record)

        final_ledger = ledger.read_state()

        next_batch_idx = next_checkpoint_batch_index(checkpoint_history)
        session_status = (
            "completed_calls_awaiting_balance"
            if effective_balance_after is None
            else "completed_calls_with_balance_input"
        )
        completed_at_utc = datetime.now(timezone.utc).isoformat()
        snapshot_path_str: str | None = None
        snapshot_sha256: str | None = None

        checkpoint_status: str | None = None
        if effective_balance_after is not None:
            balance_accounting = compute_credit_delta(
                balance_before,
                effective_balance_after,
                max_credits=MAX_CREDITS_DECIMAL - cumulative_credits_prior,
            )
            if (
                batch_max_new_attempts is not None
                and balance_accounting["sub_resolution_debit"]
                and not ack_sub_resolution_debit
            ):
                if resolved_checkpoint_path is not None:
                    _atomic_write_json(
                        resolved_checkpoint_path,
                        {
                            "schema_version": CHECKPOINT_SCHEMA_VERSION,
                            "status": "open_awaiting_balance",
                            "batch_index": next_batch_idx,
                            "balance_before": balance_before.strip(),
                            "balance_after_pending": effective_balance_after.strip(),
                            "batch_attempts_made": client.calls_attempted,
                            "batch_calls_succeeded": client.calls_succeeded,
                            "remaining_planned_items": remaining_planned_items,
                            "cumulative_attempts_total": final_ledger["total_attempts"],
                            "cumulative_credits_consumed": f"{cumulative_credits_prior:.2f}",
                            "estimated_inr_excl_gst_session": round(client.estimated_inr_cost, 6),
                            "unit": "hackathon_credits",
                            "inr_credit_equivalence_verified": False,
                            "origin_authenticated": False,
                            "hash_trust_model": HASH_TRUST_MODEL,
                            "credit_check_enforcement": "detection_only_post_request",
                            "sub_resolution_note": SUB_RESOLUTION_DEBIT_NOTE,
                            "detection_only_note": DETECTION_ONLY_BUDGET_NOTE,
                            "expected_no_concurrent_activity": bool(expected_no_concurrent_activity),
                            "history": checkpoint_history,
                            "updated_utc": completed_at_utc,
                        },
                    )
                raise ValueError(
                    "Observed 0.00 credit debit requires explicit --ack-sub-resolution-debit. "
                    f"{SUB_RESOLUTION_DEBIT_NOTE}"
                )
        else:
            balance_accounting = {
                "balance_before": balance_before.strip(),
                "balance_after": None,
                "credits_consumed": None,
                "cumulative_credits_consumed_prior": f"{cumulative_credits_prior:.2f}",
                "max_credits_ceiling": f"{MAX_CREDITS_DECIMAL:.2f}",
                "unit": "hackathon_credits",
                "sub_resolution_debit": None,
                "inr_credit_equivalence_verified": False,
                "credit_check_enforcement": "detection_only_post_request",
                "accounting_note": (
                    "Record exact 2dp balance_after from dashboard immediately after run. "
                    "Do NOT compare or equate INR token estimates with hackathon credits."
                ),
            }

        summary: dict[str, Any] = {
            **plan_summary,
            "report_scope": "session_only",
            "session_status": session_status,
            "aggregate_billing_closure_source": (
                str(resolved_checkpoint_path) if resolved_checkpoint_path is not None else None
            ),
            "closure_note": CLOSURE_NOTE,
            "origin_authenticated": False,
            "hash_trust_model": HASH_TRUST_MODEL,
            "hash_scope_note": HASH_SCOPE_NOTE,
            "request_id_label": "recorded_request_id",
            "residual_note": RESIDUAL_NOTE,
            "verification_scope_note": VERIFICATION_SCOPE_NOTE,
            "calls_executed_session": client.calls_succeeded,
            "attempts_made_session": client.calls_attempted,
            "calls_skipped_resume": skipped_count,
            "remaining_planned_items": remaining_planned_items,
            "checkpoint_paused": checkpoint_paused,
            "checkpoint_status": checkpoint_status,
            "checkpoint_file": str(resolved_checkpoint_path) if resolved_checkpoint_path is not None else None,
            "cumulative_attempts_total": final_ledger["total_attempts"],
            "remaining_calls_after_run": ledger.remaining_calls(),
            "total_input_tokens_session": client.total_input_tokens,
            "estimated_inr_excl_gst_session": round(client.estimated_inr_cost, 6),
            "balance_accounting": balance_accounting,
            "log_path": str(log_path),
            "budget_ledger_path": str(budget_ledger_path),
            "completed_at_utc": completed_at_utc,
            "results_count": len(results),
        }

        if resolved_checkpoint_path is not None and (checkpoint_paused or (batch_max_new_attempts is not None and client.calls_attempted > 0 and effective_balance_after is None)):
            checkpoint_status = "open_awaiting_balance"
            summary["checkpoint_status"] = checkpoint_status
        elif resolved_checkpoint_path is not None and effective_balance_after is not None and client.calls_attempted > 0:
            checkpoint_status = "closed"
            summary["checkpoint_status"] = checkpoint_status

        if report_path is not None:
            snap_path, snap_sha = _write_versioned_session_report_snapshot(
                report_path,
                summary,
                session_index=next_batch_idx,
            )
            snapshot_path_str = str(snap_path)
            snapshot_sha256 = snap_sha
            summary["session_report_snapshot"] = snapshot_path_str
            summary["session_report_snapshot_sha256"] = snapshot_sha256
            _atomic_write_report(report_path, summary)
        else:
            summary["session_report_snapshot"] = None
            summary["session_report_snapshot_sha256"] = None

        if resolved_checkpoint_path is not None and checkpoint_status == "open_awaiting_balance":
            checkpoint_state = {
                "schema_version": CHECKPOINT_SCHEMA_VERSION,
                "status": checkpoint_status,
                "batch_index": next_batch_idx,
                "balance_before": balance_before.strip(),
                "batch_attempts_made": client.calls_attempted,
                "batch_calls_succeeded": client.calls_succeeded,
                "remaining_planned_items": remaining_planned_items,
                "cumulative_attempts_total": final_ledger["total_attempts"],
                "cumulative_credits_consumed": f"{cumulative_credits_prior:.2f}",
                "estimated_inr_excl_gst_session": round(client.estimated_inr_cost, 6),
                "session_report_snapshot": snapshot_path_str,
                "session_report_snapshot_sha256": snapshot_sha256,
                "unit": "hackathon_credits",
                "inr_credit_equivalence_verified": False,
                "origin_authenticated": False,
                "hash_trust_model": HASH_TRUST_MODEL,
                "credit_check_enforcement": "detection_only_post_request",
                "sub_resolution_note": SUB_RESOLUTION_DEBIT_NOTE,
                "detection_only_note": DETECTION_ONLY_BUDGET_NOTE,
                "expected_no_concurrent_activity": bool(expected_no_concurrent_activity),
                "history": checkpoint_history,
                "updated_utc": completed_at_utc,
            }
            _atomic_write_json(resolved_checkpoint_path, checkpoint_state)
        elif resolved_checkpoint_path is not None and checkpoint_status == "closed":
            batch_consumed = Decimal(balance_accounting["credits_consumed"])
            new_cum = cumulative_credits_prior + batch_consumed
            checkpoint_history.append(
                {
                    "batch_index": next_batch_idx,
                    "balance_before": balance_before.strip(),
                    "balance_after": effective_balance_after.strip(),
                    "credits_consumed": f"{batch_consumed:.2f}",
                    "sub_resolution_debit": batch_consumed == Decimal("0.00"),
                    "attempts_made_batch": client.calls_attempted,
                    "estimated_inr_excl_gst_batch": round(client.estimated_inr_cost, 6),
                    "session_report_snapshot": snapshot_path_str,
                    "session_report_snapshot_sha256": snapshot_sha256,
                    "unit": "hackathon_credits",
                    "inr_credit_equivalence_verified": False,
                    "origin_authenticated": False,
                    "hash_trust_model": HASH_TRUST_MODEL,
                    "closed_utc": completed_at_utc,
                }
            )
            _atomic_write_json(
                resolved_checkpoint_path,
                {
                    "schema_version": CHECKPOINT_SCHEMA_VERSION,
                    "status": checkpoint_status,
                    "batch_index": next_batch_idx,
                    "balance_before": balance_before.strip(),
                    "balance_after": effective_balance_after.strip(),
                    "cumulative_credits_consumed": f"{new_cum:.2f}",
                    "max_credits_ceiling": f"{MAX_CREDITS_DECIMAL:.2f}",
                    "history": checkpoint_history,
                    "unit": "hackathon_credits",
                    "inr_credit_equivalence_verified": False,
                    "origin_authenticated": False,
                    "hash_trust_model": HASH_TRUST_MODEL,
                    "credit_check_enforcement": "detection_only_post_request",
                    "detection_only_note": DETECTION_ONLY_BUDGET_NOTE,
                    "updated_utc": completed_at_utc,
                },
            )
        return summary


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="ConformaIndic hardened controlled API pilot (Diff B + CP17-R1/R2/R3; Token Factory struck)."
    )
    ap.add_argument(
        "--init-ledger",
        action="store_true",
        help="Explicitly initialize persistent budget ledger and anchor sidecar (refuses overwrite).",
    )
    ap.add_argument(
        "--probe",
        action="store_true",
        help="CP17-R1 single-call Prism connectivity/schema/billing-observation smoke probe (max 1 attempt, 0 retries).",
    )
    ap.add_argument(
        "--probe-receipt-path",
        type=Path,
        default=DEFAULT_PROBE_RECEIPT_PATH,
        help=f"Sanitized probe receipt JSON path (default: {DEFAULT_PROBE_RECEIPT_PATH}).",
    )
    ap.add_argument(
        "--balance-before",
        type=str,
        default=None,
        help="Dashboard credit balance before run (live runs strictly require exact 2dp, e.g. 100.00).",
    )
    ap.add_argument(
        "--balance-after",
        type=str,
        default=None,
        help="Optional exact 2dp dashboard balance after run/batch for credit-delta verification.",
    )
    ap.add_argument(
        "--confirm-2dp-balance",
        action="store_true",
        help="Confirm balance reading was copied with exact 2 decimal places from dashboard.",
    )
    ap.add_argument(
        "--allow-live",
        action="store_true",
        help="Explicit live execution gate (historical ceiling != live permission).",
    )
    ap.add_argument(
        "--already-used-calls",
        type=int,
        default=DEFAULT_ALREADY_USED_CALLS,
        help=f"Historical live calls already counted against cap {MAX_CALLS} (default: {DEFAULT_ALREADY_USED_CALLS}).",
    )
    ap.add_argument(
        "--items-manifest",
        type=Path,
        default=None,
        help=f"Clean MASSIVE train pilot manifest JSON (default: {DEFAULT_MANIFEST_PATH}).",
    )
    ap.add_argument(
        "--massive-data-dir",
        type=Path,
        default=None,
        help=f"Optional local MASSIVE 1.1 data directory for utterance-free manifests (default: {DEFAULT_MASSIVE_DATA_DIR}).",
    )
    ap.add_argument(
        "--log-path",
        type=Path,
        default=DEFAULT_LOG_PATH,
        help=f"Append-only JSONL attempt log path (default: {DEFAULT_LOG_PATH}).",
    )
    ap.add_argument(
        "--report-path",
        type=Path,
        default=DEFAULT_REPORT_PATH,
        help=f"Sanitized run summary JSON path (default: {DEFAULT_REPORT_PATH}).",
    )
    ap.add_argument(
        "--budget-ledger",
        type=Path,
        default=DEFAULT_LEDGER_PATH,
        help=f"Persistent cumulative budget ledger JSON path (default: {DEFAULT_LEDGER_PATH}).",
    )
    ap.add_argument(
        "--account-lock-path",
        type=Path,
        default=DEFAULT_ACCOUNT_LOCK_PATH,
        help=f"Shared account-level local live execution lock path (default: {DEFAULT_ACCOUNT_LOCK_PATH}).",
    )
    ap.add_argument(
        "--batch-max-new-attempts",
        type=int,
        default=None,
        help="CP17-R3 max new outbound attempts for this batch before pausing at a billing checkpoint (e.g. 8).",
    )
    ap.add_argument(
        "--checkpoint-file",
        type=Path,
        default=DEFAULT_CHECKPOINT_PATH,
        help=f"CP17-R3 billing checkpoint state JSON path (default: {DEFAULT_CHECKPOINT_PATH}).",
    )
    ap.add_argument(
        "--ack-checkpoint",
        action="store_true",
        help="Explicitly acknowledge/close an unresolved checkpoint using exact 2dp --balance-after.",
    )
    ap.add_argument(
        "--ack-sub-resolution-debit",
        action="store_true",
        help="Explicitly acknowledge that a 0.00 credit debit is sub-resolution only.",
    )
    ap.add_argument(
        "--ack-detection-only-budget",
        action="store_true",
        help="Explicitly acknowledge post-request credit balance checks are detection-only.",
    )
    ap.add_argument(
        "--expected-no-concurrent-activity",
        action="store_true",
        help="Owner attestation that no external activity shares the Sarvam account during this run.",
    )
    ap.add_argument(
        "--max-retries",
        type=int,
        default=0,
        help=f"Bounded retries on HTTP 429/502/503 only (0..{MAX_BOUNDED_RETRIES}; default 0).",
    )
    ap.add_argument("--dry-run", action="store_true", help="Print plan & hashes only; zero network calls.")
    args = ap.parse_args(argv)

    if args.init_ledger:
        if args.probe:
            sys.exit("STOP: --init-ledger cannot be combined with --probe.")
        try:
            state = init_pilot_ledger(
                budget_ledger_path=args.budget_ledger,
                log_path=args.log_path,
                already_used_calls=args.already_used_calls,
            )
        except (PrismClientError, ValueError) as exc:
            sys.exit(f"STOP: {exc}")
        print(
            f"Initialized pilot budget ledger: {args.budget_ledger} "
            f"(ledger_id={state['ledger_id']}, historical={state['historical_calls']}, cap={state['hard_cap_calls']})"
        )
        return 0

    if not args.balance_before:
        sys.exit("STOP: --balance-before is required (unless using --init-ledger).")

    if args.probe:
        if args.batch_max_new_attempts is not None:
            sys.exit("STOP: --probe is strictly single-call (max 1 attempt) and cannot use --batch-max-new-attempts.")
        if args.max_retries != 0:
            sys.exit("STOP: --probe strictly forbids retries (--max-retries must be 0).")
        try:
            receipt = run_prism_probe(
                balance_before=args.balance_before,
                balance_after=args.balance_after,
                confirm_2dp_balance=args.confirm_2dp_balance,
                ack_detection_only_budget=args.ack_detection_only_budget,
                ack_sub_resolution_debit=args.ack_sub_resolution_debit,
                allow_live=args.allow_live,
                dry_run=args.dry_run,
                already_used_calls=args.already_used_calls,
                items_manifest=args.items_manifest,
                massive_data_dir=args.massive_data_dir,
                log_path=args.log_path,
                receipt_path=args.probe_receipt_path,
                budget_ledger_path=args.budget_ledger,
                account_lock_path=args.account_lock_path,
            )
        except (
            AccountExecutionLockError,
            PrismClientError,
            PrismValidationError,
            ValueError,
            FileNotFoundError,
        ) as exc:
            sys.exit(f"STOP: {exc}")

        item = receipt["probe_item"]
        print(
            f"Prism probe plan: 1 call max (max_new_attempts=1, max_retries=0, "
            f"prior={receipt['historical_calls_already_used']}, cap {receipt['max_cumulative_calls_cap']}), "
            f"item={item['language']}/{item['item_id']}, "
            f"balance-before {receipt['balance_before']}, "
            f"token_factory={receipt['token_factory_phase']}"
        )
        print(f"Purpose: {receipt['purpose_note']}")
        print(f"Sub-resolution: {receipt['sub_resolution_note']}")
        print(
            f"Hashes: prompt={receipt['prompt_sha256'][:12]}... "
            f"taxonomy={receipt['taxonomy_criteria_sha256'][:12]}... "
            f"request_key={item['request_key'][:12]}..."
        )
        print(f"Policy: {receipt['ceiling_policy_note']}")
        if args.dry_run:
            print("Dry run: no calls made.")
            return 0
        print(
            f"Prism probe complete: status={receipt['status']}, "
            f"executed={receipt['calls_executed_session']}, "
            f"receipt={args.probe_receipt_path}"
        )
        return 0

    if not args.dry_run and not args.ack_detection_only_budget:
        sys.exit(
            "STOP: Non-dry-run execution requires --ack-detection-only-budget acknowledging that "
            "post-request credit checks are detection-only."
        )

    try:
        summary = run_pilot(
            balance_before=args.balance_before,
            balance_after=args.balance_after,
            confirm_2dp_balance=args.confirm_2dp_balance,
            allow_live=args.allow_live,
            dry_run=args.dry_run,
            already_used_calls=args.already_used_calls,
            items_manifest=args.items_manifest,
            massive_data_dir=args.massive_data_dir,
            log_path=args.log_path,
            report_path=args.report_path,
            budget_ledger_path=args.budget_ledger,
            account_lock_path=args.account_lock_path,
            batch_max_new_attempts=args.batch_max_new_attempts,
            checkpoint_file=args.checkpoint_file,
            ack_checkpoint=args.ack_checkpoint,
            ack_sub_resolution_debit=args.ack_sub_resolution_debit,
            ack_detection_only_budget=args.ack_detection_only_budget,
            expected_no_concurrent_activity=args.expected_no_concurrent_activity,
            max_retries=args.max_retries,
        )
    except (
        AccountExecutionLockError,
        PrismClientError,
        PrismValidationError,
        ValueError,
        FileNotFoundError,
    ) as exc:
        sys.exit(f"STOP: {exc}")

    print(
        f"Pilot plan: {summary['planned_calls']} calls "
        f"(prior={summary['historical_calls_already_used']}, "
        f"reserve={summary['reserve_calls_after_plan']}, "
        f"cap {summary['max_cumulative_calls_cap']}), "
        f"credit cap {summary['max_credits_ceiling']}, "
        f"balance-before {summary['balance_before']}, "
        f"token_factory={summary['token_factory_phase']}"
    )
    if summary.get("batch_max_new_attempts") is not None:
        print(
            f"Batch checkpointing: max_new_attempts={summary['batch_max_new_attempts']}, "
            f"checkpoint_file={args.checkpoint_file}"
        )
    print(
        f"Hashes: prompt={summary['prompt_sha256'][:12]}... "
        f"taxonomy={summary['taxonomy_criteria_sha256'][:12]}... "
        f"model={summary['model_sha256'][:12]}... "
        f"option_order={summary['option_order_sha256'][:12]}... "
        f"manifest={(summary['dataset_manifest_sha256'][:12] + '...') if summary['dataset_manifest_sha256'] else 'NONE'}"
    )
    print(f"Policy: {summary['ceiling_policy_note']}")
    print(f"Budget enforcement: {summary['detection_only_note']}")
    if args.dry_run:
        if not summary["balance_before_is_exact_2dp"]:
            print(
                f"Note: --balance-before={summary['balance_before']!r} lacks exact 2 decimal places; "
                "non-dry-run execution strictly requires ^\\d+\\.\\d{2}$ and --confirm-2dp-balance."
            )
        print("Dry run: no calls made.")
        return 0

    print(
        f"Pilot execution complete: executed={summary['calls_executed_session']}, "
        f"skipped_resume={summary['calls_skipped_resume']}, "
        f"checkpoint_paused={summary['checkpoint_paused']}, "
        f"cumulative_attempts={summary['cumulative_attempts_total']}/{summary['max_cumulative_calls_cap']}, "
        f"log={summary['log_path']}, report={args.report_path}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
