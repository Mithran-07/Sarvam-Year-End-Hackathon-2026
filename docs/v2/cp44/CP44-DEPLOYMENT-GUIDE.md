# CP44 — Deployment Guide (Mode A & Mode B)

> **Status:** `PREPARED_NOT_EXECUTED` — Do **not** deploy, push, or enable billing until the owner explicitly approves CP44-J.

## 1. Prerequisites (Owner Actions Only)

1. Confirm the exact release commit on `release/cp44-public-deploy` (built from `851e8b8`).
2. Approve pushing `release/cp44-public-deploy` (or a dedicated release tag) to `github.com/Mithran-07/Sarvam-Year-End-Hackathon-2026`.
3. Create/sign into Render (primary) or Railway (fallback). Do **not** attach any secret keys for Mode A.

## 2. Mode A — Public Keyless Offline Deployment ($0/mo)

1. In Render Dashboard → **New → Blueprint** (or **New → Web Service → Docker** pointing to the approved branch/commit).
2. `render.yaml` deploys `./Dockerfile` on `plan: free` with:
   - `VIVEKA_DEPLOY_MODE=offline`
   - `CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1`
   - `CONFORMAINDIC_SERVE_STATIC=1`
   - `CONFORMAINDIC_ADAPTER_HOST=0.0.0.0`
   - `CONFORMAINDIC_ENABLE_HSTS=1`
   - Health check path: `/healthz`
3. Proposed URL format: `https://viveka-ai-v2.onrender.com` (exact subdomain assigned by Render).
4. Verify immediately after deploy:
   - `GET /healthz` → `200 {"ok": true, "service": "viveka-ai"}`
   - `GET /readyz` → `200 {"ok": true, "mode": "OFFLINE_FIXTURE_MODE", "live_ready": false}`
   - `GET /api/v2/live/capabilities` → `"live_mode_enabled": false`, `"reason": "OFFLINE_ADAPTER_ONLY"`
   - `POST /api/v2/live/playground/analyze` → `503 LIVE_MODE_DISABLED`
   - Direct navigation & refresh work on all 10 routes (`/`, `/playground`, `/stories`, `/stories/transfer`, `/lab`, `/showcase`, `/voice`, `/languages`, `/research`, `/demo`).

## 3. Mode B — Authorized Judge Live Access (~$7.25/mo on Render Starter)

**Only after explicit owner approval of CP44-J AND the judge allowance manifest:**

1. Upgrade Render service from `free` to **`starter`** (`$7/mo`, single instance only — **do not autoscale** beyond 1 instance).
2. Attach a **1 GB Persistent Disk** (`~$0.25/mo`) mounted at **`/var/lib/viveka`** (note: Render may mount new persistent disks owned by `root`, and recommends paths under `WORKDIR` such as `/app/data` — verify UID `10001` write access on first Mode B boot; `production_entrypoint.py` fails closed if unwritable, and a root-chown + privilege-drop init step would be needed if root-owned).
3. Generate a fresh, strong judge access code locally (never reuse the owner code):
   ```bash
   python3 -c "import secrets; print(secrets.token_urlsafe(32))"
   ```
   Store only in a password manager and deliver privately to judges — **never** in Git, README, URL query strings, screenshots, or logs.
4. Set environment variables in Render Dashboard (use **Secret** fields for keys/tokens; see `.env.production.example`):
   - `VIVEKA_DEPLOY_MODE=live`
   - `CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=0`
   - `CONFORMAINDIC_LIVE_MODE=1`
   - `CONFORMAINDIC_ALLOW_REMOTE_LIVE=1`
   - `LIVE_REQUIRE_ORIGIN=1`
   - `LIVE_ENFORCE_STRICT_MEDIA=1`
   - `CONFORMAINDIC_CORS_ORIGINS=https://<exact-public-render-domain>`
   - `LIVE_SESSION_LEDGER_PATH=/var/lib/viveka/cp44_judge_ledger.jsonl`
   - `LIVE_EXPIRES_AT_UTC=<approved ISO-8601 UTC timestamp>`
   - `LIVE_GLOBAL_MAX_EST_INR=<approved INR cap>`
   - `LIVE_SESSION_MAX_PRISM_CALLS=<approved>`
   - `LIVE_SESSION_MAX_105B_CALLS=<approved>`
   - `LIVE_SESSION_MAX_DOC_AI_CALLS=<approved>`
   - `LIVE_SESSION_MAX_STT_CALLS=<approved>`
   - `LIVE_SESSION_MAX_TTS_CALLS=<approved>`
   - `LIVE_RATE_LIMIT_PER_MIN=12`
   - `LIVE_MAX_CONCURRENT_REQUESTS=1`
   - **Secret:** `SARVAM_API_KEY` (owner enters manually in Render UI)
   - **Secret:** `LIVE_ACCESS_TOKEN` (generated judge access code above)
5. Trigger deploy and verify (zero paid calls):
   - `GET /readyz` → `200 {"mode": "LIVE_CAPABLE", "live_ready": true, "auth_required": true, "durable_ledger_configured": true}`
   - Unauthenticated `POST /api/v2/live/playground/analyze` with exact HTTPS `Origin` → `401 UNAUTHORIZED`
   - Wrong-origin `POST /api/v2/live/playground/analyze` → `403 ORIGIN_DENIED`
   - Confirm zero secrets appear in `/readyz`, `/api/v2/live/capabilities`, browser bundle, or Render logs.

## 4. Fallback Deployment (Railway)

Use the identical `./Dockerfile`, attach a persistent volume at `/var/lib/viveka`, generate HTTPS domain, and apply the exact same environment variables above. Note Railway's 5-minute idle HTTP timeout vs Render's 100-minute timeout.

## 5. Local Docker Build Check (When Docker Desktop Daemon Is Started)

```bash
docker build -t viveka-ai-v2:cp44 .
docker run --rm -p 127.0.0.1:18787:8787 viveka-ai-v2:cp44
```
*Note: Docker Desktop daemon was not running in this environment during CP44 preparation, so container build execution remains unverified until started.*
