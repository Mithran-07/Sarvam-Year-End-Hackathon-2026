"""Focused CP34 release-candidate tests (UX, evidence hygiene, immutability, holds)."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

from streamlit.testing.v1 import AppTest

from conformaindic.governance.contracts import ExecutionAuthorization
from conformaindic.integrations import content_studio, voice_agents
from conformaindic.live_voice import worker_digest as voice_worker_digest
from conformaindic.private_demo import approval_pins, prism_request
from conformaindic.science import p0_evidence

REPO_ROOT = Path(__file__).resolve().parents[1]
APP_PATH = str(REPO_ROOT / "streamlit_app.py")

EXPECTED_PRISM_WORKER_DIGEST = (
    "22d194a1758dc29c3cfb403eaf1423029dc31bcc3287b47e73503e7097e99080"
)
EXPECTED_VOICE_WORKER_DIGEST = (
    "8703bc8cf4b0bb03a32e562eb6f3609df3bcd9e51eed4b57140bb5cb1dd72ace"
)

REQUIRED_CP34_DOCS = (
    "CP34-FINAL-EXECUTION-REPORT.md",
    "CP34-LEADERBOARD-OPTIMIZATION.md",
    "CP34-PRODUCT-RECOGNITION-PACKAGE.md",
    "CP34-PROJECT-QUALITY-AUDIT.md",
    "CP34-HUMAN-USABILITY.md",
    "CP34-REGRESSION-REPORT.md",
    "CP34-SECURITY-REPORT.md",
    "CP34-FINAL-SUBMISSION.md",
    "CP34-DEMO-SCRIPT.md",
    "CP34-OWNER-APPROVAL-CHECKLIST.md",
    "CP34-EVIDENCE-MANIFEST.json",
    "CP34-SHA256SUMS.txt",
)

REQUIRED_CP34_SCREENSHOTS = (
    "cp34_voice_v3_draft_sanitized.png",
    "cp34_content_studio_export_failed_sanitized.png",
)


def _all_text(at: AppTest) -> str:
    parts: list[str] = []
    for getter in (
        lambda: [m.value for m in at.markdown],
        lambda: [c.value for c in at.caption],
        lambda: [t.value for t in at.title],
        lambda: [s.value for s in at.subheader],
        lambda: [i.value for i in at.info],
        lambda: [w.value for w in at.warning],
    ):
        try:
            parts.extend(str(x) for x in getter())
        except Exception:
            pass
    return "\n".join(parts)


def _make_app(monkeypatch) -> AppTest:
    monkeypatch.setenv("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY", "1")
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    at = AppTest.from_file(APP_PATH, default_timeout=20)
    at.run()
    return at


def test_cp34_home_30s_hero_and_three_step_strip(monkeypatch) -> None:
    at = _make_app(monkeypatch)
    assert not at.exception
    txt = _all_text(at)
    assert "Stop confident AI mistakes before they become real-world actions." in txt
    assert "1. Inspect" in txt
    assert "2. Pause" in txt and "Clarify" in txt
    assert "3. Audit Receipt" in txt


def test_cp34_result_evidence_ribbon_and_receipt_fingerprint(monkeypatch) -> None:
    at = _make_app(monkeypatch)
    at.button(key="cp30_ex_ambiguous").click().run()
    assert not at.exception
    at.button(key="cp30_confirm_clar_btn").click().run()
    assert not at.exception
    txt = _all_text(at)
    assert "Verdict:" in txt
    assert "Top-1 raw prob:" in txt
    assert "Top-2 margin:" in txt
    assert "External action:" in txt
    assert "Why ConformaIndic paused:" in txt
    assert "Canonical SHA-256:" in txt


def test_cp34_language_lab_reading_guide(monkeypatch) -> None:
    at = _make_app(monkeypatch)
    at.session_state["cp30_nav"] = "Advanced workspace"
    at.run()
    assert not at.exception
    txt = _all_text(at)
    assert "CP33-L Validation Closure Summary" in txt or "APPROVED_VOICE_MANIFEST_SHA256" in txt
    # Direct function check confirms the plain-English reading guide is present in source
    obs_src = (REPO_ROOT / "src" / "conformaindic" / "ui" / "observatory_views.py").read_text(
        encoding="utf-8"
    )
    assert "How to read this chart:" in obs_src
    assert "Mondrian conformal prediction sets target 90% nominal set coverage" in obs_src
    assert "Cowork remains NOT_EXECUTED" in obs_src


def test_cp34_docs_manifest_and_checksums_integrity() -> None:
    import hashlib

    docs_dir = REPO_ROOT / "docs"
    for name in REQUIRED_CP34_DOCS:
        assert (docs_dir / name).is_file(), f"Missing deliverable: docs/{name}"

    shots_dir = docs_dir / "screenshots"
    for name in REQUIRED_CP34_SCREENSHOTS:
        p = shots_dir / name
        assert p.is_file() and p.stat().st_size > 10_000, f"Missing/tiny crop: {p}"

    manifest = json.loads((docs_dir / "CP34-EVIDENCE-MANIFEST.json").read_text(encoding="utf-8"))
    assert manifest["schema_version"] == "cp34-evidence-manifest-v1"
    assert manifest["holds"]["APPROVED_PLAN_SHA256"] is None
    assert manifest["holds"]["HARD_MAX_CALLS"] == 48
    assert manifest["holds"]["APPROVED_DUBBING_MANIFEST_SHA256"] is None
    assert manifest["holds"]["APPROVED_VOICE_MANIFEST_SHA256"] is None

    sums_text = (docs_dir / "CP34-SHA256SUMS.txt").read_text(encoding="utf-8")
    entries = [line.strip().split(None, 1) for line in sums_text.splitlines() if line.strip()]
    assert len(entries) >= len(REQUIRED_CP34_DOCS) - 1 + len(REQUIRED_CP34_SCREENSHOTS)
    for expected_hex, rel_path in entries:
        target = REPO_ROOT / rel_path
        assert target.is_file(), f"Checksum target missing: {rel_path}"
        actual_hex = hashlib.sha256(target.read_bytes()).hexdigest()
        assert actual_hex == expected_hex, f"Checksum mismatch for {rel_path}"


def test_cp34_redaction_and_privacy_hygiene() -> None:
    docs_dir = REPO_ROOT / "docs"
    forbidden = [
        (r"/Us" + r"ers/", "local home path"),
        (r"\b109" + r"[89]\.\d{2}\b", "personal credit balance"),
        (r"\b10" + r"99\b", "personal credit balance integer"),
        (r"\.gem" + r"ini/|anti" + r"gravity/brain|e92e" + r"f705-", "internal artifact path"),
        (r"SARVAM_API_KEY\s*=\s*['\"]?[A-Za-z0-9_\-]{8,}", "API key assignment"),
    ]
    for name in REQUIRED_CP34_DOCS:
        text = (docs_dir / name).read_text(encoding="utf-8")
        for pat, label in forbidden:
            assert not re.search(pat, text), f"Redaction violation ({label}) in docs/{name}"


def test_cp34_worker_digests_holds_and_no_license() -> None:
    assert prism_request.worker_digest() == EXPECTED_PRISM_WORKER_DIGEST
    assert voice_worker_digest() == EXPECTED_VOICE_WORKER_DIGEST
    assert p0_evidence.APPROVED_PLAN_SHA256 is None
    assert getattr(content_studio, "APPROVED_DUBBING_MANIFEST_SHA256", None) is None
    assert getattr(voice_agents, "APPROVED_VOICE_MANIFEST_SHA256", None) is None

    # Every approval pin must remain None
    for attr in dir(approval_pins):
        if attr.startswith("APPROVED_") or attr.endswith("_PIN") or attr.endswith("_SHA256"):
            assert getattr(approval_pins, attr) is None, f"Pin changed: {attr}"

    # External execution remains disabled
    auth = ExecutionAuthorization()
    assert auth.can_execute_external_action is False

    # Root LICENSE remains withheld pending OD-6
    assert not (REPO_ROOT / "LICENSE").exists()
    assert not (REPO_ROOT / "LICENSE.md").exists()
    assert os.environ.get("SARVAM_API_KEY") in (None, "")
