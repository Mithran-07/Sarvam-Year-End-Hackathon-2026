"""Minimal Sarvam Prism Decisions API client (`POST /v2/systemone`).

No unrelated Sarvam products or `conformaindic.integrations` modules are imported.
Credentials are read solely from the `SARVAM_API_KEY` environment variable
(unless explicitly injected for tests) and are never logged or returned in errors.

Approved Diff A + CP17-R2 hardening:
- Pre-send outbound attempt counting (`calls_attempted`, `attempts_made`, `calls_made`)
  incremented BEFORE transmission so failed requests, retries, and ambiguous
  interrupted requests count against the cap.
- Persistent cumulative JSON budget ledger with:
  - exclusive non-blocking `fcntl.flock` lock (`<ledger>.lock`, `LOCK_EX | LOCK_NB`),
  - explicit `initialize_ledger()` (no silent auto-creation in `reserve_attempt()`
    or `ensure_initialized()`),
  - independent local anchor sidecar (`<ledger>.anchor.json`) with `schema_version`,
    `ledger_id`, `historical_calls`, `max_attempts_seen`, `init_utc`, `updated_utc`,
  - optional JSONL attempt log cross-check catching deleted/reset ledgers,
  - persistent `in_flight_requests` reservation tracking BEFORE network transmission
    so ambiguous interrupted requests are detected fail-closed and NEVER auto-replayed.
- Strict HTTPS Sarvam endpoint validation (`validate_sarvam_live_url`: `https://api.sarvam.ai`
  only, port `None`/`443`), `follow_redirects=False` on owned and injected clients,
  and explicit HTTP `3xx` redirect rejection (scrubbed `PrismAPIError`, zero redirect following).
- Full option probability vector preservation (all 60 intents; never truncated to top-k).
- Canonical SHA-256 hashes for prompt text, taxonomy criteria text, model ID, and
  option ordering.
- Bounded retry ONLY on definite HTTP 429/502/503 (each retry counted pre-send against cap)
  and immediate fail-closed stop on 3xx/401/402/403 or schema validation failure.
- `trust_env=False` default, strict `allow_live` / `MockTransport` offline gate, and
  raw + URL-encoded secret scrubbing across error messages and structured attributes.
"""

from __future__ import annotations

import errno
import fcntl
import hashlib
import ipaddress
import json
import os
import time
import urllib.parse
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterator, Literal, Mapping, Sequence

import httpx

from conformaindic.validation import (
    MAX_CHOICE_OPTIONS,
    MIN_CHOICE_OPTIONS,
    ValidatedChoiceDecision,
    validate_choice_response,
)

DEFAULT_BASE_URL = "https://api.sarvam.ai"
ALLOWED_SARVAM_HOSTS: frozenset[str] = frozenset({"api.sarvam.ai"})
DECISIONS_PATH = "/v2/systemone"
DEFAULT_MODEL = "sarvam-prism"
HARD_MAX_CALLS = 48
DEFAULT_HISTORICAL_CALLS = 1  # Day 1 live smoke call (results/live_day1_smoke.json)
MAX_BOUNDED_RETRIES = 2
RETRYABLE_STATUS_CODES: frozenset[int] = frozenset({429, 502, 503})
NON_RETRYABLE_FATAL_STATUS_CODES: frozenset[int] = frozenset({401, 402, 403})
PRISM_INR_PER_1M_INPUT_TOKENS = 4.0
DEFAULT_TIMEOUT_SECONDS = 60.0
BUDGET_LEDGER_SCHEMA_VERSION = "pilot-budget-ledger-v1"
BUDGET_ANCHOR_SCHEMA_VERSION = "pilot-budget-anchor-v1"

LOCAL_LEDGER_TRUST_BOUNDARY_NOTE = (
    "TRUST BOUNDARY: Unsigned local ledger, anchor sidecar, lock, and JSONL files defend "
    "against accidental reuse, crashes, concurrent local processes, and naive deletion/reset. "
    "They CANNOT defeat an operator or process with full write access to the local filesystem, "
    "nor can they prevent or observe external activity sharing the same Sarvam account."
)

DAY1_HISTORICAL_SOURCE: dict[str, Any] = {
    "artifact": "results/live_day1_smoke.json",
    "utc_timestamp": "2026-12-25T16:13:44.743088+00:00",
    "request_id": "recorded-in-local-live-day1-smoke",
    "calls": 1,
}

# JSONL statuses that represent an attempted request on disk (for cross-check vs ledger).
_JSONL_ATTEMPT_STATUSES: frozenset[str] = frozenset(
    {
        "in_flight",
        "ok",
        "error",
        "invalid_response",
        "invalid_vector",
        "budget_cap_reached",
        "ambiguous_interrupted",
    }
)


class PrismClientError(RuntimeError):
    """Base error for Sarvam Prism client operations."""


class PrismLiveBlockedError(PrismClientError):
    """Raised when a non-MockTransport request is attempted with allow_live=False."""


class PrismSecurityError(PrismClientError):
    """Raised when a Sarvam base URL or redirect policy check fails."""


class PrismAuthError(PrismClientError):
    """Raised when SARVAM_API_KEY is missing/empty or rejected with HTTP 401/403."""


class PrismQuotaError(PrismClientError):
    """Raised on HTTP 402 insufficient_quota_error. Never auto-retry."""


class BudgetCapError(PrismClientError):
    """Raised when a configured call cap, ledger cap, or payload-size cap would be exceeded."""


class BudgetLedgerError(BudgetCapError):
    """Raised fail-closed when the persistent cumulative budget ledger is uninitialized/missing/corrupted/tampered."""


class BudgetLedgerLockError(BudgetLedgerError):
    """Raised fail-closed when the persistent budget ledger inter-process lock cannot be acquired."""


class PrismAPIError(PrismClientError):
    """Raised for non-200 HTTP responses from POST /v2/systemone."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int,
        code: str | None = None,
        request_id: str | None = None,
        param: str | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.request_id = request_id
        self.param = param


def _is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_sarvam_live_url(base_url: str) -> str:
    """Strictly validate a Sarvam Prism base URL (`https://api.sarvam.ai` only).

    Rejects:
    - non-`str`, empty, whitespace, control characters, backslashes,
    - user-info (`user:pass@`), query strings (`?`), fragments (`#`),
    - non-empty path (other than `` or `/`),
    - non-`https` scheme,
    - IP literals (IPv4/IPv6), trailing-dot hostnames, subdomains, arbitrary hosts,
    - ports other than `None` or `443`, or malformed URLs/ports.

    Returns normalized `"https://api.sarvam.ai"` without trailing slash.
    Error messages never echo credentials or user-info.
    """
    if not isinstance(base_url, str) or not base_url:
        raise PrismSecurityError("Sarvam base_url must be a non-empty string.")
    if any(ch.isspace() or ord(ch) < 0x20 or ord(ch) == 0x7F for ch in base_url):
        raise PrismSecurityError("Sarvam base_url must not contain whitespace or control characters.")
    if "\\" in base_url:
        raise PrismSecurityError("Sarvam base_url must not contain backslashes.")
    if "?" in base_url or "#" in base_url:
        raise PrismSecurityError("Sarvam base_url must not contain query strings or fragments.")

    try:
        parsed = urllib.parse.urlsplit(base_url)
    except ValueError:
        raise PrismSecurityError("Sarvam base_url is malformed.") from None

    if parsed.scheme != "https":
        raise PrismSecurityError("Sarvam base_url must use exact lowercase 'https' scheme.")
    if parsed.username is not None or parsed.password is not None or "@" in parsed.netloc:
        raise PrismSecurityError("Sarvam base_url must not contain user-info credentials.")
    if parsed.query or parsed.fragment:
        raise PrismSecurityError("Sarvam base_url must not contain query strings or fragments.")
    if parsed.path not in ("", "/"):
        raise PrismSecurityError("Sarvam base_url must not contain a non-root path.")

    try:
        port = parsed.port
    except ValueError:
        raise PrismSecurityError("Sarvam base_url contains a malformed port.") from None
    if port not in (None, 443):
        raise PrismSecurityError(f"Sarvam base_url port must be 443 or omitted; got {port!r}.")

    hostname = parsed.hostname
    if not hostname:
        raise PrismSecurityError("Sarvam base_url is missing a hostname.")
    if hostname.endswith("."):
        raise PrismSecurityError("Sarvam base_url must not use a trailing-dot hostname.")
    try:
        ipaddress.ip_address(hostname)
    except ValueError:
        pass
    else:
        raise PrismSecurityError("Sarvam base_url must not be an IP address literal.")

    normalized_host = hostname.lower()
    if normalized_host not in ALLOWED_SARVAM_HOSTS:
        raise PrismSecurityError(
            f"Disallowed Sarvam base_url host {normalized_host!r}; "
            f"allowed hosts: {sorted(ALLOWED_SARVAM_HOSTS)}."
        )

    return f"https://{normalized_host}"


def canonical_sha256(obj: Any) -> str:
    """Compute a deterministic SHA-256 hex digest over canonical JSON."""
    payload = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def scrub_secret_value(message: str, secret: str | None) -> str:
    """Redact raw and URL-encoded forms of an API key from strings."""
    if not secret:
        return message
    out = message.replace(secret, "[REDACTED]")
    quoted = urllib.parse.quote(secret, safe="")
    if quoted and quoted != secret:
        out = out.replace(quoted, "[REDACTED]")
    quoted_plus = urllib.parse.quote_plus(secret)
    if quoted_plus and quoted_plus not in (secret, quoted):
        out = out.replace(quoted_plus, "[REDACTED]")
    return out


def is_mock_http_client(http_client: httpx.Client | None) -> bool:
    """Return True strictly when `http_client` is backed exclusively by `httpx.MockTransport`."""
    if http_client is None or not isinstance(http_client, httpx.Client):
        return False
    transport = getattr(http_client, "_transport", None)
    if not isinstance(transport, httpx.MockTransport):
        return False
    mounts = getattr(http_client, "_mounts", None)
    if isinstance(mounts, dict):
        for mounted in mounts.values():
            if mounted is not None and not isinstance(mounted, httpx.MockTransport):
                return False
    return True


def make_offline_mock_client(
    handler: Callable[[httpx.Request], httpx.Response],
    *,
    timeout_s: float = DEFAULT_TIMEOUT_SECONDS,
) -> httpx.Client:
    """Construct a controlled offline `httpx.Client` with `MockTransport`, `trust_env=False`, and `follow_redirects=False`."""
    return httpx.Client(
        transport=httpx.MockTransport(handler),
        timeout=timeout_s,
        trust_env=False,
        follow_redirects=False,
    )


@dataclass(frozen=True)
class RequestContractHashes:
    """Canonical SHA-256 hashes binding prompt, taxonomy criteria, model, and option order."""

    prompt_sha256: str
    taxonomy_criteria_sha256: str
    model_sha256: str
    option_order_sha256: str
    request_contract_sha256: str

    def to_dict(self) -> dict[str, str]:
        return {
            "prompt_sha256": self.prompt_sha256,
            "taxonomy_criteria_sha256": self.taxonomy_criteria_sha256,
            "model_sha256": self.model_sha256,
            "option_order_sha256": self.option_order_sha256,
            "request_contract_sha256": self.request_contract_sha256,
        }


def compute_request_hashes(
    *,
    model: str,
    question_id: str,
    instructions: str | None,
    criteria: Mapping[str, str],
    option_order: Sequence[str] | None = None,
) -> RequestContractHashes:
    """Compute canonical SHA-256 hashes for prompt text, taxonomy criteria, model ID, and option order."""
    ordered_options = list(criteria.keys()) if option_order is None else list(option_order)
    if set(ordered_options) != set(criteria.keys()) or len(ordered_options) != len(criteria):
        raise ValueError("option_order must be a permutation of criteria keys.")
    criteria_dict = {k: str(criteria[k]) for k in ordered_options}

    prompt_sha256 = canonical_sha256(
        {
            "question_id": question_id,
            "instructions": instructions,
        }
    )
    taxonomy_criteria_sha256 = canonical_sha256(criteria_dict)
    model_sha256 = hashlib.sha256(model.encode("utf-8")).hexdigest()
    option_order_sha256 = canonical_sha256(ordered_options)
    request_contract_sha256 = canonical_sha256(
        {
            "model": model,
            "question_id": question_id,
            "instructions": instructions,
            "criteria": criteria_dict,
            "option_order": ordered_options,
        }
    )
    return RequestContractHashes(
        prompt_sha256=prompt_sha256,
        taxonomy_criteria_sha256=taxonomy_criteria_sha256,
        model_sha256=model_sha256,
        option_order_sha256=option_order_sha256,
        request_contract_sha256=request_contract_sha256,
    )


@dataclass(frozen=True)
class PrismCallMetadata:
    """Sanitized response provenance and hash metadata for a completed Prism call."""

    source_kind: Literal["live_api", "offline_fixture"]
    request_id: str | None
    raw_response_sha256: str
    utc_timestamp: str
    latency_s: float
    attempts_used_for_call: int
    cumulative_attempts: int
    contract_hashes: RequestContractHashes
    full_probabilities_count: int
    attempt_id: str | None = None
    request_id_source: Literal["http_header_x_request_id", "json_body_fallback", "none"] = "none"

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_kind": self.source_kind,
            "request_id": self.request_id,
            "request_id_source": self.request_id_source,
            "raw_response_sha256": self.raw_response_sha256,
            "utc_timestamp": self.utc_timestamp,
            "latency_s": self.latency_s,
            "attempts_used_for_call": self.attempts_used_for_call,
            "cumulative_attempts": self.cumulative_attempts,
            "contract_hashes": self.contract_hashes.to_dict(),
            "full_probabilities_count": self.full_probabilities_count,
            "attempt_id": self.attempt_id,
        }


def _atomic_write_json(path: Path, payload: Mapping[str, Any]) -> None:
    """Write JSON atomically using temp file + flush() + os.fsync() + os.replace()."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.{os.getpid()}.{time.monotonic_ns()}.tmp")
    encoded = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    try:
        with tmp_path.open("w", encoding="utf-8") as fh:
            fh.write(encoded)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, path)
        try:
            dir_fd = os.open(str(path.parent), os.O_RDONLY)
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
        except OSError:
            pass
    except Exception:
        try:
            if tmp_path.exists():
                tmp_path.unlink()
        except OSError:
            pass
        raise


def _count_jsonl_attempts(path: Path) -> tuple[int, set[str]]:
    """Inspect an attempt JSONL file fail-closed and return distinct attempted keys and unresolved in_flight keys.

    Each distinct `request_key` with an attempt status counts as at least 1 attempt in the ledger.
    Rows without a string `request_key` are counted individually.
    """
    distinct_keys: set[str] = set()
    anonymous_count = 0
    in_flight_keys: set[str] = set()
    terminal_keys: set[str] = set()
    with path.open("r", encoding="utf-8") as fh:
        for lineno, raw_line in enumerate(fh, 1):
            stripped = raw_line.strip()
            if not stripped:
                continue
            try:
                row = json.loads(stripped)
            except ValueError as exc:
                raise BudgetLedgerError(
                    f"Corrupted JSONL attempt log at {path}:{lineno} (fail-closed): {exc}"
                ) from None
            if not isinstance(row, dict):
                raise BudgetLedgerError(f"JSONL line {path}:{lineno} must be a JSON object.")
            status = row.get("status")
            req_key = row.get("request_key")
            if status in _JSONL_ATTEMPT_STATUSES:
                if isinstance(req_key, str) and req_key:
                    distinct_keys.add(req_key)
                else:
                    anonymous_count += 1
            if isinstance(req_key, str) and req_key:
                if status == "in_flight":
                    in_flight_keys.add(req_key)
                elif status in ("ok", "error", "invalid_response", "invalid_vector"):
                    terminal_keys.add(req_key)
    unresolved_in_flight = in_flight_keys - terminal_keys
    return len(distinct_keys) + anonymous_count, unresolved_in_flight


class PersistentBudgetLedger:
    """Fail-closed persistent JSON ledger tracking cumulative Prism outbound attempts.

    Features (CP17-R2):
    - Exclusive non-blocking inter-process lock (`<ledger>.lock`, `fcntl.flock(LOCK_EX | LOCK_NB)`).
    - Explicit `initialize_ledger()` (refuses silent auto-creation or overwrite).
    - Independent local anchor sidecar (`<ledger>.anchor.json`) guarding against naive
      deletion, rollback, or downward tampering.
    - Optional JSONL attempt log cross-check (`jsonl_log_path`).
    - Pre-send `in_flight_requests` tracking so ambiguous interrupted requests are
      detected fail-closed and NEVER auto-replayed.
    """

    def __init__(
        self,
        path: Path | str,
        *,
        hard_cap_calls: int = HARD_MAX_CALLS,
        historical_calls: int = DEFAULT_HISTORICAL_CALLS,
        jsonl_log_path: Path | str | None = None,
    ) -> None:
        if not _is_strict_int(hard_cap_calls) or not (1 <= hard_cap_calls <= HARD_MAX_CALLS):
            raise ValueError(f"hard_cap_calls must be an integer in 1..{HARD_MAX_CALLS}.")
        if not _is_strict_int(historical_calls) or not (0 <= historical_calls <= hard_cap_calls):
            raise ValueError(
                f"historical_calls must be an integer in 0..{hard_cap_calls}; got {historical_calls!r}."
            )
        self.path = Path(path)
        self.lock_path = self.path.with_name(f"{self.path.name}.lock")
        self.anchor_path = self.path.with_name(f"{self.path.name}.anchor.json")
        self.jsonl_log_path = Path(jsonl_log_path) if jsonl_log_path is not None else None
        self.hard_cap_calls = hard_cap_calls
        self.historical_calls = historical_calls

    @contextmanager
    def _acquire_lock(self) -> Iterator[None]:
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(str(self.lock_path), os.O_CREAT | os.O_RDWR, 0o600)
        except OSError as exc:
            raise BudgetLedgerLockError(
                f"Failed to open budget ledger lock {self.lock_path}: {exc}"
            ) from None
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            holder = ""
            if exc.errno in (errno.EACCES, errno.EAGAIN):
                try:
                    os.lseek(fd, 0, os.SEEK_SET)
                    holder = os.read(fd, 1024).decode("utf-8", errors="replace").strip()
                except OSError:
                    holder = "unknown"
            try:
                os.close(fd)
            except OSError:
                pass
            if exc.errno in (errno.EACCES, errno.EAGAIN):
                raise BudgetLedgerLockError(
                    f"Budget ledger lock {self.lock_path} is held by another process ({holder or 'unknown'}). "
                    "Refusing concurrent access."
                ) from None
            raise BudgetLedgerLockError(
                f"Failed to acquire budget ledger lock {self.lock_path}: {exc}"
            ) from None

        try:
            meta = (
                json.dumps(
                    {"pid": os.getpid(), "locked_utc": datetime.now(timezone.utc).isoformat()},
                    sort_keys=True,
                )
                + "\n"
            ).encode("utf-8")
            os.lseek(fd, 0, os.SEEK_SET)
            os.ftruncate(fd, 0)
            os.write(fd, meta)
            yield
        finally:
            try:
                os.lseek(fd, 0, os.SEEK_SET)
                os.ftruncate(fd, 0)
            except OSError:
                pass
            try:
                fcntl.flock(fd, fcntl.LOCK_UN)
            except OSError:
                pass
            try:
                os.close(fd)
            except OSError:
                pass

    def _validate_state(self, data: Any) -> dict[str, Any]:
        if not isinstance(data, dict):
            raise BudgetLedgerError("Budget ledger must be a JSON object (fail-closed).")
        if data.get("schema_version") != BUDGET_LEDGER_SCHEMA_VERSION:
            raise BudgetLedgerError(
                f"Unsupported or corrupted budget ledger schema_version={data.get('schema_version')!r}."
            )
        hard_cap = data.get("hard_cap_calls")
        historical = data.get("historical_calls")
        attempts_recorded = data.get("attempts_recorded")
        total_attempts = data.get("total_attempts")
        for field_name, val in (
            ("hard_cap_calls", hard_cap),
            ("historical_calls", historical),
            ("attempts_recorded", attempts_recorded),
            ("total_attempts", total_attempts),
        ):
            if not _is_strict_int(val):
                raise BudgetLedgerError(
                    f"Budget ledger field {field_name!r} must be a strict integer; got {val!r}."
                )
        if not (1 <= hard_cap <= HARD_MAX_CALLS):
            raise BudgetLedgerError(
                f"Budget ledger hard_cap_calls={hard_cap} exceeds HARD_MAX_CALLS={HARD_MAX_CALLS}."
            )
        if historical < 0 or attempts_recorded < 0 or total_attempts < 0:
            raise BudgetLedgerError("Budget ledger counts cannot be negative.")
        if historical < self.historical_calls:
            raise BudgetLedgerError(
                f"Budget ledger historical_calls={historical} is below required baseline "
                f"{self.historical_calls} (refusing downward tamper)."
            )
        if total_attempts != historical + attempts_recorded:
            raise BudgetLedgerError(
                f"Budget ledger integrity mismatch: total_attempts={total_attempts} != "
                f"historical_calls({historical}) + attempts_recorded({attempts_recorded})."
            )
        ledger_id = data.get("ledger_id")
        if ledger_id is not None and (not isinstance(ledger_id, str) or not ledger_id.strip()):
            raise BudgetLedgerError("Budget ledger field 'ledger_id' must be a non-empty string.")
        in_flight = data.get("in_flight_requests", {})
        if not isinstance(in_flight, dict):
            raise BudgetLedgerError("Budget ledger field 'in_flight_requests' must be a JSON object.")
        for aid, entry in in_flight.items():
            if not isinstance(aid, str) or not aid or not isinstance(entry, dict):
                raise BudgetLedgerError("Budget ledger 'in_flight_requests' entries must be objects keyed by id.")
            if entry.get("status") != "in_flight":
                raise BudgetLedgerError(
                    f"Budget ledger in_flight_requests[{aid!r}] has invalid status={entry.get('status')!r}."
                )
        return dict(data)

    def _validate_anchor(self, data: Any) -> dict[str, Any]:
        if not isinstance(data, dict):
            raise BudgetLedgerError("Budget ledger anchor sidecar must be a JSON object (fail-closed).")
        if data.get("schema_version") != BUDGET_ANCHOR_SCHEMA_VERSION:
            raise BudgetLedgerError(
                f"Unsupported or corrupted budget anchor schema_version={data.get('schema_version')!r}."
            )
        ledger_id = data.get("ledger_id")
        if not isinstance(ledger_id, str) or not ledger_id.strip():
            raise BudgetLedgerError("Budget anchor 'ledger_id' must be a non-empty string.")
        historical = data.get("historical_calls")
        max_seen = data.get("max_attempts_seen")
        if not _is_strict_int(historical) or historical < 0:
            raise BudgetLedgerError(
                f"Budget anchor 'historical_calls' must be a non-negative integer; got {historical!r}."
            )
        if not _is_strict_int(max_seen) or max_seen < historical:
            raise BudgetLedgerError(
                f"Budget anchor 'max_attempts_seen'={max_seen!r} is invalid or below historical_calls={historical}."
            )
        return dict(data)

    def _initial_state(self, *, ledger_id: str, now_utc: str) -> tuple[dict[str, Any], dict[str, Any]]:
        sources = [dict(DAY1_HISTORICAL_SOURCE)] if self.historical_calls >= 1 else []
        ledger_state: dict[str, Any] = {
            "schema_version": BUDGET_LEDGER_SCHEMA_VERSION,
            "ledger_id": ledger_id,
            "hard_cap_calls": self.hard_cap_calls,
            "historical_calls": self.historical_calls,
            "historical_sources": sources,
            "attempts_recorded": 0,
            "total_attempts": self.historical_calls,
            "last_request_key": None,
            "last_attempt_id": None,
            "last_model": None,
            "in_flight_requests": {},
            "completed_request_keys": [],
            "ceiling_note": (
                "Historical ceiling (48 cumulative calls / 5 hackathon credits) != live execution permission."
            ),
            "trust_boundary_note": LOCAL_LEDGER_TRUST_BOUNDARY_NOTE,
            "init_utc": now_utc,
            "updated_utc": now_utc,
        }
        anchor_state: dict[str, Any] = {
            "schema_version": BUDGET_ANCHOR_SCHEMA_VERSION,
            "ledger_id": ledger_id,
            "historical_calls": self.historical_calls,
            "max_attempts_seen": self.historical_calls,
            "init_utc": now_utc,
            "updated_utc": now_utc,
            "trust_boundary_note": LOCAL_LEDGER_TRUST_BOUNDARY_NOTE,
        }
        return ledger_state, anchor_state

    def _read_and_cross_check_unlocked(self) -> tuple[dict[str, Any], dict[str, Any]]:
        ledger_exists = self.path.is_file()
        anchor_exists = self.anchor_path.is_file()
        jsonl_exists = self.jsonl_log_path is not None and self.jsonl_log_path.is_file()

        if not ledger_exists:
            if anchor_exists:
                raise BudgetLedgerError(
                    f"Budget ledger {self.path} is MISSING while anchor sidecar {self.anchor_path} exists "
                    "(possible deletion/reset; fail-closed). "
                    f"{LOCAL_LEDGER_TRUST_BOUNDARY_NOTE}"
                )
            if jsonl_exists:
                raise BudgetLedgerError(
                    f"Budget ledger {self.path} is MISSING while attempt log {self.jsonl_log_path} exists "
                    "(possible deletion/reset; fail-closed). "
                    f"{LOCAL_LEDGER_TRUST_BOUNDARY_NOTE}"
                )
            raise BudgetLedgerError(
                f"Budget ledger {self.path} is uninitialized. Explicit initialization via "
                "initialize_ledger() or `python3 src/pilot.py --init-ledger` is required before non-dry-run execution."
            )

        if not anchor_exists:
            raise BudgetLedgerError(
                f"Budget ledger anchor sidecar {self.anchor_path} is missing while ledger {self.path} exists "
                "(fail-closed). Refusing execution without matching anchor."
            )

        try:
            raw_ledger = self.path.read_text(encoding="utf-8")
            parsed_ledger = json.loads(raw_ledger)
        except (OSError, ValueError) as exc:
            raise BudgetLedgerError(f"Failed to read/parse budget ledger {self.path}: {exc}") from None
        ledger = self._validate_state(parsed_ledger)

        try:
            raw_anchor = self.anchor_path.read_text(encoding="utf-8")
            parsed_anchor = json.loads(raw_anchor)
        except (OSError, ValueError) as exc:
            raise BudgetLedgerError(f"Failed to read/parse budget anchor {self.anchor_path}: {exc}") from None
        anchor = self._validate_anchor(parsed_anchor)

        if ledger.get("ledger_id") != anchor.get("ledger_id"):
            raise BudgetLedgerError(
                f"Budget ledger/anchor ledger_id mismatch: ledger={ledger.get('ledger_id')!r} "
                f"vs anchor={anchor.get('ledger_id')!r} (possible replacement/reset; fail-closed)."
            )
        if ledger["historical_calls"] < anchor["historical_calls"]:
            raise BudgetLedgerError(
                f"Budget ledger historical_calls={ledger['historical_calls']} dropped below "
                f"anchor historical_calls={anchor['historical_calls']} (fail-closed)."
            )
        if ledger["total_attempts"] < anchor["max_attempts_seen"]:
            raise BudgetLedgerError(
                f"Budget ledger total_attempts={ledger['total_attempts']} dropped below "
                f"anchor max_attempts_seen={anchor['max_attempts_seen']} (possible rollback/reset; fail-closed)."
            )

        if jsonl_exists and self.jsonl_log_path is not None:
            jsonl_count, _unresolved = _count_jsonl_attempts(self.jsonl_log_path)
            min_expected = ledger["historical_calls"] + jsonl_count
            if ledger["total_attempts"] < min_expected:
                raise BudgetLedgerError(
                    f"Budget ledger total_attempts={ledger['total_attempts']} is below "
                    f"historical_calls({ledger['historical_calls']}) + JSONL distinct attempts({jsonl_count})="
                    f"{min_expected} (possible ledger rollback/tampering; fail-closed)."
                )

        return ledger, anchor

    def initialize_ledger(self, *, overwrite: bool = False) -> dict[str, Any]:
        """Explicitly initialize the persistent ledger AND independent anchor sidecar.

        Refuses to overwrite an existing ledger or initialize when an anchor sidecar
        or attempt JSONL log already exists (unless `overwrite=True` is explicitly
        passed by a caller that has verified safety — CLI never passes `overwrite=True`).
        """
        with self._acquire_lock():
            if not overwrite:
                if self.path.exists():
                    raise BudgetLedgerError(
                        f"Refusing to overwrite existing budget ledger at {self.path}."
                    )
                if self.anchor_path.exists():
                    raise BudgetLedgerError(
                        f"Refusing to initialize budget ledger: anchor sidecar already exists at {self.anchor_path} "
                        "(ledger may have been deleted; fail-closed)."
                    )
                if self.jsonl_log_path is not None and self.jsonl_log_path.exists():
                    raise BudgetLedgerError(
                        f"Refusing to initialize budget ledger: attempt log already exists at {self.jsonl_log_path} "
                        "(ledger may have been deleted; fail-closed)."
                    )
            now_utc = datetime.now(timezone.utc).isoformat()
            ledger_id = uuid.uuid4().hex
            ledger_state, anchor_state = self._initial_state(ledger_id=ledger_id, now_utc=now_utc)
            # Write anchor first so crash between writes fails closed instead of leaving an unanchored ledger.
            _atomic_write_json(self.anchor_path, anchor_state)
            _atomic_write_json(self.path, ledger_state)
            return ledger_state

    def read_state(self) -> dict[str, Any]:
        """Read and strictly validate the existing ledger + anchor (+ optional JSONL); fail closed."""
        with self._acquire_lock():
            ledger, _anchor = self._read_and_cross_check_unlocked()
            return ledger

    def read_anchor(self) -> dict[str, Any]:
        """Read and strictly validate the anchor sidecar."""
        with self._acquire_lock():
            _ledger, anchor = self._read_and_cross_check_unlocked()
            return anchor

    def ensure_initialized(self) -> dict[str, Any]:
        """Validate that the ledger has already been explicitly initialized (NEVER auto-creates)."""
        return self.read_state()

    def get_in_flight_requests(self) -> dict[str, dict[str, Any]]:
        """Return a copy of currently unresolved `in_flight` attempt entries."""
        state = self.read_state()
        raw = state.get("in_flight_requests", {})
        return {str(k): dict(v) for k, v in raw.items()}

    def check_no_ambiguous_in_flight(self) -> None:
        """Fail closed if any ambiguous `in_flight` attempt exists in ledger or JSONL."""
        with self._acquire_lock():
            ledger, _anchor = self._read_and_cross_check_unlocked()
            in_flight = ledger.get("in_flight_requests", {})
            if in_flight:
                keys = sorted(
                    {
                        str(entry.get("request_key") or aid)
                        for aid, entry in in_flight.items()
                    }
                )
                raise BudgetLedgerError(
                    f"Ambiguous interrupted in_flight request(s) detected in ledger ({keys}). "
                    "These attempts are treated as CONSUMED and MUST NOT be auto-replayed on resume. "
                    "Inspect provider logs and reconcile manually before continuing."
                )
            if self.jsonl_log_path is not None and self.jsonl_log_path.is_file():
                _count, unresolved = _count_jsonl_attempts(self.jsonl_log_path)
                if unresolved:
                    raise BudgetLedgerError(
                        f"Ambiguous interrupted in_flight request(s) detected in JSONL log "
                        f"({sorted(unresolved)}). These attempts are treated as CONSUMED and "
                        "MUST NOT be auto-replayed on resume."
                    )

    def remaining_calls(self) -> int:
        state = self.read_state()
        effective_cap = min(state["hard_cap_calls"], self.hard_cap_calls, HARD_MAX_CALLS)
        return max(0, effective_cap - state["total_attempts"])

    def reserve_attempt(
        self,
        *,
        request_key: str | None = None,
        model: str = DEFAULT_MODEL,
        attempt_id: str | None = None,
    ) -> dict[str, Any]:
        """Atomically reserve one outbound attempt with `status='in_flight'` BEFORE transmission."""
        with self._acquire_lock():
            state, anchor = self._read_and_cross_check_unlocked()
            effective_cap = min(state["hard_cap_calls"], self.hard_cap_calls, HARD_MAX_CALLS)
            if state["total_attempts"] >= effective_cap:
                raise BudgetCapError(
                    f"Refusing request: persistent cumulative attempt cap reached "
                    f"({state['total_attempts']}/{effective_cap}, incl. {state['historical_calls']} historical)."
                )
            next_attempts_recorded = state["attempts_recorded"] + 1
            next_total = state["historical_calls"] + next_attempts_recorded
            if next_total > effective_cap:
                raise BudgetCapError(
                    f"Refusing request: attempt would exceed cumulative cap ({next_total}/{effective_cap})."
                )
            now_utc = datetime.now(timezone.utc).isoformat()
            resolved_attempt_id = attempt_id or uuid.uuid4().hex
            in_flight = dict(state.get("in_flight_requests", {}))
            if resolved_attempt_id in in_flight:
                raise BudgetLedgerError(f"Duplicate in_flight attempt_id={resolved_attempt_id!r}.")
            in_flight[resolved_attempt_id] = {
                "attempt_id": resolved_attempt_id,
                "request_key": request_key,
                "model": model,
                "status": "in_flight",
                "attempt_number": next_total,
                "reserved_utc": now_utc,
            }

            updated = dict(state)
            updated["hard_cap_calls"] = effective_cap
            updated["attempts_recorded"] = next_attempts_recorded
            updated["total_attempts"] = next_total
            updated["last_request_key"] = request_key
            updated["last_attempt_id"] = resolved_attempt_id
            updated["last_model"] = model
            updated["in_flight_requests"] = in_flight
            updated["updated_utc"] = now_utc

            updated_anchor = dict(anchor)
            updated_anchor["max_attempts_seen"] = max(anchor["max_attempts_seen"], next_total)
            updated_anchor["updated_utc"] = now_utc

            # Persist anchor high-water mark first, then ledger with in_flight reservation.
            _atomic_write_json(self.anchor_path, updated_anchor)
            _atomic_write_json(self.path, updated)
            return updated

    def mark_attempt_finished(
        self,
        attempt_id: str,
        *,
        status: str,
        request_id: str | None = None,
    ) -> dict[str, Any]:
        """Clear a definite-outcome attempt from `in_flight_requests`.

        MUST ONLY be called after receiving a definite HTTP response or durably
        persisting the final receipt. NEVER call on transport errors, timeouts,
        or crashes where execution outcome is ambiguous.
        """
        if not isinstance(attempt_id, str) or not attempt_id:
            raise ValueError("attempt_id must be a non-empty string.")
        if not isinstance(status, str) or not status:
            raise ValueError("status must be a non-empty string.")
        with self._acquire_lock():
            state, _anchor = self._read_and_cross_check_unlocked()
            in_flight = dict(state.get("in_flight_requests", {}))
            entry = in_flight.pop(attempt_id, None)
            if entry is None:
                raise BudgetLedgerError(
                    f"Cannot mark attempt_id={attempt_id!r} finished: not present in in_flight_requests."
                )
            now_utc = datetime.now(timezone.utc).isoformat()
            updated = dict(state)
            updated["in_flight_requests"] = in_flight
            if status == "completed" and isinstance(entry.get("request_key"), str) and entry["request_key"]:
                completed = list(state.get("completed_request_keys", []))
                if entry["request_key"] not in completed:
                    completed.append(entry["request_key"])
                updated["completed_request_keys"] = completed
            updated["last_completed_attempt"] = {
                "attempt_id": attempt_id,
                "request_key": entry.get("request_key"),
                "status": status,
                "request_id": request_id,
                "finished_utc": now_utc,
            }
            updated["updated_utc"] = now_utc
            _atomic_write_json(self.path, updated)
            return updated


def build_choice_request(
    state: str | dict[str, Any] | list[Any],
    *,
    question_id: str,
    criteria: Mapping[str, str],
    instructions: str | None = None,
    model: str = DEFAULT_MODEL,
) -> dict[str, Any]:
    """Build a verified POST /v2/systemone payload with a single `choice` question."""
    if state is None:
        raise ValueError("state must not be None (empty string is allowed).")
    if not isinstance(question_id, str) or not question_id.strip():
        raise ValueError("question_id must be a non-empty string.")
    if not isinstance(criteria, Mapping) or not (
        MIN_CHOICE_OPTIONS <= len(criteria) <= MAX_CHOICE_OPTIONS
    ):
        raise ValueError(
            f"criteria must map {MIN_CHOICE_OPTIONS}..{MAX_CHOICE_OPTIONS} option IDs to descriptions."
        )

    question: dict[str, Any] = {
        "type": "choice",
        "criteria": dict(criteria),
    }
    if instructions is not None:
        question["instructions"] = instructions

    return {
        "model": model,
        "state": state,
        "questions": {question_id: question},
    }


def _extract_error_fields(response: httpx.Response) -> tuple[str | None, str | None, str | None, str]:
    """Parse Sarvam V2ErrorObject without exposing headers or credentials."""
    try:
        body = response.json()
    except ValueError:
        text = response.text.strip()[:300]
        return None, None, None, text or f"HTTP {response.status_code}"

    if isinstance(body, dict):
        err = body.get("error")
        if isinstance(err, dict):
            return (
                err.get("code") if isinstance(err.get("code"), str) else None,
                err.get("request_id") if isinstance(err.get("request_id"), str) else None,
                err.get("param") if isinstance(err.get("param"), str) else None,
                str(err.get("message") or f"HTTP {response.status_code}"),
            )
    return None, None, None, f"HTTP {response.status_code}"


class SarvamPrismClient:
    """Bounded, fail-closed synchronous client for Sarvam Prism (`POST /v2/systemone`)."""

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        model: str = DEFAULT_MODEL,
        timeout_s: float = DEFAULT_TIMEOUT_SECONDS,
        max_calls: int = 4,
        max_input_chars: int = 8000,
        http_client: httpx.Client | None = None,
        allow_live: bool = False,
        trust_env: bool = False,
        max_retries: int = 0,
        retry_backoff_s: float = 0.0,
        budget_ledger: PersistentBudgetLedger | Path | str | None = None,
        historical_calls: int = DEFAULT_HISTORICAL_CALLS,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        if not _is_strict_int(max_calls) or not (1 <= max_calls <= HARD_MAX_CALLS):
            raise ValueError(f"max_calls must be an integer in 1..{HARD_MAX_CALLS}.")
        if not _is_strict_int(max_input_chars) or max_input_chars <= 0:
            raise ValueError("max_input_chars must be a positive integer.")
        if not _is_strict_int(max_retries) or not (0 <= max_retries <= MAX_BOUNDED_RETRIES):
            raise ValueError(f"max_retries must be an integer in 0..{MAX_BOUNDED_RETRIES}.")
        if isinstance(retry_backoff_s, bool) or not isinstance(retry_backoff_s, (int, float)) or retry_backoff_s < 0.0:
            raise ValueError("retry_backoff_s must be a non-negative number.")

        # Always strictly validate base_url so credentials can never be aimed at arbitrary hosts.
        self.base_url = validate_sarvam_live_url(base_url)

        resolved_key = os.environ.get("SARVAM_API_KEY") if api_key is None else api_key
        self._api_key: str | None = resolved_key.strip() if isinstance(resolved_key, str) else None
        self.model = model
        self.timeout_s = float(timeout_s)
        self.max_calls = max_calls
        self.max_input_chars = max_input_chars
        self._http_client = http_client
        self.allow_live = bool(allow_live)
        self.trust_env = bool(trust_env)
        self.max_retries = max_retries
        self.retry_backoff_s = float(retry_backoff_s)
        self._sleep_fn = sleep_fn

        if isinstance(budget_ledger, PersistentBudgetLedger):
            self._budget_ledger: PersistentBudgetLedger | None = budget_ledger
        elif budget_ledger is not None:
            self._budget_ledger = PersistentBudgetLedger(
                budget_ledger,
                hard_cap_calls=HARD_MAX_CALLS,
                historical_calls=historical_calls,
            )
        else:
            self._budget_ledger = None

        self.calls_attempted: int = 0
        self.attempts_made: int = 0
        self.calls_made: int = 0
        self.calls_succeeded: int = 0
        self.total_input_tokens: int = 0
        self.last_request_id: str | None = None
        self.last_call_metadata: PrismCallMetadata | None = None

    def __repr__(self) -> str:
        key_state = "set" if self._api_key else "unset"
        return (
            f"SarvamPrismClient(base_url={self.base_url!r}, model={self.model!r}, "
            f"api_key=<{key_state}>, allow_live={self.allow_live}, trust_env={self.trust_env}, "
            f"calls_attempted={self.calls_attempted}/{self.max_calls}, "
            f"calls_succeeded={self.calls_succeeded})"
        )

    @property
    def budget_ledger(self) -> PersistentBudgetLedger | None:
        return self._budget_ledger

    @property
    def estimated_inr_cost(self) -> float:
        """Estimated INR cost using documented ₹4 / 1M input tokens (excl. GST).

        Strictly separate from hackathon-credit debits; never compared or equated
        to credits unless a verified conversion factor exists.
        """
        return self.total_input_tokens * PRISM_INR_PER_1M_INPUT_TOKENS / 1_000_000.0

    def _scrub_secret(self, message: str) -> str:
        return scrub_secret_value(message, self._api_key)

    def _scrub_optional(self, value: str | None) -> str | None:
        if value is None:
            return None
        return self._scrub_secret(value)

    def _enforce_live_safety(self) -> Literal["live_api", "offline_fixture"]:
        mock_only = is_mock_http_client(self._http_client)
        if not mock_only and not self.allow_live:
            if self._http_client is not None:
                raise PrismLiveBlockedError(
                    "Live API call to Sarvam Prism is BLOCKED: injected HTTP client does not use "
                    "httpx.MockTransport exclusively and allow_live=False."
                )
            raise PrismLiveBlockedError(
                "Live API call to Sarvam Prism is BLOCKED: allow_live=False (ceiling != live permission). "
                "Use an offline httpx.MockTransport client or pass allow_live=True only with explicit owner approval."
            )
        return "offline_fixture" if mock_only else "live_api"

    def _reserve_outbound_attempt(self, *, request_key: str | None) -> tuple[int, str | None]:
        if self.calls_attempted >= self.max_calls:
            raise BudgetCapError(
                f"Refusing request: outbound attempt cap reached ({self.calls_attempted}/{self.max_calls})."
            )
        cumulative = self.calls_attempted + 1
        attempt_id: str | None = None
        if self._budget_ledger is not None:
            state = self._budget_ledger.reserve_attempt(request_key=request_key, model=self.model)
            cumulative = state["total_attempts"]
            attempt_id = state.get("last_attempt_id")
        self.calls_attempted += 1
        self.attempts_made += 1
        self.calls_made += 1
        return cumulative, attempt_id

    def _mark_definite_outcome(
        self,
        attempt_id: str | None,
        *,
        status: str,
        request_id: str | None = None,
    ) -> None:
        if self._budget_ledger is not None and attempt_id is not None:
            self._budget_ledger.mark_attempt_finished(
                attempt_id,
                status=status,
                request_id=request_id,
            )

    def classify_choice(
        self,
        state: str | dict[str, Any] | list[Any],
        *,
        question_id: str,
        criteria: Mapping[str, str],
        instructions: str | None = None,
        request_key: str | None = None,
        defer_completion: bool = False,
        pre_send_hook: Callable[[int, str | None], None] | None = None,
    ) -> tuple[ValidatedChoiceDecision, float, dict[str, Any]]:
        """Execute one bounded `choice` request (with optional bounded 429/502/503 retries) and validate.

        When `defer_completion=True` and a `budget_ledger` is attached, a successful
        attempt stays `in_flight` until the caller durably persists its final JSONL
        receipt and calls `budget_ledger.mark_attempt_finished(attempt_id, status="completed")`.
        `pre_send_hook(cumulative_attempts, attempt_id)` (when supplied) runs AFTER ledger
        reservation and IMMEDIATELY BEFORE HTTP transmission so JSONL `in_flight` logs
        never precede the ledger reservation.
        """
        source_kind = self._enforce_live_safety()

        if not self._api_key:
            raise PrismAuthError("SARVAM_API_KEY is missing or empty in the environment.")

        # Re-validate destination right before sending.
        validated_base = validate_sarvam_live_url(self.base_url)

        payload = build_choice_request(
            state,
            question_id=question_id,
            criteria=criteria,
            instructions=instructions,
            model=self.model,
        )
        encoded = json.dumps(payload, ensure_ascii=False)
        if len(encoded) > self.max_input_chars:
            raise BudgetCapError(
                f"Refusing request: serialized payload ({len(encoded)} chars) exceeds "
                f"max_input_chars={self.max_input_chars}."
            )

        option_order = list(criteria.keys())
        contract_hashes = compute_request_hashes(
            model=self.model,
            question_id=question_id,
            instructions=instructions,
            criteria=criteria,
            option_order=option_order,
        )

        url = f"{validated_base}{DECISIONS_PATH}"
        headers = {
            "api-subscription-key": self._api_key,
            "Content-Type": "application/json",
        }
        encoded_bytes = encoded.encode("utf-8")

        attempts_for_call = 0
        for retry_idx in range(self.max_retries + 1):
            # Pre-send attempt reservation: failed requests, retries & crashes always count against cap.
            cumulative_attempts, attempt_id = self._reserve_outbound_attempt(request_key=request_key)
            attempts_for_call += 1
            if pre_send_hook is not None:
                pre_send_hook(cumulative_attempts, attempt_id)
            utc_ts = datetime.now(timezone.utc).isoformat()
            t0 = time.monotonic()
            try:
                if self._http_client is not None:
                    response = self._http_client.post(
                        url,
                        content=encoded_bytes,
                        headers=headers,
                        timeout=self.timeout_s,
                        follow_redirects=False,
                    )
                else:
                    with httpx.Client(
                        timeout=self.timeout_s,
                        trust_env=self.trust_env,
                        follow_redirects=False,
                    ) as client:
                        response = client.post(
                            url,
                            content=encoded_bytes,
                            headers=headers,
                        )
            except httpx.HTTPError as exc:
                # Transport error outcome is AMBIGUOUS: keep `in_flight` in ledger so it is NEVER auto-replayed.
                raise PrismClientError(
                    self._scrub_secret(f"Transport error calling {DECISIONS_PATH}: {exc}")
                ) from None
            latency_s = time.monotonic() - t0

            if 300 <= response.status_code < 400:
                header_req_id = response.headers.get("x-request-id") if response.headers else None
                safe_req_id = self._scrub_optional(header_req_id)
                safe_msg = self._scrub_secret(
                    f"Sarvam Prism HTTP {response.status_code}: Redirect responses are forbidden "
                    "for credential-bearing requests (zero redirect following)."
                )
                self._mark_definite_outcome(
                    attempt_id,
                    status=f"http_{response.status_code}_redirect_blocked",
                    request_id=safe_req_id,
                )
                raise PrismAPIError(
                    safe_msg,
                    status_code=response.status_code,
                    code="REDIRECT_FORBIDDEN",
                    request_id=safe_req_id,
                    param=None,
                )

            if response.status_code != 200:
                code, req_id, param, msg = _extract_error_fields(response)
                safe_code = self._scrub_optional(code)
                header_req_id = response.headers.get("x-request-id") if response.headers else None
                safe_request_id = self._scrub_optional(req_id or header_req_id)
                safe_param = self._scrub_optional(param)
                safe_msg = self._scrub_secret(
                    f"Sarvam Prism HTTP {response.status_code} ({safe_code or 'error'}): {msg}"
                )
                if response.status_code == 402:
                    self._mark_definite_outcome(attempt_id, status="http_402", request_id=safe_request_id)
                    raise PrismQuotaError(safe_msg)
                if response.status_code in (401, 403):
                    self._mark_definite_outcome(
                        attempt_id,
                        status=f"http_{response.status_code}",
                        request_id=safe_request_id,
                    )
                    raise PrismAuthError(safe_msg)
                if response.status_code in RETRYABLE_STATUS_CODES and retry_idx < self.max_retries:
                    self._mark_definite_outcome(
                        attempt_id,
                        status=f"http_{response.status_code}_retryable",
                        request_id=safe_request_id,
                    )
                    delay = self.retry_backoff_s * (2**retry_idx)
                    if delay > 0.0:
                        self._sleep_fn(delay)
                    continue
                self._mark_definite_outcome(
                    attempt_id,
                    status=f"http_{response.status_code}",
                    request_id=safe_request_id,
                )
                raise PrismAPIError(
                    safe_msg,
                    status_code=response.status_code,
                    code=safe_code,
                    request_id=safe_request_id,
                    param=safe_param,
                )

            raw_bytes = response.content
            raw_response_sha256 = hashlib.sha256(raw_bytes).hexdigest()
            try:
                raw_body = response.json()
            except ValueError as exc:
                self._mark_definite_outcome(attempt_id, status="invalid_json")
                raise PrismClientError(
                    self._scrub_secret(f"Invalid JSON in 200 response: {exc}")
                ) from None

            # Schema/probability validation: fail closed immediately (NEVER retry validation failure).
            try:
                decision = validate_choice_response(
                    raw_body,
                    question_id=question_id,
                    expected_options=option_order,
                    expected_model=self.model,
                )
            except Exception:
                self._mark_definite_outcome(attempt_id, status="invalid_response")
                raise

            header_req_id = response.headers.get("x-request-id") if response.headers else None
            body_req_id = (
                raw_body.get("request_id")
                if isinstance(raw_body, dict) and isinstance(raw_body.get("request_id"), str)
                else None
            )
            if header_req_id:
                req_id_source: Literal["http_header_x_request_id", "json_body_fallback", "none"] = (
                    "http_header_x_request_id"
                )
                safe_req_id = self._scrub_optional(header_req_id)
            elif body_req_id:
                req_id_source = "json_body_fallback"
                safe_req_id = self._scrub_optional(body_req_id)
            else:
                req_id_source = "none"
                safe_req_id = None

            if not defer_completion:
                self._mark_definite_outcome(
                    attempt_id,
                    status="completed",
                    request_id=safe_req_id,
                )

            self.calls_succeeded += 1
            self.total_input_tokens += decision.usage.input_tokens
            self.last_request_id = safe_req_id
            self.last_call_metadata = PrismCallMetadata(
                source_kind=source_kind,
                request_id=safe_req_id,
                raw_response_sha256=raw_response_sha256,
                utc_timestamp=utc_ts,
                latency_s=latency_s,
                attempts_used_for_call=attempts_for_call,
                cumulative_attempts=cumulative_attempts,
                contract_hashes=contract_hashes,
                full_probabilities_count=len(decision.probabilities),
                attempt_id=attempt_id,
                request_id_source=req_id_source,
            )
            return decision, latency_s, raw_body

        raise PrismClientError("Unreachable retry loop exit.")
