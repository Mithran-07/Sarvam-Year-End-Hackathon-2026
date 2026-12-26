# Dataset Leakage Resolution Proposal (CP5 — MASSIVE 1.1 `dev` / `test`)

**Status:** `PROPOSAL_ONLY — NO FROZEN PARTITION MODIFIED WITHOUT OWNER APPROVAL`
**Source audited:** Local official CC BY 4.0 `data/massive-1.1/1.1/data/{en-US,kn-IN,ta-IN,hi-IN}.jsonl` (normalization: Unicode NFKC + casefold + collapsed whitespace).

## 1. Exact Empirical Findings

- **Released split sizes (identical across all 4 primary locales):** `train = 11,514`, `dev = 2,033`, `test = 2,974` (`16,521` total).
- **Important baseline intent note:** Even **before** any exclusion, raw MASSIVE `dev` contains **59** unique intents (`audio_volume_other` missing from `dev`) and raw `test` contains **59** unique intents (`cooking_query` missing from `test`); `train` contains all **60**.

### Direct Normalized `dev ∩ test` Overlaps (Per Locale & Union)

| Locale | Shared Unique Normalized Strings | Affected `dev` IDs | Affected `test` IDs |
|---|---:|---:|---:|
| `en-US` | 5 | 5 | 5 |
| `kn-IN` | 26 | 27 | 33 |
| `ta-IN` | 24 | 31 | 32 |
| `hi-IN` | 30 | 34 | 33 |
| **Union across 4 locales** | — | **75** | **77** |

### Connected-Component Duplicate Clusters Across `dev ∪ test` (Union-Find over All 4 Locales)

- **Cross-boundary clusters (`dev` and `test` linked via any of the 4 languages):** **`57` clusters** spanning **`78` `dev` IDs** and **`83` `test` IDs**.
- **Within-split multi-item clusters:** `19` inside `dev` only, `45` inside `test` only.
- **Most-affected intents in cross-boundary clusters:**
  - `dev` (top 5): `weather_query` (18), `datetime_query` (8), `qa_factoid` (5), `iot_hue_lightoff` (4), `play_game` (4).
  - `test` (top 5): `weather_query` (16), `datetime_query` (10), `iot_hue_lightoff` (7), `iot_cleaning` (6), `qa_factoid` (4).
- **Intents completely dropped by cross-boundary exclusion:** **`0` from `dev`, `0` from `test`** (both remain 59 unique intents; `min_dev = 2`, `min_test = 1`).

### Judgment `language_identification != "target"` Audit (Sensitivity-Only)

| Locale | Total Judgments | Non-Target Judgments | Items With Any Non-Target Judgment |
|---|---:|---:|---:|
| `en-US` | 0 | 0 | 0 |
| `kn-IN` | 49,563 | 648 | 600 |
| `ta-IN` | 49,557 | 1,487 | 1,361 |
| `hi-IN` | 49,563 | 4,205 | 2,836 |

*Per Research 5 `04`, do **NOT** filter primary splits by judgment quality (would bias coverage upward); report quality-filtered metrics as exploratory sensitivity only.*

## 2. Deterministic Resolution Options (Aligned Source IDs Across All 4 Locales)

| Option | Rule | Remaining `dev` | Remaining `test` | Target `1000+1000` Feasible? | Min `500+500` Feasible? | Power Impact (CP / Wilson) |
|---|---|---:|---:|---|---|---|
| **Option 1 (Current Frozen Spec §3)** | Keep official splits as-is; keep duplicate clusters intact inside `cal-A`/`cal-B`; report deduplicated sensitivity alongside headline | `2,033` | `2,974` | YES | YES | Baseline (0 change; residual 2.8% cross-split string overlap) |
| **Option 2 (Exclude cross-boundary `test` IDs)** | Exclude the **83** `test` IDs belonging to the 57 cross-boundary clusters across all 4 locales simultaneously; preserve `dev` | `2,033` | `2,891` | **YES** | **YES** | **Zero** impact on `n=1,000` / `n=500` sample sizes or exact CP / Wilson power |
| **Option 3 (Symmetric exclusion — Recommended if amending)** | Exclude all **78** `dev` + **83** `test` IDs in the 57 cross-boundary clusters across all 4 locales; group remaining `19` within-`dev` multi-clusters intact inside `cal-A` or `cal-B` | `1,955` | `2,891` | **YES** (headroom: +955 `dev`, +1,891 `test`) | **YES** | **Zero** impact on `n=1,000` / `n=500` sample sizes or exact CP / Wilson power; removes 100% of normalized cross-boundary leakage |

## 3. Approval Request

Select **Option 1** (status quo, zero amendment), **Option 2**, or **Option 3** (pre-registered amendment before freezing bulk manifest ID lists). **No frozen partition file has been modified.**
