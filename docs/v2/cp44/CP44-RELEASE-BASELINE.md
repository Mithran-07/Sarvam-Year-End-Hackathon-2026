# CP44 — Release Baseline Manifest

> **Checkpoint:** CP44-A (Source Recovery & Release Baseline)
> **Status:** `READY_FOR_OWNER_DEPLOYMENT_APPROVAL` (zero public resources created, zero live calls made)
> **Developer / Team:** Mithran A · ProDevs · **Product:** Viveka AI (*"Intelligence with judgment."*)

## 1. Authoritative Source Discovery

Independent inspection of Git branches, worktrees, running PIDs, and served assets established that the running local application on `http://127.0.0.1:8795` is **newer** than both `main` and `feature/viveka-ai-v2-frontend`:

| Reference | Revision | Location | Role |
| --- | --- | --- | --- |
| Primary `main` | `f450442` | Primary repository | Frozen private baseline (preserved untouched) |
| `feature/viveka-ai-v2-frontend` | `b816ec1` | `<isolated-worktree>` | Prior V2 worktree (`index-BndxFDcs.js`, older bundle) |
| `cp42-operational` | **`851e8b8f8ee013ea43f69896af68fceab0e577d1`** | `<isolated-worktree>/candidate` (now also fetched into primary repo) | **Exact running revision on `127.0.0.1:8795`** (`index-CVnS4VMe.js`) |
| `release/cp44-public-deploy` | CP44 commit based on `851e8b8` | `<isolated-worktree>` | Isolated CP44 deployment packaging & hardening branch |

- **Ancestry confirmed:** `851e8b8` has exact parent `b816ec1` (`12 files changed, +443/-122`).
- **Running processes preserved untouched:**
  - `127.0.0.1:8790` (PID `79701`): `conformaindic.web_adapter` (offline adapter).
  - `127.0.0.1:8795` (PID `93287`): `conformaindic.operational activate --approval "APPROVE OWNER 10/10/3/3/3 INR10 4H"` serving `index-CVnS4VMe.js`.
- **Legacy Streamlit app:** `https://conformaindic.streamlit.app` is the older Streamlit UI (`streamlit_app.py`), **not** Viveka AI V2.
- **CP43 film production assets:** Untracked in primary repository under `Viveka AI Film/CP43-Final-Production/` — untouched and excluded from Docker build context via `.dockerignore`.
- **Private state preserved untouched:** Historical ledgers and private key live under `<private-state-dir>/` (`cp40_live_ledger.jsonl`, `cp40_live_ledger_run2.jsonl`, `cp41p_live_ledger.jsonl`, `cp42-owner/attempts.jsonl`). Live `/api/v2/live/capabilities` on `:8795` reported owner usage `prism: 7/10`, `sarvam_105b: 7/10`, `saaras: 1/3`, `bulbul: 1/3`, `doc_ai: 3/3` (`global_est_inr_reserved: 4.424` of `10.0`).

## 2. Frontend Routes Verified (`frontend/src/App.tsx`)

`/`, `/playground`, `/stories`, `/stories/transfer`, `/lab`, `/showcase`, `/voice`, `/languages`, `/research`, `/demo` (all 10 routes use `pushState` SPA routing; direct navigation and refresh require backend `index.html` fallback).

## 3. Production Build Artifacts (CP44 Isolated Build)

| File | SHA-256 |
| --- | --- |
| `frontend/dist/index.html` | `da036f6416900bcba16e93222a50a850f321743b5aaa72c0f2626b74bb67f7fa` |
| `frontend/dist/assets/index-JTAJH866.js` | `cbf27242ed946aaa673886195ae008c5019eee8bc36db4b4a2191d0d503f1c11` |
| `frontend/dist/assets/index-urIhvhak.css` | `2ad7d21813e8942d173c1bcfc4fa1a8e574b7e73b345bef2656af3c14015493e` |
| `frontend/dist/assets/ShowcaseScene3D-DuTtO3Kg.js` | `742ab4bb5470a966ac382cba98e6f4e3af643396677f6e4c5d4596daeb0ea6af` |
| `frontend/dist/assets/three-CJcJoAWc.js` | `1442fe1340141cf13a450c361f1bafb0e87ffdcd38d1f8222e199773bfad5efa` |

*Zero hardcoded `localhost` / `127.0.0.1` API URLs exist in `frontend/src/`; `VITE_API_BASE_URL` defaults to `""` (same-origin `/api/...`).*

## 4. Production Runtime & Configuration Requirements

- **Entrypoint:** `scripts/production_entrypoint.py` (defaults strictly to `VIVEKA_DEPLOY_MODE=offline`).
- **Python runtime packages (`requirements-prod.txt`):** `httpx==0.28.1`, `numpy>=2.0.0,<3`, `scipy>=1.14.0,<2`, `pandas>=2.2.0,<4`, `pypdf>=6.21.4,<7`, `Pillow>=12.3,<13`. (Excludes legacy `streamlit`, `altair`, and `pytest`; aligned with `pyproject.toml` `operational` extra.)
- **Offline fonts & assets:** Inter, Noto Sans Tamil, Noto Sans Devanagari, and Noto Sans Kannada WOFF2 bundles are compiled into `frontend/dist/assets/` (zero external CDN requests).
- **Private/ignored artifacts NOT needed for Mode A public offline:** `provider.key`, historical ledgers, `results/private_cp33l/`, `Viveka AI Film/`, `NEW SARVAM/`, test fixtures.
- **Required secrets for Mode B (injected via host secret manager only):** `SARVAM_API_KEY`, `LIVE_ACCESS_TOKEN`, plus persistent disk at `/var/lib/viveka` for `LIVE_SESSION_LEDGER_PATH`.
- **Scientific & worker holds preserved:** `prism_request.py`, `live_voice.py`, `live_dubbing_15s.py`, `content_studio_runner.py` untouched; `APPROVED_PLAN_SHA256 = None`, `HARD_MAX_CALLS = 48`, `can_execute_external_action = False`, `root_license = WITHHELD_PENDING_OD_6`, `content_studio_publication = blocked`.
