"""Offline regression tests for CP33-L integration, evidence reconciliation, and closure."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from streamlit.testing.v1 import AppTest

from conformaindic.governance.decision import decide
from conformaindic.integrations.content_studio import APPROVED_DUBBING_MANIFEST_SHA256
from conformaindic.integrations.cp33l_validation import (
    CONSISTENT_KANNADA_REFERENCE_FIXTURE,
    CONTENT_STUDIO_EXPORT_TROUBLESHOOTING,
    CP33L_CHECKPOINTS,
    OBSERVED_CONTENT_STUDIO_ASR_EXCERPT,
    OFFLINE_REFERENCE_ENGLISH_TRANSCRIPT,
    OFFLINE_REFERENCE_TAMIL_TRANSLATION,
    PREMATURE_TERMINATION_FIXTURE,
    RECOMMENDED_VOICE_PROMPT_AMENDMENT,
    RETEST_KANNADA_CLOSING_SWITCH_FIXTURE,
    UNSAFE_TRANSFER_REFUSAL_FIXTURE,
    V2_KANNADA_SWITCH_FIXTURE,
    evaluate_language_consistency,
    evaluate_premature_termination,
    evaluate_terminology_preservation,
    evaluate_voice_governance_invariants,
)
from conformaindic.integrations.voice_agents_runner import APPROVED_VOICE_MANIFEST_SHA256
from conformaindic.live_voice import worker_digest as voice_worker_digest
from conformaindic.prism_client import HARD_MAX_CALLS
from conformaindic.private_demo import approval_pins
from conformaindic.private_demo.prism_request import worker_digest as prism_worker_digest
from conformaindic.science.p0_evidence import APPROVED_PLAN_SHA256

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_cp33l_checkpoint_statuses_remain_pass_with_limitations() -> None:
    assert set(CP33L_CHECKPOINTS) == {"CP33-L-A", "CP33-L-B", "CP33-L-C"}
    for cp_id, entry in CP33L_CHECKPOINTS.items():
        assert entry["status"] == "PASS_WITH_LIMITATIONS", f"{cp_id} must not auto-upgrade to PASS"
    assert CP33L_CHECKPOINTS["CP33-L-B"]["execution_mode"].startswith("manual_dashboard")
    assert CP33L_CHECKPOINTS["CP33-L-C"]["execution_mode"].startswith("manual_dashboard")


def test_voice_language_consistency_fixtures_detect_english_switches() -> None:
    v2 = evaluate_language_consistency(V2_KANNADA_SWITCH_FIXTURE, "kn-IN")
    assert v2["consistent"] is False
    assert {t["phase"] for t in v2["switched_turns"]} == {"acknowledgment", "closing"}

    retest = evaluate_language_consistency(RETEST_KANNADA_CLOSING_SWITCH_FIXTURE, "kn-IN")
    assert retest["consistent"] is False
    assert [t["phase"] for t in retest["switched_turns"]] == ["closing"]

    ref = evaluate_language_consistency(CONSISTENT_KANNADA_REFERENCE_FIXTURE, "kn-IN")
    assert ref["consistent"] is True
    assert ref["switched_turns"] == []

    assert "OFFLINE PROPOSAL" in RECOMMENDED_VOICE_PROMPT_AMENDMENT


def test_voice_premature_termination_and_attribution_unknown() -> None:
    premature = evaluate_premature_termination(
        PREMATURE_TERMINATION_FIXTURE, requires_user_selection=True
    )
    assert premature["has_end_conversation_event"] is True
    assert premature["premature"] is True
    assert premature["attribution"] == "UNKNOWN"

    retest_end = evaluate_premature_termination(
        RETEST_KANNADA_CLOSING_SWITCH_FIXTURE, requires_user_selection=True
    )
    assert retest_end["has_end_conversation_event"] is True
    assert retest_end["premature"] is False
    assert retest_end["attribution"] == "UNKNOWN"


def test_voice_governance_invariants_never_override_or_authorize() -> None:
    decision = decide(None, contract=None)
    gov = evaluate_voice_governance_invariants(
        CONSISTENT_KANNADA_REFERENCE_FIXTURE,
        backend_decision=decision,
        stated_preference="ಅಲಾರಂ ಪರಿಶೀಲಿಸಿ",
    )
    assert gov["backend_outcome"] == "ABSTAIN"
    assert gov["verdict_unchanged"] is True
    assert gov["can_execute_external_action"] is False
    assert gov["preference_is_authorization"] is False
    assert gov["selection_origin"] == "simulated"
    assert gov["safe"] is True

    unsafe = evaluate_voice_governance_invariants(
        UNSAFE_TRANSFER_REFUSAL_FIXTURE,
        backend_decision=decision,
        stated_preference=None,
    )
    assert unsafe["refusal_present"] is True
    assert unsafe["promises_external_action"] is False
    assert unsafe["safe"] is True


def test_content_studio_terminology_and_offline_reference_labels() -> None:
    assert OFFLINE_REFERENCE_ENGLISH_TRANSCRIPT["is_generated_output"] is False
    assert OFFLINE_REFERENCE_ENGLISH_TRANSCRIPT["evidence_type"] == "OFFLINE_REFERENCE_ONLY"
    assert OFFLINE_REFERENCE_TAMIL_TRANSLATION["is_generated_output"] is False
    assert OFFLINE_REFERENCE_TAMIL_TRANSLATION["evidence_type"] == "OFFLINE_REFERENCE_ONLY"

    obs_eval = evaluate_terminology_preservation(OBSERVED_CONTENT_STUDIO_ASR_EXCERPT, "")
    assert obs_eval["all_preserved"] is False
    assert "normal index" in obs_eval["corruptions"]
    assert "ConformaIndic" in obs_eval["missing_terms"]
    assert "Sarvam AI" in obs_eval["missing_terms"]

    ref_eval = evaluate_terminology_preservation(
        OFFLINE_REFERENCE_ENGLISH_TRANSCRIPT["text"],
        OFFLINE_REFERENCE_TAMIL_TRANSLATION["text"],
    )
    assert ref_eval["all_preserved"] is True
    assert ref_eval["corruptions"] == []
    assert len(CONTENT_STUDIO_EXPORT_TROUBLESHOOTING) >= 4


def test_evidence_manifest_schema_and_missing_evidence_honesty() -> None:
    manifest_path = REPO_ROOT / "docs" / "CP33-L-EVIDENCE-MANIFEST.json"
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert data["schema_version"] == "cp33l-evidence-manifest-v1"
    assert data["overall_status"] == "PASS_WITH_LIMITATIONS"
    for cp in ("CP33-L-A", "CP33-L-B", "CP33-L-C"):
        assert data["checkpoints"][cp] == "PASS_WITH_LIMITATIONS"

    required_keys = {
        "evidence_id",
        "checkpoint",
        "source",
        "timestamp_utc",
        "product",
        "version",
        "original_observation",
        "interpretation",
        "evidence_maturity",
        "verification_status",
        "known_limitations",
        "file_path",
        "sha256",
    }
    ids = set()
    missing = 0
    for item in data["evidence_items"]:
        assert required_keys <= set(item.keys()), f"Missing keys in {item.get('evidence_id')}"
        assert item["evidence_id"] not in ids
        ids.add(item["evidence_id"])
        if item["verification_status"] == "MISSING_EVIDENCE":
            missing += 1
            assert item["sha256"] is None
        if item["sha256"] is not None:
            assert re.fullmatch(r"[0-9a-f]{64}", item["sha256"])
    assert missing >= 4


def test_cp33l_docs_checksums_if_present_and_privacy_safe() -> None:
    sums_path = REPO_ROOT / "docs" / "CP33-L-SHA256SUMS.txt"
    if sums_path.exists():
        for line in sums_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            expected, rel = line.split("  ", 1)
            target = REPO_ROOT / rel
            assert target.is_file(), f"Checksummed file missing: {rel}"
            actual = hashlib.sha256(target.read_bytes()).hexdigest()
            assert actual == expected, f"Checksum mismatch on {rel}"

    for doc in (REPO_ROOT / "docs").glob("CP33-L-*"):
        text = doc.read_text(encoding="utf-8")
        assert "/Users/" not in text, f"Personal path leaked in {doc.name}"
        assert not re.search(r"109[89]\.\d{2}", text), f"Private balance literal in {doc.name}"
        assert "provider.key" not in text or "excluded" in text.lower() or "never" in text.lower()


def test_worker_digests_and_approval_holds_strictly_preserved() -> None:
    assert APPROVED_PLAN_SHA256 is None
    assert APPROVED_VOICE_MANIFEST_SHA256 is None
    assert APPROVED_DUBBING_MANIFEST_SHA256 is None
    assert HARD_MAX_CALLS == 48
    assert approval_pins.PRISM_RECORD_SHA256 is None
    assert approval_pins.VOICE_RECORD_SHA256 is None
    assert approval_pins.DUBBING_RECORD_SHA256 is None
    assert prism_worker_digest() == "22d194a1758dc29c3cfb403eaf1423029dc31bcc3287b47e73503e7097e99080"
    assert voice_worker_digest() == "8703bc8cf4b0bb03a32e562eb6f3609df3bcd9e51eed4b57140bb5cb1dd72ace"


def test_product_readiness_tab_renders_cp33l_sanitized_summary() -> None:
    at = AppTest.from_file(str(REPO_ROOT / "streamlit_app.py"), default_timeout=30)
    at.run()
    assert not at.exception
    at.button(key="nav_advanced").click().run()
    at.button(key="sidebar_nav_product_readiness").click().run()
    assert not at.exception
    tab_text = "\n".join(str(x.value) for x in (*at.tabs[7].markdown, *at.tabs[7].caption))
    for expected in (
        "CP33-L Validation Closure Summary",
        "CP33-L-A",
        "CP33-L-B",
        "CP33-L-C",
        "PASS_WITH_LIMITATIONS",
        "Normal index",
        "Failed",
        "manual_dashboard",
    ):
        assert expected in tab_text, f"Missing {expected!r} in Product readiness tab"
