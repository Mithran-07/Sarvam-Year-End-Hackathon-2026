# ConformaIndic

**Statistical Reliability, Mondrian Conformal Uncertainty & Decision Governance for India's Multilingual AI Ecosystem**  
*Sarvam AI Year-End Hackathon 2026 · Team ProDevs · Open Initiative*

> **Status (CP20-R2 Submission Readiness — `0` New Live Calls in CP18/CP20):**
> - **Offline Test Suite:** **`750 passed, 0 failed, 0 skipped, 0 warnings`** (private workspace) · **`744 passed, 0 failed, 6 skipped, 0 warnings`** (clean public checkout — 6 `skipif` guards for gitignored private data) — network-blocked verification (`AF_INET_CONNECT_ATTEMPTS=0`).
> - **Frontend:** **CP18 Premium Reliability Command Center** — Streamlit `1.58` workbench implementing the Figma design system (`kIIQmzEUWju0AhETA3mZ62`), verified live across `1440×900`, `1280×800`, `768×1024`, and `390×844` with `0px` horizontal overflow, `0` console errors, `0` external CDN requests, and crisp Indic-script rendering.
> - **Frozen Scientific Governance:** **`APPROVED_PLAN_SHA256 = None`** (unapproved). Zero certified `ACCEPT` claims. Zero held-out benchmark scoring executed. Preserved `specs/` unchanged byte-for-byte.
> - **Exploratory Live Evidence:** **Sarvam Prism only** — **`32` canonical 60-intent pilot calls (`8` each across `kn-IN`, `ta-IN`, `hi-IN`, `en-US`: 6 unique + 2 repeats per locale) + `1` separate Day-1 18-scenario `kn-IN` smoke call = `33` total exploratory Prism calls** (kept explicitly separate; **never pooled or certified**; accepted by Owner Decision 4 as exploratory pilot evidence **only** — does **not** approve the §7 protocol deviation or establish bulk readiness). All other 6 products remain **`0` live calls**.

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
- **Public Fixture-Only Demo Mode:** Public checkouts launch directly into **Public Fixture-Only Demo** mode (zero `SARVAM_API_KEY`, zero live API calls). Each language exposes **3 distinct curated deterministic examples** switching probability vectors, margins, and cutoff outcomes; entering unmatched custom text displays an explicit honesty notice (*"Custom text not scored — Public Fixture-Only Demo"*).
- **Cached Exploratory Prism Pilot (Private Mode vs Public Checkout):** *"Cached exploratory Prism pilot — MASSIVE 1.1 train — six matched items — no certification."* On verified private local files, displays `20/24` unique language-item pairs vs `28/32` all requests (repeats excluded from unique stats), Case `15353` & Case `10533`, `4` diagnostic-only fixed thresholds (`0.80`–`0.95`), repeatability, and client latency (`n=32`, linear p95 `0.9000s`). In a public/clean checkout where private files are excluded, the UI renders a calm, friendly **missing-private-evidence** notice (`MISSING`, `PRIVATE_EVIDENCE_NOT_INCLUDED`, zero `st.error`, zero pilot metrics, no CP17-V badge); modified/tampered files fail closed loudly with `DIGEST_MISMATCH`.

---

## Framing & Scientific Discipline

ConformaIndic never conflates three distinct quantities:

| Quantity | Definition | Role |
|---|---|---|
| **Automation coverage ($\phi$)** | Fraction of requests auto-accepted | Maximize |
| **Selective risk ($R$)** | $P(\text{top-1 wrong} \mid \text{accepted})$ | Target $r^* = 5\%$, exact one-sided Clopper–Pearson screening on disjoint `cal-B` |
| **Conformal set coverage** | $P(\text{true label} \in C(x))$ | Supporting uncertainty output, nominal $1 - \alpha = 90\%$ ($\alpha = 0.10$) |

Conformal set coverage does **not** bound accepted-decision error. Statistical screening under i.i.d. within-language sampling is **not** production certification. Accepted recommendations **never** authorize external actions (`ExecutionAuthorization.can_execute_external_action = False`). Single positive scalar **temperature scaling (`T > 0`, Architecture B)** is strictly order-preserving (`q_i ∝ p_i^(1/T)`): it is a **probability-quality ablation** (NLL, Brier, ECE) and **cannot** re-rank classes or improve top-1 classification accuracy.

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
    finish_reason='length' rejected)    consistency only — unauthenticated)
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

# 2. Run the offline deterministic test suite (744 passed, 6 skipped on clean checkout; 750 passed on private workspace)
PYTHONPATH=src pytest -q

# 3. Run Day 1 CLI 4-language scenario demo (offline synthetic fixtures)
PYTHONPATH=src python3 -m conformaindic.demo --mode offline-fixture
```

See [`docs/CP18-DEMO-RUNBOOK.md`](docs/CP18-DEMO-RUNBOOK.md) for the 5-minute judge walkthrough.

---

## Multilingual Scope (10 Indian Languages + English)

- **Primary benchmark (4, in MASSIVE 1.1):** `kn-IN` (Kannada), `ta-IN` (Tamil), `hi-IN` (Hindi), `en-US` (English).
- **Exploratory application (7, always default to `REVIEW`):** `te-IN`, `ml-IN`, `bn-IN` (MASSIVE provides `bn-BD`), and `mr-IN`, `gu-IN`, `pa-IN`, `od-IN` (**absent from MASSIVE 1.1** — transparently flagged).
- **Odia code split enforced:** `od-IN` on REST STT / TTS / Translate / Document AI vs `or-IN` on Dictate (`/v2/dictate`).

---

## Ratified Seven-Product Status (Honest Evidence Separation)

| Product | Model | Offline Adapter | Live Verification Status |
|---|---|---|---|
| **Sarvam Prism** | `sarvam-prism` | Verified *(frozen P0)* | **`Exploratory pilot observed`** (`32` canonical 60-intent pilot calls: `8` each across `kn-IN`, `ta-IN`, `hi-IN`, `en-US`, plus `1` separate Day-1 18-scenario `kn-IN` call = `33` total exploratory calls; never pooled or certified) |
| **Sarvam 105B** | `sarvam-105b` | Verified *(live-blocked)* | `Owner approval required` (`0` live calls; ready for 1-call smoke) |
| **Mayura / Translate** | `mayura:v1` / `sarvam-translate:v1` | Verified *(live-blocked)* | `Owner approval required` (`0` live calls; ready for 1-call smoke) |
| **Bulbul v4 Flash (TTS)** | `bulbul:v4-flash` | Verified *(live-blocked)* | `Owner approval required` (`0` live calls; ready for 1-call smoke; **do NOT publish output audio**) |
| **Document AI (Vision)** | `sarvam-vision-v1` | Verified *(live-blocked)* | `Owner approval required` (`0` live calls; ready for 1-page synthetic PDF smoke; **8-day retention**) |
| **Saaras v4 (STT)** | `saaras:v4` | Verified *(live-blocked)* | `Speech fixture required` (`0` live calls; owner `kn-IN` WAV needed) |
| **Dictate** | `dictate-v1-2026-11-05` | Verified *(live-blocked)* | `Speech fixture required` (`0` live calls; owner `or-IN` WAV needed) |
| *Token Factory (excluded)* | *`clef` (opt. `glm5.3-flash`)* | *Audit-only, live-blocked* | *Excluded from active 7-product target* |

---

## Key Documentation

### CP20 — Verification & Submission Readiness
- [`docs/CP20-LIVE-VERIFICATION-PLAYBOOK.md`](docs/CP20-LIVE-VERIFICATION-PLAYBOOK.md) — `OD-3` billing safeguard checklist, individual live commands for the 4 ready products (`105B`, `Mayura`, `Bulbul`, `Document AI`), speech fixture recording steps, and Phase 3 7-Indic-language checks
- [`docs/CP20-PUBLIC-RELEASE-REVIEW.md`](docs/CP20-PUBLIC-RELEASE-REVIEW.md) — Attribution, licensing, `.gitignore` hardening, full candidate-repo secret/privacy scan blockers, and claim-accuracy audit
- [`docs/CP20-HACKATHON-SUBMISSION-PACK.md`](docs/CP20-HACKATHON-SUBMISSION-PACK.md) — Hackathon project update form values (State A verified-today vs State B post-Phase-2 template) and shortest secure deployment path

### CP18 — Reliability Command Center
- [`docs/CP18-IMPLEMENTATION-REPORT.md`](docs/CP18-IMPLEMENTATION-REPORT.md) · [`docs/CP18-INDEPENDENT-VERIFICATION.md`](docs/CP18-INDEPENDENT-VERIFICATION.md) · [`docs/CP18-FIGMA-DESIGN-MAPPING.md`](docs/CP18-FIGMA-DESIGN-MAPPING.md) · [`docs/CP18-DESIGN-SYSTEM.md`](docs/CP18-DESIGN-SYSTEM.md) · [`docs/CP18-ACCESSIBILITY-REPORT.md`](docs/CP18-ACCESSIBILITY-REPORT.md) · [`docs/CP18-DEMO-RUNBOOK.md`](docs/CP18-DEMO-RUNBOOK.md)

### CP17-VR — Independent Pilot Audit & Governance
- [`docs/CP17-VR-REMEDIATION-REPORT.md`](docs/CP17-VR-REMEDIATION-REPORT.md) · [`docs/CP17-VR-PROTOCOL-DEVIATION-REGISTER.md`](docs/CP17-VR-PROTOCOL-DEVIATION-REGISTER.md) · [`docs/CP17-VR-RESERVE-TEST-PROPOSAL.md`](docs/CP17-VR-RESERVE-TEST-PROPOSAL.md) · [`docs/CP17-VR-OWNER-DECISION-REGISTER.md`](docs/CP17-VR-OWNER-DECISION-REGISTER.md)

### Frozen Specifications & Core Architecture
- [`specs/`](specs/) — Frozen P0 scientific specification & amendment (preserved byte-for-byte)
- [`docs/CP17-R-FIXTURE-PROVENANCE.md`](docs/CP17-R-FIXTURE-PROVENANCE.md) — Synthetic PDF provenance, Bulbul non-publication rule, and speech consent instructions
- [`docs/CONFORMAINDIC-LANGUAGE-CAPABILITY-MATRIX.md`](docs/CONFORMAINDIC-LANGUAGE-CAPABILITY-MATRIX.md) — Complete 11-language × 7-product API mapping (`bn-IN`/`bn-BD`, `od-IN`/`or-IN`, `en-US`/`en-IN`)
- [`docs/RESEARCH_PROVENANCE.md`](docs/RESEARCH_PROVENANCE.md) — Primary sources & zero-reuse attestation

---

## Attribution, Licensing & Security

- References **Amazon MASSIVE 1.1** (CC BY 4.0, FitzGerald et al. 2022; derived from SLURP, Bastianelli et al. 2020). See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) for full dataset, dependency, media, and licensing notices (`LICENSE` pending owner `C-06` sign-off). Raw datasets remain excluded via `.gitignore`; only aggregate utterance-free metadata is recorded in [`results/massive_1_1_audit.json`](results/massive_1_1_audit.json).
- **Public Offline Demo Entrypoint:** [`streamlit_app.py`](streamlit_app.py) (strips `SARVAM_API_KEY`, runs Public Fixture-Only Demo mode with friendly missing-private-evidence state and fail-closed tamper handling).
- **Sarvam ToS & Hackathon IP Release Gate (`C-06` / `OD-6`):** Public push, external deployment, and adding a root `LICENSE` file remain gated on owner verification of Sarvam AI Terms of Service / API EULA, Bulbul audio non-redistribution (`C-04`), and Sarvam AI Year-End Hackathon 2026 IP/publication rules. See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) §4 for the full release gate.
- **CP20-R Public-Release Audit:** [`docs/CP20-R-PUBLIC-RELEASE-AUDIT.md`](docs/CP20-R-PUBLIC-RELEASE-AUDIT.md) — Git history check, redacted/excluded historical docs, commit candidate, and Streamlit Community Cloud checklist.
- **Privacy & Secret Hygiene:** `.env`, API keys, top-level `/data/`, private pilot/exploratory logs, ledgers, checkpoints, billing observations, locks, owner speech WAVs, Bulbul generated audio, and handover ZIPs are excluded via `.gitignore`.
- **Unsigned Hash Trust Model:** Local SHA-256 hashes verify **internal consistency only** — **provider origin is unauthenticated**.
- **Media / Retention Constraints:** Do **not** publish Bulbul-generated audio (`C-04` / `C-06` open). Document AI retains uploaded documents for **8 days** (use only zero-PII synthetic fixtures).
