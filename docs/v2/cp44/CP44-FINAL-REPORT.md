# CP44 — Final Report & Mandatory Deployment Approval Package (CP44-J)

> **Checkpoint Status:** **`BLOCKED_PENDING_OWNER_APPROVAL`** (stopped cleanly at **CP44-J Mandatory Deployment Approval Gate**)
> **Live Sarvam API calls executed in CP44:** **`0`**
> **Public resources created / billing activated / GitHub pushes:** **`0`**
> **Legacy Streamlit URL (`conformaindic.streamlit.app`):** Outdated — **not** Viveka AI V2.

## 1. Scientific Integrity Disclosures Preserved

- Live predictions remain **uncertified** (`is_certified: false`, `REVIEW` preserved).
- Empirical calibration is **unavailable**; measured empirical coverage is **not established**.
- Stories are **synthetic scenarios**; Reliability Lab demonstrations are **illustrative**.
- Conformal prediction illustrations are **not guarantees**.
- **No external actions** are executed (`can_execute_external_action = False`, `APPROVED_PLAN_SHA256 = None`, `HARD_MAX_CALLS = 48`).
- Human confirmation does **not** establish model correctness or promote `REVIEW` to `ACCEPT`.
- Voice integration is **not independently verified on the public HTTPS host yet** (public host not deployed).

## 2. CP44-J Approval Package (12 Required Items)

1. **Exact release commit:** Branch `release/cp44-public-deploy` in `<isolated-worktree>`, based directly on exact running revision **`851e8b8f8ee013ea43f69896af68fceab0e577d1`** (`cp42-operational`, now fetched into primary repo). *Final commit SHA recorded in completion report.*
2. **Recommended hosting provider:** **Render** (Primary — Docker Blueprint `render.yaml`); **Railway** (Fallback — identical `Dockerfile`).
3. **Hosting cost & plan limitations:**
   - **Mode A (offline only):** Render **Free tier ($0/mo)** — 512 MB RAM, sleeps after 15 min idle (~1 min cold start), ephemeral filesystem.
   - **Mode B (authorized live judge access):** Render **Starter ($7/mo) + 1 GB Persistent Disk (~$0.25/mo)** = **~$7.25/mo** (pro-rated while running). Up to 100-min HTTP timeout (fits DocAI worst case). Free tier **must not** be used for paid Mode B.
4. **Proposed public URL format:** `https://viveka-ai-v2.onrender.com` (exact subdomain assigned on Render creation).
5. **Required owner actions:** Approve push of release branch to GitHub; sign in to Render; approve Mode A ($0) and/or Mode B (~$7.25/mo + Sarvam wallet exposure); enter secrets in Render UI; distribute judge access code privately; approve separate 5-call post-deploy live smoke test.
6. **Secret configuration requirements:** `SARVAM_API_KEY` and freshly generated `LIVE_ACCESS_TOKEN` (≥ 16 chars, 32-byte URL-safe recommended) entered solely in Render Secret Environment Variables (never Git, URLs, frontend, or screenshots). See `.env.production.example`.
7. **Proposed judge allowance manifest (`CP44-JUDGE-ACCESS-MANIFEST.md`):**
   - `20` Prism · `20` 105B · `5` DocAI jobs (≤ 2 pages, ≤ 6 polls) · `5` Saaras clips (≤ 30s) · `5` Bulbul replies (≤ 250 chars) · max `90` HTTP attempts · `0` retries · concurrency `1` · rate limit `12/min` · expiry `2027-01-05T18:29:59Z` (7 days post-Dec 30 deadline; exact organizer judging end timestamp is `UNKNOWN`).
   - *Conservative alternative:* `10/10/2/2/2`, `₹8.00` cap, same 7-day window.
8. **Estimated maximum financial exposure:** **`₹15.00` estimated pre-send reservation cap** on existing Sarvam wallet (or `₹8.00` conservative option) + **~$7.25/mo** Render Starter/disk if Mode B is approved (**$0** for Mode A). Actual provider billing may differ from estimates.
9. **Local production test results:**
   - Full Python pytest suite (single clean run from `<isolated-worktree>` with `pdfdeps:src` on `PYTHONPATH`): **`1225 passed, 7 skipped in 68.31s`** (includes all CP44 regression tests covering the `_ENV_GUARD_LOCK` Mode B race fix, `403 AUTHORIZATION_EXPIRED` across all 4 products + 105B advisory note, fail-closed `/readyz` on missing `CONFORMAINDIC_STATIC_DIR`, and `production_entrypoint.py` CORS/PORT/quota/symlink guards).
   - Frontend: `npm run test:unit` **`11/11` PASS**; all 5 `frontend/dist/` SHA-256 hashes verified unchanged (`tsc --noEmit` & `vite build` not re-run in review pass because `node_modules` is absent and no frontend files changed).
   - `production_entrypoint.py` smoke checks: Mode A without manual `PYTHONPATH` (`:18891`), Mode A missing-dist `/readyz` `503` (`:18892`), Mode B valid-CORS dummy-key (`:18893`), and isolated Dockerfile-layout simulation (`src/`, `frontend/dist`, `production_entrypoint.py`, `THIRD_PARTY_NOTICES.md` only; `:18883`): **PASS**.
10. **Remaining security & operational risks:** Docker Desktop daemon stopped locally (`docker build` not yet executed); no cloud CLI pre-authenticated; behind PaaS proxy all failed-auth attempts share one `12/min` bucket (valid tokens unaffected); Render may mount newly attached persistent disks owned by `root` while `Dockerfile` runs as `USER 10001:10001` (verify on first Mode B boot — add root-chown + privilege-drop step if needed); Mode B live `POST` calls hold `_ENV_GUARD_LOCK` so concurrent public offline `/api/v2/*` calls serialize behind slow live jobs (static assets, `/healthz`, `/readyz`, and `GET /api/v2/live/capabilities` remain unlocked); tab refresh clears RAM-only judge access code; CP44-K/L public verification and post-deploy live smoke test unexecuted pending approval.
11. **Rollback procedure:** Documented in `CP44-ROLLBACK-GUIDE.md` (flip `VIVEKA_DEPLOY_MODE=offline` + remove secrets + redeploy; retain `/var/lib/viveka/cp44_judge_ledger.jsonl`).
12. **Exact actions requiring explicit owner approval before proceeding:**
    1. Start Docker Desktop & run local `docker build` / container smoke check (optional local step).
    2. Push `release/cp44-public-deploy` to `origin` (`github.com/Mithran-07/Sarvam-Year-End-Hackathon-2026`).
    3. Create Render service for **Mode A ($0 Free tier)** *and/or* **Mode B (~$7.25/mo Starter + 1 GB disk)**.
    4. Activate billing (if Mode B or Railway fallback).
    5. Configure `SARVAM_API_KEY` + fresh `LIVE_ACCESS_TOKEN` and activate proposed judge allowance (`20/20/5/5/5`, `₹15.00`, expiry `2027-01-05T18:29:59Z`).
    6. Run minimal 5-product live smoke test (`~₹1.71` est.) against the public HTTPS endpoint.
    7. Proceed to CP45 GitHub release & CP46 hackathon submission (**not** authorized here).

## 3. Ready Inputs for CP45 / CP46 (Not Published)

- Release branch: `release/cp44-public-deploy` (built on exact running V2 revision `851e8b8`).
- Public offline deploy Blueprint: `render.yaml` + `Dockerfile`.
- Security, rollback, and judge onboarding docs: `docs/v2/cp44/CP44-*.md`.
