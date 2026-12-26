# ConformaIndic

**Statistical Reliability, Mondrian Conformal Uncertainty & Decision Governance for India's Multilingual AI Ecosystem**  
*Sarvam AI Year-End Hackathon 2026 · Team ProDevs · Open Initiative*

> **Status (CP25 Submission Readiness — Historical Exploratory Live Smoke Verified · Public App Keyless Fixture-Only):**
> - **Historical Live API Smoke Verification (`LIVE_SMOKE_VERIFIED` — Exploratory Only):** **7/7** ratified Sarvam products historically smoke verified via live API calls in **specific tested locales only** (*NOT* every product tested in every language), and **11/11** Prism application languages smoke tested (**10 Indian languages + English**; **4 primary scientific evaluation languages**: `kn-IN`, `ta-IN`, `hi-IN`, `en-US`).
> - **Sarvam Prism Call Reconciliation:** **39 canonical 60-intent calls** (**32** Phase 1 MASSIVE 1.1 `train` pilot + **7** Phase 3 exploratory) + **1 separate Day-1 18-scenario `kn-IN` call** = **40 total exploratory calls** (kept explicitly separate; **never pooled or certified**).
> - **Current Public Deployed App ([`https://conformaindic.streamlit.app`](https://conformaindic.streamlit.app)):** Runs **strictly keyless fixture-only execution** (`CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1`, `SARVAM_API_KEY` stripped, **zero live API calls**, **zero credit exposure**, **zero scientific certification**). Historical live smoke results are **distinct** from what the live public URL executes.
> - **Frozen Scientific Governance:** **`APPROVED_PLAN_SHA256 = None`** (unapproved). Zero certified `ACCEPT` claims. Zero held-out benchmark scoring executed. `specs/` preserved unchanged byte-for-byte.
> - **Scope Boundaries:** The **7 optional Phase 3 cross-product split jobs** remain formally suspended (`SUSPENDED_OPTIONAL_OUT_OF_SCOPE_FOR_CP25`); **Token Factory** remains excluded (audit-only); the **remaining 4 Sarvam products** are not integrated in CP25; and root **`LICENSE`** remains pending owner IP/ToS clarification (`C-04` / `C-06` / `OD-6`).
> - **Frontend:** **CP18 Premium Reliability Command Center** — Streamlit `1.58` workbench implementing the Figma design system (`kIIQmzEUWju0AhETA3mZ62`), verified across `1440×900`, `1280×800`, `768×1024`, and `390×844` with `0px` horizontal overflow, `0` console errors, `0` external CDN requests, and crisp Indic-script rendering.

---

## Live Public Demo vs. Historical Exploratory Verification

| Surface | Execution Mode | Live API Calls | Certification |
| --- | --- | --- | --- |
| **Public Deployed App** (`https://conformaindic.streamlit.app`) | **Keyless fixture-only** (`streamlit_app.py`, `SARVAM_API_KEY` stripped) | **`0`** (zero runtime provider calls) | **None** (`APPROVED_PLAN_SHA256 = None`) |
| **Historical Smoke Verification** (private offline-archived runs) | Recorded exploratory checks for **7/7** ratified products & **11/11** Prism locales | **40 Prism** (`39` canonical + `1` Day-1) + **8 Phase-2/retest** product attempts (details below) | **Exploratory only — NOT scientific certification** |

---

## CP18 Premium Reliability Command Center

| Desktop `1440×900` — Reliability Workbench | Desktop `1440×900` — Multilingual Intelligence Lab |
| :---: | :---: |
| ![Desktop Analyze](docs/screenshots/desktop_1440_analyze.png) | ![Desktop Language Lab](docs/screenshots/desktop_1440_language_lab.png) |

| Desktop `1440×900` — Evidence & Policy Inspector | Desktop `1440×900` — Product Readiness |
| :---: | :---: |
| ![Desktop Evidence](docs/screenshots/desktop_1440_evidence_policy.png) | ![Desktop Readiness](docs/screenshots/desktop_1440_product_readiness.png) |

| Mobile `390×844` — Responsive Analyze View |
| :---: |
| ![Mobile Analyze](docs/screenshots/mobile_390_analyze.png) |

- **4 Figma Workspace Areas + 8 Preserved Workflows:** `Text`, `Speech`, `Document`, `Translate`, `Review + Dictate`, `Language lab`, `Evidence & policy`, and `Product readiness`.
- **Offline-first & Accessible:** Local-first `DM Sans` + Indic `Noto Sans` / macOS Indic fallback stack, `:focus-visible` outlines, `prefers-reduced-motion`, crisp bundled Material Symbols icons, zero external CDN requests, zero temporary Figma URLs.
- **Public Fixture-Only Demo Mode:** Public checkouts and the deployed URL launch directly into **Public Fixture-Only Demo** mode (zero `SARVAM_API_KEY`, zero live API calls). Each language exposes **3 distinct curated deterministic examples** switching probability vectors, margins, and cutoff outcomes; entering unmatched custom text displays an explicit honesty notice (*"Custom text not scored — Public Fixture-Only Demo"*).
- **Cached Exploratory Prism Pilot (Private Mode vs Public Checkout):** *"Cached exploratory Prism pilot — MASSIVE 1.1 train — six matched items — no certification."* On verified private local files, displays unique language-item pair summaries, fixed diagnostic-only thresholds (`0.80`–`0.95`), repeatability, and client latency. In a public/clean checkout where private files are excluded, the UI renders a calm, friendly **missing-private-evidence** notice (`MISSING`, `PRIVATE_EVIDENCE_NOT_INCLUDED`, zero `st.error`, zero pilot metrics, no CP17-V badge); modified/tampered files fail closed loudly with `DIGEST_MISMATCH`.

---

## Framing & Scientific Discipline

ConformaIndic never conflates three distinct quantities:

| Quantity | Definition | Role |
|---|---|---|
| **Automation coverage ($\phi$)** | Fraction of requests auto-accepted | Maximize |
| **Selective risk ($R$)** | $P(\text{top-1 wrong} \mid \text{accepted})$ | Target $r^* = 5\%$, exact one-sided Clopper–Pearson screening on disjoint `cal-B` |
| **Conformal set coverage** | $P(\text{true label} \in C(x))$ | Supporting uncertainty output, nominal $1 - \alpha = 90\%$ ($\alpha = 0.10$) |

Conformal set coverage does **not** bound accepted-decision error. Statistical screening under i.i.d. within-language sampling is **not** production certification. Accepted recommendations **never** authorize external actions (`ExecutionAuthorization.can_execute_external_action = False`). Single positive scalar **temperature scaling (`T > 0`, Architecture B)** is strictly order-preserving (`q_i ∝ p_i^(1/T)`): it is a **probability-quality ablation** (NLL, Brier, ECE) and **cannot** re-rank classes or improve top-1 classification accuracy. No unapproved comparative accuracy claims are made.

---

## Architecture Overview

```text
Input: Text  |  Voice (Saaras v4)  |  Document PDF (Document AI, untrusted/injection-scanned)
                                  │
                                  ▼  (explicit confirmation + optional isolated path)
                   Mayura / Sarvam Translate (is_translated_input=True)
                                  │
                                  ▼
     Sarvam Prism (/v2/systemone)  [live-blocked unless explicitly authorized]
                                  │
                                  ▼
  Validated ProbabilityRecord  ──  Raw p_top separated from rescaled `confidence`
                                  │
                                  ▼
  Pure decide() [A1] + Mondrian Conformal (APS primary / LAC comparator) + Clopper–Pearson
  • Default-escalate: ACCEPT | REVIEW | ABSTAIN + reason codes + version bindings
  • Routing-only: ExecutionAuthorization(can_execute_external_action=False)
                                  │
                  ┌───────────────┴───────────────┐
                  ▼                               ▼
   Sarvam 105B Advisory Explainer      Minimal A2 Artifact Verifier
   (bound to contract; no override;    (unsigned SHA-256; internal
    reasoning_effort="none" default;    consistency only — unauthenticated)
    finish_reason='length' rejected)
                  │
                  ▼
     Bulbul v4 Flash (TTS)  ──  Human Review + Dictate (or-IN Odia split)
     (ApprovedSpeechScript only;        (can_override_decision=False)
      non-publication rule applies)
```

---

## Quick Start (Clean Checkout · 100% Offline — Zero API Key Needed)

Requires Python 3.11+.

```bash
pip install -r requirements.txt

# 1. Launch the Public Fixture-Only Demo Command Center (no PYTHONPATH required)
streamlit run streamlit_app.py

# 2. Run the offline deterministic test suite
PYTHONPATH=src pytest -q

# 3. Run Day 1 CLI 4-language scenario demo (offline synthetic fixtures)
PYTHONPATH=src python3 -m conformaindic.demo --mode offline-fixture
```

See [`docs/CP18-DEMO-RUNBOOK.md`](docs/CP18-DEMO-RUNBOOK.md) for the 5-minute judge walkthrough and [`docs/CP25-VERIFICATION-REPORT.md`](docs/CP25-VERIFICATION-REPORT.md) for CP25 verification evidence.

---

## Multilingual Scope (10 Indian Languages + English)

All **11/11** application languages have historical **Sarvam Prism** exploratory smoke verification (`LIVE_SMOKE_VERIFIED` on **Prism only**). Non-Prism products were smoke verified **only** in the specific locales listed in the product table below — **NOT** every product in every language.

- **Primary scientific evaluation benchmark (4, in MASSIVE 1.1):** `kn-IN` (Kannada), `ta-IN` (Tamil), `hi-IN` (Hindi), `en-US` (English — mapped to `en-IN` on Sarvam REST services). *Not yet held-out scored or scientifically certified.*
- **Exploratory application languages (7, always default to `REVIEW`):** `te-IN` (Telugu), `ml-IN` (Malayalam), `bn-IN` (Bengali; MASSIVE provides `bn-BD`), and `mr-IN` (Marathi), `gu-IN` (Gujarati), `pa-IN` (Punjabi), `od-IN` (Odia — **absent from MASSIVE 1.1**, transparently flagged).
- **Odia code split enforced:** `od-IN` on REST STT / TTS / Translate / Document AI vs `or-IN` on Dictate (`/v2/dictate`).

---

## Ratified Seven-Product Status (Historical Exploratory Smoke Only)

> **Scope Warning:** Every `LIVE_SMOKE_VERIFIED` status below reflects **historical, exploratory live API smoke verification** in the **exact tested locale(s) only**. It does **not** mean every product was tested in every language, and the **current public deployed app** (`https://conformaindic.streamlit.app`) runs **keyless fixture-only** with **zero live API calls**.

| Product | Model | Tested Locale(s) (Historical Smoke) | Historical Attempts | Key Safeguards & Notes |
|---|---|---|---|---|
| **Sarvam Prism** | `sarvam-prism` | All **11** app locales (`kn-IN`, `ta-IN`, `hi-IN`, `en-US` primary + `te-IN`, `ml-IN`, `bn-IN`, `mr-IN`, `gu-IN`, `pa-IN`, `od-IN` exploratory) | **40** (`39` canonical 60-intent: `32` Phase 1 `train` pilot + `7` Phase 3 exploratory; plus `1` separate Day-1 18-scenario `kn-IN` call) | Kept explicitly separate; **never pooled or certified**; `APPROVED_PLAN_SHA256 = None` |
| **Sarvam 105B** | `sarvam-105b` | `en-IN` | **3** (`2` historical failures preserved + `1` passed v2) | Defaults to `reasoning_effort="none"`, `max_tokens=512`; **never overrides verdict**; `finish_reason="length"` rejected; usage-accounting preserved on validation errors (`UNKNOWN` vs `MEASURED`) |
| **Saaras v4 (STT)** | `saaras:v4` | `kn-IN` | **1** | Owner non-native exploratory WAV (smoke only); `requires_user_confirmation=True`; never treated as native-speaker ASR benchmark evidence |
| **Bulbul v4 Flash (TTS)** | `bulbul:v4-flash` | `kn-IN` | **1** | `ApprovedSpeechScript` only; **non-publication rule (`C-04`)** — do NOT publish or redistribute generated audio |
| **Mayura / Translate** | `mayura:v1` | `hi-IN -> en-IN` | **1** | Isolated robustness path (`TRANSLATED_ROBUSTNESS_PATH`, `is_translated_input=True`) |
| **Document AI (Vision)** | `sarvam-vision-v1` | `en-IN` | **1** job (1-page synthetic PDF / **3 HTTP requests**) | `trusted=False` (`UntrustedDocumentExtract`); prompt-injection quarantine (`DISABLED_DATA_ONLY`); **8-day provider retention** |
| **Dictate** | `dictate-v1-2026-11-05` | `or-IN` *(Odia split)* | **1** | Owner non-native exploratory WAV (smoke only); `requires_user_confirmation=True`; `can_override_decision=False` |
| *Token Factory (excluded)* | *`clef` (opt. `glm5.3-flash`)* | *None* | *`0`* | *Excluded from active 7-product target (audit-only, live-blocked)* |

**Out-of-scope / suspended items:**
- The **7 optional Phase 3 cross-product split jobs** (`p3-dictate-bn`, `p3-translate-bn`, `p3-saaras-od`, `p3-bulbul-od`, `p3-translate-od`, `p3-doc-ai-od`, `p3-dictate-or`) are formally suspended at the execution boundary as **`SUSPENDED_OPTIONAL_OUT_OF_SCOPE_FOR_CP25`** and require explicit renewed owner authorization before any dispatch.
- The **remaining 4 Sarvam products** outside the ratified 7-product target are **not** integrated in CP25.

---

## Key Documentation

### CP25 — Reconciled Release & Submission Documentation
- [`docs/CP25-RELEASE-NOTES.md`](docs/CP25-RELEASE-NOTES.md) — Summary of CP21 → CP25 changes (code hardening, historical smoke reconciliation, Phase 3 optional suspension, public app posture)
- [`docs/CP25-HACKATHON-SUBMISSION-UPDATE.md`](docs/CP25-HACKATHON-SUBMISSION-UPDATE.md) — Copy-pasteable hackathon portal fields and honest exploratory/keyless disclosures
- [`docs/CP25-VERIFICATION-REPORT.md`](docs/CP25-VERIFICATION-REPORT.md) — CP25-A/B/C/D/E evidence, privacy exclusions, and open governance items

### CP20 — Release Audit & Playbooks
- [`docs/CP20-R2-VERIFICATION-REPORT.md`](docs/CP20-R2-VERIFICATION-REPORT.md) — Earlier CP20-R2 clean-checkout verification baseline (pre-Phase-2/3 historical smoke)
- [`docs/CP20-R-PUBLIC-RELEASE-AUDIT.md`](docs/CP20-R-PUBLIC-RELEASE-AUDIT.md) — Git history audit, redaction policy, and Streamlit Community Cloud checklist
- [`docs/CP20-LIVE-VERIFICATION-PLAYBOOK.md`](docs/CP20-LIVE-VERIFICATION-PLAYBOOK.md) — Billing safeguards and live verification procedure
- [`docs/CP20-PUBLIC-RELEASE-REVIEW.md`](docs/CP20-PUBLIC-RELEASE-REVIEW.md) — Attribution, licensing, and `.gitignore` hardening review
- [`docs/CP20-HACKATHON-SUBMISSION-PACK.md`](docs/CP20-HACKATHON-SUBMISSION-PACK.md) — Earlier CP20 submission pack (superseded by [`docs/CP25-HACKATHON-SUBMISSION-UPDATE.md`](docs/CP25-HACKATHON-SUBMISSION-UPDATE.md))

### CP18 — Reliability Command Center
- [`docs/CP18-IMPLEMENTATION-REPORT.md`](docs/CP18-IMPLEMENTATION-REPORT.md) · [`docs/CP18-INDEPENDENT-VERIFICATION.md`](docs/CP18-INDEPENDENT-VERIFICATION.md) · [`docs/CP18-FIGMA-DESIGN-MAPPING.md`](docs/CP18-FIGMA-DESIGN-MAPPING.md) · [`docs/CP18-DESIGN-SYSTEM.md`](docs/CP18-DESIGN-SYSTEM.md) · [`docs/CP18-ACCESSIBILITY-REPORT.md`](docs/CP18-ACCESSIBILITY-REPORT.md) · [`docs/CP18-DEMO-RUNBOOK.md`](docs/CP18-DEMO-RUNBOOK.md)

### CP17-VR — Independent Pilot Audit & Governance
- [`docs/CP17-VR-REMEDIATION-REPORT.md`](docs/CP17-VR-REMEDIATION-REPORT.md) · [`docs/CP17-VR-PROTOCOL-DEVIATION-REGISTER.md`](docs/CP17-VR-PROTOCOL-DEVIATION-REGISTER.md) · [`docs/CP17-VR-RESERVE-TEST-PROPOSAL.md`](docs/CP17-VR-RESERVE-TEST-PROPOSAL.md) · [`docs/CP17-VR-OWNER-DECISION-REGISTER.md`](docs/CP17-VR-OWNER-DECISION-REGISTER.md)

### Frozen Specifications & Core Architecture
- [`specs/`](specs/) — Frozen P0 scientific specification & amendment (preserved byte-for-byte)
- [`docs/CP17-R-FIXTURE-PROVENANCE.md`](docs/CP17-R-FIXTURE-PROVENANCE.md) — Synthetic PDF provenance, Bulbul non-publication rule, and speech consent/amendment rules
- [`docs/CONFORMAINDIC-LANGUAGE-CAPABILITY-MATRIX.md`](docs/CONFORMAINDIC-LANGUAGE-CAPABILITY-MATRIX.md) — Complete 11-language × 7-product API mapping (`bn-IN`/`bn-BD`, `od-IN`/`or-IN`, `en-US`/`en-IN`)
- [`docs/RESEARCH_PROVENANCE.md`](docs/RESEARCH_PROVENANCE.md) — Primary sources & zero-reuse attestation

---

## Attribution, Licensing & Security

- References **Amazon MASSIVE 1.1** (CC BY 4.0, FitzGerald et al. 2022; derived from SLURP, Bastianelli et al. 2020). See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) for full dataset, dependency, media, and licensing notices.
- **Public Offline Demo Entrypoint:** [`streamlit_app.py`](streamlit_app.py) (strips `SARVAM_API_KEY`, runs Public Fixture-Only Demo mode with friendly missing-private-evidence state and fail-closed tamper handling).
- **Sarvam ToS & Hackathon IP Release Gate (`C-06` / `OD-6`):** Adding a root **`LICENSE`** file remains **pending owner verification** of Sarvam AI Terms of Service / API EULA, Bulbul audio non-redistribution (`C-04`), and Sarvam AI Year-End Hackathon 2026 IP/publication rules. Do **not** assume an open-source license grant for original repository code until a root `LICENSE` file is approved and committed. See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) §4.
- **Privacy & Secret Hygiene:** `.env`, API keys, top-level `/data/`, private pilot/exploratory logs, ledgers, checkpoints, billing observations, locks, owner speech recordings (`results/fixtures/owner_speech_*.wav`, `results/fixtures/originals/*.m4a`), Bulbul generated audio, and private backups are excluded via `.gitignore`.
- **Unsigned Hash Trust Model:** Local SHA-256 hashes verify **internal consistency only** — **provider origin is unauthenticated**.
- **Media / Retention Constraints:** Do **not** publish Bulbul-generated audio (`C-04` / `C-06` open). Document AI retains uploaded documents for **8 days** (use only zero-PII synthetic fixtures).
