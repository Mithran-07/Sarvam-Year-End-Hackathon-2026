# Sarvam AI Integration Matrix — Evidence & Honest Status

<p align="center">
  <img src="../assets/release/viveka-sarvam-matrix.svg" alt="Sarvam AI 11-Product Evidence Matrix" width="100%" />
</p>

> **Classification Rule:** Portal recognition is **never** treated as proof of technical integration. Historical smoke checks were executed individually per product in the exact tested locale(s) only — **not** every product in every language, and **not** certified.

## Complete 11-Product Evaluation Matrix

| # | Product | Exact Model / API | Source Module(s) | Classification | Verified Evidence | Limitations & Notes |
| ---: | --- | --- | --- | --- | --- | --- |
| 1 | **Sarvam Prism** | `sarvam-prism` · `POST /v2/systemone` | `prism_client.py`, `integrations/prism.py`, `viveka_live.py` | **Integrated into V2 · Live API Tested** | CP40-L (`2/2`: `en-US`, `kn-IN`), CP41-P (`4/4`: `en-US`, `ta-IN`, `kn-IN`, DocAI downstream), `40` historical smoke calls (`11/11` locales) + `CP33-L-A` (`1` `ta-IN`). | Uncertified (`APPROVED_PLAN_SHA256 = None`); no immutable model revision pin; slight jitter allowed on identical calls. |
| 2 | **Sarvam 105B** | `sarvam-105b` · `POST /v2/chat/completions` | `integrations/sarvam_105b.py`, `viveka_live.py` | **Integrated into V2 · Live API Tested** | CP40-L (`2/2`), CP41-P (`4/4`), `3` historical attempts (`en-IN`: `2` early token-budget fails preserved + `1` pass). | Advisory only; `reasoning_effort="none"`, `max_tokens=512`; **cannot override `decide()`**. |
| 3 | **Saaras v4 (STT)** | `saaras:v4` · `POST /speech-to-text` | `integrations/saaras.py`, `viveka_live.py` | **Integrated into V2 · Live API Tested** | CP40-L (`2/2`: `kn-IN`, `od-IN`), CP41-P (`1/1`: `kn-IN`), `1` historical smoke call (`kn-IN`). | Requires human transcript confirmation; clips capped at `30s`; non-native exploratory WAVs (not ASR benchmark). |
| 4 | **Bulbul v4 Flash (TTS)** | `bulbul:v4-flash` · `POST /text-to-speech` | `integrations/bulbul.py`, `viveka_live.py` | **Integrated into V2 · Live API Tested** | CP40-L (`2/2`: `kn-IN` `16.4s`, `od-IN` `12.4s`), CP41-P (`1/1`: `kn-IN`), `1` historical smoke call (`kn-IN`). | `ApprovedSpeechScript` only. **Rule `C-04`:** do not publish/redistribute raw generated audio. |
| 5 | **Document AI (Vision)** | `sarvam-vision-v1` · async parse/status/results | `integrations/doc_ai.py`, `viveka_live.py` | **Integrated into V2 · Live API Tested (Default Cap 0)** | CP41-P (`1/1` synthetic clinic note PDF extracted & analyzed), `1` historical smoke job (`en-IN`, 3 HTTP). | `trusted=False` + prompt-injection quarantine; **8-day provider retention**; defaults to `max_doc_ai_calls=0`. |
| 6 | **Mayura / Translate** | `mayura:v1` · `POST /translate` | `integrations/translate.py` | **Historical Standalone · Offline Route** | `1` historical standalone call (`hi-IN → en-IN`). Exposed on legacy `/api/translate/preview`. | Isolated `TRANSLATED_ROBUSTNESS_PATH` (never mutates native evaluation). **Not wired into V2 live UI.** |
| 7 | **Dictate** | `dictate-v1-2026-11-05` · `POST /v2/dictate` | `integrations/dictate.py` | **Historical Standalone · Offline Route** | `1` historical call (`or-IN`, owner non-native WAV). Exposed on legacy `/api/dictate/note`. | Verifies Odia API split (`od-IN → or-IN`); `can_override_decision=False`. **Not wired into V2 live UI.** |
| 8 | **Content Studio (Dubbing)** | `POST /dubbing/jobs` (6-step async REST) | `integrations/content_studio.py`, `content_studio_workflow.py`, `live_dubbing_15s.py` | **Historical Standalone · Offline Workflow · Publication Blocked** | `1` private `15s` `en-IN → ta-IN` REST job (`10` req + `1` blocked attempt, `0` retries, `15s` free allowance consumed for that run). Owner accepted audio. | Original automated content-preservation check **failed** (preserved unchanged); minor brand transliteration drift; CP33-L-C web-editor dual-MP4 exports **failed**; `98.8s` plan unexecuted; **`publication = blocked`**. |
| 9 | **Voice Agents (Samvaad)** | `@sarvam/voice-agents-embed` + Tests API | `integrations/voice_agents*.py`, `voice_agent_bridge.py`, `live_voice.py` | **Offline Demo · Experimental** | Offline bridge + `httpx.MockTransport` protocol checks. Separate manual Indus `v2` dashboard sim scored `2/3` (`ta-IN` & `en-IN` pass; `kn-IN` fail). | Kannada targeted retest (`1/1` auto-pass) still emitted an English closing (`End Conversation` origin unknown). `0` live Tests API runs; `APPROVED_VOICE_MANIFEST_SHA256 = None`. |
| 10 | **Token Factory** | `clef` / `glm5.3-flash` | `integrations/token_factory.py` | **Excluded (Audit Only)** | `0` live calls. Module retained live-blocked for audit only. | Separate hackathon eligibility unverified; excluded from active product claims. |
| 11 | **Indus Cowork** | Interactive MCP consumer | None | **Not Integrated** | `0` live calls; `0` wrappers. | No public app-to-Cowork client API; intentionally skipped to avoid dummy wrappers. |

## Important Verified Provider Details

- **Odia locale-code split:** `od-IN` on REST STT/TTS/Translate/Document AI vs. `or-IN` on Dictate (`/v2/dictate`).
- **Prism `confidence` vs. `probabilities[choice]`:** For `K` options, `confidence = (p_top - 1/K) / (1 - 1/K)`. Viveka AI gates strictly on raw `probabilities[choice]`.
- **Sarvam 105B reasoning budget:** Early smoke tests with small token limits exhausted budget during reasoning; setting `reasoning_effort="none"` and `max_tokens=512` resolved it while rejecting `finish_reason="length"`.
- **No programmatic credit-balance endpoint:** Public Sarvam API docs expose no balance query endpoint; spending controls therefore rely on durable pre-send reservations (Upstash Redis atomic Lua ledger on Render Free, or local `fcntl.flock` JSONL ledger on disk-backed runs) + owner dashboard verification.

## Primary Evidence References

- [`../PRODUCT-EVIDENCE.md`](../PRODUCT-EVIDENCE.md)
- [`PRISM_API_EVIDENCE.md`](PRISM_API_EVIDENCE.md)
- [`CP35-CONTENT-STUDIO-CLOSURE.md`](CP35-CONTENT-STUDIO-CLOSURE.md)
- [`CP33-L-B-VOICE-AGENT-EVALUATION.md`](CP33-L-B-VOICE-AGENT-EVALUATION.md)
- [`CP33-L-C-CONTENT-STUDIO-EVALUATION.md`](CP33-L-C-CONTENT-STUDIO-EVALUATION.md)
- [`v2/CP40-L-LIVE-VERIFICATION-REPORT.md`](v2/CP40-L-LIVE-VERIFICATION-REPORT.md)
- [`v2/cp41p-live-evidence/cp41p_sanitized_evidence.json`](v2/cp41p-live-evidence/cp41p_sanitized_evidence.json)
