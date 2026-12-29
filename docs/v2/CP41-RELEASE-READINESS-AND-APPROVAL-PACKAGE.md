# CP41 — Final Backend Recovery, Live Sarvam Readiness & Release Approval Package

> **Status:** `LOCAL_RELEASE_CANDIDATE_VERIFIED_OFFLINE — AWAITING_OWNER_DEPLOYMENT_AND_LIVE_AUTH`
> **Prior checkpoint:** `98ebf8ce3101f290fd7634e8d74d354deb487824`
> **New live Sarvam requests dispatched in CP41:** **`0`** (existing exhausted CP40-L ledgers preserved intact)
> **GitHub push / deployment / purchase / top-up:** **`NONE` (all held pending explicit owner approval)**

---

## 1. Backend Defect Closure Matrix

| ID | Defect / Requirement | Resolution | Verification |
| --- | --- | --- | --- |
| P0-1 | Reuse CP40 live implementation & CP40-L evidence | Reused `viveka_live.py` & `live_server.py`; preserved `docs/v2/cp40-live-evidence/` and private WAVs/ledgers untouched | `test_cp40_live_integration.py`, checksum verification |
| P0-2 | Unified offline + explicitly authorized live deployment | Kept `web_adapter.py` strictly offline-only; hardened `live_server.py` for authenticated opt-in live + offline delegation | `test_cp40r_voice_recovery.py`, `test_cp41_release_readiness.py` |
| P0-3 | Prism & Sarvam 105B in actual Playground | Wired with consent gate, optional `LIVE_ACCESS_TOKEN` judge code input (in-memory only), no silent fallback | `PlaygroundScreen.tsx`, mocked end-to-end live server test |
| P0-4 | Saaras STT & Bulbul TTS in actual Voice experience | Wired with `window.isSecureContext` check, `MediaRecorder.isTypeSupported` fallback, `AbortController` cancel, judge code input | `VoiceScreen.tsx`, mocked end-to-end live server test |
| P0-5 | Verify browser-to-backend-to-provider pathway | Verified full live sequence (`capabilities → 401 → Saaras → Prism+105B → Clarify → Bulbul → 429`) against `ThreadingHTTPServer` + `httpx.MockTransport` | `test_cp41_remote_bind_guard_and_live_server_end_to_end` |
| P0-6 | Preserve offline fallback without faking live responses | Offline fixtures remain clearly labeled; live failures return `status: "UNAVAILABLE"`, `inference_succeeded: false`, `fallback_used: false`, `raw_top_probability: null` | `test_cp40_live_integration.py`, `test_cp41_release_readiness.py` |
| P0-7 | Secret protection, judge auth, rate/concurrency limits, spending controls | Added `LIVE_ACCESS_TOKEN` (constant-time `hmac.compare_digest`), per-client sliding-window rate limiter (`Retry-After`), non-blocking concurrency semaphore, `max_global_est_inr` spend ceiling, fail-closed remote bind guard | `test_cp41_judge_access_token_and_rate_limit`, `test_cp41_concurrency_limit_and_timeout_semantics` |
| P0-8 | Refresh/restart/new session cannot reset global allowance | Cross-process `fcntl.flock` exclusive ledger lock with reload-under-lock before every pre-send reservation; malformed/negative entries fail closed | `test_cp41_concurrent_global_budget_and_inr_spend_cap`, `test_cp41_malformed_ledger_fails_closed` |
| P0-9 | Audio/document retention & sanitized logs | In-memory audio/transcript only; live document upload disabled; ledger stores non-PII counters/estimates only; `log_message` emits method+path only; API key & access token scrubbed | `DATA_RETENTION_POLICY` in `capabilities()`, log assertion in `test_cp41_release_readiness.py` |
| P0-10 | HTTPS-compatible microphone capture | Added `window.isSecureContext` guard, MIME negotiation (`audio/webm;codecs=opus` → `audio/webm` → `audio/mp4`), `Permissions-Policy: microphone=(self)` on `live_server` (`microphone=()` on offline `web_adapter`), opt-in HSTS | `VoiceScreen.tsx`, header assertions in `test_cp41_release_readiness.py` |
| P1-1 | Fix `PROMPT_HASH_MISMATCH` & `MISSING_CONTRACT_EXPIRY` | `_build_uncertified_live_contract()` now computes canonical `prompt_sha256` matching `PrismDecisionAdapter.classify()` byte-for-byte and sets bounded 24-hour `expires_utc` | `test_cp41_canonical_contract_eliminates_hash_and_expiry_warnings` |
| P1-2 | Preserve uncertified `REVIEW` & scientific holds | `REVIEW`, `is_certified_accept=False`, `APPROVED_PLAN_SHA256 = None`, `HARD_MAX_CALLS = 48`, `can_execute_external_action = False` intact | All governance & CP41 tests |
| P1-3 | Machine-readable unavailable status & HTTP semantics | Added `inference_succeeded` boolean across live and offline unavailable payloads; timeouts return HTTP `504 PROVIDER_TIMEOUT`, auth `401`, limits `429`, disabled/unconfigured `503` | `test_cp41_concurrency_limit_and_timeout_semantics`, `test_cp41_offline_receipt_and_unavailable_semantics` |
| P1-4 | Honest unsigned receipt disclosure | Added `provider_authenticated: false` and explicit `trust_description` stating receipts are unsigned local SHA-256 consistency records, not provider-authenticated proof | `viveka_live.py`, `viveka_workflows.py`, `web_adapter.py` |
| P1-5 | Original Voice POST endpoint defect | Verified `POST /api/v2/voice/transcribe`, `POST /api/v2/voice/respond`, `POST /api/v2/live/voice/transcribe`, and `POST /api/v2/live/voice/synthesize` | `test_cp40r_voice_recovery.py`, `test_cp38_workflows.py` |
| P1-6 | Timestamp-sensitive regression assertion | Updated line 747 of `tests/test_cp17r_probe_and_ledger.py` to use existing `_strip_iso_timestamps()` helper (matching line 228) | `tests/test_cp17r_probe_and_ledger.py` |
| P1-7 | Inspect Mayura & Document AI adapters | Both adapters remain offline-verified and exposed on offline preview routes (`/api/translate/preview`, `/api/document/intake`); not wired to V2 live UI to prioritize 4 core integrations without delaying release | Matrix below |

---

## 2. Sarvam Product Integration Matrix

| Priority | Product | Model | Adapter | Live Browser Flow | Historical Evidence | Current Release Posture |
| --- | --- | --- | --- | --- | --- | --- |
| Core 1 | **Sarvam Prism** | `sarvam-prism` | `integrations/prism.py` | Playground + Voice Step 3 | CP40-L `2/2` (`en-US`, `kn-IN`) + earlier 40 smoke calls (`11/11` locales) | **Ready (gated, uncertified)** |
| Core 2 | **Sarvam 105B** | `sarvam-105b` | `integrations/sarvam_105b.py` | Playground + Voice Step 3 | CP40-L `2/2` (`en-US`, `kn-IN`) + earlier 3 smoke calls (`en-IN`) | **Ready (advisory only, never overrides)** |
| Core 3 | **Saaras v4 STT** | `saaras:v4` | `integrations/saaras.py` | Voice Step 1 (≤ 30s) | CP40-L `2/2` (`kn-IN`, `od-IN`) + earlier 1 smoke call | **Ready (gated, confirmation required)** |
| Core 4 | **Bulbul v4 Flash TTS** | `bulbul:v4-flash` | `integrations/bulbul.py` | Voice Step 5 (`ApprovedSpeechScript`) | CP40-L `2/2` (`kn-IN` 16.4s, `od-IN` 12.4s) + earlier 1 smoke call | **Ready (gated, C-04 non-publication rule)** |
| Deferred | Mayura / Translate | `mayura:v1` | `integrations/translate.py` | Offline preview only (`/api/translate/preview`) | Historical 1 smoke call (`hi-IN → en-IN`) | Adapter verified; live V2 deferred |
| Deferred | Document AI | `sarvam-vision-v1` | `integrations/doc_ai.py` | Offline preview only (`/api/document/intake`) | Historical 1 job (`en-IN`, 3 HTTP) | Adapter verified (`trusted=False`, 8-day retention); live V2 deferred |
| Deferred | Dictate | `dictate-v1-2026-11-05` | `integrations/dictate.py` | Offline preview only (`/api/dictate/note`) | Historical 1 smoke call (`or-IN`) | Adapter verified; live V2 deferred |
| Separate | Content Studio | Dubbing REST | `integrations/content_studio.py` | Offline workflow only | Historical 15s `en-IN → ta-IN` job (`10` req + `1` blocked) | `publication = blocked`; 98.8s plan unexecuted |
| Separate | Voice Agents | Samvaad | `integrations/voice_agent_bridge.py` | Offline simulation only | Dashboard v2 `2/3` (KN closing regressed to EN) | `LIVE_BLOCKED` |
| Excluded | Indus Cowork | — | None | Not integrated | None | Intentionally skipped |
| Excluded | Token Factory | `clef` / `glm5.3-flash` | `integrations/token_factory.py` | Disabled | 0 calls | Excluded audit-only |

---

## 3. Security & Spending-Control Verification

- **Server-side secret isolation:** `SARVAM_API_KEY` and `LIVE_ACCESS_TOKEN` are never returned in API payloads, never stored in browser storage, never logged, and scrubbed from error strings.
- **Fail-closed remote deployment guard:** `live_server.validate_remote_live_config()` refuses non-loopback binding unless ALL four are present:
  1. `CONFORMAINDIC_ALLOW_REMOTE_LIVE=1`
  2. `LIVE_ACCESS_TOKEN` (≥ 16 chars)
  3. `LIVE_SESSION_LEDGER_PATH` (durable global JSONL path)
  4. `LIVE_GLOBAL_MAX_EST_INR` (positive finite INR cap)
- **Global durable accounting:** Cross-process `fcntl.flock` lock around reload-check-append-fsync prevents session refreshes, server restarts, or parallel workers from resetting or exceeding call/spend limits. Timeouts retain their pre-send reservation (zero auto-retry).
- **Rate & concurrency limits:** Per-client sliding-window limiter (`LIVE_RATE_LIMIT_PER_MIN`, default `12`) returns HTTP `429` with `Retry-After`; dedicated per-IP failed-auth throttle blocks rotating-token brute force without locking out valid-token judges behind the same NAT; pre-body auth check on `live_server.py` prevents unauthenticated 14 MB buffering; bounded semaphore (`LIVE_MAX_CONCURRENT_REQUESTS`, default `2`) rejects burst overflow immediately with HTTP `429 CONCURRENCY_LIMIT_REACHED`.
- **Fail-closed input & timeout handling:** Non-finite INR spend caps (`nan`, `inf`, `-inf`) rejected by `validate_remote_live_config()`; unsupported voice locales return `400 UNSUPPORTED_LOCALE`; `clarify_playground()` rejects spoofed `backend_decision` outside `("REVIEW", "ABSTAIN")`; non-dict JSON bodies return `400 INVALID_INPUT`; empty-message `httpx.TimeoutException` tracked per-call without mutating worker-pinned closures (`504 PROVIDER_TIMEOUT`); `capabilities()` acquires shared `fcntl.flock(LOCK_SH)` and checks unrounded INR affordability for remaining entry points (`prism`/`saaras`).
- **Browser headers:** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, strict CSP (`default-src 'self'`), `Permissions-Policy: microphone=(self)` on live server (`microphone=()` on offline public adapter), opt-in `Strict-Transport-Security` via `CONFORMAINDIC_ENABLE_HSTS=1`.
- **Worker-pinned files & closures untouched:** `prism_request.py` (`22d194a1758dc29c3cfb403eaf1423029dc31bcc3287b47e73503e7097e99080`), `live_voice.py` (`8703bc8cf4b0bb03a32e562eb6f3609df3bcd9e51eed4b57140bb5cb1dd72ace`), `live_dubbing_15s.py`, `content_studio_runner.py`, `prism_client.py`, `integrations/{common,prism,saaras,bulbul}.py` verified clean via `git diff` and full pytest digest checks.

---

## 4. Deployment Configuration (Prepared — Not Executed)

### Mode A: Public Offline Demo (Default Recommended for Public Links)

```bash
CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1 \
CONFORMAINDIC_SERVE_STATIC=1 \
CONFORMAINDIC_ADAPTER_HOST=0.0.0.0 \
PORT=8787 \
PYTHONPATH=src python3 -B -m conformaindic.web_adapter
```
*Zero secrets, zero live endpoints, zero paid exposure, `Permissions-Policy: microphone=()`.*

### Mode B: Controlled Judge-Access Live Deployment (Behind HTTPS Reverse Proxy)

```bash
CONFORMAINDIC_LIVE_MODE=1 \
CONFORMAINDIC_ALLOW_REMOTE_LIVE=1 \
CONFORMAINDIC_ENABLE_HSTS=1 \
CONFORMAINDIC_SERVE_STATIC=1 \
CONFORMAINDIC_ADAPTER_HOST=0.0.0.0 \
PORT=8795 \
CONFORMAINDIC_CORS_ORIGINS="https://<your-judge-domain>" \
LIVE_ACCESS_TOKEN="<generated-24+-char-token>" \
LIVE_SESSION_LEDGER_PATH="/var/lib/viveka/cp41_judge_global_ledger.jsonl" \
LIVE_GLOBAL_MAX_EST_INR="10.00" \
LIVE_SESSION_MAX_PRISM_CALLS=12 \
LIVE_SESSION_MAX_105B_CALLS=12 \
LIVE_SESSION_MAX_STT_CALLS=8 \
LIVE_SESSION_MAX_TTS_CALLS=8 \
LIVE_RATE_LIMIT_PER_MIN=10 \
LIVE_MAX_CONCURRENT_REQUESTS=2 \
SARVAM_API_KEY="<server-side-secret>" \
PYTHONPATH=src python3 -B -m conformaindic.live_server
```
*Note: Mount a persistent volume for `LIVE_SESSION_LEDGER_PATH` so container restarts/redeploys never reset the global allowance. Distribute `LIVE_ACCESS_TOKEN` solely to authorized judges via private submission note.*

---

## 5. Separate Bounded Live Approval Request (Post-CP41 Verification Only)

**Do NOT execute without explicit owner sign-off. Zero calls have been made in CP41.**

| Step | Product | Model | Purpose | Max Calls | Est. Max Cost |
| --- | --- | --- | --- | ---: | ---: |
| 1 | Sarvam Prism | `sarvam-prism` | Confirm canonical `prompt_sha256` + `expires_utc` eliminate `PROMPT_HASH_MISMATCH` & `MISSING_CONTRACT_EXPIRY` live while preserving `REVIEW` | 1 | ≤ ₹0.05 est. |
| 2 | Sarvam 105B | `sarvam-105b` | Confirm advisory explanation cites clean `REVIEW` reason codes (no hash/expiry warnings) | 1 | ≤ ₹0.02 est. |
| 3 | Saaras v4 STT | `saaras:v4` | Optional HTTPS-browser mic check (1 clip ≤ 15s) | 1 | ≤ ₹0.13 est. |
| 4 | Bulbul v4 Flash | `bulbul:v4-flash` | Optional playback check (≤ 220 chars) | 1 | ≤ ₹0.44 est. |
| **Total** | **4 Products** | — | **New separate ledger (`cp41_live_verify_ledger.jsonl`)** | **4 HTTP max (0 retries)** | **Est. ≤ ₹0.64 total** |

**Stop conditions:** Stop immediately on HTTP `401`/`402`/`403`/`429`/`5xx`/timeout, on `GLOBAL_SPEND_CAP`, or if observed dashboard credit drop exceeds `1.00` credit. **Do NOT reset or reuse exhausted CP40-L ledgers.**

---

## 6. Preserved CP40-L Evidence (For CP43 Video Production)

- Sanitized screenshots & JSON (in repo): `docs/v2/cp40-live-evidence/cp40l_01_playground_en.png`, `cp40l_01b_playground_en_clarified.png`, `cp40l_sanitized_evidence.json`, `cp40l_error.json`
- Report: `docs/v2/CP40-L-LIVE-VERIFICATION-REPORT.md`
- Private Bulbul WAV checksums verified untouched:
  - `cp40l_bulbul_kn.wav` (`16.4s`, SHA-256 `572a0b210a80bedb098291e09171d5ba0eb85ce90edb4391975ce0a7a389e18f`)
  - `cp40l_bulbul_od.wav` (`12.4s`, SHA-256 `6da9cb173884cdc1cd8bfe872772e169f9cc4c723f1182523863c2cb06747205`)
- Exhausted ledgers verified untouched: `cp40_live_ledger_run2.jsonl` (`8` entries) and `cp40_live_ledger.jsonl` (`2` entries)

---

## 7. Pinned Frontend Bundle & Test Verification

- **Frontend build:** `tsc --noEmit && vite build` passed cleanly (`679ms`)
  - `frontend/dist/index.html`: `148d1093162da884c0741f7e9be7db2b3cf7005037e8b929e6d4de529f8a1f3b`
  - `frontend/dist/assets/index-BO_BorIw.js`: `e309c5c8d24bc365736fa7985cb01ace51354273d8769e47e877d7c5ce6ca7a0`
  - `frontend/dist/assets/index-urIhvhak.css`: `2ad7d21813e8942d173c1bcfc4fa1a8e574b7e73b345bef2656af3c14015493e`
- **Frontend unit tests:** `npm run test:unit` — **`11/11` passed**
- **Full offline Python regression (`PYTHONPATH=src python3 -m pytest -q`):** **`1209 passed, 7 skipped` in 60.47s** (includes multi-process `fcntl.flock` ledger contention, pre-auth large-body rejection, rotating-token brute-force throttle, empty-message `504 PROVIDER_TIMEOUT`, non-finite INR cap rejection, spoofed `ACCEPT` rejection, unsupported locale `400`, `capabilities()` shared-lock + affordability check, and pinned worker digests)

---

## 8. Remaining Release Blockers

1. **Owner approval for public deployment** (hosting target, HTTPS domain, TLS proxy, persistent ledger volume, and judge access code distribution).
2. **Owner approval for optional 4-call CP41 live confirmation batch** (to verify the fixed canonical `prompt_sha256` & `expires_utc` against real Sarvam endpoints; currently proven via `httpx.MockTransport` only).
3. **Owner dashboard credit reconciliation** from CP40-L and **human listening check** on `cp40l_bulbul_kn.wav` / `cp40l_bulbul_od.wav` before CP43 video publication.
4. **Scientific certification holds remain active** (`APPROVED_PLAN_SHA256 = None`, `root_license = WITHHELD_PENDING_OD_6`, `content_studio_publication = blocked`).
5. **Local offline preview server restart note:** Existing running `conformaindic.web_adapter` processes (`:8790` PID `79701`, `:8787` PID `79709`) already serve the updated `index-bT7KOrWb.js` bundle from disk, but should be restarted gracefully to load updated Python modules (`inference_succeeded`, `provider_authenticated`, `Permissions-Policy`).
