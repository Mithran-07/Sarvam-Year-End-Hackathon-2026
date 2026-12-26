"""Comprehensive P1 tests for approved Option 3 dataset leakage controls and manifests."""

from __future__ import annotations

import hashlib
import json
import random
from collections import Counter
from pathlib import Path
from typing import Any

import pytest

from conformaindic.data import (
    INTENT_TO_SCENARIO,
    MASSIVE_60_INTENTS,
    OPTION3_EXCLUSION_POLICY,
    PRIMARY_LANGUAGE_CODES,
    build_leakage_resistant_splits,
    build_option3_manifest_bundle,
    build_pilot_train_manifest,
    compute_option3_exclusions,
    get_clean_train_ids,
    normalize_utterance,
    normalize_utterance_strict,
    verify_massive_directory,
)
from conformaindic.data.massive import _canonical_sha256, _connected_duplicate_groups, _hash_id_list

REPO_ROOT = Path(__file__).resolve().parents[1]
LOCAL_MASSIVE_DIR = REPO_ROOT / "data" / "massive-1.1" / "1.1"
AUDIT_JSON_PATH = REPO_ROOT / "results" / "massive_1_1_audit.json"
OPTION3_MANIFEST_PATH = REPO_ROOT / "results" / "massive_1_1_option3_manifest.json"


def _write_synthetic_dataset(
    base_dir: Path,
    records_by_locale: dict[str, list[dict[str, Any]]],
    *,
    shuffle_seed: int | None = None,
    reverse_rows: bool = False,
) -> Path:
    data_dir = base_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    (base_dir / "LICENSE").write_text("Creative Commons Attribution 4.0 International", encoding="utf-8")

    for loc_idx, (loc, rows) in enumerate(records_by_locale.items()):
        out_rows = list(rows)
        if reverse_rows:
            out_rows.reverse()
        if shuffle_seed is not None:
            rng = random.Random(shuffle_seed + loc_idx * 97)
            rng.shuffle(out_rows)
        lines = [json.dumps(r, ensure_ascii=False) for r in out_rows]
        (data_dir / f"{loc}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return base_dir


def _build_rich_synthetic_records() -> dict[str, list[dict[str, Any]]]:
    """Build a 4-locale aligned synthetic dataset exercising all Option 3 invariants.

    Features:
    - All 60 intents in `train` (120 rows: 2 per intent), with 2 train rows leaking into dev/test
      under strict normalization (apostrophe + ZWNJ/danda) so clean train excludes them.
    - 59 intents in `dev` (missing `audio_volume_other`, matching real MASSIVE 1.1): 118 rows.
    - 59 intents in `test` (missing `cooking_query`, matching real MASSIVE 1.1): 118 rows.
    - Cross-boundary connected components across dev/test:
        1) Direct `en-US` apostrophe match: d_0 <-> t_0
        2) 3-locale transitive chain: d_1 ~ d_2 (kn-IN ZWNJ) ~ t_1 (hi-IN danda) ~ t_2 (ta-IN punct)
    - Within-`dev` multi-item components (must stay whole during sampling and cal-A/cal-B split):
        - size-2: (d_10, d_11) in `kn-IN`
        - size-3: (d_20, d_21, d_22) transitively across `ta-IN` and `hi-IN`
        - size-2: (d_30, d_31) in `en-US` via punctuation
    - Within-`test` multi-item components (must stay whole during test sampling):
        - size-2: (t_10, t_11) in `hi-IN`
        - size-3: (t_20, t_21, t_22) across `kn-IN` and `ta-IN`
    """
    dev_intents = [i for i in MASSIVE_60_INTENTS if i != "audio_volume_other"]
    test_intents = [i for i in MASSIVE_60_INTENTS if i != "cooking_query"]

    # Base unique records per locale.
    records: dict[str, dict[str, dict[str, Any]]] = {loc: {} for loc in PRIMARY_LANGUAGE_CODES}

    def _add(iid: str, part: str, intent: str, utts: dict[str, str]) -> None:
        scen = INTENT_TO_SCENARIO[intent]
        for loc in PRIMARY_LANGUAGE_CODES:
            records[loc][iid] = {
                "id": iid,
                "locale": loc,
                "partition": part,
                "scenario": scen,
                "intent": intent,
                "utt": utts[loc],
            }

    for idx, intent in enumerate(MASSIVE_60_INTENTS):
        for copy in range(2):
            iid = f"tr_{idx:03d}_{copy}"
            _add(
                iid,
                "train",
                intent,
                {loc: f"{loc} unique train {idx} {copy} {intent}" for loc in PRIMARY_LANGUAGE_CODES},
            )

    for idx, intent in enumerate(dev_intents):
        for copy in range(2):
            iid = f"d_{idx * 2 + copy:03d}"
            _add(
                iid,
                "dev",
                intent,
                {loc: f"{loc} unique dev {idx} {copy} {intent}" for loc in PRIMARY_LANGUAGE_CODES},
            )

    for idx, intent in enumerate(test_intents):
        for copy in range(2):
            iid = f"t_{idx * 2 + copy:03d}"
            _add(
                iid,
                "test",
                intent,
                {loc: f"{loc} unique test {idx} {copy} {intent}" for loc in PRIMARY_LANGUAGE_CODES},
            )

    # 1) Direct cross-boundary en-US apostrophe match: d_000 <-> t_000 (leaves d_001/t_001 intact)
    records["en-US"]["d_000"]["utt"] = "What's the week’s forecast?"
    records["en-US"]["t_000"]["utt"] = "whats the weeks forecast"

    # 2) Transitive 3-locale cross-boundary chain: d_002 ~ d_004 (kn-IN ZWNJ),
    #    d_004 ~ t_002 (hi-IN danda), t_002 ~ t_004 (ta-IN punct) (leaves d_003/d_005/t_003/t_005 intact)
    records["kn-IN"]["d_002"]["utt"] = "ಹವಾಮಾ\u200cನ ಹೇಗಿದೆ"
    records["kn-IN"]["d_004"]["utt"] = "ಹವಾಮಾನ ಹೇಗಿದೆ."
    records["hi-IN"]["d_004"]["utt"] = "आज का मौसम कैसा है।"
    records["hi-IN"]["t_002"]["utt"] = "आज का मौसम कैसा है"
    records["ta-IN"]["t_002"]["utt"] = "வானிலை எப்படி உள்ளது?"
    records["ta-IN"]["t_004"]["utt"] = "வானிலை எப்படி உள்ளது"

    # 3) Within-dev multi-item components (must NOT be excluded, must stay whole)
    records["kn-IN"]["d_010"]["utt"] = "ಸಮಯ ಎಷ್ಟು"
    records["kn-IN"]["d_011"]["utt"] = "ಸಮಯ\u200b ಎಷ್ಟು?"

    records["ta-IN"]["d_020"]["utt"] = "அலாரம் வை."
    records["ta-IN"]["d_021"]["utt"] = "அலாரம் வை"
    records["hi-IN"]["d_021"]["utt"] = "अलार्म सेट करो।"
    records["hi-IN"]["d_022"]["utt"] = "अलार्म सेट करो"

    records["en-US"]["d_030"]["utt"] = "Turn off the bedroom light!"
    records["en-US"]["d_031"]["utt"] = "turn off the bedroom light"

    # 4) Within-test multi-item components (must NOT be excluded, must stay whole)
    records["hi-IN"]["t_010"]["utt"] = "गाना चलाओ।"
    records["hi-IN"]["t_011"]["utt"] = "गाना चलाओ"

    records["kn-IN"]["t_020"]["utt"] = "ದೀಪ ಆರಿಸು."
    records["kn-IN"]["t_021"]["utt"] = "ದೀಪ\u200c ಆರಿಸು"
    records["ta-IN"]["t_021"]["utt"] = "விளக்கை அணை?"
    records["ta-IN"]["t_022"]["utt"] = "விளக்கை அணை"

    # 5) Two train items leaking into raw dev/test under strict normalization
    records["en-US"]["tr_000_0"]["utt"] = "WHAT'S THE WEEK'S FORECAST"
    records["kn-IN"]["tr_001_0"]["utt"] = "ದೀಪ ಆರಿಸು"

    return {loc: list(records[loc].values()) for loc in PRIMARY_LANGUAGE_CODES}


def _contains_key_recursive(obj: Any, forbidden_key: str) -> bool:
    if isinstance(obj, dict):
        if forbidden_key in obj:
            return True
        return any(_contains_key_recursive(v, forbidden_key) for v in obj.values())
    if isinstance(obj, list):
        return any(_contains_key_recursive(v, forbidden_key) for v in obj)
    return False


def test_normalize_utterance_strict_nfkc_casefold_punct_cf_and_whitespace() -> None:
    assert normalize_utterance_strict("What's the week’s forecast?") == "whats the weeks forecast"
    assert normalize_utterance_strict("आज मौसम कैसा है।") == normalize_utterance_strict("आज मौसम कैसा है")
    assert normalize_utterance_strict("ಹವಾಮಾ\u200cನ\u200b.") == normalize_utterance_strict("ಹವಾಮಾನ")
    assert normalize_utterance_strict("\ufeff  ＡＢＣ  --  Straße!!  ") == "abc strasse"
    # Baseline normalizer preserves punctuation/Cf whereas strict strips them.
    assert normalize_utterance("What's up?") != normalize_utterance("whats up")
    assert normalize_utterance_strict("What's up?") == normalize_utterance_strict("whats up")


def test_transitive_multi_locale_exclusion_and_observed_vs_taxonomy_coverage(tmp_path: Path) -> None:
    raw_records = _build_rich_synthetic_records()
    rows_by_locale = {loc: {r["id"]: r for r in rows} for loc, rows in raw_records.items()}

    summary = compute_option3_exclusions(rows_by_locale)

    assert len(summary.cross_boundary_components) == 2
    assert set(summary.excluded_dev_ids) == {"d_000", "d_002", "d_004"}
    assert set(summary.excluded_test_ids) == {"t_000", "t_002", "t_004"}
    assert len(summary.remaining_dev_ids) == 118 - 3
    assert len(summary.remaining_test_ids) == 118 - 3
    assert summary.post_exclusion_zero_overlap_verified is True

    # Within-dev and within-test multi-item components preserved, not excluded.
    assert {tuple(c) for c in summary.within_dev_multi_components} == {
        ("d_010", "d_011"),
        ("d_020", "d_021", "d_022"),
        ("d_030", "d_031"),
    }
    assert {tuple(c) for c in summary.within_test_multi_components} == {
        ("t_010", "t_011"),
        ("t_020", "t_021", "t_022"),
    }

    # Explicit distinction between 60-intent taxonomy and observed split coverage.
    assert summary.taxonomy_intent_count == 60
    cov = summary.observed_split_intent_coverage
    assert cov["raw_train"]["observed_intents"] == 60
    assert cov["raw_train"]["missing_intents_vs_taxonomy"] == []
    assert cov["raw_dev"]["observed_intents"] == 59
    assert cov["raw_dev"]["missing_intents_vs_taxonomy"] == ["audio_volume_other"]
    assert cov["raw_test"]["observed_intents"] == 59
    assert cov["raw_test"]["missing_intents_vs_taxonomy"] == ["cooking_query"]
    assert summary.intents_lost_dev == 0
    assert summary.intents_lost_test == 0


def test_canonical_id_alignment_rejects_mismatched_ids_labels_or_duplicates(tmp_path: Path) -> None:
    base_records = _build_rich_synthetic_records()

    # 1) Missing ID in one locale
    missing_records = {loc: list(rows) for loc, rows in base_records.items()}
    missing_records["ta-IN"] = [r for r in missing_records["ta-IN"] if r["id"] != "d_050"]
    dir_missing = _write_synthetic_dataset(tmp_path / "missing_id", missing_records)
    with pytest.raises(ValueError, match="Canonical ID mismatch"):
        build_leakage_resistant_splits(dir_missing, cal_size=40, test_size=40)

    # 2) Label/intent mismatch for same ID across locales
    mismatch_records = {loc: [dict(r) for r in rows] for loc, rows in base_records.items()}
    for row in mismatch_records["hi-IN"]:
        if row["id"] == "d_050":
            row["intent"] = "weather_query" if row["intent"] != "weather_query" else "alarm_set"
    dir_mismatch = _write_synthetic_dataset(tmp_path / "label_mismatch", mismatch_records)
    with pytest.raises(ValueError, match="Partition/label mismatch"):
        build_leakage_resistant_splits(dir_mismatch, cal_size=40, test_size=40)

    # 3) Duplicate ID inside a single locale file
    dup_records = {loc: list(rows) for loc, rows in base_records.items()}
    dup_records["kn-IN"].append(dict(dup_records["kn-IN"][0]))
    dir_dup = _write_synthetic_dataset(tmp_path / "dup_id", dup_records)
    with pytest.raises(ValueError, match="Duplicate item ID"):
        build_leakage_resistant_splits(dir_dup, cal_size=40, test_size=40)


def test_row_order_invariance_whole_component_preservation_and_intent_balance(tmp_path: Path) -> None:
    base_records = _build_rich_synthetic_records()
    dir_orig = _write_synthetic_dataset(tmp_path / "orig", base_records)
    dir_shuf1 = _write_synthetic_dataset(tmp_path / "shuf1", base_records, shuffle_seed=101)
    dir_shuf2 = _write_synthetic_dataset(tmp_path / "shuf2", base_records, shuffle_seed=999, reverse_rows=True)

    m_orig = build_leakage_resistant_splits(dir_orig, master_seed=20261226, cal_size=60, test_size=60)
    m_shuf1 = build_leakage_resistant_splits(dir_shuf1, master_seed=20261226, cal_size=60, test_size=60)
    m_shuf2 = build_leakage_resistant_splits(dir_shuf2, master_seed=20261226, cal_size=60, test_size=60)

    # Strict row-order invariance across all IDs, hashes, and counts.
    assert m_orig == m_shuf1 == m_shuf2
    assert m_orig.hashes == m_shuf1.hashes == m_shuf2.hashes
    assert m_orig.exclusion_policy == OPTION3_EXCLUSION_POLICY
    assert m_orig.disjoint_verified is True
    assert m_orig.normalized_overlap_verified is True
    assert m_orig.whole_components_preserved is True
    assert len(m_orig.cal_a_ids) == 30
    assert len(m_orig.cal_b_ids) == 30
    assert len(m_orig.test_ids) == 60

    # Verify whole-component preservation across ALL dev/test connected components.
    rows_by_locale = {loc: {r["id"]: r for r in rows} for loc, rows in base_records.items()}
    all_dt_ids = [r["id"] for r in base_records["kn-IN"] if r["partition"] in {"dev", "test"}]
    all_comps = _connected_duplicate_groups(rows_by_locale, all_dt_ids, normalizer=normalize_utterance_strict)
    a_set, b_set, t_set = set(m_orig.cal_a_ids), set(m_orig.cal_b_ids), set(m_orig.test_ids)
    for comp in all_comps:
        cset = set(comp)
        hits = [not cset.isdisjoint(a_set), not cset.isdisjoint(b_set), not cset.isdisjoint(t_set)]
        assert sum(hits) <= 1, f"Component {comp} crossed partition boundary!"
        if hits[0]:
            assert cset.issubset(a_set), f"Component {comp} partially sampled into cal_a!"
        elif hits[1]:
            assert cset.issubset(b_set), f"Component {comp} partially sampled into cal_b!"
        elif hits[2]:
            assert cset.issubset(t_set), f"Component {comp} partially sampled into test!"

    # Verify intent-balanced cal-A / cal-B allocation (subject to whole-group constraints).
    ref_map = rows_by_locale["kn-IN"]
    cnt_a = Counter(ref_map[i]["intent"] for i in m_orig.cal_a_ids)
    cnt_b = Counter(ref_map[i]["intent"] for i in m_orig.cal_b_ids)
    observed_max_imbalance = max(abs(cnt_a[k] - cnt_b[k]) for k in set(cnt_a) | set(cnt_b))
    assert observed_max_imbalance == m_orig.cal_ab_max_intent_imbalance
    assert observed_max_imbalance <= 2

    # Clean train pool & pilot train manifest are also strictly row-order invariant.
    clean_orig = get_clean_train_ids(dir_orig)
    clean_shuf = get_clean_train_ids(dir_shuf1)
    assert clean_orig == clean_shuf
    assert clean_orig.total_train_ids == 120
    assert len(clean_orig.clean_train_ids) == 118
    assert set(clean_orig.excluded_train_ids) == {"tr_000_0", "tr_001_0"}
    assert clean_orig.observed_intent_count == 60
    assert clean_orig.disjoint_from_raw_dev_test_verified is True

    pilot_orig = build_pilot_train_manifest(dir_orig)
    pilot_shuf = build_pilot_train_manifest(dir_shuf2)
    assert pilot_orig == pilot_shuf
    assert pilot_orig["call_budget"]["primary_calls"] == 24
    assert pilot_orig["call_budget"]["repeatability_calls"] == 8
    assert pilot_orig["call_budget"]["planned_total_calls"] == 32
    assert pilot_orig["call_budget"]["historical_day1_calls"] == 1
    assert pilot_orig["call_budget"]["reserve_calls"] == 15
    assert pilot_orig["call_budget"]["max_cumulative_calls"] == 48
    assert not _contains_key_recursive(pilot_orig, "utt")

    pilot_with_utt = build_pilot_train_manifest(dir_orig, include_utterances=True)
    assert pilot_with_utt["manifest_sha256"] == pilot_orig["manifest_sha256"]
    assert all("utt" in item for items in pilot_with_utt["items_by_language"].values() for item in items)


def test_committed_option3_manifests_are_utterance_free_and_self_consistent() -> None:
    assert AUDIT_JSON_PATH.is_file(), "results/massive_1_1_audit.json must exist"
    assert OPTION3_MANIFEST_PATH.is_file(), "results/massive_1_1_option3_manifest.json must exist"

    audit_data = json.loads(AUDIT_JSON_PATH.read_text(encoding="utf-8"))
    manifest_data = json.loads(OPTION3_MANIFEST_PATH.read_text(encoding="utf-8"))

    # Utterance-free guarantee across both committed JSON artifacts.
    assert not _contains_key_recursive(audit_data, "utt")
    assert not _contains_key_recursive(manifest_data, "utt")
    assert manifest_data["utterance_free"] is True

    # Self-consistency of manifest_sha256.
    core = {k: v for k, v in manifest_data.items() if k != "manifest_sha256"}
    assert manifest_data["manifest_sha256"] == _canonical_sha256(core)

    # Exact Option 3 counts and taxonomy vs observed split coverage distinction.
    opt3 = manifest_data["option3_exclusions"]
    assert opt3["counts"]["cross_boundary_components"] == 57
    assert opt3["counts"]["excluded_dev"] == 78
    assert opt3["counts"]["excluded_test"] == 83
    assert opt3["counts"]["remaining_dev"] == 1955
    assert opt3["counts"]["remaining_test"] == 2891
    assert opt3["taxonomy_intent_count"] == 60
    assert opt3["observed_split_intent_coverage"]["raw_train"]["observed_intents"] == 60
    assert opt3["observed_split_intent_coverage"]["raw_dev"]["observed_intents"] == 59
    assert opt3["observed_split_intent_coverage"]["raw_dev"]["missing_intents_vs_taxonomy"] == [
        "audio_volume_other"
    ]
    assert opt3["observed_split_intent_coverage"]["raw_test"]["observed_intents"] == 59
    assert opt3["observed_split_intent_coverage"]["raw_test"]["missing_intents_vs_taxonomy"] == [
        "cooking_query"
    ]
    assert opt3["intents_lost_relative_to_observed_split"] == {"dev": 0, "test": 0}

    # Exact pool hashes match CP9 recount.
    assert opt3["hashes"]["excluded_dev"] == "c4d387da0f70ec00bf9826c87a4b185bdd32565c661c3aa4bce81d3f8b626069"
    assert opt3["hashes"]["excluded_test"] == "43b7dd052d68c51ee5fb33a109fd9e89a06a19d8d8c7799572d2afc879c34d7e"
    assert opt3["hashes"]["remaining_dev"] == "ac9aafd9dcf7b0e8e80756e91c093fda3fd8fbb6eeaea25b1d1e65aa2eb71014"
    assert opt3["hashes"]["remaining_test"] == "3942569a18da1c650d9f7c8c4bd11843362f339d08263b02bab94b682ad60215"
    assert _hash_id_list(opt3["excluded_dev_ids"]) == opt3["hashes"]["excluded_dev"]
    assert _hash_id_list(opt3["excluded_test_ids"]) == opt3["hashes"]["excluded_test"]

    # Clean train pool summary.
    ctp = manifest_data["clean_train_pool"]
    assert ctp["total_train_ids"] == 11514
    assert ctp["clean_train_count"] == 10841
    assert ctp["observed_intent_count"] == 60
    assert ctp["taxonomy_intent_count"] == 60
    assert ctp["disjoint_from_raw_dev_test_verified"] is True

    # Both 1000+1000 and 500+500 tiers are feasible, disjoint, and hash-verified.
    for tier_name, exp_cal, exp_test, audit_key in (
        ("target_1000_1000", 500, 1000, "target_tier_1000_1000_manifest_summary"),
        ("minimum_500_500", 250, 500, "minimum_tier_500_500_manifest_summary"),
    ):
        tier = manifest_data["tiers"][tier_name]
        assert tier["exclusion_policy"] == OPTION3_EXCLUSION_POLICY
        assert tier["counts"]["cal_a"] == exp_cal
        assert tier["counts"]["cal_b"] == exp_cal
        assert tier["counts"]["test"] == exp_test
        assert tier["disjoint_verified"] is True
        assert tier["normalized_overlap_verified"] is True
        assert tier["whole_components_preserved"] is True
        assert tier["cal_ab_max_intent_imbalance"] <= 1

        cal_a = tier["ids"]["cal_a"]
        cal_b = tier["ids"]["cal_b"]
        test_ids = tier["ids"]["test"]
        assert set(cal_a).isdisjoint(set(cal_b))
        assert set(cal_a).isdisjoint(set(test_ids))
        assert set(cal_b).isdisjoint(set(test_ids))
        assert set(cal_a).isdisjoint(set(opt3["excluded_dev_ids"]))
        assert set(cal_b).isdisjoint(set(opt3["excluded_dev_ids"]))
        assert set(test_ids).isdisjoint(set(opt3["excluded_test_ids"]))
        assert _hash_id_list(cal_a) == tier["hashes"]["cal_a"]
        assert _hash_id_list(cal_b) == tier["hashes"]["cal_b"]
        assert _hash_id_list(test_ids) == tier["hashes"]["test"]
        assert audit_data[audit_key]["hashes"] == tier["hashes"]


@pytest.mark.skipif(not LOCAL_MASSIVE_DIR.is_dir(), reason="Local raw MASSIVE 1.1 directory not present")
def test_local_massive_option3_reproduction_and_manifest_match() -> None:
    report = verify_massive_directory(LOCAL_MASSIVE_DIR)
    assert report.license_present is True
    assert report.license_is_cc_by_4 is True
    assert report.intents_match_exact_60 is True
    assert report.scenarios_match_exact_18 is True
    assert report.parallel_ids_aligned is True
    assert report.label_consistency_ok is True
    assert report.splits_id_disjoint is True
    assert report.issues == ()
    assert report.taxonomy_intent_count == 60
    assert report.observed_split_intent_coverage["train"]["observed_intents"] == 60
    assert report.observed_split_intent_coverage["dev"]["observed_intents"] == 59
    assert report.observed_split_intent_coverage["dev"]["missing_intents_vs_taxonomy"] == [
        "audio_volume_other"
    ]
    assert report.observed_split_intent_coverage["test"]["observed_intents"] == 59
    assert report.observed_split_intent_coverage["test"]["missing_intents_vs_taxonomy"] == [
        "cooking_query"
    ]

    opt3 = report.option3_summary
    assert opt3["counts"]["cross_boundary_components"] == 57
    assert opt3["counts"]["excluded_dev"] == 78
    assert opt3["counts"]["excluded_test"] == 83
    assert opt3["counts"]["remaining_dev"] == 1955
    assert opt3["counts"]["remaining_test"] == 2891
    assert opt3["intents_lost_relative_to_observed_split"] == {"dev": 0, "test": 0}

    # Exact clean train pool verification.
    clean = get_clean_train_ids(LOCAL_MASSIVE_DIR)
    assert clean.total_train_ids == 11514
    assert len(clean.clean_train_ids) == 10841
    assert clean.observed_intent_count == 60
    assert clean.disjoint_from_raw_dev_test_verified is True

    # Exact reproduction of committed Option 3 manifest bundle (both 1000+1000 and 500+500).
    live_bundle = build_option3_manifest_bundle(LOCAL_MASSIVE_DIR, master_seed=20261226)
    committed_bundle = json.loads(OPTION3_MANIFEST_PATH.read_text(encoding="utf-8"))
    assert live_bundle == committed_bundle
    assert live_bundle["manifest_sha256"] == committed_bundle["manifest_sha256"]


@pytest.mark.skipif(not LOCAL_MASSIVE_DIR.is_dir(), reason="Local raw MASSIVE 1.1 directory not present")
def test_local_massive_row_order_invariance_on_shuffled_copy(tmp_path: Path) -> None:
    """Shuffle ALL 4 local MASSIVE 1.1 primary JSONL files and assert identical Option 3 manifests."""
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    for loc_idx, loc in enumerate(PRIMARY_LANGUAGE_CODES):
        lines = [
            ln
            for ln in (LOCAL_MASSIVE_DIR / "data" / f"{loc}.jsonl").read_text(encoding="utf-8").splitlines()
            if ln.strip()
        ]
        rng = random.Random(7777 + loc_idx * 131)
        rng.shuffle(lines)
        (data_dir / f"{loc}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")

    m_orig_1000 = build_leakage_resistant_splits(LOCAL_MASSIVE_DIR, master_seed=20261226, cal_size=1000, test_size=1000)
    m_shuf_1000 = build_leakage_resistant_splits(tmp_path, master_seed=20261226, cal_size=1000, test_size=1000)
    assert m_orig_1000 == m_shuf_1000
    assert m_orig_1000.hashes == m_shuf_1000.hashes

    m_orig_500 = build_leakage_resistant_splits(LOCAL_MASSIVE_DIR, master_seed=20261226, cal_size=500, test_size=500)
    m_shuf_500 = build_leakage_resistant_splits(tmp_path, master_seed=20261226, cal_size=500, test_size=500)
    assert m_orig_500 == m_shuf_500
    assert m_orig_500.hashes == m_shuf_500.hashes

    clean_orig = get_clean_train_ids(LOCAL_MASSIVE_DIR)
    clean_shuf = get_clean_train_ids(tmp_path)
    assert clean_orig == clean_shuf
