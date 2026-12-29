"""CP47-R real Redis 7 integration tests for UpstashRedisLedger Lua integrity.

Executes the exact ``_UPSTASH_READ_LUA`` and ``_UPSTASH_RESERVE_LUA`` scripts sent by
``UpstashRedisLedger`` against a real Redis 7 TCP server via a minimal stdlib RESP2
bridge wrapped in ``httpx.MockTransport`` (zero external Python dependencies, zero
Sarvam API calls).

Skipped automatically during standard offline pytest runs unless
``VIVEKA_TEST_REDIS_ADDR=host:port`` is explicitly provided.
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import ThreadingHTTPServer
from pathlib import Path
from typing import Any

import httpx
import pytest

from conformaindic.data.taxonomy import MASSIVE_18_SCENARIO_CRITERIA
from conformaindic.integrations.fixtures import fixture_prism_response
from conformaindic.live_server import make_live_handler
from conformaindic.viveka_live import (
    DEFAULT_UPSTASH_LEDGER_KEY,
    LIVE_PRISM_QUESTION_ID,
    LedgerUnavailableError,
    LiveSessionController,
    MAX_SAFE_LUA_INT,
    MICRO_INR_PER_INR,
    UpstashRedisLedger,
    VALID_LIVE_PRODUCTS,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
MOCK_REDIS_URL = "https://real-redis7-test.upstash.io"
MOCK_REDIS_TOKEN = "cp47r-mock-redis-token-0123456789"
MOCK_API_KEY = "sk-cp47r-never-leak-key"
MOCK_ACCESS_TOKEN = "cp47r-judge-token-0123456789abcdef"

_REDIS_ADDR = (os.environ.get("VIVEKA_TEST_REDIS_ADDR") or "").strip()

pytestmark = pytest.mark.skipif(
    not _REDIS_ADDR,
    reason="Set VIVEKA_TEST_REDIS_ADDR=127.0.0.1:<port> to run real Redis 7 Lua tests.",
)


class _Resp2Client:
    """Minimal thread-safe-per-call RESP2 TCP client using Python stdlib only."""

    def __init__(self, host: str, port: int, timeout_s: float = 5.0) -> None:
        self.host = host
        self.port = port
        self.timeout_s = timeout_s

    @classmethod
    def from_addr(cls, addr: str) -> _Resp2Client:
        host, sep, port_s = addr.rpartition(":")
        if not sep or not host:
            raise ValueError(f"Invalid VIVEKA_TEST_REDIS_ADDR: {addr!r}")
        return cls(host=host, port=int(port_s))

    @staticmethod
    def _encode_cmd(args: list[Any]) -> bytes:
        parts = [f"*{len(args)}\r\n".encode("ascii")]
        for arg in args:
            raw = arg if isinstance(arg, bytes) else str(arg).encode("utf-8")
            parts.append(f"${len(raw)}\r\n".encode("ascii"))
            parts.append(raw)
            parts.append(b"\r\n")
        return b"".join(parts)

    @staticmethod
    def _read_resp(fh: Any) -> tuple[bool, Any]:
        line = fh.readline()
        if not line:
            raise ConnectionError("Unexpected EOF from Redis server.")
        prefix = line[:1]
        payload = line[1:].rstrip(b"\r\n")
        if prefix == b"+":
            return True, payload.decode("utf-8")
        if prefix == b"-":
            return False, payload.decode("utf-8", errors="replace")
        if prefix == b":":
            return True, int(payload)
        if prefix == b"$":
            length = int(payload)
            if length == -1:
                return True, None
            data = fh.read(length)
            crlf = fh.read(2)
            if len(data) != length or crlf != b"\r\n":
                raise ConnectionError("Truncated RESP2 bulk string.")
            return True, data.decode("utf-8")
        if prefix == b"*":
            count = int(payload)
            if count == -1:
                return True, None
            items: list[Any] = []
            for _ in range(count):
                ok, item = _Resp2Client._read_resp(fh)
                if not ok:
                    return False, item
                items.append(item)
            return True, items
        raise ValueError(f"Unsupported RESP2 prefix: {prefix!r}")

    def execute(self, args: list[Any]) -> tuple[bool, Any]:
        with socket.create_connection((self.host, self.port), timeout=self.timeout_s) as sock:
            sock.settimeout(self.timeout_s)
            sock.sendall(self._encode_cmd(args))
            fh = sock.makefile("rb")
            return self._read_resp(fh)

    def make_upstash_http_client(self) -> httpx.Client:
        def handler(request: httpx.Request) -> httpx.Response:
            cmd = json.loads(request.content.decode("utf-8"))
            ok, result = self.execute(cmd)
            if not ok:
                return httpx.Response(200, json={"error": result})
            return httpx.Response(200, json={"result": result})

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
        return httpx.Response(404, json={"error": "unexpected"})

    return httpx.Client(transport=httpx.MockTransport(handler))


def _redis() -> _Resp2Client:
    client = _Resp2Client.from_addr(_REDIS_ADDR)
    ok, pong = client.execute(["PING"])
    assert ok and pong == "PONG"
    return client


def _fresh_key(redis: _Resp2Client, suffix: str) -> str:
    key = f"viveka:cp47r:{suffix}:{time.time_ns()}"
    redis.execute(["DEL", key])
    return key


def test_real_redis7_absent_init_and_deny_no_mutation() -> None:
    redis = _redis()
    key = _fresh_key(redis, "absent")
    try:
        ledger = UpstashRedisLedger(
            rest_url=MOCK_REDIS_URL,
            rest_token=MOCK_REDIS_TOKEN,
            ledger_key=key,
            http_client=redis.make_upstash_http_client(),
        )
        # 1. Absent ledger reads as zero without mutating Redis.
        st = ledger.read_state()
        assert st.counts == {p: 0 for p in VALID_LIVE_PRODUCTS}
        assert st.est_micro_inr == 0 and st.seq == 0 and st.last_ts_ms == 0
        assert redis.execute(["EXISTS", key]) == (True, 0)

        # 2. Denied reservations on absent ledger do not create the key.
        assert ledger.reserve(
            product="doc_ai",
            limit=0,
            reserve_micro_inr=1_000_000,
            max_global_micro_inr=5_000_000,
            expires_at=time.time() + 3600,
        ) == (False, "SESSION_BUDGET_CAP", None)
        assert ledger.reserve(
            product="prism",
            limit=5,
            reserve_micro_inr=6_000_000,
            max_global_micro_inr=5_000_000,
            expires_at=time.time() + 3600,
        ) == (False, "GLOBAL_SPEND_CAP", None)
        assert ledger.reserve(
            product="prism",
            limit=5,
            reserve_micro_inr=50_000,
            max_global_micro_inr=5_000_000,
            expires_at=time.time() - 10,
        ) == (False, "AUTHORIZATION_EXPIRED", None)
        assert redis.execute(["EXISTS", key]) == (True, 0)

        # 3. First allowed reservation atomically initializes ALL 5 product counters and no TTL.
        ok, code, res_state = ledger.reserve(
            product="prism",
            limit=5,
            reserve_micro_inr=50_000,
            max_global_micro_inr=5_000_000,
            expires_at=time.time() + 3600,
        )
        assert ok is True and code == "OK" and res_state is not None
        assert res_state.counts == {"prism": 1}
        assert res_state.est_micro_inr == 50_000 and res_state.seq == 1
        assert redis.execute(["PTTL", key]) == (True, -1)
        assert redis.execute(["TYPE", key]) == (True, "hash")
        for prod in VALID_LIVE_PRODUCTS:
            expected = "1" if prod == "prism" else "0"
            assert redis.execute(["HGET", key, prod]) == (True, expected)

        # 4. Subsequent reservation on another product preserves sibling counts accurately.
        ok2, code2, _ = ledger.reserve(
            product="sarvam_105b",
            limit=3,
            reserve_micro_inr=50_000,
            max_global_micro_inr=5_000_000,
            expires_at=time.time() + 3600,
        )
        assert ok2 is True and code2 == "OK"
        st2 = ledger.read_state()
        assert st2.counts == {
            "prism": 1,
            "sarvam_105b": 1,
            "saaras": 0,
            "bulbul": 0,
            "doc_ai": 0,
        }
        assert st2.est_micro_inr == 100_000 and st2.seq == 2
        assert redis.execute(["PTTL", key]) == (True, -1)
    finally:
        redis.execute(["DEL", key])


def test_real_redis7_missing_counters_fail_closed_without_reset() -> None:
    redis = _redis()
    for missing_field in (*VALID_LIVE_PRODUCTS, "est_micro_inr", "seq", "last_ts_ms"):
        key = _fresh_key(redis, f"missing_{missing_field}")
        try:
            fields: dict[str, str] = {p: "2" if p == "prism" else "1" for p in VALID_LIVE_PRODUCTS}
            fields.update({"est_micro_inr": "500000", "seq": "6", "last_ts_ms": "1700000000000"})
            del fields[missing_field]
            flat: list[Any] = ["HSET", key]
            for k, v in fields.items():
                flat.extend([k, v])
            assert redis.execute(flat)[0] is True
            before_all = redis.execute(["HGETALL", key])

            sarvam_calls: list[str] = []
            ledger = UpstashRedisLedger(
                rest_url=MOCK_REDIS_URL,
                rest_token=MOCK_REDIS_TOKEN,
                ledger_key=key,
                http_client=redis.make_upstash_http_client(),
            )
            # read_state() fails closed.
            with pytest.raises(LedgerUnavailableError):
                ledger.read_state()

            # reserve() fails closed for the missing product (if product) and for prism.
            target_prod = missing_field if missing_field in VALID_LIVE_PRODUCTS else "prism"
            with pytest.raises(LedgerUnavailableError):
                ledger.reserve(
                    product=target_prod,
                    limit=10,
                    reserve_micro_inr=50_000,
                    max_global_micro_inr=5_000_000,
                    expires_at=time.time() + 3600,
                )

            # LiveSessionController.__post_init__() fails closed on startup.
            with pytest.raises(LedgerUnavailableError):
                LiveSessionController(
                    http_client=_mock_sarvam_client(call_log=sarvam_calls),
                    allow_live_override=True,
                    api_key_override=MOCK_API_KEY,
                    access_token_override=MOCK_ACCESS_TOKEN,
                    expires_at=time.time() + 3600,
                    max_prism_calls=10,
                    max_global_est_inr=5.0,
                    ledger_path=None,
                    redis_ledger=ledger,
                )
            assert sarvam_calls == []
            # Ledger contents are untouched (never reset or repaired silently).
            assert redis.execute(["HGETALL", key]) == before_all
        finally:
            redis.execute(["DEL", key])


def test_real_redis7_legacy_partial_hash_fails_closed() -> None:
    """Old Lua format (only `prism` written, sibling product fields omitted) fails closed."""
    redis = _redis()
    key = _fresh_key(redis, "legacy_partial")
    try:
        redis.execute(
            ["HSET", key, "prism", "2", "est_micro_inr", "100000", "seq", "2", "last_ts_ms", "1700000000000"]
        )
        ledger = UpstashRedisLedger(
            rest_url=MOCK_REDIS_URL,
            rest_token=MOCK_REDIS_TOKEN,
            ledger_key=key,
            http_client=redis.make_upstash_http_client(),
        )
        with pytest.raises(LedgerUnavailableError):
            ledger.read_state()
        with pytest.raises(LedgerUnavailableError):
            ledger.reserve(
                product="saaras",
                limit=5,
                reserve_micro_inr=250_000,
                max_global_micro_inr=5_000_000,
                expires_at=time.time() + 3600,
            )
        # Original `prism` count preserved untouched.
        assert redis.execute(["HGET", key, "prism"]) == (True, "2")
    finally:
        redis.execute(["DEL", key])


def test_real_redis7_corrupt_wrongtype_expiring_and_overflow_fail_closed() -> None:
    redis = _redis()
    # 1. Corrupt field values (negative, float, alpha, empty, whitespace, newline, sci notation, >2^53-1).
    for bad_val in ("-1", "1.5", "abc", "", " 1", "1 ", "1\n", "1e3", str(MAX_SAFE_LUA_INT + 1)):
        key = _fresh_key(redis, "badval")
        try:
            redis.execute(
                [
                    "HSET", key,
                    "prism", bad_val,
                    "sarvam_105b", "0",
                    "saaras", "0",
                    "bulbul", "0",
                    "doc_ai", "0",
                    "est_micro_inr", "0",
                    "seq", "0",
                    "last_ts_ms", "1000",
                ]
            )
            ledger = UpstashRedisLedger(
                rest_url=MOCK_REDIS_URL,
                rest_token=MOCK_REDIS_TOKEN,
                ledger_key=key,
                http_client=redis.make_upstash_http_client(),
            )
            with pytest.raises(LedgerUnavailableError):
                ledger.read_state()
            with pytest.raises(LedgerUnavailableError):
                ledger.reserve(
                    product="prism",
                    limit=5,
                    reserve_micro_inr=50_000,
                    max_global_micro_inr=5_000_000,
                    expires_at=time.time() + 3600,
                )
        finally:
            redis.execute(["DEL", key])

    # 2. Integer overflow near MAX_SAFE_LUA_INT.
    for field_name in ("est_micro_inr", "seq", "prism"):
        key = _fresh_key(redis, f"overflow_{field_name}")
        try:
            vals = {p: "0" for p in VALID_LIVE_PRODUCTS}
            vals.update({"est_micro_inr": "0", "seq": "0", "last_ts_ms": "1000"})
            vals[field_name] = str(MAX_SAFE_LUA_INT)
            flat: list[Any] = ["HSET", key]
            for k, v in vals.items():
                flat.extend([k, v])
            redis.execute(flat)
            ledger = UpstashRedisLedger(
                rest_url=MOCK_REDIS_URL,
                rest_token=MOCK_REDIS_TOKEN,
                ledger_key=key,
                http_client=redis.make_upstash_http_client(),
            )
            if field_name == "prism":
                # Since limit is also bounded by MAX_SAFE_LUA_INT, used == MAX_SAFE_LUA_INT
                # safely denies with SESSION_BUDGET_CAP without overflowing or mutating Redis.
                assert ledger.reserve(
                    product="prism",
                    limit=MAX_SAFE_LUA_INT,
                    reserve_micro_inr=50_000,
                    max_global_micro_inr=MAX_SAFE_LUA_INT,
                    expires_at=time.time() + 3600,
                ) == (False, "SESSION_BUDGET_CAP", None)
                assert redis.execute(["HGET", key, "prism"]) == (True, str(MAX_SAFE_LUA_INT))
            else:
                with pytest.raises(LedgerUnavailableError):
                    ledger.reserve(
                        product="prism",
                        limit=MAX_SAFE_LUA_INT,
                        reserve_micro_inr=50_000,
                        max_global_micro_inr=MAX_SAFE_LUA_INT,
                        expires_at=time.time() + 3600,
                    )
        finally:
            redis.execute(["DEL", key])

    # 3. Unknown junk field only (HLEN > 0, all HMGET fields nil).
    key_junk = _fresh_key(redis, "junk")
    try:
        redis.execute(["HSET", key_junk, "unrelated", "1"])
        ledger = UpstashRedisLedger(
            rest_url=MOCK_REDIS_URL,
            rest_token=MOCK_REDIS_TOKEN,
            ledger_key=key_junk,
            http_client=redis.make_upstash_http_client(),
        )
        with pytest.raises(LedgerUnavailableError):
            ledger.read_state()
        with pytest.raises(LedgerUnavailableError):
            ledger.reserve(
                product="prism",
                limit=5,
                reserve_micro_inr=50_000,
                max_global_micro_inr=5_000_000,
                expires_at=time.time() + 3600,
            )
    finally:
        redis.execute(["DEL", key_junk])

    # 4. Wrong Redis types (string and list).
    for kind, setup_cmd in (("string", ["SET", None, "hello"]), ("list", ["RPUSH", None, "item"])):
        key_wt = _fresh_key(redis, f"wt_{kind}")
        try:
            setup_cmd[1] = key_wt
            redis.execute(setup_cmd)
            ledger = UpstashRedisLedger(
                rest_url=MOCK_REDIS_URL,
                rest_token=MOCK_REDIS_TOKEN,
                ledger_key=key_wt,
                http_client=redis.make_upstash_http_client(),
            )
            with pytest.raises(LedgerUnavailableError):
                ledger.read_state()
            with pytest.raises(LedgerUnavailableError):
                ledger.reserve(
                    product="prism",
                    limit=5,
                    reserve_micro_inr=50_000,
                    max_global_micro_inr=5_000_000,
                    expires_at=time.time() + 3600,
                )
        finally:
            redis.execute(["DEL", key_wt])

    # 5. Unexpectedly expiring valid hash (PTTL >= 0) fails closed in read_state, /readyz, and reserve.
    key_ttl = _fresh_key(redis, "ttl")
    try:
        ledger = UpstashRedisLedger(
            rest_url=MOCK_REDIS_URL,
            rest_token=MOCK_REDIS_TOKEN,
            ledger_key=key_ttl,
            http_client=redis.make_upstash_http_client(),
        )
        # Initialize validly first.
        ok, _, _ = ledger.reserve(
            product="prism",
            limit=5,
            reserve_micro_inr=50_000,
            max_global_micro_inr=5_000_000,
            expires_at=time.time() + 3600,
        )
        assert ok is True
        ctrl = LiveSessionController(
            http_client=_mock_sarvam_client(),
            allow_live_override=True,
            api_key_override=MOCK_API_KEY,
            access_token_override=MOCK_ACCESS_TOKEN,
            expires_at=time.time() + 3600,
            max_prism_calls=5,
            max_global_est_inr=5.0,
            ledger_path=None,
            redis_ledger=ledger,
        )
        # Attach unexpected TTL after startup.
        assert redis.execute(["PEXPIRE", key_ttl, "60000"]) == (True, 1)
        assert redis.execute(["PTTL", key_ttl])[1] >= 0

        st, body = ctrl.analyze_playground({"text": "hello", "locale": "en-US", "consent_live_api": True})
        assert st == 503 and body["error_code"] == "LEDGER_UNAVAILABLE" and body["fallback_used"] is False

        srv = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            make_live_handler(controller=ctrl, static_dir=None),
        )
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            resp = httpx.get(f"http://127.0.0.1:{srv.server_address[1]}/readyz", timeout=5.0)
            assert resp.status_code == 503
            rjson = resp.json()
            assert rjson["ok"] is False and rjson["reason"] == "LEDGER_UNAVAILABLE"
            assert MOCK_REDIS_TOKEN not in resp.text and MOCK_API_KEY not in resp.text
        finally:
            srv.shutdown()
            srv.server_close()
    finally:
        redis.execute(["DEL", key_ttl])


def test_real_redis7_concurrent_init_expiry_and_budget_denial() -> None:
    redis = _redis()
    key = _fresh_key(redis, "concurrent")
    try:
        exp = time.time() + 3600
        ctrls = [
            LiveSessionController(
                http_client=_mock_sarvam_client(),
                allow_live_override=True,
                api_key_override=MOCK_API_KEY,
                access_token_override=MOCK_ACCESS_TOKEN,
                expires_at=exp,
                max_prism_calls=4,
                max_global_est_inr=0.15,  # Exactly 3 Prism calls at 0.05 INR each
                ledger_path=None,
                redis_ledger=UpstashRedisLedger(
                    rest_url=MOCK_REDIS_URL,
                    rest_token=MOCK_REDIS_TOKEN,
                    ledger_key=key,
                    http_client=redis.make_upstash_http_client(),
                ),
            )
            for _ in range(4)
        ]

        # Concurrent first-ever initialization + budget cap enforcement across 16 threads.
        with ThreadPoolExecutor(max_workers=16) as pool:
            results = list(
                pool.map(
                    lambda i: ctrls[i % 4].analyze_playground(
                        {"text": f"parallel {i}", "locale": "en-US", "consent_live_api": True}
                    ),
                    range(16),
                )
            )
        codes = [st for st, _ in results]
        assert codes.count(200) == 3
        assert codes.count(429) == 13
        assert all(body["error_code"] == "GLOBAL_SPEND_CAP" for st, body in results if st == 429)
        assert redis.execute(["PTTL", key]) == (True, -1)
        assert redis.execute(["HGET", key, "prism"]) == (True, "3")
        assert redis.execute(["HGET", key, "est_micro_inr"]) == (True, "150000")
        assert redis.execute(["HGET", key, "seq"]) == (True, "3")
        for sibling in ("sarvam_105b", "saaras", "bulbul", "doc_ai"):
            assert redis.execute(["HGET", key, sibling]) == (True, "0")

        # Monotonic clock rollback -> 403 AUTHORIZATION_EXPIRED (never 429).
        future_ms = int((time.time() + 120) * 1000)
        redis.execute(["HSET", key, "last_ts_ms", str(future_ms)])
        ctrl_exp = LiveSessionController(
            http_client=_mock_sarvam_client(),
            allow_live_override=True,
            api_key_override=MOCK_API_KEY,
            access_token_override=MOCK_ACCESS_TOKEN,
            expires_at=time.time() + 60,
            max_prism_calls=10,
            max_global_est_inr=5.0,
            ledger_path=None,
            redis_ledger=UpstashRedisLedger(
                rest_url=MOCK_REDIS_URL,
                rest_token=MOCK_REDIS_TOKEN,
                ledger_key=key,
                http_client=redis.make_upstash_http_client(),
            ),
        )
        st_exp, b_exp = ctrl_exp.analyze_playground({"text": "late", "locale": "en-US", "consent_live_api": True})
        assert st_exp == 403 and b_exp["error_code"] == "AUTHORIZATION_EXPIRED"
        _, caps_exp = ctrl_exp.capabilities()
        assert caps_exp["live_ready"] is False and caps_exp["reason"] == "AUTHORIZATION_EXPIRED"

        # Multi-process atomic contention on real Redis 7.
        mp_key = _fresh_key(redis, "mp")
        try:
            worker_code = (
                "import sys, time\n"
                "from pathlib import Path\n"
                "sys.path.insert(0, str(Path(sys.argv[1]) / 'src'))\n"
                "sys.path.insert(0, str(Path(sys.argv[1]) / 'tests'))\n"
                "from test_cp47r_real_redis7 import _Resp2Client, MOCK_REDIS_URL, MOCK_REDIS_TOKEN\n"
                "from conformaindic.viveka_live import UpstashRedisLedger\n"
                "rc = _Resp2Client.from_addr(sys.argv[2])\n"
                "ledger = UpstashRedisLedger(rest_url=MOCK_REDIS_URL, rest_token=MOCK_REDIS_TOKEN, ledger_key=sys.argv[3], http_client=rc.make_upstash_http_client())\n"
                "ok_count = 0\n"
                "for _ in range(5):\n"
                "    ok, _r, _s = ledger.reserve(product='prism', limit=3, reserve_micro_inr=50000, max_global_micro_inr=500000, expires_at=time.time()+60)\n"
                "    if ok: ok_count += 1\n"
                "print(ok_count)\n"
            )
            env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
            p1 = subprocess.Popen(
                [sys.executable, "-c", worker_code, str(REPO_ROOT), _REDIS_ADDR, mp_key],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env,
            )
            p2 = subprocess.Popen(
                [sys.executable, "-c", worker_code, str(REPO_ROOT), _REDIS_ADDR, mp_key],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env,
            )
            out1, err1 = p1.communicate(timeout=15)
            out2, err2 = p2.communicate(timeout=15)
            assert p1.returncode == 0, err1
            assert p2.returncode == 0, err2
            assert int(out1.strip()) + int(out2.strip()) == 3
            assert redis.execute(["HGET", mp_key, "prism"]) == (True, "3")
            assert redis.execute(["HGET", mp_key, "seq"]) == (True, "3")
        finally:
            redis.execute(["DEL", mp_key])
    finally:
        redis.execute(["DEL", key])


def test_real_redis7_default_key_roundtrip_isolated() -> None:
    """Confirm default key constant is unchanged and round-trips cleanly against real Redis 7."""
    assert DEFAULT_UPSTASH_LEDGER_KEY == "viveka:cp44:judge_ledger"
    redis = _redis()
    # Only write to default key if the test server is dedicated and empty for that key.
    if redis.execute(["EXISTS", DEFAULT_UPSTASH_LEDGER_KEY]) != (True, 0):
        pytest.skip("Default key already exists on Redis test server; refusing to modify.")
    try:
        ledger = UpstashRedisLedger(
            rest_url=MOCK_REDIS_URL,
            rest_token=MOCK_REDIS_TOKEN,
            http_client=redis.make_upstash_http_client(),
        )
        ok, code, _ = ledger.reserve(
            product="bulbul",
            limit=2,
            reserve_micro_inr=10_000,
            max_global_micro_inr=1 * MICRO_INR_PER_INR,
            expires_at=time.time() + 3600,
        )
        assert ok is True and code == "OK"
        st = ledger.read_state()
        assert st.counts["bulbul"] == 1 and st.counts["prism"] == 0 and st.est_micro_inr == 10_000 and st.seq == 1
        assert redis.execute(["PTTL", DEFAULT_UPSTASH_LEDGER_KEY]) == (True, -1)
    finally:
        redis.execute(["DEL", DEFAULT_UPSTASH_LEDGER_KEY])
