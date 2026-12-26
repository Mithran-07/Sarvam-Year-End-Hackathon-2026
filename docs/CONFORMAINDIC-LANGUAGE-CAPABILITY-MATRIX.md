# ConformaIndic — 11-Language × 7-Product Capability Matrix (P4)

**Scope:** 10 Indian languages + English (`kn-IN`, `ta-IN`, `hi-IN`, `te-IN`, `ml-IN`, `bn-IN`, `mr-IN`, `gu-IN`, `pa-IN`, `od-IN`, `en-US`).  
**Source of truth:** [`src/conformaindic/data/languages.py`](../src/conformaindic/data/languages.py) and [`src/conformaindic/data/app_examples.py`](../src/conformaindic/data/app_examples.py).  
**Last updated:** 2026-12-26 (CP20-R2 reconciled exploratory Prism counts: **32 canonical 60-intent MASSIVE 1.1 `train` pilot calls [`8` each across `kn-IN`, `ta-IN`, `hi-IN`, `en-US`] + 1 separate Day-1 18-scenario `kn-IN` smoke call = 33 total exploratory calls; 0 live calls for the 7 exploratory languages and all other 6 products**; `APPROVED_PLAN_SHA256 = None`).

> **Scientific Certification Boundary (CP15):** ONLY the **4 primary benchmark languages** (`kn-IN`, `ta-IN`, `hi-IN`, `en-US`) belong to the frozen P0 scientific benchmark. Even among those 4, **0/4 have passed held-out live Clopper–Pearson screening**, **`APPROVED_PLAN_SHA256 = None`** (candidate plan digest `84857fb055eaa609d49ccf7f4feb169a2a86c1e71bb848d5efd00a656859ef93`, `CANDIDATE_UNAPPROVED`), and `decide()` enforces mandatory `P0Calibration` replay (`verify_artifact_bundle()` fails closed on stored certified P0 `ACCEPT` verdicts lacking replay). The **7 exploratory application languages** (`te-IN`, `ml-IN`, `bn-IN`, `mr-IN`, `gu-IN`, `pa-IN`, `od-IN`) are application-layer workflows ONLY — they **NEVER** receive empirical certification claims and strictly escalate to `REVIEW`. See [`CP15-INTEGRATION-REPORT.md`](CP15-INTEGRATION-REPORT.md), [`CANDIDATE-P0-PLAN-REVIEW.md`](CANDIDATE-P0-PLAN-REVIEW.md), [`CP16-INTEGRATED-VERIFICATION.md`](CP16-INTEGRATED-VERIFICATION.md), and [`CP17-LIVE-READINESS-PROPOSAL.md`](CP17-LIVE-READINESS-PROPOSAL.md).

---

## 1. Complete 11-Language × 7-Product API Code & Tier Matrix

| Internal Locale | Language (Native Script) | Script Family | Benchmark Tier | MASSIVE 1.1 Locale | Prism | Sarvam 105B | Saaras v4 (STT) | Bulbul v4 Flash (TTS) | Mayura / Translate | Document AI | Dictate | Offline Fixture | Live Status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `kn-IN` | Kannada (`ಕನ್ನಡ`) | Dravidian (Kannada) | **`primary_benchmark`** | `kn-IN` | `kn-IN` | `kn-IN` | `kn-IN` | `kn-IN` | `kn-IN` | `kn-IN` | `kn-IN` | YES | **`LIVE_SMOKE_VERIFIED`** *(Prism: 8×60-intent + 1×18-scenario Day-1; uncertified)* |
| `ta-IN` | Tamil (`தமிழ்`) | Dravidian (Tamil) | **`primary_benchmark`** | `ta-IN` | `ta-IN` | `ta-IN` | `ta-IN` | `ta-IN` | `ta-IN` | `ta-IN` | `ta-IN` | YES | **`LIVE_SMOKE_VERIFIED`** *(Prism: 8×60-intent pilot; 0 Day-1; uncertified)* |
| `hi-IN` | Hindi (`हिन्दी`) | Indo-Aryan (Devanagari) | **`primary_benchmark`** | `hi-IN` | `hi-IN` | `hi-IN` | `hi-IN` | `hi-IN` | `hi-IN` | `hi-IN` | `hi-IN` | YES | **`LIVE_SMOKE_VERIFIED`** *(Prism: 8×60-intent pilot; 0 Day-1; uncertified)* |
| `en-US` | English (`English`) | Latin | **`primary_benchmark`** | `en-US` | `en-IN` | `en-IN` | `en-IN` | `en-IN` | `en-IN` | `en-IN` | `en-IN` | YES | **`LIVE_SMOKE_VERIFIED`** *(Prism: 8×60-intent pilot; 0 Day-1; uncertified)* |
| `te-IN` | Telugu (`తెలుగు`) | Dravidian (Telugu) | `exploratory_application` | `te-IN` | `te-IN` | `te-IN` | `te-IN` | `te-IN` | `te-IN` | `te-IN` | `te-IN` | YES | `UNVERIFIED_LIVE` |
| `ml-IN` | Malayalam (`മലയാളം`) | Dravidian (Malayalam) | `exploratory_application` | `ml-IN` | `ml-IN` | `ml-IN` | `ml-IN` | `ml-IN` | `ml-IN` | `ml-IN` | `ml-IN` | YES | `UNVERIFIED_LIVE` |
| `bn-IN` | Bengali (`বাংলা`) | Indo-Aryan (Bengali) | `exploratory_application` | **`bn-BD`** *(split!)* | **`bn-IN`** | **`bn-IN`** | **`bn-IN`** | **`bn-IN`** | **`bn-IN`** | **`bn-IN`** | **`bn-IN`** | YES | `UNVERIFIED_LIVE` |
| `mr-IN` | Marathi (`मराठी`) | Indo-Aryan (Devanagari) | `exploratory_application` | **ABSENT** | `mr-IN` | `mr-IN` | `mr-IN` | `mr-IN` | `mr-IN` | `mr-IN` | `mr-IN` | YES | `UNVERIFIED_LIVE` |
| `gu-IN` | Gujarati (`ગુજરાતી`) | Indo-Aryan (Gujarati) | `exploratory_application` | **ABSENT** | `gu-IN` | `gu-IN` | `gu-IN` | `gu-IN` | `gu-IN` | `gu-IN` | `gu-IN` | YES | `UNVERIFIED_LIVE` |
| `pa-IN` | Punjabi (`ਪੰਜਾਬੀ`) | Indo-Aryan (Gurmukhi) | `exploratory_application` | **ABSENT** | `pa-IN` | `pa-IN` | `pa-IN` | `pa-IN` | `pa-IN` | `pa-IN` | `pa-IN` | YES | `UNVERIFIED_LIVE` |
| `od-IN` | Odia (`ଓଡ଼ିଆ`) | Indo-Aryan (Odia) | `exploratory_application` | **ABSENT** | `od-IN` | `od-IN` | **`od-IN`** | **`od-IN`** | **`od-IN`** | **`od-IN`** | **`or-IN`** *(split!)* | YES | `UNVERIFIED_LIVE` |

*(Any other locale, e.g., `fr-FR`, resolves to `tier="unsupported"`, `offline_fixture_available=False`, `capability_flags=all False`, and strictly defaults to `REVIEW` with reason code `UNSUPPORTED_LANGUAGE`.)*

---

## 2. Critical Locale Splits Verified in Code

1. **Bengali (`bn-IN` vs `bn-BD`):**
   - Sarvam APIs use **`bn-IN`** (Indian Bengali) across all 7 products.
   - Amazon MASSIVE 1.1 provides **`bn-BD`** (Bangladesh Bengali) — regional dialect/vocabulary differences mean MASSIVE `bn-BD` results cannot be assumed equivalent to `bn-IN`.
   - Enforced in `LANGUAGE_BY_CODE["bn-IN"]`: `massive_locale="bn-BD"`, all 7 `product_mappings.*="bn-IN"`.
2. **Odia (`od-IN` vs `or-IN`):**
   - Sarvam **REST** endpoints (`saaras`, `bulbul`, `translate`, `doc_ai`) and text metadata (`prism`, `sarvam_105b`) use **`od-IN`**.
   - Sarvam **Dictate** (`/v2/dictate`), Realtime STT, Dubbing, and Document Translation use **`or-IN`**.
   - Enforced via `sarvam_locale_for("od-IN", service)` and explicit validation inside `SaarasSTTAdapter`, `DocumentAIAdapter`, `TranslateAdapter`, and `DictateAdapter`.
3. **English (`en-US` vs `en-IN`):**
   - Amazon MASSIVE 1.1 reference locale is **`en-US`**.
   - Sarvam speech, translate, doc-ai, and dictate APIs expect **`en-IN`**.
   - Enforced in `LANGUAGE_BY_CODE["en-US"]`: `massive_locale="en-US"`, all 7 `product_mappings.*="en-IN"`.

---

## 3. Native-Script Offline Fixture Coverage (`app_examples.py`)

Every one of the 11 languages includes deterministic, non-empirical offline fixture resources for end-to-end execution of Workflows A–E:
- Native-script UI greeting, offline badge label, `REVIEW` status label, and `ABSTAIN` status label.
- Native-script sample utterance with scenario hint, intent hint, and reference English translation.
- Saaras v4 offline speech transcript + fixture filename.
- Document AI synthetic document extract blocks + prompt-injection security demo line.
- Mayura / Translate native-to-English fixture pair.
- Dictate reviewer correction note in native script + suggested correction label.

---

## 4. Truthful Limitations Summary

| Language Group | Limitation Statement |
|---|---|
| `kn-IN` | **8×60-intent canonical `train` pilot calls (6 unique + 2 repeats) + 1 separate Day-1 18-scenario smoke call** (never pooled). Exploratory wire/schema evidence only — **NOT** benchmark-certified. Held-out calibration pending. |
| `ta-IN`, `hi-IN`, `en-US` | **8×60-intent canonical `train` pilot calls (6 unique + 2 repeats) each**; **0 Day-1 18-scenario calls**; all other 6 Sarvam products have 0 live calls. Exploratory only — **NOT** benchmark-certified. `en-US` vs `en-IN` locale split disclosed. |
| `te-IN`, `ml-IN` | Present in MASSIVE 1.1, but **outside the frozen 4-language P0 benchmark** (`0` live calls). Always escalate to `REVIEW`; never empirically certified. |
| `bn-IN` | Outside frozen P0 (`0` live calls). Present in MASSIVE 1.1 only as **`bn-BD`** (dialect mismatch with `bn-IN`). Always escalate to `REVIEW`. |
| `mr-IN`, `gu-IN`, `pa-IN`, `od-IN` | **ABSENT from Amazon MASSIVE 1.1.** Zero benchmark data, `0` live calls, zero empirical certification. Always escalate to `REVIEW`. Odia carries the additional `od-IN`/`or-IN` API split. |
| Unknown (`fr-FR`, etc.) | Unsupported and unverified. Blocked from `sarvam_locale_for()` mapping; always escalates to `REVIEW` (`UNSUPPORTED_LANGUAGE`). |

**Token Factory Exclusion:** Token Factory (`clef` / `glm5.3-flash`) is **excluded** from the ratified 7-product target and is not mapped in `ProductLanguageMapping`.

**Live Authorization Status:** **33 total exploratory Prism calls recorded** (`32` canonical 60-intent `train` pilot calls across `kn-IN`/`ta-IN`/`hi-IN`/`en-US` + `1` separate Day-1 18-scenario `kn-IN` smoke call; never pooled or certified; `0` live calls for the 7 exploratory languages and all other 6 products). **ZERO** new live calls are authorized today. See [`CP20-LIVE-VERIFICATION-PLAYBOOK.md`](CP20-LIVE-VERIFICATION-PLAYBOOK.md) for current release/verification gates.
