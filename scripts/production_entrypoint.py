"""Fail-closed production container entrypoint for Viveka AI V2 (CP44).

Defaults strictly to keyless Mode A (``offline``). Mode B (``live``) starts only
when every required authorization, authentication, expiry, spend-cap, and
durable-ledger variable is explicitly configured.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from urllib.parse import urlsplit

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

_LIVE_INT_LIMITS: tuple[tuple[str, int, int], ...] = (
    ("LIVE_SESSION_MAX_PRISM_CALLS", 1, 20),
    ("LIVE_SESSION_MAX_105B_CALLS", 1, 20),
    ("LIVE_SESSION_MAX_DOC_AI_CALLS", 0, 20),
    ("LIVE_SESSION_MAX_STT_CALLS", 1, 20),
    ("LIVE_SESSION_MAX_TTS_CALLS", 1, 20),
    ("LIVE_RATE_LIMIT_PER_MIN", 1, 120),
    ("LIVE_MAX_CONCURRENT_REQUESTS", 1, 10),
)


def _validate_port() -> None:
    port_raw = (os.environ.get("PORT") or os.environ.get("CONFORMAINDIC_ADAPTER_PORT") or "").strip()
    if not port_raw:
        return
    try:
        port = int(port_raw)
        if not (1 <= port <= 65535):
            raise ValueError("out of range")
    except ValueError:
        print(f"Refusing to start: invalid PORT={port_raw!r} (expected integer 1..65535).", file=sys.stderr)
        sys.exit(2)


def _validate_https_origins(raw: str) -> None:
    items = [item.strip().rstrip("/") for item in raw.split(",") if item.strip()]
    if not items:
        print(
            "Refusing to start live mode without CONFORMAINDIC_CORS_ORIGINS (at least one https:// origin).",
            file=sys.stderr,
        )
        sys.exit(2)
    for item in items:
        if "*" in item:
            print("Refusing to start live mode: wildcard CONFORMAINDIC_CORS_ORIGINS is forbidden.", file=sys.stderr)
            sys.exit(2)
        parts = urlsplit(item)
        if (
            parts.scheme.lower() != "https"
            or not parts.hostname
            or parts.path not in ("", "/")
            or parts.query
            or parts.fragment
            or parts.username
            or parts.password
        ):
            print(
                f"Refusing to start live mode: invalid CONFORMAINDIC_CORS_ORIGINS entry {item!r} "
                "(expected exact https://<host> origin with no path, query, or wildcard).",
                file=sys.stderr,
            )
            sys.exit(2)
        try:
            _ = parts.port
        except ValueError:
            print(
                f"Refusing to start live mode: invalid port in CONFORMAINDIC_CORS_ORIGINS entry {item!r}.",
                file=sys.stderr,
            )
            sys.exit(2)


def _validate_live_int_caps() -> None:
    for name, minimum, maximum in _LIVE_INT_LIMITS:
        raw = os.environ.get(name)
        if raw is None or not raw.strip():
            continue
        try:
            val = int(raw.strip())
        except ValueError:
            print(f"Refusing to start live mode: {name}={raw!r} must be an integer.", file=sys.stderr)
            sys.exit(2)
        if not (minimum <= val <= maximum):
            print(
                f"Refusing to start live mode: {name}={val} out of allowed range [{minimum}, {maximum}].",
                file=sys.stderr,
            )
            sys.exit(2)


def _exec_module(module: str) -> None:
    existing_pp = os.environ.get("PYTHONPATH", "")
    pp_parts = [str(SRC_DIR)]
    if existing_pp:
        pp_parts.extend(p for p in existing_pp.split(os.pathsep) if p and p != str(SRC_DIR))
    os.environ["PYTHONPATH"] = os.pathsep.join(pp_parts)
    os.execv(sys.executable, [sys.executable, "-B", "-m", module])


def main() -> None:
    os.umask(0o077)
    _validate_port()
    mode = (os.environ.get("VIVEKA_DEPLOY_MODE") or "offline").strip().lower()

    if mode == "offline":
        if os.environ.get("CONFORMAINDIC_LIVE_MODE") == "1":
            print(
                "Refusing to start: contradictory VIVEKA_DEPLOY_MODE=offline with CONFORMAINDIC_LIVE_MODE=1.",
                file=sys.stderr,
            )
            sys.exit(2)
        for secret_var in (
            "SARVAM_API_KEY",
            "LIVE_ACCESS_TOKEN",
            "CONFORMAINDIC_ALLOW_REMOTE_LIVE",
            "UPSTASH_REDIS_REST_URL",
            "UPSTASH_REDIS_REST_TOKEN",
            "UPSTASH_REDIS_LEDGER_KEY",
            "LIVE_ALLOW_CROSS_ORIGIN_HTTPS",
        ):
            os.environ.pop(secret_var, None)
        os.environ["CONFORMAINDIC_PUBLIC_OFFLINE_ONLY"] = "1"
        os.environ.setdefault("CONFORMAINDIC_SERVE_STATIC", "1")
        os.environ.setdefault("CONFORMAINDIC_ADAPTER_HOST", "0.0.0.0")
        _exec_module("conformaindic.web_adapter")

    if mode == "live":
        if os.environ.get("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY") == "1":
            print(
                "Refusing to start: contradictory VIVEKA_DEPLOY_MODE=live with CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1.",
                file=sys.stderr,
            )
            sys.exit(2)
        if os.environ.get("CONFORMAINDIC_LIVE_MODE") != "1":
            print("Refusing to start live mode without CONFORMAINDIC_LIVE_MODE=1.", file=sys.stderr)
            sys.exit(2)
        if not (os.environ.get("SARVAM_API_KEY") or "").strip():
            print("Refusing to start live mode without server-side SARVAM_API_KEY.", file=sys.stderr)
            sys.exit(2)
        expires_raw = (os.environ.get("LIVE_EXPIRES_AT_UTC") or "").strip()
        if not expires_raw:
            print("Refusing to start live mode without LIVE_EXPIRES_AT_UTC.", file=sys.stderr)
            sys.exit(2)
        _validate_live_int_caps()
        from conformaindic.live_server import parse_expires_at_utc, validate_remote_live_config

        host = (os.environ.get("CONFORMAINDIC_ADAPTER_HOST") or "0.0.0.0").strip()
        ledger_raw = (os.environ.get("LIVE_SESSION_LEDGER_PATH") or "").strip()
        upstash_url = (os.environ.get("UPSTASH_REDIS_REST_URL") or "").strip()
        upstash_token = (os.environ.get("UPSTASH_REDIS_REST_TOKEN") or "").strip()
        upstash_key = (os.environ.get("UPSTASH_REDIS_LEDGER_KEY") or "").strip()
        try:
            validate_remote_live_config(
                host=host,
                allow_remote=os.environ.get("CONFORMAINDIC_ALLOW_REMOTE_LIVE") == "1",
                access_token=os.environ.get("LIVE_ACCESS_TOKEN"),
                ledger_path=ledger_raw or None,
                max_global_est_inr=os.environ.get("LIVE_GLOBAL_MAX_EST_INR"),
                expires_at_utc=expires_raw,
                upstash_redis_url=upstash_url or None,
                upstash_redis_token=upstash_token or None,
                upstash_redis_key=upstash_key or None,
            )
            parse_expires_at_utc(expires_raw)
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            sys.exit(2)

        require_origin = os.environ.setdefault("LIVE_REQUIRE_ORIGIN", "1")
        allow_cross_origin_https = os.environ.get("LIVE_ALLOW_CROSS_ORIGIN_HTTPS") == "1"
        if require_origin == "1" or allow_cross_origin_https:
            _validate_https_origins(os.environ.get("CONFORMAINDIC_CORS_ORIGINS") or "")

        if ledger_raw:
            ledger_path = Path(ledger_raw).expanduser()
            if ledger_path.is_symlink() or ledger_path.is_dir():
                print(
                    f"Refusing to start live mode: ledger path must be a regular file path ({ledger_path}).",
                    file=sys.stderr,
                )
                sys.exit(2)
            ledger_parent = ledger_path.parent
            if not ledger_parent.is_dir() or not os.access(ledger_parent, os.W_OK):
                print(
                    f"Refusing to start live mode: ledger directory is missing or not writable ({ledger_parent}).",
                    file=sys.stderr,
                )
                sys.exit(2)
        elif upstash_url:
            if any(not (0x21 <= ord(ch) <= 0x7E) for ch in upstash_token):
                print(
                    "Refusing to start live mode: UPSTASH_REDIS_REST_TOKEN must be printable ASCII with no whitespace or control characters.",
                    file=sys.stderr,
                )
                sys.exit(2)

        strict_media = os.environ.setdefault("LIVE_ENFORCE_STRICT_MEDIA", "1")
        if strict_media == "1":
            try:
                import pypdf  # noqa: F401
                from PIL import Image  # noqa: F401
            except ImportError as exc:
                print(
                    f"Refusing to start live mode: strict media dependency missing ({exc}).",
                    file=sys.stderr,
                )
                sys.exit(2)

        os.environ.setdefault("CONFORMAINDIC_SERVE_STATIC", "1")
        os.environ.setdefault("CONFORMAINDIC_ADAPTER_HOST", "0.0.0.0")
        _exec_module("conformaindic.live_server")

    print(f"Refusing to start: unknown VIVEKA_DEPLOY_MODE={mode!r} (use 'offline' or 'live').", file=sys.stderr)
    sys.exit(2)


if __name__ == "__main__":
    main()
