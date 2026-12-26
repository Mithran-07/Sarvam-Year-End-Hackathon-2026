# CP20-R2 — Clean-Checkout Verification & Reconciliation Report

**Status:** **`RELEASE_CANDIDATE_READY`** *(awaiting separate owner approval for commit/push, root `LICENSE` choice, and Streamlit Community Cloud deployment)*  
**Commits / Pushes / Deployments / Live API Calls Executed:** **`0`**  
**Credits Spent in CP20-R2:** **`0.00`**  
**`APPROVED_PLAN_SHA256`:** `None` (unchanged)

---

## 1. Reconciliation: CP20-V Findings vs. CP20-R / CP20-R2 Remediation

CP20-V independently audited the CP20-R release candidate in a clean public checkout (excluding all gitignored private files) and surfaced clean-checkout test failures, registry/language call-count discrepancies, public demo UX gaps, accessibility contrast/target gaps, packaging metadata errors, and residual redaction gaps. Every item has been reconciled and independently verified in CP20-R2:

| # | Area / CP20-V Finding | CP20-R State | CP20-R2 Remediation & Verified State |
| ---: | :--- | :--- | :--- |
| 1 | **Clean-checkout test failures** | 8 tests failed when gitignored private files (`results/pilot_attempts.jsonl`, `results/live_day1_smoke.json`, `results/pilot_budget_ledger.json`, excluded historical docs) were absent | **`0 failed` in clean checkout (`744 passed, 0 failed, 6 skipped, 0 warnings`)** and **`750 passed, 0 failed, 0 skipped, 0 warnings`** in private workspace (all private assertions preserved when files exist; synthetic 32-row fixture fallback verifies all negative loader checks in clean checkouts) |
| 2 | **Packaging PEP 440 defect (`pyproject.toml`)** | `version = "0.2.0-day2"` failed PEP 440 validation during offline `pip install`; `streamlit>=1.35.0` lagged `requirements.txt` | Updated `pyproject.toml` to `version = "0.2.0"` and `streamlit>=1.58.0`. Offline `pip install --no-build-isolation --no-deps --no-index` built `conformaindic-0.2.0-py3-none-any.whl` (`exit 0`) and imported cleanly with `SARVAM_API_KEY` unset |
| 3 | **Sarvam Prism call-count & language status reconciliation** | Registry listed `live_calls_executed=1`; `ta-IN`/`hi-IN`/`en-US` showed `UNVERIFIED_LIVE` despite 8 canonical 60-intent pilot calls each | `src/conformaindic/integrations/registry.py` reconciled to `live_calls_executed=33` (`LIVE_SMOKE_VERIFIED`), explicitly distinguishing **32 canonical 60-intent MASSIVE 1.1 `train` pilot calls** (`8` each across `kn-IN`, `ta-IN`, `hi-IN`, `en-US`) vs. **1 separate Day-1 18-scenario `kn-IN` smoke call** (never pooled or certified). All 4 primary benchmark languages marked `LIVE_SMOKE_VERIFIED` on Prism only; other 6 products remain `0` live calls (`UNVERIFIED_LIVE`); 7 exploratory languages remain `UNVERIFIED_LIVE` across all 7 products; Token Factory remains excluded |
| 4 | **Public Fixture-Only Demo UX & honesty** | Single static fixture per language; custom text silently reused default probabilities; missing Day-1 cache checkbox not disabled | Added `CuratedFixtureExample` (3 genuinely distinct deterministic scenarios per language with distinct `Top Intent` and `Raw Top Probability` outputs), explicit amber honesty banner (`"Custom text not scored — Public Fixture-Only Demo"`) on unmatched custom text, disabled `wf_a_day1_live` when private cache is absent, and topbar `Public Fixture-Only Demo` pill |
| 5 | **Missing vs. tampered private pilot UX** | Missing gitignored `results/pilot_attempts.jsonl` showed red `st.error` in clean checkouts | Added `unavailable_reason` (`PRIVATE_EVIDENCE_NOT_INCLUDED` vs. `MANIFEST_MISSING` vs. `TAMPERED_OR_MODIFIED` vs. `MALFORMED_OR_INVALID`). Clean checkouts show calm neutral notice (`MISSING`, `0` `st.error`, zero pilot metrics, no CP17-V badge); tampered files still fail closed loudly with `st.error` + `DIGEST_MISMATCH` |
| 6 | **Accessibility & navigation callbacks** | Muted token `#7A8B87` (`3.58:1` AA-large only); `0.625rem` (`10px`) micro-labels; `40px`/`42px` desktop targets; broken `.ci-nav-active-marker` CSS rule; observatory cross-tab buttons lacked `on_click` callbacks | Darkened muted token to `#526663` (Python-verified sRGB WCAG 2.1 contrast: **`6.11:1`** on `#FFFFFF`, **`5.62:1`** on `#F4F6F4` — AA normal-text pass); bumped micro-labels to `0.6875rem` (`11px`); bumped `[data-baseweb="tab"]` and sidebar nav buttons to `min-height: 44px`; fixed adjacent-sibling `:has(.ci-nav-active)` / `:has(.ci-nav-default)` CSS selectors; wired `obs_open_evidence_btn` and `obs_return_to_analysis_btn` `on_click=navigate_to` callbacks |
| 7 | **Residual redaction & test hygiene** | Integer balance examples in `src/pilot.py:300`, `docs/PILOT_HARDENING_PROPOSAL.md`, `docs/PRISM_API_EVIDENCE.md:100`, `docs/CP20-R-PUBLIC-RELEASE-AUDIT.md:52`, and synthetic balance values in 2 test files; local snapshot path phrasing in `docs/CP15-INTEGRATION-REPORT.md` | Sanitized all remaining literals across `src/`, `docs/`, and `tests/`; strengthened `tests/test_cp20r_public_release.py` to scan **all** public candidate text files for API-key assignments, personal home paths, local agent metadata paths, integer/decimal redacted balance literals, and recorded request IDs (`0` hits) |
| 8 | **CC BY 4.0 & Sarvam ToS/IP release gate** | Partial dataset attribution; release gate summary split across docs | Expanded `THIRD_PARTY_NOTICES.md` with canonical MASSIVE 1.1 links (GitHub + Hugging Face), explicit CC BY 4.0 §3(a)(1)(B) Changes-Made & Non-Endorsement Notice, and formal Sarvam ToS/IP + Hackathon IP release gate (`C-06` / `OD-6` + `C-04`) |

---

## 2. Offline Verification Results (Network-Blocked)

All test runs executed with `SARVAM_API_KEY` unset and non-loopback `socket.socket.connect` / `socket.create_connection` monkeypatched to raise `OSError`.

### 2.1 Main Private Workspace

- **Command:** `env -u SARVAM_API_KEY PYTHONPATH=src python3 -m pytest -q -rs` (socket-guarded)
- **Result:** **`750 passed, 0 failed, 0 skipped, 0 warnings in 44.41s`**
- **Exit Code:** `0` · **`AF_INET_CONNECT_ATTEMPTS=0`** · **`NON_LOOPBACK_BLOCKED=0`**

### 2.2 Clean Temporary Checkout (Requirement 10)

- **Setup:** Copied **only** `git ls-files --cached --others --exclude-standard` (`141` pre-report candidate files; `143` final after adding CP20-R2 manifest & report) into `/tmp/conformaindic_cp20r2_clean` with `git init -q && git add -A`. Confirmed zero `.env`, zero `data/`, zero `results/private_backups/`, zero `pilot_attempts.jsonl` / ledgers / checkpoints / Day-1 live caches, and zero excluded historical docs. Both temporary directories (`/tmp/conformaindic_cp20r2_clean` and `/tmp/cp20r2_pkg_check`) were **removed** upon completion (`clean_exists=False`, `pkg_exists=False`).
- **Result:** **`744 passed, 0 failed, 6 skipped, 0 warnings in 28.21s`**
- **Exit Code:** `0` · **`AF_INET_CONNECT_ATTEMPTS=0`** · **`NON_LOOPBACK_BLOCKED=0`**
- **Exact Skip Reasons (all 6 are expected `skipif` guards for gitignored private local artifacts):**
  1. `tests/test_a1_acceptance.py:331` — *Gitignored Day 1 live cache not present in this checkout.*
  2. `tests/test_cp15_integration.py:199` — *Local MASSIVE 1.1 directory absent in standalone extract.*
  3. `tests/test_cp9_leakage_and_hygiene_readonly.py:236` — *Local raw MASSIVE 1.1 directory not present*
  4. `tests/test_p1_dataset_leakage.py:403` — *Local raw MASSIVE 1.1 directory not present*
  5. `tests/test_p1_dataset_leakage.py:447` — *Local raw MASSIVE 1.1 directory not present*
  6. `tests/test_p2_pilot_hardening.py:824` — *Local raw MASSIVE 1.1 directory not present*

### 2.3 Clean-Checkout Offline Package Install Check

- **Command:** `env -u SARVAM_API_KEY python3 -m pip install --no-build-isolation --no-deps --no-index --target /tmp/cp20r2_pkg_check .`
- **Build & Install Result:** **`exit 0`** — built `conformaindic-0.2.0-py3-none-any.whl` (`247,103` bytes) and installed cleanly without network access.
- **Import Verification (`SARVAM_API_KEY` unset):**
  - `PYTHONPATH=/tmp/cp20r2_pkg_check` → `import conformaindic`: **`exit 0`** (`SARVAM_API_KEY` absent).
  - `PYTHONPATH=/tmp/cp20r2_pkg_check:<clean_dir>` → `import conformaindic, streamlit_app`: **`exit 0`** (`SARVAM_API_KEY` absent, `CONFORMAINDIC_PUBLIC_OFFLINE_ONLY="1"`).

---

## 3. Clean-Checkout All-8-Workflow UI Verification (`streamlit.testing.v1.AppTest`)

Executed inside the clean temporary checkout against `streamlit_app.py` with `SARVAM_API_KEY` unset and non-loopback sockets blocked (`AF_INET=0`, `BLOCKED=0`, `0` exceptions):

| # | Workflow | Key Assertions Verified | Status |
| ---: | :--- | :--- | :--- |
| 1 | **Text** | `wf_a_day1_live` disabled in clean checkout; switching `wf_a_example_kn-IN` across all 3 curated examples yielded 3 genuinely distinct outputs (`kn-IN-default-01` → `alarm` / `84.0% (0.8400)`, `kn-IN-ambiguous-02` → `lists` / `56.0% (0.5600)`, `kn-IN-high-ptop-03` → `play` / `92.0% (0.9200)`); entering unmatched custom text displayed amber `"Custom text not scored — Public Fixture-Only Demo"` notice | **`PASS`** |
| 2 | **Speech** | Confirmed transcript gate `wf_b_confirm_kn-IN` rendered governed result cleanly (`0` exceptions) | **`PASS`** |
| 3 | **Document** | Enabled injection fixture (`wf_c_inject=True`) and confirmed gate `wf_c_confirm_kn-IN_True`; verified prompt-injection quarantine (`DISABLED_DATA_ONLY`) | **`PASS`** |
| 4 | **Translate** | Confirmed translation gate `wf_d_confirm_kn-IN`; verified `TRANSLATED_ROBUSTNESS_PATH` isolation | **`PASS`** |
| 5 | **Review + Dictate** | Selected `od-IN` (`wf_e_lang`) and confirmed (`wf_e_confirm_od-IN`); verified `or-IN` Dictate locale split and `can_override_decision=False` | **`PASS`** |
| 6 | **Language lab** | Verified exact `CACHED_PILOT_BANNER`, calm neutral notice (`MISSING`, `PRIVATE_EVIDENCE_NOT_INCLUDED`, `"Private pilot evidence not included in public checkout"`), **`0` `st.error`**, absence of `20/24` / `28/32` / `CP17-V Audit Status:`, **`7`** `.ci-readiness-card` indicators, and synthetic observatory | **`PASS`** |
| 7 | **Evidence & policy** | Clicked `obs_open_evidence_btn` → transitioned to `Evidence & policy`, verified tamper-verification matrix; clicked `obs_return_to_analysis_btn` → transitioned back to `Text` | **`PASS`** |
| 8 | **Product readiness** | Verified `Sarvam Prism` reconciled `33` calls separating `32` canonical 60-intent pilot calls vs. `1` separate Day-1 18-scenario call, other 6 ratified products at `0` calls, `Token Factory` excluded, 4 primary benchmark languages `LIVE_SMOKE_VERIFIED` on Prism only (`UNVERIFIED_LIVE` on all other 6 products), and 7 exploratory languages `UNVERIFIED_LIVE` across all 7 products | **`PASS`** |

---

## 4. Full Secret, Privacy & Redaction Scan (`143` Candidate Files)

Scanned all **`137` text candidate files** (the `6` remaining candidate files are `5` sanitized PNG screenshots and `1` synthetic zero-PII PDF; guard-test regex assertion lines in the 3 guard test files are excluded only for their own pattern declarations):

| Pattern Category | Hits | Disposition |
| :--- | ---: | :--- |
| Real `SARVAM_API_KEY=...` assignment | **`0`** | Clean |
| Real `sk_...` API token | **`0`** | Clean |
| Personal home-directory path | **`0`** | Clean |
| Local agent scratch metadata path / session ID | **`0`** | Clean |
| Historical balance literal (decimal or integer) | **`0`** | Clean |
| Real recorded provider request ID | **`0`** | Clean |

---

## 5. Baseline Integrity, Frozen Specs & Private Ledger Preservation

- **Baseline SHA-256 manifest (`cp18_baseline_shas.json`, `preserved_20`):** **`20/20 MATCH`**, **`0` mismatches**.
- **Frozen specifications (`specs/`):** `git diff --stat specs/` is **empty** (3/3 files byte-for-byte unchanged).
- **Git staging index:** `git diff --cached --name-only` is **empty** (**`0`** staged files).
- **Scientific certification gate:** `conformaindic.science.p0_evidence.APPROVED_PLAN_SHA256` is **`None`**.
- **Phase 1 Prism Budget Ledger (`results/pilot_budget_ledger.json`, gitignored):** `33/48` calls (`historical_calls=1`, `attempts_recorded=32`, `in_flight_requests={}`).
- **Phase 1 Pilot Checkpoint (`results/pilot_checkpoint.json`, gitignored):** `status="closed"`, `batch_index=5`, `cumulative_credits_consumed="0.14"` (within `5.00` detection-only ceiling).
- **Phase 2/3 Exploratory Ledger (`results/exploratory_smoke_budget_ledger.json`, gitignored):** `sequence=1`, `phase2-6products` (`0/6` jobs, `0/13` HTTP requests, `0.00/3.00` credits), `phase3-10lang-exploratory` (`0/14` jobs, `0/21` HTTP requests, `0.00/2.00` credits).

---

## 6. Release Gate: Sarvam ToS, Media & Hackathon IP (`C-06` / `OD-6` + `C-04`)

Before executing any commit, push, or public deployment, the owner must confirm:

1. **`OD-6` Public Release Authorization:** Explicit owner approval to commit and push the `143`-file sanitized release candidate (detailed in [`docs/CP20-R2-FILE-MANIFEST.md`](CP20-R2-FILE-MANIFEST.md)) and deploy keyless offline mode to Streamlit Community Cloud.
2. **`C-06` Sarvam AI Terms of Service / API EULA & 2026 Hackathon IP Terms:** Confirm permitted open-source publication, benchmark metadata disclosure, and chosen root `LICENSE` (**`Apache-2.0`** recommended for patent grant and trademark exclusion protecting Sarvam AI marks; `MIT` as permissive alternative). No root `LICENSE` file has been created yet.
3. **`C-04` Bulbul v4 Flash Audio Non-Redistribution:** Zero Bulbul-generated audio is included in the repository; keep Bulbul audio excluded and unpublished unless cleared.
4. **Separate Live Execution Gates (Unchanged):** `OD-3` (auto-top-up), fresh 2dp balance check, Phase 2 Ready-4 live smoke (`105B`, `Mayura`, `Bulbul`, `Document AI`), consenting speech WAV fixtures (`Saaras`, `Dictate`), `OD-1`/`OD-2`/`OD-5`, and `APPROVED_PLAN_SHA256 = None`.

---

## 7. Copy-Pasteable Owner-Approval Commit, Push & Deploy Commands (NOT Executed)

```bash
# 1. Inspect working tree and verify exact 143-file public candidate (zero private files)
cd "<path-to-repo>/Sarvam"
git status --short
git ls-files --cached --others --exclude-standard | wc -l

# 2. (Optional, only after owner confirms C-06 / 2026 hackathon rulebook)
#    Add root LICENSE file (recommended: Apache-2.0)

# 3. Stage the sanitized release candidate and verify zero private paths are staged
git add -A
git diff --cached --name-only | grep -E '(\.env$|\.lock$|\.zip$|^data/|private_backups|pilot_attempts|pilot_budget_ledger|pilot_checkpoint|exploratory_smoke_|live_day1)' || echo "CLEAN"

# 4. Run public-release & hygiene guard suite before committing
env -u SARVAM_API_KEY PYTHONPATH=src python3 -m pytest tests/test_cp20r_public_release.py -q

# 5. Commit and push to origin/main (no history rewrite, no force-push)
git commit -m "chore(release): sanitized CP18/CP20-R2 offline public release candidate"
git push origin main
```

**Streamlit Community Cloud Deployment (after owner-approved push):**
1. Open `share.streamlit.io` → **Create app**.
2. Repository: `Mithran-07/Sarvam-Year-End-Hackathon-2026` · Branch: `main` · **Main file path:** `streamlit_app.py`.
3. Python version: `3.11+` · **Advanced settings → Secrets: leave completely empty** → **Deploy**.
4. Post-deploy verification: confirm `Public Fixture-Only Demo` + `Certification off` topbar pills, distinct outputs across all 3 curated examples, `"Custom text not scored — Public Fixture-Only Demo"` banner on custom input, calm `MISSING` notice in `Language lab` (`0` red errors), `0` console errors, and `0` external CDN requests.
