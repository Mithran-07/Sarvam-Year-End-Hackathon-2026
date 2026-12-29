"""Dedicated opt-in local live server for Viveka AI V2 (CP40).

Usage (ONLY after explicit owner authorization):
  CONFORMAINDIC_LIVE_MODE=1 \\
  CONFORMAINDIC_SERVE_STATIC=1 \\
  SARVAM_API_KEY=<server-side-key> \\
  PYTHONPATH=src python3 -B -m conformaindic.live_server

Security invariants:
- Keeps ``web_adapter.py`` 100% offline-only (zero changes to its key stripping).
- Refuses to start without ``CONFORMAINDIC_LIVE_MODE=1``.
- Never exposes ``SARVAM_API_KEY`` to browser responses or logs.
- Enforces larger request body cap (14 MB) strictly on ``/api/v2/live/voice/transcribe``
  for <= 30s base64 audio clips; keeps 65 KB cap everywhere else.
- Delegates all non-live ``/api/*`` routes to ``web_adapter.dispatch_api`` cleanly.
"""

from __future__ import annotations

import hashlib
import json
import math
import mimetypes
import os
import re
import sys
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from contextlib import nullcontext
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

from conformaindic.viveka_live import (
    LedgerUnavailableError,
    LiveSessionController,
    UpstashRedisLedger,
    _inr_to_micro_inr_floor,
    dispatch_live_api,
    validate_upstash_ledger_key,
    validate_upstash_rest_url,
)
from conformaindic.web_adapter import MAX_JSON_BODY_BYTES, dispatch_api, parse_strict_json_bytes

MAX_AUDIO_JSON_BODY_BYTES = 14 * 1024 * 1024  # 14 MB (accommodates 10 MB WAV in base64)
_ENV_GUARD_LOCK = threading.Lock()
_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})


def parse_expires_at_utc(raw: str) -> float:
    """Parse strict timezone-aware ISO-8601 UTC expiry timestamp to epoch seconds."""
    text = raw.strip()
    if not text:
        raise ValueError("LIVE_EXPIRES_AT_UTC must not be blank.")
    normalized = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        dt = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise ValueError(f"LIVE_EXPIRES_AT_UTC must be ISO-8601 UTC (e.g. 2026-12-30T23:59:59Z): {exc}") from None
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError("LIVE_EXPIRES_AT_UTC must include an explicit UTC timezone offset ('Z' or '+00:00').")
    return dt.astimezone(timezone.utc).timestamp()


def validate_remote_live_config(
    *,
    host: str,
    allow_remote: bool,
    access_token: str | None,
    ledger_path: str | None,
    max_global_est_inr: str | None,
    expires_at_utc: str | None = None,
    upstash_redis_url: str | None = None,
    upstash_redis_token: str | None = None,
    upstash_redis_key: str | None = None,
) -> None:
    """Fail closed if live_server is bound to a non-loopback interface without full controls."""
    if expires_at_utc is not None and expires_at_utc.strip():
        parse_expires_at_utc(expires_at_utc)
    has_file_ledger = bool(ledger_path and ledger_path.strip())
    has_redis_url = bool(upstash_redis_url and upstash_redis_url.strip())
    has_redis_token = bool(upstash_redis_token and upstash_redis_token.strip())
    if has_file_ledger and (has_redis_url or has_redis_token):
        raise ValueError("Configure either LIVE_SESSION_LEDGER_PATH or UPSTASH_REDIS_REST_URL, not both.")
    if has_redis_url != has_redis_token:
        raise ValueError("Both UPSTASH_REDIS_REST_URL and UPSTASH_REDIS_REST_TOKEN must be set together.")
    if has_redis_url:
        validate_upstash_rest_url(upstash_redis_url or "")
        if upstash_redis_key and upstash_redis_key.strip():
            validate_upstash_ledger_key(upstash_redis_key)
    if host.strip().lower() in _LOOPBACK_HOSTS:
        return
    missing: list[str] = []
    if not allow_remote:
        missing.append("CONFORMAINDIC_ALLOW_REMOTE_LIVE=1")
    if not access_token or len(access_token.strip()) < 16:
        missing.append("LIVE_ACCESS_TOKEN (>= 16 chars)")
    if has_redis_url:
        if len((upstash_redis_token or "").strip()) < 16:
            missing.append("UPSTASH_REDIS_REST_TOKEN (>= 16 chars)")
    elif not has_file_ledger:
        missing.append("LIVE_SESSION_LEDGER_PATH or UPSTASH_REDIS_REST_URL+UPSTASH_REDIS_REST_TOKEN")
    if not max_global_est_inr or not max_global_est_inr.strip():
        missing.append("LIVE_GLOBAL_MAX_EST_INR")
    else:
        try:
            parsed_inr = float(max_global_est_inr.strip())
            if not math.isfinite(parsed_inr) or parsed_inr <= 0.0:
                missing.append("LIVE_GLOBAL_MAX_EST_INR (finite > 0)")
            elif has_redis_url:
                try:
                    if _inr_to_micro_inr_floor(parsed_inr) <= 0:
                        missing.append("LIVE_GLOBAL_MAX_EST_INR (>= 0.000001 INR for Upstash micro-INR ledger)")
                except ValueError:
                    missing.append("LIVE_GLOBAL_MAX_EST_INR (within safe Upstash micro-INR range)")
        except ValueError:
            missing.append("LIVE_GLOBAL_MAX_EST_INR (valid positive number)")
    if missing:
        raise ValueError(
            "Refusing to expose live_server on non-loopback host "
            f"{host!r} without mandatory controls: {', '.join(missing)}"
        )


def _extract_access_token(headers: Any) -> str | None:
    auth = (headers.get("Authorization") or "").strip()
    if auth.lower().startswith("bearer "):
        tok = auth[7:].strip()
        if tok:
            return tok
    alt = (headers.get("X-Viveka-Access-Token") or "").strip()
    return alt or None


def _client_ip_key(client_address: tuple[Any, ...] | None) -> str:
    ip = str(client_address[0]) if client_address else "unknown"
    return hashlib.sha256(ip.encode("utf-8")).hexdigest()[:24]


def _client_rate_key(client_address: tuple[Any, ...] | None, provided_token: str | None) -> str:
    ip = str(client_address[0]) if client_address else "unknown"
    tok_tag = hashlib.sha256(provided_token.encode("utf-8")).hexdigest()[:12] if provided_token else "anon"
    return hashlib.sha256(f"{ip}:{tok_tag}".encode("utf-8")).hexdigest()[:24]


def _dispatch_offline_preserving_live_env(
    method: str,
    path: str,
    body: dict[str, Any] | None = None,
) -> tuple[int, dict[str, Any]]:
    """Call offline web_adapter without letting _strip_live_env poison live_server."""
    with _ENV_GUARD_LOCK:
        saved = {
            k: os.environ.get(k)
            for k in (
                "CONFORMAINDIC_PUBLIC_OFFLINE_ONLY",
                "SARVAM_API_KEY",
                "UPSTASH_REDIS_REST_URL",
                "UPSTASH_REDIS_REST_TOKEN",
                "UPSTASH_REDIS_LEDGER_KEY",
            )
        }
        try:
            return dispatch_api(method, path, body)
        finally:
            for k, prev in saved.items():
                if prev is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = prev


def _origin_matches_allowed(
    origin: str | None,
    host: str | None,
    allowed_origins: tuple[str, ...],
    *,
    operational: bool,
    require_origin: bool,
    allow_cross_origin_https: bool = False,
) -> bool:
    """Validate Origin header for live POSTs (loopback http or exact configured https origins)."""
    norm_origin = (origin or "").strip().rstrip("/").lower()
    norm_host = (host or "").strip().lower()
    norm_allowed = tuple(o.strip().rstrip("/").lower() for o in allowed_origins if o.strip() and "*" not in o)
    if operational and not norm_host:
        return False
    if not norm_origin:
        return not require_origin
    if norm_host in norm_allowed and norm_origin == f"http://{norm_host}":
        return True
    if norm_origin in norm_allowed:
        if norm_origin.startswith("https://"):
            if norm_origin == f"https://{norm_host}":
                return True
            if allow_cross_origin_https and not operational:
                return True
        if norm_origin.startswith("http://") and norm_origin == f"http://{norm_host}":
            host_only = norm_host.split(":", 1)[0].strip("[]").lower()
            return host_only in _LOOPBACK_HOSTS
    return False


def make_live_handler(
    *,
    controller: LiveSessionController,
    static_dir: Path | None,
    allowed_origins: tuple[str, ...] = (),
    require_origin: bool = False,
    allow_cross_origin_https: bool = False,
) -> type[BaseHTTPRequestHandler]:
    def readiness_payload() -> tuple[int, dict[str, Any]]:
        static_ok = static_dir is None or (static_dir / "index.html").is_file()
        try:
            _st, caps = controller.capabilities()
            caps_ok = True
            err_reason = "LIVE_STATE_UNAVAILABLE"
        except LedgerUnavailableError:
            caps = {}
            caps_ok = False
            err_reason = "LEDGER_UNAVAILABLE"
        except (OSError, ValueError):
            caps = {}
            caps_ok = False
            err_reason = "LIVE_STATE_UNAVAILABLE"
        ok = static_ok and caps_ok
        return (200 if ok else 503), {
            "ok": ok,
            "service": "viveka-ai",
            "mode": "LIVE_CAPABLE" if caps.get("live_mode_enabled") else "OFFLINE_FALLBACK",
            "static_assets_ready": static_ok,
            "live_ready": bool(caps.get("live_ready")) if caps_ok else False,
            "reason": caps.get("reason", err_reason) if caps_ok else err_reason,
            "auth_required": bool(caps.get("auth_required")) if caps_ok else True,
            "durable_ledger_configured": (
                bool(caps.get("durable_ledger_configured"))
                if caps_ok
                else (controller.ledger_path is not None or controller.redis_ledger is not None)
            ),
            "external_actions_enabled": False,
        }

    def live_dispatch(method: str, path: str, *args: Any, **kwargs: Any) -> tuple[int, dict[str, Any]] | None:
        # Offline dispatch temporarily sets the process-wide offline flag. Serialize all
        # live POSTs against it so concurrent public offline traffic cannot trip
        # enforce_live_gate() mid-flight after a durable budget reservation.
        # GET /api/v2/live/capabilities never calls enforce_live_gate(), so keep it unlocked.
        try:
            with _ENV_GUARD_LOCK if method == "POST" else nullcontext():
                return dispatch_live_api(method, path, *args, controller=controller, **kwargs)
        except LedgerUnavailableError:
            return 503, {"error_code": "LEDGER_UNAVAILABLE", "message": "Budget ledger unavailable. Failing closed with zero retries."}
        except (OSError, ValueError):
            return 503, {"error_code": "LIVE_STATE_UNAVAILABLE", "message": "Live state cannot be verified. Contact the operator."}

    class LiveHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        timeout = 60

        def log_message(self, format: str, *args: Any) -> None:
            # Never log raw request bodies or secrets.
            sys.stderr.write(f"[viveka-live] {self.command} {args[1] if len(args) > 1 else ''}\n")

        def _set_common_headers(
            self,
            status: int,
            content_type: str,
            length: int,
            *,
            is_static: bool = False,
            close_connection: bool = False,
            retry_after_s: int | None = None,
        ) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(length))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Permissions-Policy", "microphone=(self), camera=(), geolocation=()")
            if os.environ.get("CONFORMAINDIC_ENABLE_HSTS") == "1":
                self.send_header("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data:; media-src 'self' data:; connect-src 'self'; "
                "object-src 'none'; base-uri 'self'; frame-ancestors 'none'",
            )
            self.send_header("Cache-Control", "no-cache" if is_static else "no-store")
            if retry_after_s is not None:
                self.send_header("Retry-After", str(retry_after_s))
            if close_connection:
                self.send_header("Connection", "close")
                self.close_connection = True
            origin = (self.headers.get("Origin") or "").strip().rstrip("/").lower()
            norm_host = (self.headers.get("Host") or "").strip().lower()
            norm_allowed = tuple(o.strip().rstrip("/").lower() for o in allowed_origins if o.strip() and "*" not in o)
            cors_origin_ok = False
            if origin and origin in norm_allowed and not controller.operational:
                if not require_origin:
                    cors_origin_ok = True
                elif origin.startswith("https://") and (
                    origin == f"https://{norm_host}" or allow_cross_origin_https
                ):
                    cors_origin_ok = True
                elif origin.startswith("http://") and origin == f"http://{norm_host}":
                    host_only = norm_host.split(":", 1)[0].strip("[]").lower()
                    cors_origin_ok = host_only in _LOOPBACK_HOSTS
            if cors_origin_ok:
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Vary", "Origin")
                self.send_header("Access-Control-Allow-Methods", "GET, HEAD, POST, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, X-Viveka-Access-Token")
                self.send_header("Access-Control-Max-Age", "600")
            self.end_headers()

        def _send_json(
            self,
            status: int,
            payload: dict[str, Any],
            *,
            head_only: bool = False,
            close_connection: bool = False,
        ) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            retry_after = payload.get("retry_after_s")
            retry_val = retry_after if isinstance(retry_after, int) and retry_after > 0 else None
            self._set_common_headers(
                status,
                "application/json; charset=utf-8",
                len(raw),
                close_connection=close_connection,
                retry_after_s=retry_val,
            )
            if not head_only:
                self.wfile.write(raw)

        def _serve_static(self, req_path: str, *, head_only: bool = False) -> bool:
            if static_dir is None:
                return False
            resolved_static = static_dir.resolve()
            decoded = unquote(req_path)
            if "\x00" in decoded or "\\" in decoded:
                return False
            rel = decoded.lstrip("/") or "index.html"
            if ".." in Path(rel).parts:
                return False
            candidate = (resolved_static / rel).resolve()
            try:
                candidate.relative_to(resolved_static)
            except ValueError:
                return False
            if not candidate.is_file():
                if "." in Path(rel).name:
                    return False
                candidate = (resolved_static / "index.html").resolve()
                if not candidate.is_file():
                    return False
            raw = candidate.read_bytes()
            ctype = mimetypes.guess_type(str(candidate))[0] or "application/octet-stream"
            if ctype.startswith("text/") or ctype == "application/javascript":
                ctype = f"{ctype}; charset=utf-8"
            self._set_common_headers(200, ctype, len(raw), is_static=True)
            if not head_only:
                self.wfile.write(raw)
            return True

        def do_OPTIONS(self) -> None:
            self._set_common_headers(204, "text/plain; charset=utf-8", 0)

        def do_HEAD(self) -> None:
            path = urlparse(self.path).path
            if path == "/healthz":
                self._send_json(200, {"ok": True, "service": "viveka-ai"}, head_only=True)
                return
            if path == "/readyz":
                status, payload = readiness_payload()
                self._send_json(status, payload, head_only=True)
                return
            if path.startswith("/api/v2/live/"):
                res = live_dispatch("GET", path)
                if res is not None:
                    self._send_json(res[0], res[1], head_only=True)
                    return
            if path.startswith("/api/"):
                status, payload = _dispatch_offline_preserving_live_env("GET", path)
                self._send_json(status, payload, head_only=True)
                return
            if self._serve_static(path, head_only=True):
                return
            self._send_json(404, {"error_code": "NOT_FOUND", "message": "This page or resource could not be found."}, head_only=True)

        def do_GET(self) -> None:
            path = urlparse(self.path).path
            if path == "/healthz":
                self._send_json(200, {"ok": True, "service": "viveka-ai"})
                return
            if path == "/readyz":
                status, payload = readiness_payload()
                self._send_json(status, payload)
                return
            if path.startswith("/api/v2/live/"):
                res = live_dispatch("GET", path)
                if res is not None:
                    self._send_json(res[0], res[1])
                    return
            if path.startswith("/api/"):
                status, payload = _dispatch_offline_preserving_live_env("GET", path)
                self._send_json(status, payload)
                return
            if self._serve_static(path):
                return
            self._send_json(404, {"error_code": "NOT_FOUND", "message": "This page or resource could not be found."})

        def do_POST(self) -> None:
            path = urlparse(self.path).path
            if path.startswith("/api/v2/live/") and (controller.operational or require_origin or allowed_origins):
                origin = self.headers.get("Origin")
                host = self.headers.get("Host")
                if not _origin_matches_allowed(
                    origin,
                    host,
                    allowed_origins,
                    operational=controller.operational,
                    require_origin=require_origin,
                    allow_cross_origin_https=allow_cross_origin_https,
                ):
                    self._send_json(
                        403,
                        {"error_code": "ORIGIN_DENIED", "message": "Use the approved application origin."},
                        close_connection=True,
                    )
                    return
            if not path.startswith("/api/"):
                self._send_json(404, {"error_code": "NOT_FOUND", "message": "This action is not available on this server."}, close_connection=True)
                return
            if self.headers.get("Transfer-Encoding"):
                self._send_json(400, {"error_code": "INVALID_INPUT", "message": "Chunked request bodies are not supported."}, close_connection=True)
                return
            ctype = (self.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
            if ctype != "application/json":
                self._send_json(415, {"error_code": "UNSUPPORTED_CONTENT_TYPE", "message": "Content-Type must be application/json."}, close_connection=True)
                return
            limit = (
                MAX_AUDIO_JSON_BODY_BYTES
                if path in ("/api/v2/live/voice/transcribe", "/api/v2/live/document/extract")
                else MAX_JSON_BODY_BYTES
            )
            lengths = self.headers.get_all("Content-Length") or []
            if len(lengths) != 1 or not re.fullmatch(r"[0-9]+", lengths[0]):
                self._send_json(400, {"error_code": "INVALID_INPUT", "message": "Invalid Content-Length."}, close_connection=True)
                return
            content_len = int(lengths[0])
            if content_len < 0 or content_len > limit:
                self._send_json(413, {"error_code": "PAYLOAD_TOO_LARGE", "message": "Request body exceeds allowed size."}, close_connection=True)
                return

            if path.startswith("/api/v2/live/"):
                provided_token = _extract_access_token(self.headers)
                client_ip_key = _client_ip_key(getattr(self, "client_address", None))
                pre_auth_err = controller.check_access_with_limit(
                    provided_token,
                    client_ip_key=client_ip_key,
                    stage=path,
                )
                if pre_auth_err is not None:
                    self._send_json(pre_auth_err[0], pre_auth_err[1], close_connection=True)
                    return

            raw = self.rfile.read(content_len) if content_len > 0 else b"{}"
            try:
                body = parse_strict_json_bytes(raw, max_bytes=limit)
            except Exception:
                self._send_json(400, {"error_code": "INVALID_JSON", "message": "Request body must be a valid UTF-8 JSON object."})
                return

            if path.startswith("/api/v2/live/"):
                provided_token = _extract_access_token(self.headers)
                client_ip_key = _client_ip_key(getattr(self, "client_address", None))
                client_key = _client_rate_key(getattr(self, "client_address", None), provided_token)
                res = live_dispatch(
                    "POST",
                    path,
                    body,
                    provided_token=provided_token,
                    client_key=client_key,
                    client_ip_key=client_ip_key,
                )
                if res is not None:
                    self._send_json(res[0], res[1])
                    return
            status, payload = _dispatch_offline_preserving_live_env("POST", path, body)
            self._send_json(status, payload)

    return LiveHandler


def main() -> None:
    if os.environ.get("CONFORMAINDIC_LIVE_MODE") != "1" or os.getenv("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY") == "1":
        print(
            "Refusing to start live_server: set CONFORMAINDIC_LIVE_MODE=1 explicitly after owner authorization.",
            file=sys.stderr,
        )
        sys.exit(2)
    host = (os.environ.get("CONFORMAINDIC_ADAPTER_HOST") or "127.0.0.1").strip()
    port_raw = os.environ.get("PORT") or os.environ.get("CONFORMAINDIC_ADAPTER_PORT") or "8795"
    try:
        port = int(port_raw)
        if not (1 <= port <= 65535):
            raise ValueError("port out of range")
    except ValueError:
        print("Invalid live server port configuration.", file=sys.stderr)
        sys.exit(2)
    captured_token = (os.environ.get("LIVE_ACCESS_TOKEN") or "").strip() or None
    ledger_raw = (os.environ.get("LIVE_SESSION_LEDGER_PATH") or "").strip() or None
    upstash_url = (os.environ.get("UPSTASH_REDIS_REST_URL") or "").strip() or None
    upstash_token = (os.environ.get("UPSTASH_REDIS_REST_TOKEN") or "").strip() or None
    upstash_key = (os.environ.get("UPSTASH_REDIS_LEDGER_KEY") or "").strip() or None
    max_inr_raw = (os.environ.get("LIVE_GLOBAL_MAX_EST_INR") or "").strip() or None
    expires_raw = (os.environ.get("LIVE_EXPIRES_AT_UTC") or "").strip() or None
    require_origin = os.environ.get("LIVE_REQUIRE_ORIGIN") == "1"
    allow_cross_origin_https = os.environ.get("LIVE_ALLOW_CROSS_ORIGIN_HTTPS") == "1"
    strict_media = os.environ.get("LIVE_ENFORCE_STRICT_MEDIA") == "1"
    try:
        validate_remote_live_config(
            host=host,
            allow_remote=os.environ.get("CONFORMAINDIC_ALLOW_REMOTE_LIVE") == "1",
            access_token=captured_token,
            ledger_path=ledger_raw,
            max_global_est_inr=max_inr_raw,
            expires_at_utc=expires_raw,
            upstash_redis_url=upstash_url,
            upstash_redis_token=upstash_token,
            upstash_redis_key=upstash_key,
        )
        expires_at = parse_expires_at_utc(expires_raw) if expires_raw else None
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(2)
    static_dir: Path | None = None
    if os.environ.get("CONFORMAINDIC_SERVE_STATIC") == "1":
        env_static = (os.environ.get("CONFORMAINDIC_STATIC_DIR") or "").strip()
        static_dir = Path(env_static) if env_static else Path(__file__).resolve().parents[2] / "frontend" / "dist"
    cors_raw = (os.environ.get("CONFORMAINDIC_CORS_ORIGINS") or "").strip()
    allowed_origins = tuple(o.strip().rstrip("/").lower() for o in cors_raw.split(",") if o.strip() and "*" not in o)
    # Capture key, Upstash credentials, & live mode BEFORE web_adapter.dispatch_api() can strip env.
    captured_key = (os.environ.get("SARVAM_API_KEY") or "").strip() or None
    redis_ledger: UpstashRedisLedger | None = None
    try:
        if upstash_url and upstash_token:
            redis_ledger = UpstashRedisLedger(
                rest_url=upstash_url,
                rest_token=upstash_token,
                ledger_key=upstash_key or "viveka:cp44:judge_ledger",
            )
        ctrl = LiveSessionController(
            allow_live_override=True,
            api_key_override=captured_key,
            access_token_override=captured_token,
            expires_at=expires_at,
            enforce_doc_validation=strict_media,
            max_tts_chars_override=250 if strict_media else None,
            redis_ledger=redis_ledger,
        )
    except (ValueError, LedgerUnavailableError) as exc:
        err_msg = str(exc)
        if upstash_token:
            err_msg = err_msg.replace(upstash_token, "[REDACTED]")
        if captured_key:
            err_msg = err_msg.replace(captured_key, "[REDACTED]")
        if captured_token:
            err_msg = err_msg.replace(captured_token, "[REDACTED]")
        print(f"Refusing to start live_server: {err_msg}", file=sys.stderr)
        sys.exit(2)
    key_state = "SET" if ctrl._effective_api_key() else "UNSET"
    auth_state = "REQUIRED" if ctrl._effective_access_token() else "LOOPBACK_ONLY"
    ledger_state = "UPSTASH_REDIS" if redis_ledger is not None else "FILE" if ledger_raw else "EPHEMERAL_MEMORY"
    server = ThreadingHTTPServer(
        (host, port),
        make_live_handler(
            controller=ctrl,
            static_dir=static_dir,
            allowed_origins=allowed_origins,
            require_origin=require_origin,
            allow_cross_origin_https=allow_cross_origin_https,
        ),
    )
    print(f"Viveka AI live-capable server listening on http://{host}:{port} (credentials={key_state}, auth={auth_state}, ledger={ledger_state})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
