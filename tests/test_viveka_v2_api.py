"""Offline verification suite for Viveka AI V2 API, scientific integrity, and security boundaries."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from conformaindic import HARD_MAX_CALLS
from conformaindic.data.app_examples import get_curated_fixture_examples
from conformaindic.live_dubbing_15s import worker_digest_15s
from conformaindic.live_voice import worker_digest as voice_worker_digest
from conformaindic.private_demo.prism_request import worker_digest as prism_worker_digest
from conformaindic.content_studio_runner import worker_digest as cs_worker_digest
from conformaindic.science import p0_evidence
from conformaindic.web_adapter import dispatch_api

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_v2_capabilities_and_holds_intact() -> None:
    status, data = dispatch_api("GET", "/api/v2/capabilities")
    assert status == 200
    assert data["product_name"] == "Viveka AI"
    assert data["live_sarvam_enabled"] is False
    assert data["external_actions_enabled"] is False
    assert data["empirical_runs_attached"] is False
    assert data["scientific_certification"] is False
    assert data["holds"]["APPROVED_PLAN_SHA256"] is None
    assert data["holds"]["HARD_MAX_CALLS"] == 48
    classes = {row["class"] for row in data["classifications"]}
    assert {"A", "B", "C", "D", "E"}.issubset(classes)


def test_v2_worker_digests_match_corrected_runtime() -> None:
    assert prism_worker_digest() == "22d194a1758dc29c3cfb403eaf1423029dc31bcc3287b47e73503e7097e99080"
    assert voice_worker_digest() == "8703bc8cf4b0bb03a32e562eb6f3609df3bcd9e51eed4b57140bb5cb1dd72ace"
    # The historical job used a different digest. No historical approval is valid here.
    assert worker_digest_15s() == "acf79bbf51e21e4b28eb85b02e9b2446a02b9742ed37464a4a2fd2716faabdcf"
    assert cs_worker_digest() == "0e9efcddf278291f31ffd745a2d317542bc51fa777065ad8fc4d026f5634971d"
    assert p0_evidence.APPROVED_PLAN_SHA256 is None
    assert HARD_MAX_CALLS == 48


def test_v2_scenarios_and_playground_paths() -> None:
    status, catalog = dispatch_api("GET", "/api/v2/scenarios")
    assert status == 200
    assert len(catalog["synthetic_scenarios"]) >= 5
    assert len(catalog["backend_fixtures"]) >= 4

    # Synthetic flagship scenario
    status, syn = dispatch_api("POST", "/api/v2/playground/analyze", {"scenario_id": "transfer-ta", "locale": "ta-IN"})
    assert status == 200
    assert syn["status"] == "READY"
    assert syn["provenance"] == "SYNTHETIC_DEMONSTRATION"
    assert syn["is_empirical"] is False
    assert syn["is_live"] is False
    assert syn["raw_top_probability"] == 0.91
    assert syn["external_action_taken"] is False
    assert syn["human_reviewer_contacted"] is False
    outcomes = {p["policy_id"]: p["outcome"] for p in syn["policies"]}
    assert outcomes == {
        "fixed_threshold": "Accept",
        "language_aware_selective": "Escalate",
        "mondrian_aps": "Clarify",
    }

    # Real backend fixture path
    ex = get_curated_fixture_examples("ta-IN")[0]
    status, fix = dispatch_api("POST", "/api/v2/playground/analyze", {"fixture_id": ex.fixture_id, "locale": "ta-IN"})
    assert status == 200
    assert fix["status"] == "READY"
    assert fix["provenance"] == "OFFLINE_FIXTURE_NOT_LIVE_API"
    assert fix["can_execute_external_action"] is False

    # Unmatched arbitrary custom text MUST return UNAVAILABLE (no fabricated score)
    status, unm = dispatch_api("POST", "/api/v2/playground/analyze", {"text": "arbitrary unmatched prompt 12345", "locale": "ta-IN"})
    assert status == 200
    assert unm["status"] == "UNAVAILABLE"
    assert unm["raw_top_probability"] is None
    assert unm["candidates"] == []
    assert unm["policies"] == []


def test_v2_lab_threshold_and_undefined_risk() -> None:
    status, d = dispatch_api("POST", "/api/v2/lab/threshold", {"locale": "ta-IN", "threshold": 0.80})
    assert status == 200
    assert d["total_items"] == 159
    assert d["accepted_count"] == 49
    assert d["withheld_count"] == 110
    assert d["is_empirical"] is False
    assert d["selective_risk"] is not None

    # Zero accepted => selective_risk MUST be None (never 0.0)
    status, d_zero = dispatch_api("POST", "/api/v2/lab/threshold", {"locale": "ta-IN", "threshold": 1.00})
    assert status == 200
    assert d_zero["accepted_count"] == 0
    assert d_zero["selective_risk"] is None

    status, bad = dispatch_api("POST", "/api/v2/lab/threshold", {"locale": "xx-YY", "threshold": 0.80})
    assert status == 400
    assert bad["error_code"] == "INVALID_LOCALE"


@pytest.mark.parametrize("bad_temp", [0.0, -1.0, "abc", 100.0])
def test_v2_lab_temperature_validation(bad_temp: object) -> None:
    status, _ = dispatch_api("POST", "/api/v2/lab/temperature", {"temperature": bad_temp})
    assert status == 400


def test_v2_lab_temperature_preserves_ranking() -> None:
    for temp in (0.5, 1.0, 2.0):
        status, d = dispatch_api("POST", "/api/v2/lab/temperature", {"temperature": temp})
        assert status == 200
        assert d["ranking_preserved"] is True
        assert d["argmax_preserved"] is True
        total_after = sum(item["after"] for item in d["items"])
        assert abs(total_after - 1.0) < 1e-3


def test_v2_lab_conformal_mondrian_risk_coverage_and_research() -> None:
    for cov in (0.80, 0.90, 0.95):
        status, c = dispatch_api("POST", "/api/v2/lab/conformal", {"target_coverage": cov})
        assert status == 200
        assert c["achieved_empirical_coverage"] is None
        assert c["is_empirical"] is False

    status, mon = dispatch_api("GET", "/api/v2/lab/mondrian")
    assert status == 200
    assert len(mon["groups"]) == 4
    for g in mon["groups"]:
        assert g["pooling_used"] is False
        assert g["empirical_sample_count"] is None
        assert g["status"] == "PENDING_EVALUATION"

    status, rc = dispatch_api("POST", "/api/v2/lab/risk-coverage", {"locale": "ta-IN"})
    assert status == 200
    assert any(p["accepted"] == 0 and p["risk"] is None for p in rc["points"])

    status, ev = dispatch_api("GET", "/api/v2/research/evidence")
    assert status == 200
    assert ev["empirical_runs_attached"] is False
    assert ev["approved_plan_sha256"] is None
    assert len(ev["products"]) >= 7
    ref_items = ev.get("reference_items", [])
    assert len(ref_items) >= 7
    topics = " ".join(item["topic"].lower() for item in ref_items)
    for required_topic in ("temperature", "selective", "conformal", "mondrian", "risk"):
        assert required_topic in topics, f"Missing reference topic: {required_topic}"
    doi_items = [item for item in ref_items if item["doi"] is not None]
    assert len(doi_items) >= 5
    for item in doi_items:
        assert item["url"] == f"https://doi.org/{item['doi']}"


def test_v2_temperature_direction_matches_d05() -> None:
    _, base = dispatch_api("POST", "/api/v2/lab/temperature", {"temperature": 1.0})
    _, cold = dispatch_api("POST", "/api/v2/lab/temperature", {"temperature": 0.5})
    _, hot = dispatch_api("POST", "/api/v2/lab/temperature", {"temperature": 2.0})
    top_base = base["items"][0]["after"]
    top_cold = cold["items"][0]["after"]
    top_hot = hot["items"][0]["after"]
    assert top_cold > top_base > top_hot
    assert abs(top_base - 0.91) < 1e-3
    assert top_cold > 0.99  # sharper distribution at T = 0.5
    assert top_hot < 0.75   # softer distribution at T = 2.0


def test_v2_frontend_and_adapter_redaction_clean() -> None:
    forbidden = re.compile(
        "("
        + "|".join(
            [
                r"/Us" + r"ers/[A-Za-z0-9._-]+",
                r"109" + r"0\.24",
                r"109" + r"8\.\d\d",
                r"109" + r"9\.\d\d",
                r"\.gem" + r"ini/",
                r"figma\.com/api/mcp/asset",
                r"sk-[A-Za-z0-9]{16,}",
            ]
        )
        + ")"
    )
    targets = list((REPO_ROOT / "frontend" / "src").rglob("*")) + [
        REPO_ROOT / "frontend" / "index.html",
        REPO_ROOT / "src" / "conformaindic" / "viveka_v2_api.py",
    ]
    hits = []
    for path in targets:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for m in forbidden.finditer(text):
            hits.append((str(path.relative_to(REPO_ROOT)), m.group(0)))
    assert hits == [], f"Redaction hits found: {hits}"
