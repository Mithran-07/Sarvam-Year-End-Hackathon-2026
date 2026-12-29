# CP40 — Consolidated Live Execution Approval Package & Deployment Config

> **Status:** `PREPARED_OFFLINE — AWAITING_EXPLICIT_OWNER_AUTHORIZATION`
> **Live requests dispatched so far in CP40:** **`0`**
> **Existing offline server (`:8790`):** Untouched, strictly offline, `SARVAM_API_KEY` unset.

## 1. Summary of What Was Built (Offline-First)

1. **`src/conformaindic/viveka_live.py`** — Opt-in, fail-closed live engine wrapping existing verified adapters (`PrismDecisionAdapter`, `Sarvam105BAdapter`, `SaarasSTTAdapter`, `BulbulTTSAdapter`) with:
   - Server-side `SARVAM_API_KEY` only (never sent to browser, never logged, scrubbed from errors)
   - Strict gates: `CONFORMAINDIC_LIVE_MODE=1`, `CONFORMAINDIC_PUBLIC_OFFLINE_ONLY != 1`, server key set, request `consent_live_api: true` (+ `consent_audio_processing: true` for audio), bounded per-session call caps, zero automatic retries
   - Zero silent fixture fallbacks (`fallback_used: false`, `raw_top_probability: null` on failure)
   - Preserves `APPROVED_PLAN_SHA256 = None`, `is_certified = false`, `can_execute_external_action = false`
2. **`src/conformaindic/live_server.py`** — Dedicated local live server (`127.0.0.1:8795`) keeping `web_adapter.py` 100% offline-only. Allows 14 MB JSON body strictly on `/api/v2/live/voice/transcribe` (65 KB cap elsewhere).
3. **Frontend wiring (visual design frozen):**
   - `PlaygroundScreen.tsx`: Compact **Offline / Live Sarvam API** switcher, consent & 105B advisory checkboxes, all 11 backend input languages grouped (`4 Primary` vs `7 Exploratory`), live badge, honest unavailable/error handling.
   - `VoiceScreen.tsx`: Compact **Offline preview / Live Voice** switcher, real browser `MediaRecorder` capture (≤ 30s hard cap), consent gate, Saaras STT → editable/confirmable transcript → Prism + 105B → Bulbul TTS → HTML5 `<audio controls>` playback.
   - `LanguagesScreen.tsx`: Read-only **Interface Languages (4) vs Backend Input Languages (11)** matrix table.
4. **P1 Dark-Mode Prism Check:** Compared rendered `home_dark_1440.png` directly against authoritative Figma `NEW SARVAM/Home dark.png`. Both display the exact four-facet dark emerald prism with caustic concentric ripples blended over `#142332`. No redesign or risky asset replacement needed; minor brightness tuning deferred unless owner requests it.

## 2. Proposed Live Verification Batch (For Owner Approval)

| Step | Product | Exact Model | Endpoint | Proposed Test Input | Max Calls | Est. Max Cost |
|---|---|---|---|---|---:|---:|
| 1 | Sarvam Prism | `sarvam-prism` | `/v2/systemone` (via `PrismDecisionAdapter`) | 1 unseen EN/TA ambiguous request (e.g., *"Remind me at 6 PM and also add milk to my shopping list."*) | 2 (1 EN + 1 TA) | Existing wallet credits (~₹0.10–₹0.50 est.) |
| 2 | Sarvam 105B | `sarvam-105b` | `/v2/chat/completions` (`reasoning_effort="none"`) | Advisory explanation bound to Step 1 outcome (`REVIEW`, `max_tokens=300`) | 2 | ≤ ₹0.05 est. |
| 3 | Saaras STT | `saaras:v4` | `/speech-to-text` | 1 owner-recorded clip ≤ 15s (Tamil or English, live browser mic) | 2 | ≤ ₹0.25 est. (₹0.49/min) |
| 4 | Bulbul TTS | `bulbul:v4-flash` | `/text-to-speech` | Approved deterministic decision script (≤ 300 chars) | 2 | ≤ ₹1.20 est. (₹2.00 / 1K chars) |
| **Total** | **4 Products** | — | — | — | **8 HTTP requests max (0 retries)** | **Est. ≤ ₹2.00 total (existing wallet only)** |

> **Pricing caveat:** Estimates derive from adapter constants; exact wallet credit deduction must be checked in the Sarvam dashboard before and after execution. No purchases or top-ups authorized.

## 3. Audio Duration, Privacy & Retention

- **Maximum audio duration:** ≤ 30 seconds hard cap enforced in both browser `MediaRecorder` and backend (`MAX_AUDIO_BYTES = 10 MB`).
- **Consent:** Explicit `consent_live_api: true` and `consent_audio_processing: true` checkboxes unchecked by default.
- **Retention:** Zero server-side persistence of live audio clips, raw transcripts, or API keys. Keep live transcripts/outputs non-sensitive during verification.
- **Provider retention:** Standard Sarvam API retention applies (Prism/Saaras/Bulbul-specific deletion terms remain unverified; record only non-sensitive owner test inputs).

## 4. Required Credentials & Authorization Boundaries

- **Server-side credential only:** `SARVAM_API_KEY` read solely by `live_server.py` (`CONFORMAINDIC_LIVE_MODE=1`, `CONFORMAINDIC_PUBLIC_OFFLINE_ONLY` unset).
  - Current status: `ENV_SARVAM_API_KEY=UNSET`. Owner's private key file exists locally under `<private-state-dir>/provider.key` (mode `0600`, untouched and never read by agent).
- **Suggested launch command (ONLY after owner approval):**
  ```bash
  CONFORMAINDIC_LIVE_MODE=1 \
  CONFORMAINDIC_SERVE_STATIC=1 \
  CONFORMAINDIC_ADAPTER_HOST=127.0.0.1 \
  CONFORMAINDIC_ADAPTER_PORT=8795 \
  LIVE_SESSION_MAX_PRISM_CALLS=2 \
  LIVE_SESSION_MAX_105B_CALLS=2 \
  LIVE_SESSION_MAX_STT_CALLS=2 \
  LIVE_SESSION_MAX_TTS_CALLS=2 \
  SARVAM_API_KEY="$(cat <private-state-dir>/provider.key)" \
  PYTHONPATH="$PWD/src" /opt/anaconda3/bin/python3 -B -m conformaindic.live_server
  ```
- **Pinned files untouched:** `prism_request.py`, `live_voice.py`, `live_dubbing_15s.py`, `content_studio_runner.py` remain unchanged from CP38.
- **Scientific holds untouched:** `APPROVED_PLAN_SHA256 = None`, `HARD_MAX_CALLS = 48`, `can_execute_external_action = False`.

## 5. Failure & Stop Conditions

- **HTTP 401/402/403:** Stop immediately, do not retry, verify key/wallet in dashboard.
- **HTTP 429 / Timeout / 5xx:** Return `UNAVAILABLE` with `fallback_used: false`, `raw_top_probability: null`; zero automatic retries.
- **Session cap reached:** Reject immediately with HTTP `429 SESSION_BUDGET_CAP`.
- **Unexpected credit drop (> 1.00 credit for the 8-call batch):** Stop immediately and reconcile against dashboard balance.

## 6. Supported Language Matrix Summary

- **4 UI-localized languages:** `en-US`, `ta-IN`, `hi-IN`, `kn-IN` (draft Indic translations pending native review).
- **11 Backend application languages:** `en-US`, `ta-IN`, `hi-IN`, `kn-IN` (**Primary**, uncertified) + `te-IN`, `ml-IN`, `bn-IN`, `mr-IN`, `gu-IN`, `pa-IN`, `od-IN` (**Exploratory**, cannot receive empirical certification).
  - Odia uses `od-IN` automatically on Saaras REST and Bulbul TTS via `sarvam_locale_for`.
- **Additional Saaras REST-only ASR locales** exist in `ALLOWED_REST_LANGUAGES` (23 Indic + `en-IN` + `unknown`), intentionally not promoted in the Viveka UI until paired with verified taxonomy & TTS support.

## 7. Deployment-Ready Configuration Note

- **Public deployment (offline-only):** Keep `CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1`, omit `CONFORMAINDIC_LIVE_MODE` and `SARVAM_API_KEY`, run `python3 -m conformaindic.web_adapter`.
- **Private/owner local live session:** Run `python3 -m conformaindic.live_server` bound strictly to `127.0.0.1` (never expose publicly without authentication, rate limiting, and spending controls).

## 8. Remaining Blockers Before Live Execution

1. Owner explicit sign-off on the 8-request / ≤ ₹2.00 est. batch above + refreshed dashboard balance.
2. Owner confirmation of zero concurrent Sarvam API activity.
3. Optional owner check on whether the existing `<private-state-dir>/provider.key` is the active December 28 workspace key.
4. No GitHub push, public deployment, purchase, or top-up is authorized.
