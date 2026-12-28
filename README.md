# ConformaIndic

**ConformaIndic — Stop confident AI mistakes before they become real-world actions.**  
*Uncertainty-Aware Reliability, Conformal Prediction & Human-Oversight Governance for India's Multilingual AI · Sarvam AI Year-End Hackathon 2026 · Team ProDevs*

[![Public Demo](https://img.shields.io/badge/Public%20Demo-Fixture--Only%20Keyless-087C6D)](https://conformaindic.streamlit.app)
[![Products](https://img.shields.io/badge/Sarvam%20Products-7%2F7%20Historical%20Smoke-172D2B)](#product-integration-evidence-table)
[![Languages](https://img.shields.io/badge/Prism%20Locales-11%2F11%20Smoke%20(0%20Certified)-B45309)](#multilingual-scope-10-indian-languages--english)
[![Certification](https://img.shields.io/badge/Scientific%20Cert-OFF%20(APPROVED__PLAN__SHA256%3DNone)-64748B)](#current-certification-status--limitations)

---

## Why ConformaIndic Matters

When multilingual AI guesses wrong on Indian-language requests, **confident errors** trigger costly downstream actions — wrong alarms, transfers, orders, or escalations. Standard chat interfaces rarely tell systems *when not to answer*.

**ConformaIndic** checks full 60-intent probability vectors, separates raw model probability from post-hoc rescaling, pairs **Mondrian conformal uncertainty** with **exact selective-risk screening**, and routes uncertain requests to **human review** — where neither LLM explanations nor dictated reviewer notes can override the deterministic verdict, and routing never grants automatic external action authority (`can_execute_external_action = False`).

---

## 60-Second Judge Walkthrough

*(Full step-by-step guide: [`docs/CP33-P-JUDGE-WALKTHROUGH.md`](docs/CP33-P-JUDGE-WALKTHROUGH.md) · Uncoached usability procedure: [`docs/CP33-P-USABILITY-PROTOCOL.md`](docs/CP33-P-USABILITY-PROTOCOL.md))*

1. **0:00–0:10 — Onboarding & Honest Scope (`Home`):** Open the app (zero API key needed). Confirm above-the-fold disclosures: `Offline fixture demo · No external actions`, zero live calls, scientific certification off. Try typing any custom request and press **Enter** — ConformaIndic honestly shows `Unavailable in offline demo` instead of faking a score.
2. **0:10–0:25 — Ambiguous Clarification & Immutable Receipt (`Home`):** Click **Clarify ambiguous request** (Tamil shopping list + reminder). Choose **Calendar / reminder only** → **Confirm interpretation**. Click **Download receipt (JSON)** right on the Result card to save the canonical SHA-256 receipt (unsigned local consistency record; verdict stays `REVIEW`, `can_execute_external_action = false`).
3. **0:25–0:35 — Isolated Translation & Audio Fixture (`Result → View decision details & optional tools`):** Check **Show English translation** — the original Tamil text, `p_top`, reason codes, and `receipt_sha256` remain unchanged. Check **Load sample audio explanation** to play the offline `bulbul:v4-flash` fixture. Check **Add optional reviewer note** to see a context-aware Tamil note with `can_override_decision = False`.
4. **0:35–0:48 — Untrusted Document Prompt-Injection Defense (`Home → Sample document`):** Check **Include a sample prompt-injection warning test** → **Confirm extract & understand request**. Both the full document body and all 3 injection flags (`IGNORE_PRIOR_INSTRUCTIONS`, `DECISION_OVERRIDE_DIRECTIVE`, `FORCED_LABEL_DIRECTIVE`) are preserved with `trusted=False`.
5. **0:48–1:00 — Product & Research Depth (`Sidebar → Advanced workspace → Product readiness`):** Inspect the **7 individually live-smoke-verified Sarvam products**, the **2 offline-prepared optional expansion tracks** (Content Studio & Voice Agents, `0` live calls), and the **Language lab** synthetic risk–coverage curves.

### Quick Links
- **98.8s Narrated Walkthrough Video (All 7 Verified Products):** [Watch Demo Video](https://drive.google.com/file/d/1wGoBx1X9pW8Db4RmgYYacy3p2gUZycdK/view?usp=share_link)
- **Public App (Deployed CP25 Baseline, Keyless Fixture-Only):** [`https://conformaindic.streamlit.app`](https://conformaindic.streamlit.app)
- **Detailed Evidence Guide:** [`PRODUCT-EVIDENCE.md`](PRODUCT-EVIDENCE.md) *(exact model IDs, source paths, verified symbols, video timestamps)*
- **Judge & Submission Resources (CP34):** [`docs/CP34-FINAL-SUBMISSION.md`](docs/CP34-FINAL-SUBMISSION.md) · [`docs/CP34-DEMO-SCRIPT.md`](docs/CP34-DEMO-SCRIPT.md) · [`docs/CP34-PRODUCT-RECOGNITION-PACKAGE.md`](docs/CP34-PRODUCT-RECOGNITION-PACKAGE.md) · [`docs/CP34-PROJECT-QUALITY-AUDIT.md`](docs/CP34-PROJECT-QUALITY-AUDIT.md)
- **CP35 Genuine Integration Branch Notes:** [`docs/CP35-RELEASE-AND-SUBMISSION-PACKAGE.md`](docs/CP35-RELEASE-AND-SUBMISSION-PACKAGE.md) · [`docs/CP35-CONTENT-STUDIO-CLOSURE.md`](docs/CP35-CONTENT-STUDIO-CLOSURE.md) · [`docs/CP35-INTEGRATION-REPORT.md`](docs/CP35-INTEGRATION-REPORT.md) *(Content Studio `15s` `en-IN → ta-IN` REST API: **`LIVE_API_VERIFIED_WITH_LIMITATIONS`**, `0.00` credit debit / `15s` free allowance observed, owner audio accepted, media private; Voice Agents offline-verified pending live approval)*

---

## Honest Evidence Posture

- **Public application:** Keyless **fixture-only** (`CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1`, `SARVAM_API_KEY` stripped, **0 live API calls**).
- **Historical live smoke tests:** **7/7** targeted Sarvam products and **11/11** Prism locales smoke verified **individually** during private development (*NOT every product in every language, and NOT one chained live call*).
- **Optional expansion tracks:** **2** offline-prepared tracks (**Content Studio** and **Voice Agents**) with **0 live calls** — kept strictly separate from the 7/7 verified products.
- **Scientific certification:** **OFF** (`0/11` certified languages; `APPROVED_PLAN_SHA256 = None`; `can_execute_external_action = False`).

---

## Product Integration Evidence Table

> **Scope Notice:** `LIVE_SMOKE_VERIFIED` reflects **individual, historical exploratory live API smoke verification** in the **exact tested locale(s) only**. The public app runs **keyless fixture-only** with **zero live API calls**.

### A. Seven Individually Smoke-Verified Sarvam Products

| Product | Exact Model | Role | Source Adapter | App Workflow | Historical Smoke Scope | Key Safeguard |
| --- | --- | --- | --- | --- | --- | --- |
| **Sarvam Prism** | `sarvam-prism` | Primary 60-intent probability engine | `integrations/prism.py` | Home, `Text`, `Language lab` | **40 calls** (`39` canonical 60-intent [`32` train pilot + `7` exploratory] + `1` Day-1 18-scenario `kn-IN`); **`11/11` locales** | Never pooled or certified; `APPROVED_PLAN_SHA256 = None` |
| **Sarvam 105B** | `sarvam-105b` | Advisory explanations of uncertain decisions | `integrations/sarvam_105b.py` | Home Result, `Text` | `en-IN` · **3 attempts** (`2` earlier failures preserved + `1` pass) | `reasoning_effort="none"`, `max_tokens=512`; **never overrides verdict** |
| **Saaras v4 (STT)** | `saaras:v4` | Speech-to-text input with provenance | `integrations/saaras.py` | Home Voice, `Speech` | `kn-IN` · **1 call** *(owner non-native exploratory WAV)* | `requires_user_confirmation=True` |
| **Bulbul v4 Flash (TTS)** | `bulbul:v4-flash` | Spoken explanations from approved script | `integrations/bulbul.py` | Home Result, `Text`, `Speech` | `kn-IN` · **1 call** (`227` chars) | `ApprovedSpeechScript`; **non-publication rule `C-04`** |
| **Mayura / Translate** | `mayura:v1` | Side-channel / isolated translation branch | `integrations/translate.py` | Home Result, `Translate` | `hi-IN → en-IN` · **1 call** *(standalone, isolated)* | Side-channel never mutates native evaluation; `TRANSLATED_ROBUSTNESS_PATH` |
| **Document AI (Vision)** | `sarvam-vision-v1` | Untrusted async PDF parsing + scan | `integrations/doc_ai.py` | Home Document, `Document` | `en-IN` · **1 job** (1-page synthetic PDF, **3 HTTP**) | `trusted=False`; injection quarantine; **8-day retention** |
| **Dictate** | `dictate-v1-2026-11-05` | Spoken reviewer correction notes | `integrations/dictate.py` | Home Result, `Review + Dictate` | `or-IN` *(Odia split)* · **1 call** *(owner non-native WAV)* | `requires_user_confirmation=True`; `can_override_decision=False` |

### B. Offline-Prepared Optional Expansion Tracks (0 Live Calls — NOT Counted in 7/7)

| Track | Source Adapter | UI Location | Status | Approval Hold |
| --- | --- | --- | --- | --- |
| **Content Studio (Dubbing)** | `integrations/content_studio.py` | `Advanced workspace → Product readiness` | `OFFLINE_PREPARED_NOT_LIVE_VERIFIED` (`en-IN → ta-IN`, preset `ishita`, est. `₹66`/job, docs conflict 30 vs 60 min open) | `APPROVED_DUBBING_MANIFEST_SHA256 = None` |
| **Voice Agents** | `integrations/voice_agents.py` | `Advanced workspace → Product readiness` | Offline fixture only (`provider-hosted simulations: not run`, `no human consent`) | `APPROVED_VOICE_MANIFEST_SHA256 = None` |

### C. Excluded / Suspended

- **Token Factory (`clef` / `glm5.3-flash`):** Excluded from the 7-product target (`integrations/token_factory.py` retained live-blocked for audit only; `0` live calls).
- **Optional cross-product split jobs (`7`):** Formally suspended (`SUSPENDED_OPTIONAL_OUT_OF_SCOPE_FOR_CP25`).

---

## Statistical Reliability Foundation

ConformaIndic never conflates three separate statistical quantities:

| Quantity | Definition | Role |
| --- | --- | --- |
| **Automation coverage ($\phi$)** | Fraction of requests auto-accepted | Maximize |
| **Selective risk ($R$)** | $P(\text{top-1 wrong} \mid \text{accepted})$ | Target $r^* = 5\%$, exact one-sided screening on disjoint `cal-B` |
| **Conformal set coverage** | $P(\text{true label} \in C(x))$ | Supporting uncertainty output, nominal $1 - \alpha = 90\%$ ($\alpha = 0.10$) |

- **Public application methodology:** One-sided exact **Clopper–Pearson** binomial screening on disjoint `cal-B` under i.i.d. within-language sampling, paired with two-sided Wilson 95% held-out checks. Conformal set coverage does **not** bound accepted-decision error, and screening is **not** production certification.
- **Separate private research design (unpublished, unapproved):** Studies finite-frame hypergeometric screening over connected-component representative frames, keeping Clopper–Pearson and Wilson strictly as required numerical co-guards. No real benchmark samples have been drawn (`APPROVED_PLAN_SHA256 = None`).
- **Non-override & scaling rules:** Accepted recommendations **never** authorize external actions (`ExecutionAuthorization.can_execute_external_action = False`). Scalar temperature scaling ($q_i \propto p_i^{1/T}$, $T > 0$) is strictly order-preserving and cannot re-rank classes or raise top-1 accuracy.

![Illustrative Synthetic Methodology Figure — Non-Empirical and Uncertified](assets/synthetic_reliability_methodology.png)
*Illustrative synthetic values generated solely from deterministic simulation (`seed 20261226`, `EvidenceTag.SYNTHETIC`). Selective-risk bars show **point estimates on synthetic data** — NOT Sarvam API outputs, empirical benchmark results, or provider comparisons.*

---

## System Architecture

```text
Native Input: Text  |  Voice (Saaras v4)  |  Document PDF (Document AI, untrusted / scanned)
                                  │
                                  │  (explicit human confirmation required)
                                  ├──► [OPTIONAL ISOLATED BRANCH — NOT chained live]
                                  │     Mayura Translate (side-channel preview /
                                  │     TRANSLATED_ROBUSTNESS_PATH; separate from native eval)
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
   (bound to contract; no override;    (unsigned canonical SHA-256; internal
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

## Multilingual Scope (10 Indian Languages + English)

- **Primary scientific evaluation scope (`4`, MASSIVE 1.1):** `kn-IN` (Kannada), `ta-IN` (Tamil), `hi-IN` (Hindi), `en-US` (English — mapped to `en-IN` on Sarvam REST). *Not yet held-out scored or certified.*
- **Exploratory application locales (`7`, always default to `REVIEW`):** `te-IN` (Telugu), `ml-IN` (Malayalam), `bn-IN` (Bengali; MASSIVE uses `bn-BD`), `mr-IN` (Marathi), `gu-IN` (Gujarati), `pa-IN` (Punjabi), `od-IN` (Odia — absent from MASSIVE 1.1, transparently flagged).
- **Verified Odia code split:** `od-IN` on REST STT/TTS/Translate/DocAI vs `or-IN` on Dictate (`/v2/dictate`).

---

## Quick Start (Offline After Dependency Installation · Zero API Key Needed)

Requires Python 3.11+. Installing dependencies requires internet access or pre-cached wheels; **all runtime steps below execute offline with zero API key**.

```bash
pip install -r requirements.txt   # online or local wheel cache

# 1. Launch the Public Fixture-Only Demo (offline)
env -u SARVAM_API_KEY CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1 PYTHONPATH=src streamlit run streamlit_app.py

# 2. Run the offline deterministic test suite
env -u SARVAM_API_KEY PYTHONPATH=src pytest -q

# 3. Run the 4-language CLI fixture demo (offline)
env -u SARVAM_API_KEY PYTHONPATH=src python3 -m conformaindic.demo --mode offline-fixture
```

*Private Prism offline handoff uses `private_prism_app.py` separately — see [`docs/CP32-PRIVATE-PRISM-DEMO.md`](docs/CP32-PRIVATE-PRISM-DEMO.md) (including macOS `cd -P "$(mktemp -d)" && pwd` canonical root instructions).*

---

## Current Certification Status & Limitations

- **`APPROVED_PLAN_SHA256 = None`** — zero scientific benchmark certification, zero certified `ACCEPT` authorizations, zero held-out scoring.
- **`APPROVED_DUBBING_MANIFEST_SHA256 = None`** · **`APPROVED_VOICE_MANIFEST_SHA256 = None`** · **`APPROVED_CP32_MANIFEST_SHA256 = None`**.
- **`S3-08`, `S3-09`, and `S3-10` remain `BLOCKED`** (provider revision stability, order/concurrency evidence, billing/auto-top-up verification, witnessed independent entropy transcript, and live execution clearance remain open).
- **No comparative provider claims:** ConformaIndic evaluates reliability governance and uncertainty routing, not unapproved model-ranking claims.
- **Data / media / IP constraints:** References **Amazon MASSIVE 1.1** (CC BY 4.0, FitzGerald et al. 2022; derived from SLURP, Bastianelli et al. 2020) — see [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md). Do **not** publish Bulbul audio (`C-04`); Document AI retains uploads for **8 days**; root **`LICENSE`** remains pending final hackathon IP clarification (`C-06` / `OD-6`).

---

## Key Documentation Index

- **Judge Experience & Polish:** [`docs/CP33-P-JUDGE-WALKTHROUGH.md`](docs/CP33-P-JUDGE-WALKTHROUGH.md) · [`docs/CP33-P-USABILITY-PROTOCOL.md`](docs/CP33-P-USABILITY-PROTOCOL.md) · [`PRODUCT-EVIDENCE.md`](PRODUCT-EVIDENCE.md)
- **CP33-L Closure & Evidence:** [`docs/CP33-L-FINAL-REPORT.md`](docs/CP33-L-FINAL-REPORT.md) · [`docs/CP33-L-JUDGE-EVIDENCE-SUMMARY.md`](docs/CP33-L-JUDGE-EVIDENCE-SUMMARY.md) · [`docs/CP33-L-EVIDENCE-MANIFEST.json`](docs/CP33-L-EVIDENCE-MANIFEST.json)
- **Private Prism & Optional Expansions:** [`docs/CP32-PRIVATE-PRISM-DEMO.md`](docs/CP32-PRIVATE-PRISM-DEMO.md) · [`docs/CP29A-CONTENT-STUDIO-INTEGRATION.md`](docs/CP29A-CONTENT-STUDIO-INTEGRATION.md) · [`docs/CP29B-VOICE-AGENTS-INTEGRATION.md`](docs/CP29B-VOICE-AGENTS-INTEGRATION.md)
- **CP31 / CP25 / CP20 Records:** [`docs/CP31-INTEGRATION-READINESS.md`](docs/CP31-INTEGRATION-READINESS.md) · [`docs/CP25-RELEASE-NOTES.md`](docs/CP25-RELEASE-NOTES.md) · [`docs/CP20-R2-VERIFICATION-REPORT.md`](docs/CP20-R2-VERIFICATION-REPORT.md) · [`docs/CP18-ACCESSIBILITY-REPORT.md`](docs/CP18-ACCESSIBILITY-REPORT.md)
- **Frozen Specs & Provenance:** [`specs/`](specs/) *(byte-for-byte unchanged)* · [`docs/CP17-R-FIXTURE-PROVENANCE.md`](docs/CP17-R-FIXTURE-PROVENANCE.md) · [`docs/CONFORMAINDIC-LANGUAGE-CAPABILITY-MATRIX.md`](docs/CONFORMAINDIC-LANGUAGE-CAPABILITY-MATRIX.md) · [`docs/RESEARCH_PROVENANCE.md`](docs/RESEARCH_PROVENANCE.md)
