# Viveka AI — Security, Responsible AI & Repository Hygiene

> **Scope Statement:** Viveka AI is a hackathon research prototype. **No SOC 2, ISO 27001, HIPAA, GDPR, or formal security/privacy certification is claimed.** All controls below were verified directly from source inspection (`feature/viveka-ai-v2-frontend`, `b816ec1`).

## 1. Implemented Runtime Safeguards

| Control | Implementation | Verified Location |
| --- | --- | --- |
| **Server-side credentials only** | `SARVAM_API_KEY`, `LIVE_ACCESS_TOKEN`, and `UPSTASH_REDIS_REST_TOKEN` are never sent to the frontend, persisted in browser storage, logged, or echoed in error payloads (scrubbed before returning; printable ASCII enforced for header tokens). | `live_server.py`, `viveka_live.py`, `prism_client.py` |
| **Offline public isolation** | `web_adapter.py` and `streamlit_app.py` enforce `CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1`, strip `SARVAM_API_KEY`, and emit `Permissions-Policy: microphone=()`. | `web_adapter.py`, `streamlit_app.py` |
| **Constant-time pre-body auth** | `live_server.py` checks `LIVE_ACCESS_TOKEN` via `hmac.compare_digest` **before** buffering large request bodies (preventing unauthenticated 14 MB upload reads). | `live_server.py` |
| **Brute-force & rate limiting** | Per-IP failed-auth throttling blocks token guessing without locking out valid-token judges; sliding-window per-client limiter (`LIVE_RATE_LIMIT_PER_MIN`, default `12`) returns `429` + `Retry-After`. | `live_server.py` |
| **Bounded concurrency & timeouts** | Non-blocking semaphore (`LIVE_MAX_CONCURRENT_REQUESTS`, default `2`) rejects bursts (`429 CONCURRENCY_LIMIT_REACHED`); empty-message `httpx.TimeoutException` returns `504 PROVIDER_TIMEOUT` with zero auto-retry. | `live_server.py`, `viveka_live.py` |
| **Durable budget ledger** | Remote Mode B (Render Free) uses `UpstashRedisLedger` atomic Lua scripts (`_UPSTASH_READ_LUA`, `_UPSTASH_RESERVE_LUA`) with integer micro-INR accounting, `PTTL == -1` / `TYPE == hash` / all-8-field strict validation, zero retries, and zero ephemeral fallback (absent keys initialize all 5 product counters on first allowed write; populated keys missing any counter fail closed with `503 LEDGER_UNAVAILABLE`). Local/disk-backed runs use POSIX `fcntl.flock` exclusive/shared lock around JSONL reload-check-append-fsync. | `viveka_live.py` |
| **Finite spend ceiling** | Non-finite values (`nan`, `inf`, `-inf`) and sub-micro-INR / overflow caps rejected for `LIVE_GLOBAL_MAX_EST_INR`. Document AI defaults to `max_doc_ai_calls=0`. | `live_server.py`, `viveka_live.py`, `production_entrypoint.py` |
| **Fail-closed remote-bind guard** | Refuses non-loopback bind unless `CONFORMAINDIC_ALLOW_REMOTE_LIVE=1`, ≥16-char `LIVE_ACCESS_TOKEN`, durable ledger (`UPSTASH_REDIS_REST_URL`+`UPSTASH_REDIS_REST_TOKEN` or `LIVE_SESSION_LEDGER_PATH`, never both), expiry timestamp, and positive finite `LIVE_GLOBAL_MAX_EST_INR` are all set. | `live_server.py`, `production_entrypoint.py` |
| **Security headers** | `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, strict CSP (`default-src 'self'`), `Permissions-Policy: microphone=(self)` on live server, opt-in HSTS (`CONFORMAINDIC_ENABLE_HSTS=1`). | `web_adapter.py`, `live_server.py` |
| **Untrusted document quarantine** | Document AI extracts carry `trusted=False` and prompt-injection flags (`IGNORE_PRIOR_INSTRUCTIONS`, `DECISION_OVERRIDE_DIRECTIVE`, `FORCED_LABEL_DIRECTIVE`). | `integrations/doc_ai.py` |
| **Non-override & no external action** | Pure `decide()` cannot be overridden by `sarvam-105b`, `dictate`, or clarification choices. `clarify_playground()` rejects spoofed decisions outside `("REVIEW", "ABSTAIN")`. `can_execute_external_action = False`. | `governance/`, `viveka_live.py` |
| **Sanitized logs** | `log_message` records HTTP method and path only; audio/documents processed in memory; ledger stores non-PII counters/estimates. | `live_server.py` |

## 2. Responsible AI & Data Boundaries

- **Explicit live consent:** Live Playground, Document AI, and Voice require explicit user consent before invoking any provider endpoint.
- **No silent fallbacks:** Live errors or exhausted ledgers return `status: "UNAVAILABLE"`, `inference_succeeded: false`, `fallback_used: false`, `raw_top_probability: null`.
- **Unsigned receipts:** Local SHA-256 receipts (`provider_authenticated: false`) verify internal consistency only — never provider attestation.
- **Provider retention:** Document AI retains uploaded documents for **8 days**; Bulbul TTS audio is restricted from public redistribution (`C-04`).
- **Offline font bundling:** Inter and Noto Sans WOFF2 fonts are bundled locally (zero Google Fonts CDN calls at runtime).

## 3. CP45 Repository Hygiene & Secret-Scanning Report

Read-only automated scan executed across all **`468` tracked files** at `b816ec1` (no Git history rewritten, no historical evidence deleted):

- **Real API key scan (against local environment key):** **`0` matches**
- **Historical Git commits touching `.env`, `results/pilot_attempts.jsonl`, or private WAVs:** **`0` commits**
- **Bearer tokens / private key blocks / absolute local user paths / raw Sarvam request IDs:** **`0` matches**
- **Synthetic dummy test strings (expected):** Dummy placeholders appear inside unit tests only (`tests/test_cp40_live_integration.py`, `tests/test_cp41_release_readiness.py`, and synthetic URL-credential checks in `tests/test_cp17r_*`, `tests/test_cp29a_*`, `tests/test_live_dubbing_15s.py`).
- **Redacted remediation status (CP45 follow-up, no Git history rewrite):**
  1. **Exact historical wallet balances — REDACTED in working release branch (originals preserved privately outside Git):** Exact decimal `before_balance_credits` values in `docs/v2/CP40-L-LIVE-VERIFICATION-REPORT.md`, `docs/v2/cp40-live-evidence/cp40l_sanitized_evidence.json`, and `docs/v2/cp41p-live-evidence/cp41p_sanitized_evidence.json` have been replaced with `[REDACTED_FOR_PUBLIC_RELEASE]` / `null` (JSON remains valid; originals backed up outside Git with owner-only permissions). *Note:* Four closed `docs/CP33-L-*` files contain only rounded approximate display references and are pinned inside `docs/CP33-L-SHA256SUMS.txt` (verified by `tests/test_cp33l_closure.py`); they are preserved unchanged to maintain manifest integrity pending any explicit owner decision to re-pin CP33-L.
  2. **Operational dot-directory path references** (private ledger/key directory names) appear in `scripts/launch_owner_live.sh` and 9 historical docs (`docs/CP33-L-*`, `docs/CP35-RELEASE-AND-SUBMISSION-PACKAGE.md`, `docs/v2/CP40*`–`CP42*`). These are generic shorthand names rather than secrets or absolute host paths (and were omitted from the new `README.md`).
  3. **Repository binary size (`~89 MB` tracked):** 51 PNGs exceed `500 KB` (notably `story-*.png` at `2.2–2.8 MB` each and visual-audit diff archives under `docs/v2/visual-audit/` and `docs/v2/visual-fidelity/`). New CP45 README screenshots use optimized WebP (`37–101 KB` each).

## 4. `.gitignore` Review

Current `.gitignore` excludes `.env`, `.env.*` (except `.env.example`), `*.pem`, `*.key`, `/data/`, `results/raw/`, `results/live_*.json`, `/*.zip`, `results/*.lock`, `results/pilot_attempts.jsonl`, private audio fixtures (`owner_speech_*.wav`, `bulbul_*.wav`, `*.m4a`), `results/private_backups/`, `results/private_cp33l/`, **film production files and large video exports (`Viveka AI Film/`, `*.mp4`, `*.mov`, `*.m4v`)**, and unredacted historical proposal reports. Zero legitimately tracked files match these rules.
