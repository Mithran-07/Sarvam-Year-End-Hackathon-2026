"""CP44-F3 tests: Upstash Redis atomic ledger, cross-origin HTTPS CORS, secrets, and max uploads.

All external services (Upstash Redis REST and Sarvam APIs) are mocked via ``httpx.MockTransport``
or local test servers — zero outbound network calls and zero real Sarvam API calls.
"""

from __future__ import annotations

import base64
import fcntl
import io
import json
import os
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from http.server import ThreadingHTTPServer
from pathlib import Path
from typing import Any

import httpx
import pytest

from conformaindic.data.taxonomy import MASSIVE_18_SCENARIO_CRITERIA
from conformaindic.integrations.fixtures import fixture_prism_response
from conformaindic.integrations.saaras import MAX_AUDIO_BYTES
from conformaindic.live_server import (
    MAX_AUDIO_JSON_BODY_BYTES,
    _origin_matches_allowed,
    make_live_handler,
    validate_remote_live_config,
)
from conformaindic.viveka_live import (
    LIVE_PRISM_QUESTION_ID,
    LedgerUnavailableError,
    LiveSessionController,
    MAX_UPLOAD_DOC_BYTES,
    MICRO_INR_PER_INR,
    UpstashRedisLedger,
    VALID_LIVE_PRODUCTS,
    _UPSTASH_READ_LUA,
    _UPSTASH_RESERVE_LUA,
    _inr_to_micro_inr_ceil,
    _inr_to_micro_inr_floor,
    validate_upstash_ledger_key,
    validate_upstash_rest_url,
)
from conformaindic.web_adapter import create_server

REPO_ROOT = Path(__file__).resolve().parents[1]
ENTRYPOINT = REPO_ROOT / "scripts" / "production_entrypoint.py"
MOCK_REDIS_URL = "https://mock-ledger.upstash.io"
MOCK_REDIS_TOKEN = "upstash-secret-token-0123456789abcdef"
MOCK_API_KEY = "sk-cp44f3-never-leak-key"
MOCK_ACCESS_TOKEN = "judge-access-token-0123456789abcdef"
VERCEL_ORIGIN = "https://viveka-ai.vercel.app"
RENDER_HOST = "viveka-ai-v2.onrender.com"


class SimulatedUpstashStore:
    """Thread-safe (and optionally file-backed cross-process) Upstash REST simulator.

    Implements the exact Lua reservation invariants (integer micro-INR, monotonic clock,
    strict corruption detection, single-hash storage, and zero TTL expiry of spent counters).
    """

    def __init__(self, *, backing_path: Path | None = None) -> None:
        self._lock = threading.Lock()
        self._backing_path = backing_path
        self.hashes: dict[str, dict[str, str]] = {}
        self.ttls: dict[str, int] = {}
        self.non_hash_keys: set[str] = set()
        self.requests: list[list[Any]] = []
        self.fail_next_eval: Exception | None = None
        self.commit_then_fail_next_eval: Exception | None = None
        self.override_response: httpx.Response | None = None

    def _load(self) -> dict[str, dict[str, str]]:
        if self._backing_path is None or not self._backing_path.is_file():
            return self.hashes
        raw = self._backing_path.read_text(encoding="utf-8")
        return json.loads(raw) if raw.strip() else {}

    def _save(self, data: dict[str, dict[str, str]]) -> None:
        self.hashes = data
        if self._backing_path is not None:
            tmp = self._backing_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(data), encoding="utf-8")
            os.replace(tmp, self._backing_path)

    def _with_lock(self, fn: Any) -> Any:
        with self._lock:
            if self._backing_path is None:
                return fn(self.hashes)
            lock_path = self._backing_path.with_suffix(".lock")
            self._backing_path.parent.mkdir(parents=True, exist_ok=True)
            with open(lock_path, "a+", encoding="utf-8") as lfh:
                fcntl.flock(lfh.fileno(), fcntl.LOCK_EX)
                try:
                    data = self._load()
                    res = fn(data)
                    self._save(data)
                    return res
                finally:
                    fcntl.flock(lfh.fileno(), fcntl.LOCK_UN)

    def _execute(self, cmd: list[Any]) -> Any:
        op = cmd[0]
        if op == "HMGET":
            key = cmd[1]
            fields = cmd[2:]

            def do_hmget(store: dict[str, dict[str, str]]) -> list[str | None]:
                h = store.get(key, {})
                return [h.get(f) for f in fields]

            return {"result": self._with_lock(do_hmget)}

        if op == "EVAL":
            script, numkeys, key = cmd[1], cmd[2], cmd[3]
            assert numkeys == 1 and isinstance(numkeys, int)

            def parse_strict_int(val: str | None) -> int | None:
                if val is None or not isinstance(val, str) or not val.isascii() or not val.isdigit():
                    return None
                n = int(val)
                return n if 0 <= n <= 9_007_199_254_740_991 else None

            if script == _UPSTASH_READ_LUA:
                def do_read(store: dict[str, dict[str, str]]) -> list[str]:
                    if key in self.ttls and self.ttls[key] >= 0:
                        return ["ERR", "CORRUPT_LEDGER"]
                    if key in self.non_hash_keys:
                        return ["ERR", "CORRUPT_LEDGER"]
                    if key not in store:
                        return ["ABSENT", "0", "0", "0", "0", "0", "0", "0", "0"]
                    h = store[key]
                    if not h:
                        return ["ERR", "CORRUPT_LEDGER"]
                    out = ["OK"]
                    for field in (*VALID_LIVE_PRODUCTS, "est_micro_inr", "seq", "last_ts_ms"):
                        n = parse_strict_int(h.get(field))
                        if n is None:
                            return ["ERR", "CORRUPT_LEDGER"]
                        out.append(str(n))
                    return out

                return {"result": self._with_lock(do_read)}

            assert script == _UPSTASH_RESERVE_LUA
            product, limit_s, reserve_s, has_cap_s, cap_s, now_s, expires_s, ts_utc = cmd[4:12]

            def do_eval(store: dict[str, dict[str, str]]) -> list[str]:
                if product not in VALID_LIVE_PRODUCTS:
                    return ["ERR", "INVALID_PRODUCT"]
                limit = parse_strict_int(limit_s)
                reserve_micro = parse_strict_int(reserve_s)
                has_cap = parse_strict_int(has_cap_s)
                cap_micro = parse_strict_int(cap_s)
                now_ms = parse_strict_int(now_s)
                expires_ms = parse_strict_int(expires_s)
                if None in (limit, reserve_micro, has_cap, cap_micro, now_ms, expires_ms):
                    return ["ERR", "INVALID_ARGS"]
                assert limit is not None and reserve_micro is not None and has_cap is not None
                assert cap_micro is not None and now_ms is not None and expires_ms is not None
                if has_cap not in (0, 1) or (has_cap == 1 and cap_micro <= 0):
                    return ["ERR", "INVALID_ARGS"]

                if key in self.ttls and self.ttls[key] >= 0:
                    return ["ERR", "CORRUPT_LEDGER"]
                if key in self.non_hash_keys:
                    return ["ERR", "CORRUPT_LEDGER"]

                if key not in store:
                    counts = {p_name: 0 for p_name in VALID_LIVE_PRODUCTS}
                    used = 0
                    spent_micro = 0
                    seq = 0
                    last_ts_ms = 0
                else:
                    h = store[key]
                    if not h:
                        return ["ERR", "CORRUPT_LEDGER"]
                    counts = {}
                    for p_name in VALID_LIVE_PRODUCTS:
                        p_val = parse_strict_int(h.get(p_name))
                        if p_val is None:
                            return ["ERR", "CORRUPT_LEDGER"]
                        counts[p_name] = p_val
                    used = counts[product]
                    spent_raw = parse_strict_int(h.get("est_micro_inr"))
                    seq_raw = parse_strict_int(h.get("seq"))
                    last_raw = parse_strict_int(h.get("last_ts_ms"))
                    if None in (spent_raw, seq_raw, last_raw):
                        return ["ERR", "CORRUPT_LEDGER"]
                    assert spent_raw is not None and seq_raw is not None and last_raw is not None
                    spent_micro = spent_raw
                    seq = seq_raw
                    last_ts_ms = last_raw

                eff_now = max(now_ms, last_ts_ms)
                if expires_ms > 0 and eff_now >= expires_ms:
                    return ["DENY", "AUTHORIZATION_EXPIRED", str(used), str(spent_micro)]
                if used >= limit:
                    return ["DENY", "SESSION_BUDGET_CAP", str(used), str(spent_micro)]
                if spent_micro > (9_007_199_254_740_991 - reserve_micro) or seq >= 9_007_199_254_740_991 or used >= 9_007_199_254_740_991:
                    return ["ERR", "CORRUPT_LEDGER"]
                new_spent = spent_micro + reserve_micro
                if has_cap == 1 and new_spent > cap_micro:
                    return ["DENY", "GLOBAL_SPEND_CAP", str(used), str(spent_micro)]
                new_used = used + 1
                new_seq = seq + 1
                counts[product] = new_used
                h_target = store.setdefault(key, {})
                h_target.update(
                    {
                        **{p_name: str(counts[p_name]) for p_name in VALID_LIVE_PRODUCTS},
                        "est_micro_inr": str(new_spent),
                        "seq": str(new_seq),
                        "last_ts_ms": str(eff_now),
                        "last_ts_utc": ts_utc,
                        "last_product": product,
                        "last_attempt_index": str(new_used),
                        "last_limit": str(limit),
                        "last_est_micro_inr": str(reserve_micro),
                        "last_event": "pre_send_reservation",
                    }
                )
                return ["OK", "OK", str(new_used), str(new_spent), str(new_seq)]

            return {"result": self._with_lock(do_eval)}

        return {"error": f"ERR unsupported op {op}"}

    def make_client(self) -> httpx.Client:
        def handler(request: httpx.Request) -> httpx.Response:
            assert str(request.url) == MOCK_REDIS_URL
            assert request.method == "POST"
            assert request.headers.get("Authorization") == f"Bearer {MOCK_REDIS_TOKEN}"
            cmd = json.loads(request.content.decode("utf-8"))
            with self._lock:
                self.requests.append(cmd)
                if self.override_response is not None:
                    resp = self.override_response
                    self.override_response = None
                    return resp
                if cmd[0] == "EVAL" and cmd[1] == _UPSTASH_RESERVE_LUA and self.fail_next_eval is not None:
                    exc = self.fail_next_eval
                    self.fail_next_eval = None
                    raise exc
                commit_exc = (
                    self.commit_then_fail_next_eval
                    if cmd[0] == "EVAL" and cmd[1] == _UPSTASH_RESERVE_LUA
                    else None
                )
                if commit_exc is not None:
                    self.commit_then_fail_next_eval = None
            body = self._execute(cmd)
            if commit_exc is not None:
                raise commit_exc
            return httpx.Response(200, json=body)

        return httpx.Client(transport=httpx.MockTransport(handler))


def _mock_sarvam_client(*, call_log: list[str] | None = None) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        if call_log is not None:
            call_log.append(f"{request.method} {request.url.path}")
        if request.url.path == "/v2/systemone":
            return httpx.Response(
                200,
                json=fixture_prism_response(
                    question_id=LIVE_PRISM_QUESTION_ID,
                    options=list(MASSIVE_18_SCENARIO_CRITERIA.keys()),
                    winner="calendar",
                    p_top=0.72,
                    runner_up="lists",
                    p_second=0.18,
                ),
            )
        if request.url.path == "/speech-to-text":
            return httpx.Response(
                200,
                json={
                    "transcript": "Synthetic test transcript",
                    "language_code": "en-IN",
                    "language_probability": 0.99,
                    "request_id": "req-stt-max",
                },
            )
        if request.url.path.endswith("/parse"):
            return httpx.Response(200, json={"job_id": "job-maxdoc", "status": "pending"})
        if request.url.path.endswith("/status"):
            return httpx.Response(200, json={"status": "completed"})
        if request.url.path.endswith("/results"):
            return httpx.Response(
                200,
                json={
                    "job_id": "job-maxdoc",
                    "type": "digitise",
                    "status": "completed",
                    "usage": {"pages_processed": 2},
                    "documents": [
                        {"pages": [{"page_num": 1, "blocks": [{"text": "Synthetic max doc", "reading_order": 1}]}]}
                    ],
                },
            )
        return httpx.Response(404, json={"error": "unexpected"})

    return httpx.Client(transport=httpx.MockTransport(handler))


def _build_two_page_pdf_bytes(target_size: int | None = None) -> bytes:
    """Build a valid, unencrypted, minimal 2-page PDF padded safely via comment line."""
    # Construct valid PDF with explicit byte offsets for xref table.
    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R 4 0 R] /Count 2 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] >>\nendobj\n",
        b"4 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] >>\nendobj\n",
    ]
    header = b"%PDF-1.4\n"
    trailer_prefix = b"xref\n0 5\n0000000000 65535 f \n"
    # First measure without padding.
    def assemble(pad_len: int) -> bytes:
        buf = bytearray(header)
        if pad_len > 0:
            buf.extend(b"%")
            buf.extend(b"A" * (pad_len - 2))
            buf.extend(b"\n")
        offsets: list[int] = []
        for obj in objects:
            offsets.append(len(buf))
            buf.extend(obj)
        xref_offset = len(buf)
        buf.extend(trailer_prefix)
        for off in offsets:
            buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
        buf.extend(
            f"trailer\n<< /Size 5 /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n".encode("ascii")
        )
        return bytes(buf)

    base = assemble(0)
    if target_size is None:
        return base
    pad_needed = target_size - len(base)
    assert pad_needed >= 2
    built = assemble(pad_needed)
    for _ in range(4):
        diff = len(built) - target_size
        if diff == 0:
            break
        pad_needed -= diff
        assert pad_needed >= 2
        built = assemble(pad_needed)
    assert len(built) == target_size
    return built


def _http_req(
    method: str,
    url: str,
    *,
    body: dict | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, dict[str, str], bytes]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    hdrs = dict(headers or {})
    if body is not None and "Content-Type" not in hdrs:
        hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read()
    except urllib.error.HTTPError as err:
        return err.code, {k.lower(): v for k, v in err.headers.items()}, err.read()


def test_upstash_validation_micro_inr_and_secret_scrubbing() -> None:
    assert validate_upstash_rest_url("https://Example-DB.upstash.io/") == "https://example-db.upstash.io"
    for bad_url in (
        "",
        "http://example.upstash.io",
        "https://example.upstash.io/custom",
        "https://example.upstash.io?a=1",
        "https://user:pass@example.upstash.io",
        "https://127.0.0.1",
        "https://localhost",
        "https://example.upstash.io:8443",
        "https://*.upstash.io",
        "https://example.upstash.io.",
        "https://10.0.0.1",
    ):
        with pytest.raises(ValueError):
            validate_upstash_rest_url(bad_url)

    assert validate_upstash_ledger_key("viveka:cp44:judge_ledger") == "viveka:cp44:judge_ledger"
    for bad_key in ("", "bad key", "bad/key", "key\n", "a" * 129):
        with pytest.raises(ValueError):
            validate_upstash_ledger_key(bad_key)

    # Conservative rounding: reservations ceil, spend caps floor
    assert _inr_to_micro_inr_ceil(0.05) == 50_000
    assert _inr_to_micro_inr_ceil(0.0000001) == 1
    assert _inr_to_micro_inr_floor(15.00) == 15_000_000
    assert _inr_to_micro_inr_floor(0.0000019) == 1
    with pytest.raises(ValueError):
        _inr_to_micro_inr_ceil(float("nan"))
    with pytest.raises(ValueError):
        _inr_to_micro_inr_floor(-1.0)
    with pytest.raises(ValueError):
        _inr_to_micro_inr_ceil(True)  # type: ignore[arg-type]

    ledger = UpstashRedisLedger(rest_url=MOCK_REDIS_URL, rest_token=MOCK_REDIS_TOKEN)
    assert MOCK_REDIS_TOKEN not in repr(ledger)
    assert "token=<set>" in repr(ledger)

    # Non-ASCII REST tokens must fail closed before reaching httpx header encoding.
    with pytest.raises(ValueError, match="printable ASCII"):
        UpstashRedisLedger(rest_url=MOCK_REDIS_URL, rest_token="é" * 20)

    # Sub-micro-INR spend cap must fail closed at controller construction time.
    store = SimulatedUpstashStore()
    with pytest.raises(ValueError, match="0.000001"):
        LiveSessionController(
            allow_live_override=True,
            api_key_override=MOCK_API_KEY,
            access_token_override=MOCK_ACCESS_TOKEN,
            expires_at=time.time() + 3600,
            max_global_est_inr=0.0000001,
            ledger_path=None,
            redis_ledger=UpstashRedisLedger(
                rest_url=MOCK_REDIS_URL,
                rest_token=MOCK_REDIS_TOKEN,
                http_client=store.make_client(),
            ),
        )


def test_upstash_ambiguous_failure_fail_closed_zero_retry_and_no_fallback() -> None:
    store = SimulatedUpstashStore()
    sarvam_calls: list[str] = []
    ledger = UpstashRedisLedger(
        rest_url=MOCK_REDIS_URL,
        rest_token=MOCK_REDIS_TOKEN,
        http_client=store.make_client(),
    )
    ctrl = LiveSessionController(
        http_client=_mock_sarvam_client(call_log=sarvam_calls),
        allow_live_override=True,
        api_key_override=MOCK_API_KEY,
        access_token_override=MOCK_ACCESS_TOKEN,
        expires_at=time.time() + 3600,
        max_prism_calls=2,
        max_global_est_inr=0.10,
        ledger_path=None,
        redis_ledger=ledger,
    )

    # Case 1: Ambiguous failure where Redis actually COMMITTED before ReadTimeout hit client.
    store.commit_then_fail_next_eval = httpx.ReadTimeout(f"timeout bearing {MOCK_REDIS_TOKEN}")
    st1, r1 = ctrl.analyze_playground({"text": "hello", "locale": "en-US", "consent_live_api": True})
    assert st1 == 503 and r1["error_code"] == "LEDGER_UNAVAILABLE"
    assert r1["fallback_used"] is False
    assert sarvam_calls == []  # Zero Sarvam calls when reservation confirmation failed
    assert MOCK_REDIS_TOKEN not in json.dumps(r1)
    assert MOCK_API_KEY not in json.dumps(r1)
    # Exactly 1 reserve EVAL sent (zero retries) after initial atomic read EVAL sync
    assert sum(1 for c in store.requests if c[0] == "EVAL" and c[1] == _UPSTASH_RESERVE_LUA) == 1
    # Committed count persisted in Redis (conservatively burned 1 slot; never bypassed)
    st_caps, caps = ctrl.capabilities()
    assert st_caps == 200 and caps["calls_used"]["prism"] == 1
    assert caps["ledger_backend"] == "upstash_redis"
    assert caps["durable_ledger_configured"] is True

    # Case 2: Subsequent clean call succeeds for slot 2/2.
    st2, r2 = ctrl.analyze_playground({"text": "hello", "locale": "en-US", "consent_live_api": True})
    assert st2 == 200 and r2["status"] == "READY"
    assert len(sarvam_calls) == 1

    # Case 3: Slot 3/2 denied atomically by Redis cap (zero fallback to ephemeral memory).
    st3, r3 = ctrl.analyze_playground({"text": "hello", "locale": "en-US", "consent_live_api": True})
    assert st3 == 429 and r3["error_code"] == "SESSION_BUDGET_CAP"
    assert len(sarvam_calls) == 1

    # Case 4: Non-200 HTTP, malformed JSON, error field, and corrupt hash all fail closed (503).
    store.override_response = httpx.Response(502, text=f"bad gateway {MOCK_REDIS_TOKEN}")
    with pytest.raises(LedgerUnavailableError) as exc_info:
        ledger.read_state()
    assert MOCK_REDIS_TOKEN not in str(exc_info.value)

    store.override_response = httpx.Response(200, text="not-json")
    with pytest.raises(LedgerUnavailableError):
        ledger.read_state()

    store.override_response = httpx.Response(200, json={"error": "ERR script boom"})
    with pytest.raises(LedgerUnavailableError):
        ledger.read_state()

    store.hashes[ledger.ledger_key]["est_micro_inr"] = "not-an-int"
    with pytest.raises(LedgerUnavailableError):
        ledger.read_state()


def test_upstash_concurrency_restart_persistence_and_expiry(tmp_path: Path) -> None:
    store = SimulatedUpstashStore()
    ledger1 = UpstashRedisLedger(
        rest_url=MOCK_REDIS_URL,
        rest_token=MOCK_REDIS_TOKEN,
        http_client=store.make_client(),
    )
    exp = time.time() + 3600
    ctrl1 = LiveSessionController(
        http_client=_mock_sarvam_client(),
        allow_live_override=True,
        api_key_override=MOCK_API_KEY,
        access_token_override=MOCK_ACCESS_TOKEN,
        expires_at=exp,
        max_prism_calls=4,
        max_global_est_inr=0.15,  # Allows exactly 3 Prism calls at 0.05 INR each (integer micro-INR!)
        ledger_path=None,
        redis_ledger=ledger1,
    )
    # Restart simulation: second controller with fresh memory pointing at same Redis store.
    ledger2 = UpstashRedisLedger(
        rest_url=MOCK_REDIS_URL,
        rest_token=MOCK_REDIS_TOKEN,
        http_client=store.make_client(),
    )
    ctrl2 = LiveSessionController(
        http_client=_mock_sarvam_client(),
        allow_live_override=True,
        api_key_override=MOCK_API_KEY,
        access_token_override=MOCK_ACCESS_TOKEN,
        expires_at=exp,
        max_prism_calls=4,
        max_global_est_inr=0.15,
        ledger_path=None,
        redis_ledger=ledger2,
    )

    with ThreadPoolExecutor(max_workers=8) as pool:
        statuses = list(
            pool.map(
                lambda i: (ctrl1 if i % 2 == 0 else ctrl2).analyze_playground(
                    {"text": f"race {i}", "locale": "en-US", "consent_live_api": True}
                ),
                range(8),
            )
        )
    codes = [s[0] for s in statuses]
    assert codes.count(200) == 3
    assert codes.count(429) == 5
    assert all(b["error_code"] == "GLOBAL_SPEND_CAP" for code, b in statuses if code == 429)

    # Restarted third controller observes exact persisted integer micro-INR counts.
    ctrl3 = LiveSessionController(
        http_client=_mock_sarvam_client(),
        allow_live_override=True,
        api_key_override=MOCK_API_KEY,
        access_token_override=MOCK_ACCESS_TOKEN,
        expires_at=exp,
        max_prism_calls=4,
        max_global_est_inr=0.15,
        ledger_path=None,
        redis_ledger=UpstashRedisLedger(
            rest_url=MOCK_REDIS_URL,
            rest_token=MOCK_REDIS_TOKEN,
            http_client=store.make_client(),
        ),
    )
    _, caps3 = ctrl3.capabilities()
    assert caps3["calls_used"]["prism"] == 3
    assert caps3["global_est_inr_reserved"] == 0.15
    assert int(store.hashes[ledger1.ledger_key]["est_micro_inr"]) == 150_000

    # Clock rollback attack: last_ts_ms in Redis is ahead of caller clock -> denied AUTHORIZATION_EXPIRED.
    future_ms = int((time.time() + 120) * 1000)
    store.hashes[ledger1.ledger_key]["last_ts_ms"] = str(future_ms)
    ok_exp, reason_exp, _ = ledger1.reserve(
        product="prism",
        limit=10,
        reserve_micro_inr=50_000,
        max_global_micro_inr=10 * MICRO_INR_PER_INR,
        expires_at=time.time() + 60,  # Apparently unexpired locally, but behind last_ts_ms
    )
    assert ok_exp is False and reason_exp == "AUTHORIZATION_EXPIRED"

    # capabilities() must agree with Lua's monotonic clock expiry guard.
    ctrl_exp = LiveSessionController(
        http_client=_mock_sarvam_client(),
        allow_live_override=True,
        api_key_override=MOCK_API_KEY,
        access_token_override=MOCK_ACCESS_TOKEN,
        expires_at=time.time() + 60,
        max_prism_calls=4,
        max_global_est_inr=1.0,
        ledger_path=None,
        redis_ledger=ledger1,
    )
    _, caps_exp = ctrl_exp.capabilities()
    assert caps_exp["live_ready"] is False and caps_exp["reason"] == "AUTHORIZATION_EXPIRED"

    # Partial hash (product counter exists without meta) and corrupt sibling product field fail closed.
    store.hashes["partial:key"] = {"prism": "2"}
    partial_ledger = UpstashRedisLedger(
        rest_url=MOCK_REDIS_URL,
        rest_token=MOCK_REDIS_TOKEN,
        ledger_key="partial:key",
        http_client=store.make_client(),
    )
    with pytest.raises(LedgerUnavailableError):
        partial_ledger.read_state()
    with pytest.raises(LedgerUnavailableError):
        partial_ledger.reserve(
            product="prism",
            limit=5,
            reserve_micro_inr=50_000,
            max_global_micro_inr=1_000_000,
            expires_at=time.time() + 3600,
        )

    # Populated ledger missing sibling product counters (legacy partial layout) must fail closed.
    for missing_prod in VALID_LIVE_PRODUCTS:
        incomplete_key = f"missing:{missing_prod}"
        row = {p: "0" for p in VALID_LIVE_PRODUCTS}
        row.update({"est_micro_inr": "50000", "seq": "1", "last_ts_ms": "1000"})
        del row[missing_prod]
        store.hashes[incomplete_key] = row
        inc_ledger = UpstashRedisLedger(
            rest_url=MOCK_REDIS_URL,
            rest_token=MOCK_REDIS_TOKEN,
            ledger_key=incomplete_key,
            http_client=store.make_client(),
        )
        with pytest.raises(LedgerUnavailableError):
            inc_ledger.read_state()
        with pytest.raises(LedgerUnavailableError):
            inc_ledger.reserve(
                product=missing_prod,
                limit=5,
                reserve_micro_inr=50_000,
                max_global_micro_inr=1_000_000,
                expires_at=time.time() + 3600,
            )

    # Populated ledger with expiring TTL, non-hash type, or junk-only field must fail closed.
    store.hashes["ttl:key"] = {
        **{p: "0" for p in VALID_LIVE_PRODUCTS},
        "est_micro_inr": "0",
        "seq": "0",
        "last_ts_ms": "1000",
    }
    store.ttls["ttl:key"] = 60_000
    ttl_ledger = UpstashRedisLedger(
        rest_url=MOCK_REDIS_URL,
        rest_token=MOCK_REDIS_TOKEN,
        ledger_key="ttl:key",
        http_client=store.make_client(),
    )
    with pytest.raises(LedgerUnavailableError):
        ttl_ledger.read_state()
    with pytest.raises(LedgerUnavailableError):
        ttl_ledger.reserve(
            product="prism",
            limit=5,
            reserve_micro_inr=50_000,
            max_global_micro_inr=1_000_000,
            expires_at=time.time() + 3600,
        )

    store.hashes["junk:key"] = {"unrelated": "1"}
    junk_ledger = UpstashRedisLedger(
        rest_url=MOCK_REDIS_URL,
        rest_token=MOCK_REDIS_TOKEN,
        ledger_key="junk:key",
        http_client=store.make_client(),
    )
    with pytest.raises(LedgerUnavailableError):
        junk_ledger.read_state()

    store.non_hash_keys.add("wrongtype:key")
    wt_ledger = UpstashRedisLedger(
        rest_url=MOCK_REDIS_URL,
        rest_token=MOCK_REDIS_TOKEN,
        ledger_key="wrongtype:key",
        http_client=store.make_client(),
    )
    with pytest.raises(LedgerUnavailableError):
        wt_ledger.read_state()
    with pytest.raises(LedgerUnavailableError):
        wt_ledger.reserve(
            product="prism",
            limit=5,
            reserve_micro_inr=50_000,
            max_global_micro_inr=1_000_000,
            expires_at=time.time() + 3600,
        )

    store.hashes["sibling:key"] = {
        **{p: "0" for p in VALID_LIVE_PRODUCTS},
        "last_ts_ms": "1000",
        "est_micro_inr": "50000",
        "seq": "1",
        "doc_ai": "CORRUPT",
    }
    sibling_ledger = UpstashRedisLedger(
        rest_url=MOCK_REDIS_URL,
        rest_token=MOCK_REDIS_TOKEN,
        ledger_key="sibling:key",
        http_client=store.make_client(),
    )
    with pytest.raises(LedgerUnavailableError):
        sibling_ledger.reserve(
            product="prism",
            limit=5,
            reserve_micro_inr=50_000,
            max_global_micro_inr=1_000_000,
            expires_at=time.time() + 3600,
        )

    # Real multi-process atomic reservation across two Python worker subprocesses.
    backing = tmp_path / "mp_redis.json"
    worker_code = (
        "import json, sys, time\n"
        "from pathlib import Path\n"
        "import httpx\n"
        "sys.path.insert(0, str(Path(sys.argv[1]) / 'src'))\n"
        "sys.path.insert(0, str(Path(sys.argv[1]) / 'tests'))\n"
        "from test_cp44_f3_upstash import SimulatedUpstashStore, MOCK_REDIS_URL, MOCK_REDIS_TOKEN\n"
        "from conformaindic.viveka_live import UpstashRedisLedger\n"
        "store = SimulatedUpstashStore(backing_path=Path(sys.argv[2]))\n"
        "ledger = UpstashRedisLedger(rest_url=MOCK_REDIS_URL, rest_token=MOCK_REDIS_TOKEN, http_client=store.make_client())\n"
        "ok_count = 0\n"
        "for _ in range(4):\n"
        "    ok, _r, _s = ledger.reserve(product='prism', limit=3, reserve_micro_inr=50000, max_global_micro_inr=500000, expires_at=time.time()+60)\n"
        "    if ok: ok_count += 1\n"
        "print(ok_count)\n"
    )
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    p1 = subprocess.Popen([sys.executable, "-c", worker_code, str(REPO_ROOT), str(backing)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
    p2 = subprocess.Popen([sys.executable, "-c", worker_code, str(REPO_ROOT), str(backing)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
    out1, err1 = p1.communicate(timeout=15)
    out2, err2 = p2.communicate(timeout=15)
    assert p1.returncode == 0, err1
    assert p2.returncode == 0, err2
    assert int(out1.strip()) + int(out2.strip()) == 3


def test_cross_origin_https_cors_and_secret_non_leakage() -> None:
    store = SimulatedUpstashStore()
    ledger = UpstashRedisLedger(
        rest_url=MOCK_REDIS_URL,
        rest_token=MOCK_REDIS_TOKEN,
        http_client=store.make_client(),
    )
    ctrl = LiveSessionController(
        http_client=_mock_sarvam_client(),
        allow_live_override=True,
        api_key_override=MOCK_API_KEY,
        access_token_override=MOCK_ACCESS_TOKEN,
        expires_at=time.time() + 3600,
        max_prism_calls=3,
        max_global_est_inr=5.0,
        ledger_path=None,
        redis_ledger=ledger,
    )

    # Pure matcher checks
    assert _origin_matches_allowed(
        VERCEL_ORIGIN, RENDER_HOST, (VERCEL_ORIGIN,), operational=False, require_origin=True, allow_cross_origin_https=True
    )
    assert not _origin_matches_allowed(
        VERCEL_ORIGIN, RENDER_HOST, (VERCEL_ORIGIN,), operational=False, require_origin=True, allow_cross_origin_https=False
    )
    assert not _origin_matches_allowed(
        VERCEL_ORIGIN, RENDER_HOST, (VERCEL_ORIGIN,), operational=True, require_origin=True, allow_cross_origin_https=True
    )
    for bad_origin in (
        "https://evil.vercel.app",
        "https://viveka-ai.vercel.app.evil.com",
        "http://viveka-ai.vercel.app",
        "https://viveka-ai.vercel.app/path",
        None,
    ):
        assert not _origin_matches_allowed(
            bad_origin, RENDER_HOST, (VERCEL_ORIGIN,), operational=False, require_origin=True, allow_cross_origin_https=True
        )

    srv = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        make_live_handler(
            controller=ctrl,
            static_dir=None,
            allowed_origins=(VERCEL_ORIGIN,),
            require_origin=True,
            allow_cross_origin_https=True,
        ),
    )
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        # Preflight OPTIONS for allowed Vercel origin
        st_opt, h_opt, _ = _http_req(
            "OPTIONS",
            f"{base}/api/v2/live/playground/analyze",
            headers={"Origin": VERCEL_ORIGIN, "Host": RENDER_HOST},
        )
        assert st_opt == 204
        assert h_opt.get("access-control-allow-origin") == VERCEL_ORIGIN
        assert "authorization" in (h_opt.get("access-control-allow-headers") or "").lower()
        assert h_opt.get("vary") == "Origin"

        # Preflight OPTIONS for unauthorized origin omits ACAO
        st_opt_bad, h_opt_bad, _ = _http_req(
            "OPTIONS",
            f"{base}/api/v2/live/playground/analyze",
            headers={"Origin": "https://attacker.example", "Host": RENDER_HOST},
        )
        assert st_opt_bad == 204
        assert "access-control-allow-origin" not in h_opt_bad

        # Live POST from exact Vercel origin succeeds and echoes CORS + zero secrets
        st_ok, h_ok, b_ok = _http_req(
            "POST",
            f"{base}/api/v2/live/playground/analyze",
            body={"text": "schedule meeting", "locale": "en-US", "consent_live_api": True},
            headers={
                "Origin": "HTTPS://Viveka-AI.Vercel.App/",
                "Host": RENDER_HOST,
                "Authorization": f"Bearer {MOCK_ACCESS_TOKEN}",
            },
        )
        assert st_ok == 200
        assert h_ok.get("access-control-allow-origin") == VERCEL_ORIGIN
        text_ok = b_ok.decode("utf-8")
        for secret in (MOCK_API_KEY, MOCK_ACCESS_TOKEN, MOCK_REDIS_TOKEN):
            assert secret not in text_ok

        # /readyz fails closed with 503 LEDGER_UNAVAILABLE when Redis is unreachable, zero secret leak
        store.override_response = httpx.Response(503, text=f"down {MOCK_REDIS_TOKEN}")
        st_r, _, b_r = _http_req("GET", f"{base}/readyz")
        ready = json.loads(b_r.decode("utf-8"))
        assert st_r == 503 and ready["ok"] is False and ready["reason"] == "LEDGER_UNAVAILABLE"
        assert ready["durable_ledger_configured"] is True
        for secret in (MOCK_API_KEY, MOCK_ACCESS_TOKEN, MOCK_REDIS_TOKEN):
            assert secret not in b_r.decode("utf-8")
    finally:
        srv.shutdown()
        srv.server_close()

    # Cross-origin HTTPS disallowed when allow_cross_origin_https=False must NOT emit ACAO on OPTIONS/403
    srv_closed = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        make_live_handler(
            controller=ctrl,
            static_dir=None,
            allowed_origins=(VERCEL_ORIGIN,),
            require_origin=True,
            allow_cross_origin_https=False,
        ),
    )
    t_closed = threading.Thread(target=srv_closed.serve_forever, daemon=True)
    t_closed.start()
    try:
        base_c = f"http://127.0.0.1:{srv_closed.server_address[1]}"
        st_oc, h_oc, _ = _http_req(
            "OPTIONS",
            f"{base_c}/api/v2/live/playground/analyze",
            headers={"Origin": VERCEL_ORIGIN, "Host": RENDER_HOST},
        )
        assert st_oc == 204 and "access-control-allow-origin" not in h_oc
        st_pc, h_pc, _ = _http_req(
            "POST",
            f"{base_c}/api/v2/live/playground/analyze",
            body={"text": "hello", "locale": "en-US", "consent_live_api": True},
            headers={"Origin": VERCEL_ORIGIN, "Host": RENDER_HOST, "Authorization": f"Bearer {MOCK_ACCESS_TOKEN}"},
        )
        assert st_pc == 403 and "access-control-allow-origin" not in h_pc
    finally:
        srv_closed.shutdown()
        srv_closed.server_close()

    # Mode A web_adapter case-insensitive exact-origin CORS
    off_srv = create_server(host="127.0.0.1", port=0, static_dir=None, allowed_origins=(VERCEL_ORIGIN,))
    off_t = threading.Thread(target=off_srv.serve_forever, daemon=True)
    off_t.start()
    try:
        base_off = f"http://127.0.0.1:{off_srv.server_address[1]}"
        st_o, h_o, _ = _http_req(
            "GET",
            f"{base_off}/api/v2/capabilities",
            headers={"Origin": "HTTPS://Viveka-AI.Vercel.App/"},
        )
        assert st_o == 200 and h_o.get("access-control-allow-origin") == VERCEL_ORIGIN
    finally:
        off_srv.shutdown()
        off_srv.server_close()


def test_remote_config_and_entrypoint_upstash_guards(tmp_path: Path) -> None:
    future = (datetime.now(timezone.utc) + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    # Valid Upstash remote config accepted without LIVE_SESSION_LEDGER_PATH
    validate_remote_live_config(
        host="0.0.0.0",
        allow_remote=True,
        access_token=MOCK_ACCESS_TOKEN,
        ledger_path=None,
        max_global_est_inr="15.00",
        expires_at_utc=future,
        upstash_redis_url=MOCK_REDIS_URL,
        upstash_redis_token=MOCK_REDIS_TOKEN,
        upstash_redis_key="viveka:cp44:judge_ledger",
    )
    # Contradictory file + Upstash rejected
    with pytest.raises(ValueError, match="not both"):
        validate_remote_live_config(
            host="0.0.0.0",
            allow_remote=True,
            access_token=MOCK_ACCESS_TOKEN,
            ledger_path=str(tmp_path / "l.jsonl"),
            max_global_est_inr="15.00",
            expires_at_utc=future,
            upstash_redis_url=MOCK_REDIS_URL,
            upstash_redis_token=MOCK_REDIS_TOKEN,
        )
    # URL without token rejected
    with pytest.raises(ValueError, match="together"):
        validate_remote_live_config(
            host="0.0.0.0",
            allow_remote=True,
            access_token=MOCK_ACCESS_TOKEN,
            ledger_path=None,
            max_global_est_inr="15.00",
            expires_at_utc=future,
            upstash_redis_url=MOCK_REDIS_URL,
            upstash_redis_token=None,
        )
    # Short token rejected on non-loopback
    with pytest.raises(ValueError, match="UPSTASH_REDIS_REST_TOKEN"):
        validate_remote_live_config(
            host="0.0.0.0",
            allow_remote=True,
            access_token=MOCK_ACCESS_TOKEN,
            ledger_path=None,
            max_global_est_inr="15.00",
            expires_at_utc=future,
            upstash_redis_url=MOCK_REDIS_URL,
            upstash_redis_token="short-tok",
        )
    # Sub-micro-INR and overflow caps rejected on non-loopback Upstash configs
    with pytest.raises(ValueError, match="0.000001"):
        validate_remote_live_config(
            host="0.0.0.0",
            allow_remote=True,
            access_token=MOCK_ACCESS_TOKEN,
            ledger_path=None,
            max_global_est_inr="0.0000001",
            expires_at_utc=future,
            upstash_redis_url=MOCK_REDIS_URL,
            upstash_redis_token=MOCK_REDIS_TOKEN,
        )
    with pytest.raises(ValueError, match="micro-INR range"):
        validate_remote_live_config(
            host="0.0.0.0",
            allow_remote=True,
            access_token=MOCK_ACCESS_TOKEN,
            ledger_path=None,
            max_global_est_inr="99999999999",
            expires_at_utc=future,
            upstash_redis_url=MOCK_REDIS_URL,
            upstash_redis_token=MOCK_REDIS_TOKEN,
        )

    base_env = {"PATH": os.environ.get("PATH", ""), "HOME": str(tmp_path)}
    common_live = {
        **base_env,
        "VIVEKA_DEPLOY_MODE": "live",
        "CONFORMAINDIC_LIVE_MODE": "1",
        "CONFORMAINDIC_ALLOW_REMOTE_LIVE": "1",
        "SARVAM_API_KEY": MOCK_API_KEY,
        "LIVE_ACCESS_TOKEN": MOCK_ACCESS_TOKEN,
        "LIVE_GLOBAL_MAX_EST_INR": "5.00",
        "LIVE_EXPIRES_AT_UTC": future,
        "CONFORMAINDIC_CORS_ORIGINS": VERCEL_ORIGIN,
    }
    # Entrypoint rejects http:// Upstash URL without leaking token
    p_http = subprocess.run(
        [sys.executable, str(ENTRYPOINT)],
        env={**common_live, "UPSTASH_REDIS_REST_URL": "http://insecure.upstash.io", "UPSTASH_REDIS_REST_TOKEN": MOCK_REDIS_TOKEN},
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert p_http.returncode == 2 and "UPSTASH_REDIS_REST_URL" in p_http.stderr
    assert MOCK_REDIS_TOKEN not in p_http.stderr

    # Entrypoint rejects non-ASCII Upstash token without leaking token
    bad_tok = "é" * 20
    p_tok = subprocess.run(
        [sys.executable, str(ENTRYPOINT)],
        env={**common_live, "UPSTASH_REDIS_REST_URL": MOCK_REDIS_URL, "UPSTASH_REDIS_REST_TOKEN": bad_tok},
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert p_tok.returncode == 2 and "printable ASCII" in p_tok.stderr
    assert bad_tok not in p_tok.stderr

    # Entrypoint rejects LIVE_ALLOW_CROSS_ORIGIN_HTTPS=1 without CONFORMAINDIC_CORS_ORIGINS even if LIVE_REQUIRE_ORIGIN=0
    no_cors = {k: v for k, v in common_live.items() if k != "CONFORMAINDIC_CORS_ORIGINS"}
    p_cors = subprocess.run(
        [sys.executable, str(ENTRYPOINT)],
        env={
            **no_cors,
            "LIVE_REQUIRE_ORIGIN": "0",
            "LIVE_ALLOW_CROSS_ORIGIN_HTTPS": "1",
            "UPSTASH_REDIS_REST_URL": MOCK_REDIS_URL,
            "UPSTASH_REDIS_REST_TOKEN": MOCK_REDIS_TOKEN,
        },
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert p_cors.returncode == 2 and "CONFORMAINDIC_CORS_ORIGINS" in p_cors.stderr


def test_max_supported_document_synthetic_upload() -> None:
    pytest.importorskip("pypdf")
    store = SimulatedUpstashStore()
    ledger = UpstashRedisLedger(
        rest_url=MOCK_REDIS_URL,
        rest_token=MOCK_REDIS_TOKEN,
        http_client=store.make_client(),
    )
    ctrl = LiveSessionController(
        http_client=_mock_sarvam_client(),
        allow_live_override=True,
        api_key_override=MOCK_API_KEY,
        access_token_override=MOCK_ACCESS_TOKEN,
        expires_at=time.time() + 3600,
        max_doc_ai_calls=2,
        max_global_est_inr=10.0,
        ledger_path=None,
        redis_ledger=ledger,
        enforce_doc_validation=True,
    )

    # Exact MAX_UPLOAD_DOC_BYTES (10 MB) valid 2-page synthetic PDF
    max_pdf = _build_two_page_pdf_bytes(MAX_UPLOAD_DOC_BYTES)
    assert len(max_pdf) == MAX_UPLOAD_DOC_BYTES
    max_pdf_b64 = base64.b64encode(max_pdf).decode("ascii")
    assert len(json.dumps({"file_base64": max_pdf_b64}).encode("utf-8")) < MAX_AUDIO_JSON_BODY_BYTES

    srv = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        make_live_handler(
            controller=ctrl,
            static_dir=None,
            allowed_origins=(VERCEL_ORIGIN,),
            require_origin=True,
            allow_cross_origin_https=True,
        ),
    )
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        hdrs = {
            "Origin": VERCEL_ORIGIN,
            "Host": RENDER_HOST,
            "Authorization": f"Bearer {MOCK_ACCESS_TOKEN}",
        }
        st_doc, _, b_doc = _http_req(
            "POST",
            f"{base}/api/v2/live/document/extract",
            body={
                "file_base64": max_pdf_b64,
                "filename": "max-two-page.pdf",
                "content_type": "application/pdf",
                "language": "en-IN",
                "consent_live_api": True,
                "consent_document_processing": True,
            },
            headers=hdrs,
        )
        assert st_doc == 200 and json.loads(b_doc)["status"] == "EXTRACTED"

        # 10 MB + 1 byte document rejected with 400 INVALID_DOCUMENT_SIZE
        over_pdf_b64 = base64.b64encode(max_pdf + b"\x00").decode("ascii")
        st_doc_over, _, b_doc_over = _http_req(
            "POST",
            f"{base}/api/v2/live/document/extract",
            body={
                "file_base64": over_pdf_b64,
                "filename": "over.pdf",
                "content_type": "application/pdf",
                "language": "en-IN",
                "consent_live_api": True,
                "consent_document_processing": True,
            },
            headers=hdrs,
        )
        assert st_doc_over == 400 and json.loads(b_doc_over)["error_code"] == "INVALID_DOCUMENT_SIZE"
    finally:
        srv.shutdown()
        srv.server_close()


def test_max_supported_audio_synthetic_upload() -> None:
    store = SimulatedUpstashStore()
    ledger = UpstashRedisLedger(
        rest_url=MOCK_REDIS_URL,
        rest_token=MOCK_REDIS_TOKEN,
        http_client=store.make_client(),
    )
    ctrl = LiveSessionController(
        http_client=_mock_sarvam_client(),
        allow_live_override=True,
        api_key_override=MOCK_API_KEY,
        access_token_override=MOCK_ACCESS_TOKEN,
        expires_at=time.time() + 3600,
        max_stt_calls=2,
        max_global_est_inr=10.0,
        ledger_path=None,
        redis_ledger=ledger,
    )

    # Exact MAX_AUDIO_BYTES (10 MB) synthetic WAV header + silence
    max_wav = (b"RIFF" + b"\x00\x00\x00\x00" + b"WAVEfmt ") + (b"\x00" * (MAX_AUDIO_BYTES - 16))
    assert len(max_wav) == MAX_AUDIO_BYTES
    max_wav_b64 = base64.b64encode(max_wav).decode("ascii")
    assert len(json.dumps({"audio_base64": max_wav_b64}).encode("utf-8")) < MAX_AUDIO_JSON_BODY_BYTES

    srv = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        make_live_handler(
            controller=ctrl,
            static_dir=None,
            allowed_origins=(VERCEL_ORIGIN,),
            require_origin=True,
            allow_cross_origin_https=True,
        ),
    )
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        hdrs = {
            "Origin": VERCEL_ORIGIN,
            "Host": RENDER_HOST,
            "Authorization": f"Bearer {MOCK_ACCESS_TOKEN}",
        }
        st_stt, _, b_stt = _http_req(
            "POST",
            f"{base}/api/v2/live/voice/transcribe",
            body={
                "audio_base64": max_wav_b64,
                "filename": "max-audio.wav",
                "content_type": "audio/wav",
                "language_code": "en-IN",
                "consent_live_api": True,
                "consent_audio_processing": True,
            },
            headers=hdrs,
        )
        assert st_stt == 200 and json.loads(b_stt)["status"] == "TRANSCRIPT_READY"

        # 10 MB + 1 byte audio rejected with 400 INVALID_AUDIO_SIZE
        over_wav_b64 = base64.b64encode(max_wav + b"\x00").decode("ascii")
        st_stt_over, _, b_stt_over = _http_req(
            "POST",
            f"{base}/api/v2/live/voice/transcribe",
            body={
                "audio_base64": over_wav_b64,
                "filename": "over.wav",
                "content_type": "audio/wav",
                "language_code": "en-IN",
                "consent_live_api": True,
                "consent_audio_processing": True,
            },
            headers=hdrs,
        )
        assert st_stt_over == 400 and json.loads(b_stt_over)["error_code"] == "INVALID_AUDIO_SIZE"
    finally:
        srv.shutdown()
        srv.server_close()
