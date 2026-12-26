# ConformaIndic — Product Implementation Summary (P4 + P5)

**Scope:** 11-language application registry & native-script offline resources (P4) + coherent 8-tab Streamlit product interface covering Workflows A–G and Readiness/Matrix (P5), integrated with Codex CP15 science & governance hardening.  
**Live API Spend:** **`0` new live API calls · `0` new credits** (Day 1 retains its single verified live `kn-IN` Prism call).  
**Scientific & Governance Status (CP15 Integrated):** `specs/` is untouched (`0` bytes modified). `src/conformaindic/science/` and `src/conformaindic/governance/` now include the reviewed CP15 Codex integration ([`CP15-INTEGRATION-REPORT.md`](CP15-INTEGRATION-REPORT.md)): **`APPROVED_PLAN_SHA256 = None`** (candidate plan [`candidate_frozen_p0_plan.json`](../results/candidate_frozen_p0_plan.json) digest `84857fb055eaa609d49ccf7f4feb169a2a86c1e71bb848d5efd00a656859ef93`, `CANDIDATE_UNAPPROVED`), mandatory `P0Calibration` replay in `decide()`, and fail-closed rejection (`STORED_VERDICT_MISMATCH`) in `verify_artifact_bundle()` for stored certified P0 `ACCEPT` verdicts lacking replay.

---

## 1. Architecture Overview

```text
User Input (11 languages: 10 Indian + English; native script rendered)
  ├── A · Text             ──> native utterance / 1-click demo
  ├── B · Speech           ──> Saaras v4 (offline fixture / upload) ─> [User Confirm Gate]
  ├── C · Document         ──> Document AI + Injection Scan        ─> [User Confirm Gate]
  └── D · Translate        ──> Mayura Translate (isolated TRANSLATED_ROBUSTNESS_PATH)
                                     │
                                     ▼
            Validated ProbabilityRecord (raw p_top ≠ rescaled confidence)
                                     │
                                     ▼
           Pure fail-closed decide() [A1 + CP15]  (routing-only, NO external execution)
             ├── Primary (4): APPROVED_PLAN_SHA256=None & P0Calibration replay required -> REVIEW
             ├── Exploratory (7): UNSUPPORTED_LANGUAGE -> REVIEW (NEVER certified)
             └── Translated: blocks native-policy certified ACCEPT
                                     │
             ┌───────────────────────┼───────────────────────┐
             ▼                       ▼                       ▼
  Sarvam 105B Explainer     Bulbul v4 Flash TTS     E · Review + Dictate
  (advisory only;           (ApprovedSpeechScript   (REVIEW/ABSTAIN only;
   never overrides verdict)  only; WAV fixture)      Odia -> or-IN; no override)

Independent Inspection & Audit:
  ├── F · Research Dashboard  (SYNTHETIC DEMONSTRATION; live metrics = NOT MEASURED)
  ├── G · Artifact Verifier   (verify_artifact_bundle(); unsigned origin-unauthenticated)
  └── Readiness & Matrix      (7 ratified products + 11×7 API mapping matrix)
```

---

## 2. Implemented Product Workflows (A–G)

| Workflow | Module Entry Points | Key Controls & Guardrails |
|---|---|---|
| **A · Multilingual Text Decision** | `run_workbench(input_pathway="text", ...)` | All 11 languages with native names & tier badge, 1-click native demo button, cached Day 1 live `kn-IN` single-call replay (disabled for other langs/taxonomies), Altair raw `p_top` bar chart, APS (primary) & LAC (comparator) uncertified preview sets, plain-language explanation card, Sarvam 105B advisory note. |
| **B · Speech-Assisted Decision** | `prepare_speech_intake()`, `run_workbench(input_pathway="voice_fixture", speech_confirmed=...)` | Audio intake (offline fixture or uploaded WAV/MP3/M4A/OGG), editable transcript preview, explicit **user confirmation checkbox defaulting to `False`** (raises `UserConfirmationRequiredError` if bypassed), optional Bulbul v4 Flash WAV playback from `ApprovedSpeechScript`. |
| **C · Document-Assisted Decision** | `prepare_document_intake()`, `run_workbench(input_pathway="document_fixture"|"document_injection_fixture", document_confirmed=...)` | Document extract preview (offline fixture or uploaded PDF/TXT/MD), automated prompt-injection scanner (`DISABLED_DATA_ONLY`), explicit **user confirmation checkbox defaulting to `False`** (raises `UserConfirmationRequiredError` if bypassed). |
| **D · Translation-Assisted Robustness** | `run_workbench(enable_translate=True, ...)` | Native-to-English Mayura Translate fixture on isolated `TRANSLATED_ROBUSTNESS_PATH` (`is_translated_input=True`). Never conflated with native benchmark; blocks native-policy certified `ACCEPT` (`TRANSLATED_INPUT_NOT_CERTIFIED_UNDER_NATIVE_POLICY`). |
| **E · Human Review + Dictate** | `prepare_dictation_review_note()` | Attaches `ReviewerDictationNote` via `DictateAdapter` (`MockTransport`, `allow_live=False`, `trust_env=False`) ONLY on `REVIEW`/`ABSTAIN`. Enforces Odia **`or-IN`**, Bengali **`bn-IN`**, English **`en-IN`**, `requires_user_confirmation=True`, `can_override_decision=False`, `can_execute_external_action=False`. |
| **F · Research Dashboard** | `run_synthetic_evaluation_dashboard()` | Prominent **`SYNTHETIC DEMONSTRATION`** badge, explicit **`NOT MEASURED`** status table for all empirical live metrics, explicit 4-primary vs 7-exploratory separation, baseline comparison (APS primary / LAC explicit `Secondary` comparator), temperature scaling probability-quality ablation, synthetic risk–coverage curves, frozen P0 claim-bar check (`claim_supported=False`, Bonferroni-adjusted **`Adj 98.3% CI Lower`** + `Desc 95% CI Lower` + `evidence_blocker`), and Clopper–Pearson power calculator (`0.05/3` option, default `m=363`). |
| **G · Artifact Verification** | `build_default_artifact_bundle()`, `build_default_manifest_receipt()`, `run_tamper_verification_scenarios()` | Displays `can_execute_external_action=False` receipt boundary, clean + 6 tamper detection scenarios via `verify_artifact_bundle()`, prominent **`INTERNAL_CONSISTENCY_VERIFIED_ORIGIN_UNAUTHENTICATED`** unsigned SHA-256 trust disclosure, and explicit **CP15 replay-limitation banner** (`verify_artifact_bundle()` lacks a `P0Calibration` injection interface and fails closed with `STORED_VERDICT_MISMATCH` on stored certified P0 `ACCEPT` verdicts). |

---

## 3. Ratified 7-Product Readiness (Honest Status)

| # | Product | Model ID | Adapter Status | Live Status | Live Calls |
|---|---|---|---|---|---|
| 1 | Sarvam Prism | `sarvam-prism` | `OFFLINE_ADAPTER_VERIFIED` | **`LIVE_SMOKE_VERIFIED`** | **1** *(Day 1 `kn-IN`, n=1)* |
| 2 | Sarvam 105B | `sarvam-105b` | `OFFLINE_ADAPTER_VERIFIED` | `LIVE_PENDING_APPROVAL` | 0 |
| 3 | Saaras v4 (STT) | `saaras:v4` | `OFFLINE_ADAPTER_VERIFIED` | `LIVE_PENDING_APPROVAL` | 0 |
| 4 | Bulbul v4 Flash (TTS) | `bulbul:v4-flash` | `OFFLINE_ADAPTER_VERIFIED` | `LIVE_PENDING_APPROVAL` | 0 |
| 5 | Mayura / Translate | `mayura:v1 \| sarvam-translate:v1` | `OFFLINE_ADAPTER_VERIFIED` | `LIVE_PENDING_APPROVAL` | 0 |
| 6 | Document AI (Vision) | `sarvam-vision-v1` | `OFFLINE_ADAPTER_VERIFIED` | `LIVE_PENDING_APPROVAL` | 0 |
| 7 | Dictate | `dictate-v1-2026-11-05` | `OFFLINE_ADAPTER_VERIFIED` | `LIVE_PENDING_APPROVAL` | 0 |

**Excluded (audit-only):** Token Factory (`clef` / `glm5.3-flash`) is excluded from the active 7-product target and absent from `PRODUCT_REGISTRY`, `app_service.py`, and `app.py`.

---

## 4. Grounded 5-Dimension Hackathon Readiness (Internal Goal: 44/50 — NOT Official Points)

> *Notice:* These internal readiness assessments are self-evaluations to guide engineering prioritization — **NOT** official hackathon judge scores. Empirical live items remain explicitly **`NOT MEASURED`**.

| Dimension | Current Offline Evidence | Gap to Internal 44/50 Goal |
|---|---|---|
| **1. Technical Depth & Rigor** | Strict fail-closed `decide()`, exact Clopper–Pearson screening, APS-primary Mondrian conformal engine, unsigned A2 tamper verification, `UserConfirmationRequiredError` intake gates, Option 3 leakage tooling. | Live held-out empirical calibration & coverage-recovery measurements (`NOT MEASURED`). |
| **2. Sarvam Ecosystem Breadth** | All 7 ratified products have verified offline `MockTransport` adapters incl. `DictateAdapter` (`or-IN`) + pre-send counting + secret scrubbing; zero Token Factory conflation. | Approved live smoke verification for products 2–7 (`0` calls executed). |
| **3. Indic Language Impact** | Full 11-language (10 Indian + English) native-script registry, localized UI strings, offline fixtures across Workflows A–E, explicit `bn-IN`/`bn-BD`, `od-IN`/`or-IN`, `en-US`/`en-IN` mappings. | Live multilingual smoke/pilot validation beyond `kn-IN` Prism n=1 (`NOT MEASURED`). |
| **4. Product Polish & Usability** | Responsive 8-tab Streamlit workbench (`app.py`), clear pill badges, Altair probability bars, plain-language decision cards, graceful empty/confirmation/error states, verified via `AppTest`. | Live browser screenshot review & final demo recording polish. |
| **5. Trust, Safety & Honesty** | Zero fabricated metrics (`NOT MEASURED` explicit), `SYNTHETIC DEMONSTRATION` badges, prompt-injection scan (`DISABLED_DATA_ONLY`), routing-only receipts (`can_execute_external_action=False`), unsigned origin disclosure. | Formal owner approval of live pilot gate, public deployment review, and IP/ToS check. |

---

## 5. Run & Verification Commands

```bash
# Run P4 + P5 + dataset + app tests (zero network)
PYTHONPATH=src /opt/anaconda3/bin/python3 -m pytest -vv \
  tests/test_dataset_and_multilingual.py \
  tests/test_app_and_service.py \
  tests/test_p4_p5_multilingual_app.py

# Run Day 1 offline CLI smoke demo
PYTHONPATH=src /opt/anaconda3/bin/python3 -m conformaindic.demo --mode offline-fixture

# Launch local Streamlit workbench (offline mode, zero API key required)
PYTHONPATH=src streamlit run src/conformaindic/app.py
```

**Observed integrated test result (2026-12-26, CP15):** **`486 passed, 0 failed, 0 skipped, 0 warnings in 27.94s`** across the full integrated suite (`443` baseline + `35` Codex `test_p0_science.py` + `8` new `test_cp15_integration.py`); offline CLI exit `0`; `src/pilot.py --balance-before 100.00 --dry-run` exit `0` (`32` planned calls, `prior=1`, `reserve=15`, `cap=48`). See [`CP15-INTEGRATION-REPORT.md`](CP15-INTEGRATION-REPORT.md), [`CANDIDATE-P0-PLAN-REVIEW.md`](CANDIDATE-P0-PLAN-REVIEW.md), [`CP16-INTEGRATED-VERIFICATION.md`](CP16-INTEGRATED-VERIFICATION.md), and [`CP17-LIVE-READINESS-PROPOSAL.md`](CP17-LIVE-READINESS-PROPOSAL.md).
