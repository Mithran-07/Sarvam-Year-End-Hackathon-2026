"""Offline verification tests for CP20-R public-release remediation (zero network)."""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

REPO_ROOT = Path(__file__).resolve().parents[1]

EXCLUDED_PRIVATE_DOCS = (
    "docs/PHASE1B-PILOT-REPORT.md",
    "docs/CP17-LIVE-READINESS-PROPOSAL.md",
    "docs/CONFORMAINDIC-LIVE-VERIFICATION-PROPOSAL.md",
    "docs/CONFORMAINDIC-PILOT-READINESS.md",
    "docs/CP17-R-REMEDIATION-REPORT.md",
    "docs/API_AUTHORIZATION_PROPOSAL.md",
    "docs/CP13_QUALITY_AND_APPROVAL_REGISTER.md",
    "docs/CP17-R-LIVE-EXECUTION-RUNBOOK.md",
    "docs/CP17-VR-INDEPENDENT-VERIFICATION.md",
    "docs/CP9_PILOT_HARDENING_EXECUTION_PLAN.md",
    "docs/RESEARCH5_RECONCILIATION.md",
)

SENSITIVE_PATTERNS = {
    "sarvam_key_assign": re.compile(r"SARVAM_API_KEY\s*=\s*['\"]?[A-Za-z0-9_\-]{12,}"),
    "users_path": re.compile(r"/Users/[A-Za-z0-9._-]+"),
    "balance_1099": re.compile(r"\b1099\.\d{2}\b"),
    "balance_1099_int": re.compile(r"\b1099\b"),
    "gemini_brain": re.compile(r"\.gemini/|antigravity/brain|e92ef705-"),
    "request_id_date": re.compile(r"\b2026122[56]_[0-9a-f\-]{8,}"),
}

_REDACTION_GUARD_TEST_FILES = frozenset(
    {
        "tests/test_cp17vr_cached_pilot_view.py",
        "tests/test_cp18_command_center.py",
        "tests/test_cp20r_public_release.py",
    }
)

_SKIP_GUARD_MARKERS = (
    "forbidden",
    "Forbidden",
    "SENSITIVE_PATTERNS",
    "balance_1099",
    "gemini_brain",
    "users_path",
    "re.compile(",
)


def _collect_apptest_text(at: AppTest) -> str:
    parts: list[str] = []
    for attr in ("subheader", "header", "title", "markdown", "caption", "text", "write", "info", "warning", "error", "success"):
        for elem in getattr(at, attr, ()):
            parts.append(str(getattr(elem, "value", "")))
    for elem in getattr(at, "metric", ()):
        parts.append(str(getattr(elem, "label", "")))
        parts.append(str(getattr(elem, "value", "")))
    return "\n".join(parts)


def test_streamlit_cloud_entrypoint_strips_api_key_and_renders_offline(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    orig_off = os.environ.get("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY")
    monkeypatch.setenv("SARVAM_API_KEY", "dummy-should-be-stripped-value")
    monkeypatch.delenv("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY", raising=False)
    try:
        at = AppTest.from_file(str(REPO_ROOT / "streamlit_app.py"), default_timeout=30)
        at.run()
        assert not at.exception
        assert "SARVAM_API_KEY" not in os.environ
        assert os.environ.get("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY") == "1"
        at.button(key="nav_advanced").click().run()
        assert not at.exception
        assert len(at.tabs) == 8

        rendered = _collect_apptest_text(at)
        for forbidden in ("20261226_", "20261225_", "1099.", "/Users/"):
            assert forbidden not in rendered, f"Forbidden literal leaked in UI: {forbidden!r}"
    finally:
        if orig_off is None:
            os.environ.pop("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY", None)
        else:
            os.environ["CONFORMAINDIC_PUBLIC_OFFLINE_ONLY"] = orig_off


def test_third_party_notices_contains_required_attributions_and_constraints() -> None:
    notices = (REPO_ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    assert "MASSIVE 1.1" in notices
    assert "CC BY 4.0" in notices
    assert "SLURP" in notices
    assert "Bulbul" in notices and "Do NOT publish" in notices
    assert "Document AI" in notices and "8 days" in notices
    assert "LICENSE" in notices and "C-06" in notices


def test_flagged_private_docs_and_backups_excluded_from_git_candidate() -> None:
    candidates = set(
        subprocess.check_output(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
            cwd=REPO_ROOT,
            text=True,
        ).splitlines()
    )
    has_private_workspace = (REPO_ROOT / "results" / "pilot_budget_ledger.json").is_file()
    for rel in EXCLUDED_PRIVATE_DOCS:
        assert rel not in candidates, f"Private doc leaked into public candidate: {rel}"
        if has_private_workspace:
            assert (REPO_ROOT / rel).is_file(), f"Original private doc must stay preserved on disk: {rel}"

    if has_private_workspace:
        assert (REPO_ROOT / "results/private_backups/PRISM_API_EVIDENCE.original.md").is_file()
    for private_path in (
        "results/private_backups/PRISM_API_EVIDENCE.original.md",
        "results/pilot_attempts.jsonl",
        "results/pilot_budget_ledger.json",
        "results/pilot_checkpoint.json",
        "results/exploratory_smoke_budget_ledger.json",
        ".env",
    ):
        assert private_path not in candidates, f"Private path leaked into public candidate: {private_path}"


def test_public_source_docs_and_config_have_no_sensitive_literals() -> None:
    candidates = subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=REPO_ROOT,
        text=True,
    ).splitlines()
    text_exts = (".py", ".md", ".toml", ".txt", ".json", ".yaml", ".yml", ".cfg", ".ini")
    target_set: set[str] = {
        f
        for f in candidates
        if f.endswith(text_exts)
        and (
            f.startswith(("src/", "docs/", "specs/", "tests/", "results/"))
            or "/" not in f
        )
    }
    target_set.update(
        {
            "streamlit_app.py",
            "README.md",
            "THIRD_PARTY_NOTICES.md",
            ".streamlit/config.toml",
        }
    )
    for rel in sorted(target_set):
        p = REPO_ROOT / rel
        if not p.is_file():
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        if rel in _REDACTION_GUARD_TEST_FILES:
            text = "\n".join(
                line
                for line in text.splitlines()
                if not any(marker in line for marker in _SKIP_GUARD_MARKERS)
            )
        for name, pat in SENSITIVE_PATTERNS.items():
            assert not pat.search(text), f"{name} matched in public candidate {rel}"


def test_streamlit_config_enables_keyless_viewer_deployment() -> None:
    cfg = (REPO_ROOT / ".streamlit/config.toml").read_text(encoding="utf-8")
    assert "[browser]" in cfg
    assert "gatherUsageStats = false" in cfg
    assert "[client]" in cfg
    assert 'toolbarMode = "viewer"' in cfg


def test_readme_relative_links_resolve_to_public_candidate_files() -> None:
    candidates = set(
        subprocess.check_output(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
            cwd=REPO_ROOT,
            text=True,
        ).splitlines()
    )
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    links = re.findall(r"\]\(([^)#]+)(?:#[^)]+)?\)", readme)
    for lk in links:
        if lk.startswith("http"):
            continue
        p = REPO_ROOT / lk.rstrip("/")
        assert p.exists(), f"Broken README link: {lk}"
        if not p.is_dir():
            assert lk in candidates, f"README links to ignored/non-public file: {lk}"
