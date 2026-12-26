# Separate Proposal — Ten-Indian-Language Application Expansion Plan

**Status:** `PROPOSED_ONLY — REQUIRES SEPARATE OWNER APPROVAL`
**Precedence:** Per `21 — Approval Record (2026-12-26)`, **frozen P0 scientific evaluation remains strictly restricted to 4 languages: `en-US`, `kn-IN`, `ta-IN`, and `hi-IN`.**

## 1. Scope Separation

- **Frozen P0 Languages (4):** `en-US`, `kn-IN`, `ta-IN`, `hi-IN` — all 4 verified present in Amazon MASSIVE 1.1 (`train=11,514`, `dev=2,033`, `test=2,974`, exact 60 intents / 18 scenarios, aligned parallel IDs).
- **Proposed Application Languages (7 additional Indian languages):** `te-IN`, `ml-IN`, `bn-IN`, `mr-IN`, `gu-IN`, `pa-IN`, `od-IN`. None of these 7 appear in the default frozen P0 `StatisticalDecisionContract`, so `decide()` automatically returns `UNSUPPORTED_LANGUAGE` → **`REVIEW`** (`is_certified_accept=False`).

## 2. Verified Dataset Availability (Real MASSIVE 1.1 Audit)

| Code | Language | In MASSIVE 1.1? | Archive Locale | Sarvam REST / Realtime Code | Gap / Risk Note |
|---|---|---|---|---|---|
| `te-IN` | Telugu | YES | `te-IN` | `te-IN` / `te-IN` | Not budgeted in frozen P0 call envelope |
| `ml-IN` | Malayalam | YES | `ml-IN` | `ml-IN` / `ml-IN` | Not budgeted in frozen P0 call envelope |
| `bn-IN` | Bengali | YES (caveat) | **`bn-BD`** | `bn-IN` / `bn-IN` | Regional locale mismatch (Bangladesh vs India) |
| `mr-IN` | Marathi | **NO** | — | `mr-IN` / `mr-IN` | No MASSIVE 1.1 benchmark data |
| `gu-IN` | Gujarati | **NO** | — | `gu-IN` / `gu-IN` | No MASSIVE 1.1 benchmark data |
| `pa-IN` | Punjabi | **NO** | — | `pa-IN` / `pa-IN` | No MASSIVE 1.1 benchmark data |
| `od-IN` | Odia | **NO** | — | `od-IN` / **`or-IN`** | No MASSIVE 1.1 data; Sarvam service code split |

*Aggregate source:* [`results/massive_1_1_audit.json`](../results/massive_1_1_audit.json) and [`docs/MASSIVE_DATASET_AUDIT.md`](MASSIVE_DATASET_AUDIT.md).

## 3. Approval Gates & Recommended Phasing

1. **Do NOT alter frozen P0 splits or claims:** Primary evaluation and headline coverage-recovery bar (`≥10 pp` in `≥2` of `kn-IN`, `ta-IN`, `hi-IN`) remain unchanged.
2. **Phase 1 (Application-only UX, if approved):** Show exploratory languages explicitly labeled `EXPLORATORY / UNCERTIFIED / DEFAULT REVIEW` — never claim calibrated or benchmark support because a language appears in a dropdown.
3. **Phase 2 (Separate benchmark expansion, future):** Would require sourcing CC BY / licensed parallel intent datasets for `mr-IN`, `gu-IN`, `pa-IN`, and `od-IN`, verifying regional alignment for `bn-IN` vs `bn-BD`, and approving a separate API credit envelope.
