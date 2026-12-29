# CP44 — Judge Access & Allowance Manifest (PROPOSAL ONLY)

> **Status:** `PROPOSAL_NOT_ACTIVATED` — Do **not** activate, generate judge secrets for deployment, or make live Sarvam calls without explicit owner approval.

## 1. Two Clearly Distinguished Access Modes

- **Mode A — Public Exploration (Keyless, Zero Cost):** Any visitor can open the public HTTPS URL with no Sarvam key or judge code and explore `/`, `/playground` (synthetic & offline fixtures), `/stories`, `/stories/transfer` (synthetic), `/lab` (illustrative), `/showcase`, `/voice` (scripted offline preview), `/languages`, `/research`, and `/demo`. Zero paid Sarvam API calls occur.
- **Mode B — Authorized Live Judge Access (Bounded Session):**
  1. Judge opens the public HTTPS URL → `/playground` or `/voice`.
  2. Judge enters the privately delivered judge access code (kept in RAM across `/playground` ↔ `/voice` navigation; never stored in `localStorage`, `sessionStorage`, URLs, or public docs).
  3. Server validates `Authorization: Bearer <code>` before buffering uploads, checks expiry + per-product quota + global INR reservation cap under `fcntl.flock(LOCK_EX)`, and requires explicit live/audio/document consent checkboxes.
  4. When quotas or window expire, UI shows accurate status (`Call limit reached` / `Estimated spending limit reached` / `Live authorization expired`) and offline exploration remains usable.

## 2. Official Judging Window Status

- **Official submission deadline (verified via `sarvam.ai`):** **December 30, 2026, 12:00 AM IST** (build window Dec 25 – Dec 30, 2026).
- **Exact post-submission judge review end date/time:** **`UNKNOWN`** (winners announced on Discord/email after full judge review; no exact closing timestamp published).
- **Why the prior 2-hour proposal (`judge-only.patch`: `5/5/1/1/1`, `₹5`, `2H`) is NOT sufficient:** Judges typically review submissions asynchronously over several days after the deadline. A 2-hour window would likely expire before judges open the link.

## 3. Proposed Shared Judge Allowance Manifest (7-Day Window Option)

| Field | Proposed Value | Basis / Note |
| --- | --- | --- |
| Maximum Prism requests (`sarvam-prism`) | **`20`** | Est. reserve `₹0.05`/call → **`₹1.00`** |
| Maximum 105B requests (`sarvam-105b`) | **`20`** | Est. reserve `₹0.05`/call → **`₹1.00`** |
| Maximum Document AI jobs (`sarvam-vision-v1`) | **`5` jobs** (≤ 2 pages, ≤ 6 polls each → ≤ `40` HTTP) | Est. reserve `₹1.00`/job → **`₹5.00`** |
| Maximum Saaras requests (`saaras:v4`) | **`5` clips** (≤ 30s each) | Est. reserve `₹0.25`/clip → **`₹1.25`** |
| Maximum Bulbul requests (`bulbul:v4-flash`) | **`5` replies** (≤ 250 chars each) | Est. reserve ≤ `₹0.50`/reply (script-length billed, `₹1.20` conservative cap key) → **`₹2.50`–`₹6.00`** |
| Maximum total HTTP attempts | **`90`** (`20 + 20 + 40 + 5 + 5`) | Strict upper bound; typical DocAI job uses ~3–4 HTTP |
| **Shared global estimated cap (`LIVE_GLOBAL_MAX_EST_INR`)** | **`₹15.00`** | **Pre-send reservation estimate only** — actual Sarvam wallet billing may differ and must be checked in dashboard |
| Expiration (`LIVE_EXPIRES_AT_UTC`) | **`2027-01-05T18:29:59Z`** (Jan 5, 2027 23:59:59 IST) | Covers ~7 days post-deadline; adjust if organizer posts exact review dates |
| Concurrent requests (`LIVE_MAX_CONCURRENT_REQUESTS`) | **`1`** | Prevents race bursts; single-process `ThreadingHTTPServer` |
| Rate limit (`LIVE_RATE_LIMIT_PER_MIN`) | **`12`/min** | Applies per client key and per-IP failed auth |
| Automatic retries | **`0`** | Pre-send reservation retained on timeout (`504`) |
| Ledger path (persistent disk only) | **`/var/lib/viveka/cp44_judge_ledger.jsonl`** | Separate from all historical ledgers (`cp40_*`, `cp41p_*`, `cp42-owner/*`) |

*Alternative conservative option (if owner prefers tighter exposure): `10/10/2/2/2`, `LIVE_GLOBAL_MAX_EST_INR=8.00`, same 7-day window.*

## 4. Historical Ledgers Preserved (Never Reset / Never Reused)

- `cp40_live_ledger.jsonl` (frozen blocked check, `2` entries)
- `cp40_live_ledger_run2.jsonl` (exhausted CP40-L `8/8`)
- `cp41p_live_ledger.jsonl` (exhausted CP41-P `11/11` ops)
- `cp42-owner/attempts.jsonl` (owner Safari testing: `7/10` Prism, `7/10` 105B, `1/3` Saaras, `1/3` Bulbul, `3/3` DocAI, `₹4.424` reserved of `₹10.00` as observed on `:8795`)

## 5. Revocation Procedure

1. Rotate or delete `LIVE_ACCESS_TOKEN` in Render Secret Environment Variables and redeploy (immediate invalidation — old code returns `401`).
2. To kill all live access instantly while keeping the public site up: set `VIVEKA_DEPLOY_MODE=offline`, `CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1`, remove `SARVAM_API_KEY` & `CONFORMAINDIC_LIVE_MODE`, and redeploy.
3. Preserve `/var/lib/viveka/cp44_judge_ledger.jsonl` for post-event billing reconciliation.
