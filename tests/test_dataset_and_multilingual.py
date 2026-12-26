"""Deterministic offline tests for taxonomy, 11-language registry, and MASSIVE 1.1 audits."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from conformaindic.data import (
    APP_LANGUAGES,
    EXPLORATORY_LANGUAGE_CODES,
    INTENT_TO_SCENARIO,
    MASSIVE_18_SCENARIO_CRITERIA,
    MASSIVE_60_INTENTS,
    PRIMARY_LANGUAGE_CODES,
    TAXONOMY_ID_INTENTS_60,
    TAXONOMY_ID_SCENARIOS_18,
    build_leakage_resistant_splits,
    get_taxonomy_sha256,
    resolve_language,
    sarvam_locale_for,
    verify_massive_directory,
)


def test_taxonomy_exact_60_intents_and_18_scenarios():
    assert len(MASSIVE_60_INTENTS) == 60
    assert len(set(MASSIVE_60_INTENTS)) == 60
    assert len(MASSIVE_18_SCENARIO_CRITERIA) == 18
    assert set(INTENT_TO_SCENARIO.values()) == set(MASSIVE_18_SCENARIO_CRITERIA.keys())
    assert get_taxonomy_sha256(TAXONOMY_ID_INTENTS_60) != get_taxonomy_sha256(TAXONOMY_ID_SCENARIOS_18)


def test_eleven_language_registry_and_odia_mapping():
    assert len(APP_LANGUAGES) == 11
    assert PRIMARY_LANGUAGE_CODES == ("kn-IN", "ta-IN", "hi-IN", "en-US")
    assert len(EXPLORATORY_LANGUAGE_CODES) == 7

    # Missing MASSIVE languages explicitly flagged
    for code in ("mr-IN", "gu-IN", "pa-IN", "od-IN"):
        spec = resolve_language(code)
        assert spec.tier == "exploratory_application"
        assert spec.in_massive_1_1 is False

    # Bengali locale caveat flagged
    bn = resolve_language("bn-IN")
    assert bn.in_massive_1_1 is True and bn.massive_locale == "bn-BD"

    # Odia od-IN vs or-IN split across Sarvam services
    assert sarvam_locale_for("od-IN", "stt_rest") == "od-IN"
    assert sarvam_locale_for("od-IN", "tts") == "od-IN"
    assert sarvam_locale_for("od-IN", "translate") == "od-IN"
    assert sarvam_locale_for("od-IN", "doc_ai") == "od-IN"
    assert sarvam_locale_for("od-IN", "stt_realtime") == "or-IN"
    assert sarvam_locale_for("od-IN", "dictate") == "or-IN"
    assert sarvam_locale_for("od-IN", "dubbing") == "or-IN"
    assert sarvam_locale_for("od-IN", "doc_translate") == "or-IN"

    # Unsupported language defaults safely
    unk = resolve_language("fr-FR")
    assert unk.tier == "unsupported"
    with pytest.raises(ValueError):
        sarvam_locale_for("fr-FR", "tts")


def test_massive_verifier_and_leakage_resistant_splits_on_mini_fixture(tmp_path: Path):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (tmp_path / "LICENSE").write_text("Creative Commons Attribution 4.0 International", encoding="utf-8")

    # Build minimal parallel JSONL covering all 60 intents in dev and test + duplicate pair.
    for loc in ("en-US", "kn-IN", "ta-IN", "hi-IN", "te-IN", "ml-IN", "bn-BD"):
        lines = []
        for idx, intent in enumerate(MASSIVE_60_INTENTS):
            scen = INTENT_TO_SCENARIO[intent]
            # Train, dev, test entries
            for part, base_id in (("train", 1000), ("dev", 2000), ("test", 3000)):
                utt = f"{loc} utter {intent} {part}"
                if part == "dev" and idx == 1:
                    # Force duplicate normalized utterance with idx==0 in dev
                    utt = f"{loc} utter {MASSIVE_60_INTENTS[0]} dev".upper()
                lines.append(
                    json.dumps(
                        {
                            "id": str(base_id + idx),
                            "locale": loc,
                            "partition": part,
                            "scenario": scen,
                            "intent": intent,
                            "utt": utt,
                        }
                    )
                )
        (data_dir / f"{loc}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")

    report = verify_massive_directory(tmp_path)
    assert report.license_present is True
    assert report.license_is_cc_by_4 is True
    assert report.intents_match_exact_60 is True
    assert report.scenarios_match_exact_18 is True
    assert report.parallel_ids_aligned is True
    assert report.label_consistency_ok is True
    assert report.splits_id_disjoint is True
    assert report.duplicate_counts["en-US"]["dev"] == 1
    assert report.app_language_availability["mr-IN"]["present_in_archive"] is False
    assert report.app_language_availability["bn-IN"]["present_in_archive"] is True

    manifest = build_leakage_resistant_splits(tmp_path, cal_size=60, test_size=40, group_duplicates=True)
    assert manifest.disjoint_verified is True
    assert manifest.duplicate_groups_in_cal >= 1
    # Duplicate pair (2000, 2001) MUST land in the same calibration half!
    in_a = ("2000" in manifest.cal_a_ids) and ("2001" in manifest.cal_a_ids)
    in_b = ("2000" in manifest.cal_b_ids) and ("2001" in manifest.cal_b_ids)
    assert in_a or in_b
