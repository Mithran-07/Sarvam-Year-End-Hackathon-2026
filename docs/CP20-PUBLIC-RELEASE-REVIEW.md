# CP20 — Public Release, Security, Licensing & Claim-Accuracy Review

**Status:** **`BLOCKED_PENDING_REDACTION_AND_OWNER_CLEARANCE` (`OD-6`)**  
**Candidate files scanned:** `145` non-ignored files (`git ls-files --cached --others --exclude-standard`)  
**Git commits / pushes performed:** **`0`**

> [!IMPORTANT]
> **Hardened `.gitignore` is now in place locally** — private runtime logs, ledgers, checkpoints, billing observations, locks, owner speech WAVs, Bulbul output audio, and root handover ZIPs are all ignored by Git. **However**, historical markdown docs and two pre-existing Python files still contain exact balances or recorded request IDs and **MUST be reviewed/redacted before any `git push` to a public repo.**

---

## 1. `.gitignore` Hardening Audit (Completed Locally)

- **Verified ignored (`git check-ignore` PASS):** `.env`, `data/`, `ConformaIndic-Day2-Independent-Audit.zip`, `results/pilot_attempts.jsonl`, `results/pilot_budget_ledger.json`, `results/pilot_checkpoint.json`, `results/pilot_probe_receipt.json`, `results/pilot_batch1_billing_observation.json`, `results/pilot-report.json`, `results/exploratory_smoke_budget_ledger.json`, `results/exploratory_smoke_attempts.jsonl`, `results/.sarvam_account_live.lock`, plus `results/fixtures/owner_speech_*.wav` and `results/fixtures/bulbul_*.wav`.
- **Verified still trackable (safe aggregate / synthetic):** `results/massive_1_1_audit.json`, `results/massive_1_1_option3_manifest.json`, `results/pilot_train_manifest.json`, `results/candidate_frozen_p0_plan.json`, `results/fixtures/synthetic_doc_en_1page.pdf`, `results/fixtures/fixture_provenance.json`.

---

## 2. Candidate-Repo Secret & Privacy Scan Results (`145` Files)

| Pattern | Files Matched | Category & Disposition |
| :--- | ---: | :--- |
| **`SARVAM_API_KEY=<real>`** | **`0`** | **CLEAN** — zero live credentials in candidate files |
| **Personal home paths** | **`0`** | **CLEAN** — zero personal home paths in candidate files |
| **`sk-...` tokens** | `7` | **Benign test placeholders only** (unit-test dummy strings in `tests/test_cp17r_endpoint_and_docai.py`, `test_cp17r_probe_and_ledger.py`, `test_integrations_7products.py`, `test_p2_pilot_hardening.py`, `test_p3_dictate_and_workflows.py`, `test_baseline_and_demo.py`, `test_validation.py`) — **0 real API keys** |
| **Email strings** | `3` | **Benign test/doc literals** (`docs/CP17-R-INDEPENDENT-VERIFICATION.md`, `tests/test_cp17r_endpoint_and_docai.py`, `tests/test_cp17r_probe_and_ledger.py`) |
| **Exact balances (`<redacted-2dp-balance>`)** | **`14`** | **ACTION REQUIRED BEFORE PUBLIC PUSH** — see table below |
| **Recorded request IDs (`2026122[56]_...`)** | **`7`** | **ACTION REQUIRED BEFORE PUBLIC PUSH** — see table below |

### Individual Public-Release Blockers: Files Containing Exact Balances or Recorded Request IDs

*(Per CP17-V guidance: keep exact account balances and provider request IDs private before pushing to a public GitHub repository.)*

| File | Balance Hits (`<redacted-2dp-balance>`) | Request ID Hits | Recommended Action Before `git push` |
| :--- | ---: | ---: | :--- |
| `docs/PHASE1B-PILOT-REPORT.md` | 12 | 36 | **Redact or keep private** (contains full Phase 1B billing steps & recorded IDs) |
| `docs/CP17-LIVE-READINESS-PROPOSAL.md` | 3 | 1 | **Redact or exclude** |
| `docs/PRISM_API_EVIDENCE.md` | 2 | 1 | **Redact or keep private** |
| `docs/CONFORMAINDIC-LIVE-VERIFICATION-PROPOSAL.md` | 1 | 1 | **Redact** |
| `docs/CONFORMAINDIC-PILOT-READINESS.md` | 1 | 1 | **Redact** |
| `docs/CP17-R-REMEDIATION-REPORT.md` | 0 | 1 | **Redact request ID** |
| `docs/API_AUTHORIZATION_PROPOSAL.md` | 1 | 0 | **Redact balance** |
| `docs/CP13_QUALITY_AND_APPROVAL_REGISTER.md` | 1 | 0 | **Redact balance** |
| `docs/CP17-R-LIVE-EXECUTION-RUNBOOK.md` | 1 | 0 | **Redact balance** |
| `docs/CP17-VR-INDEPENDENT-VERIFICATION.md` | 1 | 0 | **Review** (prosaic reference to `<redacted-2dp-balance>` check literal) |
| `docs/CP9_PILOT_HARDENING_EXECUTION_PLAN.md` | 2 | 0 | **Redact** |
| `docs/RESEARCH5_RECONCILIATION.md` | 1 | 0 | **Redact** |
| `src/pilot.py` | 3 | 0 | **Optional cleanup** (docstring/CLI-help example strings only) |
| `src/conformaindic/prism_client.py` | 0 | 1 | **Optional cleanup** (pre-existing historical Day 1 fixture ID literal) |
| `tests/test_cp17r_probe_and_ledger.py` | 13 | 0 | **Benign synthetic test fixture value** |
| `tests/test_p2_pilot_hardening.py` | 12 | 0 | **Benign synthetic test fixture value** |

**Fastest safe public-push path:** Stage and commit the clean public subset (`README.md`, `.gitignore`, `.streamlit/config.toml`, `pyproject.toml`, `requirements.txt`, `src/`, `tests/`, `specs/`, safe `results/` manifests/PDF, `docs/screenshots/`, `docs/CP18-*.md`, `docs/CP20-*.md`, `docs/CP17-VR-*.md`, `docs/CP17-R-FIXTURE-PROVENANCE.md`), while withholding the unredacted historical billing/request-ID docs listed above until redacted!

---

## 3. Attribution, Licensing & ToS Audit

| Item | Status | Notes |
| :--- | :--- | :--- |
| **Amazon MASSIVE 1.1 attribution** | **`PASS`** | Cited in `README.md` (CC BY 4.0, FitzGerald et al. 2022; derived from SLURP, Bastianelli et al. 2020). Raw dataset excluded via `.gitignore`. |
| **Zero direct source-code reuse** | **`PASS`** | Owner-mandated clean-room implementation (`docs/RESEARCH_PROVENANCE.md`). |
| **`C-04` Bulbul output audio redistribution** | **`BLOCKED` (open)** | Do **NOT** publish, commit, or redistribute Bulbul-generated audio. |
| **`C-06` Hackathon IP & benchmark publication terms** | **`BLOCKED` (open)** | Owner must confirm official Sarvam hackathon ToS/IP terms before publishing benchmark artifacts or public demos. |
| **Document AI 8-day retention** | **`DISCLOSED`** | Documented in `README.md`, `CP17-R-FIXTURE-PROVENANCE.md`, and `CP20-LIVE-VERIFICATION-PLAYBOOK.md`; only zero-PII synthetic PDF used. |
| **Owner speech consent (`kn-IN`, `or-IN`, `bn-IN`)** | **`BLOCKED`** | Pending self-authored/consenting-speaker WAV clips (`docs/CP17-R-FIXTURE-PROVENANCE.md`). |

---

## 4. Scientific Claim Accuracy Audit (vs `CP17-V-EVIDENCE-CLAIM-MATRIX.md`)

- **`README.md` & CP18 UI checked:**
  - `APPROVED_PLAN_SHA256 = None` disclosed prominently.
  - Zero certified `ACCEPT` claims, zero 5%-risk guarantees, zero conformal-coverage-bounds-risk conflation, zero top-1 accuracy claims from temperature scaling.
  - CP17-V audited exploratory pilot keeps exact banner `"Cached exploratory Prism pilot — MASSIVE 1.1 train — six matched items — no certification."` and separated denominators (`20/24` unique vs `28/32` requests).
  - Live unmeasured metrics labeled `Not measured` / `NOT MEASURED`.
  - Estimated INR (excl. GST) and observed hackathon credits never equated or converted.
  - Unsigned local SHA-256 hashes explicitly labeled internal-consistency-only (origin unauthenticated).
  - `Token Factory` excluded from active 7-product claims.
