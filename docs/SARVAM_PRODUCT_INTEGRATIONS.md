# ConformaIndic — Seven Sarvam Product Integrations

**Updated:** 2026-12-26 (IST) · **Live spending executed on Day 2:** `0` calls / `0` credits.

All 7 products form one coherent, fail-closed multilingual decision-reliability application:
`Voice (Saaras)` / `Document (Document AI)` / `Text` → optional `Translate` (isolated robustness path) → `Prism` (primary decision engine) + optional `Token Factory (clef)` (disagreement signal) → pure `decide()` + Mondrian conformal sets → `Sarvam 105B` (advisory explanation bound to contract) → `Bulbul` (spoken approved explanation).

> **Research 6 Target Reconciliation:** The approved 7-product target (proposed expansion outside frozen P0 `sarvam-prism`) is **Prism, Sarvam 105B, Saaras, Bulbul, Mayura, Document AI, and Dictate** (`NOT_IMPLEMENTED` pending explicit authorization). **Token Factory (`clef` / `glm5.3-flash`) is OPTIONAL and EXCLUDED** from the 7-product target; its existing offline adapter is preserved untouched and live-blocked.
>
> **Readiness vs Live Verification Discipline:** Offline adapters and deterministic `httpx.MockTransport` tests are **NOT** live product verification. Only **Sarvam Prism** has 1 verified authenticated live call (from Day 1, `kn-IN`). All other products remain `LIVE_PENDING_APPROVAL` (Dictate is `NOT_IMPLEMENTED`).

## 1. Product Summary Matrix

| # | Product | Model ID | Endpoint | Official PAYG Price (excl. GST) | Adapter Module | Offline Readiness | Live Verification |
|---|---|---|---|---|---|---|---|
| 1 | **Sarvam Prism** | `sarvam-prism` | `POST /v2/systemone` | ₹4.00 / 1M input tokens, ₹0 output | `integrations/prism.py` | `OFFLINE_ADAPTER_VERIFIED` | **`LIVE_SINGLE_CALL_VERIFIED` (1 `kn-IN` call, Day 1)** |
| 2 | **Sarvam 105B** | `sarvam-105b` | `POST /v2/chat/completions` | ₹10.00 in / ₹0.25 cached / ₹25.00 out per 1M | `integrations/sarvam_105b.py` | `OFFLINE_ADAPTER_VERIFIED` | `LIVE_PENDING_APPROVAL` (0 calls) |
| 3 | **Token Factory** | `clef` (opt. `glm5.3-flash`) | `POST /v2/systemone` | ₹20.00 / 1M input (`clef`), ₹0 output | `integrations/token_factory.py` | `OFFLINE_ADAPTER_VERIFIED` | `LIVE_PENDING_APPROVAL` (0 calls) · **Eligibility UNVERIFIED** |
| 4 | **Saaras v4** | `saaras:v4` | `POST /speech-to-text` | ₹0.49 / min (billed/sec) | `integrations/saaras.py` | `OFFLINE_ADAPTER_VERIFIED` | `LIVE_PENDING_APPROVAL` (0 calls) |
| 5 | **Bulbul v4 Flash** | `bulbul:v4-flash` | `POST /text-to-speech` | ₹2.00 / 1,000 chars | `integrations/bulbul.py` | `OFFLINE_ADAPTER_VERIFIED` | `LIVE_PENDING_APPROVAL` (0 calls) |
| 6 | **Mayura / Sarvam Translate** | `mayura:v1` / `sarvam-translate:v1` | `POST /translate` | ₹2.00 / 1,000 chars | `integrations/translate.py` | `OFFLINE_ADAPTER_VERIFIED` | `LIVE_PENDING_APPROVAL` (0 calls) |
| 7 | **Document AI (Sarvam Vision)** | `sarvam-vision-v1` | `POST /doc-ai/v1/job/parse` (+ status/results) | ₹0.50 / page | `integrations/doc_ai.py` | `OFFLINE_ADAPTER_VERIFIED` | `LIVE_PENDING_APPROVAL` (0 calls) |

## 2. Detailed Integration Verification (All 10 Requirements)

1. **Docs & Endpoints Verified (2026-12-26):** Every endpoint, model ID, auth error (`403` vs Doc AI **`401`**), Odia code (`od-IN` on all 4 REST/DocAI endpoints used here), and PAYG rate was fetched directly from `docs.sarvam.ai/*.md` and live unauthenticated `GET https://api.sarvam.ai/v2/models`.
2. **Legacy / Invalid Model Guards:**
   - Saaras rejects legacy `saaras:v3` (uses `saaras:v4`) and uses `timestamp_granularity` (not `with_timestamps`).
   - Document AI rejects `sarvam-vision` (only `sarvam-vision-v1` accepted) and rejects `output_format="markdown"` (only `html`/`md`/`json`).
   - Bulbul explicitly sets `bulbul:v4-flash` (never relies on implicit `bulbul:v3` default).
   - Sarvam Translate enforces `mode="formal"` and rejects `source_language_code="auto"`.
   - All adapters reject `or-IN` on endpoints that require `od-IN`.
3. **Typed Schemas & Isolated Adapters:** Each product has typed frozen request/response dataclasses and isolated `httpx` clients enforcing `allow_live=False` by default, hard call/job caps, zero silent retries, secret scrubbing, and `401`/`402`/`403` fail-closed handling.
4. **Domain-Specific Guardrails:**
   - **Sarvam 105B:** Post-validates advisory explanations (`validate_advisory_text()`) to reject prohibited guarantee claims or attempts to override `DecisionOutcome`.
   - **Token Factory:** Computes TVD and Jensen–Shannon divergence vs Prism; flags `disagreement = investigation signal ONLY`. **Separate hackathon scoring credit vs Prism/105B is UNVERIFIED.**
   - **Saaras:** Attaches audio SHA-256, detected language probability, and REST limitations (30s cap, no diarization, ASR noise uncalibrated) to `ResponseProvenance.transcript_provenance`.
   - **Bulbul:** Accepts `ApprovedSpeechScript` only (constructed from `DecisionResult` template or validated `AdvisoryExplanation`), never raw unapproved text; validates decoded base64 audio bytes.
   - **Translate:** Marks outputs with `path_tag="TRANSLATED_ROBUSTNESS_PATH"` and propagates `is_translated_input=True` so `decide()` blocks native-policy `ACCEPT`.
   - **Document AI:** Wraps extracted blocks in `UntrustedDocumentExtract` with control-char stripping, length cap, and prompt-injection pattern detection; `to_prism_state()` marks content `DISABLED_DATA_ONLY` so embedded instructions never enter Prism `instructions`.
5. **Fixture & Failure Tests:** Covered in `tests/test_integrations_7products.py` (happy-path fixtures, malformed JSON/missing fields, invalid base64, HTTP `401`/`402`/`403`/`422`/`429`, zero-retry verification, secret scrubbing, `LiveCallBlockedError`).
6. **Bounded Live Smoke-Test Plan:** Consolidated in [`docs/API_AUTHORIZATION_PROPOSAL.md`](API_AUTHORIZATION_PROPOSAL.md). Zero calls authorized until owner sign-off.
