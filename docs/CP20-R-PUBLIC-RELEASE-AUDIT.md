# CP20-R — Public-Release, Git History & Offline Deployment Audit

**Status:** **`FINAL_RELEASE_CANDIDATE_READY`** *(awaiting separate owner approval for commit/push, root `LICENSE` choice, and Streamlit Community Cloud deploy)*  
**Commits / Pushes / Deployments / Live API Calls Executed:** **`0`**  
**`APPROVED_PLAN_SHA256`:** `None` (unchanged)

---

## 1. Source Sanitization Completed (Final Release Clearance)

Two public source files held non-secret historical literals; both were replaced cleanly without altering existing tests or private runtime evidence:

| File | Line(s) | Change | Runtime Impact |
| :--- | :--- | :--- | :--- |
| [`src/conformaindic/prism_client.py`](../src/conformaindic/prism_client.py) | `82` | Replaced historical Day 1 `request_id` literal inside `DAY1_HISTORICAL_SOURCE` with `"recorded-in-local-live-day1-smoke"` | Used only as historical source metadata; private ledger & receipts on disk untouched |
| [`src/pilot.py`](../src/pilot.py) | `293`, `295`, `300`, `1849` | Replaced docstring / `ValueError` / CLI `--balance-before` example strings matching historical balance values with `'100.00'` / `100.00` / `'100'` | Zero behavior change |
| [`pyproject.toml`](../pyproject.toml) | `6`, `15` | Updated `version` to PEP 440-compliant `"0.2.0"` and aligned `"streamlit>=1.58.0"` with `requirements.txt` | Enables clean offline `pip install` in clean checkouts |
| [`.streamlit/config.toml`](../.streamlit/config.toml) | `9–13` | Appended `[browser] gatherUsageStats = false` and `[client] toolbarMode = "viewer"` | Keyless viewer-mode deployment hygiene; `[theme]` preserved |
| [`tests/test_cp20r_public_release.py`](../tests/test_cp20r_public_release.py) | `100–170` | Expanded redaction scan to **all** public candidate text files (`src/`, `docs/`, `specs/`, `tests/`, `results/`, root files & `.streamlit/config.toml`), strengthened integer-balance and local-agent-metadata guards, and verified clean-checkout compatibility | Guards against future regressions |

---

## 2. Disposition of All 12 Flagged Historical Documents

All original private files remain preserved **byte-for-byte on disk**; zero evidence was deleted.

| # | Document | Tracked? | Remediation | Verification |
| ---: | :--- | :--- | :--- | :--- |
| 1 | `docs/PRISM_API_EVIDENCE.md` | Tracked (`HEAD`) | Original backed up to `results/private_backups/PRISM_API_EVIDENCE.original.md` (gitignored); 3 lines redacted (`<REDACTED_DAY1_REQUEST_ID>`, `<REDACTED_2DP_BALANCE>`, `<REDACTED_BALANCE>`). Technical schema, tokens (`403` in / `0` out), latency & vectors preserved. | `0` balance / request-ID hits |
| 2 | `docs/PHASE1B-PILOT-REPORT.md` | Untracked | Excluded via `.gitignore` (preserved intact on disk) | Ignored by `git` |
| 3 | `docs/CP17-LIVE-READINESS-PROPOSAL.md` | Untracked | Excluded via `.gitignore` (preserved intact on disk) | Ignored by `git` |
| 4 | `docs/CONFORMAINDIC-LIVE-VERIFICATION-PROPOSAL.md` | Untracked | Excluded via `.gitignore` (preserved intact on disk) | Ignored by `git` |
| 5 | `docs/CONFORMAINDIC-PILOT-READINESS.md` | Untracked | Excluded via `.gitignore` (preserved intact on disk) | Ignored by `git` |
| 6 | `docs/CP17-R-REMEDIATION-REPORT.md` | Untracked | Excluded via `.gitignore` (preserved intact on disk) | Ignored by `git` |
| 7 | `docs/API_AUTHORIZATION_PROPOSAL.md` | Untracked | Excluded via `.gitignore` (preserved intact on disk) | Ignored by `git` |
| 8 | `docs/CP13_QUALITY_AND_APPROVAL_REGISTER.md` | Untracked | Excluded via `.gitignore` (preserved intact on disk) | Ignored by `git` |
| 9 | `docs/CP17-R-LIVE-EXECUTION-RUNBOOK.md` | Untracked | Excluded via `.gitignore` (preserved intact on disk) | Ignored by `git` |
| 10 | `docs/CP17-VR-INDEPENDENT-VERIFICATION.md` | Untracked | Excluded via `.gitignore` (preserved intact on disk); link removed from `README.md` | Ignored by `git` |
| 11 | `docs/CP9_PILOT_HARDENING_EXECUTION_PLAN.md` | Untracked | Excluded via `.gitignore` (preserved intact on disk) | Ignored by `git` |
| 12 | `docs/RESEARCH5_RECONCILIATION.md` | Untracked | Excluded via `.gitignore` (preserved intact on disk) | Ignored by `git` |

---

## 3. Targeted Secret & Redaction Scan (`143` Candidate Files · `137` Text Files)

### Full Public Candidate Scan (`src/`, `docs/`, `specs/`, `tests/`, `results/`, root & `.streamlit/`)

| Pattern | Matches | Notes |
| :--- | ---: | :--- |
| Real `SARVAM_API_KEY=...` assignment | **`0`** | Clean |
| Real `sk_...` token | **`0`** | Clean |
| Personal home-directory path | **`0`** | Clean |
| Local agent scratch metadata path / session ID | **`0`** | Clean (outside guard regex assertions in the 3 guard test files) |
| Historical balance literal (`<redacted-2dp-balance>` / integer) | **`0`** | Clean across all candidate files (including `src/pilot.py`, `docs/`, and `tests/`, outside guard regex assertions) |
| Historical request-ID literal (`<redacted-day1-request-id>`) | **`0`** | Clean (cleared in `src/conformaindic/prism_client.py` and `docs/PRISM_API_EVIDENCE.md`) |
| Email-like string | **`2`** | Non-personal URL-userinfo test descriptions in `docs/CP17-R-INDEPENDENT-VERIFICATION.md:80` quoting URL-rejection unit tests (`supersecret@api.sarvam.ai`, `secretpass@api.sarvam.ai`) |

- Path exclusion check: Only `.env.example` (blank template `SARVAM_API_KEY=`) appears in the candidate list. **Zero** `.env`, `*.lock`, `*.zip`, `data/`, `private_backups/`, `pilot_attempts.jsonl`, `pilot_budget_ledger.json`, `pilot_checkpoint.json`, `pilot_probe_*`, `pilot_batch*_billing_observation.json`, `live_day1*`, or `exploratory_smoke_*` files appear.

### Benign Synthetic Literals Inside `tests/` Only (Intentionally Preserved)

All remaining pattern-like literals inside `tests/` are synthetic unit-test fixtures (all historical balance literals in `tests/test_cp17r_probe_and_ledger.py` and `tests/test_p2_pilot_hardening.py` were replaced with synthetic `500.00`-series values in CP20-R2):

- **Dummy `sk-` API-key tokens (9 files):** `tests/test_baseline_and_demo.py`, `tests/test_cp10_adapter_security_adversarial.py`, `tests/test_cp17r_endpoint_and_docai.py`, `tests/test_cp17r_probe_and_ledger.py`, `tests/test_cp17vr_evidence_integrity.py`, `tests/test_integrations_7products.py`, `tests/test_p2_pilot_hardening.py`, `tests/test_p3_dictate_and_workflows.py`, `tests/test_validation.py`.
- **Synthetic email/userinfo strings (2 files):** `tests/test_cp17r_endpoint_and_docai.py` (2), `tests/test_cp17r_probe_and_ledger.py` (1).
- **Redaction-guard regex definitions (3 files):** `tests/test_cp17vr_cached_pilot_view.py`, `tests/test_cp18_command_center.py`, `tests/test_cp20r_public_release.py`.

---

## 4. Git History Disposition

- Existing commits `5644be5` and `b94d449` on `origin/main` are **retained as-is** per owner decision — **no history rewrite and no force-push**.
- Prior history contains **0** `.env` files, **0** API keys, **0** personal home-directory paths, and **0** personal emails.
- Commit `b94d449` (already public) retains Day 1 operational metadata (request ID and balance) in historical versions of `README.md` and `docs/PRISM_API_EVIDENCE.md`; the new commit candidate redacts `HEAD` going forward.

---

## 5. Sarvam AI Hackathon IP & Recommended License (`C-06`)

- **IP summary (public Sarvam AI ToS/EULA & hackathon terms):**
  - **You retain** ownership of your application source code, prompts, and inputs.
  - **Sarvam AI (Axonwise Pvt Ltd) retains** 100% of Sarvam IP (models, APIs, weights, documentation, brand/logos).
  - **Open Initiative** supports open-source submission with attribution and compliance with third-party data/media rules (see [`THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md)).
  - **Caveat:** Event-specific 2026 hackathon Discord/rulebook prize-transfer or publicity clauses are not publicly indexed online; do a quick check of the official event rulebook before adding the root `LICENSE`.
- **Recommended license:** **`Apache-2.0`**
  - Explicit patent grant, clear **trademark exclusion** protecting Sarvam AI marks, strong enterprise/research posture, and full compatibility with MIT/BSD-3-Clause/Apache-2.0 Python dependencies and `CC BY 4.0` MASSIVE 1.1 attribution.
  - Simpler permissive alternative: **`MIT`**.
- **Current status:** No root `LICENSE` file exists yet — awaiting explicit owner confirmation before creating one.

---

## 6. Exact Public Commit Candidate (`143` Files Total)

Generated via `git ls-files --cached --others --exclude-standard` (verified zero ignored/private files; full per-file list and SHA-256 checksums in [`docs/CP20-R2-FILE-MANIFEST.md`](CP20-R2-FILE-MANIFEST.md)):

| Directory | Files | Contents |
| :--- | ---: | :--- |
| `(root)` | `7` | `.env.example`, `.gitignore`, `README.md`, `THIRD_PARTY_NOTICES.md`, `pyproject.toml`, `requirements.txt`, `streamlit_app.py` |
| `.streamlit/` | `1` | `config.toml` |
| `docs/` | `48` | `43` public `.md` documents (including `CP20-R2-FILE-MANIFEST.md` and `CP20-R2-VERIFICATION-REPORT.md`) + `5` sanitized PNG screenshots under `docs/screenshots/` |
| `results/` | `6` | `candidate_frozen_p0_plan.json`, `massive_1_1_audit.json`, `massive_1_1_option3_manifest.json`, `pilot_train_manifest.json`, `fixtures/fixture_provenance.json`, `fixtures/synthetic_doc_en_1page.pdf` |
| `specs/` | `3` | Frozen specifications (unchanged: `git diff --stat specs/` is empty) |
| `src/` | `49` | Full `conformaindic` package (`ui/`, `science/`, `governance/`, `integrations/`, `data/`), `pilot.py`, `exploratory_smoke.py` |
| `tests/` | `29` | Full offline regression, mathematical, governance, security, UI & public-release test suites |
| **Total** | **`143`** | **Zero private runtime artifacts, zero raw datasets, zero credentials** |

---

## 7. Keyless Streamlit Community Cloud Deployment Configuration

- **Entrypoint:** [`streamlit_app.py`](../streamlit_app.py) — prepends `src/`, deletes `SARVAM_API_KEY` from `os.environ` if ever injected, and forces `CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1`.
- **Dependencies:** [`requirements.txt`](../requirements.txt) (`streamlit>=1.58.0`) and [`pyproject.toml`](../pyproject.toml) (`version = "0.2.0"`, `streamlit>=1.58.0`, verified offline `pip install` PASS).
- **Config:** [`.streamlit/config.toml`](../.streamlit/config.toml) — light ConformaIndic theme, `[browser] gatherUsageStats = false`, `[client] toolbarMode = "viewer"`.
- **Secrets:** **Leave completely empty** in Streamlit Community Cloud.
- **Private pilot panel:** Renders a calm, friendly missing-evidence notice (`MISSING` / `PRIVATE_EVIDENCE_NOT_INCLUDED`, zero `st.error`, zero pilot metrics, no CP17-V badge) because `results/pilot_attempts.jsonl` is gitignored; tampered files still fail closed loudly with `DIGEST_MISMATCH`.

---

## 8. Final Offline Verification Summary (CP20-R2)

- **Private workspace network-blocked regression suite (`env -u SARVAM_API_KEY`, non-loopback sockets blocked):** **`750 passed, 0 failed, 0 skipped, 0 warnings in 44.41s`** (`PRIVATE_PYTEST_EXIT=0`, `AF_INET_CONNECT_ATTEMPTS=0`, `NON_LOOPBACK_BLOCKED=0`).
- **Clean temporary checkout network-blocked regression suite (`141` pre-report / `143` final candidate files, zero private files):** **`744 passed, 0 failed, 6 skipped, 0 warnings in 28.21s`** (`CLEAN_CHECKOUT_PYTEST_EXIT=0`, `AF_INET_CONNECT_ATTEMPTS=0`; all 6 skips are expected `skipif` guards for gitignored private Day-1 cache [1] and raw MASSIVE 1.1 data [5]).
- **Clean temporary checkout offline install & 8-workflow AppTest:** Offline `pip install --no-build-isolation --no-deps --no-index` built `conformaindic-0.2.0-py3-none-any.whl` (`exit 0`, clean imports with `SARVAM_API_KEY` unset); all 8 UI workflows passed (`0` exceptions, `0` `st.error`, `AF_INET=0`). See [`docs/CP20-R2-VERIFICATION-REPORT.md`](CP20-R2-VERIFICATION-REPORT.md).
- **Baseline integrity manifest (`cp18_baseline_shas.json`):** **`20/20 MATCH`**, `0` mismatches.
- **Frozen specifications:** `git diff --stat specs/` is **empty**; `0` staged files; `APPROVED_PLAN_SHA256 = None`.
- **Private ledgers preserved untouched:**
  - Phase 1 Prism ledger: `33/48` (`historical_calls=1`, `attempts_recorded=32`, `in_flight_requests={}`); checkpoint `status="closed"`, `batch_index=5`, `cumulative_credits_consumed="0.14"` (under `5.00` detection-only ceiling).
  - Phase 2/3 exploratory ledger: `sequence=1`, `phase2-6products` (`0/6` jobs, `0/13` HTTP, `0.00/3.00` credits), `phase3-10lang-exploratory` (`0/14` jobs, `0/21` HTTP, `0.00/2.00` credits).

---

## 9. Exact Commit, Push & Deploy Steps (For Separate Owner Approval — NOT Executed)

```bash
# 1. Confirm you are on main and inspect the candidate (expect 143 total files, zero private files)
cd "<path-to-repo>/Sarvam"
git status --short
git ls-files --cached --others --exclude-standard | wc -l

# 2. (Optional, after checking the 2026 rulebook) Add root LICENSE (recommended: Apache-2.0)
#    Only run once you confirm your license choice.

# 3. Stage the sanitized candidate and double-check nothing private is staged
git add -A
git diff --cached --name-only | grep -E '(\.env$|\.lock$|\.zip$|^data/|private_backups|pilot_attempts|pilot_budget_ledger|pilot_checkpoint|exploratory_smoke_|live_day1)' || echo "CLEAN"

# 4. Commit and push (no history rewrite, no force-push)
git commit -m "chore(release): sanitized CP18/CP20-R2 offline public release candidate"
git push origin main
```

**Streamlit Community Cloud Deployment (after push):**
1. Go to `share.streamlit.io` → **Create app**.
2. Repository: `Mithran-07/Sarvam-Year-End-Hackathon-2026`, Branch: `main`, **Main file path:** `streamlit_app.py`.
3. Python version: `3.11+` → **Advanced settings → Secrets: leave completely empty** → **Deploy**.
4. Post-deploy check: confirm `0` console errors, `0` external CDN requests, `Offline workbench` + `Certification off` badges visible, and fail-closed private pilot view.

---

## 10. Remaining Owner Decisions Before Push / Deploy

1. **`OD-6` Release Authorization:** Explicit approval to run the commit, push, and Streamlit Community Cloud deploy steps above.
2. **`C-06` License Confirmation:** Confirm `Apache-2.0` (recommended) or `MIT` after a quick check of event-specific 2026 hackathon rulebook/Discord terms.
3. **Separate Live Gates (Unchanged):** `OD-3` (auto-top-up), fresh 2dp balance, Phase 2 Ready-4 live smoke (`105B`, `Mayura`, `Bulbul`, `Document AI`), speech WAV fixtures (`Saaras`, `Dictate`), `OD-1`/`OD-2`/`OD-5`, and `APPROVED_PLAN_SHA256 = None`.
