# CP41-P — Live Playground, Document AI & Consolidated Live Approval Request

> **Status:** `READY_FOR_OWNER_LIVE_AUTHORIZATION`
> **Live requests dispatched in CP41-P:** **`0`**
> **Existing CP40-L exhausted ledgers untouched:** `<private-state-dir>/cp40_live_ledger_run2.jsonl` (`8/8`), `cp40_live_ledger.jsonl` (`2`).

## 1. What CP41-P Delivered

1. **Primary Live Playground (`PlaygroundScreen.tsx`):** Automatically defaults to **Live Sarvam API** when the backend reports `live_ready: true` and `calls_remaining.prism > 0`, falling back cleanly to Offline preview only when live is disabled or exhausted. Supports arbitrary multilingual text, real Prism predictions, Sarvam 105B advisory explanations, explicit clarification confirmation, receipts, and preserved uncertified `REVIEW` outcomes.
2. **Real Document AI Workflow (`POST /api/v2/live/document/extract`):**
   - Reuses existing verified `DocumentAIAdapter` (`sarvam-vision-v1`, `/doc-ai/v1/job/parse`, async submit + bounded polling, prompt-injection scanning).
   - Validates PDF/PNG/JPEG/WebP, max `10 MB`, explicit `consent_live_api` + `consent_document_processing`, `od-IN` mapping for Odia via `sarvam_locale_for`, pure in-memory handling (zero disk retention), durable ledger accounting under `"doc_ai"`, and zero retries.
   - Replaces static `"Document unavailable"` badge with interactive **Document (PDF / Image)** upload panel in Playground: extract → inspect/edit `UntrustedDocumentExtract` + view injection flags → **Load confirmed text into Playground →** Prism + 105B.
3. **Live Voice Pipeline:** Direct **Voice** button in Playground routes to `/voice` (existing Saaras STT → confirm transcript → Prism + 105B → Bulbul TTS → `<audio controls>` playback).
4. **Security & Isolation:** `live_server.py` enforces pre-body `LIVE_ACCESS_TOKEN` check before reading 14 MB audio/document JSON bodies, per-IP auth-failure throttling, concurrency semaphore, `fcntl.flock` durable ledger locking, finite INR spend cap, and secret scrubbing.

## 2. Consolidated Bounded Live Approval Request

| Step | Product | Exact Model | Endpoint | Test Scenario | Max Calls | Est. Max Cost |
|---|---|---|---|---|---:|---:|
| 1 | Sarvam Prism | `sarvam-prism` | `/v2/systemone` | 1 arbitrary EN text + 1 arbitrary TA/KN text (confirm canonical `prompt_sha256` & `expires_utc`) | `2` | ~₹0.20 est. |
| 2 | Sarvam 105B | `sarvam-105b` | `/v2/chat/completions` | Advisory explanations bound to Step 1 | `2` | ≤ ₹0.05 est. |
| 3 | Document AI | `sarvam-vision-v1` | `/doc-ai/v1/job/parse` | 1 clean non-sensitive 1-page PDF/PNG (≤ 10 MB) → extract → downstream Prism/105B | `1` job (≤ 8 HTTP polls) | ~₹0.50 est. |
| 4 | Saaras STT | `saaras:v4` | `/speech-to-text` | 1 non-sensitive clip ≤ 15s | `1` | ≤ ₹0.15 est. |
| 5 | Bulbul TTS | `bulbul:v4-flash` | `/text-to-speech` | Approved deterministic decision script (≤ 250 chars) | `1` | ≤ ₹0.50 est. |
| **Total** | **5 Core Products** | — | — | **Fresh ledger:** `<private-state-dir>/cp41p_live_ledger.jsonl` | **`7` logical calls (`14` HTTP max incl. DocAI polls)** | **Est. ≤ ₹1.50 (existing wallet only)** |

### Stop Conditions
- Stop immediately on HTTP `401`, `402`, `403`, unexpected balance drop (`> 2.00` credits), or session cap hit (`429`).
- Zero automatic retries, zero purchases/top-ups, zero pushes or public deployments without separate approval.
