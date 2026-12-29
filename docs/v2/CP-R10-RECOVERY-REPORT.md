# CP-R10 — Viveka AI V2 Recovery Checkpoint Report

## Status Summary (Reported Separately)

- **FUNCTIONAL STATUS:** `PASS` (`1137 passed, 7 skipped` pytest; `3/3` frontend unit tests; `0` console errors; `0` failed requests; `0` external requests; all Journeys A–H verified via headless Chrome CDP on `http://127.0.0.1:8790`).
- **VISUAL STATUS:** `UPDATED_FOR_OWNER_REVIEW` (all 7 P0 rejection items resolved against authoritative Figma V2 `sjMGZPICG0WJg9WKjAEK1d` and `NEW SARVAM` PNG references; two visual defects caught during screenshot inspection — Indic hero headline overlap and Showcase isometric percentage spacing — were fixed and re-verified).
- **SCIENTIFIC INTEGRITY STATUS:** `INTACT` (zero changes to pinned workers, `APPROVED_PLAN_SHA256 = None`, `HARD_MAX_CALLS = 48`, `can_execute_external_action = False`; `CP33-L-SHA256SUMS.txt` and `CP34-SHA256SUMS.txt` verified `OK`; unmatched inputs return `UNAVAILABLE`, never fabricated scores; missing/zero-accepted selective risk renders `null` / `Unavailable`).
- **OWNER ACCEPTANCE STATUS:** `PENDING_OWNER_INSPECTION` (do not mark accepted until owner reviews live `http://127.0.0.1:8790`).

## Defect Register & Root Causes

| # | P0 Issue Reported by Owner | Root Cause | Fix Applied |
|---|---|---|---|
| 1 | Explore / 3D Showcase differed from Figma | Used generic Three.js primitive geometry instead of Figma `Prism 1–5` optical study compositions | Rebuilt `ShowcaseScreen.tsx` & `app.css` with all 5 Figma environments (`01 Prism`, `02 Probabilities` isometric columns, `03 Calibration` live `/api/v2/lab/temperature`, `04 Prediction set` live `/api/v2/lab/conformal`, `05 Decisions` independent 3-policy junction) |
| 2 | Scientific environments lost Figma visual quality | Three.js placeholder boxes/spheres replaced original prism artwork and structured diagrams | Restored `prism-optical-study.png` (light) / `prism-optical-study-dark.png` (dark with `mix-blend-mode: lighten`) and exact CSS diagrams; unused Three.js chunk tree-shook to `0.00 kB` |
| 3 | Story missed 6 scenes & 3 outcome branches | `StoriesScreen.tsx` reused `story-transfer-s1.png` on every scene | Rebuilt `StoriesScreen.tsx` to match `Scene 1–6.png` & `Outcome Accept/Clarify/Escalate.png`: `judge-transfer-transit.png` (S3), `story-accept-man.png` (Accept, extracted from Figma `3:1126`), `story-review-s6.png` (Escalate), 3-thumbnail compare grid (S6), interactive `"Yes, it was deducted"` / `"No, it wasn't"` reply branch on Clarify |
| 4 | Watch Demo experience incomplete | Modal lacked direct link/clarity expectations | Preserved honest `DemoPosterModal` (`film-poster.png`, explicit "footage pending" disclosure, outline toggle, CTA to Guided Demo) and verified via Journey G |
| 5 | Guided Demo features missing | `GuidedDemoScreen.tsx` lacked Figma `Tour 1–9` lockup, branch artwork, and dark limits/methods cards | Rebuilt `GuidedDemoScreen.tsx` with official `VivekaMark` header (`Guided demo / 2½ min / Synthetic scenario` + `Exit tour ×`), Step 05 Accept/Clarify/Escalate artwork branches, Step 06 methods card, Step 07 *"What do we actually know?"* limits panel |
| 6 | Language switching stayed in English | `uiLocale` only highlighted the hero pill and default dropdown | Created `frontend/src/lib/i18n.ts` (`en-US`, `ta-IN`, `hi-IN`, `kn-IN`) and wired `getUiCopy(uiLocale)` into `App.tsx`, `AppShell.tsx`, `HomeScreen.tsx`, `PlaygroundScreen.tsx`, `LabScreen.tsx`, `StoriesScreen.tsx`, `ShowcaseScreen.tsx`, `ResearchScreen.tsx`, `VoiceScreen.tsx`, and `LanguagesScreen.tsx`. Fixed non-English `.hero-headline` wrapping/sizing and deduplicated TA/HI/KN phrasing so zero overlap occurs |
| 7 | Backend appeared nonfunctional | Two servers listened simultaneously (`8787` older PID `58181`, `8790` fresh server) and Playground lacked a live connection indicator | Added live offline backend connection badge in `PlaygroundScreen.tsx`; verified synthetic `READY`, backend fixture `READY`, and custom unmatched `UNAVAILABLE` responses on fresh `http://127.0.0.1:8790` |

## Additional Visual Polish Applied

- `HomeScreen.tsx` + `app.css`: Dark mode now uses the authoritative Figma `prism-optical-study-dark.png` with `mix-blend-mode: lighten` (no keyed matte seam or synthetic CSS glow). Applied exact `2.8s` hero motion keyframes (`rotateX(4deg) rotateY(-9deg)` + staggered input-stream pulses, respecting `prefers-reduced-motion`).
- `ShowcaseScreen.tsx` + `app.css`: Added `margin-bottom: 18px` to `.iso-pct` so `70%`, `20%`, and `10%` sit cleanly above the skewed 3D column bevels.
- `Primitives.tsx`: Extended `DecisionPill` with optional `label?: string` for localized outcome pills.

## Verification Results

- **Frontend unit tests:** `3 passed, 0 failed` (`node --experimental-strip-types --test src/lib/*.test.ts`).
- **Frontend production build:** `tsc --noEmit && vite build` passed in `553ms` (`index.css` 39.28 kB, `index.js` 382.98 kB, `three` 0.00 kB, local WOFF2 fonts bundled).
- **Backend full regression:** `PYTHONPATH=src /opt/anaconda3/bin/pytest -q` → `1137 passed, 7 skipped in 58.95s`.
- **Checksum manifests:** `docs/CP33-L-SHA256SUMS.txt` (`OK`), `docs/CP34-SHA256SUMS.txt` (`OK`).
- **Worker-pinned files:** Zero diff vs `c3db65e` across `live_voice.py`, `private_demo/prism_request.py`, `live_dubbing_15s.py`, and `content_studio_runner.py`.
- **Headless Chrome CDP (`http://127.0.0.1:8790`, Journeys A–H):**
  - `console_errors`: `[]`
  - `external_requests`: `[]`
  - `failed_requests`: `[]`
  - `home_light_overflow`: `0`, `overflow_768`: `0`, `overflow_390`: `0`
  - `home_dark_prism_blend`: `"lighten"`
  - `i18n`: TA `true`, HI `true`, KN `true`, EN `true`
  - `playground`: online banner, synthetic `READY`, fixture `READY`, custom unmatched `UNAVAILABLE` all `true`
  - `showcase`: all 5/5 stages `true`
  - `stories`: s1–s6 + Accept + Clarify (interactive reply) + Escalate all 9/9 `true`
  - `tour`: s5, s6, s7 all `true`
  - `demo_modal`: `true`
- **Screenshots captured:** `docs/v2/visual-audit/runs/cp-r-recovery/` (22 PNGs + `qa_results.json`).

## Remaining Honest Limitations

1. **Draft Indic UI translations:** Tamil, Hindi, and Kannada UI copy in `frontend/src/lib/i18n.ts` is draft localization pending native-speaker review (disclosed in the localized footer). Some secondary body copy inside Lab/Research/Story/Tour remains English pending full professional translation.
2. **Product film footage pending:** `Watch Demo` displays the Figma poster and planned outline honestly because the final 16:9 product film is not attached.
3. **Narration audio unavailable:** Story narration and live microphone upload remain disabled in public offline mode.
4. **Stale server on port `8787`:** An older background process (PID `58181`) still listens on port `8787`. Always review the fresh build at **`http://127.0.0.1:8790`**.
5. **No empirical results attached:** Public mode runs strictly offline with synthetic/fixture data (`APPROVED_PLAN_SHA256 = None`).
6. **Legacy unreferenced file:** `frontend/src/components/ShowcaseScene3D.tsx` remains on disk unreferenced (tree-shaken to `0.00 kB`).

## Live Preview & Recovery Info

- **Preview URL:** `http://127.0.0.1:8790` (offline-only, `SARVAM_API_KEY` unset)
- **Branch:** `feature/viveka-ai-v2-frontend`
- **Worktree:** `<isolated-worktree>`
- **Next steps:** Owner visual & functional inspection at `http://127.0.0.1:8790`. Do not push, deploy, spend credits, or make live API calls without explicit owner authorization.

---

## CP38 Backend Handover Integration Amendment

- **Handover archive:** `Viveka-CP38-Backend-Handover.zip`
- **Verified archive SHA-256:** `37e18b748a070d3a6c43d798c3b21087e97a5f321eda8cd55c72dce466afdd35` (all 31 internal `SHA256SUMS.txt` entries `OK`)
- **CP38 backend commit:** `60096081b248335b0cd8e6fd4350138c24f2af43` (`CP38-backend.patch` applied cleanly with zero conflicts; zero changes to `frontend/` in patch; `Day5-separate.patch` intentionally NOT applied to Viveka V2)
- **Previous frontend checkpoint preserved:** `9a8c6af8ab2f89531687357e0849546f0d312bc0`

### Frontend Controls Wired to CP38 Contracts

- **`frontend/src/lib/api.ts` & `frontend/src/types/v2.ts`**: Combined caller `AbortSignal` + 15s timeout cleanly; added typed methods for `clarify`, `verifyReceipt`, `restoreHistory`, `voiceTranscribe`, `voiceRespond`, `storyStart`, `storyStep`; added `accepted_count` to `ThresholdBin`.
- **`PlaygroundScreen.tsx`**: Added monotonic generation counter + per-request `AbortController` clearing stale results on any text/locale/fixture/mode/reset change; locale change safely switches away from mismatched scenario/fixture IDs (avoiding 409); wired explicit confirmation to `POST /api/v2/playground/clarify` preserving backend decision (e.g., `REVIEW` never promoted to `ACCEPT`); wired `"Verify receipt"` to `POST /api/v2/receipt/verify` (`provider_authenticated: false`); persisted verified unsigned receipts strictly in `sessionStorage` (max 20, deduped by `original_receipt_sha256 ?? sha256`) and restored via `POST /api/v2/history/restore` with `"Clear history"` and JSON download.
- **`StoriesScreen.tsx`**: Bound flagship story progression strictly to `GET /api/v2/stories/transfer` and `POST /api/v2/stories/transfer/step`; disabled `Next`, `Play`, and forward chapter jump past Scene 5 until a decision (`Accept`, `Clarify`, `Escalate`) is selected; rendered backend `consequence` and `reliability_explanation` on Scene 6; re-choosing a thumbnail on Scene 6 calls `action: "choose"`.
- **`VoiceScreen.tsx`**: Wired sample preview (`ta-IN`, `hi-IN`, `kn-IN`, `en-US`) to `POST /api/v2/voice/transcribe` (`audio_received: false`, transcript digest); wired explicit confirmation to `POST /api/v2/voice/respond` (`PENDING_NATIVE_REVIEW`, `audio: null`, `external_execution: false`); wired `"Verify raw audio blocked"` to confirm `UNAVAILABLE` rejection with text fallback to `/playground`. Zero microphone bytes sent.
- **`LabScreen.tsx`**: Added `AbortController` cleanup across tab/parameter switches to reject out-of-order responses; rendered partial-bin acceptance in the Threshold histogram using `accepted_count`.
- **`LanguagesScreen.tsx`**: Replaced silent error clearing with an explicit error banner and `Retry` button.

### Post-CP38 Verification Results

- **Frontend unit tests:** `3 passed, 0 failed`.
- **Frontend build:** `tsc --noEmit && vite build` passed in `571ms` (`three` chunk `0.00 kB`).
- **Full combined backend regression:** `PYTHONPATH="$PWD/src" python3 -B -m pytest -q -rs -p no:cacheprovider tests` → **`1183 passed, 7 skipped in 57.61s`** (0 failed; exact match to CP38 handover report).
- **Live browser E2E (`http://127.0.0.1:8790`):** Exercised all **11 endpoints** via real UI interactions (`scenarios`, `playground/analyze`, `playground/clarify`, `receipt/verify`, `history/restore`, `voice/transcribe`, `voice/respond`, `stories/transfer`, `stories/transfer/step`, `lab/threshold`, `languages`).
  - `console_errors`: `[]` · `external_requests`: `[]` · `failed_requests`: `[]`
  - `pg_analyze_receipt`, `pg_clarify_resolved`, `pg_receipt_verified`, `pg_history_restored`, `pg_stale_cleared_on_locale`: all `true`
  - `voice_kn_responded`, `voice_raw_audio_blocked`: `true` (`cp38_voice_kn_responded.png` visually confirms `SCRIPTED TRANSCRIPT (AUDIO_RECEIVED: FALSE)`)
  - `story_s5_reached`, `story_s5_blocks_next`, `story_s5_blocks_ch6`, `story_s6_clarify`, `story_s6_rechoose_escalate`: all `true`
  - `lab_threshold_svg_rects`, `languages_loaded`: all `true`
- **Post-CP38 file digests recorded:**
  - `src/conformaindic/live_dubbing_15s.py`: `26a24b30cc6227a30db060f19c5e9e5e51be57bb996fe78d3b56e0e04895cce7`
  - `src/conformaindic/integrations/content_studio_workflow.py`: `d32b073e4a8fc022a1d099c12ebba365f1d6d11c9bb30691ea2393e827c98383`
  - `src/conformaindic/live_voice.py`: `787c3b6d0de002af81d915002fe7545bc377326b31ca331819d3d9b885cf204b`
  - `src/conformaindic/private_demo/prism_request.py`: `29dcaf70cfbcdfcb7959519565993819fe62568ccae06ae555013f2d80021a51`
  - `src/conformaindic/content_studio_runner.py`: `9076a96f54081e2ad836c2f4ed814a634e0930ab2d81e24daf6f29ec2246d5ab`
- **Screenshots:** `docs/v2/visual-audit/runs/cp38-integrated/` (`cp38_qa_results.json` + 5 PNGs).
- **Updated Status:**
  - `FUNCTIONAL STATUS`: `PASS`
  - `VISUAL STATUS`: `UPDATED_FOR_OWNER_REVIEW`
  - `SCIENTIFIC INTEGRITY STATUS`: `INTACT`
  - `OWNER ACCEPTANCE STATUS`: `PENDING_OWNER_INSPECTION`

