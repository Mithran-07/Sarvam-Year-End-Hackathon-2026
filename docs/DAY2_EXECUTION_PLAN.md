# ConformaIndic — Day 2 Execution Plan

**Date:** 2026-12-26 (IST)
**Binding Precedence:** **`21 — Approval Record (2026-12-26)`** supersedes conflicting instructions in the Day 2 master engineering prompt. Seven-product integration and ten-language application support are **proposed Day 2 objectives** documented separately for owner approval — they do **not** expand frozen P0 scope (`sarvam-prism`, 60 MASSIVE 1.1 intents, `en-US`/`kn-IN`/`ta-IN`/`hi-IN`, 5% selective-risk target, 7.5% held-out Wilson criterion, `α=0.10` APS primary / LAC comparator, `48 calls / 5 credits` pilot limits not authorizing resumed live runs).
**Repository:** https://github.com/Mithran-07/Sarvam-Year-End-Hackathon-2026
**Baseline commit:** `b94d4497addcef53033e114cee8504e3e24dbb3d`
**Hackathon:** Sarvam AI Year-End Hackathon 2026 · **Team:** ProDevs · **Track:** Open Initiative

## 1. Day 1 Baseline (Preserved)

| Metric | Day 1 Verified Baseline |
|---|---|
| Official leaderboard score | 83 |
| Progress stage | Started |
| Project review (external baseline) | 23/50 |
| Build streak | 1 day |
| Sarvam products credited (live) | 1 (`sarvam-prism`, 1 authenticated `kn-IN` call) |
| Automated offline tests | 47 passed, 0 failed, 0 skipped |
| Demonstration | 4-language offline synthetic scenario fixture (`kn-IN`, `ta-IN`, `hi-IN`, `en-US`) |
| Frozen specs under `specs/` | Preserved byte-for-byte (`git diff specs/` empty) |

All Day 1 functionality, API caps, and live evidence records remain intact.

## 2. Day 2 Objectives & Framing

| Objective | Day 2 Target | Evidence Discipline |
|---|---|---|
| Functional scientific application | Modular calibration, conformal, selective-risk screening, baselines, metrics | Offline/synthetic simulation clearly separated from live benchmark |
| Seven Sarvam product integrations | Isolated typed adapters + fixture/failure tests + docs for 7 products | Readiness reported separately from live verification (only Prism has 1 live call) |
| Internal project-quality target | 44/50 across 5 internal dimensions | Internal improvement rubric ONLY — not a prediction of official reviewer score |
| Multilingual application scope | 10 Indian languages + English (`kn`, `ta`, `hi`, `te`, `ml`, `bn`, `mr`, `gu`, `pa`, `od`, `en`) | Primary benchmark restricted to `kn-IN`, `ta-IN`, `hi-IN`, `en-US`; 7 Indic languages exploratory |
| Reproducible scientific evidence | Frozen protocol manifest, canonical SHA-256 hashes, independent verdict verifier | Unsigned hashes provide integrity checks only, not signatures/authentication |
| Local functional app | Streamlit workbench, verifier, evaluation dashboard, product matrix | No public deployment until separately approved |

## 3. Checkpoint Map

| Checkpoint | Scope | Live API Spend | Gate / Status |
|---|---|---|---|
| **D2-CP0** | Repository & research reconciliation (`DAY2_EXECUTION_PLAN`, `DECISION_REGISTER`, `RESEARCH_PROVENANCE`, `CHECKPOINT_STATUS`) | 0 calls | Active / offline |
| **D2-CP1** | Scientific intelligence engine (`probability`, `calibration`, `conformal`, `selective_risk`, `metrics`, `baselines`, `synthetic`) | 0 calls | Approved offline |
| **D2-CP2** | Research 4 approved mechanisms: **A1** (`contracts`, `decision`) + **Minimal A2** (`integrity`). **A3 Collection Ledger** = `DEFERRED_PENDING_PILOT_AUDIT` | 0 calls | A1/A2 approved offline; A3 gated |
| **D2-CP3** | Seven-product adapters (`prism`, `sarvam_105b`, `token_factory`, `saaras`, `bulbul`, `translate`, `doc_ai`) + fixtures + `SARVAM_PRODUCT_INTEGRATIONS.md` + `API_AUTHORIZATION_PROPOSAL.md` | 0 calls | Offline adapters approved; live smoke calls `GATED_PENDING_OWNER_APPROVAL` |
| **D2-CP4** | MASSIVE 1.1 verification, exact 60-intent taxonomy (`taxonomy.py` + `src/pilot.py`), 11-language registry (`languages.py`), leakage-resistant split builder (`massive.py`) | 0 calls | Public S3 dataset check / offline fallback |
| **D2-CP5** | Headless `app_service.py` + local Streamlit UI `app.py` (4 tabs, 12 required capabilities, live-lock banner) | 0 calls | Local only; public deployment `GATED_PENDING_OWNER_APPROVAL` |
| **D2-CP6** | Full regression suite, secret & hygiene audit, doc consistency checks, `PROJECT_QUALITY_AUDIT.md`, deployment/demo prep | 0 calls | Ready for owner review |

## 4. Explicit Deferrals & Hard Restrictions

- **ZERO additional live API calls / spending authorized** in Day 2. Any live smoke test or pilot requires owner approval of [`docs/API_AUTHORIZATION_PROPOSAL.md`](API_AUTHORIZATION_PROPOSAL.md).
- **A3 Collection Ledger** runtime code is **NOT implemented** in Day 2 (`DEFERRED_PENDING_PILOT_AUDIT`); it must wait until the live pilot audit completes and before bulk inference begins.
- **No modifications to frozen specs** in `specs/`. Unresolved conflicts are tracked in [`docs/DECISION_REGISTER.md`](DECISION_REGISTER.md).
- **No public deployment** (`GATED_PENDING_OWNER_APPROVAL`).
- **No direct source-code reuse** from previous projects.
- **No fabricated benchmarks, product usage, or certified outcomes** — all offline views default to `NOT_CERTIFIED` / `REVIEW`.
