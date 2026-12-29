# Viveka AI V2 — Test Results Summary

- **Worktree:** `<isolated-worktree>`
- **Branch:** `feature/viveka-ai-v2-frontend`
- **Base Commit:** `c3db65ed39351c004becc80863105bc679a83cae` (`cp35r-public-release`)

## 1. Automated Suites

| Suite | Command | Result | Duration |
| --- | --- | --- | --- |
| Baseline backend pytest (`c3db65e`) | `PYTHONPATH=src pytest -q` | `1126 passed, 7 skipped, 0 failed` | `59.86s` |
| Viveka AI V2 API, scientific & redaction tests | `PYTHONPATH=src pytest -q tests/test_viveka_v2_api.py` | `11 passed, 0 failed` | `0.69s` |
| Frontend unit tests (`labMath.test.ts`) | `npm run test:unit` | `3 passed, 0 failed` | `77.54ms` |
| Frontend TypeScript + production Vite build | `npm run build` (`tsc --noEmit && vite build`) | Exit `0` (`dist/assets/index-ScsVQjkc.js` `331.63 kB`, `three-CJcJoAWc.js` `474.73 kB`) | `616ms` |
| Headless Chrome CDP E2E (Journeys A–H + viewports) | Local `web_adapter` + headless Chrome | `16/16 PASS` (`0` console errors, `0` external requests, `0px` overflow at `1440/768/390px`) | `17s` |
| Full V2 pytest regression (including `test_cp20r_public_release.py` redaction gate) | `PYTHONPATH=src pytest -q` | Re-run after `V2-SECURITY-REVIEW.md` wording fix (see commit log) | `~59s` |

## 2. Checksums & Worker Digests

- `docs/CP33-L-SHA256SUMS.txt`: All entries `OK`
- `docs/CP34-SHA256SUMS.txt`: All entries `OK`
- `prism_request.worker_digest()`: `22d194a1758dc29c3cfb403eaf1423029dc31bcc3287b47e73503e7097e99080` (`MATCH`)
- `live_voice.worker_digest()`: `8703bc8cf4b0bb03a32e562eb6f3609df3bcd9e51eed4b57140bb5cb1dd72ace` (`MATCH`)
- `live_dubbing_15s.worker_digest_15s()`: `c49ceb48b13f4e3dbf7e833a688458f3ed520c58675e452d4ab0df5ee4dc756d` (`MATCH`)
- `content_studio_runner.worker_digest()`: `0e9efcddf278291f31ffd745a2d317542bc51fa777065ad8fc4d026f5634971d` (`MATCH`)

## 3. Environment & Limitations

- Python `3.14.6`, pytest `9.0.3`, numpy `2.4.6`, scipy `1.18.0`, streamlit `1.58.0`, Node `v24.22.1`, npm `11.19.1`.
- Manual screen-reader pass (VoiceOver / NVDA) and real-device mobile Safari/Chrome testing are recommended separately.
- Automated Playwright package is not installed; E2E verification used native Node 24 WebSocket + local Google Chrome CDP directly.
