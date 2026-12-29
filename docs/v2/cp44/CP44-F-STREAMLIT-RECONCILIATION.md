# CP44-F — Existing Streamlit Deployment Reconciliation

- **Inspection Date:** December 29, 2026
- **Status:** **`COMPLETE_READ_ONLY_ASSESSMENT`** (zero deployments deleted, zero URLs changed, zero pushes, zero hosting settings modified)
- **Existing Deployment:** `https://conformaindic.streamlit.app`
- **Connected Branch (inferred from repo & live UI):** `origin/main` (`7aa5192`, `cp35-product-integrations`, running `streamlit_app.py` — strict keyless offline fixture-only demo)
- **Legacy Repo Branding Status:** Officially renamed **ConformaIndic → Viveka AI** (`Intelligence with judgment.`)

---

## 1. Live Public Inspection Results

1. **`https://conformaindic.streamlit.app` — LIVE (`HTTP 200 OK`)**
   - Title: `ConformaIndic — Clarity in every language · Streamlit`
   - Renders old CP35 Streamlit UI (`"Offline fixture demo · No external actions"`, `"How ConformaIndic works"`, `"Stop confident AI mistakes before they become real-world actions."`).
   - Exact branch/app settings inside `share.streamlit.io` remain owner-authenticated (cannot be modified or inspected from outside).

2. **`https://viveka-ai.streamlit.app` — `HTTP 404` (publicly)**
   - Redirects to `https://share.streamlit.io/errors/not_found` (`"You do not have access to this app or it does not exist"`).
   - **Availability caveat:** No *public* app exists there, **but a private app could still hold that subdomain**. Exact availability can only be confirmed by entering `viveka-ai` inside `share.streamlit.io → Settings → General → App URL` while signed in.

---

## 2. Subdomain Rename Behavior & Backward Compatibility

- **Can `conformaindic.streamlit.app` be renamed to `viveka-ai.streamlit.app`?**
  - Technically yes (`Settings → General → App URL`, 6–63 chars), **HOWEVER** official Streamlit Community Cloud documentation confirms **no automatic HTTP redirect is created from the old subdomain**.
  - **Risk:** Renaming immediately breaks every previously shared hackathon link to `https://conformaindic.streamlit.app` with **`404`**.
- **Recommended zero-cost strategy (preserves all links):**
  1. **Keep `https://conformaindic.streamlit.app` unchanged** until the new Viveka AI V2 public HTTPS URL (e.g., Render Free Mode A `$0/mo` or Starter Mode B `~$7.25/mo`) is live and verified.
  2. Once approved and live, point `conformaindic.streamlit.app` to the lightweight branded transition page staged at [`docs/v2/cp44/streamlit_transition_app.py`](streamlit_transition_app.py) with `VIVEKA_PUBLIC_URL=https://<new-viveka-v2-url>` so legacy links land gracefully on Viveka AI branding with a one-click launch button to V2.
  3. *(Optional, $0)* If desired, deploy a *separate* second free Streamlit Community Cloud app claiming `viveka-ai.streamlit.app` (using the same transition page) rather than renaming `conformaindic.streamlit.app`.

---

## 3. Can Streamlit Community Cloud Host Viveka AI V2 Directly?

**No — incompatible without a major architectural rewrite.**

| Requirement | Viveka AI V2 (`e529fd7`) | Streamlit Community Cloud |
| --- | --- | --- |
| UI Runtime | React 19 + Vite + TypeScript SPA (`frontend/dist`) | `streamlit run <script>.py` (Tornado/WebSocket) |
| Backend Routes | Custom Python `ThreadingHTTPServer` (`/api/v2/*`, `/healthz`, `/readyz`) | Not supported |
| Binary Uploads & Pre-Body Auth | Multipart/base64 doc/audio uploads + pre-body `Bearer` check | Not supported |
| Security Headers | Custom `HSTS`, `CSP`, `X-Frame-Options`, `CORS` origin checks | Not configurable |
| Persistent Budget Ledger | `fcntl.flock` durable JSONL file (`/var/lib/viveka`) | Ephemeral filesystem (unsafe for paid API caps) |
| Custom Domain / Redirects | Render/Railway native TLS & custom domains | `*.streamlit.app` only; no native old-URL redirects |

**Conclusion:** Do **not** rewrite Viveka AI V2 into Streamlit. Keep Streamlit solely as a **$0 backward-compatible transition landing page** (`streamlit_transition_app.py`) once the real Viveka AI V2 HTTPS host is live.

---

## 4. Inventory of Outdated `ConformaIndic` Branding & Links Requiring Updates

- **Live `origin/main` (`7aa5192`) — public GitHub & Streamlit:**
  - `README.md` — title `# ConformaIndic`, badge/links pointing to `https://conformaindic.streamlit.app`, tagline still using old wording.
  - `PRODUCT-EVIDENCE.md` — `# ConformaIndic — Product Integration Evidence`, public URL pointing to `https://conformaindic.streamlit.app`, video filename `ConformaIndic-7Product-Demo.mp4`.
  - `streamlit_app.py` / `src/conformaindic/app.py` — live Streamlit UI title, headers, and copy say `ConformaIndic` (keep `src/conformaindic/` Python package import name intact to avoid breaking tests/worker digests!).
- **CP45 release docs worktree (`docs/cp45-final-github-release` @ `8915f8e`):**
  - `README.md:17` — links `https://conformaindic.streamlit.app` as "Legacy Offline Baseline" (update once new V2 HTTPS URL is live).
  - `PRODUCT-EVIDENCE.md:1,3,6` — still titled `# ConformaIndic` and references `https://conformaindic.streamlit.app`.
  - `docs/CP25-*`, `docs/CP33-*`, `docs/CP34-*`, `docs/CP35-*` — historical checkpoint records (keep immutable as historical records, add note or supersede via top-level README rather than rewriting history).
- **CP44 docs (`release/cp44-public-deploy`):**
  - Correctly marks `https://conformaindic.streamlit.app` as legacy (`CP44-RELEASE-BASELINE.md`, `CP44-PUBLIC-VERIFICATION.md`, `CP44-FINAL-REPORT.md`).
- **External hackathon surfaces (owner check required):**
  - Sarvam Hackathon submission form, Devfolio/portal project URL, LinkedIn/X posts, and Google Drive video description — update primary URL to the new Viveka AI V2 HTTPS endpoint once deployed (while keeping `conformaindic.streamlit.app` alive as the branded transition page!).
