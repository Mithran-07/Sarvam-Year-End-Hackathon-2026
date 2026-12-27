# ConformaIndic

**Uncertainty-Aware Reliability, Conformal Prediction & Human-Oversight Governance for India's Multilingual AI**  
*Sarvam AI Year-End Hackathon 2026 · Team ProDevs · App Release Baseline: `d44447f`*

[![Public Demo](https://img.shields.io/badge/Live%20Demo-Fixture--Only%20Keyless-087C6D)](https://conformaindic.streamlit.app)
[![Products](https://img.shields.io/badge/Sarvam%20Products-7%2F7%20Historical%20Smoke-172D2B)](#seven-product-integration-matrix)
[![Languages](https://img.shields.io/badge/Prism%20Locales-11%2F11%20Smoke%20(0%20Certified)-B45309)](#multilingual-scope-10-indian-languages--english)
[![Certification](https://img.shields.io/badge/Scientific%20Cert-OFF%20(APPROVED__PLAN__SHA256%3DNone)-64748B)](#current-certification-status--limitations)

---

## 60-Second Judge Tour

1. **The Problem:** When multilingual AI guesses wrong on Indian-language requests, **confident errors** trigger costly downstream actions (wrong alarms, transfers, orders, or escalations). Standard chatbots rarely tell systems *when not to answer*.
2. **Our Solution:** **ConformaIndic** checks full 60-intent probability vectors, separates raw probability from post-hoc rescaling, pairs **Mondrian conformal uncertainty** with **exact selective-risk screening**, and routes uncertain requests to **human review** — where neither LLM explanations nor dictated reviewer notes can override the deterministic verdict.
3. **Explore It Now (Zero API Key Needed):**
   - **Live Public App (Keyless Fixture-Only):** [`https://conformaindic.streamlit.app`](https://conformaindic.streamlit.app)
   - **98.8s Narrated Walkthrough Video (All 7 Products):** [Watch Demo Video](https://drive.google.com/file/d/1wGoBx1X9pW8Db4RmgYYacy3p2gUZycdK/view?usp=share_link)
   - **Seven-Product Evidence Guide:** [`PRODUCT-EVIDENCE.md`](PRODUCT-EVIDENCE.md) *(exact model IDs, source paths, verified symbols, video timestamps)*
4. **Honest Evidence Posture:**
   - **Public app:** Keyless **fixture-only** (`CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1`, **0 live API calls**).
   - **Historical smoke tests:** **7/7** targeted Sarvam products and **11/11** Prism locales smoke verified **individually** during private development (*NOT every product in every language, and NOT one chained live call*).
   - **Scientific certification:** **OFF** (`0/11` certified languages; `APPROVED_PLAN_SHA256 = None`).

---

## Statistical Reliability Methodology (Public Release vs. Private Research Design)

ConformaIndic never conflates three separate statistical quantities:

| Quantity | Definition | Role |
| --- | --- | --- |
| **Automation coverage ($\phi$)** | Fraction of requests auto-accepted | Maximize |
| **Selective risk ($R$)** | $P(\text{top-1 wrong} \mid \text{accepted})$ | Target $r^* = 5\%$, exact one-sided screening on disjoint `cal-B` |
| **Conformal set coverage** | $P(\text{true label} \in C(x))$ | Supporting uncertainty output, nominal $1 - \alpha = 90\%$ ($\alpha = 0.10$) |

- **Public application release (baseline `d44447f`):** Uses one-sided exact **Clopper–Pearson** binomial screening on disjoint `cal-B` under **i.i.d. within-language sampling**, alongside two-sided Wilson 95% held-out checks. Conformal set coverage does **not** bound accepted-decision error, and screening is **not** production certification.
- **Separate private research design (unpublished, unapproved):** Studies finite-frame hypergeometric screening over connected-component representative frames, keeping Clopper–Pearson and Wilson strictly as **required numerical co-guards**. No real benchmark samples have been drawn (`APPROVED_PLAN_SHA256 = None`).
- **Non-override & scaling rules:** Accepted recommendations **never** authorize external actions (`ExecutionAuthorization.can_execute_external_action = False`). Single positive scalar **temperature scaling (`T > 0`)** is strictly order-preserving ($q_i \propto p_i^{1/T}$): a **probability-quality ablation** (NLL, Brier, ECE) that **cannot** re-rank classes or raise top-1 accuracy.

![Illustrative Synthetic Methodology Figure — Non-Empirical and Uncertified](assets/synthetic_reliability_methodology.png)
*Illustrative synthetic values generated solely from deterministic simulation (`seed 20261226`, `EvidenceTag.SYNTHETIC`). Selective-risk bars show **point estimates on synthetic data** — NOT Sarvam API outputs, empirical benchmark results, or provider comparisons.*

---

## Seven-Product Integration Matrix

> **Scope Notice:** `LIVE_SMOKE_VERIFIED` reflects **individual, historical exploratory live API smoke verification** in the **exact tested locale(s) only** (not chained end-to-end live). The public URL executes **keyless fixture-only** with **zero live API calls**.

| Product | Exact Model | Role | Source Adapter | App Tab | Historical Smoke Scope | Key Safeguard |
| --- | --- | --- | --- | --- | --- | --- |
| **Sarvam Prism** | `sarvam-prism` | Primary 60-intent probability engine | `integrations/prism.py` | `Text`, `Language lab` | **40 calls** (`39` canonical 60-intent [`32` train pilot + `7` exploratory] + `1` Day-1 18-scenario `kn-IN`); **`11/11` locales** | Never pooled or certified; `APPROVED_PLAN_SHA256 = None` |
| **Sarvam 105B** | `sarvam-105b` | Advisory explanations of uncertain decisions | `integrations/sarvam_105b.py` | `Text` (checkbox) | `en-IN` · **3 attempts** (`2` earlier failures preserved + `1` pass) | `reasoning_effort="none"`, `max_tokens=512`; **never overrides verdict** |
| **Saaras v4 (STT)** | `saaras:v4` | Speech-to-text input with provenance | `integrations/saaras.py` | `Speech` | `kn-IN` · **1 call** *(owner non-native exploratory WAV)* | `requires_user_confirmation=True` |
| **Bulbul v4 Flash (TTS)** | `bulbul:v4-flash` | Spoken explanations from approved script | `integrations/bulbul.py` | `Text`, `Speech` | `kn-IN` · **1 call** (`227` chars) | `ApprovedSpeechScript`; **non-publication rule `C-04`** |
| **Mayura / Translate** | `mayura:v1` | Optional isolated translation branch | `integrations/translate.py` | `Translate` | `hi-IN → en-IN` · **1 call** *(standalone, isolated)* | `TRANSLATED_ROBUSTNESS_PATH` (`is_translated_input=True`) |
| **Document AI (Vision)** | `sarvam-vision-v1` | Untrusted async PDF parsing + scan | `integrations/doc_ai.py` | `Document` | `en-IN` · **1 job** (1-page synthetic PDF, **3 HTTP**) | `trusted=False`; injection quarantine; **8-day retention** |
| **Dictate** | `dictate-v1-2026-11-05` | Spoken reviewer correction notes | `integrations/dictate.py` | `Review + Dictate` | `or-IN` *(Odia split)* · **1 call** *(owner non-native WAV)* | `requires_user_confirmation=True`; `can_override_decision=False` |

*Excluded / suspended:* Token Factory (`clef` / `glm5.3-flash`) is excluded (audit-only, live-blocked); `7` optional Phase 3 cross-product split jobs remain `SUSPENDED_OPTIONAL_OUT_OF_SCOPE_FOR_CP25`; the remaining 4 Sarvam products are not integrated.

---

## System Architecture

```text
Native Input: Text  |  Voice (Saaras v4)  |  Document PDF (Document AI, untrusted / scanned)
                                  │
                                  │  (explicit human confirmation required)
                                  ├──► [OPTIONAL ISOLATED BRANCH — NOT chained live]
                                  │     Mayura Translate (TRANSLATED_ROBUSTNESS_PATH,
                                  │     is_translated_input=True; separate from native eval)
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

*Each integration adapter above was smoke verified individually in its tested locale(s) only; the diagram illustrates the architectural design, not a single executed live end-to-end chain.*

---

## Practical Multilingual Workflows (Command Center UI)

8 preserved workflows across 4 workspace areas (`1440×900`, `1280×800`, `768×1024`, `390×844`; `0px` horizontal overflow; zero external CDN requests; bundled Indic fallback fonts):

| Desktop `1440×900` — Reliability Workbench | Desktop `1440×900` — Multilingual Intelligence Lab |
| :---: | :---: |
| ![Desktop Analyze](docs/screenshots/desktop_1440_analyze.png) | ![Desktop Language Lab](docs/screenshots/desktop_1440_language_lab.png) |

| Desktop `1440×900` — Evidence & Policy Inspector | Desktop `1440×900` — Product Readiness |
| :---: | :---: |
| ![Desktop Evidence](docs/screenshots/desktop_1440_evidence_policy.png) | ![Desktop Readiness](docs/screenshots/desktop_1440_product_readiness.png) |

| Mobile `390×844` — Responsive Analyze View |
| :---: |
| ![Mobile Analyze](docs/screenshots/mobile_390_analyze.png) |

- **Analyze:** `Text`, `Speech`, `Document`, `Translate`, `Review + Dictate` (3 distinct curated deterministic fixtures per language; custom unmatched text displays an explicit *"not scored — Public Fixture-Only Demo"* notice).
- **Language lab:** Cached exploratory pilot slot (renders calm `MISSING` / `PRIVATE_EVIDENCE_NOT_INCLUDED` state on public checkouts; fails closed with `DIGEST_MISMATCH` if tampered) + synthetic reliability observatory.
- **Evidence & policy:** Complete decision trace, `APPROVED_PLAN_SHA256 = None`, `Execution authorization: Denied`, and unsigned hash trust-boundary notice.
- **Product readiness:** `7/7` historical live smoke adapters, `11/11` Prism smoke locales, `Fixture-only` mode badge.

---

## Multilingual Scope (10 Indian Languages + English)

- **Primary scientific evaluation scope (`4`, MASSIVE 1.1):** `kn-IN` (Kannada), `ta-IN` (Tamil), `hi-IN` (Hindi), `en-US` (English — mapped to `en-IN` on Sarvam REST). *Not yet held-out scored or certified.*
- **Exploratory application locales (`7`, always default to `REVIEW`):** `te-IN` (Telugu), `ml-IN` (Malayalam), `bn-IN` (Bengali; MASSIVE uses `bn-BD`), `mr-IN` (Marathi), `gu-IN` (Gujarati), `pa-IN` (Punjabi), `od-IN` (Odia — absent from MASSIVE 1.1, transparently flagged).
- **Verified Odia code split:** `od-IN` on REST STT/TTS/Translate/DocAI vs `or-IN` on Dictate (`/v2/dictate`).

---

## Verified Engineering Evidence

- **Reproducible offline suite (post-install):** Deterministic unit, adapter, governance, accessibility, and privacy tests run with **zero API key and zero network calls** once Python dependencies are installed.
- **Public release security hygiene:** `streamlit_app.py` strips `SARVAM_API_KEY`; `.gitignore` excludes `.env`, `/data/`, private ledgers/receipts, billing records, owner audio, and Bulbul audio; local SHA-256 digests check internal consistency only (origin unauthenticated).
- **Preserved audit trail:** Earlier failed smoke attempts (including 2 initial `Sarvam 105B` runs) remain transparently disclosed rather than filtered out.

---

## Quick Start (Offline After Dependency Installation · Zero API Key Needed)

Requires Python 3.11+. Installing dependencies requires internet access or pre-cached wheels; **all runtime steps below execute offline with zero API key**.

```bash
pip install -r requirements.txt   # online or local wheel cache

# 1. Launch the Public Fixture-Only Demo Command Center (offline)
streamlit run streamlit_app.py

# 2. Run the offline deterministic test suite
PYTHONPATH=src pytest -q

# 3. Run the 4-language CLI fixture demo (offline)
PYTHONPATH=src python3 -m conformaindic.demo --mode offline-fixture
```

---

## Current Certification Status & Limitations

- **`APPROVED_PLAN_SHA256 = None`** — zero scientific benchmark certification, zero certified `ACCEPT` authorizations, zero held-out scoring.
- **`S3-08`, `S3-09`, and `S3-10` remain `BLOCKED`** (provider revision stability, order/concurrency evidence, billing/auto-top-up verification, witnessed independent entropy transcript, and live execution clearance remain open).
- **No comparative provider claims:** ConformaIndic evaluates reliability governance and uncertainty routing, not unapproved model-ranking claims.
- **Data / media / IP constraints:** References **Amazon MASSIVE 1.1** (CC BY 4.0, FitzGerald et al. 2022; derived from SLURP, Bastianelli et al. 2020) — see [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md). Do **not** publish Bulbul audio (`C-04`); Document AI retains uploads for **8 days**; root **`LICENSE`** remains pending final hackathon IP clarification (`C-06` / `OD-6`).

---

## Key Documentation Index

- **CP25 Release & Submission:** [`docs/CP25-RELEASE-NOTES.md`](docs/CP25-RELEASE-NOTES.md) · [`docs/CP25-HACKATHON-SUBMISSION-UPDATE.md`](docs/CP25-HACKATHON-SUBMISSION-UPDATE.md) · [`docs/CP25-VERIFICATION-REPORT.md`](docs/CP25-VERIFICATION-REPORT.md)
- **CP20 Audits & Playbooks:** [`docs/CP20-R2-VERIFICATION-REPORT.md`](docs/CP20-R2-VERIFICATION-REPORT.md) · [`docs/CP20-R-PUBLIC-RELEASE-AUDIT.md`](docs/CP20-R-PUBLIC-RELEASE-AUDIT.md) · [`docs/CP20-LIVE-VERIFICATION-PLAYBOOK.md`](docs/CP20-LIVE-VERIFICATION-PLAYBOOK.md) · [`docs/CP20-PUBLIC-RELEASE-REVIEW.md`](docs/CP20-PUBLIC-RELEASE-REVIEW.md) · [`docs/CP20-HACKATHON-SUBMISSION-PACK.md`](docs/CP20-HACKATHON-SUBMISSION-PACK.md)
- **CP18 Command Center:** [`docs/CP18-IMPLEMENTATION-REPORT.md`](docs/CP18-IMPLEMENTATION-REPORT.md) · [`docs/CP18-INDEPENDENT-VERIFICATION.md`](docs/CP18-INDEPENDENT-VERIFICATION.md) · [`docs/CP18-FIGMA-DESIGN-MAPPING.md`](docs/CP18-FIGMA-DESIGN-MAPPING.md) · [`docs/CP18-DESIGN-SYSTEM.md`](docs/CP18-DESIGN-SYSTEM.md) · [`docs/CP18-ACCESSIBILITY-REPORT.md`](docs/CP18-ACCESSIBILITY-REPORT.md) · [`docs/CP18-DEMO-RUNBOOK.md`](docs/CP18-DEMO-RUNBOOK.md)
- **CP17-VR Pilot Audit & Governance:** [`docs/CP17-VR-REMEDIATION-REPORT.md`](docs/CP17-VR-REMEDIATION-REPORT.md) · [`docs/CP17-VR-PROTOCOL-DEVIATION-REGISTER.md`](docs/CP17-VR-PROTOCOL-DEVIATION-REGISTER.md) · [`docs/CP17-VR-RESERVE-TEST-PROPOSAL.md`](docs/CP17-VR-RESERVE-TEST-PROPOSAL.md) · [`docs/CP17-VR-OWNER-DECISION-REGISTER.md`](docs/CP17-VR-OWNER-DECISION-REGISTER.md)
- **Frozen Specs & Provenance:** [`specs/`](specs/) *(byte-for-byte unchanged)* · [`docs/CP17-R-FIXTURE-PROVENANCE.md`](docs/CP17-R-FIXTURE-PROVENANCE.md) · [`docs/CONFORMAINDIC-LANGUAGE-CAPABILITY-MATRIX.md`](docs/CONFORMAINDIC-LANGUAGE-CAPABILITY-MATRIX.md) · [`docs/RESEARCH_PROVENANCE.md`](docs/RESEARCH_PROVENANCE.md)
