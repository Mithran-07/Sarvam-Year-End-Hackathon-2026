"""CP40 — Opt-in, fail-closed live Sarvam functionality for Viveka AI V2.

Security & scientific invariants:
- NEVER runs unless ALL of the following hold:
  1. Server env ``CONFORMAINDIC_LIVE_MODE == "1"``
  2. Server env ``CONFORMAINDIC_PUBLIC_OFFLINE_ONLY != "1"``
  3. Server-side ``SARVAM_API_KEY`` is configured (never sent to browser or logged)
  4. Request supplies explicit ``consent_live_api: true`` (plus
     ``consent_audio_processing: true`` for Saaras audio transcription)
  5. Per-session bounded call caps are not exhausted (zero automatic retries)
- Never fabricates confidence scores or silently substitutes offline fixtures when
  a live provider call fails or is unavailable.
- Preserves ``APPROVED_PLAN_SHA256 = None`` and ``can_execute_external_action = False``.
- Supports ``http_client`` injection strictly for offline ``httpx.MockTransport`` testing.
- Zero modifications to pinned workers (``prism_request.py``, ``live_voice.py``,
  ``live_dubbing_15s.py``, ``content_studio_runner.py``).
"""

from __future__ import annotations

import base64
import binascii
import fcntl
import hmac
import ipaddress
import json
import math
import os
import re
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_FLOOR
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import httpx

from conformaindic.app_service import (
    DEFAULT_NOW_UTC,
    REASON_CODE_EXPLANATIONS,
    build_default_artifact_bundle,
)
from conformaindic.data.languages import (
    APP_LANGUAGES,
    EXPLORATORY_LANGUAGE_CODES,
    PRIMARY_LANGUAGE_CODES,
    resolve_language,
    sarvam_locale_for,
)
from conformaindic.data.taxonomy import (
    TAXONOMY_ID_INTENTS_60,
    TAXONOMY_ID_SCENARIOS_18,
    get_taxonomy_criteria,
    get_taxonomy_sha256,
)
from conformaindic.governance.contracts import (
    DecisionOutcome,
    DecisionResult,
    ExecutionAuthorization,
    LanguagePolicyContract,
    StatisticalDecisionContract,
)
from conformaindic.governance.decision import decide
from conformaindic.governance.integrity import sha256_canonical
from conformaindic.integrations.bulbul import (
    ALLOWED_TTS_LANGUAGES,
    DEFAULT_MODEL as BULBUL_MODEL,
    DEFAULT_SPEAKER_V4,
    INR_PER_1K_CHARS_V4_FLASH,
    MAX_TTS_CHARS,
    ApprovedSpeechScript,
    BulbulTTSAdapter,
)
from conformaindic.integrations.common import (
    SarvamAuthError,
    SarvamBudgetCapError,
    SarvamIntegrationError,
    SarvamQuotaError,
    SarvamValidationError,
    scrub_secret,
    sha256_bytes,
    sha256_text,
)
from conformaindic.integrations.doc_ai import (
    ALLOWED_DOC_AI_LANGUAGES,
    DEFAULT_MODEL as DOC_AI_MODEL,
    INR_PER_PAGE_PARSE as DOC_AI_INR_PER_PAGE,
    DocumentAIAdapter,
    DocumentParseRequest,
)
from conformaindic.integrations.prism import PrismDecisionAdapter
from conformaindic.integrations.saaras import (
    ALLOWED_REST_LANGUAGES,
    DEFAULT_MODEL as SAARAS_MODEL,
    INR_PER_MINUTE_PAYG,
    MAX_AUDIO_BYTES,
    SAARAS_REST_LIMITATIONS,
    SaarasSTTAdapter,
    TranscriptionRequest,
)
from conformaindic.integrations.sarvam_105b import (
    DEFAULT_MODEL as CHAT_MODEL,
    ExplanationRequest,
    Sarvam105BAdapter,
)

LIVE_API_VERSION = "cp40-viveka-live-v1"
UI_LOCALE_CODES: tuple[str, ...] = ("en-US", "ta-IN", "hi-IN", "kn-IN")
SUPPORTED_LIVE_TAXONOMIES: tuple[str, ...] = (TAXONOMY_ID_SCENARIOS_18, TAXONOMY_ID_INTENTS_60)
MAX_LIVE_TEXT_CHARS = 2_000
MAX_CLARIFY_MARGIN = 0.25

# Tight per-session call caps (conservative defaults; override only via explicit env).
DEFAULT_MAX_PRISM_CALLS = 6
DEFAULT_MAX_105B_CALLS = 6
DEFAULT_MAX_STT_CALLS = 4
DEFAULT_MAX_TTS_CALLS = 4
DEFAULT_MAX_DOC_AI_CALLS = 0
MAX_UPLOAD_DOC_BYTES = 10 * 1024 * 1024  # 10 MB safe cap (fits inside 14 MB base64 JSON limit)
ALLOWED_DOC_MIME_TYPES: frozenset[str] = frozenset(
    {"application/pdf", "image/png", "image/jpeg", "image/webp"}
)
DEFAULT_RATE_LIMIT_PER_MIN = 12
DEFAULT_MAX_CONCURRENT_REQUESTS = 2
LIVE_CONTRACT_TTL_HOURS = 24
LIVE_PRISM_QUESTION_ID = "intent_classification"
LIVE_PRISM_INSTRUCTIONS = (
    "Classify the user's message into the single best matching category. "
    "Return calibrated probabilities over all categories."
)

# Conservative pre-send estimated INR reservations per outbound attempt.
# Actual billing must always be reconciled against the Sarvam dashboard.
DEFAULT_RESERVE_EST_INR: dict[str, float] = {
    "prism": 0.05,
    "sarvam_105b": 0.05,
    "saaras": 0.25,  # up to 30s at INR 0.49/min
    "bulbul": 1.20,  # conservative default when char count unknown
    "doc_ai": 1.00,  # conservative reserve (up to 2 pages at INR 0.50/page)
}

VALID_LIVE_PRODUCTS: tuple[str, ...] = ("prism", "sarvam_105b", "saaras", "bulbul", "doc_ai")
MICRO_INR_PER_INR = 1_000_000
MAX_SAFE_LUA_INT = 9_007_199_254_740_991  # 2^53 - 1 (exact integer limit in Lua 5.1 IEEE-754 double)
DEFAULT_UPSTASH_LEDGER_KEY = "viveka:cp44:judge_ledger"
DEFAULT_UPSTASH_TIMEOUT_S = 5.0
_UPSTASH_KEY_RE = re.compile(r"\A[A-Za-z0-9:._-]{1,128}\Z")
_NONNEG_INT_RE = re.compile(r"\A[0-9]+\Z")
_LOOPBACK_HOSTS_LOWER: frozenset[str] = frozenset({"127.0.0.1", "localhost", "::1"})

# Atomic read-only single-key Lua script for Upstash Redis REST (`read_state()`).
# Distinguishes a completely absent/new ledger (PTTL == -2) from any populated,
# partial, missing-counter, wrong-type, or unexpectedly expiring ledger (fail closed).
_UPSTASH_READ_LUA = """
local key = KEYS[1]
local raw_pttl = redis.call("PTTL", key)
if raw_pttl == -2 then
  return { "ABSENT", "0", "0", "0", "0", "0", "0", "0", "0" }
end
if raw_pttl ~= -1 then
  return { "ERR", "CORRUPT_LEDGER" }
end

local key_type = redis.call("TYPE", key)
if type(key_type) ~= "table" or key_type.ok ~= "hash" then
  return { "ERR", "CORRUPT_LEDGER" }
end

local hlen = redis.call("HLEN", key)
if hlen <= 0 then
  return { "ERR", "CORRUPT_LEDGER" }
end

local MAX_INT = 9007199254740991
local function parse_nonneg_int(v)
  if v == false or v == nil then return nil end
  if type(v) ~= "string" then v = tostring(v) end
  if not string.match(v, "^[0-9]+$") then return nil end
  local n = tonumber(v)
  if n == nil or n < 0 or n > MAX_INT or math.floor(n) ~= n then return nil end
  return n
end

local vals = redis.call(
  "HMGET", key,
  "prism", "sarvam_105b", "saaras", "bulbul", "doc_ai",
  "est_micro_inr", "seq", "last_ts_ms"
)
local out = { "OK" }
for idx = 1, 8 do
  local n = parse_nonneg_int(vals[idx])
  if n == nil then
    return { "ERR", "CORRUPT_LEDGER" }
  end
  out[idx + 1] = string.format("%.0f", n)
end
return out
""".strip()

# Atomic single-key Lua script for Upstash Redis REST (POST JSON array ["EVAL", script, 1, ...]).
# Uses integer micro-INR arithmetic, enforces monotonic clock against rollback, never expires spent
# counters, initializes all 5 product counters when creating a brand-new ledger, and fails closed
# on missing counters in a populated ledger, corrupt/wrong-type/expiring state, or integer overflow.
_UPSTASH_RESERVE_LUA = """
local key = KEYS[1]
local product = ARGV[1]
local limit_s = ARGV[2]
local reserve_s = ARGV[3]
local has_cap_s = ARGV[4]
local cap_s = ARGV[5]
local now_s = ARGV[6]
local expires_s = ARGV[7]
local ts_utc = ARGV[8]

local valid_products = { prism=1, sarvam_105b=1, saaras=1, bulbul=1, doc_ai=1 }
if not valid_products[product] then
  return { "ERR", "INVALID_PRODUCT" }
end

local MAX_INT = 9007199254740991
local function parse_nonneg_int(v)
  if v == false or v == nil then return nil end
  if type(v) ~= "string" then v = tostring(v) end
  if not string.match(v, "^[0-9]+$") then return nil end
  local n = tonumber(v)
  if n == nil or n < 0 or n > MAX_INT or math.floor(n) ~= n then return nil end
  return n
end

local limit = parse_nonneg_int(limit_s)
local reserve_micro = parse_nonneg_int(reserve_s)
local has_cap = parse_nonneg_int(has_cap_s)
local cap_micro = parse_nonneg_int(cap_s)
local now_ms = parse_nonneg_int(now_s)
local expires_ms = parse_nonneg_int(expires_s)
if limit == nil or reserve_micro == nil or has_cap == nil or cap_micro == nil or now_ms == nil or expires_ms == nil then
  return { "ERR", "INVALID_ARGS" }
end
if has_cap ~= 0 and has_cap ~= 1 then
  return { "ERR", "INVALID_ARGS" }
end
if has_cap == 1 and cap_micro <= 0 then
  return { "ERR", "INVALID_ARGS" }
end

local raw_pttl = redis.call("PTTL", key)
local is_absent = (raw_pttl == -2)
if not is_absent and raw_pttl ~= -1 then
  return { "ERR", "CORRUPT_LEDGER" }
end

local prod_indices = { prism=1, sarvam_105b=2, saaras=3, bulbul=4, doc_ai=5 }
local counts = { prism=0, sarvam_105b=0, saaras=0, bulbul=0, doc_ai=0 }
local used = 0
local last_ts_ms = 0
local spent_micro = 0
local seq = 0

if not is_absent then
  local key_type = redis.call("TYPE", key)
  if type(key_type) ~= "table" or key_type.ok ~= "hash" then
    return { "ERR", "CORRUPT_LEDGER" }
  end
  local hlen = redis.call("HLEN", key)
  if hlen <= 0 then
    return { "ERR", "CORRUPT_LEDGER" }
  end
  local vals = redis.call("HMGET", key, "prism", "sarvam_105b", "saaras", "bulbul", "doc_ai", "est_micro_inr", "seq", "last_ts_ms")
  for p, idx in pairs(prod_indices) do
    local p_val = parse_nonneg_int(vals[idx])
    if p_val == nil then
      return { "ERR", "CORRUPT_LEDGER" }
    end
    counts[p] = p_val
  end
  used = counts[product]
  spent_micro = parse_nonneg_int(vals[6])
  seq = parse_nonneg_int(vals[7])
  last_ts_ms = parse_nonneg_int(vals[8])
  if last_ts_ms == nil or spent_micro == nil or seq == nil then
    return { "ERR", "CORRUPT_LEDGER" }
  end
end

local effective_now_ms = now_ms
if last_ts_ms > effective_now_ms then
  effective_now_ms = last_ts_ms
end
if expires_ms > 0 and effective_now_ms >= expires_ms then
  return { "DENY", "AUTHORIZATION_EXPIRED", string.format("%.0f", used), string.format("%.0f", spent_micro) }
end

if used >= limit then
  return { "DENY", "SESSION_BUDGET_CAP", string.format("%.0f", used), string.format("%.0f", spent_micro) }
end
if spent_micro > (MAX_INT - reserve_micro) or seq >= MAX_INT or used >= MAX_INT then
  return { "ERR", "CORRUPT_LEDGER" }
end
local new_spent = spent_micro + reserve_micro
if has_cap == 1 and new_spent > cap_micro then
  return { "DENY", "GLOBAL_SPEND_CAP", string.format("%.0f", used), string.format("%.0f", spent_micro) }
end

local new_used = used + 1
local new_seq = seq + 1
counts[product] = new_used
redis.call(
  "HSET", key,
  "prism", string.format("%.0f", counts.prism),
  "sarvam_105b", string.format("%.0f", counts.sarvam_105b),
  "saaras", string.format("%.0f", counts.saaras),
  "bulbul", string.format("%.0f", counts.bulbul),
  "doc_ai", string.format("%.0f", counts.doc_ai),
  "est_micro_inr", string.format("%.0f", new_spent),
  "seq", string.format("%.0f", new_seq),
  "last_ts_ms", string.format("%.0f", effective_now_ms),
  "last_ts_utc", ts_utc,
  "last_product", product,
  "last_attempt_index", string.format("%.0f", new_used),
  "last_limit", string.format("%.0f", limit),
  "last_est_micro_inr", string.format("%.0f", reserve_micro),
  "last_event", "pre_send_reservation"
)
return { "OK", "OK", string.format("%.0f", new_used), string.format("%.0f", new_spent), string.format("%.0f", new_seq) }
""".strip()


class LedgerUnavailableError(RuntimeError):
    """Raised when the durable budget ledger cannot safely confirm state or reservations.

    Always fail closed: never retry an ambiguous reservation and never fall back
    to an ephemeral in-memory ledger in live mode.
    """


def _inr_to_micro_inr(value: float, *, rounding: str) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"Invalid INR amount: {value!r}")
    if not math.isfinite(float(value)) or float(value) < 0.0:
        raise ValueError(f"INR amount must be finite and non-negative: {value!r}")
    try:
        scaled = Decimal(str(value)) * Decimal(MICRO_INR_PER_INR)
        micro = int(scaled.to_integral_value(rounding=rounding))
    except (InvalidOperation, ValueError, OverflowError) as exc:
        raise ValueError(f"Invalid INR amount conversion: {exc}") from None
    if micro < 0 or micro > MAX_SAFE_LUA_INT:
        raise ValueError("INR amount out of safe integer micro-INR range.")
    return micro


def _inr_to_micro_inr_ceil(value: float) -> int:
    return _inr_to_micro_inr(value, rounding=ROUND_CEILING)


def _inr_to_micro_inr_floor(value: float) -> int:
    return _inr_to_micro_inr(value, rounding=ROUND_FLOOR)


def validate_upstash_rest_url(raw: str) -> str:
    """Validate an Upstash Redis REST base URL strictly (HTTPS, exact host, no path/query/userinfo)."""
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("UPSTASH_REDIS_REST_URL must be a non-empty HTTPS URL.")
    text = raw.strip()
    if any(ch.isspace() or ord(ch) < 0x20 or ord(ch) == 0x7F for ch in text):
        raise ValueError("UPSTASH_REDIS_REST_URL must not contain whitespace or control characters.")
    if "\\" in text or "@" in text or "?" in text or "#" in text or "*" in text:
        raise ValueError("UPSTASH_REDIS_REST_URL contains forbidden characters.")
    parts = urlsplit(text)
    if parts.scheme.lower() != "https" or not parts.hostname:
        raise ValueError("UPSTASH_REDIS_REST_URL must use exact https://<host> format.")
    if parts.username is not None or parts.password is not None:
        raise ValueError("UPSTASH_REDIS_REST_URL must not include credentials.")
    if parts.path not in ("", "/") or parts.query or parts.fragment:
        raise ValueError("UPSTASH_REDIS_REST_URL must not include a custom path, query, or fragment.")
    try:
        port = parts.port
    except ValueError:
        raise ValueError("UPSTASH_REDIS_REST_URL contains an invalid port.") from None
    if port not in (None, 443):
        raise ValueError("UPSTASH_REDIS_REST_URL must use default HTTPS port 443.")
    hostname = parts.hostname.lower()
    if hostname.endswith(".") or hostname in _LOOPBACK_HOSTS_LOWER:
        raise ValueError("UPSTASH_REDIS_REST_URL must reference a non-loopback HTTPS host.")
    try:
        ipaddress.ip_address(hostname)
    except ValueError:
        pass
    else:
        raise ValueError("UPSTASH_REDIS_REST_URL must use a hostname, not an IP literal.")
    if ":" in parts.netloc:
        host_part, sep, port_part = parts.netloc.rpartition(":")
        if not sep or port_part != "443" or not host_part:
            raise ValueError("UPSTASH_REDIS_REST_URL contains an invalid host:port.")
    return f"https://{hostname}"


def validate_upstash_ledger_key(raw: str) -> str:
    if not isinstance(raw, str):
        raise ValueError("UPSTASH_REDIS_LEDGER_KEY must be a string.")
    if not _UPSTASH_KEY_RE.fullmatch(raw):
        raise ValueError("UPSTASH_REDIS_LEDGER_KEY must match [A-Za-z0-9:._-]{1,128}.")
    return raw


def _parse_strict_nonneg_int(value: Any, *, field_name: str, allow_none: bool = False) -> int:
    if value is None:
        if allow_none:
            return 0
        raise LedgerUnavailableError(f"Malformed Redis ledger field {field_name!r}: unexpected null.")
    if isinstance(value, bool):
        raise LedgerUnavailableError(f"Malformed Redis ledger field {field_name!r}: boolean not allowed.")
    if isinstance(value, int):
        parsed = value
    elif isinstance(value, str) and _NONNEG_INT_RE.fullmatch(value):
        parsed = int(value)
    else:
        raise LedgerUnavailableError(f"Malformed Redis ledger field {field_name!r}: expected non-negative integer.")
    if parsed < 0 or parsed > MAX_SAFE_LUA_INT:
        raise LedgerUnavailableError(f"Malformed Redis ledger field {field_name!r}: out of safe range.")
    return parsed


@dataclass(frozen=True)
class UpstashRedisState:
    counts: dict[str, int]
    est_micro_inr: int
    seq: int
    last_ts_ms: int


class UpstashRedisLedger:
    """Durable atomic live-budget ledger backed by Upstash Redis REST API (Option 2).

    Invariants:
    - Exact integer micro-INR accounting (`1 INR = 1,000,000 micro-INR`).
    - Single-key Lua `EVAL` sent via `POST <rest_url>` JSON array format.
    - Zero automatic retries: ambiguous network failures raise `LedgerUnavailableError`
      so callers fail closed without duplicating authorization or exceeding limits.
    - Never logs, exposes, or includes `rest_token` in exceptions or `repr()`.
    """

    def __init__(
        self,
        *,
        rest_url: str,
        rest_token: str,
        ledger_key: str = DEFAULT_UPSTASH_LEDGER_KEY,
        timeout_s: float = DEFAULT_UPSTASH_TIMEOUT_S,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.rest_url = validate_upstash_rest_url(rest_url)
        if not isinstance(rest_token, str):
            raise ValueError("UPSTASH_REDIS_REST_TOKEN must be a non-empty string.")
        token = rest_token.strip()
        if not token or any(not (0x21 <= ord(ch) <= 0x7E) for ch in token):
            raise ValueError(
                "UPSTASH_REDIS_REST_TOKEN must be non-empty printable ASCII with no whitespace or control characters."
            )
        self._rest_token = token
        self.ledger_key = validate_upstash_ledger_key(ledger_key)
        if isinstance(timeout_s, bool) or not isinstance(timeout_s, (int, float)) or not math.isfinite(float(timeout_s)):
            raise ValueError("timeout_s must be a positive finite number.")
        timeout_f = float(timeout_s)
        if timeout_f <= 0.0 or timeout_f > 30.0:
            raise ValueError("timeout_s must be in (0, 30].")
        self.timeout_s = timeout_f
        self._http_client = http_client

    @property
    def rest_token(self) -> str:
        return self._rest_token

    def __repr__(self) -> str:
        tok_state = "set" if self._rest_token else "unset"
        return (
            f"UpstashRedisLedger(rest_url={self.rest_url!r}, ledger_key={self.ledger_key!r}, "
            f"token=<{tok_state}>, timeout_s={self.timeout_s})"
        )

    @classmethod
    def from_env(cls, *, http_client: httpx.Client | None = None) -> UpstashRedisLedger | None:
        raw_url = (os.environ.get("UPSTASH_REDIS_REST_URL") or "").strip()
        raw_token = (os.environ.get("UPSTASH_REDIS_REST_TOKEN") or "").strip()
        if not raw_url and not raw_token:
            return None
        if not raw_url or not raw_token:
            raise ValueError("Both UPSTASH_REDIS_REST_URL and UPSTASH_REDIS_REST_TOKEN must be set together.")
        raw_key = (os.environ.get("UPSTASH_REDIS_LEDGER_KEY") or "").strip() or DEFAULT_UPSTASH_LEDGER_KEY
        return cls(
            rest_url=raw_url,
            rest_token=raw_token,
            ledger_key=raw_key,
            http_client=http_client,
        )

    def _post_command(self, command: list[Any]) -> Any:
        headers = {
            "Authorization": f"Bearer {self._rest_token}",
            "Content-Type": "application/json",
        }
        try:
            if self._http_client is not None:
                resp = self._http_client.post(
                    self.rest_url,
                    json=command,
                    headers=headers,
                    timeout=self.timeout_s,
                    follow_redirects=False,
                )
            else:
                with httpx.Client(
                    transport=httpx.HTTPTransport(retries=0),
                    timeout=self.timeout_s,
                    trust_env=False,
                    follow_redirects=False,
                ) as client:
                    resp = client.post(self.rest_url, json=command, headers=headers)
        except httpx.TimeoutException as exc:
            raise LedgerUnavailableError(
                _scrub_secrets(
                    f"Budget ledger request timed out ({type(exc).__name__}); zero retries executed.",
                    self._rest_token,
                )
            ) from None
        except httpx.HTTPError as exc:
            raise LedgerUnavailableError(
                _scrub_secrets(
                    f"Budget ledger transport error ({type(exc).__name__}); zero retries executed.",
                    self._rest_token,
                )
            ) from None

        if resp.status_code != 200:
            raise LedgerUnavailableError(
                f"Budget ledger returned HTTP {resp.status_code}; failing closed with zero retries."
            )
        try:
            payload = resp.json()
        except ValueError:
            raise LedgerUnavailableError("Budget ledger returned invalid JSON; failing closed.") from None
        if not isinstance(payload, dict):
            raise LedgerUnavailableError("Budget ledger returned unexpected JSON shape; failing closed.")
        if payload.get("error") is not None:
            raise LedgerUnavailableError("Budget ledger reported an execution error; failing closed.")
        if "result" not in payload:
            raise LedgerUnavailableError("Budget ledger response missing result field; failing closed.")
        return payload["result"]

    def read_state(self) -> UpstashRedisState:
        result = self._post_command(["EVAL", _UPSTASH_READ_LUA, 1, self.ledger_key])
        expected_len = 1 + len(VALID_LIVE_PRODUCTS) + 3
        if not isinstance(result, list) or len(result) < 2:
            raise LedgerUnavailableError("Budget ledger state read returned unexpected shape.")
        status = result[0]
        if status == "ERR":
            raise LedgerUnavailableError(
                "Budget ledger state is corrupt, incomplete, or unexpectedly expiring; failing closed."
            )
        if status not in ("ABSENT", "OK") or len(result) != expected_len:
            raise LedgerUnavailableError("Budget ledger state read returned unexpected shape.")
        values = result[1:]
        meta_slice = values[len(VALID_LIVE_PRODUCTS):]
        counts = {
            prod: _parse_strict_nonneg_int(values[idx], field_name=prod, allow_none=False)
            for idx, prod in enumerate(VALID_LIVE_PRODUCTS)
        }
        est_micro = _parse_strict_nonneg_int(meta_slice[0], field_name="est_micro_inr", allow_none=False)
        seq = _parse_strict_nonneg_int(meta_slice[1], field_name="seq", allow_none=False)
        last_ts_ms = _parse_strict_nonneg_int(meta_slice[2], field_name="last_ts_ms", allow_none=False)
        if status == "ABSENT" and (
            any(v != 0 for v in counts.values()) or est_micro != 0 or seq != 0 or last_ts_ms != 0
        ):
            raise LedgerUnavailableError("Budget ledger returned inconsistent ABSENT state.")
        return UpstashRedisState(
            counts=counts,
            est_micro_inr=est_micro,
            seq=seq,
            last_ts_ms=last_ts_ms,
        )

    def reserve(
        self,
        *,
        product: str,
        limit: int,
        reserve_micro_inr: int,
        max_global_micro_inr: int | None,
        expires_at: float | None,
        now_s: float | None = None,
    ) -> tuple[bool, str, UpstashRedisState | None]:
        if product not in VALID_LIVE_PRODUCTS:
            raise ValueError(f"Unknown product for ledger reservation: {product!r}")
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 0 or limit > MAX_SAFE_LUA_INT:
            raise ValueError(f"Invalid call limit: {limit!r}")
        if (
            isinstance(reserve_micro_inr, bool)
            or not isinstance(reserve_micro_inr, int)
            or reserve_micro_inr < 0
            or reserve_micro_inr > MAX_SAFE_LUA_INT
        ):
            raise ValueError(f"Invalid reserve_micro_inr: {reserve_micro_inr!r}")
        if max_global_micro_inr is not None and (
            isinstance(max_global_micro_inr, bool)
            or not isinstance(max_global_micro_inr, int)
            or max_global_micro_inr <= 0
            or max_global_micro_inr > MAX_SAFE_LUA_INT
        ):
            raise ValueError(f"Invalid max_global_micro_inr: {max_global_micro_inr!r}")

        current_s = time.time() if now_s is None else float(now_s)
        if not math.isfinite(current_s) or current_s < 0.0:
            raise ValueError("Invalid current clock timestamp.")
        now_ms = int(math.ceil(current_s * 1000.0))
        if expires_at is not None:
            if not math.isfinite(float(expires_at)) or float(expires_at) <= 0.0:
                return False, "AUTHORIZATION_EXPIRED", None
            expires_ms = int(math.floor(float(expires_at) * 1000.0))
            if now_ms >= expires_ms:
                return False, "AUTHORIZATION_EXPIRED", None
        else:
            expires_ms = 0

        ts_utc = datetime.fromtimestamp(current_s, tz=timezone.utc).isoformat()
        result = self._post_command(
            [
                "EVAL",
                _UPSTASH_RESERVE_LUA,
                1,
                self.ledger_key,
                product,
                str(limit),
                str(reserve_micro_inr),
                "1" if max_global_micro_inr is not None else "0",
                str(max_global_micro_inr or 0),
                str(now_ms),
                str(expires_ms),
                ts_utc,
            ]
        )
        if not isinstance(result, list) or len(result) < 2:
            raise LedgerUnavailableError("Budget ledger EVAL returned unexpected shape.")
        outcome = result[0]
        code = result[1]
        if outcome == "OK" and code == "OK" and len(result) == 5:
            new_used = _parse_strict_nonneg_int(result[2], field_name=product)
            new_spent = _parse_strict_nonneg_int(result[3], field_name="est_micro_inr")
            new_seq = _parse_strict_nonneg_int(result[4], field_name="seq")
            return (
                True,
                "OK",
                UpstashRedisState(
                    counts={product: new_used},
                    est_micro_inr=new_spent,
                    seq=new_seq,
                    last_ts_ms=now_ms,
                ),
            )
        if outcome == "DENY" and code in ("AUTHORIZATION_EXPIRED", "SESSION_BUDGET_CAP", "GLOBAL_SPEND_CAP"):
            return False, str(code), None
        raise LedgerUnavailableError("Budget ledger EVAL returned an error or unrecognized status; failing closed.")

DATA_RETENTION_POLICY: dict[str, Any] = {
    "live_audio_server_storage": "none_in_memory_only",
    "live_transcript_server_storage": "none_in_memory_only",
    "live_document_upload": "none_in_memory_only_max_10mb",
    "durable_ledger_fields": ["ts_utc", "product", "attempt_index", "limit", "event", "estimated_inr_reserved"],
    "durable_ledger_pii": False,
    "log_sanitization": "method_and_path_only_secrets_scrubbed",
    "provider_retention_note": "Standard Sarvam API retention terms apply; submit non-sensitive inputs only.",
}


def _env_int(name: str, default: int, *, minimum: int = 1, maximum: int = 20) -> int:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        val = int(raw.strip())
    except ValueError:
        return default
    return max(minimum, min(maximum, val))


def _env_optional_positive_float(name: str) -> float | None:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return None
    try:
        val = float(raw.strip())
    except ValueError as exc:
        raise ValueError(f"Invalid float for {name}: {raw!r}") from exc
    if not math.isfinite(val) or val <= 0.0:
        raise ValueError(f"{name} must be a positive finite number.")
    return val


def _resolve_server_api_key() -> str | None:
    key = (os.environ.get("SARVAM_API_KEY") or "").strip()
    return key or None


def _resolve_access_token() -> str | None:
    tok = (os.environ.get("LIVE_ACCESS_TOKEN") or "").strip()
    return tok or None


def _scrub_secrets(text: str, *secrets: str | None) -> str:
    cleaned = text
    for sec in secrets:
        if sec:
            cleaned = scrub_secret(cleaned, sec)
    return cleaned


class _TimeoutFlag:
    __slots__ = ("timed_out", "exc_type")

    def __init__(self) -> None:
        self.timed_out = False
        self.exc_type: str | None = None


class _RecordingMockTransport(httpx.MockTransport):
    def __init__(self, inner: httpx.MockTransport, flag: _TimeoutFlag) -> None:
        super().__init__(inner.handler)
        self._inner = inner
        self._flag = flag

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        try:
            return self._inner.handle_request(request)
        except httpx.TimeoutException as exc:
            self._flag.timed_out = True
            self._flag.exc_type = type(exc).__name__
            raise


class _RecordingHTTPTransport(httpx.HTTPTransport):
    def __init__(self, flag: _TimeoutFlag) -> None:
        super().__init__()
        self._flag = flag

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        try:
            return super().handle_request(request)
        except httpx.TimeoutException as exc:
            self._flag.timed_out = True
            self._flag.exc_type = type(exc).__name__
            raise


def _make_tracked_client(base_client: httpx.Client | None, *, timeout_s: float) -> tuple[httpx.Client, _TimeoutFlag, bool]:
    """Build a per-call httpx.Client that records TimeoutException without mutating pinned adapters."""
    flag = _TimeoutFlag()
    if base_client is not None:
        transport = getattr(base_client, "_transport", None)
        if isinstance(transport, httpx.MockTransport):
            return httpx.Client(transport=_RecordingMockTransport(transport, flag), timeout=timeout_s), flag, True
        return base_client, flag, False
    return httpx.Client(transport=_RecordingHTTPTransport(flag), timeout=timeout_s, trust_env=False, follow_redirects=False), flag, True


def _canonical_prism_prompt_sha256(taxonomy_id: str, criteria: dict[str, str] | Any) -> str:
    """Match PrismDecisionAdapter.classify()'s exact canonical prompt SHA-256."""
    prompt_canonical = json.dumps(
        {
            "question_id": LIVE_PRISM_QUESTION_ID,
            "instructions": LIVE_PRISM_INSTRUCTIONS,
            "criteria": dict(criteria),
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return sha256_text(prompt_canonical)


def _is_live_mode_env_enabled() -> bool:
    return (
        os.environ.get("CONFORMAINDIC_LIVE_MODE") == "1"
        and os.environ.get("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY") != "1"
    )


def _normalize_intent_label(raw: str) -> str:
    return raw.replace("_", " ").strip().title()


def _shannon_entropy(probs: list[float]) -> float:
    return -sum(p * math.log(p) for p in probs if p > 0.0)


def _build_uncertified_live_contract(taxonomy_id: str) -> tuple[StatisticalDecisionContract, str]:
    _bundle, base_contract, manifest = build_default_artifact_bundle()
    manifest_sha = sha256_canonical(manifest.to_dict())
    tax_sha = get_taxonomy_sha256(taxonomy_id)
    criteria = get_taxonomy_criteria(taxonomy_id)
    created_dt = datetime.now(timezone.utc)
    now_iso = created_dt.isoformat()
    expires_iso = (created_dt + timedelta(hours=LIVE_CONTRACT_TTL_HOURS)).isoformat()
    cal_sha = sha256_canonical(
        {
            "model_id": "sarvam-prism",
            "taxonomy_id": taxonomy_id,
            "status": "NOT_CERTIFIED",
            "note": "Live advisory pathway. No empirical certification is active.",
        }
    )
    prompt_sha = _canonical_prism_prompt_sha256(taxonomy_id, criteria)
    contract = StatisticalDecisionContract(
        contract_version="sdc-cp40-live-uncertified",
        protocol_manifest_sha256=manifest_sha,
        model_id="sarvam-prism",
        prompt_sha256=prompt_sha,
        taxonomy_id=taxonomy_id,
        taxonomy_sha256=tax_sha,
        dataset_version=manifest.dataset_version,
        algorithm_version=manifest.algorithm_version,
        calibration_version=manifest.calibration_version,
        calibration_sha256=cal_sha,
        created_utc=now_iso,
        expires_utc=expires_iso,
        risk_target=0.05,
        conformal_alpha=0.10,
        conformal_method="aps",
        simultaneous_fwer=0.05,
        language_policies=dict(base_contract.language_policies),
    )
    return contract, prompt_sha


def _build_language_matrix() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for spec in APP_LANGUAGES:
        stt_code = sarvam_locale_for(spec.code, "stt_rest")
        tts_code = sarvam_locale_for(spec.code, "tts")
        rows.append(
            {
                "code": spec.code,
                "name": spec.name,
                "native_name": spec.native_name,
                "tier": spec.tier,
                "is_ui_language": spec.code in UI_LOCALE_CODES,
                "prism_supported": True,
                "sarvam_105b_supported": True,
                "saaras_stt_supported": stt_code in ALLOWED_REST_LANGUAGES,
                "saaras_api_code": stt_code,
                "bulbul_tts_supported": tts_code in ALLOWED_TTS_LANGUAGES,
                "bulbul_api_code": tts_code,
                "certification_eligible": spec.code in PRIMARY_LANGUAGE_CODES,
                "note": (
                    "Primary benchmark tier (uncertified until approved empirical run)."
                    if spec.code in PRIMARY_LANGUAGE_CODES
                    else "Exploratory application language (cannot receive empirical certification)."
                ),
            }
        )
    return rows


def _make_receipt(body: dict[str, Any]) -> dict[str, Any]:
    return {
        "body": body,
        "sha256": sha256_canonical(body),
        "trust": "UNSIGNED_LOCAL_LIVE_ADVISORY_ONLY",
        "provider_authenticated": False,
        "trust_description": (
            "Unsigned local SHA-256 consistency digest only — NOT provider-authenticated "
            "or cryptographically signed proof."
        ),
    }


def _unavailable_response(
    *,
    error_code: str,
    message: str,
    stage: str,
    locale: str | None = None,
) -> dict[str, Any]:
    return {
        "status": "UNAVAILABLE",
        "inference_succeeded": False,
        "error_code": error_code,
        "message": message,
        "stage": stage,
        "locale": locale,
        "is_live": False,
        "is_empirical": False,
        "is_certified": False,
        "fallback_used": False,
        "raw_top_probability": None,
        "candidates": [],
        "transcript": None,
        "audio_base64": None,
        "external_action_taken": False,
        "human_reviewer_contacted": False,
        "can_execute_external_action": False,
    }


@dataclass
class LiveSessionController:
    """Thread-safe bounded controller for CP40 live Sarvam calls.

    Allows dependency injection of ``http_client`` (for offline ``httpx.MockTransport``
    tests) and explicit ``allow_live_override`` / ``api_key_override`` solely in tests.
    """

    max_prism_calls: int = field(
        default_factory=lambda: _env_int("LIVE_SESSION_MAX_PRISM_CALLS", DEFAULT_MAX_PRISM_CALLS)
    )
    max_105b_calls: int = field(
        default_factory=lambda: _env_int("LIVE_SESSION_MAX_105B_CALLS", DEFAULT_MAX_105B_CALLS)
    )
    max_stt_calls: int = field(
        default_factory=lambda: _env_int("LIVE_SESSION_MAX_STT_CALLS", DEFAULT_MAX_STT_CALLS)
    )
    max_tts_calls: int = field(
        default_factory=lambda: _env_int("LIVE_SESSION_MAX_TTS_CALLS", DEFAULT_MAX_TTS_CALLS)
    )
    max_doc_ai_calls: int = field(
        default_factory=lambda: _env_int("LIVE_SESSION_MAX_DOC_AI_CALLS", DEFAULT_MAX_DOC_AI_CALLS, minimum=0)
    )
    http_client: httpx.Client | None = None
    allow_live_override: bool | None = None
    api_key_override: str | None = None
    ledger_path: Path | None = field(
        default_factory=lambda: (
            Path(os.environ["LIVE_SESSION_LEDGER_PATH"]).expanduser()
            if os.environ.get("LIVE_SESSION_LEDGER_PATH", "").strip()
            else None
        )
    )
    redis_ledger: UpstashRedisLedger | None = field(
        default_factory=lambda: UpstashRedisLedger.from_env()
    )
    access_token_override: str | None = None
    operational: bool = False
    expires_at: float | None = None
    enforce_doc_validation: bool = False
    max_tts_chars_override: int | None = None
    _ledger_identity: tuple[int, int] | None = field(init=False, default=None, repr=False)
    _est_micro_inr_reserved: int = field(default=0, init=False, repr=False)
    max_global_est_inr: float | None = field(
        default_factory=lambda: _env_optional_positive_float("LIVE_GLOBAL_MAX_EST_INR")
    )
    rate_limit_per_min: int = field(
        default_factory=lambda: _env_int(
            "LIVE_RATE_LIMIT_PER_MIN", DEFAULT_RATE_LIMIT_PER_MIN, minimum=1, maximum=120
        )
    )
    max_concurrent_requests: int = field(
        default_factory=lambda: _env_int(
            "LIVE_MAX_CONCURRENT_REQUESTS", DEFAULT_MAX_CONCURRENT_REQUESTS, minimum=1, maximum=10
        )
    )
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)
    _concurrency_sem: threading.BoundedSemaphore = field(init=False, repr=False)
    _rate_buckets: dict[str, deque[float]] = field(default_factory=dict, repr=False)
    _auth_fail_buckets: dict[str, deque[float]] = field(default_factory=dict, repr=False)
    _est_inr_reserved: float = field(default=0.0, init=False, repr=False)
    calls_used: dict[str, int] = field(
        default_factory=lambda: {"prism": 0, "sarvam_105b": 0, "saaras": 0, "bulbul": 0, "doc_ai": 0}
    )

    def __post_init__(self) -> None:
        self._concurrency_sem = threading.BoundedSemaphore(self.max_concurrent_requests)
        if self.ledger_path is not None and self.redis_ledger is not None:
            raise ValueError("Configure either ledger_path or redis_ledger, not both.")
        if self.max_global_est_inr is not None and (
            not math.isfinite(self.max_global_est_inr) or self.max_global_est_inr <= 0.0
        ):
            raise ValueError("max_global_est_inr must be a positive finite number.")
        if self.redis_ledger is not None and self.max_global_est_inr is not None:
            if _inr_to_micro_inr_floor(self.max_global_est_inr) <= 0:
                raise ValueError("max_global_est_inr must be at least 0.000001 INR for Upstash micro-INR ledger.")
        if self.operational:
            if (not self.ledger_path and not self.redis_ledger) or not self._effective_access_token() or self.max_global_est_inr is None:
                raise ValueError("Operational service requires a ledger, access code and spend cap.")
            if not self.expires_at or not math.isfinite(self.expires_at) or self.expires_at <= time.time():
                raise ValueError("Operational authorization has expired or is invalid.")
            if self.ledger_path is not None:
                self._ledger_identity = self._check_ledger()
        if self.ledger_path is not None:
            self._sync_from_ledger_locked(acquire_shared_lock=self.operational)
        elif self.redis_ledger is not None:
            state = self.redis_ledger.read_state()
            with self._lock:
                self.calls_used = dict(state.counts)
                self._est_micro_inr_reserved = state.est_micro_inr
                self._est_inr_reserved = state.est_micro_inr / MICRO_INR_PER_INR

    def _check_ledger(self) -> tuple[int, int]:
        import stat

        assert self.ledger_path is not None
        info = self.ledger_path.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o600):
            raise ValueError("Unsafe operational ledger.")
        identity = (info.st_dev, info.st_ino)
        if self._ledger_identity is not None and identity != self._ledger_identity:
            raise ValueError("Operational ledger replaced.")
        return identity

    def _ledger_lock_path(self) -> Path:
        assert self.ledger_path is not None
        return self.ledger_path.with_name(f"{self.ledger_path.name}.lock")

    def _parse_ledger_contents(self, raw_text: str) -> tuple[dict[str, int], float]:
        counts = {"prism": 0, "sarvam_105b": 0, "saaras": 0, "bulbul": 0, "doc_ai": 0}
        est_inr_total = 0.0
        if self.operational and raw_text and not raw_text.endswith("\n"):
            raise ValueError("Incomplete operational ledger entry.")
        for line in raw_text.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except ValueError as exc:
                raise ValueError(f"Malformed durable live ledger entry; refusing to start: {exc}") from None
            if not isinstance(entry, dict):
                raise ValueError("Malformed durable live ledger entry; expected JSON object.")
            prod = entry.get("product")
            if prod not in counts:
                raise ValueError(f"Unknown product in durable live ledger: {prod!r}")
            counts[prod] += 1
            if self.operational and (
                entry.get("event") != "pre_send_reservation"
                or entry.get("attempt_index") != counts[prod]
                or entry.get("estimated_inr_reserved") is None
            ):
                raise ValueError("Inconsistent operational ledger entry.")
            raw_est = entry.get("estimated_inr_reserved")
            if raw_est is None:
                est_inr_total += DEFAULT_RESERVE_EST_INR[prod]
            else:
                if isinstance(raw_est, bool) or not isinstance(raw_est, (int, float)) or not math.isfinite(raw_est) or raw_est < 0:
                    raise ValueError(f"Invalid estimated_inr_reserved in durable live ledger: {raw_est!r}")
                est_inr_total += float(raw_est)
        return counts, est_inr_total

    def _sync_from_ledger_locked(self, *, acquire_shared_lock: bool = False) -> None:
        if self.ledger_path is None:
            return
        if self.operational:
            self._check_ledger()
        if not self.ledger_path.is_file():
            self.calls_used = {"prism": 0, "sarvam_105b": 0, "saaras": 0, "bulbul": 0, "doc_ai": 0}
            self._est_inr_reserved = 0.0
            return
        if acquire_shared_lock:
            lock_file = self._ledger_lock_path()
            with open(lock_file, "a+", encoding="utf-8") as lfh:
                fcntl.flock(lfh.fileno(), fcntl.LOCK_SH)
                try:
                    raw_text = self.ledger_path.read_text(encoding="utf-8")
                finally:
                    fcntl.flock(lfh.fileno(), fcntl.LOCK_UN)
        else:
            raw_text = self.ledger_path.read_text(encoding="utf-8")
        counts, est_total = self._parse_ledger_contents(raw_text)
        if self.operational and (
            any(counts.get(k, 0) < v for k, v in self.calls_used.items())
            or est_total < self._est_inr_reserved
        ):
            raise ValueError("Operational ledger moved backwards.")
        self.calls_used = counts
        self._est_inr_reserved = est_total

    def _effective_api_key(self) -> str | None:
        if self.api_key_override is not None:
            return self.api_key_override.strip() or None
        return _resolve_server_api_key()

    def _effective_access_token(self) -> str | None:
        if self.access_token_override is not None:
            return self.access_token_override.strip() or None
        return _resolve_access_token()

    def check_access(self, provided_token: str | None, *, stage: str) -> tuple[int, dict[str, Any]] | None:
        expected = self._effective_access_token()
        if not expected:
            return None
        if not provided_token or not hmac.compare_digest(provided_token.strip(), expected):
            return (
                401,
                _unavailable_response(
                    error_code="UNAUTHORIZED",
                    message="Valid judge access code required for live requests.",
                    stage=stage,
                ),
            )
        return None

    def check_access_with_limit(
        self,
        provided_token: str | None,
        *,
        client_ip_key: str,
        stage: str,
    ) -> tuple[int, dict[str, Any]] | None:
        """Verify access token while throttling repeated failed attempts per IP."""
        auth_err = self.check_access(provided_token, stage=stage)
        if auth_err is None:
            return None
        now = time.monotonic()
        cutoff = now - 60.0
        with self._lock:
            bucket = self._auth_fail_buckets.setdefault(client_ip_key, deque())
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= self.rate_limit_per_min:
                retry_after = max(1, int(math.ceil(60.0 - (now - bucket[0]))))
                payload = _unavailable_response(
                    error_code="RATE_LIMIT_EXCEEDED",
                    message=(
                        f"Too many failed access attempts ({self.rate_limit_per_min}/min). "
                        f"Wait {retry_after}s and try again."
                    ),
                    stage=stage,
                )
                payload["retry_after_s"] = retry_after
                return 429, payload
            bucket.append(now)
            if len(self._auth_fail_buckets) > 1024:
                stale = [k for k, dq in self._auth_fail_buckets.items() if not dq or dq[-1] < cutoff]
                for k in stale:
                    self._auth_fail_buckets.pop(k, None)
        return auth_err

    def _check_rate_limit(self, client_key: str, *, stage: str) -> tuple[int, dict[str, Any]] | None:
        now = time.monotonic()
        cutoff = now - 60.0
        with self._lock:
            bucket = self._rate_buckets.setdefault(client_key, deque())
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= self.rate_limit_per_min:
                retry_after = max(1, int(math.ceil(60.0 - (now - bucket[0]))))
                payload = _unavailable_response(
                    error_code="RATE_LIMIT_EXCEEDED",
                    message=f"Rate limit reached ({self.rate_limit_per_min} live requests/min). Wait {retry_after}s and try again.",
                    stage=stage,
                )
                payload["retry_after_s"] = retry_after
                return 429, payload
            bucket.append(now)
            # Bound memory for many distinct client keys.
            if len(self._rate_buckets) > 1024:
                stale = [k for k, dq in self._rate_buckets.items() if not dq or dq[-1] < cutoff]
                for k in stale:
                    self._rate_buckets.pop(k, None)
        return None

    def _try_acquire_concurrency(self, *, stage: str) -> tuple[int, dict[str, Any]] | None:
        if not self._concurrency_sem.acquire(blocking=False):
            return (
                429,
                _unavailable_response(
                    error_code="CONCURRENCY_LIMIT_REACHED",
                    message=f"Too many concurrent live requests (limit {self.max_concurrent_requests}). Please wait and retry.",
                    stage=stage,
                ),
            )
        return None

    def _release_concurrency(self) -> None:
        self._concurrency_sem.release()

    def _effective_redis_token(self) -> str | None:
        if self.redis_ledger is None:
            return None
        return self.redis_ledger.rest_token

    def _is_spend_cap_exhausted(self, est_cost: float = 0.0) -> bool:
        if self.max_global_est_inr is None:
            return False
        if self.redis_ledger is not None:
            cap_micro = _inr_to_micro_inr_floor(self.max_global_est_inr)
            cost_micro = _inr_to_micro_inr_ceil(est_cost)
            return (self._est_micro_inr_reserved + cost_micro) > cap_micro
        return (self._est_inr_reserved + est_cost) > (self.max_global_est_inr + 1e-9)

    def _reserve_call(self, product: str, limit: int, *, estimated_inr: float | None = None) -> tuple[bool, str]:
        if self.expires_at is not None and time.time() >= self.expires_at:
            return False, "AUTHORIZATION_EXPIRED"
        reserve_inr = DEFAULT_RESERVE_EST_INR[product] if estimated_inr is None else max(0.0, float(estimated_inr))
        if self.redis_ledger is not None:
            reserve_micro = _inr_to_micro_inr_ceil(reserve_inr)
            cap_micro = (
                _inr_to_micro_inr_floor(self.max_global_est_inr)
                if self.max_global_est_inr is not None
                else None
            )
            # Never hold self._lock across Redis network I/O and never fall back on failure.
            ok, reason, state = self.redis_ledger.reserve(
                product=product,
                limit=limit,
                reserve_micro_inr=reserve_micro,
                max_global_micro_inr=cap_micro,
                expires_at=self.expires_at,
            )
            if ok and state is not None:
                with self._lock:
                    if product in state.counts:
                        self.calls_used[product] = max(self.calls_used.get(product, 0), state.counts[product])
                    if state.est_micro_inr > self._est_micro_inr_reserved:
                        self._est_micro_inr_reserved = state.est_micro_inr
                        self._est_inr_reserved = self._est_micro_inr_reserved / MICRO_INR_PER_INR
            return ok, reason
        with self._lock:
            if self.ledger_path is not None:
                self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
                lock_file = self._ledger_lock_path()
                with open(lock_file, "a+", encoding="utf-8") as lfh:
                    fcntl.flock(lfh.fileno(), fcntl.LOCK_EX)
                    try:
                        # Reload durable state under cross-process exclusive lock so
                        # restarts, refreshes, new sessions, or sibling workers cannot
                        # reset or exceed the global allowance.
                        self._sync_from_ledger_locked()
                        used = self.calls_used.get(product, 0)
                        if used >= limit:
                            return False, "SESSION_BUDGET_CAP"
                        if self._is_spend_cap_exhausted(reserve_inr):
                            return False, "GLOBAL_SPEND_CAP"
                        rec = {
                            "ts_utc": datetime.now(timezone.utc).isoformat(),
                            "product": product,
                            "attempt_index": used + 1,
                            "limit": limit,
                            "estimated_inr_reserved": round(reserve_inr, 6),
                            "event": "pre_send_reservation",
                        }
                        if self.operational:
                            self._check_ledger()
                        with open(self.ledger_path, "a", encoding="utf-8") as fh:
                            fh.write(json.dumps(rec, sort_keys=True) + "\n")
                            fh.flush()
                            os.fsync(fh.fileno())
                        self.calls_used[product] = used + 1
                        self._est_inr_reserved += reserve_inr
                        return True, "OK"
                    finally:
                        fcntl.flock(lfh.fileno(), fcntl.LOCK_UN)

            used = self.calls_used.get(product, 0)
            if used >= limit:
                return False, "SESSION_BUDGET_CAP"
            if self._is_spend_cap_exhausted(reserve_inr):
                return False, "GLOBAL_SPEND_CAP"
            self.calls_used[product] = used + 1
            self._est_inr_reserved += reserve_inr
            return True, "OK"

    def _live_flag_enabled(self) -> bool:
        if self.allow_live_override is not None:
            return self.allow_live_override
        return _is_live_mode_env_enabled()

    def _is_mocked(self) -> bool:
        return isinstance(self.http_client, httpx.Client) and isinstance(
            getattr(self.http_client, "_transport", None), httpx.MockTransport
        )

    def _check_gate(self, *, stage: str, require_consent: bool, consent_live: bool, consent_audio: bool = True) -> tuple[int, dict[str, Any]] | None:
        if self.expires_at is not None and time.time() >= self.expires_at:
            return 403, _unavailable_response(
                error_code="AUTHORIZATION_EXPIRED", message="Live authorization expired.", stage=stage,
            )
        if not self._is_mocked() and not self._live_flag_enabled():
            return (
                503,
                _unavailable_response(
                    error_code="LIVE_MODE_DISABLED",
                    message=(
                        "Live voice and text processing are currently disabled on this server. "
                        "Use the offline preview or connect to an authorized live backend."
                    ),
                    stage=stage,
                ),
            )
        if not self._is_mocked() and self._effective_api_key() is None:
            return (
                503,
                _unavailable_response(
                    error_code="API_KEY_UNCONFIGURED",
                    message="Live processing credentials are not configured on this server yet. No request was sent.",
                    stage=stage,
                ),
            )
        if require_consent and not consent_live:
            return (
                400,
                _unavailable_response(
                    error_code="CONSENT_REQUIRED",
                    message="Please confirm your consent before sending this request to the live service.",
                    stage=stage,
                ),
            )
        if not consent_audio:
            return (
                400,
                _unavailable_response(
                    error_code="AUDIO_CONSENT_REQUIRED",
                    message="Please confirm audio processing consent before sending a recording for transcription.",
                    stage=stage,
                ),
            )
        return None

    def capabilities(self) -> tuple[int, dict[str, Any]]:
        live_enabled = self._live_flag_enabled()
        key_set = self._effective_api_key() is not None
        auth_required = self._effective_access_token() is not None
        redis_last_ts_ms: int | None = None
        if self.redis_ledger is not None:
            state = self.redis_ledger.read_state()
            redis_last_ts_ms = state.last_ts_ms
            with self._lock:
                for k, v in state.counts.items():
                    self.calls_used[k] = max(self.calls_used.get(k, 0), v)
                if state.est_micro_inr > self._est_micro_inr_reserved:
                    self._est_micro_inr_reserved = state.est_micro_inr
                    self._est_inr_reserved = state.est_micro_inr / MICRO_INR_PER_INR
                used = dict(state.counts)
                est_reserved = round(state.est_micro_inr / MICRO_INR_PER_INR, 4)
                affordable = {
                    product: not self._is_spend_cap_exhausted(cost)
                    for product, cost in DEFAULT_RESERVE_EST_INR.items()
                }
                # TTS is charged by actual script length, with a ₹0.01 minimum.
                affordable["bulbul"] = not self._is_spend_cap_exhausted(0.01)
        else:
            with self._lock:
                if self.ledger_path is not None:
                    self._sync_from_ledger_locked(acquire_shared_lock=True)
                used = dict(self.calls_used)
                est_reserved_raw = self._est_inr_reserved
                est_reserved = round(est_reserved_raw, 4)
                affordable = {
                    product: not self._is_spend_cap_exhausted(cost)
                    for product, cost in DEFAULT_RESERVE_EST_INR.items()
                }
                # TTS is charged by actual script length, with a ₹0.01 minimum.
                affordable["bulbul"] = not self._is_spend_cap_exhausted(0.01)
        ledger_backend = (
            "upstash_redis"
            if self.redis_ledger is not None
            else "file"
            if self.ledger_path is not None
            else "ephemeral_memory"
        )
        limits = {
            "prism": self.max_prism_calls,
            "sarvam_105b": self.max_105b_calls,
            "saaras": self.max_stt_calls,
            "bulbul": self.max_tts_calls,
            "doc_ai": self.max_doc_ai_calls,
        }
        remaining = {k: max(0, limits[k] - used.get(k, 0)) for k in limits}
        now_ms = int(math.ceil(time.time() * 1000.0))
        effective_now_ms = max(now_ms, redis_last_ts_ms or 0)
        expired = self.expires_at is not None and (
            not math.isfinite(self.expires_at)
            or self.expires_at <= 0.0
            or effective_now_ms >= int(math.floor(self.expires_at * 1000.0))
        )
        active = not expired and (self._is_mocked() or (live_enabled and key_set))
        available = {
            product: active and count > 0 and affordable[product]
            for product, count in remaining.items()
        }
        ready = any(available[p] for p in ("prism", "saaras", "doc_ai"))
        return (
            200,
            {
                "api_version": LIVE_API_VERSION,
                "live_mode_enabled": live_enabled,
                "key_configured": key_set,
                "live_ready": ready,
                "auth_required": auth_required,
                "rate_limit_per_min": self.rate_limit_per_min,
                "max_concurrent_requests": self.max_concurrent_requests,
                "durable_ledger_configured": self.ledger_path is not None or self.redis_ledger is not None,
                "ledger_backend": ledger_backend,
                "global_est_inr_reserved": est_reserved,
                "global_max_est_inr": self.max_global_est_inr,
                "data_retention": DATA_RETENTION_POLICY,
                "reason": (
                    "READY"
                    if ready
                    else "AUTHORIZATION_EXPIRED"
                    if expired
                    else "LIVE_MODE_DISABLED"
                    if not live_enabled and not self._is_mocked()
                    else "API_KEY_UNCONFIGURED"
                    if not key_set and not self._is_mocked()
                    else "BUDGET_EXHAUSTED"
                ),
                "approved_plan_sha256": None,
                "scientific_certification": False,
                "external_actions_enabled": False,
                "automatic_retries": 0,
                "models": {
                    "prism": "sarvam-prism",
                    "sarvam_105b": CHAT_MODEL,
                    "saaras": SAARAS_MODEL,
                    "bulbul": BULBUL_MODEL,
                    "doc_ai": DOC_AI_MODEL,
                },
                "pricing_estimates_inr": {
                    "saaras_per_minute": INR_PER_MINUTE_PAYG,
                    "bulbul_v4_flash_per_1k_chars": INR_PER_1K_CHARS_V4_FLASH,
                    "sarvam_105b_per_1m_input_tokens": 10.0,
                    "sarvam_105b_per_1m_output_tokens": 25.0,
                    "doc_ai_per_page": DOC_AI_INR_PER_PAGE,
                    "note": "Estimates only; verify exact wallet credits in Sarvam dashboard.",
                },
                "calls_used": used,
                "call_limits": limits,
                "calls_remaining": remaining,
                "product_available": available,
                "product_affordable": affordable,
                "ui_languages": list(UI_LOCALE_CODES),
                "primary_input_languages": list(PRIMARY_LANGUAGE_CODES),
                "exploratory_input_languages": list(EXPLORATORY_LANGUAGE_CODES),
                "supported_taxonomies": list(SUPPORTED_LIVE_TAXONOMIES),
                "saaras_rest_limitations": list(SAARAS_REST_LIMITATIONS),
                "language_matrix": _build_language_matrix(),
            },
        )

    def analyze_playground(self, body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        consent_live = body.get("consent_live_api") is True
        gate_err = self._check_gate(stage="playground_analyze", require_consent=True, consent_live=consent_live)
        if gate_err is not None:
            return gate_err

        text = body.get("text")
        if not isinstance(text, str) or not text.strip():
            return 400, _unavailable_response(
                error_code="INVALID_INPUT",
                message="Provide non-empty user text to analyze.",
                stage="playground_analyze",
            )
        text = text.strip()
        if len(text) > MAX_LIVE_TEXT_CHARS:
            return 400, _unavailable_response(
                error_code="TEXT_TOO_LONG",
                message=f"Input text exceeds {MAX_LIVE_TEXT_CHARS} characters.",
                stage="playground_analyze",
            )

        raw_locale = body.get("locale") or "en-US"
        if not isinstance(raw_locale, str):
            return 400, _unavailable_response(
                error_code="INVALID_LOCALE",
                message="locale must be a BCP-47 string.",
                stage="playground_analyze",
            )
        try:
            lang_spec = resolve_language(raw_locale)
        except ValueError:
            return 400, _unavailable_response(
                error_code="UNSUPPORTED_LOCALE",
                message=f"Unsupported language locale: {raw_locale!r}.",
                stage="playground_analyze",
                locale=raw_locale,
            )

        taxonomy_id = body.get("taxonomy_id") or TAXONOMY_ID_SCENARIOS_18
        if taxonomy_id not in SUPPORTED_LIVE_TAXONOMIES:
            return 400, _unavailable_response(
                error_code="INVALID_TAXONOMY",
                message=f"taxonomy_id must be one of {list(SUPPORTED_LIVE_TAXONOMIES)}.",
                stage="playground_analyze",
                locale=lang_spec.code,
            )
        request_advisory = body.get("request_advisory") is True

        try:
            reserved_ok, reserve_reason = self._reserve_call("prism", self.max_prism_calls)
        except LedgerUnavailableError as exc:
            safe_msg = _scrub_secrets(
                str(exc), self._effective_api_key(), self._effective_access_token(), self._effective_redis_token()
            )
            return 503, _unavailable_response(
                error_code="LEDGER_UNAVAILABLE",
                message=safe_msg,
                stage="playground_analyze",
                locale=lang_spec.code,
            )
        if not reserved_ok:
            if reserve_reason == "AUTHORIZATION_EXPIRED":
                return 403, _unavailable_response(
                    error_code="AUTHORIZATION_EXPIRED",
                    message="Live authorization expired.",
                    stage="playground_analyze",
                    locale=lang_spec.code,
                )
            msg = (
                f"Global estimated spend cap (₹{self.max_global_est_inr:.2f}) reached. Zero retries executed."
                if reserve_reason == "GLOBAL_SPEND_CAP" and self.max_global_est_inr is not None
                else f"Per-session Sarvam Prism call cap ({self.max_prism_calls}) reached. Zero retries executed."
            )
            return 429, _unavailable_response(
                error_code=reserve_reason,
                message=msg,
                stage="playground_analyze",
                locale=lang_spec.code,
            )

        api_key = self._effective_api_key()
        access_token = self._effective_access_token()
        redis_token = self._effective_redis_token()
        criteria = get_taxonomy_criteria(taxonomy_id)
        contract, prompt_sha = _build_uncertified_live_contract(taxonomy_id)
        allow_live = not self._is_mocked()
        tracked_client, timeout_flag, owns_client = _make_tracked_client(self.http_client, timeout_s=60.0)
        prism_adapter = PrismDecisionAdapter(
            api_key=api_key,
            max_calls=1,
            allow_live=allow_live,
            http_client=tracked_client,
        )

        record_id = f"cp40-{sha256_text(text + lang_spec.code + str(time.time_ns()))[:12]}"
        t0 = time.monotonic()
        try:
            record = prism_adapter.classify(
                text,
                record_id=record_id,
                language=lang_spec.code,
                taxonomy_id=taxonomy_id,
                question_id=LIVE_PRISM_QUESTION_ID,
                criteria=criteria,
                instructions=LIVE_PRISM_INSTRUCTIONS,
            )
        except httpx.TimeoutException as exc:
            safe_msg = _scrub_secrets(str(exc), api_key, access_token, redis_token)
            return 504, _unavailable_response(
                error_code="PROVIDER_TIMEOUT",
                message=f"Live Sarvam Prism request timed out (no retry or fixture fallback used): {safe_msg}",
                stage="playground_analyze",
                locale=lang_spec.code,
            )
        except (SarvamAuthError, SarvamQuotaError, SarvamBudgetCapError, SarvamIntegrationError, Exception) as exc:
            safe_msg = _scrub_secrets(str(exc), api_key, access_token, redis_token)
            is_timeout = timeout_flag.timed_out or "timed out" in safe_msg.lower() or "timeout" in safe_msg.lower()
            err_code = "PROVIDER_TIMEOUT" if is_timeout else "PRISM_CALL_FAILED"
            status_code = 504 if is_timeout else 502
            return status_code, _unavailable_response(
                error_code=err_code,
                message=f"Live Sarvam Prism request failed (no fixture fallback used): {safe_msg}",
                stage="playground_analyze",
                locale=lang_spec.code,
            )
        finally:
            if owns_client:
                tracked_client.close()
        latency_s = time.monotonic() - t0

        decision = decide(
            record,
            contract,
            now_utc=contract.created_utc,
            expected_taxonomy_sha256=contract.taxonomy_sha256,
            expected_prompt_sha256=prompt_sha,
            expected_protocol_manifest_sha256=contract.protocol_manifest_sha256,
        )

        sorted_probs = sorted(record.probabilities.items(), key=lambda kv: kv[1], reverse=True)
        top_label, top_prob = sorted_probs[0]
        runner_up_label, runner_up_prob = sorted_probs[1] if len(sorted_probs) > 1 else (None, 0.0)
        margin = top_prob - runner_up_prob
        entropy = _shannon_entropy([p for _, p in sorted_probs])

        needs_clarification = margin < MAX_CLARIFY_MARGIN or decision.outcome != DecisionOutcome.ACCEPT
        candidates = [
            {
                "id": lbl,
                "label": _normalize_intent_label(lbl),
                "probability": round(float(prob), 6),
                "description": criteria.get(lbl, ""),
            }
            for lbl, prob in sorted_probs[:6]
        ]

        clarification_question: str | None = None
        clarification_options: list[dict[str, str]] | None = None
        if needs_clarification and runner_up_label is not None:
            clarification_question = (
                f"Which meaning best matches your request? "
                f"(Top: {_normalize_intent_label(top_label)} vs {_normalize_intent_label(runner_up_label)})"
            )
            clarification_options = [
                {
                    "id": "top_only",
                    "label": _normalize_intent_label(top_label),
                    "outcome_hint": f"Record confirmed meaning as '{_normalize_intent_label(top_label)}' (no external action).",
                },
                {
                    "id": "runner_up_only",
                    "label": _normalize_intent_label(runner_up_label),
                    "outcome_hint": f"Record confirmed meaning as '{_normalize_intent_label(runner_up_label)}' (no external action).",
                },
                {
                    "id": "both",
                    "label": "Both / multiple parts apply",
                    "outcome_hint": "Keep both intents flagged for human review.",
                },
                {
                    "id": "none_of_these",
                    "label": "None of these — needs manual review",
                    "outcome_hint": "Withhold automation and keep for review.",
                },
            ]

        advisory_payload: dict[str, Any] | None = None
        advisory_error: str | None = None
        if request_advisory:
            try:
                adv_ok, adv_reason = self._reserve_call("sarvam_105b", self.max_105b_calls)
            except LedgerUnavailableError:
                adv_ok, adv_reason = False, "LEDGER_UNAVAILABLE"
            if not adv_ok:
                advisory_error = (
                    "Live budget ledger unavailable; advisory explanation skipped (no retry or fallback used)."
                    if adv_reason == "LEDGER_UNAVAILABLE"
                    else "Live authorization expired."
                    if adv_reason == "AUTHORIZATION_EXPIRED"
                    else f"Global estimated spend cap (₹{self.max_global_est_inr:.2f}) reached."
                    if adv_reason == "GLOBAL_SPEND_CAP" and self.max_global_est_inr is not None
                    else f"Sarvam 105B session call cap ({self.max_105b_calls}) reached."
                )
            else:
                chat_adapter = Sarvam105BAdapter(
                    api_key=api_key,
                    max_calls=1,
                    allow_live=allow_live,
                    http_client=self.http_client,
                )
                try:
                    adv = chat_adapter.explain(
                        ExplanationRequest(
                            utterance_excerpt=text[:1000],
                            language_code=lang_spec.code,
                            decision=decision,
                            contract=contract,
                            max_tokens=300,
                            reasoning_effort="none",
                        )
                    )
                    advisory_payload = adv.to_dict()
                except Exception as exc:
                    advisory_error = _scrub_secrets(
                        f"Advisory explanation unavailable: {exc}", api_key, access_token, redis_token
                    )

        receipt_body = {
            "schema": "viveka-live-advisory-receipt-v1",
            "stage": "analyzed",
            "locale": lang_spec.code,
            "taxonomy_id": taxonomy_id,
            "input_sha256": sha256_text(text),
            "model_id": record.provenance.model_id,
            "prediction_id": record.record_id,
            "top_label": top_label,
            "raw_top_probability": float(top_prob),
            "backend_decision": decision.outcome.value,
            "is_live": not self._is_mocked(),
            "evidence_source_kind": "live_api" if not self._is_mocked() else "offline_mock_transport",
            "is_certified_accept": False,
            "external_action_taken": False,
            "can_execute_external_action": False,
        }
        receipt = _make_receipt(receipt_body)
        reason_codes = [
            {"code": code, "explanation": REASON_CODE_EXPLANATIONS.get(code, code)}
            for code in decision.reason_codes
        ]

        return (
            200,
            {
                "status": "READY",
                "inference_succeeded": True,
                "mode": "LIVE_SARVAM_API" if not self._is_mocked() else "OFFLINE_MOCK_LIVE_PATH",
                "provenance": "LIVE_SARVAM_API" if not self._is_mocked() else "OFFLINE_FIXTURE_NOT_LIVE_API",
                "evidence_source_kind": "live_api" if not self._is_mocked() else "offline_mock_transport",
                "is_live": not self._is_mocked(),
                "is_empirical": False,
                "is_certified": False,
                "fallback_used": False,
                "locale": lang_spec.code,
                "input_text": text,
                "taxonomy_id": taxonomy_id,
                "model_revision": record.provenance.model_id,
                "prediction_id": record.record_id,
                "top_intent": _normalize_intent_label(top_label),
                "top_intent_id": top_label,
                "raw_top_probability": round(float(top_prob), 6),
                "top2_margin": round(float(margin), 6),
                "entropy_nats": round(float(entropy), 6),
                "calibrated_available": False,
                "latency_s": round(latency_s, 3),
                "candidates": candidates,
                "backend_decision": decision.outcome.value,
                "primary_decision": "Escalate" if decision.outcome == DecisionOutcome.ABSTAIN else "Clarify" if needs_clarification else "Accept",
                "reason_codes": reason_codes,
                "clarification_question": clarification_question,
                "clarification_options": clarification_options,
                "advisory_explanation": advisory_payload,
                "advisory_error": advisory_error,
                "receipt": receipt,
                "external_action_taken": False,
                "human_reviewer_contacted": False,
                "can_execute_external_action": False,
            },
        )

    def clarify_playground(self, body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        if body.get("confirmed") is not True:
            return 400, _unavailable_response(
                error_code="CONFIRMATION_REQUIRED",
                message="Explicit confirmed=true is required to record a user clarification choice.",
                stage="playground_clarify",
            )
        choice_id = body.get("choice_id")
        analysis_sha = body.get("analysis_sha256")
        locale = body.get("locale")
        backend_decision = body.get("backend_decision")
        if (
            not isinstance(choice_id, str)
            or choice_id not in ("top_only", "runner_up_only", "both", "none_of_these")
            or not isinstance(analysis_sha, str)
            or len(analysis_sha) != 64
        ):
            return 400, _unavailable_response(
                error_code="INVALID_INPUT",
                message="Valid choice_id and 64-hex analysis_sha256 are required.",
                stage="playground_clarify",
            )
        raw_backend_decision = body.get("backend_decision")
        if raw_backend_decision is None:
            preserved_decision = "REVIEW"
        elif isinstance(raw_backend_decision, str) and raw_backend_decision in ("REVIEW", "ABSTAIN"):
            preserved_decision = raw_backend_decision
        else:
            return 400, _unavailable_response(
                error_code="INVALID_DECISION",
                message="backend_decision must be 'REVIEW' or 'ABSTAIN' for uncertified live clarification.",
                stage="playground_clarify",
            )
        receipt = _make_receipt(
            {
                "schema": "viveka-live-advisory-receipt-v1",
                "stage": "clarified",
                "original_receipt_sha256": analysis_sha,
                "locale": locale if isinstance(locale, str) else "unknown",
                "choice_id": choice_id,
                "confirmed": True,
                "preserved_backend_decision": preserved_decision,
                "is_certified_accept": False,
                "external_action_taken": False,
                "can_execute_external_action": False,
            }
        )
        return (
            200,
            {
                "status": "RESOLVED",
                "choice_id": choice_id,
                "confirmed": True,
                "preserved_backend_decision": receipt["body"]["preserved_backend_decision"],
                "note": "Clarification recorded locally. It never promotes REVIEW to ACCEPT or triggers external actions.",
                "receipt": receipt,
                "external_action_taken": False,
                "human_reviewer_contacted": False,
                "can_execute_external_action": False,
            },
        )

    def transcribe_voice(self, body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        consent_live = body.get("consent_live_api") is True
        consent_audio = body.get("consent_audio_processing") is True
        gate_err = self._check_gate(
            stage="voice_transcribe",
            require_consent=True,
            consent_live=consent_live,
            consent_audio=consent_audio,
        )
        if gate_err is not None:
            return gate_err

        raw_b64 = body.get("audio_base64")
        if not isinstance(raw_b64, str) or not raw_b64.strip():
            return 400, _unavailable_response(
                error_code="MISSING_AUDIO",
                message="Provide base64-encoded audio data.",
                stage="voice_transcribe",
            )
        try:
            audio_bytes = base64.b64decode(raw_b64.strip(), validate=True)
        except (binascii.Error, ValueError):
            return 400, _unavailable_response(
                error_code="INVALID_AUDIO_ENCODING",
                message="audio_base64 is not valid base64.",
                stage="voice_transcribe",
            )
        if len(audio_bytes) == 0 or len(audio_bytes) > MAX_AUDIO_BYTES:
            return 400, _unavailable_response(
                error_code="INVALID_AUDIO_SIZE",
                message=f"Audio payload must be 1..{MAX_AUDIO_BYTES} bytes (<= 30s REST clip).",
                stage="voice_transcribe",
            )

        raw_locale = body.get("language_code") or "unknown"
        if not isinstance(raw_locale, str):
            return 400, _unavailable_response(
                error_code="INVALID_LOCALE",
                message="language_code must be a string.",
                stage="voice_transcribe",
            )
        try:
            api_lang = "unknown" if raw_locale == "unknown" else sarvam_locale_for(raw_locale, "stt_rest")
        except ValueError:
            return 400, _unavailable_response(
                error_code="UNSUPPORTED_LOCALE",
                message=f"Unsupported language locale for Saaras transcription: {raw_locale!r}.",
                stage="voice_transcribe",
                locale=raw_locale,
            )
        filename = str(body.get("filename") or "recording.webm")[:80]
        content_type = str(body.get("content_type") or "audio/webm")[:64]

        try:
            stt_req = TranscriptionRequest(
                audio_bytes=audio_bytes,
                filename=filename,
                content_type=content_type,
                language_code=api_lang,
                mode="transcribe",
            )
        except (SarvamValidationError, SarvamBudgetCapError) as exc:
            return 400, _unavailable_response(
                error_code="INVALID_STT_REQUEST",
                message=str(exc),
                stage="voice_transcribe",
                locale=raw_locale,
            )

        try:
            stt_ok, stt_reason = self._reserve_call("saaras", self.max_stt_calls)
        except LedgerUnavailableError as exc:
            safe_msg = _scrub_secrets(
                str(exc), self._effective_api_key(), self._effective_access_token(), self._effective_redis_token()
            )
            return 503, _unavailable_response(
                error_code="LEDGER_UNAVAILABLE",
                message=safe_msg,
                stage="voice_transcribe",
                locale=raw_locale,
            )
        if not stt_ok:
            if stt_reason == "AUTHORIZATION_EXPIRED":
                return 403, _unavailable_response(
                    error_code="AUTHORIZATION_EXPIRED",
                    message="Live authorization expired.",
                    stage="voice_transcribe",
                    locale=raw_locale,
                )
            msg = (
                f"Global estimated spend cap (₹{self.max_global_est_inr:.2f}) reached. Zero retries executed."
                if stt_reason == "GLOBAL_SPEND_CAP" and self.max_global_est_inr is not None
                else f"Per-session Saaras STT call cap ({self.max_stt_calls}) reached. Zero retries executed."
            )
            return 429, _unavailable_response(
                error_code=stt_reason,
                message=msg,
                stage="voice_transcribe",
                locale=raw_locale,
            )

        api_key = self._effective_api_key()
        access_token = self._effective_access_token()
        redis_token = self._effective_redis_token()
        allow_live = not self._is_mocked()
        tracked_client, timeout_flag, owns_client = _make_tracked_client(self.http_client, timeout_s=45.0)
        adapter = SaarasSTTAdapter(
            api_key=api_key,
            max_calls=1,
            allow_live=allow_live,
            http_client=tracked_client,
        )
        try:
            tr = adapter.transcribe(stt_req)
        except httpx.TimeoutException as exc:
            safe_msg = _scrub_secrets(str(exc), api_key, access_token, redis_token)
            return 504, _unavailable_response(
                error_code="PROVIDER_TIMEOUT",
                message=f"Live Saaras transcription timed out (no retry or scripted fallback used): {safe_msg}",
                stage="voice_transcribe",
                locale=raw_locale,
            )
        except Exception as exc:
            safe_msg = _scrub_secrets(str(exc), api_key, access_token, redis_token)
            is_timeout = timeout_flag.timed_out or "timed out" in safe_msg.lower() or "timeout" in safe_msg.lower()
            err_code = "PROVIDER_TIMEOUT" if is_timeout else "SAARAS_CALL_FAILED"
            status_code = 504 if is_timeout else 502
            return status_code, _unavailable_response(
                error_code=err_code,
                message=f"Live Saaras transcription failed (no scripted fallback used): {safe_msg}",
                stage="voice_transcribe",
                locale=raw_locale,
            )
        finally:
            if owns_client:
                tracked_client.close()

        return (
            200,
            {
                "status": "TRANSCRIPT_READY",
                "inference_succeeded": True,
                "is_live": not self._is_mocked(),
                "evidence_source_kind": "live_api" if not self._is_mocked() else "offline_mock_transport",
                "fallback_used": False,
                "transcript": tr.transcript,
                "detected_language_code": tr.language_code,
                "language_probability": tr.language_probability,
                "model": tr.model,
                "audio_sha256": tr.audio_sha256,
                "request_id": tr.request_id,
                "latency_s": round(tr.latency_s, 3),
                "requires_user_confirmation": True,
                "limitations": list(tr.limitations),
                "transcript_sha256": sha256_text(tr.transcript),
            },
        )

    def synthesize_voice(self, body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        consent_live = body.get("consent_live_api") is True
        gate_err = self._check_gate(stage="voice_synthesize", require_consent=True, consent_live=consent_live)
        if gate_err is not None:
            return gate_err

        raw_locale = body.get("language_code") or "en-IN"
        if not isinstance(raw_locale, str):
            return 400, _unavailable_response(
                error_code="INVALID_LOCALE",
                message="language_code must be a string.",
                stage="voice_synthesize",
            )
        try:
            tts_lang = sarvam_locale_for(raw_locale, "tts")
        except ValueError:
            return 400, _unavailable_response(
                error_code="UNSUPPORTED_LOCALE",
                message=f"Unsupported language locale for Bulbul synthesis: {raw_locale!r}.",
                stage="voice_synthesize",
                locale=raw_locale,
            )
        outcome_raw = str(body.get("outcome") or "REVIEW").upper()
        if outcome_raw not in ("ACCEPT", "REVIEW", "ABSTAIN"):
            outcome_raw = "REVIEW"
        reason_code = str(body.get("reason_code") or "UNCERTIFIED_GROUP")[:64]
        top_label = body.get("top_label")
        top_prob = body.get("top_probability")
        if not isinstance(top_label, str):
            top_label = None
        if isinstance(top_prob, bool) or not isinstance(top_prob, (int, float)):
            top_prob = None

        auth = ExecutionAuthorization(
            can_execute_external_action=False,
            requires_external_policy_gate=True,
            boundary_note="Advisory speech synthesis never authorizes external actions.",
        )
        dr = DecisionResult(
            outcome=DecisionOutcome(outcome_raw),
            recommended_label=top_label,
            top_probability=float(top_prob) if top_prob is not None else None,
            rescaled_confidence=None,
            prediction_set=(),
            prediction_set_size=0,
            conformal_calibrated=False,
            reason_codes=(reason_code,),
            evidence_references={},
            execution_authorization=auth,
            is_certified_accept=False,
            disclaimer="Uncertified statistical screening guidance.",
        )

        # Build strictly through ApprovedSpeechScript — blocks prohibited claims!
        custom_text = body.get("approved_text")
        try:
            if isinstance(custom_text, str) and custom_text.strip():
                script = ApprovedSpeechScript._validated(
                    text=custom_text.strip(),
                    language_code=tts_lang,
                    source_kind="validated_advisory_text",
                    bound_outcome=outcome_raw,
                )
            else:
                script = ApprovedSpeechScript.from_decision_result(dr, language_code=tts_lang)
        except SarvamValidationError as exc:
            return 400, _unavailable_response(
                error_code="SPEECH_SCRIPT_REJECTED",
                message=str(exc),
                stage="voice_synthesize",
                locale=tts_lang,
            )

        tts_cap = (
            self.max_tts_chars_override
            if self.max_tts_chars_override is not None
            else (250 if self.operational else None)
        )
        if tts_cap is not None and len(script.text) > tts_cap:
            return 400, _unavailable_response(
                error_code="SPEECH_SCRIPT_TOO_LONG",
                message=f"Live replies are limited to {tts_cap} characters.",
                stage="voice_synthesize",
            )
        est_tts_inr = max(0.01, len(script.text) * INR_PER_1K_CHARS_V4_FLASH / 1000.0)
        try:
            tts_ok, tts_reason = self._reserve_call("bulbul", self.max_tts_calls, estimated_inr=est_tts_inr)
        except LedgerUnavailableError as exc:
            safe_msg = _scrub_secrets(
                str(exc), self._effective_api_key(), self._effective_access_token(), self._effective_redis_token()
            )
            return 503, _unavailable_response(
                error_code="LEDGER_UNAVAILABLE",
                message=safe_msg,
                stage="voice_synthesize",
                locale=tts_lang,
            )
        if not tts_ok:
            if tts_reason == "AUTHORIZATION_EXPIRED":
                return 403, _unavailable_response(
                    error_code="AUTHORIZATION_EXPIRED",
                    message="Live authorization expired.",
                    stage="voice_synthesize",
                    locale=tts_lang,
                )
            msg = (
                f"Global estimated spend cap (₹{self.max_global_est_inr:.2f}) reached. Zero retries executed."
                if tts_reason == "GLOBAL_SPEND_CAP" and self.max_global_est_inr is not None
                else f"Per-session Bulbul TTS call cap ({self.max_tts_calls}) reached. Zero retries executed."
            )
            return 429, _unavailable_response(
                error_code=tts_reason,
                message=msg,
                stage="voice_synthesize",
                locale=tts_lang,
            )

        api_key = self._effective_api_key()
        access_token = self._effective_access_token()
        redis_token = self._effective_redis_token()
        allow_live = not self._is_mocked()
        tracked_client, timeout_flag, owns_client = _make_tracked_client(self.http_client, timeout_s=45.0)
        adapter = BulbulTTSAdapter(
            api_key=api_key,
            model=BULBUL_MODEL,
            speaker=DEFAULT_SPEAKER_V4,
            max_calls=1,
            allow_live=allow_live,
            http_client=tracked_client,
        )
        try:
            res = adapter.synthesize(script, codec="wav")
        except httpx.TimeoutException as exc:
            safe_msg = _scrub_secrets(str(exc), api_key, access_token, redis_token)
            return 504, _unavailable_response(
                error_code="PROVIDER_TIMEOUT",
                message=f"Live Bulbul synthesis timed out (no retry or synthetic tone fallback used): {safe_msg}",
                stage="voice_synthesize",
                locale=tts_lang,
            )
        except Exception as exc:
            safe_msg = _scrub_secrets(str(exc), api_key, access_token, redis_token)
            is_timeout = timeout_flag.timed_out or "timed out" in safe_msg.lower() or "timeout" in safe_msg.lower()
            err_code = "PROVIDER_TIMEOUT" if is_timeout else "BULBUL_CALL_FAILED"
            status_code = 504 if is_timeout else 502
            return status_code, _unavailable_response(
                error_code=err_code,
                message=f"Live Bulbul synthesis failed (no synthetic tone fallback used): {safe_msg}",
                stage="voice_synthesize",
                locale=tts_lang,
            )
        finally:
            if owns_client:
                tracked_client.close()

        return (
            200,
            {
                "status": "AUDIO_READY",
                "inference_succeeded": True,
                "is_live": not self._is_mocked(),
                "evidence_source_kind": "live_api" if not self._is_mocked() else "offline_mock_transport",
                "fallback_used": False,
                "audio_base64": base64.b64encode(res.audio_bytes).decode("ascii"),
                "mime_type": f"audio/{res.codec}",
                "codec": res.codec,
                "audio_sha256": res.audio_sha256,
                "char_count": res.char_count,
                "estimated_inr": round(res.estimated_inr, 4),
                "language_code": res.language_code,
                "model": res.model,
                "speaker": res.speaker,
                "request_id": res.request_id,
                "latency_s": round(res.latency_s, 3),
                "bound_outcome": res.bound_outcome,
            },
        )

    def extract_document(self, body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        """Extract untrusted text from PDF/image via Sarvam Document AI (in-memory only)."""
        consent_live = body.get("consent_live_api") is True
        consent_doc = body.get("consent_document_processing") is True
        gate_err = self._check_gate(
            stage="document_extract",
            require_consent=True,
            consent_live=consent_live,
        )
        if gate_err is not None:
            return gate_err
        if not consent_doc:
            return 400, _unavailable_response(
                error_code="DOCUMENT_CONSENT_REQUIRED",
                message="Explicit consent_document_processing=true is required before sending a document to Document AI.",
                stage="document_extract",
            )

        raw_b64 = body.get("file_base64")
        if not isinstance(raw_b64, str) or not raw_b64.strip():
            return 400, _unavailable_response(
                error_code="MISSING_DOCUMENT",
                message="Provide a base64-encoded PDF or image file.",
                stage="document_extract",
            )
        content_type = str(body.get("content_type") or "").split(";", 1)[0].strip().lower()
        if content_type not in ALLOWED_DOC_MIME_TYPES:
            return 400, _unavailable_response(
                error_code="UNSUPPORTED_FILE_TYPE",
                message="Supported Document AI formats are PDF, PNG, JPEG, and WebP.",
                stage="document_extract",
            )
        try:
            file_bytes = base64.b64decode(raw_b64.strip(), validate=True)
        except (binascii.Error, ValueError):
            return 400, _unavailable_response(
                error_code="INVALID_DOCUMENT_ENCODING",
                message="file_base64 is not valid base64.",
                stage="document_extract",
            )
        if len(file_bytes) == 0 or len(file_bytes) > MAX_UPLOAD_DOC_BYTES:
            return 400, _unavailable_response(
                error_code="INVALID_DOCUMENT_SIZE",
                message=f"Document must be 1..{MAX_UPLOAD_DOC_BYTES} bytes (10 MB max).",
                stage="document_extract",
            )

        raw_locale = body.get("language") or "en-IN"
        if not isinstance(raw_locale, str):
            return 400, _unavailable_response(
                error_code="INVALID_LOCALE",
                message="language must be a BCP-47 string.",
                stage="document_extract",
            )
        try:
            doc_lang = sarvam_locale_for(raw_locale, "doc_ai")
        except ValueError:
            return 400, _unavailable_response(
                error_code="UNSUPPORTED_LOCALE",
                message=f"Unsupported language locale for Document AI: {raw_locale!r}.",
                stage="document_extract",
                locale=raw_locale,
            )
        if doc_lang not in ALLOWED_DOC_AI_LANGUAGES:
            return 400, _unavailable_response(
                error_code="UNSUPPORTED_LOCALE",
                message=f"Language {doc_lang!r} is not supported by Document AI.",
                stage="document_extract",
                locale=raw_locale,
            )

        filename = os.path.basename(str(body.get("filename") or "document.pdf"))[:80] or "document.pdf"
        try:
            doc_req = DocumentParseRequest(
                file_bytes=file_bytes,
                filename=filename,
                content_type=content_type,
                language=doc_lang,
                output_format="json",
            )
        except (SarvamValidationError, SarvamBudgetCapError) as exc:
            return 400, _unavailable_response(
                error_code="INVALID_DOCUMENT_REQUEST",
                message=str(exc),
                stage="document_extract",
                locale=doc_lang,
            )

        if self.operational or self.enforce_doc_validation:
            from conformaindic.operational import valid_document

            if not valid_document(file_bytes, content_type):
                return 400, _unavailable_response(
                    error_code="INVALID_DOCUMENT_REQUEST",
                    message="Use a readable PDF of at most two pages or a single PNG, JPEG or WebP image.",
                    stage="document_extract",
                )
        try:
            reserved, reason = self._reserve_call(
                "doc_ai",
                self.max_doc_ai_calls,
                estimated_inr=DEFAULT_RESERVE_EST_INR["doc_ai"],
            )
        except LedgerUnavailableError as exc:
            safe_msg = _scrub_secrets(
                str(exc), self._effective_api_key(), self._effective_access_token(), self._effective_redis_token()
            )
            return 503, _unavailable_response(
                error_code="LEDGER_UNAVAILABLE",
                message=safe_msg,
                stage="document_extract",
                locale=doc_lang,
            )
        if not reserved:
            if reason == "AUTHORIZATION_EXPIRED":
                return 403, _unavailable_response(
                    error_code="AUTHORIZATION_EXPIRED",
                    message="Live authorization expired.",
                    stage="document_extract",
                    locale=doc_lang,
                )
            code = "GLOBAL_SPEND_CAP" if reason == "GLOBAL_SPEND_CAP" else "SESSION_BUDGET_CAP"
            msg = (
                f"Global estimated spend cap (₹{self.max_global_est_inr:.2f}) reached. Zero retries executed."
                if reason == "GLOBAL_SPEND_CAP" and self.max_global_est_inr is not None
                else f"Document AI call limit ({self.max_doc_ai_calls}) reached. Zero retries executed."
            )
            return 429, _unavailable_response(error_code=code, message=msg, stage="document_extract", locale=doc_lang)

        api_key = self._effective_api_key()
        allow_live = not self._is_mocked()
        tracked_client, timeout_flag, should_close = _make_tracked_client(self.http_client, timeout_s=45.0)
        adapter = DocumentAIAdapter(
            api_key=api_key,
            max_jobs=1,
            max_polls=6,
            poll_interval_s=0.0 if self._is_mocked() else 2.0,
            timeout_s=45.0,
            allow_live=allow_live,
            http_client=tracked_client,
        )
        t0 = time.monotonic()
        try:
            extract = adapter.parse_document(doc_req)
        except Exception as exc:
            if timeout_flag.timed_out:
                return 504, _unavailable_response(
                    error_code="PROVIDER_TIMEOUT",
                    message="Document AI request timed out. No synthetic text was substituted.",
                    stage="document_extract",
                    locale=doc_lang,
                )
            return 502, _unavailable_response(
                error_code="DOC_AI_CALL_FAILED",
                message="Document AI extraction failed. No fixture text was substituted.",
                stage="document_extract",
                locale=doc_lang,
            )
        finally:
            if should_close:
                tracked_client.close()
        latency_s = time.monotonic() - t0

        return (
            200,
            {
                "status": "EXTRACTED",
                "is_live": not self._is_mocked(),
                "evidence_source_kind": "live_api" if not self._is_mocked() else "offline_mock_transport",
                "fallback_used": False,
                "model": DOC_AI_MODEL,
                "job_id": extract.job_id,
                "filename": extract.filename,
                "language": extract.language,
                "document_sha256": extract.document_sha256,
                "pages_processed": extract.pages_processed,
                "raw_text_length": extract.raw_text_length,
                "sanitized_text": extract.sanitized_text,
                "truncated": extract.truncated,
                "injection_flags": list(extract.injection_flags),
                "trusted": False,
                "requires_user_confirmation": True,
                "estimated_inr": round(extract.estimated_inr, 4),
                "latency_s": round(latency_s, 3),
                "retention": "in_memory_only_discarded_after_response",
            },
        )


_DEFAULT_CONTROLLER: LiveSessionController | None = None
_DEFAULT_CONTROLLER_LOCK = threading.Lock()


def _get_default_controller() -> LiveSessionController:
    global _DEFAULT_CONTROLLER
    if _DEFAULT_CONTROLLER is None:
        with _DEFAULT_CONTROLLER_LOCK:
            if _DEFAULT_CONTROLLER is None:
                _DEFAULT_CONTROLLER = LiveSessionController()
    return _DEFAULT_CONTROLLER


def dispatch_live_api(
    method: str,
    path: str,
    body: dict[str, Any] | None = None,
    *,
    controller: LiveSessionController | None = None,
    provided_token: str | None = None,
    client_key: str = "local",
    client_ip_key: str | None = None,
) -> tuple[int, dict[str, Any]] | None:
    if not path.startswith("/api/v2/live/"):
        return None
    ctrl = controller or _get_default_controller()

    if method == "GET" and path == "/api/v2/live/capabilities":
        try:
            return ctrl.capabilities()
        except LedgerUnavailableError as exc:
            return 503, _unavailable_response(
                error_code="LEDGER_UNAVAILABLE",
                message=_scrub_secrets(
                    str(exc), ctrl._effective_api_key(), ctrl._effective_access_token(), ctrl._effective_redis_token()
                ),
                stage="capabilities",
            )

    if method == "POST":
        ip_key = client_ip_key or client_key
        auth_err = ctrl.check_access_with_limit(provided_token, client_ip_key=ip_key, stage=path)
        if auth_err is not None:
            return auth_err
        rate_err = ctrl._check_rate_limit(client_key, stage=path)
        if rate_err is not None:
            return rate_err
        data = body if body is not None else {}
        if not isinstance(data, dict):
            return 400, _unavailable_response(
                error_code="INVALID_INPUT",
                message="Request body must be a JSON object.",
                stage=path,
            )
        if path == "/api/v2/live/playground/clarify":
            return ctrl.clarify_playground(data)
        if path in (
            "/api/v2/live/playground/analyze",
            "/api/v2/live/voice/transcribe",
            "/api/v2/live/voice/synthesize",
            "/api/v2/live/document/extract",
        ):
            conc_err = ctrl._try_acquire_concurrency(stage=path)
            if conc_err is not None:
                return conc_err
            try:
                if path == "/api/v2/live/playground/analyze":
                    return ctrl.analyze_playground(data)
                if path == "/api/v2/live/voice/transcribe":
                    return ctrl.transcribe_voice(data)
                if path == "/api/v2/live/document/extract":
                    return ctrl.extract_document(data)
                return ctrl.synthesize_voice(data)
            finally:
                ctrl._release_concurrency()

    return 404, _unavailable_response(
        error_code="NOT_FOUND",
        message="This live action is not available on this server. Please refresh the page and try again.",
        stage="dispatch",
    )
