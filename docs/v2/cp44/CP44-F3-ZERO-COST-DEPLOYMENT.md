# CP44-F3 — Zero-Cost Deployment Guide (Option 2: $0/mo)

> **Status:** `READY_FOR_OWNER_APPROVAL_GATE`
> **Mandatory Hosting Budget:** `$0/mo` (no paid plans, no credit cards, no billing activation, no automatic upgrades)
> **Public Baseline:** `ce1a5416227c17b0136b3d0546e0d0c5b7b5dfbe` + CP45 docs `8915f8ec9ae47df0156af2aadf3e437e6b5576a3`

---

## 1. Architecture Summary (Option 2 — Zero Cost)

| Layer | Provider (Plan) | Purpose | Persistence / Security |
| --- | --- | --- | --- |
| Frontend (React 19 + Vite SPA) | **Vercel Hobby** ($0) | Serves `frontend/dist` (~24.6 MB, bundled local WOFF2 fonts & images, zero external runtime assets) | Public offline exploration without auth; `frontend/vercel.json` enforces CSP, HSTS, `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy: no-referrer`, `Permissions-Policy: microphone=(self)` |
| Backend (Python Docker) | **Render Free** ($0) | Serves `/api/v2/*` offline routes, `/healthz`, `/readyz`, and opt-in `/api/v2/live/*` routes | Ephemeral filesystem (never stores live ledger on disk); `requirements-prod.txt` excludes `streamlit`, `altair`, and `pandas` for 512 MB RAM headroom |
| Durable Budget Ledger | **Upstash Redis Free** ($0) | Atomic single-key Lua `EVAL` counter & integer micro-INR (`1 INR = 1,000,000 micro-INR`) reservation | Zero automatic retries; fail-closed HTTP `503 LEDGER_UNAVAILABLE` on ambiguous network failures; zero silent fallback to ephemeral memory |

---

## 2. Verified Free-Tier Eligibility, Limits & Account Requirements

*Verify current dashboard terms before creating accounts (no credit card should ever be added).*

### Vercel Hobby ($0/mo)
- **Credit card:** Not required. Exceeding caps pauses the project rather than billing overages.
- **Eligibility caveat:** Strictly **non-commercial / personal use only** (zero revenue, payments, ads, or client billing). Confirm eligibility for this non-commercial hackathon prototype before deploying.
- **Limits:** 100 GB bandwidth/month, 1M edge requests/month, 100 deployments/day, 200 projects.
- **Note:** Only public `VITE_API_BASE_URL` is configured at build time — never place secrets in `VITE_*` variables.

### Render Free ($0/mo)
- **Credit card:** Not required for Free tier web services.
- **Compute:** 512 MB RAM, 0.1 CPU, 750 free instance-hours/month shared across the workspace (sufficient for one continuous web service).
- **Inactivity & cold start:** Spins down after **15 minutes** without inbound requests; next request cold-starts in ~**30–60 seconds**.
- **HTTP timeout:** Platform allows responses up to **100 minutes** (covers DocAI worst-case `<= 377s`).
- **Request body size:** No hard platform-level block on our `14 MB` JSON envelope limit (covers `10 MB` base64-encoded audio or 2-page PDF).
- **Filesystem:** Ephemeral — **never** use `LIVE_SESSION_LEDGER_PATH` in live mode on Render Free.

### Upstash Redis Free ($0/mo)
- **Credit card:** Not required on Free tier. Do **not** upgrade to PAYG or Fixed.
- **Limits:** 250 MB storage, 500,000 commands/month, 10 GB bandwidth/month, 10,000 ops/sec, 10 MB max request size, **1 free DB per account**.
- **Account requirement:** Create a **signed-up Upstash account**. Do **not** use the anonymous `/start-redis` instant sandbox (deleted after **3 days** unless claimed).
- **Inactivity policy:** Upstash sends warnings after **15 days** and **22 days** with no requests, and deletes/archives inactive free databases after **~30 days** (with a backup retained in the Console for restore). Send a harmless `/readyz` check periodically before judging windows to keep the database active.

---

## 3. Verified Backend vs Frontend Timeout Matrix

| Route | Backend Worst Case | Frontend Timeout (`frontend/src/lib/timeouts.ts`) | Margin |
| --- | --- | --- | --- |
| `POST /api/v2/live/document/extract` | `45s` submit + `6 × (2s sleep + 45s poll)` + `45s` results + `5s` Redis = **`377s`** | **`395s`** (`395_000 ms`) | `+18s` |
| `POST /api/v2/live/playground/analyze` (w/ 105B advisory) | `60s` Prism (`DEFAULT_TIMEOUT_SECONDS`) + `45s` 105B + `2 × 5s` Redis = **`115s`** | **`130s`** (`130_000 ms`) | `+15s` |
| `POST /api/v2/live/voice/transcribe` | `45s` Saaras + `5s` Redis = **`50s`** | **`65s`** (`65_000 ms`) | `+15s` |
| `POST /api/v2/live/voice/synthesize` | `45s` Bulbul + `5s` Redis = **`50s`** | **`65s`** (`65_000 ms`) | `+15s` |
| `GET /api/v2/live/capabilities` | Render Free cold start (~30–60s) + `5s` Redis | **`65s`** (`65_000 ms`) | Safe |
| `POST /api/v2/live/playground/clarify` | Local receipt only (<1s) | **`65s`** (`65_000 ms`) | Safe |
| Offline `/api/v2/*` (remote `VITE_API_BASE_URL` set) | Render Free cold start (~30–60s) | **`60s`** (`60_000 ms`) | Safe |
| Offline `/api/v2/*` (same-origin local) | Local Python adapter (<1s) | **`15s`** (`15_000 ms`) | Safe |

*Socket note:* `LiveHandler.timeout = 60` and `web_adapter` handler `timeout = 60` bound per-socket read/write stalls; they do not terminate long-running outbound `httpx` requests to Sarvam or Upstash.

---

## 4. Exact Owner Setup Instructions (Execute Only After Approval)

### Step A — Push Approved Final Release Branch (Gate 1)
1. Review the final integrated branch SHA and confirm no secrets or unapproved files are staged.
2. Push the approved release branch (do not force-push; preserve `origin/main` history).

### Step B — Provision Upstash Redis Free ($0, No Card)
1. Sign up at `https://console.upstash.com` using GitHub/email (skip any credit card prompt).
2. Create **1** Free Redis database (choose the region closest to your Render region, e.g., Singapore or Oregon).
3. Copy **only** into your private password manager (never commit to Git):
   - `UPSTASH_REDIS_REST_URL` (exact `https://<db>.upstash.io`, no trailing path/query)
   - `UPSTASH_REDIS_REST_TOKEN` (secret token)
4. Verify billing stays on **Free** with no payment method attached.

### Step C — Deploy Render Free Backend in Mode A First ($0, No Card)
1. Sign up at `https://dashboard.render.com` and connect the GitHub repository.
2. Select **New → Blueprint** using `render.yaml` on the approved branch (confirm plan shows **`Free — $0/month`**; **do not** attach a disk or add a card).
3. Leave `VIVEKA_DEPLOY_MODE=offline` and `CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1` for initial verification.
4. Record the assigned Render URL: `https://<your-render-service>.onrender.com`.
5. Smoke test `GET https://<your-render-service>.onrender.com/healthz` and `/readyz` (expect HTTP `200`, `live_ready: false`).

### Step D — Deploy Vercel Hobby Frontend ($0, No Card)
1. Sign up at `https://vercel.com` on the **Hobby** plan (skip any credit card prompt).
2. Import the GitHub repository; set **Root Directory** to `frontend`.
3. Confirm Vercel detects `frontend/vercel.json` (`npm ci`, `npm run build`, output `dist`).
4. Add one **public** build-time Environment Variable (NO secrets):
   - `VITE_API_BASE_URL=https://<your-render-service>.onrender.com`
5. Deploy and record the exact production URL: `https://<your-vercel-app>.vercel.app`.
6. *(Optional tightening)* Replace `https://*.onrender.com` in `frontend/vercel.json`'s `Content-Security-Policy` `connect-src` directive with the exact `https://<your-render-service>.onrender.com` origin and redeploy. (Unhashed `/assets/images/*`, `/assets/icons/*`, and `/assets/licenses/*` use `max-age=86400`, not `immutable`.)

### Step E — Enable Exact-Origin CORS for Mode A (Offline Public Access)
1. In Render → **Environment**, add:
   - `CONFORMAINDIC_CORS_ORIGINS=https://<your-vercel-app>.vercel.app`
2. Trigger a manual redeploy of Render Free and verify in a browser incognito window that all offline routes (`/`, `/playground`, `/stories`, `/stories/transfer`, `/lab`, `/showcase`, `/voice`, `/languages`, `/research`, `/demo`) load with zero auth, zero console errors, and working `/api/v2/*` offline interactions.

### Step F — Optional Mode B: Authorized Judge Live Access ($0, ONLY After Separate Approval)
1. Generate a fresh random `LIVE_ACCESS_TOKEN` (`>= 24` chars, e.g., `openssl rand -base64 24`).
2. Confirm explicit owner approval of `LIVE_GLOBAL_MAX_EST_INR`, `LIVE_EXPIRES_AT_UTC`, and per-product call caps.
3. In Render → **Environment**, update:
   - `VIVEKA_DEPLOY_MODE=live`
   - `CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=0`
   - `CONFORMAINDIC_LIVE_MODE=1`
   - `CONFORMAINDIC_ALLOW_REMOTE_LIVE=1`
   - `LIVE_REQUIRE_ORIGIN=1`
   - `LIVE_ALLOW_CROSS_ORIGIN_HTTPS=1`
   - `LIVE_ENFORCE_STRICT_MEDIA=1`
   - `CONFORMAINDIC_CORS_ORIGINS=https://<your-vercel-app>.vercel.app`
   - `UPSTASH_REDIS_LEDGER_KEY=viveka:cp44:judge_ledger`
   - `LIVE_EXPIRES_AT_UTC=<approved ISO-8601 UTC>`
   - `LIVE_GLOBAL_MAX_EST_INR=<approved INR cap>`
   - `LIVE_SESSION_MAX_PRISM_CALLS`, `LIVE_SESSION_MAX_105B_CALLS`, `LIVE_SESSION_MAX_DOC_AI_CALLS`, `LIVE_SESSION_MAX_STT_CALLS`, `LIVE_SESSION_MAX_TTS_CALLS`
   - `LIVE_RATE_LIMIT_PER_MIN=12`, `LIVE_MAX_CONCURRENT_REQUESTS=1`
4. Enter secrets **exclusively** in Render's **Secret Environment Variables** UI (never commit or paste in public chats):
   - `SARVAM_API_KEY`
   - `LIVE_ACCESS_TOKEN`
   - `UPSTASH_REDIS_REST_URL`
   - `UPSTASH_REDIS_REST_TOKEN`
5. Ensure `LIVE_SESSION_LEDGER_PATH` is **unset**.
6. Redeploy Render Free and verify `/readyz` returns HTTP `200`, `mode: "LIVE_CAPABLE"`, `durable_ledger_configured: true`, and zero credentials leaked.
7. Share `LIVE_ACCESS_TOKEN` with judges **strictly through a private authenticated channel**.

---

## 5. Legacy Streamlit Reconciliation

- Keep **`https://conformaindic.streamlit.app`** untouched until the Vercel + Render deployment passes end-to-end verification.
- Once verified and owner-approved, switch the Streamlit Community Cloud entrypoint to [`docs/v2/cp44/streamlit_transition_app.py`](streamlit_transition_app.py) with `VIVEKA_PUBLIC_URL=https://<your-vercel-app>.vercel.app` (zero API keys, zero live calls, preserves legacy hackathon links since Streamlit does not redirect renamed subdomains).

---

## 6. Deployment & Rollback Plan

- **Instant Live Kill-Switch (Mode B → Mode A):** In Render → Environment, set `VIVEKA_DEPLOY_MODE=offline` and `CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1`, remove `SARVAM_API_KEY` / `LIVE_ACCESS_TOKEN` / `UPSTASH_REDIS_REST_TOKEN`, and redeploy. Public offline exploration stays online immediately; Upstash counters remain preserved.
- **Credential Rotation:** Rotate `LIVE_ACCESS_TOKEN` (and/or `SARVAM_API_KEY` in the Sarvam dashboard) and redeploy Render if compromised. Keep the same `UPSTASH_REDIS_LEDGER_KEY` so spent budget counters never reset.
- **Frontend Rollback:** In Vercel → Deployments, promote the previous green deployment in one click.
- **Backend Rollback:** In Render → Events/Deploys, redeploy the previous known-good commit SHA (note: spent Upstash Redis counters survive rollbacks automatically).
- **Full Pause:** Suspend the Render web service or revert `conformaindic.streamlit.app` only if explicitly authorized by the owner.

---

## 7. Security & Scientific Guardrails Preserved

- Worker-pinned files (`prism_request.py`, `live_voice.py`, `live_dubbing_15s.py`, `content_studio_runner.py`) untouched.
- `APPROVED_PLAN_SHA256 = None`, `HARD_MAX_CALLS = 48`, `can_execute_external_action = False` unchanged.
- Live mode never retries ambiguous Upstash Redis reservations and never silently falls back to an ephemeral in-memory ledger.
- Live predictions remain uncertified, empirical validation remains pending, live calibration remains unavailable, and no autonomous external actions execute.
