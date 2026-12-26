# CP25 Verification Report

**Status:** **`RELEASE_CANDIDATE_READY`** *(primary workspace `756/756`; clean checkout `749 passed, 0 failed, 7 skipped`; `8/8` AppTest PASS; `0` real privacy leaks; `NEW_OR_UNEXPECTED_HITS=0`)*  
**Scope:** CP25-A (readiness registries & language matrix), CP25-B (UI & README reconciliation), CP25-C (release notes & hackathon submission update), CP25-D (Phase 3 optional split-job execution-boundary suspension), CP25-E (verification & privacy audit).  
**Live API Calls Executed in CP25:** **`0`**  
**Public Deployed App:** `https://conformaindic.streamlit.app` *(strictly keyless fixture-only execution; zero live API calls)*  
**`APPROVED_PLAN_SHA256`:** `None` *(unchanged)*

---

## 1. CP25 Workstream Evidence Summary

| Workstream | Scope | Key Files | Status |
| --- | --- | --- | --- |
| **CP25-A** | Reconcile `7/7` ratified products (`LIVE_SMOKE_VERIFIED`, exact tested locales only) and `11/11` Prism locales (`40` total exploratory = `39` canonical 60-intent + `1` separate Day-1 18-scenario) | `src/conformaindic/integrations/registry.py`, `src/conformaindic/integrations/__init__.py`, `src/conformaindic/data/languages.py`, associated tests | `VERIFIED` *(primary workspace green)* |
| **CP25-B** | Reconcile UI readiness labels and `README.md` with prominent distinction between historical live smoke evidence and current keyless public deployed app | `src/conformaindic/ui/observatory_views.py`, `src/conformaindic/ui/workbench_views.py`, `README.md`, `tests/test_cp18_command_center.py` | `VERIFIED` *(AppTest 8/8 & primary green; screenshot refresh recommended)* |
| **CP25-C** | Add release notes (`CP21` → `CP25`) and copy-pasteable hackathon portal submission update | `docs/CP25-RELEASE-NOTES.md`, `docs/CP25-HACKATHON-SUBMISSION-UPDATE.md` | `COMPLETE` |
| **CP25-D** | Enforce execution-boundary suspension for the 7 optional Phase 3 split jobs (`SUSPENDED_OPTIONAL_OUT_OF_SCOPE_FOR_CP25`) in `src/exploratory_smoke.py` + private suspension note + focused regression test | `src/exploratory_smoke.py`, `tests/test_cp17r_exploratory_runner.py` *(private note gitignored)* | `VERIFIED` (`19 passed in 1.31s`) |
| **CP25-E** | Independent network-blocked workspace pytest, clean-checkout pytest + 8-workflow AppTest, strict privacy/secret scan, frozen-spec & ledger integrity checks | Temporary clean checkout (read-only verification) | `VERIFIED` (`RELEASE_CANDIDATE_READY`) |

---

## 2. Historical Exploratory Evidence Scope (Sanitized Aggregates Only)

No account balances, personal paths, request IDs, job UUIDs, private audio filenames/transcripts, private fixture hashes, or raw provider responses are recorded in this report.

| Product | Model | Tested Locale(s) | Attempts | Key Safeguard |
| --- | --- | --- | ---: | --- |
| Sarvam Prism | `sarvam-prism` | 11 app locales (`4` primary + `7` exploratory) | `40` (`39` canonical + `1` Day-1) | Kept separate; never pooled or certified |
| Sarvam 105B | `sarvam-105b` | `en-IN` | `3` (`2` failures preserved + `1` pass) | `reasoning_effort="none"`, never overrides verdict |
| Saaras v4 | `saaras:v4` | `kn-IN` | `1` | Owner non-native exploratory WAV; user confirmation |
| Bulbul v4 Flash | `bulbul:v4-flash` | `kn-IN` | `1` | Non-publication rule (`C-04`) |
| Mayura / Translate | `mayura:v1` | `hi-IN -> en-IN` | `1` | Isolated `TRANSLATED_ROBUSTNESS_PATH` |
| Document AI | `sarvam-vision-v1` | `en-IN` | `1` job (`3` HTTP requests) | 1-page synthetic PDF, `trusted=False`, 8-day retention |
| Dictate | `dictate-v1-2026-11-05` | `or-IN` | `1` | Owner non-native exploratory WAV; `can_override_decision=False` |

**Aggregate Phase Ledger Check (No Balances Disclosed):**
- Phase 1 Prism pilot ledger: preserved intact (`32` canonical 60-intent + `1` Day-1 = `33` calls; `0.14` credits delta within ceiling).
- Phase 2 main 6-product ledger (`phase2-6products`): `6/6` jobs attempted, `8/13` HTTP requests, `0.69/3.00` credits delta, `pending_checkpoint: null` (`5/6` completed; initial `105b` failure preserved).
- Phase 2 105B retest v1 ledger (`phase2-105b-retest`): `1/1` job attempted, `1/1` HTTP request, `0.00/0.50` credits delta, `pending_checkpoint: null` (failure preserved).
- Phase 2 105B retest v2 ledger (`phase2-105b-retest-v2`): `1/1` job attempted, `1/1` HTTP request, `0.50/0.50` credits delta, `pending_checkpoint: null` (completed).
- Phase 3 exploratory ledger (`phase3-10lang-exploratory`): `7/14` jobs attempted (Prism across 7 exploratory languages), `7/21` HTTP requests, `0.03/2.00` credits delta, `pending_checkpoint: null`.

---

## 3. Verification Results (Final Independent `verifier-privacy` Pass)

| Check | Command / Scope | Result | Notes |
| --- | --- | --- | --- |
| Primary workspace pytest (network-blocked) | `env -u SARVAM_API_KEY PYTHONPATH=src /opt/anaconda3/bin/pytest -q -rs` | **`756 passed, 0 failed, 0 skipped`** (`48.39s`) | **`exit 0`**, `0` live calls (`test_cp17r_endpoint_and_docai.py` post-guard: `179 passed in 0.89s`) |
| Frozen specs diff | `git diff specs/` vs HEAD `9548c4b` | **`PASS` (empty)** | No untracked files in `specs/` |
| Certification gate | `APPROVED_PLAN_SHA256 is None` | **`PASS` (`None`)** | `src/conformaindic/science/p0_evidence.py:22` |
| Root `LICENSE*` check | Check repo root & staging | **`PASS` (none)** | Intentionally withheld pending `C-06` / `OD-6` |
| Clean-checkout staging manifest | `145` files staged (`git init && git add -A`, offline, no commit/remote); `1` tracked file excluded (`results/fixtures/fixture_provenance.json`) | **`STAGED`** | Force-included verified clean: `.env.example`, `results/fixtures/synthetic_doc_en_1page.pdf`, `results/pilot_train_manifest.json` |
| Clean-checkout pytest (network-blocked) | Temporary clean checkout (`SARVAM_API_KEY` unset) | **`749 passed, 0 failed, 7 skipped`** (`27.61s`) | **`exit 0`**. All `7` skips are expected (`1` Day-1 cache, `5` raw MASSIVE 1.1 checks, `1` `fixture_provenance.json` guard at `test_cp17r_endpoint_and_docai.py:644`) |
| Clean-checkout 8-workflow AppTest | `streamlit_app.py` (network-blocked, `SARVAM_API_KEY` unset) | **`8/8 PASS`** | `0` exceptions, `0` `st.error`, `0` network connect attempts; `Product readiness` confirmed `7/7`, `11/11`, `Fixture-only`, `Historical live smoke` |
| Strict privacy & secret scan | Clean checkout (`145` staged files, `.git/` excluded) | **`PASS` (`0` real leaks, `NEW_OR_UNEXPECTED_HITS=0`)** | `0` real API keys, `0` personal paths, `0` account balances, `0` request/job UUIDs, `0` private owner audio hashes, `0` audio files, `0` real owner filenames, `0` root `LICENSE*`, `0` unapproved certification/coverage claims (`42` pre-existing expected non-secret hits unchanged: negative test assertions, synthetic PDF digest in 4 pre-existing HEAD docs, generic template placeholders, unit-test dummy key) |
| Historical ledger preservation | P1 ledger digest + P2/P3 ledger states (primary workspace) | **`PASS` (untouched)** | Phase 1 exact match; Phase 2 (`6/6` jobs, `8/13` HTTP, `0.69/3.00` credits delta, `pending_checkpoint: null`); Phase 3 (`7/14` jobs, `7/21` HTTP, `0.03/2.00` credits delta, `pending_checkpoint: null`) |
| UI screenshot refresh needed? | `src/conformaindic/ui/observatory_views.py` & `workbench_views.py` | **`YES` (recommended)** | Updated Product readiness KPIs (`7/7`, `11/11`, `Fixture-only`), 7 `Historical live smoke` rows, notice banner, `live_verified_products` column, and Analyze exploratory language badge |

---

## 4. Exact Public-Release Privacy Exclusions

The following classes of files/data are **strictly excluded** from the public release candidate:

- Any root `LICENSE*` file (pending owner `C-06` / `OD-6` sign-off).
- `.env*`, API keys, tokens, credentials.
- Raw benchmark dataset directory (`/data/`).
- Private fixture provenance & recordings under `results/fixtures/`: `fixture_provenance.json` (excluded from release candidate; contains CP24 owner-speech references), `originals/*`, and private WAV/M4A recordings. *(Publicly retained zero-PII synthetic PDF `results/fixtures/synthetic_doc_en_1page.pdf` and utterance-free `results/pilot_train_manifest.json` plus `.env.example` remain included and scanned clean.)*
- Private pilot and exploratory runtime logs, ledgers, anchors, locks, checkpoints, billing observations, and suspension notes (`results/pilot_*`, `results/exploratory_smoke_*`, `results/live_day1_*`, `results/private_backups/`).
- Historical unredacted private docs listed in `tests/test_cp20r_public_release.py` (`EXCLUDED_PRIVATE_DOCS`).
- Any generated Bulbul TTS audio (`C-04`).

---

## 5. Remaining Open Items

- **Visual QA screenshot refresh:** Recommended for `Product readiness` and the `Analyze` exploratory language badge.
- **Scientific certification (`APPROVED_PLAN_SHA256`):** Remains `None`; no held-out scoring executed; zero certified `ACCEPT` claims.
- **`C-04` (Bulbul output audio redistribution):** Remains `OPEN` — do NOT publish or redistribute generated audio.
- **`C-06` / `OD-6` (Sarvam ToS & Hackathon IP) & root `LICENSE`:** Remains `OPEN` — root `LICENSE` intentionally withheld pending owner clarification.
- **7 optional Phase 3 split jobs:** Formally suspended at the execution boundary (`SUSPENDED_OPTIONAL_OUT_OF_SCOPE_FOR_CP25`); requires explicit renewed owner authorization to run.
- **Remaining 4 Sarvam products:** Not integrated in CP25.
