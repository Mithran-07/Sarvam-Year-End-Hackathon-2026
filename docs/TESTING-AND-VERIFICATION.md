# Viveka AI — Testing & Verification Ledger

> **Reporting Rule:** Test results are strictly scoped to the exact checkpoint and revision where they ran. Unrelated runs are **never** aggregated. **No live Sarvam API calls were executed during CP45.**

## 1. Checkpoint-Matched Verification Summary

| Layer | Revision / Checkpoint | Exact Command / Method | Result | Scope |
| --- | --- | --- | --- | --- |
| **CP47-R Real Redis 7 Lua Ledger** | `release/cp47r-redis-judge-closure` | `VIVEKA_TEST_REDIS_ADDR=127.0.0.1:16379 pytest -v tests/test_cp47r_real_redis7.py` + `docker restart` AOF check | **`6 passed` + restart persistence `OK`** | Real `redis:7.4.10` (`redis:7-alpine`): absent init & no-write DENY, missing counter fail-closed, legacy partial hash fail-closed, corrupt/wrong-type/expiring/overflow fail-closed, 16-thread & 2-process atomic contention, `403` clock-rollback expiry, default key constant check. |
| **CP47-R Focused Backend Regressions** | `release/cp47r-redis-judge-closure` | `pytest -v tests/test_cp44_f3_upstash.py tests/test_cp44_deployment.py tests/test_cp40_live_integration.py tests/test_cp41_release_readiness.py tests/test_cp20r_public_release.py tests/test_cp33p_polish.py tests/test_cp35r_claims.py tests/test_cp47r_real_redis7.py` | **`42 passed, 7 skipped` (`17.68s`)** | `6` skips = `test_cp47r_real_redis7.py` (opt-in env var; run separately against real Redis 7 above), `1` skip = `pypdf` not installed in local conda base. Zero failures; `test_cp20r_public_release.py` secret scan & README link checks passed. |
| **CP47-R Frontend Unit, Build & CDP** | `release/cp47r-redis-judge-closure` | `npm run typecheck && npm run test:unit && npm run build` + Chrome CDP check | **`13/13` unit tests, build `PASS`, `0` external requests** | Watch Demo opens Google Drive film in new tab (`noopener noreferrer`), poster thumbnail preserved with `C-04` disclosure, `0` console errors, `0` overflow at `1440`/`390`. |
| **Python Regression Suite** | CP41 (`b816ec1` base) | `PYTHONPATH=src python3 -m pytest -q` | **`1,209 passed, 7 skipped` (`60.47s`)** | Unit, integration, governance, adversarial, multi-process `fcntl.flock` ledger, pre-auth body rejection, brute-force throttle, non-finite spend cap, worker-digest pins. |
| **Historical Codex Recovery Suite** | Reported pre-CP45 | Historical report reference | `1,218 passed, 7 skipped` *(historical — not re-run in CP45)* | Retained solely as historical reference; not claimed as a CP45 run. |
| **Frontend Unit Tests** | CP41 / CP42 (`b816ec1`) | `cd frontend && npm run test:unit` | **`11 passed, 0 failed`** | `labMath.test.ts` & `scientificHelpers.test.ts` (temperature shift text, conformal target binding, locale persistence, calibration math). |
| **Frontend Typecheck & Build** | CP41 (`b816ec1`) | `cd frontend && npm run build` | **`PASS` (`679ms`, `0` TS errors)** | Pinned build `frontend/dist` (verified clean offline). |
| **Headless Chrome E2E Journeys** | CP42 (`a0d0eb3`) | `scripts/cp42_verify_journeys.mjs` | **`14 / 14 passed`** | 7 routes × 4 viewports (`1440 / 1280 / 768 / 390 px`), `0` overflow, `0` console errors, `0` external network requests. |
| **CP40-L Live Provider Verification** | `6145574` *(historical)* | Controlled browser-to-provider run | **`8 / 8 HTTP 200`** | `sarvam-prism` (`2`), `sarvam-105b` (`2`), `saaras:v4` (`2`: `kn-IN`, `od-IN`), `bulbul:v4-flash` (`2`: `kn-IN`, `od-IN`). `0` retries. Ledger exhausted & frozen. |
| **CP41-P Live 5-Product Acceptance** | `5870f46` *(historical)* | Controlled browser-to-provider run | **`11 / 11 ops HTTP 200`** | `sarvam-prism` (`4`), `sarvam-105b` (`4`), `saaras:v4` (`1`: `kn-IN`), `bulbul:v4-flash` (`1`: `kn-IN`), `sarvam-vision-v1` (`1` synthetic clinic PDF). `0` retries. Ledger exhausted & frozen. |
| **CP45 Docs, Hygiene & Reproducibility** | `docs/cp45-final-github-release` | Static checks + SVG render + offline startup check | **See `CP45-FINAL-REPORT.md`** | Secret scan, link integrity, image paths, SVG visual inspection, offline server & CLI checks. |

## 2. Historical Standalone & Manual Evaluations

- **Day 1 Prism live smoke:** `1` Kannada (`kn-IN`) 18-scenario `sarvam-prism` call (`HTTP 200`).
- **7-product individual historical smoke:** `40` total Prism exploratory calls (`11/11` locales) plus individual single-locale/pair checks for 105B, Saaras, Bulbul, Mayura, Document AI, and Dictate.
- **Content Studio (`15s` `en-IN → ta-IN` REST API):** `10` requests + `1` blocked attempt (`11/23`), `0` retries, valid `15.0s` MP4/SRT, owner accepted audio, **original automated content-preservation check failed**, `publication = blocked`.
- **Voice Agents (Manual Indus Dashboard):** `v2` automated simulations `2/3` (`ta-IN` pass, `en-IN` pass, `kn-IN` fail — English closing switch). Targeted `kn-IN` retest `1/1` auto-pass still emitted an English closing.

## 3. Not Yet Verified (Honest Gaps)

- **Owner-confirmed live Safari acceptance:** Pending (Private Browsing `localStorage` fallback, `audio/mp4` mic recording, `pointercapture` Showcase drag).
- **Live Mode B activation & post-deploy check:** Pending owner approval after CP47-R push/redeploy (public offline preview at `https://viveka-ai-lyart.vercel.app` and demo film on Google Drive are already published).
- **Native-speaker localization review:** Pending for draft Tamil, Hindi, and Kannada UI copy and story captions.
- **Empirical held-out benchmark evaluation:** Pending (`APPROVED_PLAN_SHA256 = None`, `0/11` certified languages).
- **Human usability protocol:** `NOT_EXECUTED` (`docs/CP34-HUMAN-USABILITY.md`).
