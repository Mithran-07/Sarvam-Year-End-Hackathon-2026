# ConformaIndic — Product Integration Evidence (`PRODUCT-EVIDENCE.md`)

> **ConformaIndic — Stop confident AI mistakes before they become real-world actions.**
>
> **Review Scope & Evidence Separation:**
> - **Public Deployed App ([`https://conformaindic.streamlit.app`](https://conformaindic.streamlit.app)):** Runs **strictly keyless and fixture-only** (`CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1`, `SARVAM_API_KEY` stripped, **zero live API calls**).
> - **Historical Exploratory Smoke Verification (`LIVE_SMOKE_VERIFIED`):** Executed privately during development **individually per product** in the **exact tested locale(s) below only** — *NOT* every product in every language, and *NOT* verified as a single live end-to-end chained call. Earlier failed attempts are preserved transparently.
> - **Seven-Product Walkthrough Video:** [`https://drive.google.com/file/d/1wGoBx1X9pW8Db4RmgYYacy3p2gUZycdK/view?usp=share_link`](https://drive.google.com/file/d/1wGoBx1X9pW8Db4RmgYYacy3p2gUZycdK/view?usp=share_link) (`ConformaIndic-7Product-Demo.mp4`, `98.80s`, `1920×1080`, genuine fixture-only app capture).
> - **Scientific Benchmark Certification:** **OFF** (`0/11` certified languages; `APPROVED_PLAN_SHA256 = None`; zero held-out benchmark scoring; private research gates remain `BLOCKED`).
> - **Privacy:** Intentionally omits raw provider outputs, private audio recordings, credentials, account balances, request IDs, and personal paths.

---

## 1. Seven-Product Evidence Table (Public Source Paths & Verified Symbols)

| # | Sarvam Product | Exact Model ID | Functional Contribution | Public Source Path & Verified References | Public App Workflow (`TAB_LABELS`) | Sanitized Historical Smoke Status (Individual Checks) | Demo Video Timestamp (`98.80s`) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | **Sarvam Prism** | `sarvam-prism` | Primary 60-intent probabilistic classifier returning validated probability vectors for uncertainty-aware routing (`ACCEPT` / `REVIEW` / `ABSTAIN`). | `src/conformaindic/integrations/prism.py` (`PrismDecisionAdapter`) · `src/conformaindic/prism_client.py` (`build_choice_request`, `canonical_sha256`) | **Text** (Tab 0) & **Language lab** (Tab 5) | `LIVE_SMOKE_VERIFIED` — **40 exploratory calls** (`39` canonical 60-intent: `32` train pilot [`kn-IN`, `ta-IN`, `hi-IN`, `en-US`] + `7` exploratory [`te-IN`, `ml-IN`, `bn-IN`, `mr-IN`, `gu-IN`, `pa-IN`, `od-IN`] + `1` separate 18-scenario `kn-IN` call). **`11/11` app locales.** Never pooled or certified. | `00:14 – 00:25` (`02_prism`: `Example 2`, competing intents → `REVIEW`) |
| 2 | **Sarvam 105B** | `sarvam-105b` | Plain-language advisory explanation of flagged/uncertain routing decisions; constrained by safety validator and cannot override verdicts. | `src/conformaindic/integrations/sarvam_105b.py` (`ExplanationRequest`, `AdvisoryExplanation`, `validate_advisory_text`, `parse_chat_explanation_response`, `Sarvam105BAdapter`) | **Text** (Tab 0 — advisory explanation checkbox) | `LIVE_SMOKE_VERIFIED` — `en-IN` only (`3` attempts: `2` earlier failed attempts preserved + `1` passing call with `reasoning_effort="none"`, `max_tokens=512`; `finish_reason="length"` rejected). | `00:51 – 01:01` (`06_105b`: non-overriding advisory banner framed) |
| 3 | **Saaras v4 (STT)** | `saaras:v4` | Speech-to-text transcription preserving transcript provenance and requiring explicit human confirmation before Prism routing. | `src/conformaindic/integrations/saaras.py` (`TranscriptionRequest`, `TranscriptResult`, `parse_stt_response`, `SaarasSTTAdapter`) | **Speech** (Tab 1) | `LIVE_SMOKE_VERIFIED` — `kn-IN` only (`1` call using private owner-recorded non-native exploratory WAV; `requires_user_confirmation=True`). Not native-speaker ASR benchmark evidence. | `00:25 – 00:34` (`03_saaras`: transcript confirmation workflow) |
| 4 | **Bulbul v4 Flash (TTS)** | `bulbul:v4-flash` | Synthesizes spoken explanations strictly from `ApprovedSpeechScript` text; never generates unapproved guarantees. | `src/conformaindic/integrations/bulbul.py` (`ApprovedSpeechScript`, `SpeechSynthesisResult`, `parse_tts_response`, `BulbulTTSAdapter`) | **Text** (Tab 0 — synthetic tone, no speech) & **Speech** (Tab 1) | `LIVE_SMOKE_VERIFIED` — `kn-IN` only (`1` call, `227` chars). **Non-publication rule `C-04`:** generated audio is not saved publicly or redistributed. | `01:10 – 01:20` (`08_bulbul`: offline WAV fixture & player framed) |
| 5 | **Mayura / Sarvam Translate** | `mayura:v1` *(adapter also documents `sarvam-translate:v1`)* | **Optional, isolated** translation-assisted robustness branch, kept strictly separate from native-script evaluation (`is_translated_input=True`). | `src/conformaindic/integrations/translate.py` (`TranslationRequest`, `TranslationResult`, `parse_translate_response`, `TranslateAdapter`) | **Translate** (Tab 3 — isolated `TRANSLATED_ROBUSTNESS_PATH` branch) | `LIVE_SMOKE_VERIFIED` — `hi-IN → en-IN` only (`1` call on `mayura:v1`; tested standalone as an isolated robustness path, not chained live end-to-end). | `00:43 – 00:51` (`05_mayura`: isolated robustness path badge) |
| 6 | **Document AI (Sarvam Vision)** | `sarvam-vision-v1` | Asynchronous document parsing (`parse → status → results`) wrapped as untrusted, prompt-injection-scanned input requiring confirmation. | `src/conformaindic/integrations/doc_ai.py` (`DocumentParseRequest`, `UntrustedDocumentExtract`, `sanitize_untrusted_text`, `parse_doc_ai_results`, `DocumentAIAdapter`, `DocumentAIPollExhaustedError`) | **Document** (Tab 2 — embedded injection demo + confirmation) | `LIVE_SMOKE_VERIFIED` — `en-IN` only (`1` job on a 1-page synthetic PDF, `3` HTTP requests; `trusted=False`; injection flags detected; **8-day provider retention** disclosed). | `00:34 – 00:43` (`04_docai`: untrusted text & injection toggle) |
| 7 | **Dictate** | `dictate-v1-2026-11-05` | Spoken human-reviewer correction notes on `REVIEW`/`ABSTAIN` cases; enforces verified Odia API split (`od-IN → or-IN`). | `src/conformaindic/integrations/dictate.py` (`DictateRequest`, `DictateResponse`, `ReviewerDictationNote`, `build_reviewer_dictation_note`, `parse_dictate_response`, `DictateAdapter`) | **Review + Dictate** (Tab 4) | `LIVE_SMOKE_VERIFIED` — `or-IN` only (Odia app locale `od-IN`; `1` call using private owner-recorded non-native exploratory WAV; `requires_user_confirmation=True`, `can_override_decision=False`). | `01:01 – 01:10` (`07_dictate`: reviewer confirmation & journey stepper) |

*Supporting demo scenes:* `00:00 – 00:14` Problem Statement (`01_problem`) · `01:20 – 01:29` Deterministic Reliability & Oversight (`09_governance`, **Evidence & policy**, Tab 6) · `01:29 – 01:38` Seven-Product & 11-Language Readiness (`10_readiness`, **Product readiness**, Tab 7).

*Excluded / suspended items:*
- **Token Factory (`clef` / `glm5.3-flash`):** Excluded from the 7-product target (`src/conformaindic/integrations/token_factory.py` retained live-blocked for audit only; `0` live calls).
- **Optional cross-product split jobs (`7`):** Formally suspended (`SUSPENDED_OPTIONAL_OUT_OF_SCOPE_FOR_CP25`).
- **Optional expansion tracks (CP35, NOT counted in the historical 7/7 table):** See §5 — Content Studio (`LIVE_API_VERIFIED_WITH_LIMITATIONS`, 1× 15s REST run), Voice Agents (offline bridge and separate dashboard simulations), and Indus Cowork (`NOT_EXECUTED`).

### Optional Expansion Tracks *(NOT Counted in Historical 7/7 Smoke Table)*

| Track | Source Adapter | Public UI Surface | Current Status | Explicit Safeguards & Holds |
| --- | --- | --- | --- | --- |
| **Content Studio (Dubbing)** | `src/conformaindic/integrations/content_studio.py` + `live_dubbing_15s.py` | **Product readiness** (Tab 7) | **`LIVE_API_VERIFIED_WITH_LIMITATIONS`** *(1× 15s REST run; 98.8s plan unexecuted — see §5)* | `en-IN → ta-IN`, preset voice `ishita` (`voice_cloning=False`), 10 requests after one blocked attempt (11/23 total) / `0` retries / `0.00` credit debit at displayed dashboard precision + `15s` free allowance consumed (single run only); media private (original preservation check failed, `publication = blocked`); **`APPROVED_DUBBING_MANIFEST_SHA256 = None`**, **`APPROVED_DUBBING_15S_MANIFEST_SHA256 = None`** for any new call |
| **Voice Agents** | `src/conformaindic/integrations/voice_agents.py` + `integrations/voice_agent_bridge.py` | **Product readiness** (Tab 7) | Offline fixture / bridge verified | Separate manual dashboard simulations v2 passed 2/3. Kannada closing switched to English and persisted on targeted automated retest. No live Tests API run or human consent; external execution disabled; **`APPROVED_VOICE_MANIFEST_SHA256 = None`** |

---

## 2. Offline Verification & Contract Tests (Public Repository)

After installing dependencies (`pip install -r requirements.txt` requires internet or local wheels), contract and governance verification runs **completely offline with zero API key and zero network calls**:

```bash
PYTHONPATH=src pytest -q tests/test_cp17r_endpoint_and_docai.py tests/test_cp20r_public_release.py tests/test_cp18_command_center.py
```

Key verified safeguards in the public codebase:
- **Offline mock clients:** `src/conformaindic/integrations/fixtures.py` (`make_prism_mock_client`, `make_sarvam_105b_mock_client`, `make_saaras_mock_client`, `make_bulbul_mock_client`, `make_translate_mock_client`, `make_doc_ai_mock_client`, `make_dictate_mock_client`).
- **Authoritative registry:** `src/conformaindic/integrations/registry.py` (`PRODUCT_REGISTRY`, `EXCLUDED_AUDIT_ONLY_PRODUCTS`).
- **Public entrypoint isolation:** `streamlit_app.py` strips `SARVAM_API_KEY` and enforces `CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1`.
- **Governance & non-override:** `ExecutionAuthorization.can_execute_external_action = False`; `APPROVED_PLAN_SHA256 = None`.

---

## 3. Statistical Methodology Scope: Public Release vs. Private Research Design

- **Public application release (baseline `d44447f`):** Implements one-sided exact **Clopper–Pearson** binomial selective-risk screening on disjoint `cal-B` at target $r^* = 5\%$ (assuming i.i.d. within-language sampling), paired with two-sided Wilson $95\%$ held-out checks and Mondrian conformal prediction sets ($\alpha = 0.10$) as supporting uncertainty outputs. Conformal coverage does **not** bound accepted-decision error.
- **Separate private research design (not published here; unapproved):** Explores finite-frame hypergeometric screening over MASSIVE 1.1 connected-component representative frames, keeping Clopper–Pearson and Wilson strictly as **required numerical co-guards**. No real benchmark samples have been drawn, and live execution remains blocked pending owner freeze and operational prerequisites.

---

## 4. Explicit Limitations & Open Gates

1. **Individual vs. chained verification:** Each of the 7 adapters was smoke verified **individually** in its listed locale(s) only. **No single live end-to-end chained request** (e.g., Speech → Translate → Prism → 105B → Bulbul → Dictate) has been executed live.
2. **Locale scoping:** Only **Sarvam Prism** was smoke tested across all `11/11` application locales. The other 6 products were smoke verified **only** in the single locale/pair listed in Section 1.
3. **Exploratory speech fixtures:** Private WAV recordings for `Saaras v4` and `Dictate` were owner-recorded non-native smoke fixtures — not native-speaker ASR benchmark data.
4. **Model revision & provider stability (`S3-08 BLOCKED`):** Historical smoke logs recorded `sarvam-prism` without an immutable model revision pin. Shuffled-option order evidence, concurrency evidence, and billing/auto-top-up verification remain open prerequisites before bulk benchmarking.
5. **No empirical benchmark claims (`S3-09` & `S3-10 BLOCKED`):** No witnessed entropy transcript, held-out benchmark score, or comparative provider performance claim exists. Local SHA-256 digests check internal consistency only (unauthenticated provider origin).
6. **Media, retention & IP terms:** Do **not** publish Bulbul-generated audio (`C-04`). Document AI retains uploads for **8 days**. Root `LICENSE` remains withheld pending final hackathon IP confirmation (`C-06`).
7. **Public baseline vs. CP35-R branch:** Live `origin/main` is currently anchored at CP35 `7aa51927f4adfdd8a7848cd9e66eb6de4ee2e05e` (built atop CP34 `df30dec48c48b7f2aeef1a8235a0ba2f57985caa` and frozen CP25 core `d44447fab310d406a63bedbb41ea098e51412179`). CP35-R public-release corrections sit on isolated branch `cp35r-public-release` awaiting owner push approval.

---

## 5. CP35 / CP35-R — Voice Agents & Content Studio Integration Status *(Isolated Branch `cp35r-public-release`)*

> **Honesty invariant:** Original **7/7 live-smoke-verified runtime products** remain unchanged. **Content Studio (`POST /dubbing/jobs`)** is now **`LIVE_API_VERIFIED_WITH_LIMITATIONS`** (single `15s` `en-IN → ta-IN` REST API execution; media stays private pending rights review). **Voice Agents** remains **`OFFLINE_VERIFIED / LIVE_BLOCKED`** for integrated execution. Separate dashboard simulations are documented in [CP33-L-B](docs/CP33-L-B-VOICE-AGENT-EVALUATION.md).

| Product | Code Modules Added | Official Integration Mechanism | Status | Live Evidence / Gate |
| --- | --- | --- | --- | --- |
| **Content Studio (Dubbing)** | `integrations/content_studio_workflow.py` + `live_dubbing_15s.py` + `Product readiness` workbench | Async REST `POST /dubbing/jobs` (`editor_flow=false`, `voice_cloning=false`, exact AWS S3 host allowlist, `10` requests + `1` blocked attempt [`11/23` total], `0` retries) | **`LIVE_API_VERIFIED_WITH_LIMITATIONS`** | `1` completed `15s` `en-IN → ta-IN` job (`15.0s` Tamil MP4 + SRT, owner audio accepted, `0.00` credit debit at displayed precision / `15s` free allowance consumed; original auto-check `false` preserved; `98.8s` plan unexecuted; `publication = blocked`) |
| **Voice Agents (Samvaad)** | `integrations/voice_agent_bridge.py` + `Product readiness` interactive simulator | `@sarvam/voice-agents-embed` + Tests API `apps.sarvam.ai/api/evals/v1/{org_id}/{workspace_id}/test-suites` | **Offline Code: `VERIFIED`** · **Live API: `BLOCKED`** | `APPROVED_VOICE_MANIFEST_SHA256 = None` · No authorized live Tests API run. Manual v2 dashboard simulations passed 2/3, with the Kannada closing issue unresolved. |
| **Indus Cowork** | None | Interactive MCP consumer (no public app-to-Cowork client API) | **`NOT EXECUTED`** | Skipped — no dummy wrapper |

See [`docs/CP35-R-INTEGRATION-AND-DISPOSITION.md`](docs/CP35-R-INTEGRATION-AND-DISPOSITION.md), [`docs/CP35-RELEASE-AND-SUBMISSION-PACKAGE.md`](docs/CP35-RELEASE-AND-SUBMISSION-PACKAGE.md), [`docs/CP35-CONTENT-STUDIO-CLOSURE.md`](docs/CP35-CONTENT-STUDIO-CLOSURE.md), and [`docs/CP35-INTEGRATION-REPORT.md`](docs/CP35-INTEGRATION-REPORT.md) for the CP35-R patch disposition, release path, copy-ready submissions, verified closure details, and Voice Agents approval packet.
