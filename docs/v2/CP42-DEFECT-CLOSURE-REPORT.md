# CP42 — Independent QA Defect Closure Report

> **Status:** `READY_FOR_INDEPENDENT_SAFARI_RETEST` (do NOT declare owner acceptance until independent Safari retesting completes).
> **Base commit:** `4f254422e78568767ba29c5b8482d8e058338621`
> **Implementation commits:** `9000ffa9dde0b1df8bb0d05b86a290394ac128e3` + `a0d0eb352f194a760119be3ccb2fe84f6739ea8e`
> **Working offline preview:** `http://127.0.0.1:8790` (bundle `index-DvJBMipo.js`)

## 1. D01–D09 Closure Matrix

| ID | Defect Reported by SkyDive | Fix Applied | Verification | Status |
|---|---|---|---|---|
| **D01** | Kannada UI prefilled Tamil text with Kannada selected | Added `PLAYGROUND_DEFAULTS_BY_LOCALE` pairing `kn-IN`→`services-kn`, `hi-IN`→`travel-hi`, `ta-IN`→`transfer-ta`, `en-US`→`support-en`; keeps UI and input locale decoupled when user overrides input | Unit test + CDP journey | `CLOSED (Chrome)` |
| **D02** | UI language reset to English on refresh | Implemented `loadStoredLocale` / `saveStoredLocale` (`viveka_ui_locale` in `localStorage` with private-mode `try/catch`) | Unit test + CDP reload | `CLOSED (Chrome; Safari Private Browsing pending)` |
| **D03** | Translated interfaces retained English controls/content | Expanded `i18n.ts` across Home, Playground, Lab, Showcase, Stories (added `CAPTIONS_HI`, `CAPTIONS_KN`, 4-language `BRANCH_CAPTIONS`), Voice (5 safeguard bullets), Research (`sec1Sub`, `No Crossref DOI`), Languages; removed leaked `app_service.run_workbench` label | Unit test + CDP KN/TA/HI/EN | `PARTIAL` (draft copy pending native review; Story body prose & Lab/Research table headers remain EN) |
| **D04** | Story clock jumped to `00:50` in ~9s at `1×` | Synchronized elapsed clock to `STORY_SCENE_DURATIONS_SEC = [22, 24, 26, 28, 25, 25]` (`150s = 02:30`), moved `storyStep` API call outside `setElapsedSec` updater via `elapsedRef`, wired `1×`/`2×`, pause freeze, resume, chapter selection, and restart | CDP: `1×` 4.5s→`00:04`, `2×` 3s→`00:06`, pause freeze, restart | `CLOSED (Chrome)` |
| **D05** | `T = 0.5` raised top prob to `99.5%` but said "softer" | Added direction-aware localized `describeTemperatureShift(T, uiLocale)` (`sharper` for `T<1`, `unchanged` for `T=1`, `softer` for `T>1`), fixed `formatTemperatureValue` (`0.95`, `1.05`, `0.01`), explicit held-out calibration caveat, stale-response guard | Unit tests (`0.9951`, `0.9100`, `0.6623`) + backend spot-check + CDP | `CLOSED` |
| **D06** | `95%` conformal target displayed `90%` text | Bound headings/labels/caveats dynamically via localized `describeConformalTarget(target, uiLocale)`, distinguished target vs empirically achieved coverage (`Unavailable`), stale-response guard | Backend check (`80%`/`90%`/`95%`) + CDP | `CLOSED` |
| **D07** | 3D tour switched `70/20/10` → `91/6/2` unexplained | Synchronized `FLAGSHIP_TRANSFER_CALIBRATION_PROBS = [0.91, 0.06, 0.02, 0.01]` and `computeScaledTransferProbs(T)` across Showcase, `ShowcaseScene3D`, and backend `handle_v2_lab_temperature` | Exact math unit test + backend check | `CLOSED` |
| **D08** | Lab chart ticks, axes, legends, tables | Improved ticks, axis labels, units, legends, and accessible data tables; verified conformal, Mondrian, and risk–coverage (`null` → `Undefined (null)`) against backend | Backend tests + CDP | `CLOSED (Chrome)` |
| **D09** | Research needed verified primary-source DOIs | Added 5 verified passive `<a href>` DOI links (zero runtime network fetches): `10.48550/arXiv.1706.04599`, `10.1007/b106715`, `10.48550/arXiv.2006.02544`, `10.1561/2200000101`, `10.48550/arXiv.1705.08500` | Web-verified DOIs + CDP (0 external reqs) | `CLOSED` |

## 2. Verification Summary

- **Frontend build:** `tsc --noEmit && vite build` → `PASS` (`715 ms`, `0` TS errors, bundle `index-DvJBMipo.js`).
- **Frontend unit tests:** `11 / 11` passed (`77 ms`).
- **Targeted backend science/API/governance tests:** `139 / 139` passed (`6.29 s`).
- **Full pytest suite:** `1,199 passed, 7 skipped` (`2` subprocess tests required `PYTHONPATH=src`, re-ran with `PYTHONPATH=src` → `2 / 2` passed in `3.79 s`).
- **Headless Chrome CDP (`scripts/cp42_verify_journeys.mjs`):** `14 / 14` passed across 7 routes × 4 viewports (`1440 / 1280 / 768 / 390 px`), `0` overflow, `0` console errors, `0` external network requests.
- **Audit screenshots:** `docs/v2/visual-audit/runs/cp42/` (note: captured right before `a0d0eb3`'s 2 minor label edits: HI/KN caption buttons & removed `app_service.run_workbench` text).

## 3. Scientific Integrity & Safeguards

- `APPROVED_PLAN_SHA256 = None`, `HARD_MAX_CALLS = 48`, `can_execute_external_action = False`.
- Zero edits to worker-pinned files (`prism_request.py`, `live_voice.py`, `live_dubbing_15s.py`, `content_studio_runner.py`).
- Exhausted live request ledgers untouched: `<private-state-dir>/cp40_live_ledger_run2.jsonl` (`8` entries) and `cp40_live_ledger.jsonl` (`2` entries).
- Preserved private CP40-L Bulbul WAV files untouched: `cp40l_bulbul_kn.wav` (16.4s), `cp40l_bulbul_od.wav` (12.4s).

## 4. Remaining Partial, Unavailable & Unverified Items

- **Intentionally `UNAVAILABLE` offline:** Product film (`16:9` footage pending), live Sarvam text analysis (`8/8` ledger exhausted), Document AI upload, Story narration audio, live microphone / Saaras / Bulbul audio.
- **Pending independent verification:**
  1. **Safari retest** (including Private Browsing `localStorage` fallback & `pointercapture` drag on Showcase prism).
  2. **Native-speaker review** of draft TA/HI/KN UI copy & newly added HI/KN story captions.
  3. **Full 90-frame Figma pixel-diff** and recaptured `a0d0eb3` screenshots (Story S1–S6, 3 outcomes, Showcase 2–5).
  4. **Interactive Three.js WebGL canvas drag** & automated WCAG contrast / VoiceOver audit.
- **No push, deployment, purchase, top-up, video generation, or additional live API requests performed.**
