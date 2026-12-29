# CP44 — Hosting Selection & Decision

> **Checkpoint:** CP44-B (Hosting Selection)
> **Status:** `RECOMMENDATION_READY_PENDING_OWNER_APPROVAL` (no accounts, billing, or services created)

## 1. Local Tooling & Account Discovery

- **Installed CLIs:** `docker` (CLI `29.10.1`, Docker Desktop installed at `/Applications/Docker.app` but daemon **stopped**), `streamlit`, `python3` (`3.14.6`), `node` (`v24.22.1`), `npm`.
- **Missing CLIs:** `render`, `railway`, `gcloud`, `flyctl`, `vercel`, `gh`.
- **Implications:** No cloud hosting CLI is pre-authenticated locally. Deployment will proceed via GitHub-connected Docker Blueprint (after approved push) or host web dashboard once the owner signs in and approves.

## 2. Provider Comparison Matrix

| Criterion | **Render (Primary)** | **Railway (Fallback)** | **Google Cloud Run** | **Vercel alone / Streamlit Cloud** |
| --- | --- | --- | --- | --- |
| Single-origin React/Vite + Python | Yes (`Dockerfile`) | Yes (`Dockerfile`) | Yes (`Dockerfile`) | **No** (Vercel needs backend rewrite; Streamlit forces legacy app) |
| Public HTTPS | Automatic TLS | Automatic TLS | Automatic TLS | Automatic TLS |
| Free / Low-cost Mode A (offline) | **$0/mo Free tier** (512 MB RAM, 15 min spin-down, ~1 min cold start) | $5/mo Hobby base (includes $5 usage) | Generous Always-Free tier (2M req, 180k vCPU-s, 360k GiB-s), requires billing account | N/A |
| Persistent ledger storage (Mode B) | **Paid Starter ($7/mo) + Disk ($0.25/GB/mo)**; Free tier is **ephemeral** | **Hobby ($5/mo incl. $5 credit) + Volume (up to 5 GB)** | Stateless; requires GCS FUSE mount / external DB (higher complexity & flock caveats) | Ephemeral |
| Request timeout (DocAI ≤ ~372s worst case) | **Up to 100 minutes** (platform limit) | **60s HTTP/1.1 idle; 5 min no-transfer / 15 min active streaming** (upload ≤ 5 min) | Default 5 min (300s), configurable up to 60 min | Too short / unsuitable |
| Setup complexity | **Lowest** (`render.yaml` Blueprint already staged) | Low (`Dockerfile` deploy, manual volume mount) | Medium-High (billing + Artifact Registry + IAM + GCS/DB) | High / architectural rewrite |
| Dependency on owner's MacBook | None | None | None | None |

*Note: Pricing and limits verified against public 2025/2026 platform documentation; confirm current checkout totals in the provider dashboard before enabling billing.*

## 3. Recommendation

- **Primary hosting option:** **Render (Docker Web Service via `render.yaml`)**
  - **For Mode A (zero-cost public offline link):** Render **Free tier ($0/mo)** — single-origin HTTPS, zero secrets, zero financial exposure, `render.yaml` already defaults safely to `VIVEKA_DEPLOY_MODE=offline`. Tradeoff: spins down after 15 min idle (~50–60s cold start).
  - **For Mode B (authorized judge live access):** Render **Starter ($7/mo) + 1 GB Persistent Disk (~$0.25/mo)** mounted at `/var/lib/viveka` (estimated **~$7.25/mo** pro-rated only while active). Supports `fcntl.flock` POSIX locking on a single instance (`numInstances: 1`), up to 100-minute HTTP timeout for Document AI polling, secret environment variables, and automatic TLS required by browser `MediaRecorder`.
  - **Hard rule:** **Do NOT activate paid Mode B on Render's Free tier** because the Free tier filesystem is ephemeral and would reset the budget ledger on restart/spin-down.
- **Fallback hosting option:** **Railway (Hobby plan, $5/mo incl. $5 usage + Persistent Volume)** using the identical `Dockerfile`. Tradeoff: no $0 free tier for offline mode, and idle request timeout is 5 min (tight if Document AI hits maximum worst-case polling, though typical jobs finish in <20s).
- **Why not Google Cloud Run / Vercel / Streamlit:** Cloud Run requires billing activation plus non-trivial GCS FUSE / database refactoring because `fcntl.flock` across container instances is unsafe on GCS FUSE. Vercel alone cannot run this stateful Python `ThreadingHTTPServer` + `fcntl.flock` architecture without rewriting the backend. Streamlit Cloud serves only the older `streamlit_app.py`, not Viveka AI V2.

## 4. Operational Limitations to Disclose

1. Render Free tier sleeps after 15 min inactivity (~1 min wake-up).
2. Single-process `ThreadingHTTPServer` suits low-concurrency hackathon judging (`max_concurrent_requests=1` or `2`); it is not tuned for high-throughput production traffic.
3. Render may mount newly attached persistent disks owned by `root` (UID `0`) while this `Dockerfile` runs as `USER 10001:10001`, and Render recommends mount paths under `WORKDIR` (e.g., `/app/data`) rather than disallowed system paths (`/`, `/opt`, `/home`, `/etc`). Verify disk write permissions on first Mode B boot (`production_entrypoint.py` fails closed if unwritable); if root-owned, add a verified root-chown + privilege-drop step before enabling Mode B.
4. In Mode B, live `POST` calls hold `_ENV_GUARD_LOCK` to prevent concurrent offline `/api/*` calls from triggering `web_adapter._strip_live_env()` mid-flight; public offline `/api/v2/*` calls serialize behind an in-flight live `POST` (static pages, `/healthz`, `/readyz`, and `GET /api/v2/live/capabilities` remain unlocked).
5. Mode B requires the owner to manually enter `SARVAM_API_KEY` and `LIVE_ACCESS_TOKEN` in Render's secret UI; no credentials are committed to Git.
