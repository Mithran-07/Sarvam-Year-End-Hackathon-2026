# ConformaIndic — CP12 Independent Offline Verification Report

**Date:** 2026-12-26 (IST)  
**Verifier:** Agent E (Independent Internal Verifier — read-only on `src/` and existing `tests/`)  
**Live API Calls / Credits Consumed:** `0` / `0`  
**Git Commits / Pushes Performed:** `0` / `0`

---

## 1. Environment & Provenance

| Field | Observed Value |
|---|---|
| Base commit (`git rev-parse HEAD`) | `b94d4497addcef53033e114cee8504e3e24dbb3d` |
| Branch (`git branch --show-current`) | `main` |
| Frozen specs diff (`git diff specs/`) | Empty (`0` lines) |
| OS / Architecture | Darwin Kernel Version 27.0.0 (`RELEASE_ARM64_T8132`, `arm64`) |
| Python executable & version | `/opt/anaconda3/bin/python3` (`Python 3.14.6`) |
| Key package versions | `pytest 9.0.3`, `numpy 2.4.6`, `scipy 1.18.0`, `streamlit 1.58.0` |
| Tracked files modified vs `b94d449` | `.gitignore`, `README.md`, `pyproject.toml`, `requirements.txt`, `src/pilot.py` (`5 files changed, 123 insertions(+), 167 deletions(-)`) |

---

## 2. Complete CP12 Verification Suite Results

### 2.1 Full Offline Regression Suite (`pytest -vv`)

- **Command:** `pytest -vv`
- **Exit code:** `0`
- **Summary:** **`384 passed, 0 failed, 0 skipped, 0 warnings in 3.91s`**

| Test File | Passed | Notes |
|---|---:|---|
| `tests/test_a1_acceptance.py` | 16 | A1-1..A1-7 decision governance & Day 1 live `kn-IN` check |
| `tests/test_app_and_service.py` | 4 | Headless controller, routing-only receipt, tamper matrix, Streamlit `AppTest` |
| `tests/test_baseline_and_demo.py` | 6 | Day 1 baseline metrics, CLI offline demo, fail-closed live guards |
| `tests/test_cp8_governance_adversarial.py` | 157 | **NEW** — F5 contract forgery, allowlist, CP recomputation, PV-7 via `decide()`, F10 `execution_authorization` & unsigned wording, known-answer SHA-256 |
| `tests/test_cp8_statistical_adversarial.py` | 39 | **NEW** — F1 canonical Indic/frozen constants, F2 structural synthetic separation, F3 ID/mask/disjointness, F4 mandatory `cal-B` screening, F6 APS primary default |
| `tests/test_cp9_leakage_and_hygiene_readonly.py` | 6 | **NEW** — F7 strict `P*`/`Cf` normalizer & union-find recount, Hygiene G `.gitignore`, pilot dry-run |
| `tests/test_cp10_adapter_security_adversarial.py` | 25 | **NEW** — F9 real `httpx.Client` / mounted transport / duck-typed bypasses, MockTransport provenance, pre-send attempt counters, HTTP 403/500 secret scrubbing (`str` + `code`/`request_id`/`param`), Token Factory exclusion, 105B non-override |
| `tests/test_dataset_and_multilingual.py` | 3 | 60-intent taxonomy, 11-language registry & Odia split, MASSIVE verifier |
| `tests/test_governance_a1_a2.py` | 4 | A1 contract/decision & Minimal A2 tamper verification |
| `tests/test_integrations_7products.py` | 10 | Approved 7-product registry (Dictate `NOT_IMPLEMENTED`, Token Factory audit-only), live-blocking, adapter contracts |
| `tests/test_p0_protocol_and_receipts.py` | 3 | Frozen P0 manifest, canonical receipts, recovery-only vs screening-supported claim bar |
| `tests/test_pilot_checks.py` | 9 | Day 1 pilot probability validation & dry-run plan invariants |
| `tests/test_research5_math_acceptance.py` | 49 | All **43** Research 5 math IDs (`PV-1..8`, `TS-1..6`, `CF-1..9`, `CP-1..10`, `LK-1..10`) intact; `PV-7` upgraded to invoke `decide()` |
| `tests/test_science_engine.py` | 21 | Probability validation, temperature scaling, conformal, CP screening, baselines |
| `tests/test_validation.py` | 32 | Day 1 response validator & `SarvamPrismClient` contract |
| **Total** | **384** | **0 failed, 0 skipped, 0 warnings** |

### 2.2 Independent Research 5 Math Acceptance Suite

- **Command:** `pytest -vv tests/test_research5_math_acceptance.py`
- **Result:** **`49 passed in 0.62s`** (exit `0`)
- **ID Count Audit:** `PV`: 8, `TS`: 6, `CF`: 9, `CP`: 10, `LK`: 10 = **43 distinct IDs / 49 parametrized cases** intact. `PV-7` (`test_pv_7_threshold_uses_p_top_only_ignores_rescaled_confidence`) verified invoking `decide()` directly.

### 2.3 Streamlit Headless UI Smoke Suite (`AppTest`)

- **Command:** `pytest -vv tests/test_app_and_service.py`
- **Result:** **`4 passed in 1.77s`** (exit `0`)

### 2.4 Offline 4-Language CLI Scenario Demo

- **Command:** `PYTHONPATH=src python3 -m conformaindic.demo --mode offline-fixture`
- **Exit code:** `0` (zero live API calls)
- **Observed key output:**
  - `Baseline status: UNCERTIFIED_PRELIMINARY_BASELINE (certified=False)`
  - `kn-IN` (`alarm`, `p_top=0.8400`, `conf=0.8306`) -> `RECOMMEND_HUMAN_REVIEW`
  - `ta-IN` (`weather`, `p_top=0.7800`, `conf=0.7671`) -> `RECOMMEND_HUMAN_REVIEW`
  - `hi-IN` (`calendar`, `p_top=0.9100`, `conf=0.9047`) -> `AUTO_ROUTE_CANDIDATE`
  - `en-US` (`transport`, `p_top=0.9300`, `conf=0.9259`) -> `AUTO_ROUTE_CANDIDATE`

### 2.5 Pilot Plan Dry-Run

- **Command:** `python3 src/pilot.py --balance-before 100 --dry-run`
- **Exit code:** `0`
- **Exact stdout:**
  ```text
  Pilot plan: 36 calls (cap 48), credit cap 5, balance-before 100.0
  Dry run: no calls made.
  ```

### 2.6 Frozen Specs & Hygiene G `.gitignore` Checks

- `git diff specs/` -> `0` lines (all 3 frozen spec files byte-identical).
- `git check-ignore -v src/conformaindic/data/massive.py` -> exit `1` (no match; package module is trackable).
- `git check-ignore -v data/massive-1.1/amazon-massive-dataset-1.1.tar.gz` -> exit `0` (`.gitignore:14:/data/`).
- `git check-ignore -v .env` -> exit `0` (`.gitignore:1:.env`).

### 2.7 Secret, Credential & Personal-Path Scan

- **Scope:** All `77` non-ignored text source/test/doc/config/result files in workspace (excluding `.env`, raw `data/`, `.git/`, caches, and prior `.zip`).
- **Checks:** Exact match against local `.env` secret value(s) (`1` secret checked without printing), `sk-*` key patterns, `SARVAM_API_KEY=` assignments, `Bearer` tokens, PEM private keys, home-directory personal paths, and personal email addresses.
- **Result:** **`CLEAN` (`0` findings)**.

### 2.8 Documentation Relative-Link Audit

- **Scope:** `README.md` + all Markdown files under `docs/`.
- **Result:** `19` Markdown files inspected, `67` local links checked, **`0` broken links** (re-checked after adding this report and [`FINDING_REMEDIATION_MATRIX.md`](FINDING_REMEDIATION_MATRIX.md)).

---

## 3. Verifier Adversarial Discovery & Remediation Loop

During Phase 2 adversarial inspection, the verifier constructed an offline `MockTransport` HTTP 500 error echoing a test secret inside `error.code`, `error.request_id`, `error.param`, and `error.message` against `PrismDecisionAdapter.classify()`. Although `str(err)` was scrubbed, `PrismAPIError.code`, `.request_id`, and `.param` leaked the raw secret because `prism_client.py` (frozen pending Diff A approval) passes raw error fields and `src/conformaindic/integrations/prism.py` previously forwarded them unscrubbed.

- **Action:** Bounced to `@product-app` with exact reproduction evidence.
- **Resolution:** Fixed in `src/conformaindic/integrations/prism.py:139-147` (`scrub_secret` applied to `code`, `request_id`, `param`) and covered by an HTTP 500 attribute-scrubbing test across all 7 adapters in `tests/test_cp10_adapter_security_adversarial.py`.
- **Re-verification:** Independent probe confirmed `C_[REDACTED]`, `R_[REDACTED]`, `P_[REDACTED]`; full regression suite passed (`384 passed`).

---

## 4. Checkpoint Verdict Summary (CP8–CP13)

| Checkpoint | Scope | Verdict |
|---|---|---|
| **CP8** | Statistical correctness (`F1`, `F2`, `F3`, `F4`, `F6`) + Governance fail-closed (`F5` + `PV-7` via `decide()`) | **PASS** |
| **CP9** | Read-only MASSIVE 1.1 leakage recount (`F7`), multiplicity pre-registration (`D14`), pilot hardening plan (`F8`) — proposal-only | **PASS** |
| **CP10** | Adapter security (`F9` real-client bypass, pre-send counters, secret scrubbing) + approved 7-product target alignment (Token Factory excluded, Dictate `NOT_IMPLEMENTED`) | **PASS** |
| **CP11** | Bundle integrity (`F10` full security fields + unsigned trust model) + `.gitignore` Hygiene `G` (`/data/`) | **PASS** |
| **CP12** | Complete offline verification suite (`384 passed`, 43/43 Research 5 IDs, Streamlit AppTest, CLI demo, pilot dry-run, immutable specs, secret scan, doc links) | **PASS** |
| **CP13** | Grounded quality audit & consolidated owner approval register ([`CP13_QUALITY_AND_APPROVAL_REGISTER.md`](CP13_QUALITY_AND_APPROVAL_REGISTER.md)) | **PASS** |
