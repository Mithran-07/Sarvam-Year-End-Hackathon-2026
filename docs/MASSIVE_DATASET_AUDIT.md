# Amazon MASSIVE 1.1 — Real Dataset Audit & Multilingual Readiness

**Verified:** 2026-12-26 (IST) · **Source:** `https://amazon-massive-nlu-dataset.s3.amazonaws.com/amazon-massive-dataset-1.1.tar.gz` (`40,251,390` bytes, downloaded into gitignored `data/massive-1.1/`).
**Aggregate utterance-free audit JSON:** [`results/massive_1_1_audit.json`](../results/massive_1_1_audit.json) (contains ZERO raw utterances).

## 1. Integrity & Schema Verification (`issues: []`)

| Check | Result |
|---|---|
| `LICENSE` present & CC BY 4.0 | **PASS** (`license_present=true`, `license_is_cc_by_4=true`) |
| Total locale files | **52** |
| Primary splits (`en-US`, `kn-IN`, `ta-IN`, `hi-IN`) | **train: 11,514 · dev: 2,033 · test: 2,974** each |
| Exact 60 intents match `taxonomy.py` & `src/pilot.py` | **PASS** (`observed_intent_count = 60`) |
| Exact 18 scenarios match `SCENARIO_CRITERIA` | **PASS** (`observed_scenario_count = 18`) |
| Parallel ID alignment across primary 4 locales | **PASS** |
| Partition / scenario / intent label consistency across primary 4 locales | **PASS** |
| Pairwise ID disjointness (`train` / `dev` / `test`) | **PASS** |
| Minimum per-intent count (`dev` / `test`) | `dev = 2`, `test = 1` (rare intents noted for stratification) |

## 2. 11 Application Languages vs MASSIVE 1.1 Availability

| Code | Language | Tier | In MASSIVE 1.1? | Archive Locale | Governance Default |
|---|---|---|---|---|---|
| `kn-IN` | Kannada | `primary_benchmark` | **YES** | `kn-IN` | `REVIEW` until live screened |
| `ta-IN` | Tamil | `primary_benchmark` | **YES** | `ta-IN` | `REVIEW` until live screened |
| `hi-IN` | Hindi | `primary_benchmark` | **YES** | `hi-IN` | `REVIEW` until live screened |
| `en-US` | English | `primary_benchmark` | **YES** | `en-US` | `REVIEW` until live screened |
| `te-IN` | Telugu | `exploratory_application` | YES | `te-IN` | `REVIEW` (exploratory only) |
| `ml-IN` | Malayalam | `exploratory_application` | YES | `ml-IN` | `REVIEW` (exploratory only) |
| `bn-IN` | Bengali | `exploratory_application` | YES (caveat) | **`bn-BD`** | `REVIEW` (locale differs from Sarvam `bn-IN`) |
| `mr-IN` | Marathi | `exploratory_application` | **NO** | — | `REVIEW` (absent from MASSIVE 1.1) |
| `gu-IN` | Gujarati | `exploratory_application` | **NO** | — | `REVIEW` (absent from MASSIVE 1.1) |
| `pa-IN` | Punjabi | `exploratory_application` | **NO** | — | `REVIEW` (absent from MASSIVE 1.1) |
| `od-IN` | Odia | `exploratory_application` | **NO** | — | `REVIEW` (absent from MASSIVE 1.1; `od-IN` vs `or-IN` split mapped in `languages.py`) |

## 3. Normalized-Utterance Duplicate & Cross-Split Overlap Audit

Using Unicode NFKC + casefold + collapsed whitespace normalization:

| Locale | Within-split dupes (`train` / `dev` / `test`) | Cross-split overlaps (`train∩dev` / `train∩test` / `dev∩test`) |
|---|---:|---:|
| `kn-IN` | `238` / `8` / `24` | `92` / `102` / **`26`** |
| `ta-IN` | `319` / `20` / `28` | `94` / `130` / **`24`** |
| `hi-IN` | `304` / `20` / `29` | `101` / `115` / **`30`** |
| `en-US` | `46` / `2` / `4` | `11` / `21` / **`5`** |

*Scientific note:* Per frozen spec §3, primary evaluation keeps official MASSIVE splits as-is, and a **deduplicated sensitivity analysis** must accompany headline metrics because 24–30 Indic utterances overlap in normalized text between `dev` and `test`. Within calibration (`cal-A` vs `cal-B`), `build_leakage_resistant_splits(..., group_duplicates=True)` uses connected-component grouping so duplicate utterances stay inside the same calibration half.

## 4. Reproducible Partition Manifest Hashes (Seeds `20261226` / `+1` / `+2`)

| Tier | `cal_a` | `cal_b` | `test` | `duplicate_groups_in_cal` | SHA-256 (`cal_a` / `cal_b` / `test` prefixes) |
|---|---:|---:|---:|---:|---|
| Target (`1,000+1,000`) | 500 | 500 | 1,000 | 10 | `fdce18305cd4` / `6670bb8f6213` / `2e6c34d13d0b` |
| Minimum (`500+500`) | 250 | 250 | 500 | 3 | `7f7a376a108f` / `97a443366d84` / `6002ced8ae12` |

*Raw dataset files remain strictly gitignored under `data/`. Attribution: FitzGerald et al. (2022), Amazon MASSIVE 1.1, CC BY 4.0 (derived from SLURP, Bastianelli et al., 2020).*
