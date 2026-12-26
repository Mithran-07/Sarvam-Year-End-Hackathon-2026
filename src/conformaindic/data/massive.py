"""MASSIVE 1.1 dataset verification, Option 3 leakage controls, and parallel-ID splits."""

from __future__ import annotations

import hashlib
import json
import random
import re
import tarfile
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from conformaindic.data.languages import APP_LANGUAGES, PRIMARY_LANGUAGE_CODES
from conformaindic.data.taxonomy import MASSIVE_18_SCENARIO_CRITERIA, MASSIVE_60_INTENTS

EXPECTED_INTENT_SET: frozenset[str] = frozenset(MASSIVE_60_INTENTS)
EXPECTED_SCENARIO_SET: frozenset[str] = frozenset(MASSIVE_18_SCENARIO_CRITERIA.keys())

OPTION3_EXCLUSION_POLICY = "option3_symmetric_strict"
OPTION1_EXCLUSION_POLICY = "option1_official"


def normalize_utterance(text: str) -> str:
    """Unicode NFKC + casefold + collapsed whitespace normalization for baseline duplicate audits."""
    nfkc = unicodedata.normalize("NFKC", text).casefold().strip()
    return re.sub(r"\s+", " ", nfkc)


def normalize_utterance_strict(text: str) -> str:
    """Unicode NFKC + casefold + strip Unicode P* and Cf + collapsed whitespace (Option 3)."""
    nfkc = unicodedata.normalize("NFKC", text).casefold()
    stripped = "".join(
        ch
        for ch in nfkc
        if not (unicodedata.category(ch).startswith("P") or unicodedata.category(ch) == "Cf")
    )
    return re.sub(r"\s+", " ", stripped).strip()


def _hash_id_list(ids: Sequence[str]) -> str:
    payload = json.dumps(sorted(ids), separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _canonical_sha256(obj: Any) -> str:
    payload = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _split_intent_coverage_summary(intents: set[str] | frozenset[str]) -> dict[str, Any]:
    missing = sorted(EXPECTED_INTENT_SET - set(intents))
    return {
        "observed_intents": len(intents),
        "taxonomy_intents": len(EXPECTED_INTENT_SET),
        "missing_intents_vs_taxonomy": missing,
    }


def _resolve_jsonl_dir(data_dir: Path) -> Path:
    if (data_dir / "data").is_dir():
        return data_dir / "data"
    if (data_dir / "1.1" / "data").is_dir():
        return data_dir / "1.1" / "data"
    return data_dir


def _load_locale_records(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            stripped = line.strip()
            if not stripped:
                continue
            rows.append(json.loads(stripped))
    return rows


def _load_locale_records_from_tar(archive_path: Path, locale: str) -> list[dict[str, Any]]:
    candidates = (f"1.1/data/{locale}.jsonl", f"data/{locale}.jsonl", f"{locale}.jsonl")
    with tarfile.open(archive_path, "r:gz") as tf:
        names = set(tf.getnames())
        member_name = next((c for c in candidates if c in names), None)
        if member_name is None:
            raise FileNotFoundError(f"Locale {locale}.jsonl not found in archive {archive_path}")
        extracted = tf.extractfile(member_name)
        if extracted is None:
            raise FileNotFoundError(f"Unable to read {member_name} from archive {archive_path}")
        rows: list[dict[str, Any]] = []
        for raw_line in extracted:
            stripped = raw_line.decode("utf-8").strip()
            if not stripped:
                continue
            rows.append(json.loads(stripped))
        return rows


def _load_aligned_primary_rows(
    data_dir: Path,
    primary_locales: Sequence[str] = PRIMARY_LANGUAGE_CODES,
) -> dict[str, dict[str, dict[str, Any]]]:
    """Load primary locales into canonically aligned {locale: {id: row}} maps.

    Supports either an extracted MASSIVE 1.1 directory or the official `.tar.gz` archive.
    Verifies unique IDs per locale, identical ID sets, and identical `(partition, scenario, intent)`
    metadata across all `primary_locales`.
    """
    if not primary_locales:
        raise ValueError("primary_locales must be non-empty.")

    root = Path(data_dir)
    is_tar = root.is_file() and root.name.endswith(".tar.gz")
    jsonl_dir = None if is_tar else _resolve_jsonl_dir(root)

    rows_by_locale: dict[str, dict[str, dict[str, Any]]] = {}
    for loc in primary_locales:
        if is_tar:
            rows = _load_locale_records_from_tar(root, loc)
        else:
            assert jsonl_dir is not None
            fp = jsonl_dir / f"{loc}.jsonl"
            if not fp.is_file():
                raise FileNotFoundError(f"Missing primary locale file: {fp}")
            rows = _load_locale_records(fp)

        loc_map: dict[str, dict[str, Any]] = {}
        for row in rows:
            iid = str(row["id"])
            if iid in loc_map:
                raise ValueError(f"Duplicate item ID {iid!r} found in locale {loc!r}.")
            loc_map[iid] = row
        rows_by_locale[loc] = loc_map

    ref_loc = primary_locales[0]
    ref_map = rows_by_locale[ref_loc]
    ref_ids = set(ref_map.keys())
    ref_meta = {iid: (r["partition"], r["scenario"], r["intent"]) for iid, r in ref_map.items()}

    for loc in primary_locales[1:]:
        cur_map = rows_by_locale[loc]
        if set(cur_map.keys()) != ref_ids:
            raise ValueError(f"Canonical ID mismatch between {ref_loc} and {loc}.")
        for iid in sorted(ref_ids):
            cur_meta = (cur_map[iid]["partition"], cur_map[iid]["scenario"], cur_map[iid]["intent"])
            if cur_meta != ref_meta[iid]:
                raise ValueError(
                    f"Partition/label mismatch for ID {iid!r} between {ref_loc} "
                    f"{ref_meta[iid]} and {loc} {cur_meta}."
                )

    return rows_by_locale


def _connected_duplicate_groups(
    rows_by_locale: Mapping[str, Mapping[str, Mapping[str, Any]]],
    item_ids: Sequence[str],
    *,
    normalizer: Callable[[str], str] = normalize_utterance_strict,
) -> list[list[str]]:
    """Deterministic union-find connected components across all provided locales.

    Invariant to input row ordering and locale iteration order.
    """
    sorted_ids = sorted(set(str(i) for i in item_ids))
    parent: dict[str, str] = {iid: iid for iid in sorted_ids}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            if ra > rb:
                ra, rb = rb, ra
            parent[rb] = ra

    for loc in sorted(rows_by_locale.keys()):
        loc_map = rows_by_locale[loc]
        seen_norm: dict[str, str] = {}
        for iid in sorted_ids:
            norm = normalizer(loc_map[iid]["utt"])
            if norm in seen_norm:
                union(iid, seen_norm[norm])
            else:
                seen_norm[norm] = iid

    groups: dict[str, list[str]] = defaultdict(list)
    for iid in sorted_ids:
        groups[find(iid)].append(iid)
    return [sorted(g) for g in sorted(groups.values(), key=lambda g: g[0])]


@dataclass(frozen=True)
class Option3ExclusionSummary:
    """Deterministic Option 3 cross-boundary exclusion summary across dev ∪ test."""

    primary_locales: tuple[str, ...]
    normalizer_name: str
    cross_boundary_components: tuple[tuple[str, ...], ...]
    excluded_dev_ids: tuple[str, ...]
    excluded_test_ids: tuple[str, ...]
    remaining_dev_ids: tuple[str, ...]
    remaining_test_ids: tuple[str, ...]
    within_dev_multi_components: tuple[tuple[str, ...], ...]
    within_test_multi_components: tuple[tuple[str, ...], ...]
    taxonomy_intent_count: int
    observed_split_intent_coverage: dict[str, dict[str, Any]]
    intents_lost_dev: int
    intents_lost_test: int
    hashes: dict[str, str]
    post_exclusion_zero_overlap_verified: bool

    def to_dict(self, *, include_ids: bool = False) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "primary_locales": list(self.primary_locales),
            "normalizer": self.normalizer_name,
            "counts": {
                "cross_boundary_components": len(self.cross_boundary_components),
                "excluded_dev": len(self.excluded_dev_ids),
                "excluded_test": len(self.excluded_test_ids),
                "remaining_dev": len(self.remaining_dev_ids),
                "remaining_test": len(self.remaining_test_ids),
                "within_dev_multi_components": len(self.within_dev_multi_components),
                "within_dev_multi_items": sum(len(c) for c in self.within_dev_multi_components),
                "within_test_multi_components": len(self.within_test_multi_components),
                "within_test_multi_items": sum(len(c) for c in self.within_test_multi_components),
            },
            "taxonomy_intent_count": self.taxonomy_intent_count,
            "observed_split_intent_coverage": self.observed_split_intent_coverage,
            "intents_lost_relative_to_observed_split": {
                "dev": self.intents_lost_dev,
                "test": self.intents_lost_test,
            },
            "hashes": dict(self.hashes),
            "post_exclusion_zero_overlap_verified": self.post_exclusion_zero_overlap_verified,
        }
        if include_ids:
            payload["excluded_dev_ids"] = list(self.excluded_dev_ids)
            payload["excluded_test_ids"] = list(self.excluded_test_ids)
        return payload


def compute_option3_exclusions(
    rows_by_locale: Mapping[str, Mapping[str, Mapping[str, Any]]],
    *,
    primary_locales: Sequence[str] = PRIMARY_LANGUAGE_CODES,
    normalizer: Callable[[str], str] = normalize_utterance_strict,
) -> Option3ExclusionSummary:
    """Compute Option 3 connected components and symmetric dev/test exclusions across locales."""
    locales = tuple(primary_locales)
    active_rows = {loc: rows_by_locale[loc] for loc in locales}
    ref_map = active_rows[locales[0]]

    train_ids = {iid for iid, r in ref_map.items() if r["partition"] == "train"}
    dev_ids = {iid for iid, r in ref_map.items() if r["partition"] == "dev"}
    test_ids = {iid for iid, r in ref_map.items() if r["partition"] == "test"}

    all_dt_ids = sorted(dev_ids | test_ids)
    dt_groups = _connected_duplicate_groups(active_rows, all_dt_ids, normalizer=normalizer)

    cross_components: list[tuple[str, ...]] = []
    within_dev_multi: list[tuple[str, ...]] = []
    within_test_multi: list[tuple[str, ...]] = []
    excl_dev_set: set[str] = set()
    excl_test_set: set[str] = set()

    for g in dt_groups:
        has_dev = any(iid in dev_ids for iid in g)
        has_test = any(iid in test_ids for iid in g)
        if has_dev and has_test:
            cross_components.append(tuple(g))
            excl_dev_set.update(iid for iid in g if iid in dev_ids)
            excl_test_set.update(iid for iid in g if iid in test_ids)
        elif has_dev and len(g) > 1:
            within_dev_multi.append(tuple(g))
        elif has_test and len(g) > 1:
            within_test_multi.append(tuple(g))

    rem_dev_set = dev_ids - excl_dev_set
    rem_test_set = test_ids - excl_test_set

    # Verify zero strict-normalized overlap remains between remaining dev and test in every locale.
    for loc in locales:
        lm = active_rows[loc]
        d_norms = {normalizer(lm[iid]["utt"]) for iid in rem_dev_set}
        t_norms = {normalizer(lm[iid]["utt"]) for iid in rem_test_set}
        if not d_norms.isdisjoint(t_norms):
            raise AssertionError(f"Post-exclusion normalized dev/test overlap remained in {loc}.")

    raw_train_intents = {ref_map[iid]["intent"] for iid in train_ids}
    raw_dev_intents = {ref_map[iid]["intent"] for iid in dev_ids}
    raw_test_intents = {ref_map[iid]["intent"] for iid in test_ids}
    rem_dev_intents = {ref_map[iid]["intent"] for iid in rem_dev_set}
    rem_test_intents = {ref_map[iid]["intent"] for iid in rem_test_set}

    excl_dev_sorted = tuple(sorted(excl_dev_set))
    excl_test_sorted = tuple(sorted(excl_test_set))
    rem_dev_sorted = tuple(sorted(rem_dev_set))
    rem_test_sorted = tuple(sorted(rem_test_set))

    return Option3ExclusionSummary(
        primary_locales=locales,
        normalizer_name=getattr(normalizer, "__name__", "custom_normalizer"),
        cross_boundary_components=tuple(cross_components),
        excluded_dev_ids=excl_dev_sorted,
        excluded_test_ids=excl_test_sorted,
        remaining_dev_ids=rem_dev_sorted,
        remaining_test_ids=rem_test_sorted,
        within_dev_multi_components=tuple(within_dev_multi),
        within_test_multi_components=tuple(within_test_multi),
        taxonomy_intent_count=len(EXPECTED_INTENT_SET),
        observed_split_intent_coverage={
            "raw_train": _split_intent_coverage_summary(raw_train_intents),
            "raw_dev": _split_intent_coverage_summary(raw_dev_intents),
            "raw_test": _split_intent_coverage_summary(raw_test_intents),
            "remaining_dev": _split_intent_coverage_summary(rem_dev_intents),
            "remaining_test": _split_intent_coverage_summary(rem_test_intents),
        },
        intents_lost_dev=len(raw_dev_intents - rem_dev_intents),
        intents_lost_test=len(raw_test_intents - rem_test_intents),
        hashes={
            "excluded_dev": _hash_id_list(excl_dev_sorted),
            "excluded_test": _hash_id_list(excl_test_sorted),
            "remaining_dev": _hash_id_list(rem_dev_sorted),
            "remaining_test": _hash_id_list(rem_test_sorted),
        },
        post_exclusion_zero_overlap_verified=True,
    )


@dataclass(frozen=True)
class CleanTrainPool:
    """Clean MASSIVE `train` IDs strictly disjoint from raw `dev ∪ test` under strict normalization."""

    primary_locales: tuple[str, ...]
    normalizer_name: str
    total_train_ids: int
    clean_train_ids: tuple[str, ...]
    excluded_train_ids: tuple[str, ...]
    observed_intent_count: int
    taxonomy_intent_count: int
    missing_intents_vs_taxonomy: tuple[str, ...]
    clean_train_sha256: str
    excluded_train_sha256: str
    disjoint_from_raw_dev_test_verified: bool

    def to_dict(self, *, include_ids: bool = False) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "primary_locales": list(self.primary_locales),
            "normalizer": self.normalizer_name,
            "total_train_ids": self.total_train_ids,
            "clean_train_count": len(self.clean_train_ids),
            "excluded_train_count": len(self.excluded_train_ids),
            "observed_intent_count": self.observed_intent_count,
            "taxonomy_intent_count": self.taxonomy_intent_count,
            "missing_intents_vs_taxonomy": list(self.missing_intents_vs_taxonomy),
            "hashes": {
                "clean_train": self.clean_train_sha256,
                "excluded_train": self.excluded_train_sha256,
            },
            "disjoint_from_raw_dev_test_verified": self.disjoint_from_raw_dev_test_verified,
        }
        if include_ids:
            payload["clean_train_ids"] = list(self.clean_train_ids)
        return payload


def get_clean_train_ids(
    data_dir: Path,
    *,
    primary_locales: Sequence[str] = PRIMARY_LANGUAGE_CODES,
    normalizer: Callable[[str], str] = normalize_utterance_strict,
) -> CleanTrainPool:
    """Return MASSIVE `train` IDs strictly disjoint from raw `dev ∪ test` across all primary locales.

    On local MASSIVE 1.1 across `(kn-IN, ta-IN, hi-IN, en-US)` under `normalize_utterance_strict`,
    this yields `10,841 / 11,514` clean `train` IDs covering all `60 / 60` taxonomy intents.
    """
    locales = tuple(primary_locales)
    rows_by_locale = _load_aligned_primary_rows(Path(data_dir), locales)
    ref_map = rows_by_locale[locales[0]]

    train_ids = sorted(iid for iid, r in ref_map.items() if r["partition"] == "train")
    raw_dt_ids = sorted(iid for iid, r in ref_map.items() if r["partition"] in {"dev", "test"})

    dt_norms_by_locale: dict[str, set[str]] = {
        loc: {normalizer(rows_by_locale[loc][iid]["utt"]) for iid in raw_dt_ids}
        for loc in locales
    }

    clean_ids: list[str] = []
    excluded_ids: list[str] = []
    for iid in train_ids:
        is_clean = all(
            normalizer(rows_by_locale[loc][iid]["utt"]) not in dt_norms_by_locale[loc]
            for loc in locales
        )
        if is_clean:
            clean_ids.append(iid)
        else:
            excluded_ids.append(iid)

    # Verify strict ID and strict-normalized utterance disjointness against raw dev ∪ test.
    clean_set = set(clean_ids)
    raw_dt_set = set(raw_dt_ids)
    assert clean_set.isdisjoint(raw_dt_set), "clean train IDs must be disjoint from raw dev/test IDs."
    for loc in locales:
        lm = rows_by_locale[loc]
        clean_norms = {normalizer(lm[iid]["utt"]) for iid in clean_ids}
        assert clean_norms.isdisjoint(dt_norms_by_locale[loc]), (
            f"Clean train pool leaked strict-normalized utterance into raw dev/test in {loc}."
        )

    observed_intents = {ref_map[iid]["intent"] for iid in clean_ids}
    missing = tuple(sorted(EXPECTED_INTENT_SET - observed_intents))
    clean_sorted = tuple(sorted(clean_ids))
    excluded_sorted = tuple(sorted(excluded_ids))

    return CleanTrainPool(
        primary_locales=locales,
        normalizer_name=getattr(normalizer, "__name__", "custom_normalizer"),
        total_train_ids=len(train_ids),
        clean_train_ids=clean_sorted,
        excluded_train_ids=excluded_sorted,
        observed_intent_count=len(observed_intents),
        taxonomy_intent_count=len(EXPECTED_INTENT_SET),
        missing_intents_vs_taxonomy=missing,
        clean_train_sha256=_hash_id_list(clean_sorted),
        excluded_train_sha256=_hash_id_list(excluded_sorted),
        disjoint_from_raw_dev_test_verified=True,
    )


def build_pilot_train_manifest(
    data_dir: Path,
    *,
    seed: int = 20261226,
    primary_per_lang: int = 6,
    repeated_per_lang: int = 1,
    extra_repeats_per_item: int = 2,
    historical_day1_calls: int = 1,
    max_cumulative_calls: int = 48,
    primary_locales: Sequence[str] = PRIMARY_LANGUAGE_CODES,
    parallel_ids: bool = True,
    include_utterances: bool = False,
) -> dict[str, Any]:
    """Build a deterministic clean MASSIVE `train` pilot manifest (default: 24 primary + 8 repeat = 32 calls).

    All selected items come exclusively from `get_clean_train_ids()` (strictly disjoint from raw
    `dev ∪ test` under `normalize_utterance_strict`), belong to distinct connected components across
    all `primary_locales`, and span diverse scenarios and intents.
    """
    if primary_per_lang <= 0:
        raise ValueError("primary_per_lang must be positive.")
    if repeated_per_lang < 0 or repeated_per_lang > primary_per_lang:
        raise ValueError("repeated_per_lang must satisfy 0 <= repeated_per_lang <= primary_per_lang.")
    if extra_repeats_per_item < 0:
        raise ValueError("extra_repeats_per_item must be non-negative.")

    locales = tuple(primary_locales)
    primary_calls = primary_per_lang * len(locales)
    repeatability_calls = repeated_per_lang * extra_repeats_per_item * len(locales)
    planned_total = primary_calls + repeatability_calls
    reserve_calls = max_cumulative_calls - historical_day1_calls - planned_total
    if reserve_calls < 0:
        raise ValueError(
            f"Planned pilot ({planned_total}) + historical ({historical_day1_calls}) exceeds "
            f"max_cumulative_calls ({max_cumulative_calls})."
        )

    rows_by_locale = _load_aligned_primary_rows(Path(data_dir), locales)
    clean_pool = get_clean_train_ids(Path(data_dir), primary_locales=locales)
    ref_map = rows_by_locale[locales[0]]

    # Group clean train items by connected component so we select at most one item per component.
    clean_groups = _connected_duplicate_groups(
        rows_by_locale, clean_pool.clean_train_ids, normalizer=normalize_utterance_strict
    )
    # Prefer singleton clean-train components (no within-train duplicates either) when sufficient.
    singleton_ids = sorted(g[0] for g in clean_groups if len(g) == 1)
    candidate_ids = singleton_ids if len(singleton_ids) >= primary_calls else [g[0] for g in clean_groups]

    rng = random.Random(seed)
    by_scenario_intent: dict[tuple[str, str], list[str]] = defaultdict(list)
    for iid in candidate_ids:
        row = ref_map[iid]
        by_scenario_intent[(row["scenario"], row["intent"])].append(iid)

    for key in sorted(by_scenario_intent.keys()):
        by_scenario_intent[key].sort()
        rng.shuffle(by_scenario_intent[key])

    scenarios = sorted({sc for sc, _ in by_scenario_intent.keys()})
    rng.shuffle(scenarios)
    intents_by_scenario: dict[str, list[str]] = defaultdict(list)
    for sc, intent in sorted(by_scenario_intent.keys()):
        intents_by_scenario[sc].append(intent)
    for sc in sorted(intents_by_scenario.keys()):
        intents_by_scenario[sc].sort()
        rng.shuffle(intents_by_scenario[sc])

    needed_unique = primary_per_lang if parallel_ids else primary_calls
    selected_ids: list[str] = []
    used_intents: set[str] = set()

    # Round-robin across distinct scenarios first to maximize scenario & intent diversity.
    round_idx = 0
    while len(selected_ids) < needed_unique:
        progressed = False
        for sc in scenarios:
            if len(selected_ids) >= needed_unique:
                break
            sc_intents = intents_by_scenario[sc]
            if round_idx < len(sc_intents):
                intent = sc_intents[round_idx]
                bucket = by_scenario_intent[(sc, intent)]
                if bucket and intent not in used_intents:
                    selected_ids.append(bucket.pop(0))
                    used_intents.add(intent)
                    progressed = True
        round_idx += 1
        if not progressed:
            break

    # Fallback if a tiny fixture has fewer unique intents than needed_unique.
    if len(selected_ids) < needed_unique:
        remaining_pool = [
            iid
            for key in sorted(by_scenario_intent.keys())
            for iid in by_scenario_intent[key]
        ]
        for iid in remaining_pool:
            if len(selected_ids) >= needed_unique:
                break
            selected_ids.append(iid)

    if len(selected_ids) < needed_unique:
        raise ValueError(
            f"Insufficient clean train components: needed {needed_unique}, found {len(selected_ids)}."
        )

    items_by_language: dict[str, list[dict[str, Any]]] = {}
    ids_by_language: dict[str, list[str]] = {}

    for lang_idx, loc in enumerate(locales):
        if parallel_ids:
            lang_ids = list(selected_ids)
        else:
            start = lang_idx * primary_per_lang
            lang_ids = list(selected_ids[start : start + primary_per_lang])
        ids_by_language[loc] = lang_ids

        # Verify strict-normalized uniqueness within this language's pilot items.
        norms = [normalize_utterance_strict(rows_by_locale[loc][iid]["utt"]) for iid in lang_ids]
        assert len(norms) == len(set(norms)), f"Duplicate normalized pilot utterance in {loc}."

        items: list[dict[str, Any]] = []
        for idx, iid in enumerate(lang_ids):
            row = rows_by_locale[loc][iid]
            assert row["partition"] == "train", f"Pilot item {iid} is not in train partition."
            repeat_count = (1 + extra_repeats_per_item) if idx < repeated_per_lang else 1
            entry: dict[str, Any] = {
                "id": iid,
                "locale": loc,
                "partition": "train",
                "scenario": row["scenario"],
                "intent": row["intent"],
                "repeat_count": repeat_count,
                "extra_repeats": repeat_count - 1,
            }
            if include_utterances:
                entry["utt"] = row["utt"]
            items.append(entry)
        items_by_language[loc] = items

    # Canonical utterance-free core for deterministic manifest SHA-256.
    utterance_free_items = {
        loc: [{k: v for k, v in item.items() if k != "utt"} for item in items]
        for loc, items in items_by_language.items()
    }
    canonical_core = {
        "schema_version": "1.0",
        "dataset_version": "1.1",
        "source_partition": "train",
        "seed": seed,
        "parallel_ids": parallel_ids,
        "primary_locales": list(locales),
        "selected_unique_ids": sorted(set(selected_ids)),
        "ids_by_language": ids_by_language,
        "items_by_language": utterance_free_items,
        "clean_train_pool": clean_pool.to_dict(include_ids=False),
        "call_budget": {
            "primary_per_lang": primary_per_lang,
            "repeated_per_lang": repeated_per_lang,
            "extra_repeats_per_item": extra_repeats_per_item,
            "primary_calls": primary_calls,
            "repeatability_calls": repeatability_calls,
            "planned_total_calls": planned_total,
            "historical_day1_calls": historical_day1_calls,
            "reserve_calls": reserve_calls,
            "max_cumulative_calls": max_cumulative_calls,
        },
    }
    manifest_sha256 = _canonical_sha256(canonical_core)

    result = dict(canonical_core)
    result["include_utterances"] = include_utterances
    result["items_by_language"] = items_by_language
    result["hashes"] = {
        "selected_unique_ids": _hash_id_list(sorted(set(selected_ids))),
        "clean_train_pool": clean_pool.clean_train_sha256,
        "manifest_sha256": manifest_sha256,
    }
    result["manifest_sha256"] = manifest_sha256
    return result


@dataclass(frozen=True)
class MassiveAuditReport:
    """Aggregate, utterance-free audit summary for a local MASSIVE 1.1 directory."""

    data_dir: str
    license_present: bool
    license_is_cc_by_4: bool
    total_locale_files: int
    available_locales: tuple[str, ...]
    app_language_availability: dict[str, dict[str, Any]]
    primary_split_counts: dict[str, dict[str, int]]
    intents_match_exact_60: bool
    scenarios_match_exact_18: bool
    observed_intent_count: int
    observed_scenario_count: int
    parallel_ids_aligned: bool
    label_consistency_ok: bool
    splits_id_disjoint: bool
    duplicate_counts: dict[str, dict[str, int]]
    cross_split_duplicate_overlaps: dict[str, dict[str, int]]
    min_intent_count_dev: int
    min_intent_count_test: int
    issues: tuple[str, ...]
    taxonomy_intent_count: int = len(EXPECTED_INTENT_SET)
    observed_split_intent_coverage: dict[str, dict[str, Any]] | None = None
    strict_duplicate_counts: dict[str, dict[str, int]] | None = None
    strict_cross_split_duplicate_overlaps: dict[str, dict[str, int]] | None = None
    option3_summary: dict[str, Any] | None = None
    clean_train_pool_summary: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "data_dir": self.data_dir,
            "license_present": self.license_present,
            "license_is_cc_by_4": self.license_is_cc_by_4,
            "total_locale_files": self.total_locale_files,
            "available_locales_count": len(self.available_locales),
            "app_language_availability": self.app_language_availability,
            "primary_split_counts": self.primary_split_counts,
            "intents_match_exact_60": self.intents_match_exact_60,
            "scenarios_match_exact_18": self.scenarios_match_exact_18,
            "taxonomy_intent_count": self.taxonomy_intent_count,
            "observed_intent_count": self.observed_intent_count,
            "observed_scenario_count": self.observed_scenario_count,
            "observed_split_intent_coverage": self.observed_split_intent_coverage or {},
            "parallel_ids_aligned": self.parallel_ids_aligned,
            "label_consistency_ok": self.label_consistency_ok,
            "splits_id_disjoint": self.splits_id_disjoint,
            "duplicate_counts": self.duplicate_counts,
            "cross_split_duplicate_overlaps": self.cross_split_duplicate_overlaps,
            "strict_duplicate_counts": self.strict_duplicate_counts or {},
            "strict_cross_split_duplicate_overlaps": self.strict_cross_split_duplicate_overlaps or {},
            "option3_summary": self.option3_summary or {},
            "clean_train_pool_summary": self.clean_train_pool_summary or {},
            "min_intent_count_dev": self.min_intent_count_dev,
            "min_intent_count_test": self.min_intent_count_test,
            "issues": list(self.issues),
        }
        return payload


def verify_massive_directory(
    data_dir: Path,
    *,
    primary_locales: Sequence[str] = PRIMARY_LANGUAGE_CODES,
) -> MassiveAuditReport:
    """Verify MASSIVE 1.1 files, license, locales, splits, taxonomy, alignment, duplicates, and Option 3."""
    root = Path(data_dir)
    jsonl_dir = _resolve_jsonl_dir(root)
    issues: list[str] = []

    lic_candidates = [root / "LICENSE", root / "1.1" / "LICENSE", jsonl_dir.parent / "LICENSE"]
    lic_path = next((p for p in lic_candidates if p.is_file()), None)
    license_present = lic_path is not None
    license_is_cc = False
    if lic_path is not None:
        lic_text = lic_path.read_text(encoding="utf-8", errors="ignore")
        license_is_cc = ("Attribution 4.0" in lic_text) or ("CC BY 4.0" in lic_text)
    if not license_present:
        issues.append("LICENSE file not found.")

    locale_files = sorted(jsonl_dir.glob("*.jsonl")) if jsonl_dir.is_dir() else []
    available = tuple(p.stem for p in locale_files)
    available_set = set(available)

    app_avail: dict[str, dict[str, Any]] = {}
    for spec in APP_LANGUAGES:
        present = (spec.massive_locale in available_set) if spec.massive_locale else False
        app_avail[spec.code] = {
            "tier": spec.tier,
            "expected_massive_locale": spec.massive_locale,
            "present_in_archive": present,
        }

    primary_rows: dict[str, list[dict[str, Any]]] = {}
    primary_split_counts: dict[str, dict[str, int]] = {}
    observed_intents: set[str] = set()
    observed_scenarios: set[str] = set()
    duplicate_counts: dict[str, dict[str, int]] = {}
    cross_split_dups: dict[str, dict[str, int]] = {}
    strict_duplicate_counts: dict[str, dict[str, int]] = {}
    strict_cross_split_dups: dict[str, dict[str, int]] = {}

    for loc in primary_locales:
        fp = jsonl_dir / f"{loc}.jsonl"
        if not fp.is_file():
            issues.append(f"Missing primary locale file: {loc}.jsonl")
            continue
        rows = _load_locale_records(fp)
        primary_rows[loc] = rows
        counts = Counter(r["partition"] for r in rows)
        primary_split_counts[loc] = dict(sorted(counts.items()))

        norm_by_split: dict[str, list[str]] = defaultdict(list)
        strict_norm_by_split: dict[str, list[str]] = defaultdict(list)
        for r in rows:
            observed_intents.add(r["intent"])
            observed_scenarios.add(r["scenario"])
            norm_by_split[r["partition"]].append(normalize_utterance(r["utt"]))
            strict_norm_by_split[r["partition"]].append(normalize_utterance_strict(r["utt"]))

        dup_map: dict[str, int] = {}
        sets_by_split: dict[str, set[str]] = {}
        for split_name, norm_list in sorted(norm_by_split.items()):
            unique = set(norm_list)
            sets_by_split[split_name] = unique
            dup_map[split_name] = len(norm_list) - len(unique)
        duplicate_counts[loc] = dup_map

        cross_split_dups[loc] = {
            "train_dev_overlap": len(sets_by_split.get("train", set()) & sets_by_split.get("dev", set())),
            "train_test_overlap": len(sets_by_split.get("train", set()) & sets_by_split.get("test", set())),
            "dev_test_overlap": len(sets_by_split.get("dev", set()) & sets_by_split.get("test", set())),
        }

        strict_dup_map: dict[str, int] = {}
        strict_sets_by_split: dict[str, set[str]] = {}
        for split_name, norm_list in sorted(strict_norm_by_split.items()):
            unique = set(norm_list)
            strict_sets_by_split[split_name] = unique
            strict_dup_map[split_name] = len(norm_list) - len(unique)
        strict_duplicate_counts[loc] = strict_dup_map

        strict_cross_split_dups[loc] = {
            "train_dev_overlap": len(
                strict_sets_by_split.get("train", set()) & strict_sets_by_split.get("dev", set())
            ),
            "train_test_overlap": len(
                strict_sets_by_split.get("train", set()) & strict_sets_by_split.get("test", set())
            ),
            "dev_test_overlap": len(
                strict_sets_by_split.get("dev", set()) & strict_sets_by_split.get("test", set())
            ),
        }

    intents_ok = observed_intents == EXPECTED_INTENT_SET
    scenarios_ok = observed_scenarios == EXPECTED_SCENARIO_SET
    if not intents_ok:
        issues.append(f"Intent mismatch: observed {len(observed_intents)} vs expected 60.")
    if not scenarios_ok:
        issues.append(f"Scenario mismatch: observed {len(observed_scenarios)} vs expected 18.")

    parallel_aligned = True
    label_consistent = True
    splits_disjoint = True
    min_dev = 0
    min_test = 0
    observed_split_intent_coverage: dict[str, dict[str, Any]] = {}
    option3_dict: dict[str, Any] = {}
    clean_train_dict: dict[str, Any] = {}

    if len(primary_rows) == len(primary_locales) and primary_rows:
        ref_loc = primary_locales[0]
        ref_map = {str(r["id"]): (r["partition"], r["scenario"], r["intent"]) for r in primary_rows[ref_loc]}
        ref_ids = set(ref_map.keys())
        for loc in primary_locales[1:]:
            cur_map = {str(r["id"]): (r["partition"], r["scenario"], r["intent"]) for r in primary_rows[loc]}
            if set(cur_map.keys()) != ref_ids:
                parallel_aligned = False
                issues.append(f"ID mismatch between {ref_loc} and {loc}.")
            elif cur_map != ref_map:
                label_consistent = False
                issues.append(f"Partition/label mismatch between {ref_loc} and {loc}.")

        split_id_sets: dict[str, set[str]] = defaultdict(set)
        split_intent_sets: dict[str, set[str]] = defaultdict(set)
        dev_intents: Counter[str] = Counter()
        test_intents: Counter[str] = Counter()
        for r in primary_rows[ref_loc]:
            part = r["partition"]
            split_id_sets[part].add(str(r["id"]))
            split_intent_sets[part].add(r["intent"])
            if part == "dev":
                dev_intents[r["intent"]] += 1
            elif part == "test":
                test_intents[r["intent"]] += 1

        for split_name in ("train", "dev", "test"):
            observed_split_intent_coverage[split_name] = _split_intent_coverage_summary(
                split_intent_sets.get(split_name, set())
            )

        if (
            (split_id_sets["train"] & split_id_sets["dev"])
            or (split_id_sets["train"] & split_id_sets["test"])
            or (split_id_sets["dev"] & split_id_sets["test"])
        ):
            splits_disjoint = False
            issues.append("Split IDs are NOT pairwise disjoint.")

        min_dev = min(dev_intents.values()) if dev_intents else 0
        min_test = min(test_intents.values()) if test_intents else 0

        if parallel_aligned and label_consistent and splits_disjoint:
            aligned_maps = {
                loc: {str(r["id"]): r for r in primary_rows[loc]}
                for loc in primary_locales
            }
            opt3 = compute_option3_exclusions(
                aligned_maps,
                primary_locales=primary_locales,
                normalizer=normalize_utterance_strict,
            )
            option3_dict = opt3.to_dict(include_ids=False)
            clean_pool = get_clean_train_ids(root, primary_locales=primary_locales)
            clean_train_dict = clean_pool.to_dict(include_ids=False)
    else:
        parallel_aligned = False
        label_consistent = False
        splits_disjoint = False

    return MassiveAuditReport(
        data_dir=str(root),
        license_present=license_present,
        license_is_cc_by_4=license_is_cc,
        total_locale_files=len(locale_files),
        available_locales=available,
        app_language_availability=app_avail,
        primary_split_counts=primary_split_counts,
        intents_match_exact_60=intents_ok,
        scenarios_match_exact_18=scenarios_ok,
        observed_intent_count=len(observed_intents),
        observed_scenario_count=len(observed_scenarios),
        parallel_ids_aligned=parallel_aligned,
        label_consistency_ok=label_consistent,
        splits_id_disjoint=splits_disjoint,
        duplicate_counts=duplicate_counts,
        cross_split_duplicate_overlaps=cross_split_dups,
        min_intent_count_dev=min_dev,
        min_intent_count_test=min_test,
        issues=tuple(issues),
        taxonomy_intent_count=len(EXPECTED_INTENT_SET),
        observed_split_intent_coverage=observed_split_intent_coverage,
        strict_duplicate_counts=strict_duplicate_counts,
        strict_cross_split_duplicate_overlaps=strict_cross_split_dups,
        option3_summary=option3_dict,
        clean_train_pool_summary=clean_train_dict,
    )


@dataclass(frozen=True)
class PartitionManifest:
    """Leakage-resistant parallel ID manifest with deterministic seeds and SHA-256 hashes."""

    master_seed: int
    cal_seed: int
    test_seed: int
    cal_split_seed: int
    group_duplicates: bool
    primary_locales: tuple[str, ...]
    cal_a_ids: tuple[str, ...]
    cal_b_ids: tuple[str, ...]
    test_ids: tuple[str, ...]
    hashes: dict[str, str]
    disjoint_verified: bool
    duplicate_groups_in_cal: int
    exclusion_policy: str = OPTION3_EXCLUSION_POLICY
    normalizer_name: str = "normalize_utterance_strict"
    excluded_dev_ids: tuple[str, ...] = ()
    excluded_test_ids: tuple[str, ...] = ()
    cross_boundary_component_count: int = 0
    remaining_dev_count: int = 0
    remaining_test_count: int = 0
    duplicate_groups_in_test: int = 0
    normalized_overlap_verified: bool = False
    whole_components_preserved: bool = False
    taxonomy_intent_count: int = len(EXPECTED_INTENT_SET)
    observed_split_intent_coverage: dict[str, dict[str, Any]] | None = None
    cal_ab_max_intent_imbalance: int = 0

    def to_dict(self, *, include_ids: bool = False) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "master_seed": self.master_seed,
            "cal_seed": self.cal_seed,
            "test_seed": self.test_seed,
            "cal_split_seed": self.cal_split_seed,
            "group_duplicates": self.group_duplicates,
            "exclusion_policy": self.exclusion_policy,
            "normalizer": self.normalizer_name,
            "primary_locales": list(self.primary_locales),
            "counts": {
                "cal_a": len(self.cal_a_ids),
                "cal_b": len(self.cal_b_ids),
                "test": len(self.test_ids),
                "excluded_dev": len(self.excluded_dev_ids),
                "excluded_test": len(self.excluded_test_ids),
                "remaining_dev": self.remaining_dev_count,
                "remaining_test": self.remaining_test_count,
                "cross_boundary_components": self.cross_boundary_component_count,
            },
            "hashes": dict(self.hashes),
            "disjoint_verified": self.disjoint_verified,
            "normalized_overlap_verified": self.normalized_overlap_verified,
            "whole_components_preserved": self.whole_components_preserved,
            "duplicate_groups_in_cal": self.duplicate_groups_in_cal,
            "duplicate_groups_in_test": self.duplicate_groups_in_test,
            "taxonomy_intent_count": self.taxonomy_intent_count,
            "observed_split_intent_coverage": self.observed_split_intent_coverage or {},
            "cal_ab_max_intent_imbalance": self.cal_ab_max_intent_imbalance,
        }
        if include_ids:
            payload["ids"] = {
                "cal_a": list(self.cal_a_ids),
                "cal_b": list(self.cal_b_ids),
                "test": list(self.test_ids),
                "excluded_dev": list(self.excluded_dev_ids),
                "excluded_test": list(self.excluded_test_ids),
            }
        return payload


def _component_primary_intent(component: Sequence[str], id_to_intent: Mapping[str, str]) -> str:
    """Canonical primary intent of a component: majority intent, tie-broken lexicographically."""
    counts = Counter(id_to_intent[iid] for iid in component)
    return min(counts.keys(), key=lambda intent: (-counts[intent], intent))


def _stratified_sample_ids(
    rows: Sequence[Mapping[str, Any]],
    target_n: int,
    seed: int,
) -> list[str]:
    """Row-order-invariant stratified ID sampler (used when group_duplicates=False)."""
    if target_n >= len(rows):
        return sorted(str(r["id"]) for r in rows)
    rng = random.Random(seed)
    by_intent: dict[str, list[str]] = defaultdict(list)
    for r in rows:
        by_intent[r["intent"]].append(str(r["id"]))
    for intent in sorted(by_intent.keys()):
        by_intent[intent].sort()
        rng.shuffle(by_intent[intent])

    total = len(rows)
    alloc: dict[str, int] = {}
    remainders: list[tuple[float, str]] = []
    for intent in sorted(by_intent.keys()):
        ids = by_intent[intent]
        exact = len(ids) * target_n / total
        base = min(len(ids), int(exact))
        alloc[intent] = base
        remainders.append((exact - base, intent))

    deficit = target_n - sum(alloc.values())
    remainders.sort(key=lambda item: (-item[0], item[1]))
    idx = 0
    while deficit > 0 and idx < len(remainders):
        intent = remainders[idx][1]
        if alloc[intent] < len(by_intent[intent]):
            alloc[intent] += 1
            deficit -= 1
        idx += 1

    chosen: list[str] = []
    for intent in sorted(by_intent.keys()):
        chosen.extend(by_intent[intent][: alloc[intent]])
    return sorted(chosen)


def _stratified_sample_components(
    components: Sequence[Sequence[str]],
    id_to_intent: Mapping[str, str],
    target_n: int,
    seed: int,
) -> list[list[str]]:
    """Sample whole connected components stratified by intent without ever splitting a component.

    100% deterministic and invariant to input row order.
    """
    canonical_comps = [sorted(str(i) for i in comp) for comp in components]
    canonical_comps.sort(key=lambda g: g[0])

    total_items = sum(len(g) for g in canonical_comps)
    if target_n <= 0:
        return []
    if target_n >= total_items:
        return canonical_comps

    rng = random.Random(seed)
    comps_by_intent: dict[str, list[list[str]]] = defaultdict(list)
    for g in canonical_comps:
        comps_by_intent[_component_primary_intent(g, id_to_intent)].append(g)

    sorted_intents = sorted(comps_by_intent.keys())
    for intent in sorted_intents:
        comps_by_intent[intent].sort(key=lambda g: g[0])
        rng.shuffle(comps_by_intent[intent])

    # Largest-remainder target item quotas per intent.
    alloc: dict[str, int] = {}
    intent_totals: dict[str, int] = {}
    remainders: list[tuple[float, str]] = []
    for intent in sorted_intents:
        cap = sum(len(g) for g in comps_by_intent[intent])
        intent_totals[intent] = cap
        exact = cap * target_n / total_items
        base = min(cap, int(exact))
        alloc[intent] = base
        remainders.append((exact - base, intent))

    deficit_quota = target_n - sum(alloc.values())
    remainders.sort(key=lambda item: (-item[0], item[1]))
    idx = 0
    while deficit_quota > 0 and idx < len(remainders):
        intent = remainders[idx][1]
        if alloc[intent] < intent_totals[intent]:
            alloc[intent] += 1
            deficit_quota -= 1
        idx += 1

    selected: list[list[str]] = []
    selected_count_by_intent: dict[str, int] = defaultdict(int)
    unselected_by_intent: dict[str, list[list[str]]] = defaultdict(list)

    # Phase 1: greedily fill each intent's quota with whole components.
    for intent in sorted_intents:
        quota = alloc[intent]
        used = 0
        for g in comps_by_intent[intent]:
            if used + len(g) <= quota:
                selected.append(g)
                used += len(g)
            else:
                unselected_by_intent[intent].append(g)
        selected_count_by_intent[intent] = used

    remaining = target_n - sum(len(g) for g in selected)

    # Phase 2a: fill any remaining deficit prioritizing intents with quota shortfall.
    while remaining > 0:
        shortfall_intents = sorted(
            (
                intent
                for intent in sorted_intents
                if alloc[intent] > selected_count_by_intent[intent] and unselected_by_intent[intent]
            ),
            key=lambda intent: (-(alloc[intent] - selected_count_by_intent[intent]), intent),
        )
        picked = False
        for intent in shortfall_intents:
            fit_idx = next(
                (i for i, g in enumerate(unselected_by_intent[intent]) if len(g) <= remaining),
                None,
            )
            if fit_idx is not None:
                g = unselected_by_intent[intent].pop(fit_idx)
                selected.append(g)
                selected_count_by_intent[intent] += len(g)
                remaining -= len(g)
                picked = True
                break
        if not picked:
            break

    # Phase 2b: fill any leftover deficit from any remaining unselected component that fits.
    if remaining > 0:
        leftover_pool: list[tuple[str, list[str]]] = [
            (intent, g)
            for intent in sorted_intents
            for g in unselected_by_intent[intent]
        ]
        rng.shuffle(leftover_pool)
        kept_leftover: list[tuple[str, list[str]]] = []
        for intent, g in leftover_pool:
            if len(g) <= remaining:
                selected.append(g)
                selected_count_by_intent[intent] += len(g)
                remaining -= len(g)
            else:
                kept_leftover.append((intent, g))

        # Phase 2c: exact swap fallback if remaining > 0 (e.g., remaining == 1 and only size-2 left).
        if remaining > 0 and kept_leftover:
            for _, cand in kept_leftover:
                swap_size = len(cand) - remaining
                if swap_size <= 0:
                    continue
                swap_idx = next((i for i, g in enumerate(selected) if len(g) == swap_size), None)
                if swap_idx is not None:
                    selected.pop(swap_idx)
                    selected.append(cand)
                    remaining = 0
                    break

    selected.sort(key=lambda g: g[0])
    return selected


def _balanced_split_components(
    components: Sequence[Sequence[str]],
    id_to_intent: Mapping[str, str],
    seed: int,
) -> tuple[list[str], list[str], int]:
    """Partition whole connected components into intent-balanced `cal_a` and `cal_b`.

    Preserves every connected component intact, targets exact `N // 2` / `N - N // 2` totals,
    minimizes per-intent imbalance, and is 100% deterministic & row-order invariant.
    """
    canonical_comps = [sorted(str(i) for i in comp) for comp in components]
    canonical_comps.sort(key=lambda g: g[0])
    total_n = sum(len(g) for g in canonical_comps)
    target_a = total_n // 2
    target_b = total_n - target_a

    rng = random.Random(seed)
    cal_a: list[str] = []
    cal_b: list[str] = []
    intent_a: Counter[str] = Counter()
    intent_b: Counter[str] = Counter()

    def _assign(group: Sequence[str], side: str) -> None:
        if side == "a":
            cal_a.extend(group)
            for iid in group:
                intent_a[id_to_intent[iid]] += 1
        else:
            cal_b.extend(group)
            for iid in group:
                intent_b[id_to_intent[iid]] += 1

    multi_groups = [g for g in canonical_comps if len(g) > 1]
    singletons = [g for g in canonical_comps if len(g) == 1]

    # Step 1: place multi-item connected components first (largest first, seeded tie order).
    rng.shuffle(multi_groups)
    multi_groups.sort(key=lambda g: -len(g))
    for g in multi_groups:
        g_counts = Counter(id_to_intent[iid] for iid in g)
        can_a = len(cal_a) + len(g) <= target_a
        can_b = len(cal_b) + len(g) <= target_b

        if can_a and not can_b:
            side = "a"
        elif can_b and not can_a:
            side = "b"
        elif not can_a and not can_b:
            side = "a" if len(cal_a) <= len(cal_b) else "b"
        else:
            delta_a = sum(
                (intent_a[k] + v - intent_b[k]) ** 2 - (intent_a[k] - intent_b[k]) ** 2
                for k, v in g_counts.items()
            )
            delta_b = sum(
                (intent_b[k] + v - intent_a[k]) ** 2 - (intent_b[k] - intent_a[k]) ** 2
                for k, v in g_counts.items()
            )
            if delta_a < delta_b:
                side = "a"
            elif delta_b < delta_a:
                side = "b"
            elif len(cal_a) < len(cal_b):
                side = "a"
            elif len(cal_b) < len(cal_a):
                side = "b"
            else:
                side = "a" if rng.random() < 0.5 else "b"
        _assign(g, side)

    # Step 2: group singletons by intent in canonical order and shuffle within each intent.
    sing_by_intent: dict[str, list[str]] = defaultdict(list)
    for g in singletons:
        iid = g[0]
        sing_by_intent[id_to_intent[iid]].append(iid)
    for intent in sorted(sing_by_intent.keys()):
        sing_by_intent[intent].sort()
        rng.shuffle(sing_by_intent[intent])

    # Step 2a: offset any multi-group intent imbalances and allocate exact pairs per intent.
    leftovers: list[tuple[str, str]] = []
    for intent in sorted(sing_by_intent.keys()):
        bucket = sing_by_intent[intent]
        while bucket and intent_a[intent] != intent_b[intent]:
            need_a = intent_a[intent] < intent_b[intent]
            if need_a and len(cal_a) < target_a:
                _assign([bucket.pop(0)], "a")
            elif (not need_a) and len(cal_b) < target_b:
                _assign([bucket.pop(0)], "b")
            else:
                break

        while len(bucket) >= 2 and len(cal_a) < target_a and len(cal_b) < target_b:
            first, second = bucket.pop(0), bucket.pop(0)
            if rng.random() < 0.5:
                _assign([first], "a")
                _assign([second], "b")
            else:
                _assign([first], "b")
                _assign([second], "a")

        for iid in bucket:
            leftovers.append((intent, iid))

    # Step 2b: distribute odd singleton leftovers to balance both intent counts and exact totals.
    rng.shuffle(leftovers)
    for intent, iid in leftovers:
        can_a = len(cal_a) < target_a
        can_b = len(cal_b) < target_b
        if can_a and not can_b:
            side = "a"
        elif can_b and not can_a:
            side = "b"
        elif intent_a[intent] < intent_b[intent]:
            side = "a"
        elif intent_b[intent] < intent_a[intent]:
            side = "b"
        elif len(cal_a) < len(cal_b):
            side = "a"
        elif len(cal_b) < len(cal_a):
            side = "b"
        else:
            side = "a" if rng.random() < 0.5 else "b"
        _assign([iid], side)

    all_intents = set(intent_a.keys()) | set(intent_b.keys())
    max_imbalance = max((abs(intent_a[k] - intent_b[k]) for k in all_intents), default=0)
    return sorted(cal_a), sorted(cal_b), max_imbalance


def build_leakage_resistant_splits(
    data_dir: Path,
    *,
    master_seed: int = 20261226,
    cal_size: int = 1000,
    test_size: int = 1000,
    primary_locales: Sequence[str] = PRIMARY_LANGUAGE_CODES,
    group_duplicates: bool = True,
    exclusion_policy: str = OPTION3_EXCLUSION_POLICY,
) -> PartitionManifest:
    """Sample parallel IDs from MASSIVE 1.1 `dev` and `test` under approved Option 3 leakage controls.

    Default policy `option3_symmetric_strict`:
    - Strict normalization (`normalize_utterance_strict`: NFKC -> casefold -> strip P*/Cf -> ws)
    - Cross-boundary connected components across all 4 primary locales excluded from BOTH dev & test
    - Whole connected components preserved during both sampling and cal-A/cal-B splitting
    - Intent-balanced cal-A/cal-B allocation subject to whole-component constraints
    - Canonical sorting prior to seeded RNG -> strict row-order invariance
    """
    if exclusion_policy not in {OPTION3_EXCLUSION_POLICY, OPTION1_EXCLUSION_POLICY}:
        raise ValueError(f"Unsupported exclusion_policy: {exclusion_policy!r}")

    locales = tuple(primary_locales)
    rows_by_locale = _load_aligned_primary_rows(Path(data_dir), locales)
    ref_map = rows_by_locale[locales[0]]
    id_to_intent = {iid: row["intent"] for iid, row in ref_map.items()}

    train_ids = {iid for iid, r in ref_map.items() if r["partition"] == "train"}
    raw_dev_ids = {iid for iid, r in ref_map.items() if r["partition"] == "dev"}
    raw_test_ids = {iid for iid, r in ref_map.items() if r["partition"] == "test"}

    normalizer = (
        normalize_utterance_strict
        if exclusion_policy == OPTION3_EXCLUSION_POLICY
        else normalize_utterance
    )

    if exclusion_policy == OPTION3_EXCLUSION_POLICY:
        opt3 = compute_option3_exclusions(
            rows_by_locale, primary_locales=locales, normalizer=normalize_utterance_strict
        )
        excl_dev_ids = opt3.excluded_dev_ids
        excl_test_ids = opt3.excluded_test_ids
        rem_dev_ids = opt3.remaining_dev_ids
        rem_test_ids = opt3.remaining_test_ids
        cross_count = len(opt3.cross_boundary_components)
    else:
        excl_dev_ids = ()
        excl_test_ids = ()
        rem_dev_ids = tuple(sorted(raw_dev_ids))
        rem_test_ids = tuple(sorted(raw_test_ids))
        cross_count = 0

    cal_seed = master_seed
    test_seed = master_seed + 1
    cal_split_seed = master_seed + 2

    if group_duplicates:
        dev_components = _connected_duplicate_groups(
            rows_by_locale, rem_dev_ids, normalizer=normalizer
        )
        test_components = _connected_duplicate_groups(
            rows_by_locale, rem_test_ids, normalizer=normalizer
        )
        cal_components = _stratified_sample_components(
            dev_components, id_to_intent, cal_size, cal_seed
        )
        test_selected_components = _stratified_sample_components(
            test_components, id_to_intent, test_size, test_seed
        )
        cal_ids = sorted(iid for g in cal_components for iid in g)
        test_ids = sorted(iid for g in test_selected_components for iid in g)
        multi_groups_cal = sum(1 for g in cal_components if len(g) > 1)
        multi_groups_test = sum(1 for g in test_selected_components if len(g) > 1)
        cal_a, cal_b, max_imbalance = _balanced_split_components(
            cal_components, id_to_intent, cal_split_seed
        )
        whole_preserved = True
    else:
        dev_rows = [ref_map[iid] for iid in rem_dev_ids]
        test_rows = [ref_map[iid] for iid in rem_test_ids]
        cal_ids = _stratified_sample_ids(dev_rows, cal_size, cal_seed)
        test_ids = _stratified_sample_ids(test_rows, test_size, test_seed)
        multi_groups_cal = 0
        multi_groups_test = 0
        singleton_comps = [[iid] for iid in cal_ids]
        cal_a, cal_b, max_imbalance = _balanced_split_components(
            singleton_comps, id_to_intent, cal_split_seed
        )
        whole_preserved = False

    cal_a_set, cal_b_set, test_set = set(cal_a), set(cal_b), set(test_ids)
    assert cal_a_set.isdisjoint(cal_b_set), "cal_a and cal_b must be disjoint."
    assert cal_a_set.isdisjoint(test_set), "cal_a and test must be disjoint."
    assert cal_b_set.isdisjoint(test_set), "cal_b and test must be disjoint."
    assert train_ids.isdisjoint(cal_a_set | cal_b_set | test_set), "train must be disjoint from cal/test."

    norm_verified = False
    if exclusion_policy == OPTION3_EXCLUSION_POLICY and group_duplicates:
        # Verify zero strict-normalized overlap across all 3 partitions AND no split components.
        for loc in locales:
            lm = rows_by_locale[loc]
            na = {normalize_utterance_strict(lm[i]["utt"]) for i in cal_a}
            nb = {normalize_utterance_strict(lm[i]["utt"]) for i in cal_b}
            nt = {normalize_utterance_strict(lm[i]["utt"]) for i in test_ids}
            assert na.isdisjoint(nb), f"Strict-normalized cal_a/cal_b overlap in {loc}."
            assert na.isdisjoint(nt), f"Strict-normalized cal_a/test overlap in {loc}."
            assert nb.isdisjoint(nt), f"Strict-normalized cal_b/test overlap in {loc}."

        all_dt_components = _connected_duplicate_groups(
            rows_by_locale, sorted(raw_dev_ids | raw_test_ids), normalizer=normalize_utterance_strict
        )
        for comp in all_dt_components:
            cset = set(comp)
            in_a = not cset.isdisjoint(cal_a_set)
            in_b = not cset.isdisjoint(cal_b_set)
            in_t = not cset.isdisjoint(test_set)
            assert (in_a + in_b + in_t) <= 1, f"Connected component {comp} split across partitions."
            if in_a:
                assert cset.issubset(cal_a_set), f"Connected component {comp} partially sampled in cal_a."
            elif in_b:
                assert cset.issubset(cal_b_set), f"Connected component {comp} partially sampled in cal_b."
            elif in_t:
                assert cset.issubset(test_set), f"Connected component {comp} partially sampled in test."
        norm_verified = True

    cal_a_sorted = tuple(sorted(cal_a))
    cal_b_sorted = tuple(sorted(cal_b))
    test_sorted = tuple(sorted(test_ids))

    coverage = {
        "raw_train": _split_intent_coverage_summary({id_to_intent[i] for i in train_ids}),
        "raw_dev": _split_intent_coverage_summary({id_to_intent[i] for i in raw_dev_ids}),
        "raw_test": _split_intent_coverage_summary({id_to_intent[i] for i in raw_test_ids}),
        "remaining_dev": _split_intent_coverage_summary({id_to_intent[i] for i in rem_dev_ids}),
        "remaining_test": _split_intent_coverage_summary({id_to_intent[i] for i in rem_test_ids}),
        "cal_a": _split_intent_coverage_summary({id_to_intent[i] for i in cal_a_sorted}),
        "cal_b": _split_intent_coverage_summary({id_to_intent[i] for i in cal_b_sorted}),
        "test": _split_intent_coverage_summary({id_to_intent[i] for i in test_sorted}),
    }

    return PartitionManifest(
        master_seed=master_seed,
        cal_seed=cal_seed,
        test_seed=test_seed,
        cal_split_seed=cal_split_seed,
        group_duplicates=group_duplicates,
        primary_locales=locales,
        cal_a_ids=cal_a_sorted,
        cal_b_ids=cal_b_sorted,
        test_ids=test_sorted,
        hashes={
            "cal_a": _hash_id_list(cal_a_sorted),
            "cal_b": _hash_id_list(cal_b_sorted),
            "test": _hash_id_list(test_sorted),
            "excluded_dev": _hash_id_list(excl_dev_ids),
            "excluded_test": _hash_id_list(excl_test_ids),
            "remaining_dev": _hash_id_list(rem_dev_ids),
            "remaining_test": _hash_id_list(rem_test_ids),
        },
        disjoint_verified=True,
        duplicate_groups_in_cal=multi_groups_cal,
        exclusion_policy=exclusion_policy,
        normalizer_name=getattr(normalizer, "__name__", "custom_normalizer"),
        excluded_dev_ids=excl_dev_ids,
        excluded_test_ids=excl_test_ids,
        cross_boundary_component_count=cross_count,
        remaining_dev_count=len(rem_dev_ids),
        remaining_test_count=len(rem_test_ids),
        duplicate_groups_in_test=multi_groups_test,
        normalized_overlap_verified=norm_verified,
        whole_components_preserved=whole_preserved,
        taxonomy_intent_count=len(EXPECTED_INTENT_SET),
        observed_split_intent_coverage=coverage,
        cal_ab_max_intent_imbalance=max_imbalance,
    )


def build_option3_manifest_bundle(
    data_dir: Path,
    *,
    master_seed: int = 20261226,
    primary_locales: Sequence[str] = PRIMARY_LANGUAGE_CODES,
) -> dict[str, Any]:
    """Generate the canonical utterance-free Option 3 manifest bundle for both 1000+1000 and 500+500 tiers."""
    locales = tuple(primary_locales)
    rows_by_locale = _load_aligned_primary_rows(Path(data_dir), locales)
    opt3 = compute_option3_exclusions(
        rows_by_locale, primary_locales=locales, normalizer=normalize_utterance_strict
    )
    clean_train = get_clean_train_ids(Path(data_dir), primary_locales=locales)
    tier_1000 = build_leakage_resistant_splits(
        Path(data_dir),
        master_seed=master_seed,
        cal_size=1000,
        test_size=1000,
        primary_locales=locales,
        group_duplicates=True,
        exclusion_policy=OPTION3_EXCLUSION_POLICY,
    )
    tier_500 = build_leakage_resistant_splits(
        Path(data_dir),
        master_seed=master_seed,
        cal_size=500,
        test_size=500,
        primary_locales=locales,
        group_duplicates=True,
        exclusion_policy=OPTION3_EXCLUSION_POLICY,
    )

    core = {
        "schema_version": "1.0",
        "dataset_version": "1.1",
        "utterance_free": True,
        "exclusion_policy": OPTION3_EXCLUSION_POLICY,
        "normalizer": "normalize_utterance_strict",
        "master_seed": master_seed,
        "primary_locales": list(locales),
        "taxonomy_intent_count": len(EXPECTED_INTENT_SET),
        "option3_exclusions": opt3.to_dict(include_ids=True),
        "clean_train_pool": clean_train.to_dict(include_ids=False),
        "tiers": {
            "target_1000_1000": tier_1000.to_dict(include_ids=True),
            "minimum_500_500": tier_500.to_dict(include_ids=True),
        },
    }
    bundle = dict(core)
    bundle["manifest_sha256"] = _canonical_sha256(core)
    return bundle


INTENT_60_QUESTION_ID = "intent"
INTENT_60_INSTRUCTIONS = (
    "Classify the user utterance into the single best matching assistant intent."
)
CANDIDATE_PLAN_STATUS = "CANDIDATE_UNAPPROVED"
CANDIDATE_MIN_CAL_B_LABEL = "CANDIDATE_UNAPPROVED_PENDING_OWNER_REVIEW"


def _compute_default_60_intent_prompt_hashes() -> dict[str, str]:
    """Compute canonical 60-intent prompt & request hashes (both bundle & prism_client conventions)."""
    from conformaindic.data.taxonomy import TAXONOMY_ID_INTENTS_60, get_taxonomy_criteria
    from conformaindic.prism_client import compute_request_hashes

    criteria = get_taxonomy_criteria(TAXONOMY_ID_INTENTS_60)
    prompt_spec = {
        "question_id": INTENT_60_QUESTION_ID,
        "instructions": INTENT_60_INSTRUCTIONS,
        "criteria": criteria,
    }
    prism_hashes = compute_request_hashes(
        model="sarvam-prism",
        question_id=INTENT_60_QUESTION_ID,
        instructions=INTENT_60_INSTRUCTIONS,
        criteria=criteria,
        option_order=MASSIVE_60_INTENTS,
    )
    return {
        "prompt_spec_sha256": _canonical_sha256(prompt_spec),
        "prism_client_prompt_sha256": prism_hashes.prompt_sha256,
        "prism_client_taxonomy_criteria_sha256": prism_hashes.taxonomy_criteria_sha256,
        "prism_client_option_order_sha256": prism_hashes.option_order_sha256,
        "prism_client_request_contract_sha256": prism_hashes.request_contract_sha256,
    }


def _compute_default_protocol_manifest_sha256(prompt_sha256: str) -> str:
    from conformaindic.data.taxonomy import TAXONOMY_ID_INTENTS_60, get_taxonomy_sha256
    from conformaindic.governance import build_frozen_p0_protocol_manifest, sha256_canonical

    manifest = build_frozen_p0_protocol_manifest(
        prompt_sha256=prompt_sha256,
        taxonomy_sha256=get_taxonomy_sha256(TAXONOMY_ID_INTENTS_60),
        dataset_version="1.1",
        calibration_version="candidate-unapproved-p0-v0",
    )
    return sha256_canonical(manifest.to_dict())


def _build_candidate_plan_components(
    data_dir: Path,
    *,
    prompt_sha256: str | None = None,
    protocol_manifest_sha256: str | None = None,
    master_seed: int = 20261226,
    primary_locales: Sequence[str] = PRIMARY_LANGUAGE_CODES,
    min_cal_b_accepted: int = 363,
    min_test_accepted: int = 750,
    option3_manifest_path: Path | None = None,
) -> tuple[Any, dict[str, Any]]:
    """Build candidate unapproved FrozenP0Plan and utterance-free statistics from Option 3 1000+1000."""
    from conformaindic.data.taxonomy import TAXONOMY_ID_INTENTS_60, get_taxonomy_sha256
    from conformaindic.science.p0_evidence import FrozenP0Plan, ParallelItem

    locales = tuple(primary_locales)
    prompt_hashes = _compute_default_60_intent_prompt_hashes()
    resolved_prompt_sha = prompt_sha256 or prompt_hashes["prompt_spec_sha256"]
    resolved_protocol_sha = protocol_manifest_sha256 or _compute_default_protocol_manifest_sha256(
        resolved_prompt_sha
    )

    rows_by_locale = _load_aligned_primary_rows(Path(data_dir), locales)
    ref_map = rows_by_locale[locales[0]]
    id_to_intent = {iid: row["intent"] for iid, row in ref_map.items()}

    tier = build_leakage_resistant_splits(
        Path(data_dir),
        master_seed=master_seed,
        cal_size=1000,
        test_size=1000,
        primary_locales=locales,
        group_duplicates=True,
        exclusion_policy=OPTION3_EXCLUSION_POLICY,
    )

    option3_manifest_sha256: str | None = None
    if option3_manifest_path is not None:
        mdata = json.loads(Path(option3_manifest_path).read_text(encoding="utf-8"))
        option3_manifest_sha256 = mdata.get("manifest_sha256")
        expected_ids = mdata["tiers"]["target_1000_1000"]["ids"]
        for part, actual_tuple in (
            ("cal_a", tier.cal_a_ids),
            ("cal_b", tier.cal_b_ids),
            ("test", tier.test_ids),
        ):
            if list(actual_tuple) != list(expected_ids[part]):
                raise ValueError(
                    f"Option 3 manifest ID mismatch for partition {part!r}: "
                    "candidate FrozenP0Plan must match finalized target_1000_1000 IDs."
                )

    combined_ids = sorted(set(tier.cal_a_ids) | set(tier.cal_b_ids) | set(tier.test_ids))
    combined_groups = _connected_duplicate_groups(
        rows_by_locale, combined_ids, normalizer=normalize_utterance_strict
    )
    id_to_group: dict[str, str] = {}
    for comp in combined_groups:
        canonical_rep = min(comp, key=lambda x: (int(x), x))
        gid = f"grp-{canonical_rep}"
        for iid in comp:
            id_to_group[iid] = gid

    def _to_items(ids: Sequence[str]) -> tuple[ParallelItem, ...]:
        items: list[ParallelItem] = []
        for iid in sorted(ids):
            if not re.fullmatch(r"0|[1-9][0-9]*", iid):
                raise ValueError(f"Non-canonical MASSIVE parallel ID: {iid!r}")
            label = id_to_intent[iid]
            if label not in EXPECTED_INTENT_SET:
                raise ValueError(f"Unknown MASSIVE intent label {label!r} for ID {iid!r}")
            items.append(
                ParallelItem(
                    record_id=iid,
                    gold_label=label,
                    duplicate_group=id_to_group[iid],
                )
            )
        return tuple(items)

    cal_a_items = _to_items(tier.cal_a_ids)
    cal_b_items = _to_items(tier.cal_b_ids)
    test_items = _to_items(tier.test_ids)

    plan = FrozenP0Plan(
        prompt_sha256=resolved_prompt_sha,
        protocol_manifest_sha256=resolved_protocol_sha,
        cal_a=cal_a_items,
        cal_b=cal_b_items,
        test=test_items,
        min_cal_b_accepted=min_cal_b_accepted,
        min_test_accepted=min_test_accepted,
        dataset_version="1.1",
        model_id="sarvam-prism",
    )
    plan.validate()

    def _partition_stats(items: Sequence[ParallelItem]) -> dict[str, Any]:
        grp_sizes = Counter(it.duplicate_group for it in items)
        size_dist = Counter(grp_sizes.values())
        intents = {it.gold_label for it in items}
        missing_intents = sorted(EXPECTED_INTENT_SET - intents)
        return {
            "count": len(items),
            "unique_ids": len({it.record_id for it in items}),
            "duplicate_group_count": len(grp_sizes),
            "singleton_group_count": size_dist.get(1, 0),
            "multi_item_group_count": sum(c for sz, c in size_dist.items() if sz > 1),
            "group_size_distribution": {str(k): v for k, v in sorted(size_dist.items())},
            "observed_intent_count": len(intents),
            "taxonomy_intent_count": len(EXPECTED_INTENT_SET),
            "missing_intents_vs_taxonomy": missing_intents,
            "ids_sha256": _hash_id_list([it.record_id for it in items]),
        }

    partition_stats = {
        "cal_a": _partition_stats(cal_a_items),
        "cal_b": _partition_stats(cal_b_items),
        "test": _partition_stats(test_items),
    }
    stats = {
        "prompt_hashes": prompt_hashes,
        "taxonomy_id": TAXONOMY_ID_INTENTS_60,
        "taxonomy_sha256": get_taxonomy_sha256(TAXONOMY_ID_INTENTS_60),
        "option3_manifest_sha256": option3_manifest_sha256,
        "exclusion_policy": OPTION3_EXCLUSION_POLICY,
        "normalizer": "normalize_utterance_strict",
        "master_seed": master_seed,
        "cal_seed": tier.cal_seed,
        "test_seed": tier.test_seed,
        "cal_split_seed": tier.cal_split_seed,
        "primary_locales": list(locales),
        "cross_boundary_components_excluded": tier.cross_boundary_component_count,
        "excluded_dev_count": len(tier.excluded_dev_ids),
        "excluded_test_count": len(tier.excluded_test_ids),
        "remaining_dev_count": tier.remaining_dev_count,
        "remaining_test_count": tier.remaining_test_count,
        "cal_ab_max_intent_imbalance": tier.cal_ab_max_intent_imbalance,
        "total_combined_items": len(combined_ids),
        "total_combined_groups": len(combined_groups),
        "total_combined_multi_item_groups": sum(1 for g in combined_groups if len(g) > 1),
        "cross_partition_groups": 0,
        "partitions": partition_stats,
        "observed_split_intent_coverage": tier.observed_split_intent_coverage or {},
    }
    return plan, stats


def build_candidate_frozen_p0_plan(
    data_dir: Path,
    *,
    prompt_sha256: str | None = None,
    protocol_manifest_sha256: str | None = None,
    master_seed: int = 20261226,
    primary_locales: Sequence[str] = PRIMARY_LANGUAGE_CODES,
    min_cal_b_accepted: int = 363,
    min_test_accepted: int = 750,
    option3_manifest_path: Path | None = None,
) -> Any:
    """Build a candidate UNAPPROVED FrozenP0Plan from Option 3 1000+1000 MASSIVE 1.1 partitions.

    Note: Does NOT activate empirical certification. `p0_evidence.APPROVED_PLAN_SHA256`
    remains `None` until explicit owner review and release pinning.
    """
    plan, _ = _build_candidate_plan_components(
        data_dir,
        prompt_sha256=prompt_sha256,
        protocol_manifest_sha256=protocol_manifest_sha256,
        master_seed=master_seed,
        primary_locales=primary_locales,
        min_cal_b_accepted=min_cal_b_accepted,
        min_test_accepted=min_test_accepted,
        option3_manifest_path=option3_manifest_path,
    )
    return plan


def build_candidate_frozen_p0_plan_artifact(
    data_dir: Path,
    *,
    prompt_sha256: str | None = None,
    protocol_manifest_sha256: str | None = None,
    master_seed: int = 20261226,
    primary_locales: Sequence[str] = PRIMARY_LANGUAGE_CODES,
    min_cal_b_accepted: int = 363,
    min_test_accepted: int = 750,
    option3_manifest_path: Path | None = None,
) -> dict[str, Any]:
    """Return an utterance-free JSON-serializable summary artifact for the candidate FrozenP0Plan."""
    from dataclasses import asdict
    from conformaindic.science import p0_evidence

    plan, stats = _build_candidate_plan_components(
        data_dir,
        prompt_sha256=prompt_sha256,
        protocol_manifest_sha256=protocol_manifest_sha256,
        master_seed=master_seed,
        primary_locales=primary_locales,
        min_cal_b_accepted=min_cal_b_accepted,
        min_test_accepted=min_test_accepted,
        option3_manifest_path=option3_manifest_path,
    )
    return {
        "schema_version": "candidate-frozen-p0-plan-v1",
        "status": CANDIDATE_PLAN_STATUS,
        "approval_state": CANDIDATE_MIN_CAL_B_LABEL,
        "utterance_free": True,
        "approved_plan_sha256": p0_evidence.APPROVED_PLAN_SHA256,
        "empirical_certification_enabled": False,
        "candidate_plan_digest": plan.digest(),
        "dataset_version": plan.dataset_version,
        "model_id": plan.model_id,
        "prompt_sha256": plan.prompt_sha256,
        "protocol_manifest_sha256": plan.protocol_manifest_sha256,
        "proposed_sample_policy": {
            "status": CANDIDATE_MIN_CAL_B_LABEL,
            "min_cal_b_accepted": plan.min_cal_b_accepted,
            "min_cal_b_accepted_indic_only_alternative": 353,
            "min_test_accepted": plan.min_test_accepted,
            "note": (
                "363 covers both 3-Indic (delta=0.05/3) and 4-lang joint (delta=0.0125) "
                "planning power >= 0.80 at true risk 0.02; 353 is the 3-Indic-only alternative. "
                "Neither value is owner-approved."
            ),
        },
        "trust_model_note": (
            "Unsigned local SHA-256 hashes establish internal consistency only and do not "
            "authenticate origin. APPROVED_PLAN_SHA256 remains None pending owner review."
        ),
        "statistics": stats,
        "plan_items": {
            "cal_a": [asdict(it) for it in plan.cal_a],
            "cal_b": [asdict(it) for it in plan.cal_b],
            "test": [asdict(it) for it in plan.test],
        },
    }
