# V2-00 — Repository Recovery & Baseline Report

- **Date:** December 28, 2026
- **Product:** Viveka AI (formerly ConformaIndic) — *Intelligence with judgment.*
- **Isolated V2 Worktree:** `<isolated-worktree>`
- **Branch:** `feature/viveka-ai-v2-frontend`
- **Base Commit:** `c3db65ed39351c004becc80863105bc679a83cae` (`cp35r-public-release`)

## 1. Preserved Existing Repository State (Untouched)

| Worktree / Branch | Commit SHA | Notes |
| --- | --- | --- |
| Primary repo (`main`) | `f450442f3783d9fc15659723d987c4328bd36b86` | Frozen private engineering baseline; untracked local items preserved untouched |
| `origin/main` / `cp35-product-integrations` | `7aa51927f4adfdd8a7848cd9e66eb6de4ee2e05e` | Public CP35 release |
| `cp35r-public-release` | `c3db65ed39351c004becc80863105bc679a83cae` | Digest-preserving CP35-R remediation base used for V2 |
| `cp35r-day5-dec29-candidate` | `0710522` | Hardened Day-5 CLI receipt verifier |
| `cp34-release-candidate` | `df30dec48c48b7f2aeef1a8235a0ba2f57985caa` | Previously live Streamlit release |
| `cp34-day5-dec29-candidate` | `2ae5f7e7ef449a52fd1cdb76c50a483d90172cdc` | Unhardened Day-5 candidate preserved |
| `feat/figma-frontend` (earlier CP36) | `b7125c9` | Earlier Figma `btGPobUnKWjCJvDnNM44sF` React + `web_adapter.py` |
| `cp33-l-closure` | `0a29f88aca6bd545ea8ee13fdf16dd4bbdd91182` | CP33-L closure evidence |

Existing Streamlit fallback (`streamlit_app.py`) remains completely untouched and preserved.

## 2. Verified Environment & Tooling

- Python: `3.14.6`
- pytest: `9.0.3`
- numpy: `2.4.6`
- scipy: `1.18.0`
- streamlit: `1.58.0`
- Node.js: `v24.22.1`
- npm: `11.19.1`
- Frontend stack: React `^19.0.0`, Vite `^6.2.0`, TypeScript `^5.7.3`, Three.js `^0.174.0`
- Browser QA: Local Google Chrome headless via CDP

## 3. Baseline Verification Results

- **Baseline pytest (`c3db65e`):** `1126 passed, 7 skipped in 59.86s` (exit code `0`)
- **Checksums:** `docs/CP33-L-SHA256SUMS.txt` OK; `docs/CP34-SHA256SUMS.txt` OK
- **Worker digests (all 4 exact matches):**
  - `prism_request.worker_digest()`: `22d194a1758dc29c3cfb403eaf1423029dc31bcc3287b47e73503e7097e99080`
  - `live_voice.worker_digest()`: `8703bc8cf4b0bb03a32e562eb6f3609df3bcd9e51eed4b57140bb5cb1dd72ace`
  - `live_dubbing_15s.worker_digest_15s()`: `c49ceb48b13f4e3dbf7e833a688458f3ed520c58675e452d4ab0df5ee4dc756d`
  - `content_studio_runner.worker_digest()`: `0e9efcddf278291f31ffd745a2d317542bc51fa777065ad8fc4d026f5634971d`
- **Operational holds:** `APPROVED_PLAN_SHA256 = None`, `HARD_MAX_CALLS = 48`, `approval_pins = None`, `can_execute_external_action = False`, root `LICENSE` withheld (`OD-6`).
