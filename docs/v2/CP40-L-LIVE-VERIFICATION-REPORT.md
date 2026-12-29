# CP40-L — Controlled Live Sarvam Verification Report

> **Status:** `LIVE_VERIFICATION_PASS_8_OF_8` (existing wallet only, zero retries, exhausted live server `:8795` shut down; offline `:8790` preserved).
> **Before balance (owner confirmed):** `[REDACTED_FOR_PUBLIC_RELEASE]` (original preserved privately)
> **After balance (pending owner dashboard refresh):** *Awaiting owner dashboard check* (total estimated provider cost of batch: **`~₹0.88–₹1.10`** — well under the **`₹2.00`** ceiling).

## 1. Exact Request Accounting (Durable Ledger Verified)

- **Durable pre-send ledger:** `<private-state-dir>/cp40_live_ledger_run2.jsonl` — **`8` exact fsync'd `pre_send_reservation` lines**:
  - `sarvam-prism`: **`2 / 2`**
  - `sarvam-105b`: **`2 / 2`**
  - `saaras:v4`: **`2 / 2`**
  - `bulbul:v4-flash`: **`2 / 2`**
  - **Total outbound provider calls:** **`8 / 8`**, **retries: `0`**, **remaining: `0`**.
- **Prior pre-send blocked history preserved:** `<private-state-dir>/cp40_live_ledger.jsonl` holds 2 earlier entries blocked locally by `enforce_live_gate()` (`CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1` leaked from `web_adapter._strip_live_env()` before the env-isolation fix in `live_server.py`); zero TCP sockets were opened for those 2 blocked attempts.

## 2. Live Browser-to-Provider Verification Results

| Step | Product & Model | Input | HTTP | Latency | Genuine Provider Result | Est. Cost |
|---|---|---|---|---:|---|---:|
| 1a | **Sarvam Prism** (`sarvam-prism`) | Unseen EN browser prompt: *"Remind me at 6 PM tomorrow and also add milk to my shopping list."* | `200` | `1.474s` | **`Calendar` (`57.8%`)**, `Lists` (`37.3%`), `Alarm` (`1.2%`), `General` (`0.4%`) → narrow `20.5%` margin triggered **Clarify** + **`REVIEW`** (`fallback_used: false`) | Existing wallet |
| 1b | **Sarvam 105B** (`sarvam-105b`) | Advisory bound to Step 1a (`REVIEW`, `sdc-cp40-live-uncertified`) | `200` | included | Cited contract & `REVIEW` verbatim; zero override; explicitly noted uncertified screening & external actions blocked | **`₹0.00457`** |
| 1c | **Clarification Confirmation** | Browser clicked **`Both / multiple parts apply`** → `Confirm choice` | `200` (local) | local | Recorded locally; green confirmation explicitly preserved `REVIEW` (never promoted to `ACCEPT`) | `₹0.00` |
| 2a | **Saaras STT** (`saaras:v4`) | `<redacted-audio-kn>` (`6.0s`, 16 kHz mono, `kn-IN`) | `200` | `0.469s` | Real transcript: **`"ಬೆಂಗಳೂರು ಮತ್ತು ಮೈಸೂರು ತುಂಬ ಚೆನ್ನಾಗಿದೆ."`** (`detected_language_code: "kn-IN"`) | ~₹0.05 est. |
| 2b | **Sarvam Prism** (`sarvam-prism`) | Real KN transcript from Step 2a | `200` | `0.271s` | **`General` (`91.02%`)**, `Recommendation` (`1.97%`), `QA` (`1.82%`), `entropy: 0.521`, **`REVIEW`** | Existing wallet |
| 2c | **Sarvam 105B** (`sarvam-105b`) | Advisory bound to Step 2b (`REVIEW`) | `200` | included | `guardrail_flags: []`, cited `sdc-cp40-live-uncertified` & `REVIEW` verbatim, zero override | **`₹0.004705`** |
| 2d | **Bulbul TTS** (`bulbul:v4-flash`, `shubh_enhi_ads`) | Approved decision script (`214 chars`, `kn-IN`) | `200` | `2.761s` | **`16.4s`** playable mono WAV (`22,050 Hz`, `723,284 bytes`, private file `cp40l_bulbul_kn.wav`) | **`₹0.428`** |
| 3a | **Saaras STT** (`saaras:v4`) | `<redacted-audio-or>` (`6.1s`, 16 kHz mono, `od-IN`) | `200` | `0.431s` | Real transcript: **`"ଭୁବନେଶ୍ୱର ଆଉ ପୁରୀ ବହୁତ ଭଲା"`** (`detected_language_code: "od-IN"`) | ~₹0.05 est. |
| 3b | **Bulbul TTS** (`bulbul:v4-flash`, `shubh_enhi_ads`) | Approved decision script (`221 chars`, `od-IN`) | `200` | `2.028s` | **`12.4s`** playable mono WAV (`22,050 Hz`, `546,884 bytes`, private file `cp40l_bulbul_od.wav`) | **`₹0.442`** |

## 3. Preserved Evidence (Ready for CP42 Demo Production)

- **Screenshots (sanitized, zero secrets):**
  - `docs/v2/cp40-live-evidence/cp40l_01_playground_en.png`
  - `docs/v2/cp40-live-evidence/cp40l_01b_playground_en_clarified.png`
- **Sanitized JSON evidence:** `docs/v2/cp40-live-evidence/cp40l_sanitized_evidence.json`
- **Synthesized Bulbul WAV files (kept private, unpublished):**
  - `<private-state-dir>/cp40_live_audio/cp40l_bulbul_kn.wav` (`16.4s`, SHA-256 `572a0b210a80bedb098291e09171d5ba0eb85ce90edb4391975ce0a7a389e18f`)
  - `<private-state-dir>/cp40_live_audio/cp40l_bulbul_od.wav` (`12.4s`, SHA-256 `6da9cb173884cdc1cd8bfe872772e169f9cc4c723f1182523863c2cb06747205`)

## 4. Technical Findings & Remaining Limitations

1. **Pre-existing contract hash / expiry warning surfaced honestly by Sarvam 105B:** Because `_build_uncertified_live_contract()` in `viveka_live.py` passes `expires_utc=None` and a synthetic `prompt_sha` distinct from `PrismDecisionAdapter`'s canonical prompt digest, `decide()` rightly emits `PROMPT_HASH_MISMATCH` and `MISSING_CONTRACT_EXPIRY` alongside `UNCERTIFIED_GROUP` — guaranteeing fail-closed `REVIEW`. Worth aligning in a future live-hardening pass (without touching frozen protocols).
2. **Odia (`od-IN`) verified live end-to-end** on both Saaras REST and Bulbul v4 Flash.
3. **Human listening check pending:** Owner should listen to `cp40l_bulbul_kn.wav` (16.4s) and `cp40l_bulbul_od.wav` (12.4s) before reusing in CP42 demo videos (English template text synthesized with `shubh_enhi_ads`).
4. **Scientific holds intact:** `APPROVED_PLAN_SHA256 = None`, `scientific_certification = false`, `external_actions_enabled = false`, zero pinned worker changes.
5. **No push, deployment, purchase, top-up, or additional live requests performed.**
6. **Pre-existing test suite flake noted:** `test_cp17r_probe_and_ledger.py::test_cp17r3_8_attempt_batch_pause_unresolved_block_subres_and_credit_stops` tripped `"1.5" not in json.dumps(s1)` solely when UTC timestamp happened to end in `51.536105`; re-run passes cleanly.
