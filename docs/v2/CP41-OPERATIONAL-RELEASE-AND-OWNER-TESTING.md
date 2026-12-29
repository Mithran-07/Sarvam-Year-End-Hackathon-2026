# CP41 — Operational Release & Owner Safari Testing Package

> **Status:** `READY_FOR_OWNER_SAFARI_TESTING_APPROVAL`
> **Zero unauthorized calls dispatched.** All exhausted one-time verification ledgers remain preserved untouched.

## 1. Separated Budget Ledgers (Never Reset)

| Ledger File | Purpose | Status |
|---|---|---|
| `<private-state-dir>/cp40_live_ledger.jsonl` | Historical pre-send blocked check (`2` entries, `0` HTTP sent) | Frozen / Preserved |
| `<private-state-dir>/cp40_live_ledger_run2.jsonl` | One-time CP40-L verification (`8/8` HTTP `200`) | Exhausted / Frozen |
| `<private-state-dir>/cp41p_live_ledger.jsonl` | One-time CP41-P 5-product verification (`11/11` ops HTTP `200`, `₹2.124` reserved) | Exhausted / Frozen |
| `<private-state-dir>/cp41_owner_safari_ledger.jsonl` | **Dedicated owner personal Safari testing** | Pending owner approval (`0` used) |
| `/var/lib/viveka/judge_live_ledger.jsonl` (deployment) | **Dedicated judge access budget on public host** | Pending deployment approval |

## 2. Owner Safari Testing Approval Request

| Product | Model | Approved Cap | Est. Reserve (INR) |
|---|---|---:|---:|
| Sarvam Prism | `sarvam-prism` | `10` calls | ₹0.50 |
| Sarvam 105B | `sarvam-105b` | `10` calls | ₹0.50 |
| Document AI | `sarvam-vision-v1` | `3` jobs (≤ 24 HTTP polls) | ₹3.00 |
| Saaras STT | `saaras:v4` | `3` clips (≤ 30s each) | ₹0.75 |
| Bulbul TTS | `bulbul:v4-flash` | `3` replies (≤ 250 chars) | ₹3.60 |
| **Total** | **5 Products** | **`LIVE_GLOBAL_MAX_EST_INR=10.00`** | **Est. ≤ ₹10.00 (existing wallet only, 0 retries)** |

- **One-command persistent local launcher (zero secrets stored):** `scripts/launch_owner_live.sh`
- **Owner URL once approved & launched:** **`http://127.0.0.1:8795/playground`** (and `/voice`)
- **Offline fallback always active:** **`http://127.0.0.1:8790/playground`**

## 3. Public Judge Deployment Target

- **Recommended Mode B (Secure Live + Offline Fallback):** Containerized `python3 -B -m conformaindic.live_server` behind HTTPS reverse proxy (TLS required for Safari/Chrome `MediaRecorder` microphone access).
  - Required env: `CONFORMAINDIC_LIVE_MODE=1`, `CONFORMAINDIC_SERVE_STATIC=1`, `CONFORMAINDIC_ADAPTER_HOST=0.0.0.0`, `SARVAM_API_KEY` (secret manager), `LIVE_ACCESS_TOKEN` (private judge access code), `LIVE_GLOBAL_MAX_EST_INR=<approved cap>`, persistent volume mounted for `LIVE_SESSION_LEDGER_PATH`.
  - Pre-body auth rejects missing/invalid judge tokens (`401`/`429`) before buffering 14 MB uploads; per-IP auth failure throttling + concurrency semaphore + `fcntl.flock` durable ledger protect wallet credits across restarts/refreshes.
- **Alternative Mode A (Zero-cost public link):** `python3 -B -m conformaindic.web_adapter` (`CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1`, keyless).

## 4. Remaining Blockers Before Public Release

1. Owner approval for the Safari testing budget above (`10/10/3/3/3`, `₹10.00` cap) + refreshed dashboard balance.
2. Personal Safari check covering Playground arbitrary text, PDF/image Document AI, Voice mic recording (`audio/mp4`), and UI locale persistence in Private Browsing.
3. Hosting target selection, TLS domain, secret injection, persistent ledger volume, and private `LIVE_ACCESS_TOKEN` distribution for judges.
4. No GitHub push, deployment, purchase, or top-up authorized yet.
