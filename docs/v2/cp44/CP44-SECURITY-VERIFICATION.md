# CP44 — Security & Production Hardening Verification

> **Scope:** Independent audit of `851e8b8` + CP44 surgical hardening in `release/cp44-public-deploy`.
> **No unsupported certifications are claimed.**

## 1. Existing Controls Preserved & Verified

| Control | Implementation | Status |
| --- | --- | --- |
| Secret isolation | `SARVAM_API_KEY` & `LIVE_ACCESS_TOKEN` server-side only; never in Vite bundle, `localStorage`, `sessionStorage`, API responses, or logs; scrubbed from error strings | Verified (unit + smoke tests) |
| Offline-mode key stripping | `web_adapter.py` calls `_strip_live_env()` and sets `CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1`; live POSTs return `503 LIVE_MODE_DISABLED` | Verified |
| Authentication | Constant-time `hmac.compare_digest` on `Authorization: Bearer <code>` (or `X-Viveka-Access-Token`), checked **before** buffering 14 MB audio/document bodies | Verified |
| Failed-auth brute-force throttle | Dedicated per-IP sliding-window bucket (`LIVE_RATE_LIMIT_PER_MIN`, default `12/min`) returns `429` + `Retry-After` without blocking valid-token judges | Verified |
| Request size limits | `65 KB` JSON cap globally; `14 MB` cap strictly on `/api/v2/live/voice/transcribe` and `/api/v2/live/document/extract`; `Transfer-Encoding: chunked` rejected | Verified |
| Strict JSON parsing | Rejects duplicate keys, invalid UTF-8, `NaN`/`Infinity`, nesting > 32, escaped lone surrogates | Verified |
| File & media validation | PDF/PNG/JPEG/WebP allowlist, ≤ `10 MB`; with `LIVE_ENFORCE_STRICT_MEDIA=1`: unencrypted PDF ≤ 2 pages (`pypdf`), single-frame image ≤ 20 MP (`Pillow`), Bulbul reply ≤ 250 chars | Verified |
| Untrusted document handling | Wrapped in `UntrustedDocumentExtract` (`trusted=False`, `requires_user_confirmation=True`), control-char sanitization + prompt-injection regex flags, pure in-memory handling | Verified |
| Security headers | `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, strict CSP (`default-src 'self'`), `Permissions-Policy: microphone=(self)` live / `microphone=()` offline, opt-in HSTS | Verified |
| Durable budget accounting | Pre-send fsynced JSONL reservations under `fcntl.flock(LOCK_EX)`; malformed/negative entries fail closed; timeouts retain reservations; zero automatic retries | Verified |
| Concurrency protection | Non-blocking `BoundedSemaphore` (`429 CONCURRENCY_LIMIT_REACHED`) | Verified |
| Safe errors & logs | `log_message` emits method + status code only; static fallback messages on DocAI failure; no stack traces | Verified |
| Non-root container | `Dockerfile` runs as UID/GID `10001` (`viveka`), `/var/lib/viveka` mode `0700`, `.dockerignore` excludes VCS/keys/ledgers/docs/films | Staged (daemon stopped) |

## 2. CP44 Fixes Applied (Genuine Deployment/Security Defects Only)

1. **HTTPS Origin CSRF Enforcement (`live_server.py`):** Previously `operational` mode accepted only `Origin == http://{host}`. Updated `_origin_matches_allowed()` to preserve strict loopback `http://` matching while validating exact `https://{host}` origins in remote Mode B (`LIVE_REQUIRE_ORIGIN=1` rejects missing, cross-origin, and HTTP-downgraded `POST /api/v2/live/*` with `403 ORIGIN_DENIED`).
2. **Server-Enforced Expiry Window (`live_server.py` + `production_entrypoint.py`):** Added strict ISO-8601 UTC `LIVE_EXPIRES_AT_UTC` parsing & enforcement. After expiry, `/readyz` remains `200` with `live_ready: false, reason: "AUTHORIZATION_EXPIRED"` so Mode A offline exploration keeps working while live POSTs fail closed with `403`.
3. **Strict Media Validation in Remote Live Mode (`viveka_live.py` + `live_server.py`):** Added `enforce_doc_validation` and `max_tts_chars_override` (default enabled via `LIVE_ENFORCE_STRICT_MEDIA=1` in `production_entrypoint.py`) so cloud deployments enforce PDF ≤ 2 pages, image decompression-bomb checks, and 250-char Bulbul limits identically to `operational.py`.
4. **Error-Code Mapping Bug (`viveka_live.py`):** Fixed `extract_document()` checking `"spend_cap"` instead of `"GLOBAL_SPEND_CAP"` and missing `"AUTHORIZATION_EXPIRED"`.
5. **Ledger Reset Key Bug (`viveka_live.py`):** Added missing `"doc_ai": 0` in `_sync_from_ledger_locked` missing-file branch.
6. **Health & Readiness Endpoints (`web_adapter.py`, `live_server.py`):** Added `/healthz` and `/readyz` returning sanitized operational state with zero secrets or wallet balances.
7. **In-Memory Cross-Route Access Code (`App.tsx`):** Lifted `liveAccessToken` into RAM-only React state so judges do not re-enter the code when switching between `/playground` and `/voice`. Zero `localStorage` or `sessionStorage` writes; refreshing clears the code.
8. **Concurrent Offline/Live Environment Race Fix (`live_server.py`):** In `live_server.main()` (`operational=False`), live `POST` calls previously ran without `_ENV_GUARD_LOCK`, allowing concurrent offline `/api/*` calls (`web_adapter._strip_live_env()`) to set `CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1` mid-flight and abort live calls with `LiveCallBlockedError` after ledger reservation. All live `POST` calls now acquire `_ENV_GUARD_LOCK` unconditionally; `GET /api/v2/live/capabilities` and `/readyz` stay unlocked.
9. **Expiry Error Classification Across All Products (`viveka_live.py`):** Fixed `analyze_playground()` (Prism + 105B advisory note), `transcribe_voice()`, and `synthesize_voice()` so `AUTHORIZATION_EXPIRED` at reservation time returns HTTP `403 AUTHORIZATION_EXPIRED` rather than `429 SESSION_BUDGET_CAP` (previously only `extract_document()` handled this).
10. **Fail-Closed `/readyz` & Entrypoint Validation (`web_adapter.py`, `live_server.py`, `production_entrypoint.py`):** Missing `CONFORMAINDIC_STATIC_DIR` with `CONFORMAINDIC_SERVE_STATIC=1` now returns `503 {"ok": false, "static_assets_ready": false}` instead of falsely returning `200`; `production_entrypoint.py` propagates `PYTHONPATH`, rejects invalid `PORT`, rejects invalid/out-of-range allowance env vars, rejects symlink/directory ledger paths, and requires explicit non-wildcard `https://` `CONFORMAINDIC_CORS_ORIGINS` when `LIVE_REQUIRE_ORIGIN=1`. Added `timeout = 60` on HTTP handlers and case-insensitive HTTPS `Origin`/`Host` comparison.

## 3. Residual Risks & Honest Limitations

- **`client_address[0]` behind reverse proxy:** Managed PaaS proxies rewrite the TCP peer IP to the proxy IP; `X-Forwarded-For` is intentionally **not** blindly trusted (prevents spoofed bypass). Valid-token judges remain unaffected by invalid-token throttling (`check_access()` runs before the failure bucket), though repeated mistyped codes from multiple judges share one `12/min` failed-auth bucket.
- **Public operational counters:** `GET /api/v2/live/capabilities` exposes `calls_used`, `call_limits`, `calls_remaining`, and `global_est_inr_reserved` / `global_max_est_inr` (no wallet balance, no API key, no PII).
- **`Sarvam105BAdapter` timeout tracking:** `analyze_playground()` passes `self.http_client` directly to `Sarvam105BAdapter` (which has its own `timeout_s=45.0` and scrubs secrets); advisory errors degrade gracefully inside `advisory_error` without blocking the Prism result.
- **Browser storage vs refresh:** Because `LIVE_ACCESS_TOKEN` is intentionally kept out of `localStorage`/`sessionStorage`, refreshing the browser tab clears the entered judge access code.
- **Temporary files / provider retention:** Live audio, transcripts, and document uploads are held in memory only on our server and discarded after the response. Standard Sarvam API retention terms apply (Document AI retention documented as 8 days in `THIRD_PARTY_NOTICES.md`).
- **`_ENV_GUARD_LOCK` serialization on Mode B:** Because `web_adapter.dispatch_api()` mutates process-wide `os.environ` via `_strip_live_env()`, live `POST` calls hold `_ENV_GUARD_LOCK` to prevent crashing live requests mid-flight. During a slow live `POST` (e.g., Document AI polling), concurrent public offline `/api/v2/*` calls wait for the lock (static assets, `/healthz`, `/readyz`, and `GET /api/v2/live/capabilities` do not).
- **Render persistent disk ownership:** New Render persistent disks may mount owned by `root` (UID `0`) while `Dockerfile` runs as `USER 10001:10001`; verify on first Mode B boot before opening judge access.
- **Docker image scan & runtime test pending:** Docker Desktop daemon was not running during CP44 preparation.
