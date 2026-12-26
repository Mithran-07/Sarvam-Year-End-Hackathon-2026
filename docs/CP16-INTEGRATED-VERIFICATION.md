# ConformaIndic — CP16 Integrated Offline Verification Report

**Date:** 2026-12-26 (IST)  
**Verifier:** Agent E (Independent Internal Verifier — strictly read-only on `src/` and existing `tests/`)  
**Scope:** Full integrated verification following CP15 reviewed integration of Codex's science/governance handover (`19` files) with Antigravity's product handover (`120` files), plus CP17 live readiness proposal and updated product/language matrices.  
**Live API Spend:** `0` new live calls / `0` new credits consumed (`1` historical Day 1 `kn-IN` smoke call retained).  
**Git Commits / Pushes:** `0` / `0`.

---

## 1. Hard Boundary & Fail-Closed Attestations

| Boundary Check | Observed Result | Verdict |
|---|---|---|
| Frozen `specs/` (`git diff specs/`) | `0` bytes modified | **PASS** |
| `p0_evidence.APPROVED_PLAN_SHA256` | `None` (unactivated; verified at import time and in `test_cp15_integration.py`) | **PASS** |
| Candidate Frozen P0 plan (`results/candidate_frozen_p0_plan.json`) | `status="CANDIDATE_UNAPPROVED"`, `approved_plan_sha256=None`, `candidate_plan_digest="84857fb055eaa609d49ccf7f4feb169a2a86c1e71bb848d5efd00a656859ef93"`, utterance-free (`'"utt"'` absent) | **PASS** |
| Separate Codex workspace (`<WORKSPACE_PARENT>/Sarvam-Codex`) | Untouched | **PASS** |
| `.gitignore` Hygiene G | `src/conformaindic/data/massive.py` NOT ignored (`exit=1`); `data/massive-1.1/amazon-massive-dataset-1.1.tar.gz` ignored (`exit=0`, `.gitignore:14:/data/`); `.env` ignored (`exit=0`, `.gitignore:1:.env`) | **PASS** |
| Secret / credential / personal-path scan | `CLEAN` (`0` findings across `102` repo files, incl. local `.env` exact check without disclosure; `15` personal-path / `file:///` links caught in CP15 docs, bounced to `@integrator`, fixed & re-verified `CLEAN`) | **PASS** |

---

## 2. Complete Integrated Offline Verification Suite

### 2.1 Full Integrated `pytest -vv`

- **Command:** `pytest -vv` (Python `3.14.6`, `pytest 9.0.3`, `numpy 2.4.6`, `scipy 1.18.0`, `streamlit 1.58.0`)
- **Exit code:** `0`
- **Summary:** **`486 passed, 0 failed, 0 skipped, 0 warnings in 29.45s`**

| Test File | Passed | Coverage Summary |
|---|---:|---|
| `tests/test_a1_acceptance.py` | 16 | A1-1..A1-7 governance & Day 1 live `kn-IN` check |
| `tests/test_app_and_service.py` | 4 | Headless controller, routing-only receipt, tamper matrix, Streamlit `AppTest` |
| `tests/test_baseline_and_demo.py` | 6 | Day 1 baseline metrics, offline CLI demo, fail-closed live guards |
| `tests/test_cp10_adapter_security_adversarial.py` | 27 | F9 real-client/mounted/duck-typed bypasses, pre-send counters, HTTP 403/500 secret scrubbing, Token Factory exclusion, 105B non-override |
| `tests/test_cp15_integration.py` | 8 | **NEW** — `APPROVED_PLAN_SHA256 is None`, candidate `FrozenP0Plan` round-trip & digest, prompt alignment, certified `decide()` blocked without `P0Calibration`/approval, `verify_artifact_bundle()` blocks certified verdict without replay, APS primary / LAC secondary, 11 languages |
| `tests/test_cp8_governance_adversarial.py` | 157 | F5 contract forgery, allowlist, CP recomputation, PV-7 via `decide()`, F10 `execution_authorization` & unsigned wording, known-answer SHA-256 |
| `tests/test_cp8_statistical_adversarial.py` | 39 | F1 canonical Indic/frozen constants, F2 structural synthetic separation, F3 ID/mask/disjointness, F4 mandatory `cal-B` screening, F6 APS primary default |
| `tests/test_cp9_leakage_and_hygiene_readonly.py` | 6 | F7 strict `P*`/`Cf` normalizer & union-find recount, Hygiene G `.gitignore`, pilot dry-run |
| `tests/test_dataset_and_multilingual.py` | 3 | 60-intent taxonomy, 11-language registry & Odia split, MASSIVE verifier |
| `tests/test_governance_a1_a2.py` | 4 | A1 contract/decision & Minimal A2 tamper verification |
| `tests/test_integrations_7products.py` | 10 | Ratified 7-product registry (Dictate `OFFLINE_ADAPTER_VERIFIED / LIVE_PENDING_APPROVAL`, Token Factory audit-only) |
| `tests/test_p0_protocol_and_receipts.py` | 3 | Frozen P0 manifest, canonical receipts, recovery-only vs screening-supported claim bar |
| `tests/test_p0_science.py` | 35 | **NEW (Codex)** — strict canonical probability, `FrozenP0Plan`, `P0Calibration`, APS/α=0.10 enforcement, Holm/Bonferroni multiplicity, scientific fail-closed gates |
| `tests/test_p1_dataset_leakage.py` | 7 | Option 3 leakage prevention (`57/78/83/1,955/2,891`), row-order invariance, zero cross-partition components, clean `train` pool (`10,841/11,514`) |
| `tests/test_p2_pilot_hardening.py` | 17 | Pre-send attempt counting, atomic persistent budget ledger, append-only JSONL+fsync, resume dedup, 2dp balance guard, 60-option vectors, secret scrubbing |
| `tests/test_p3_dictate_and_workflows.py` | 10 | Dictate (`POST /v2/dictate`, Odia `or-IN` / `od-IN` rejected, `<=30s`/`<=10MB`), `trust_env=False`, user-confirmation flags, 11-lang × 7-adapter matrix |
| `tests/test_p4_p5_multilingual_app.py` | 23 | 11-language Workflows A–E, `bn-IN`/`bn-BD` + `od-IN`/`or-IN` + `en-US`/`en-IN`, confirmation gates, exploratory non-certification, 8-tab Streamlit `AppTest` |
| `tests/test_pilot_checks.py` | 9 | Day 1 pilot probability validation & dry-run invariants |
| `tests/test_research5_math_acceptance.py` | 49 | All **43** Research 5 math IDs (`PV:8`, `TS:6`, `CF:9`, `CP:10`, `LK:10`) intact; `PV-7` invokes `decide()` |
| `tests/test_science_engine.py` | 21 | Probability validation, temperature scaling, conformal, CP screening, baselines |
| `tests/test_validation.py` | 32 | Day 1 response validator & `SarvamPrismClient` contract |
| **Total** | **486** | **0 failed, 0 skipped, 0 warnings** |

### 2.2 Offline CLI Demo & Pilot Dry-Run

- **Offline CLI:** `PYTHONPATH=src python3 -m conformaindic.demo --mode offline-fixture` -> `exit=0` (`13` lines, zero live API calls).
- **Pilot dry-run:** `python3 src/pilot.py --balance-before 100.00 --dry-run` -> `exit=0`:
  ```text
  Pilot plan: 32 calls (prior=1, reserve=15, cap 48), credit cap 5, balance-before 100.00, token_factory=STRUCK
  Hashes: prompt=9ee2cacb7508... taxonomy=cc5808ae7e1a... model=a39c1c9592ea... option_order=7f6ccb60dff3... manifest=46a0a5433004...
  Policy: Historical ceiling (48 cumulative calls / 5 hackathon credits) != live execution permission. INR-to-hackathon-credit conversion remains unresolved until measured with matching 2dp readings.
  Dry run: no calls made.
  ```

### 2.3 Required Deliverables & Relative-Link Audit

All `11` required documentation deliverables exist and are consistent:
- [`CP15-INTEGRATION-REPORT.md`](CP15-INTEGRATION-REPORT.md)
- [`CANDIDATE-P0-PLAN-REVIEW.md`](CANDIDATE-P0-PLAN-REVIEW.md)
- [`CP16-INTEGRATED-VERIFICATION.md`](CP16-INTEGRATED-VERIFICATION.md) *(this report)*
- [`CP17-LIVE-READINESS-PROPOSAL.md`](CP17-LIVE-READINESS-PROPOSAL.md)
- [`CONFORMAINDIC-PRODUCT-IMPLEMENTATION.md`](CONFORMAINDIC-PRODUCT-IMPLEMENTATION.md)
- [`CONFORMAINDIC-LANGUAGE-CAPABILITY-MATRIX.md`](CONFORMAINDIC-LANGUAGE-CAPABILITY-MATRIX.md)
- [`CONFORMAINDIC-PILOT-READINESS.md`](CONFORMAINDIC-PILOT-READINESS.md)
- [`CONFORMAINDIC-PRODUCT-INTERFACE-HANDOVER.md`](CONFORMAINDIC-PRODUCT-INTERFACE-HANDOVER.md)
- [`CONFORMAINDIC-LIVE-VERIFICATION-PROPOSAL.md`](CONFORMAINDIC-LIVE-VERIFICATION-PROPOSAL.md)
- [`CONFORMAINDIC-SCIENCE-IMPLEMENTATION.md`](CONFORMAINDIC-SCIENCE-IMPLEMENTATION.md)
- [`CONFORMAINDIC-SCIENCE-INTERFACE-HANDOVER.md`](CONFORMAINDIC-SCIENCE-INTERFACE-HANDOVER.md)
- [`CONFORMAINDIC-SCIENTIFIC-PREREGISTRATION.md`](CONFORMAINDIC-SCIENTIFIC-PREREGISTRATION.md)

*(Exact final link-check count verified cleanly after writing this report: `0` broken links across `README.md` + `docs/*.md`.)*

---

## 3. Verifier Catch & Remediation Loop

During CP16 verification, the repo-wide secret/PII and markdown link audit caught `15` personal-path / broken `file:///` links introduced in `docs/CP15-INTEGRATION-REPORT.md` (`12` hits) and `docs/CANDIDATE-P0-PLAN-REVIEW.md` (`3` hits). Both were bounced to `@integrator`, replaced with relative markdown links and sanitized `<HOME>`/`<WORKSPACE_PARENT>` placeholders, and re-verified clean prior to archive packaging.

---

## 4. Checkpoint Verdict Summary (CP15–CP17)

| Checkpoint | Scope | Verdict |
|---|---|---|
| **CP15** | Reviewed integration of Codex's `19` science/governance files + Antigravity's `120`-file product tree + candidate `FrozenP0Plan` (`APPROVED_PLAN_SHA256 = None`) | **PASS** |
| **CP16** | Complete offline verification (`486 passed`, `43/43` Research 5 IDs, `35/35` Codex `test_p0_science.py`, `8/8` `test_cp15_integration.py`, Streamlit `AppTest`, CLI demo, pilot dry-run, `specs/` clean, secret scan `CLEAN`, `158/158` doc links clean, `10` fresh post-CP15 `/browser` screenshots verified) | **PASS** |
| **CP17** | Live readiness proposal (confirmed `sarvam-105b`, 7×11 locale matrix, strict dual-ledger separation, exact DocAI polling HTTP ceilings, 2dp credit checkpoints, fixture/licensing audit, separate approval commands) + updated matrices | **PASS** *(proposal-only; `0` live calls authorized)* |

---

## 5. Honest Remaining Scientific & Security Limitations

1. **All held-out empirical benchmark metrics are `NOT MEASURED`:** No live benchmark run has been authorized or executed; `APPROVED_PLAN_SHA256` remains `None` and `results/candidate_frozen_p0_plan.json` is `CANDIDATE_UNAPPROVED`.
2. **Certified bundle replay limitation:** `verify_artifact_bundle()` intentionally fails closed (`STORED_VERDICT_MISMATCH`) on stored certified P0 `ACCEPT` verdicts when full `P0Calibration` replay data is absent, rather than trusting summary fields.
3. **Live product verification gap:** Only `sarvam-prism` has `1` Day 1 qualitative `kn-IN` smoke call (`LIVE_SMOKE_VERIFIED`); the other `6` ratified products (`sarvam-105b`, `saaras`, `bulbul`, `translate`, `doc-ai`, `dictate`) have `0` live calls (`OFFLINE_ADAPTER_VERIFIED / LIVE_PENDING_APPROVAL`). Token Factory is excluded (audit-only).
4. **Unsigned local trust model & billing conversion:** Local SHA-256 verification checks internal consistency only (`INTERNAL_CONSISTENCY_VERIFIED_ORIGIN_UNAUTHENTICATED`). INR-to-hackathon-credit conversion remains unresolved pending a separately authorized 2-decimal-place billing probe (CP17 Phase 1A).
5. **Exploratory live runner CLI:** The CP17 Phase 2/3 exploratory smoke runner CLI is specified as a proposal and not yet implemented in `src/`.
