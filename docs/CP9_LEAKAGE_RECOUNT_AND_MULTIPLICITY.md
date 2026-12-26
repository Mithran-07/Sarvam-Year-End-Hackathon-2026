# CP9 Dataset Leakage Recount, Option 3 Proposal & Multiplicity Pre-Registration

**Status:** `PROPOSAL_ONLY — NO FROZEN PARTITION, SPEC, OR ACTIVE massive.py BEHAVIOR MODIFIED`  
**Owner Approval Required:** Yes — adopting Option 3 symmetric exclusion, punctuation-aware strict normalization, frozen ID manifests, and multiplicity pre-registration amendments all require explicit owner approval before modifying `src/conformaindic/data/massive.py` or freezing bulk manifests.  
**Source Audited (read-only):** Local official CC BY 4.0 `data/massive-1.1/1.1/data/{kn-IN,ta-IN,hi-IN,en-US}.jsonl` (archive: `data/massive-1.1/amazon-massive-dataset-1.1.tar.gz`, `40,251,390` bytes).

---

## 1. Hygiene G Verification (`.gitignore` — Applied)

Line 14 of `.gitignore` previously contained `data/`, which shadowed `src/conformaindic/data/*.py`. This authorized fix changed line 14 from `data/` to `/data/` so top-level raw `data/` remains ignored while package source modules under `src/conformaindic/data/` are trackable.

Verified command outputs:

```text
$ git check-ignore -v src/conformaindic/data/massive.py
(no output; exit=1 — NOT ignored, trackable)

$ git check-ignore -v data/massive-1.1/amazon-massive-dataset-1.1.tar.gz
.gitignore:14:/data/	data/massive-1.1/amazon-massive-dataset-1.1.tar.gz
(exit=0 — ignored)

$ git check-ignore -v .env
.gitignore:1:.env	.env
(exit=0 — ignored)
```

---

## 2. Independent Read-Only Reproduction of Baseline Counts (`NFKC + casefold + whitespace`)

Matches `normalize_utterance()` in `src/conformaindic/data/massive.py` (`unicodedata.normalize("NFKC", text).casefold().strip()`, then `re.sub(r"\s+", " ", ...)`).

### 2.1 Released Split Counts & Baseline Intent Coverage

| Split | Rows per Locale (identical across `kn-IN`, `ta-IN`, `hi-IN`, `en-US`) | Unique Intents (of 60) | Missing Intents |
|---|---:|---:|---|
| `train` | 11,514 | 60 | *(none)* |
| `dev` | 2,033 | 59 | `audio_volume_other` |
| `test` | 2,974 | 59 | `cooking_query` |

### 2.2 Baseline Cross-Boundary Overlap & Union-Find Clusters

| Locale | Shared Unique Normalized Strings (`dev ∩ test`) | Affected `dev` IDs | Affected `test` IDs | Within-`dev` Dup Count | Within-`test` Dup Count |
|---|---:|---:|---:|---:|---:|
| `kn-IN` | 26 | 27 | 33 | 8 | 24 |
| `ta-IN` | 24 | 31 | 32 | 20 | 28 |
| `hi-IN` | 30 | 34 | 33 | 20 | 29 |
| `en-US` | 5 | 5 | 5 | 2 | 4 |
| **Direct Union (no transitivity)** | — | **75** | **77** | — | — |
| **Union-Find Across All 4 Locales** | **57 clusters** | **78** | **83** | **19 multi-clusters** (39 IDs; sizes `{2: 18, 3: 1}`) | **45 multi-clusters** (95 IDs; sizes `{2: 41, 3: 3, 4: 1}`) |

- **Remaining after Option 3 symmetric exclusion:** `dev = 1,955`, `test = 2,891`.
- **Top affected intents (cross-boundary):**
  - `dev`: `weather_query` (18), `datetime_query` (8), `qa_factoid` (5), `play_game` (4), `iot_hue_lightoff` (4).
  - `test`: `weather_query` (16), `datetime_query` (10), `iot_hue_lightoff` (7), `iot_cleaning` (6), `qa_factoid` (4).
- **Exact reproduction of `results/massive_1_1_audit.json` Option 1 manifest hashes** (`build_leakage_resistant_splits` invoked read-only, `master_seed=20261226`):
  - Target `1000+1000`: `cal_a=fdce18305cd49a86b4d2ad4b6893b1f3a962b420c8a6624573acc5c00c8243f9`, `cal_b=6670bb8f6213c51c110b2edde43d161078a6f2f2da815385f503470622a14a72`, `test=2e6c34d13d0be153aa7765d0667078de14e0860c39b5a65f8aea6b0fdf7888a4`, `multi=10` — **EXACT MATCH**.
  - Minimum `500+500`: `cal_a=7f7a376a108f9b4ae1d81d753c2b9cc9e2d92dafd31d16fe94aaddf9b2acd07c`, `cal_b=97a443366d8464154f962c089bcc9b5ef78b03ee2c684280aa0b5edfd6fda5e5`, `test=6002ced8ae12b8bda5299d774636e9eb3cdb107b4112429d92beec5735f5c2b7`, `multi=3` — **EXACT MATCH**.

---

## 3. Punctuation-Aware Normalization Recount

### 3.1 Punctuation, Symbol & Format Characters Observed in `dev ∪ test`

| Locale | Observed Unicode `P*` / `S*` / `Cf` Characters (count across `dev ∪ test`) |
|---|---|
| `kn-IN` | `U+200C` ZWNJ (`Cf`, 811), `.` (`Po`, 195), `-` (`Pd`, 5), `'` (`Po`, 2), `U+200B` ZWSP (`Cf`, 1) |
| `ta-IN` | `.` (`Po`, 205), `-` (`Pd`, 7), `U+200B` ZWSP (`Cf`, 1), `U+200C` ZWNJ (`Cf`, 1) |
| `hi-IN` | `.` (`Po`, 162), `-` (`Pd`, 48), `।` Devanagari danda `U+0964` (`Po`, 7), `'` (`Po`, 2) |
| `en-US` | `.` (`Po`, 482), `'` (`Po`, 430), `-` (`Pd`, 9), `&` (`Po`, 5) |

### 3.2 Explicit Normalization Policies Compared

- **`base` (current `massive.py`):** `NFKC` → `casefold` → collapse whitespace.
- **`punct_space`:** `NFKC` → `casefold` → replace all Unicode `P*` with space → collapse whitespace.
- **`punct_strip`:** `NFKC` → `casefold` → delete all Unicode `P*` → collapse whitespace.
- **`punct_cf_strip` (recommended strict policy):** `NFKC` → `casefold` → delete all Unicode `P*` and `Cf` (handles ZWNJ/ZWSP/BOM and apostrophes/dandas/periods) → collapse whitespace.
- **`punct_cf_space`:** `NFKC` → `casefold` → delete `Cf`, replace `P*` with space → collapse whitespace.
- **`punct_sym_space_strip_cf`:** `NFKC` → `casefold` → delete `Cf`, replace `P*` and `S*` with space → collapse whitespace.

No utterance in `dev ∪ test` collapses to an empty string under any policy.

### 3.3 Exact Comparison Across Normalizers (`dev ∪ test`)

| Policy | `kn-IN` shared (d/t) | `ta-IN` shared (d/t) | `hi-IN` shared (d/t) | `en-US` shared (d/t) | Direct Union (d/t) | UF Cross Clusters | Excl `dev` | Excl `test` | Rem `dev` | Rem `test` | Post-Excl Overlap |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `base` | 26 (27/33) | 24 (31/32) | 30 (34/33) | 5 (5/5) | 75 / 77 | 57 | 78 | 83 | 1,955 | 2,891 | 0 / 0 / 0 / 0 |
| `punct_space` | 26 (27/33) | 24 (31/32) | 30 (34/33) | 5 (5/5) | 75 / 77 | 57 | 78 | 83 | 1,955 | 2,891 | 0 / 0 / 0 / 0 |
| `punct_strip` | 26 (27/33) | 24 (31/32) | 30 (34/33) | **6 (6/6)** | 75 / 77 | 57 | 78 | 83 | 1,955 | 2,891 | 0 / 0 / 0 / 0 |
| **`punct_cf_strip`** | **26 (27/33)** | **24 (31/32)** | **30 (34/33)** | **6 (6/6)** | **75 / 77** | **57** | **78** | **83** | **1,955** | **2,891** | **0 / 0 / 0 / 0** |
| `punct_cf_space` | 26 (27/33) | 24 (31/32) | 30 (34/33) | 5 (5/5) | 75 / 77 | 57 | 78 | 83 | 1,955 | 2,891 | 0 / 0 / 0 / 0 |
| `punct_sym_space_strip_cf` | 26 (27/33) | 24 (31/32) | 30 (34/33) | 5 (5/5) | 75 / 77 | 57 | 78 | 83 | 1,955 | 2,891 | 0 / 0 / 0 / 0 |

**Exact difference between `punct_cf_strip` (and `punct_strip`) vs `base`:**
- One additional direct `en-US` pair is detected: IDs `99` (`dev`) and `100` (`test`), normalized to `"whats the weeks forecast"` (apostrophe removal).
- This pair was **already** connected in the 4-locale union-find graph because `hi-IN` already had an exact `base` match for IDs `99` and `100` (`kn-IN` and `ta-IN` did not match).
- Therefore, **excluded `dev` IDs (78), excluded `test` IDs (83), remaining `dev` (1,955), remaining `test` (2,891), and within-split multi-item cluster counts (`19` dev-only, `45` test-only) are 100% identical** between `base` and `punct_cf_strip`.

**Within-`train` and `train ↔ dev/test` sensitivity (relevant for pilot item selection):**

| Locale | `base` dup_train / tr∩dev / tr∩test | `punct_cf_strip` dup_train / tr∩dev / tr∩test |
|---|---:|---:|
| `kn-IN` | 238 / 92 / 102 | 241 / 92 / 104 |
| `ta-IN` | 319 / 94 / 130 | 320 / 94 / 130 |
| `hi-IN` | 304 / 101 / 115 | 305 / 101 / 115 |
| `en-US` | 46 / 11 / 21 | 55 / 18 / 30 |

- Clean `train` pool with **zero `punct_cf_strip` overlap** against ALL raw `dev ∪ test` across all 4 languages: **`10,841 / 11,514`** IDs, covering **all 60/60 intents**. (Pilot items should be drawn strictly from this clean pool.)

### 3.4 Cross-Boundary Cluster Language Breakdown (57 clusters, `punct_cf_strip`)

| Matching Locale Subset | Cluster Count |
|---|---:|
| `('en-US',)` | 2 |
| `('hi-IN',)` | 12 |
| `('hi-IN', 'en-US')` | 2 |
| `('kn-IN',)` | 10 |
| `('kn-IN', 'en-US')` | 1 |
| `('kn-IN', 'hi-IN')` | 7 |
| `('kn-IN', 'ta-IN')` | 2 |
| `('kn-IN', 'ta-IN', 'en-US')` | 1 |
| `('kn-IN', 'ta-IN', 'hi-IN')` | 4 |
| `('ta-IN',)` | 12 |
| `('ta-IN', 'hi-IN')` | 4 |
| **Total** | **57** |

### 3.5 Option 3 Frozen Pool Hashes & Intent Coverage Check

| Pool | Count | Intents Retained | Intents Lost | Min Count / Intent | SHA-256 (canonical sorted JSON ID list) |
|---|---:|---:|---:|---:|---|
| `excluded_dev` | 78 | — | — | — | `c4d387da0f70ec00bf9826c87a4b185bdd32565c661c3aa4bce81d3f8b626069` |
| `excluded_test` | 83 | — | — | — | `43b7dd052d68c51ee5fb33a109fd9e89a06a19d8d8c7799572d2afc879c34d7e` |
| `remaining_dev` | 1,955 | 59 (all baseline `dev`) | **0** | 2 | `ac9aafd9dcf7b0e8e80756e91c093fda3fd8fbb6eeaea25b1d1e65aa2eb71014` |
| `remaining_test` | 2,891 | 59 (all baseline `test`) | **0** | 1 | `3942569a18da1c650d9f7c8c4bd11843362f339d08263b02bab94b682ad60215` |

---

## 4. Deterministic Paired Sampling Feasibility Under Option 3

Using `src/conformaindic/data/massive.py`'s existing sampling helpers (`master_seed=20261226`, `cal_seed=20261226`, `test_seed=20261227`, `cal_split_seed=20261228`, `group_duplicates=True`, within-`dev` clusters kept intact):

| Tier | Feasible? | Headroom (`dev` / `test`) | `cal_a` | `cal_b` | `test` | Multi-Item Clusters in `cal` | Normalized Overlap (`cal_a∩cal_b`, `cal_a∩test`, `cal_b∩test`) | SHA-256 (`cal_a` / `cal_b` / `test`) |
|---|---|---|---|---|---|---:|---|---|
| **Target `1000+1000`** | **YES** | +955 / +1,891 | 500 (56 intents) | 500 (59 intents) | 1,000 (58 intents) | 5 | `0` / `0` / `0` across all 4 locales | `8216661b5e11dd0cd4fd6ee3727c24a5cd14520d5d87cd1403c9a126a2389377` / `feab7752356447deee917921a8494620c9335581aa618414d4bcad69ffc4d4f7` / `be079a3d019cf9398b1c0d3d9ad79a4b43fde5a794495c45675e2470168510d5` |
| **Minimum `500+500`** | **YES** | +1,455 / +2,391 | 250 (55 intents) | 250 (52 intents) | 500 (58 intents) | 1 | `0` / `0` / `0` across all 4 locales | `95faba660bce10845aa99b7e2eb651b4a57a8a130b5a71a3d736681cd8809845` / `5eb15c09e07dc35aa60e7bc78b761c7ab8d6cceb1440d6ea23c627e1c332f370` / `caa3290061835594f824e655e3f31d45e676fac857833af08e5ff2120c07316a` |

> **Subtle Determinism Audit Finding:** In current `src/conformaindic/data/massive.py:330`, `_stratified_sample_ids()` loops `for intent in by_intent:` in **dict insertion order** (JSONL row order of `primary_locales[0]`) before calling `rng.shuffle(...)`. As a result, hashes above reproduce `massive.py`'s current order, while changing locale/row ordering changes the sampled IDs. The proposed diff in §6 fixes this by iterating `for intent in sorted(by_intent.keys()):` (if approved, re-freeze manifest hashes once after applying).

---

## 5. Exact Statistical Power Analysis (Unchanged Pool Capacity at `n=1000` / `n=500`)

Option 3 preserves 100% of the target (`1,000+1,000`) and minimum (`500+500`) sample sizes, so there is **zero power loss** relative to Option 1.

### 5.1 One-Sided Exact Clopper–Pearson Certification Power (`U(k, m; δ) ≤ 0.05` on `cal-B`)

Computed via `scipy.stats.beta.ppf(1 - δ, k + 1, m - k)` and `scipy.stats.binom.cdf(k_max, m, r)`:

**A. Per-language marginal `δ = 0.05`:**

| Accepted `m` | `k_max` | `k_max / m` | `P(pass \| r=1%)` | `P(pass \| r=2%)` | `P(pass \| r=2.5%)` | `P(pass \| r=3%)` | `P(pass \| r=4%)` |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 100 | 1 | 0.0100 | 0.7358 | 0.4033 | 0.2834 | 0.1946 | 0.0872 |
| 150 | 2 | 0.0133 | 0.8095 | 0.4209 | 0.2734 | 0.1693 | 0.0584 |
| 200 | 4 | 0.0200 | 0.9483 | 0.6288 | 0.4383 | 0.2810 | 0.0950 |
| 250 | 6 | 0.0240 | 0.9863 | 0.7637 | 0.5657 | 0.3750 | 0.1250 |
| 300 | 8 | 0.0267 | 0.9964 | 0.8493 | 0.6628 | 0.4536 | 0.1497 |
| 350 | 10 | 0.0286 | 0.9991 | 0.9036 | 0.7370 | 0.5198 | 0.1703 |
| 400 | 12 | 0.0300 | 0.9998 | 0.9381 | 0.7940 | 0.5760 | 0.1877 |
| 450 | 14 | 0.0311 | 0.9999 | 0.9602 | 0.8380 | 0.6241 | 0.2027 |
| 500 | 16 | 0.0320 | 1.0000 | 0.9743 | 0.8721 | 0.6656 | 0.2158 |

**B. Bonferroni 4-language joint `δ = 0.0125` (FWER ≤ 0.05):**

| Accepted `m` | `k_max` | `k_max / m` | `P(pass \| r=1%)` | `P(pass \| r=2%)` | `P(pass \| r=2.5%)` | `P(pass \| r=3%)` | `P(pass \| r=4%)` |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 100 | 0 | 0.0000 | 0.3660 | 0.1326 | 0.0795 | 0.0476 | 0.0169 |
| 150 | 1 | 0.0067 | 0.5570 | 0.1961 | 0.1087 | 0.0585 | 0.0159 |
| 200 | 3 | 0.0150 | 0.8580 | 0.4315 | 0.2615 | 0.1472 | 0.0395 |
| 250 | 4 | 0.0160 | 0.8922 | 0.4387 | 0.2495 | 0.1282 | 0.0270 |
| 300 | 6 | 0.0200 | 0.9672 | 0.6063 | 0.3756 | 0.2026 | 0.0428 |
| 350 | 8 | 0.0229 | 0.9905 | 0.7304 | 0.4877 | 0.2756 | 0.0584 |
| 400 | 10 | 0.0250 | 0.9973 | 0.8179 | 0.5830 | 0.3440 | 0.0733 |
| 450 | 12 | 0.0267 | 0.9993 | 0.8780 | 0.6621 | 0.4069 | 0.0872 |
| 500 | 14 | 0.0280 | 0.9998 | 0.9186 | 0.7269 | 0.4641 | 0.1002 |

**C. Holm–Bonferroni 3-Indic Step-1 `δ = 0.05/3 ≈ 0.01667`:**

| Accepted `m` | `k_max` | `k_max / m` | `P(pass \| r=1%)` | `P(pass \| r=2%)` | `P(pass \| r=2.5%)` | `P(pass \| r=3%)` | `P(pass \| r=4%)` |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 100 | 0 | 0.0000 | 0.3660 | 0.1326 | 0.0795 | 0.0476 | 0.0169 |
| 150 | 1 | 0.0067 | 0.5570 | 0.1961 | 0.1087 | 0.0585 | 0.0159 |
| 200 | 3 | 0.0150 | 0.8580 | 0.4315 | 0.2615 | 0.1472 | 0.0395 |
| 250 | 5 | 0.0200 | 0.9588 | 0.6160 | 0.4040 | 0.2373 | 0.0633 |
| 300 | 7 | 0.0233 | 0.9885 | 0.7454 | 0.5237 | 0.3203 | 0.0851 |
| 350 | 8 | 0.0229 | 0.9905 | 0.7304 | 0.4877 | 0.2756 | 0.0584 |
| 400 | 10 | 0.0250 | 0.9973 | 0.8179 | 0.5830 | 0.3440 | 0.0733 |
| 450 | 12 | 0.0267 | 0.9993 | 0.8780 | 0.6621 | 0.4069 | 0.0872 |
| 500 | 14 | 0.0280 | 0.9998 | 0.9186 | 0.7269 | 0.4641 | 0.1002 |

*(Note: exact binomial power is non-monotonic/sawtooth in `m` because integer `k_max` jumps discontinuously, e.g. `m=300` vs `m=350` at `δ=0.05/3`.)*

**Minimum accepted `m` in `cal-B`:**

| Multiplicity Level | `min m` for any pass (`k = 0`) | `min m` for ≥80% power @ `r = 2%` | `min m` for ≥80% power @ `r = 3%` |
|---|---:|---:|---:|
| `δ = 0.05` (per-language marginal) | 59 | 234 | 601 |
| `δ = 0.025` (Holm-2) | 72 | 312 | 780 |
| `δ = 0.01667` (Holm-3) | 80 | 353 | 873 |
| `δ = 0.0125` (Bonferroni-4) | 86 | 363 | 937 |

### 5.2 Held-Out Test Wilson 95% Upper Bound Power (`UB ≤ 0.075`)

*(Descriptive held-out acceptance criterion only; never certifies `≤ 5%` risk.)*

| Accepted `m` (test) | `k_max` | `k_max / m` | `P(pass \| r=2%)` | `P(pass \| r=3%)` | `P(pass \| r=4%)` | `P(pass \| r=5%)` |
|---:|---:|---:|---:|---:|---:|---:|
| 200 | 7 | 0.0350 | 0.9507 | 0.7461 | 0.4501 | 0.2133 |
| 250 | 10 | 0.0400 | 0.9872 | 0.8655 | 0.5831 | 0.2909 |
| 300 | 13 | 0.0433 | 0.9967 | 0.9292 | 0.6837 | 0.3583 |
| 400 | 19 | 0.0475 | 0.9998 | 0.9804 | 0.8166 | 0.4680 |
| 500 | 25 | 0.0500 | 1.0000 | 0.9945 | 0.8924 | 0.5529 |
| 600 | 32 | 0.0533 | 1.0000 | 0.9992 | 0.9567 | 0.6880 |
| 750 | 42 | 0.0560 | 1.0000 | 0.9999 | 0.9869 | 0.8011 |
| 800 | 45 | 0.0563 | 1.0000 | 1.0000 | 0.9899 | 0.8153 |
| 1,000 | 58 | 0.0580 | 1.0000 | 1.0000 | 0.9976 | 0.8894 |

---

## 6. Proposed Code Diff for `src/conformaindic/data/massive.py` (NOT Applied — Approval Required)

Implements Option 3 symmetric exclusion, strict punctuation/format-character normalization, frozen ID manifest fields, zero-normalized-overlap leakage assertions, and deterministic sorted `by_intent` shuffling.

```diff
--- a/src/conformaindic/data/massive.py
+++ b/src/conformaindic/data/massive.py
@@ -22,6 +22,16 @@ def normalize_utterance(text: str) -> str:
     nfkc = unicodedata.normalize("NFKC", text).casefold().strip()
     return re.sub(r"\s+", " ", nfkc)
 
+
+def normalize_utterance_strict(text: str) -> str:
+    """Unicode NFKC + casefold + strip P*/Cf + collapsed whitespace for leakage audits."""
+    s = unicodedata.normalize("NFKC", text).casefold()
+    s = "".join(
+        ch for ch in s
+        if not (unicodedata.category(ch).startswith("P") or unicodedata.category(ch) == "Cf")
+    )
+    return re.sub(r"\s+", " ", s).strip()
+
 
 def _hash_id_list(ids: Sequence[str]) -> str:
     payload = json.dumps(sorted(ids), separators=(",", ":"), ensure_ascii=False).encode("utf-8")
@@ -276,12 +286,16 @@ class PartitionManifest:
     cal_a_ids: tuple[str, ...]
     cal_b_ids: tuple[str, ...]
     test_ids: tuple[str, ...]
+    excluded_dev_ids: tuple[str, ...]
+    excluded_test_ids: tuple[str, ...]
+    exclusion_policy: str
     hashes: dict[str, str]
     disjoint_verified: bool
+    normalized_overlap_verified: bool
     duplicate_groups_in_cal: int
 
     def to_dict(self) -> dict[str, Any]:
         return {
@@ -294,12 +308,16 @@ class PartitionManifest:
                 "cal_a": len(self.cal_a_ids),
                 "cal_b": len(self.cal_b_ids),
                 "test": len(self.test_ids),
+                "excluded_dev": len(self.excluded_dev_ids),
+                "excluded_test": len(self.excluded_test_ids),
             },
+            "exclusion_policy": self.exclusion_policy,
             "hashes": dict(self.hashes),
             "disjoint_verified": self.disjoint_verified,
+            "normalized_overlap_verified": self.normalized_overlap_verified,
             "duplicate_groups_in_cal": self.duplicate_groups_in_cal,
         }
 
@@ -327,7 +345,7 @@ def _stratified_sample_ids(
     by_intent: dict[str, list[str]] = defaultdict(list)
     for r in rows:
         by_intent[r["intent"]].append(r["id"])
-    for intent in by_intent:
+    for intent in sorted(by_intent.keys()):
         by_intent[intent].sort()
         rng.shuffle(by_intent[intent])
 
@@ -357,6 +375,7 @@ def _connected_duplicate_groups(
     rows_by_locale: Mapping[str, Mapping[str, Mapping[str, Any]]],
     item_ids: Sequence[str],
+    *,
+    normalizer=normalize_utterance_strict,
 ) -> list[list[str]]:
     parent: dict[str, str] = {i: i for i in item_ids}
 
@@ -372,7 +391,7 @@ def _connected_duplicate_groups(
     for loc_map in rows_by_locale.values():
         seen_norm: dict[str, str] = {}
         for iid in item_ids:
-            norm = normalize_utterance(loc_map[iid]["utt"])
+            norm = normalizer(loc_map[iid]["utt"])
             if norm in seen_norm:
                 union(iid, seen_norm[norm])
             else:
@@ -389,6 +408,7 @@ def build_leakage_resistant_splits(
     test_size: int = 1000,
     primary_locales: Sequence[str] = PRIMARY_LANGUAGE_CODES,
     group_duplicates: bool = True,
+    exclusion_policy: str = "option3_symmetric_strict",
 ) -> PartitionManifest:
     """Sample parallel IDs from MASSIVE 1.1 `dev` and `test` with leakage-resistant grouping."""
     jsonl_dir = _resolve_jsonl_dir(Path(data_dir))
@@ -399,14 +419,31 @@ def build_leakage_resistant_splits(
 
     ref_rows = list(rows_by_locale[primary_locales[0]].values())
     dev_rows = [r for r in ref_rows if r["partition"] == "dev"]
     test_rows = [r for r in ref_rows if r["partition"] == "test"]
     train_ids = {r["id"] for r in ref_rows if r["partition"] == "train"}
+    dev_id_set = {r["id"] for r in dev_rows}
+    test_id_set = {r["id"] for r in test_rows}
+
+    excl_dev: set[str] = set()
+    excl_test: set[str] = set()
+    if exclusion_policy == "option3_symmetric_strict":
+        all_dt_ids = sorted(dev_id_set | test_id_set)
+        dt_groups = _connected_duplicate_groups(rows_by_locale, all_dt_ids, normalizer=normalize_utterance_strict)
+        for g in dt_groups:
+            has_dev = any(i in dev_id_set for i in g)
+            has_test = any(i in test_id_set for i in g)
+            if has_dev and has_test:
+                excl_dev.update(i for i in g if i in dev_id_set)
+                excl_test.update(i for i in g if i in test_id_set)
+        dev_rows = [r for r in dev_rows if r["id"] not in excl_dev]
+        test_rows = [r for r in test_rows if r["id"] not in excl_test]
+    elif exclusion_policy != "option1_official":
+        raise ValueError(f"Unsupported exclusion_policy: {exclusion_policy!r}")
 
     cal_seed = master_seed
     test_seed = master_seed + 1
     cal_split_seed = master_seed + 2
 
     cal_ids = _stratified_sample_ids(dev_rows, cal_size, cal_seed)
     test_ids = _stratified_sample_ids(test_rows, test_size, test_seed)
 
     rng = random.Random(cal_split_seed)
     if group_duplicates:
-        groups = _connected_duplicate_groups(rows_by_locale, cal_ids)
+        groups = _connected_duplicate_groups(rows_by_locale, cal_ids, normalizer=normalize_utterance_strict)
@@ -432,19 +469,36 @@ def build_leakage_resistant_splits(
     assert cal_b_set.isdisjoint(test_set), "cal_b and test must be disjoint."
     assert train_ids.isdisjoint(cal_a_set | cal_b_set | test_set), "train must be disjoint from cal/test."
+    norm_ok = False
+    if exclusion_policy == "option3_symmetric_strict":
+        for loc in primary_locales:
+            lm = rows_by_locale[loc]
+            na = {normalize_utterance_strict(lm[i]["utt"]) for i in cal_a}
+            nb = {normalize_utterance_strict(lm[i]["utt"]) for i in cal_b}
+            nt = {normalize_utterance_strict(lm[i]["utt"]) for i in test_ids}
+            assert na.isdisjoint(nb), f"Normalized cal_a/cal_b overlap in {loc}."
+            assert na.isdisjoint(nt), f"Normalized cal_a/test overlap in {loc}."
+            assert nb.isdisjoint(nt), f"Normalized cal_b/test overlap in {loc}."
+        norm_ok = True
 
     cal_a_sorted = tuple(sorted(cal_a))
     cal_b_sorted = tuple(sorted(cal_b))
     test_sorted = tuple(sorted(test_ids))
+    excl_dev_sorted = tuple(sorted(excl_dev))
+    excl_test_sorted = tuple(sorted(excl_test))
     return PartitionManifest(
         ...
         cal_a_ids=cal_a_sorted,
         cal_b_ids=cal_b_sorted,
         test_ids=test_sorted,
+        excluded_dev_ids=excl_dev_sorted,
+        excluded_test_ids=excl_test_sorted,
+        exclusion_policy=exclusion_policy,
         hashes={
             "cal_a": _hash_id_list(cal_a_sorted),
             "cal_b": _hash_id_list(cal_b_sorted),
             "test": _hash_id_list(test_sorted),
+            "excluded_dev": _hash_id_list(excl_dev_sorted),
+            "excluded_test": _hash_id_list(excl_test_sorted),
         },
         disjoint_verified=True,
+        normalized_overlap_verified=norm_ok,
         duplicate_groups_in_cal=multi_groups,
     )
```

---

## 7. Multiplicity Pre-Registration Proposal (D14)

**Status:** `PROPOSAL_ONLY — REQUIRES OWNER SIGN-OFF BEFORE FREEZING BULK ANALYSIS PLAN`

### 7.1 Family (a): 4-Language Selective-Risk Screening Multiplicity (`cal-B` Clopper–Pearson)

- **Marginal per-language statement (spec §5.2):** Use `δ = 0.05` individually for each language `g ∈ {kn-IN, ta-IN, hi-IN, en-US}`. Valid only for single-language claims interpreted marginally (expected false certification rate ≤ 5% per language; probability that **at least one** of 4 null languages falsely certifies is up to `1 - 0.95^4 = 18.5%` under independence).
- **Joint 4-language FWER = 0.05 statement (recommended for headline tables claiming simultaneous screening):** Use **Bonferroni `δ = 0.05 / 4 = 0.0125`** per language. Controls family-wise error rate across all 4 languages simultaneously under arbitrary dependence (`FWER ≤ 0.05`).
- **Operational power impact (from §5.1):** At `r = 2%`, Bonferroni-4 requires `m ≥ 363` accepted `cal-B` items for 80% power (achievable at target tier `500/lang` if coverage ≥ 72.6%), whereas marginal `δ = 0.05` requires `m ≥ 234`. At minimum tier (`250/lang`), Bonferroni-4 has only `43.9%` power at `r = 2%` (`12.8%` at `r = 3%`) — report honestly as underpowered.

### 7.2 Family (b): `≥ 2-of-3` Indic Recovery Claim (`kn-IN`, `ta-IN`, `hi-IN`; `en-US` never counts)

Two mutually exclusive pre-registered designs — **never** pick 2 languages post hoc after seeing test outcomes:

1. **Option M1 — Pre-registered Primary Pair (`kn-IN` + `ta-IN` fixed in advance; `hi-IN` secondary):**
   - Requires *both* `kn-IN` and `ta-IN` to pass ALL conjuncts (intersection–union test principle — **no** multiplicity penalty needed for the conjunction itself, because both hypotheses must reject to claim the pair).
   - `hi-IN` is reported separately as exploratory/secondary unless also corrected.
   - Trade-off: zero power loss on the pair, but cannot claim success if `kn-IN` fails and `{ta-IN, hi-IN}` pass.
2. **Option M2 — Holm–Bonferroni Step-Down Across All 3 Indic Languages (Recommended):**
   - Order the 3 Indic one-sided `p`-values `p_(1) ≤ p_(2) ≤ p_(3)` against the null `R_g > 0.05` (exact Clopper–Pearson screening p-values computed independently on `cal-B`).
   - Compare sequentially to `δ/3 = 0.01667`, `δ/2 = 0.025`, `δ = 0.05` (stop at first non-rejection).
   - Equivalently conservative single-threshold alternative: **Bonferroni-3 `δ = 0.05 / 3 ≈ 0.01667`** for every Indic language.
   - **To claim `≥ 2-of-3` Indic languages recovery-and-screening-supported:** at least 2 distinct Indic languages must pass Holm–Bonferroni (or Bonferroni-3) **AND** each of those same languages must pass: (i) ≥10 pp coverage recovery vs fixed `0.90`, (ii) paired-bootstrap 95% CI lower bound > 5 pp (use Bonferroni-3 `98.33%` CIs if claiming joint recovery CIs), and (iii) held-out Wilson 95% UB ≤ `0.075`.
   - **Cross-family rule:** `en-US` is excluded from the Indic `≥ 2-of-3` family. If a simultaneous claim covers *both* the 3 Indic languages and `en-US`, escalate to Bonferroni-4 (`δ = 0.0125`).

### 7.3 Family (c): Method Selection & Secondary / Exploratory Analyses

- **Primary deployed method (per `specs/SPEC-AMENDMENT-statistical-and-deployment.md` §2):** Method A (per-language selective thresholds, raw `p_top`) is pre-designated primary before any outcome is viewed. Switching primary method post hoc to B or C requires multiplying `δ` by `1/3` (`δ/(3×4) = 0.00417` for joint 4-language).
- **Secondary / Exploratory (clearly labelled non-confirmatory; no headline claim upgrade):**
  - Temperature scaling ablation (`B` vs `A`: ECE, Brier, NLL, Spearman rank, discordant-pair fraction, `ΔAURC ± 0.005` equivalence, `Δcoverage ± 2pp`).
  - Secondary temperature-scaled conformal (`C-TS`: `T_g` on `cal-A`, quantile on `cal-B` only).
  - Pooled-tuned global threshold baseline and per-language oracle curve (diagnostic only).
  - LAC conformal comparator (`method="lac"`, explicit comparator only; `method="aps"` remains primary).
  - Deduplication sensitivity (Option 1 vs Option 3) and judgment-quality-filtered sensitivity (`language_identification == "target"`).

### 7.4 Permitted vs Forbidden Claim Wording

| Condition Observed | Permitted Wording | Forbidden Wording |
|---|---|---|
| `cal-B` CP `U(k,m;δ) ≤ 0.05` AND Wilson UB `≤ 0.075` | "Under i.i.d. within-language sampling, `cal-B` Clopper–Pearson screening upper bound is `U ≤ 5%` (`δ=...`); on held-out test, observed selective risk is `X%` (Wilson 95% UB `≤ 7.5%`)." | "Guaranteed ≤ 5% error on test" or "Wilson certifies ≤ 5%." |
| Recovery ≥ 10 pp & CI lower > 5 pp, **without** `cal-B` CP pass | "Observed coverage recovery only (`+Δ pp`); NOT screening-supported (`cal-B` CP `U > 5%`)." | "Claim supported" or "certified recovery." |
| Only 1 Indic + `en-US` pass | "1 of 3 Indic languages supported; does NOT meet the `≥ 2-of-3` Indic recovery bar." | Counting `en-US` toward the 2-language bar. |
