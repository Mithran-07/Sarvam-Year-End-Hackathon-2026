# CP25 Release Notes (`CP21` → `CP25`)

**Release Tag / Baseline:** `CP25` (follows CP21 commit `9548c4b`)  
**Project:** ConformaIndic — Sarvam AI Year-End Hackathon 2026 (Team ProDevs · Open Initiative)  
**Public Deployed App:** `https://conformaindic.streamlit.app` *(strictly keyless fixture-only execution; zero live API calls)*  
**Scientific Certification Status:** `APPROVED_PLAN_SHA256 = None` *(unapproved; zero certified `ACCEPT` claims; zero held-out benchmark scoring)*

---

## Summary of Changes (`CP21` → `CP25`)

CP25 reconciles the public documentation, readiness registries, UI labels, and execution-boundary safeguards with the **historical exploratory live smoke verification** performed after CP21, while keeping the public deployed application strictly **keyless fixture-only** and preserving every frozen scientific invariant.

### 1. Reconciled Product & Language Readiness (`7/7` Products · `11/11` Prism Locales)

- **Sarvam Prism (`sarvam-prism`):** Reconciled total historical exploratory count from `33` to **`40`** calls:
  - **`39` canonical 60-intent calls** (**32** Phase 1 MASSIVE 1.1 `train` pilot calls across `kn-IN`, `ta-IN`, `hi-IN`, `en-US` + **7** Phase 3 exploratory calls across `te-IN`, `ml-IN`, `bn-IN`, `mr-IN`, `gu-IN`, `pa-IN`, `od-IN`).
  - **`1` separate Day-1 18-scenario `kn-IN` smoke call** (kept distinct; never pooled or certified).
  - All **`11/11`** application languages (**10 Indian languages + English**) are now marked `LIVE_SMOKE_VERIFIED` on **Prism only**; the **4 primary scientific evaluation languages** (`kn-IN`, `ta-IN`, `hi-IN`, `en-US`) remain explicitly separated from the **7 exploratory-only languages** (`te-IN`, `ml-IN`, `bn-IN`, `mr-IN`, `gu-IN`, `pa-IN`, `od-IN`).
- **Remaining 6 Ratified Products (`LIVE_SMOKE_VERIFIED` in exact tested locale only — NOT every language):**
  - **Sarvam 105B (`sarvam-105b`, `en-IN`):** `3` historical attempts recorded (`2` earlier failures preserved + `1` passed v2). Default `reasoning_effort` updated from `None` (JSON `null`, which live `sarvam-105b` treated as omitted / thinking ON) to **`"none"`** and `max_tokens` to **`512`**. Never overrides verdicts.
  - **Saaras v4 (`saaras:v4`, `kn-IN`):** `1` historical exploratory smoke call using an owner-recorded non-native exploratory WAV; `requires_user_confirmation=True`.
  - **Bulbul v4 Flash (`bulbul:v4-flash`, `kn-IN`):** `1` historical exploratory smoke call; `ApprovedSpeechScript` only; **non-publication rule (`C-04`)** applies.
  - **Mayura / Translate (`mayura:v1`, `hi-IN -> en-IN`):** `1` historical exploratory smoke call on the isolated `TRANSLATED_ROBUSTNESS_PATH` (`is_translated_input=True`).
  - **Document AI (`sarvam-vision-v1`, `en-IN`):** `1` historical exploratory smoke job (1-page self-authored synthetic PDF / `3` HTTP requests); wrapped as `trusted=False` (`UntrustedDocumentExtract`); 8-day retention applies.
  - **Dictate (`dictate-v1-2026-11-05`, `or-IN`):** `1` historical exploratory smoke call using an owner-recorded non-native exploratory WAV; `requires_user_confirmation=True`; `can_override_decision=False`.
- **Non-Goals Preserved:**
  - **Token Factory** (`clef` / `glm5.3-flash`) remains excluded (audit-only, live-blocked).
  - The **remaining 4 Sarvam products** outside the ratified 7-product target are **not** integrated in CP25.

### 2. Adapter, Ledger & Runner Hardening

- **`sarvam_105b.py`:**
  - Added `"none"` to `ALLOWED_REASONING_EFFORTS` and set default `reasoning_effort="none"`, `max_tokens=512`.
  - Added sanitized pre-validation token usage accounting (`_extract_usage_accounting`) so failed responses still report `usage_accounting_status` (`MEASURED` vs `UNKNOWN`) instead of silently defaulting unknown cost to zero.
- **`exploratory_ledger.py` & `exploratory_smoke.py`:**
  - Hardened ledger phase validation and anchor payload computation.
  - Added **CP25 execution-boundary suspension** for the **7 optional Phase 3 cross-product split jobs** (`p3-dictate-bn`, `p3-translate-bn`, `p3-saaras-od`, `p3-bulbul-od`, `p3-translate-od`, `p3-doc-ai-od`, `p3-dictate-or`): formally marked `SUSPENDED_OPTIONAL_OUT_OF_SCOPE_FOR_CP25` in dry-run output and blocked fail-closed in non-dry-run execution unless explicit renewed owner authorization is passed.
- **Fixture Provenance & `.gitignore`:**
  - Documented the narrow **CP24 owner-recorded non-native exploratory speech amendment** in [`docs/CP17-R-FIXTURE-PROVENANCE.md`](CP17-R-FIXTURE-PROVENANCE.md) (strictly smoke-only, zero PII, format-validated, never treated as native-speaker benchmark evidence).
  - Added `results/fixtures/originals/*.m4a` to `.gitignore` to ensure raw private recordings are always excluded from public checkouts.

### 3. UI & Documentation Honesty (`CP25 Refinement #2`)

- Updated product readiness registries (`src/conformaindic/integrations/registry.py`), language capability definitions (`src/conformaindic/data/languages.py`), and observatory UI copy (`src/conformaindic/ui/observatory_views.py`) to reflect reconciled `7/7` products and `11/11` Prism locales strictly scoped to tested locales.
- Prominently separated **historical live API smoke verification** from the **current public deployed app** (`https://conformaindic.streamlit.app`), which executes **strictly keyless fixture-only** with **zero live API calls**, **zero credit spend**, and **zero scientific certification**.
- Added CP25 documentation suite:
  - [`README.md`](../README.md) (reconciled overview)
  - [`docs/CP25-RELEASE-NOTES.md`](CP25-RELEASE-NOTES.md) (this document)
  - [`docs/CP25-HACKATHON-SUBMISSION-UPDATE.md`](CP25-HACKATHON-SUBMISSION-UPDATE.md) (portal-ready copy)
  - [`docs/CP25-VERIFICATION-REPORT.md`](CP25-VERIFICATION-REPORT.md) (verification & privacy audit record)

---

## Remaining Open Items (Unchanged in CP25)

| Item | Status | Notes |
| --- | --- | --- |
| Scientific plan approval (`APPROVED_PLAN_SHA256`) | `None` (unapproved) | Zero held-out scoring; zero certified `ACCEPT` claims |
| `C-04` (Bulbul output audio redistribution) | `OPEN` | Do NOT publish or redistribute generated Bulbul audio |
| `C-06` / `OD-6` (Sarvam ToS & Hackathon IP) | `OPEN` | Root **`LICENSE`** intentionally **not** added pending owner clearance |
| 7 optional Phase 3 split jobs | `SUSPENDED_OPTIONAL_OUT_OF_SCOPE_FOR_CP25` | Blocked at execution boundary; requires explicit renewed owner authorization |
| Remaining 4 Sarvam products | Not integrated | Out of scope for CP25 |
