# CP44 — Public & Local Verification Record

> **Public deployment status:** **`NOT_DEPLOYED — STOPPED_AT_CP44_J_APPROVAL_GATE`**
> No public HTTPS URL exists yet for Viveka AI V2 (`https://conformaindic.streamlit.app` is the older Streamlit app).

## 1. Verification Evidence Classification

| Category | Scope | Result |
| --- | --- | --- |
| **Local production verification (CP44)** | `scripts/production_entrypoint.py` Mode A (no manual `PYTHONPATH`, `:18891`), Mode A missing-dist `503` (`:18892`), Mode B valid-CORS dummy-key (`:18893`), and isolated Dockerfile-layout simulation (`src/`, `frontend/dist`, `production_entrypoint.py`, `THIRD_PARTY_NOTICES.md` only; `:18883`) | **PASS** — `/healthz`, `/readyz` (`200` valid / `503` missing dist), all offline endpoints, `403 ORIGIN_DENIED`, `401 UNAUTHORIZED`, case-insensitive HTTPS origin match, zero ledger writes |
| **Mocked provider verification (CP44)** | `tests/test_cp44_deployment.py`, `test_cp41_release_readiness.py`, `test_cp42_operational.py` (incl. `_ENV_GUARD_LOCK` race, `403` expiry race across all 4 products + 105B note, fail-closed `/readyz`, entrypoint CORS/PORT/quota/symlink guards) | **Included in full suite below (zero failures)** |
| **Frontend verification (CP44)** | `npm run test:unit` + `dist/` SHA-256 hash check (`tsc --noEmit` previously run by prior worker; `node_modules` not kept in worktree, zero frontend edits in review pass) | **11/11 unit tests passed**, all 5 `dist/` SHA-256 hashes match `CP44-RELEASE-BASELINE.md` |
| **Full Python regression (CP44)** | Single clean `pytest -q` from `<isolated-worktree>` with `pdfdeps:src` on `PYTHONPATH` | **`1225 passed, 7 skipped in 68.31s`** |
| **Docker image build** | `docker build` | **Unverified** (Docker Desktop daemon stopped) |
| **Public HTTPS browser verification (CP44-K/L)** | Fresh browser desktop + mobile against deployed HTTPS URL | **Pending** (blocked at CP44-J approval gate) |
| **Owner-confirmed local functionality** | Owner reported local text, document, and voice workflows working on `:8795` (`851e8b8`) | Owner-confirmed only (historical CP40-L/CP41-P reports exist separately in `docs/v2/`) |
| **Actual live provider verification (CP44)** | Zero live Sarvam calls dispatched in CP44 | **Pending** separate minimal smoke-test approval below |

## 2. Minimal Post-Deploy Live Smoke Test Manifest (Requires Separate Approval)

Only after public Mode B deployment is approved and live:

| Step | Workflow | Calls | Est. Reserve |
| --- | --- | ---: | ---: |
| 1 | `POST /api/v2/live/playground/analyze` (EN ambiguous text + 105B advisory) | 1 Prism + 1 105B | ~`₹0.10` |
| 2 | `POST /api/v2/live/document/extract` (1 clean 1-page synthetic PNG/PDF) | 1 DocAI job (≤ 6 polls) | ~`₹1.00` |
| 3 | `POST /api/v2/live/voice/transcribe` (≤ 10s non-sensitive clip) | 1 Saaras | ~`₹0.25` |
| 4 | `POST /api/v2/live/voice/synthesize` (≤ 180 chars approved script) | 1 Bulbul | ~`₹0.36` |
| **Total** | **Essential 5-product smoke check** | **5 logical calls (0 retries)** | **Est. ~`₹1.71`** (confirm wallet delta in dashboard) |

*Note: Perform this smoke check strictly with explicit owner sign-off; use a dedicated budget margin rather than exhausting the judges' allowance.*
