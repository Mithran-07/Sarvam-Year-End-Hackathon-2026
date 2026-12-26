# CP18 Independent Verification Report

**Verifier Role:** Independent Read-Only Verifier (`verifier-cp18`)  
**Read-Only Boundary Honored:** Zero edits to `src/`, `tests/`, `.streamlit/`, `specs/`, `results/`, or other `docs/` files; zero live API calls; zero credits consumed; zero git commits/pushes/deployments.  
**Overall Verdict:** **`PASS_WITH_LIMITATIONS` — `CP18_READY_FOR_OWNER_REVIEW`**

---

## 1. Per-Checkpoint Verdict Table (`CP18-A` through `CP18-J`)

| Checkpoint | Scope | Verdict | Verification Evidence & Notes |
| :--- | :--- | :--- | :--- |
| **CP18-A** | Design system, offline theme & navigation shell | `PASS_WITH_LIMITATIONS` | `.streamlit/config.toml` and `ui/theme.py` match exact Figma tokens; `0` external URLs/CDN/imports; `8` `TAB_LABELS` & `4` `WORKSPACE_GROUPS` preserved; `15` HTML-escaped primitives pass XSS/clamping checks. Non-blocking CSS polish note: desktop sidebar active button pill highlight (see §5). |
| **CP18-B** | Workbench progressive disclosure & confirmation gates (Workflows A–E) | `PASS` | `workbench_views.py` implements 2-column `#FFFFFF` bordered cards, waiting/empty states, Speech/Document/Translate confirmation gates, `Prediction Set: Not available (uncalibrated)` upfront, separate `Raw Top Probability` vs `Rescaled Confidence`, `DISABLED_DATA_ONLY` injection alert, `TRANSLATED_ROBUSTNESS_PATH` isolation, Odia `od-IN`/`or-IN` split, and collapsed technical evidence expanders with all baseline widget keys intact. |
| **CP18-C** | Confidence vs. Evidence-Bound Reliability card | `PASS` | `render_confidence_vs_reliability_card()` rendered in completed decision state; explicitly displays `"A threshold crossing does not certify correctness."`, `Not measured` empirical correctness, `Missing` calibration evidence, `External action blocked`; zero fabricated improvement percentages. |
| **CP18-D** | Multilingual intelligence lab & cached exploratory pilot explorer | `PASS` | Exact `CACHED_PILOT_BANNER`, strict `20/24` unique pairs vs `28/32` total requests separation, matched cases `15353` & `10533`, `CP17-V Audit Status: PASS_WITH_LIMITATIONS`, fail-closed `DIGEST_MISMATCH` test (`audit_status=None`, zero leaked metrics), clearly separated synthetic research observatory. |
| **CP18-E** | 7 Scientific readiness indicators | `PASS` | All 7 indicators verified in rendered UI with explicit non-numeric statuses (`Not measured`, `Insufficient evidence`, `Not approved`; never `0`). |
| **CP18-F** | Unified 7-product reliability journey stepper | `PASS` | 8-stage stepper (`Input` -> `Review + Dictate`) with `<nav aria-label="...">` and `aria-current="step"` verified in workbench and readiness views. |
| **CP18-G** | Evidence & policy governance inspector | `PASS` | Verbatim `"Local hashes check internal consistency only; provider origin is not authenticated."`, `APPROVED_PLAN_SHA256 = None`, 7 tamper scenarios (`1` clean pass + `6` fail-closed failures), zero redaction leaks. |
| **CP18-H** | Product readiness & adapter transparency | `PASS` | Per-adapter honesty verified: Sarvam Prism = `Live exploratory verification` (only 1 product), 105B/Bulbul/Mayura/DocAI = `Owner approval required`, Saaras/Dictate = `Fixture required`; Token Factory explicitly outside 7-product target; 11 app languages vs 4 benchmark languages clearly separated. |
| **CP18-I** | Accessibility, live multi-viewport browser QA, runbook & test suite | `PASS_WITH_LIMITATIONS` | `12/12` CP18 tests pass; live browser QA passes across `1440×900`, `1280×800`, `768×1024`, `390×844` (`0px` overflow, `0` console/network/CDN/privacy issues, 8 sanitized screenshots). Non-blocking residual polish items disclosed in §5 (`#7A8B87` AA-large micro-labels, `40px`/`42px` desktop tab/nav heights, DataFrame inner scroll, narrow dropdown ellipsis). |
| **CP18-J** | Independent verification & sanitized handover archive | `PASS` | Network-blocked `740` passed (`0` failures, `0` skips, `0` warnings, `0` socket connect attempts); `20/20` baseline SHA-256 match; untouched boundaries confirmed; Desktop handover archive verified (`testzip() is None`, `100%` SHA-256 checksum match, `0` traversal/symlink/duplicate defects). |

---

## 2. Network-Blocked Offline Test Suite Execution

Executed **one** complete offline `pytest -q` run with `SARVAM_API_KEY` unset and both `socket.socket.connect` and `socket.create_connection` patched to raise `RuntimeError("NETWORK_BLOCKED_IN_VERIFICATION")` on any non-loopback `AF_INET`/`AF_INET6` target:

| Metric | Observed Value | Expected / Gate | Result |
| :--- | :--- | :--- | :--- |
| Passed tests | **`740`** (`728` baseline + `12` CP18) | `>= 740` | **PASS** |
| Failed tests | **`0`** | `0` | **PASS** |
| Skipped tests | **`0`** | `0` | **PASS** |
| Warnings | **`0`** | `0` | **PASS** |
| Pytest duration | **`39.98s`** (wrapper wall time `40.28s`) | Finite | **PASS** |
| Exit code | **`0`** | `0` | **PASS** |
| `AF_INET_CONNECT_ATTEMPTS` | **`0`** | `0` | **PASS** |
| `NON_LOOPBACK_BLOCKED_ATTEMPTS` | **`0`** | `0` | **PASS** |

---

## 3. Baseline SHA-256 & Untouched Boundary Audit

### 3.1 Preserved 20 Evidence & Spec Files
Compared live SHA-256 digests of all 20 preserved files against the pre-CP18 baseline snapshot (`cp18_baseline_shas.json`, `preserved_20`):
- **Result:** **`20/20 MATCH` (`0` mismatches)** across all 17 files under `results/` and all 3 files under `specs/`.
- `git diff --stat specs/` returned empty (`0` bytes changed).

### 3.2 Ledger, Checkpoint & Plan Approval Invariants
- `results/pilot_budget_ledger.json`: `total_attempts = 33`, `hard_cap_calls = 48`, `in_flight_requests = {}` (`15` reserve calls unused).
- `results/pilot_checkpoint.json`: `status = "closed"`, `cumulative_credits_consumed = "0.14"`.
- `results/exploratory_smoke_budget_ledger.json`: `sequence = 1`; `phase2-6products`: `0/6` jobs, `0/13` HTTP requests, `"0.00"/3.00` credits (`phase3-10lang-exploratory`: `0/14` jobs, `0/21` HTTP requests, `"0.00"/2.00` credits).
- `conformaindic.science.p0_evidence.APPROVED_PLAN_SHA256`: **`None`** (`is None == True`).

### 3.3 Untouched Module Boundaries
- `src/conformaindic/app_service.py`: **UNCHANGED** — SHA-256 `7f1112f2a2fa45403215593d208c57b167812495e4336be5ef4a634b33f69be7` matches pre-CP18 baseline.
- `src/conformaindic/app.py`: **MODIFIED** as planned for CP18 (`c22cf5e121c4d094...` -> `e1c4d5930bfeba24...`).
- Verified zero CP18 modifications across `src/conformaindic/science/`, `src/conformaindic/governance/`, `src/conformaindic/integrations/`, `src/conformaindic/data/`, `src/pilot.py`, `src/exploratory_smoke.py`, and `src/conformaindic/prism_client.py` (all mtimes predate CP18 kickoff and match pre-CP18 Day 2 state).

---

## 4. Live Browser QA & Visual Inspection Summary

Cross-checked `docs/CP18-ACCESSIBILITY-REPORT.md` and directly inspected captured screenshot PNG integrity (`8/8` valid PNGs under `screenshots/`):

- **Runtime hygiene (`http://127.0.0.1:8501`, fresh hard reload):**
  - Console errors: **`0`**
  - Network requests: **`15`** total (all local `127.0.0.1:8501`), **`0`** failed requests, **`0`** external CDN requests
  - Privacy leaks (recorded request IDs, account balances, local home paths, raw utterances): **`0`**
- **Viewport coverage:**
  - **Desktop `1440×900`:** `0px` horizontal overflow; single-row mode buttons with zero mid-word wrap (`44px` height); breadcrumb clear below `60px` header; single `WORKSPACE` eyebrow; crisp Material Symbols (`<<`, `>`); crisp Indic glyphs (`ಕನ್ನಡ`, `தமிழ்`, `हिन्दी`, `ଓଡ଼ିଆ`); `#087C6D` `:focus-visible` ring verified.
  - **Laptop `1280×800`:** `sidebar = 248px`, `main = 1032px`, `0px` overflow, single-row mode buttons with zero wrap.
  - **Tablet `768×1024`:** `sidebar = 300px`, `main = 468px`, `0px` overflow, clean vertical card stacking.
  - **Mobile `390×844`:** `0px` overflow, crisp `>>` expand icon without header/breadcrumb overlap, `>= 44px` mode buttons and visible tabs, crisp Kannada glyphs.
- **Captured Sanitized Screenshots (8 PNGs):** `desktop_1440_analyze.png`, `desktop_1440_language_lab.png`, `desktop_1440_evidence_policy.png`, `desktop_1440_evidence_expanders.png`, `desktop_1440_product_readiness.png`, `laptop_1280_analyze.png`, `tablet_768_analyze.png`, `mobile_390_analyze.png`.

---

## 5. Honest Minor Limitations & Non-Blocking Polish Items

1. **Desktop Sidebar Active Nav Pill CSS Selector Polish (Independent Finding):** Direct inspection of `src/conformaindic/app.py`, `src/conformaindic/ui/theme.py`, and `desktop_1440_analyze.png` confirms that `app.py` emits `<div class="ci-nav-active"></div>` (rather than `.ci-nav-active-marker`) inside a shared `stVerticalBlock` alongside `.ci-nav-default` markers. Because both `:has(...)` rules match the same `stVerticalBlock`, the later default rule wins visually on desktop sidebar buttons (navigation clicks work cleanly, and the active destination remains highlighted in the segmented tab bar, breadcrumb, and page H1). Recommended CP19 polish: align the marker class to `.ci-nav-active-marker` / `.ci-nav-default-marker` (or wrap each sidebar button in its own container).
2. **Muted Micro-Label Contrast (`#7A8B87`):** Matches the Figma token (`3.58:1` on `#FFFFFF`, `3.29:1` on `#F4F6F4`) — passes WCAG 2.1 AA-large only, not AA normal text at `10px` uppercase. All primary/secondary body text, status pills, buttons, and alerts meet AA/AAA (`4.84:1`–`14.52:1`). Recommended CP19 polish: darken `--ci-muted` to `#586D6A` if strict AA-small compliance on eyebrows is required.
3. **Desktop Tab & Sidebar Button Height:** Desktop segmented tabs (`40px`) and sidebar nav buttons (`42px`) exceed WCAG 2.5.8 AA (`24×24px`) but are `2px`–`4px` below the `44px` AAA target (mobile tabs and all primary/secondary action buttons already measure `44px`).
4. **Wide DataFrame Internal Scroll:** Wide columns (such as `Detected Codes` in the tamper matrix) scroll horizontally inside the DataFrame container without causing page-level overflow (`0px` page overflow).
5. **Narrow Column Dropdown Ellipsis:** Long multilingual selectbox option labels truncate cleanly with ellipsis inside the narrower left workbench column.

---

## 6. Offline-Only, Secret & Privacy Scan Disclosures

Scanned `.streamlit/config.toml`, all files under `src/` (including `src/conformaindic/ui/*` and `src/conformaindic/app.py`), `tests/test_cp18_command_center.py`, and all 6 `docs/CP18-*.md` files:

- **External Asset / Font / Import Scan across entire `src/`:**
  - Figma temporary asset URLs: **`0` hits**
  - Remote Google Fonts hosts: **`0` hits**
  - CSS `@import url(` rules: **`0` hits**
- **Secret, Credential, Path, Balance, Request ID & Raw Utterance Scan across `src/conformaindic/ui/*`, `src/conformaindic/app.py`, `.streamlit/config.toml`, and `docs/CP18-*.md`:**
  - Real API keys, assigned `SARVAM_API_KEY` values, email addresses, local home filesystem paths, recorded `request_id` values (`32` checked from pilot/smoke logs), account balance literals, and raw MASSIVE 1.1 pilot utterances (`24` checked): **`0` leaks** across all production UI files and CP18 docs.
- **Honest Pattern Disclosures (Benign / Intentional Non-Leaks):**
  - `tests/test_cp18_command_center.py` contains intentional negative-assertion test pattern strings (asserting absence of external Figma asset URLs, remote font hosts, local home paths, account balance prefixes, and timestamped run ID regexes).
  - `docs/CP18-ACCESSIBILITY-REPORT.md` mentions remote Google Fonts hostnames strictly in a negative-verification prose sentence confirming their absence from `theme.py`, plus local loopback `http://127.0.0.1:8501`.
  - `docs/CP18-DEMO-RUNBOOK.md` references only local loopback `http://127.0.0.1:8501` for local presentation.

---

## 7. Handover Archive Verification Summary

Packaged and independently verified `ConformaIndic-CP18-Product-Handover.zip` on the user Desktop containing:
- All 6 `docs/CP18-*.md` documents
- `.streamlit/config.toml`, `src/conformaindic/ui/{__init__,theme,components,workbench_views,observatory_views}.py`, `src/conformaindic/app.py`, `tests/test_cp18_command_center.py`
- All 8 sanitized PNG screenshots under `screenshots/`
- `audit/changed_files_manifest.json`, `audit/preserved_evidence_sha256_manifest.json` (`20/20 MATCH`, zero balances/IDs/raw utterances), `audit/pytest_network_blocked_summary.txt`, and root `SHA256SUMS.txt` (covering every member except itself).

Excluded: `.env`, API keys, raw datasets, raw `pilot_attempts.jsonl`, private balances, recorded request IDs, local home paths, caches, lockfiles, and virtual environments. Exact archive byte size, member count, `SHA256SUMS.txt` check, and archive SHA-256 are recorded in the final coordinator handoff post.
