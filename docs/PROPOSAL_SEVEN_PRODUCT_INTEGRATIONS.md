# Separate Proposal — Seven-Product Sarvam Integration Plan

**Status:** `PROPOSED_ONLY — REQUIRES SEPARATE OWNER APPROVAL`
**Precedence:** Per `21 — Approval Record (2026-12-26)`, **frozen P0 scope remains `sarvam-prism` only (`POST /v2/systemone`, 60-option `choice`).**

## 1. Scope Separation

- **Inside Frozen P0 (Authorized Architecture):** Product 1 — **Sarvam Prism** (`sarvam-prism`). Day 1 verified 1 live `kn-IN` call (18-scenario diagnostic); `src/pilot.py` preserves `48 calls / 5 credits` caps (not permission to resume live execution until blockers and authorization are resolved).
- **Proposed Day 2 Expansion (NOT Authorized Scope Expansion):** Products 2–7 below. Existing modules under `src/conformaindic/integrations/` are **live-blocked (`allow_live=False`) offline prototypes only** — they do **not** modify frozen P0 evaluation, do **not** execute network calls, and do **not** constitute live verified product usage.

## 2. Approved Seven-Product Target Configuration (Research 6 Reconciliation)

Per Research 5 `08` and Research 6 reconciliation, the approved target seven-product list is:
**Prism, Sarvam 105B, Saaras, Bulbul, Mayura, Document AI, and Dictate.**
**Token Factory (`clef` / `glm5.3-flash`) is OPTIONAL and EXCLUDED from the approved 7-product target.**

| # | Product | Model ID | Endpoint | Official PAYG Price (excl. GST) | Proposed Role (Non-P0) | Current State | Approval Gate |
|---|---|---|---|---|---|---|---|
| 1 | **Sarvam Prism** | `sarvam-prism` | `POST /v2/systemone` | ₹4.00 / 1M input, ₹0 output | Primary decision engine *(inside frozen P0)* | 1 Day 1 live `kn-IN` call | Frozen P0 pilot gate |
| 2 | **Sarvam 105B** | `sarvam-105b` | `POST /v2/chat/completions` | ₹10 in / ₹0.25 cached / ₹25 out per 1M | Advisory explanation referencing contract; never overrides `decide()` | Offline live-blocked prototype | Separate scope + API spend sign-off |
| 3 | **Saaras v4 (STT)** | `saaras:v4` | `POST /speech-to-text` | ₹0.49 / min | Raw voice transcription preserving provenance & REST limitations | Offline live-blocked prototype | Scope + spend sign-off |
| 4 | **Bulbul v4 Flash (TTS)** | `bulbul:v4-flash` | `POST /text-to-speech` | ₹2.00 / 1,000 chars | Spoken output from `ApprovedSpeechScript` only | Offline live-blocked prototype | Commercial audio license review + spend sign-off |
| 5 | **Mayura / Sarvam Translate** | `mayura:v1` / `sarvam-translate:v1` | `POST /translate` | ₹2.00 / 1,000 chars | Isolated `TRANSLATED_ROBUSTNESS_PATH` (never pooled with native P0) | Offline live-blocked prototype | Scope + spend sign-off |
| 6 | **Document AI (Sarvam Vision)** | `sarvam-vision-v1` | `POST /doc-ai/v1/job/parse` | ₹0.50 / page | Async extraction wrapped as untrusted, injection-scanned data (`401` auth) | Offline live-blocked prototype | Scope + spend sign-off |
| 7 | **Dictate** | `dictate-v1-2026-11-05` | `POST /v2/dictate` (clip ≤30s) | ₹0.50 / min (Odia: `or-IN`) | Finished user-facing text beside Saaras raw transcript | **`NOT_IMPLEMENTED` — awaiting explicit authorization** | Organizer points confirmation + implementation auth |
| *(opt.)* | *Token Factory (excluded)* | *`clef` / `glm5.3-flash`* | *`POST /v2/systemone`* | *₹20 / 1M input (`clef`)* | *Optional secondary disagreement signal only* | *Offline prototype preserved live-blocked; do not activate/extend* | *Excluded from approved 7-product target* |

## 3. Prerequisites Before Any Expansion Execution

1. Resolve frozen P0 pilot blockers (`src/pilot.py` live readiness, 2-decimal balance verification, credit-to-INR conversion rate).
2. Confirm organizer eligibility for Token Factory (`clef`) vs Prism/105B.
3. Review Sarvam ToS & Bulbul commercial audio licensing before public release or demo publishing.
4. Approve explicit bounded smoke-test budget in [`docs/API_AUTHORIZATION_PROPOSAL.md`](API_AUTHORIZATION_PROPOSAL.md) (Phase A = 9 calls, ~₹1.62 excl. GST).
5. Keep all P1/expansion outputs strictly tagged and excluded from frozen P0 headline metrics (`en-US`, `kn-IN`, `ta-IN`, `hi-IN`; `sarvam-prism`; 60 intents).
