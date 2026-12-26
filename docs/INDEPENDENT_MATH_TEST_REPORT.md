# Independent Mathematical Acceptance Test Report (Research 5 File 06)

**Date:** 2026-12-26 (IST) · **Test suite:** [`tests/test_research5_math_acceptance.py`](../tests/test_research5_math_acceptance.py)
**Count reconciliation:** `01-executive-audit.md` cites `"37"` tests, whereas `06-mathematical-acceptance-tests.md` actually enumerates **43 distinct test IDs** (`PV-1`–`PV-8`, `TS-1`–`TS-6`, `CF-1`–`CF-9`, `CP-1`–`CP-10`, `LK-1`–`LK-10`). All **43** IDs are implemented and executed verbatim with **zero** modified expected numerical values.

## Genuine Bugs / Gaps Found & Fixed (No Bending of Expectations)

1. **`CF-3` / `CF-4` / `CF-5` — APS Nonconformity Score Convention:** `conformal.py` previously computed *exclusive* pre-mass (`0.5` for 2nd-ranked of `[0.5, 0.3, 0.2]`) instead of Romano et al. (2020) *inclusive* cumulative probability (`0.8`). Updated `nonconformity_scores()` and `construct_prediction_set_from_quantile()` to match `03-scientific-protocol-verification.md` and `06` exactly.
2. **`PV-8` (`P15`) — Duplicate JSON Keys:** Added `loads_strict_unique_json()` and `validate_pilot_response_json()` rejecting duplicate keys at any nesting depth.
3. **`CF-8`, `CP-10`, `LK-1`/`LK-2`/`LK-3`/`LK-9`/`LK-10` — Guard Helpers:** Added `apply_language_conformal_model()`, `format_selective_risk_claim()`, `assert_partition_disjointness()`, `evaluate_frozen_test_once()`, `validate_bulk_manifest_ready()`, and `paired_id_bootstrap_ci()`.

## Complete 43-Test Matrix (Actual Results from `pytest`)

| ID | Expected (Research 5 `06`) | Test Function | Result |
|---|---|---|---|
| `PV-1` | 60 probs, sum=1.0 accepted | `test_pv_1_60_probs_sum_1_accepted` | **PASS** |
| `PV-2` | sum=0.998 rejected | `test_pv_2_sum_0998_rejected` | **PASS** |
| `PV-3` | `NaN`/`+Inf`/`-0.01`/`1.01` rejected | `test_pv_3_invalid_entry_quarantined_never_accept` (4 cases) | **PASS** |
| `PV-4` | 59/61 options, duplicate label, missing gold rejected | `test_pv_4_wrong_option_count_and_duplicate_labels_rejected` | **PASS** |
| `PV-5` | One-hot valid, clips at `1e-12` | `test_pv_5_one_hot_distribution_valid_and_clips_at_1e_12` | **PASS** |
| `PV-6` | Zero prob on true label: NLL = `27.6310`, Brier finite | `test_pv_6_zero_prob_on_true_label_nll_clip_27_631` | **PASS** |
| `PV-7` | Threshold uses `p_top`, ignores `confidence` | `test_pv_7_threshold_uses_p_top_only_ignores_rescaled_confidence` | **PASS** |
| `PV-8` | Duplicate JSON keys rejected | `test_pv_8_duplicate_json_keys_and_wrong_types_rejected` | **PASS** |
| `TS-1` | `T=1` identity | `test_ts_1_t_equals_1_identity` | **PASS** |
| `TS-2` | `T=0.5` → `[.6579, .2368, .1053]` | `test_ts_2_t_equals_0_5` | **PASS** |
| `TS-3` | `T=2.0` → `[.4154, .3218, .2628]` | `test_ts_3_t_equals_2_0` | **PASS** |
| `TS-4` | `T=5.0` → `[.3656, .3301, .3044]`; ranking invariant | `test_ts_4_t_equals_5_0_and_ranking_invariance_property` | **PASS** |
| `TS-5` | `T<=0`/`NaN`/`Inf` rejected | `test_ts_5_invalid_temperature_rejected` (4 cases) | **PASS** |
| `TS-6` | B vs A frontier identical, `\|ΔAURC\|<=0.005` | `test_ts_6_b_vs_a_risk_coverage_identical_within_margin` | **PASS** |
| `CF-1` | `n=500, α=.10` → rank `451`, level `.9020` | `test_cf_1_n500_alpha_010_rank_451` | **PASS** |
| `CF-2` | `n=250/1000` → ranks `226/901` | `test_cf_2_n250_and_n1000_ranks` | **PASS** |
| `CF-3` | `[.5,.3,.2]`, true=2nd → APS `0.8`, LAC `0.7` | `test_cf_3_aps_and_lac_scores_for_second_ranked` | **PASS** |
| `CF-4` | `q=0.75` → APS `{1st,2nd}`, LAC `{1st,2nd}` | `test_cf_4_quantile_075_sets` | **PASS** |
| `CF-5` | `q=0.85` → APS all 3, LAC all 3 | `test_cf_5_quantile_085_sets_all_three` | **PASS** |
| `CF-6` | Empty LAC set allowed & escalates | `test_cf_6_empty_lac_set_allowed_and_escalates` | **PASS** |
| `CF-7` | Singleton APS + `p_top<τ` escalates | `test_cf_7_singleton_aps_set_with_low_p_top_still_escalates` | **PASS** |
| `CF-8` | Cross-language quantile refused | `test_cf_8_cross_language_quantile_refused` | **PASS** |
| `CF-9` | C-TS disjoint `cal-A`/`cal-B` enforced | `test_cf_9_cts_requires_disjoint_cal_a_and_cal_b` | **PASS** |
| `CP-1` | `k=1, m=100, δ=.05` → `U=.0466` certifies | `test_cp_1_k1_m100_delta_005_certifies` | **PASS** |
| `CP-2` | `k=2, m=100` → `U>0.05` fails | `test_cp_2_k2_m100_fails` | **PASS** |
| `CP-3` | `k=0, m=50` → `U=.0582` impossible | `test_cp_3_k0_m50_impossible` | **PASS** |
| `CP-4` | `k=6, m=250` → `U=.0468`; `k=7` fails | `test_cp_4_k6_m250_certifies_k7_fails` | **PASS** |
| `CP-5` | `k=16, m=500` → `U=.0482`; Bonf `k<=14` | `test_cp_5_m500_delta_005_and_bonferroni` | **PASS** |
| `CP-6` | `m=0` → no bound, never 0% risk | `test_cp_6_zero_accepted_no_bound_never_zero_risk` | **PASS** |
| `CP-7` | `cal-B` selection overlap rejected | `test_cp_7_cal_b_used_for_selection_rejected` | **PASS** |
| `CP-8` | Wilson `(25,500)` → `.0728<=.075`; `k=26` fails | `test_cp_8_wilson_25_500_vs_26_500` | **PASS** |
| `CP-9` | Wilson `(7,192)` → `.0733<=.075`; `k=8` fails | `test_cp_9_wilson_7_192_vs_8_192` | **PASS** |
| `CP-10` | Wilson pass never emits certification wording | `test_cp_10_claim_wording_never_emits_certified_from_wilson_alone` | **PASS** |
| `LK-1` | Parallel ID in cal & test fails | `test_lk_1_parallel_id_in_cal_and_test_fails` | **PASS** |
| `LK-2` | Pilot (train) ID in cal/test fails | `test_lk_2_pilot_train_id_in_cal_or_test_fails` | **PASS** |
| `LK-3` | Frozen evaluator rejects `tau`/`alpha` kwargs | `test_lk_3_frozen_evaluator_rejects_tuning_args` | **PASS** |
| `LK-4` | Stale/mismatched bindings escalate | `test_lk_4_stale_or_mismatched_binding_escalates_all` | **PASS** |
| `LK-5` | 1-byte tamper fails closed | `test_lk_5_one_byte_artifact_tamper_fails_closed` | **PASS** |
| `LK-6` | Invalid vector never accepts | `test_lk_6_high_p_top_with_invalid_vector_never_accepts` | **PASS** |
| `LK-7` | Valid `ACCEPT` grants no execution authority | `test_lk_7_valid_accept_grants_no_execution_authority` | **PASS** |
| `LK-8` | Duplicate utterances counted, not silently dropped | `test_lk_8_duplicate_utterances_normalized_and_counted` | **PASS** |
| `LK-9` | Bulk manifest missing seeds/IDs refused | `test_lk_9_bulk_manifest_missing_seeds_or_ids_refused` | **PASS** |
| `LK-10` | Paired-ID bootstrap rejects misaligned IDs | `test_lk_10_paired_id_bootstrap_enforces_aligned_ids` | **PASS** |

**Conflicts with frozen protocol:** None. All 43 expected numerical values agree with the frozen specification (`5%` CP target, `7.5%` Wilson criterion, `α=0.10`, APS primary / LAC comparator).
