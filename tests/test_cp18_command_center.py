"""Comprehensive offline verification tests for CP18 ConformaIndic Command Center.

Covers:
- .streamlit/config.toml exact Figma tokens
- ui/theme.py palette, offline-only CSS, accessibility/motion, breakpoints, tabs & groups
- ui/components.py HTML escaping, probability clamping, CP18-C comparison honesty
- AppTest sidebar navigation synchronization across all 4 workspaces & 8 tabs
- CP18-B workbench progressive disclosure & confirmation gates (Workflows A-E)
- CP18-C Confidence vs. Evidence-Bound Reliability card in completed decision state
- CP18-D/E Language lab cached pilot banner, denominators, cases, 7 readiness indicators, fail-closed tamper
- CP18-G Evidence & policy trust disclosure, APPROVED_PLAN_SHA256, 7 tamper scenarios, redaction
- CP18-H Product readiness per-adapter honesty, Token Factory exclusion, 11 vs 4 language split
"""

from __future__ import annotations

import html
import json
import math
import pathlib
import re
import tomllib
from unittest.mock import patch

import pytest
from streamlit.testing.v1 import AppTest

from conformaindic.app_service import run_tamper_verification_scenarios
from conformaindic.data import cached_pilot_view as cpv
from conformaindic.data.app_examples import get_curated_fixture_examples
from conformaindic.data.cached_pilot_view import CACHED_PILOT_BANNER
from conformaindic.ui import components
from conformaindic.ui.theme import (
    COLORS,
    FONT_STACK,
    TAB_LABELS,
    WORKSPACE_GROUPS,
    active_workspace_for_tab,
    build_theme_css,
)

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
APP_PATH = str(REPO_ROOT / "src" / "conformaindic" / "app.py")
CONFIG_TOML_PATH = REPO_ROOT / ".streamlit" / "config.toml"
ATTEMPTS_PATH = REPO_ROOT / "results" / "pilot_attempts.jsonl"
MANIFEST_PATH = REPO_ROOT / "results" / "pilot_train_manifest.json"
MASSIVE_DATA_DIR = REPO_ROOT / "data" / "massive-1.1" / "1.1" / "data"

REQUIRED_PALETTE_HEXES = (
    "#FAFBFE",
    "#FFFFFF",
    "#4365B8",
    "#292E40",
    "#E8F5EE",
    "#FDF5E6",
    "#D8DEF1",
    "#35519A",
    "#A63437",
    "#FDF0F0",
)

EXPECTED_TAB_LABELS = (
    "Text",
    "Speech",
    "Document",
    "Translate",
    "Review + Dictate",
    "Language lab",
    "Evidence & policy",
    "Product readiness",
)

EXPECTED_READINESS_TITLES = (
    "Independent calibration",
    "Held-out evaluation",
    "Selective risk (5% target)",
    "Conformal coverage (α=0.10)",
    "Recovery analysis (≥10pp)",
    "Duplicate dependence",
    "Frozen plan approval",
)


def _collect_apptest_text(at: AppTest) -> str:
    """Collect visible text from AppTest elements including markdown, captions, metrics, tables, and JSON."""
    parts: list[str] = []
    for attr in (
        "subheader",
        "header",
        "title",
        "markdown",
        "caption",
        "text",
        "info",
        "warning",
        "error",
        "success",
    ):
        for elem in getattr(at, attr, ()):
            parts.append(str(getattr(elem, "value", "")))
    for elem in getattr(at, "metric", ()):
        parts.append(str(getattr(elem, "label", "")))
        parts.append(str(getattr(elem, "value", "")))
    for elem in getattr(at, "dataframe", ()):
        parts.append(str(elem.value.to_dict(orient="records")))
    for elem in getattr(at, "json", ()):
        parts.append(str(getattr(elem, "value", "")))
    return "\n".join(parts)


def _load_pilot_request_ids() -> list[str]:
    """Load recorded request_ids from pilot_attempts.jsonl without exposing them in assertions."""
    if not ATTEMPTS_PATH.exists():
        return []
    rids: list[str] = []
    for line in ATTEMPTS_PATH.read_text("utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        rid = row.get("request_id")
        if rid:
            rids.append(str(rid))
        prov = row.get("provenance")
        if isinstance(prov, dict) and prov.get("request_id"):
            rids.append(str(prov["request_id"]))
    return rids


def _load_pilot_raw_utterances() -> list[str]:
    """Dynamically load raw MASSIVE 1.1 utterances for the 6 selected pilot IDs (never printed)."""
    if not MANIFEST_PATH.exists() or not MASSIVE_DATA_DIR.exists():
        return []
    manifest = json.loads(MANIFEST_PATH.read_text("utf-8"))
    selected_ids = {str(x) for x in manifest.get("selected_unique_ids", [])}
    if not selected_ids:
        return []
    utterances: list[str] = []
    for loc in ("kn-IN", "ta-IN", "hi-IN", "en-US"):
        loc_file = MASSIVE_DATA_DIR / f"{loc}.jsonl"
        if not loc_file.exists():
            continue
        for line in loc_file.read_text("utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            if str(row.get("id")) in selected_ids:
                utt = str(row.get("utt", "")).strip()
                if len(utt) >= 8:
                    utterances.append(utt)
    return utterances


def _assert_evidence_redacted(text: str, *, check_utterances: bool = True) -> None:
    """Verify no timestamped run IDs, balances, absolute home paths, request IDs, or raw utterances leak."""
    assert not re.search(r"2026122[56]_", text), "Forbidden run timestamp prefix leaked."
    assert "1099." not in text, "Forbidden balance literal leaked."
    assert "/Users/" not in text, "Forbidden local filesystem path leaked."

    for idx, rid in enumerate(_load_pilot_request_ids()):
        assert rid not in text, f"Leaked recorded request_id at index {idx}."

    if check_utterances:
        for idx, utt in enumerate(_load_pilot_raw_utterances()):
            assert utt not in text, f"Leaked raw MASSIVE utterance at index {idx}."


def _run_app() -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.run()
    assert not at.exception, f"Unexpected AppTest exception: {at.exception}"
    # CP30: enter secondary Advanced workspace to test all 8 preserved views.
    at.button(key="nav_advanced").click().run()
    assert not at.exception, f"Unexpected AppTest exception entering Advanced workspace: {at.exception}"
    return at


# ---------------------------------------------------------------------------
# 1. Design tokens & offline-first theme CSS
# ---------------------------------------------------------------------------


def test_streamlit_config_toml_exact_figma_tokens():
    assert CONFIG_TOML_PATH.exists(), ".streamlit/config.toml must exist"
    parsed = tomllib.loads(CONFIG_TOML_PATH.read_text("utf-8"))
    theme = parsed["theme"]
    assert theme["base"] == "light"
    assert theme["primaryColor"] == "#4365B8"
    assert theme["backgroundColor"] == "#FAFBFE"
    assert theme["secondaryBackgroundColor"] == "#FFFFFF"
    assert theme["textColor"] == "#292E40"


def test_theme_palette_offline_only_a11y_media_queries_and_navigation():
    css = build_theme_css()
    palette_values = {v.upper() for v in COLORS.values()}
    for hx in REQUIRED_PALETTE_HEXES:
        assert hx.upper() in palette_values, f"Missing token {hx} in COLORS"
        assert hx.upper() in css.upper(), f"Missing token {hx} in generated CSS"

    # Strictly offline: zero external font/asset/import URLs
    lowered = css.lower()
    for forbidden in (
        "fonts.googleapis.com",
        "fonts.gstatic.com",
        "figma.com/api/mcp/asset",
        "@import",
        "http://",
        "https://",
    ):
        assert forbidden not in lowered, f"Forbidden external reference in theme CSS: {forbidden}"

    # Accessibility & motion
    assert ":focus-visible" in css
    assert "prefers-reduced-motion" in css

    # Responsive breakpoints
    assert "1280px" in css
    assert "768px" in css
    assert "480px" in css

    # Indic script fallback coverage in local-first font stack
    for script_hint in ("Noto Sans Kannada", "Noto Sans Tamil", "Noto Sans Devanagari", "Noto Sans Oriya"):
        assert script_hint in FONT_STACK

    # Exact navigation contracts
    assert TAB_LABELS == EXPECTED_TAB_LABELS
    assert len(TAB_LABELS) == 8
    assert len(WORKSPACE_GROUPS) == 4
    assert [wg[0] for wg in WORKSPACE_GROUPS] == [
        "Analyze",
        "Language lab",
        "Evidence & policy",
        "Product readiness",
    ]
    assert active_workspace_for_tab("Speech")["label"] == "Analyze"
    assert active_workspace_for_tab("Review + Dictate")["label"] == "Analyze"
    assert active_workspace_for_tab("Language lab")["label"] == "Language lab"
    assert active_workspace_for_tab("Evidence & policy")["label"] == "Evidence & policy"
    assert active_workspace_for_tab("Product readiness")["label"] == "Product readiness"


# ---------------------------------------------------------------------------
# 2. UI components: escaping, probability clamping, CP18-C honesty
# ---------------------------------------------------------------------------


def _capture_markdown(fn, *args, **kwargs) -> str:
    captured: list[str] = []

    def _fake_md(body: str, unsafe_allow_html: bool = False) -> None:
        assert unsafe_allow_html is True
        captured.append(body)

    with patch.object(components.st, "markdown", side_effect=_fake_md):
        fn(*args, **kwargs)
    return "\n".join(captured)


def test_components_escape_html_and_prevent_script_injection():
    payload = '<script>alert("xss")</script>'
    escaped_sub = "&lt;script&gt;alert(&quot;xss&quot;)&lt;/script&gt;"

    html_chunks = [
        components.status_pill_html(payload, variant="amber"),
        _capture_markdown(components.render_topbar, payload, cert_label=payload),
        _capture_markdown(components.render_page_header, payload, payload),
        _capture_markdown(components.render_badge_row, [(payload, "mint")]),
        _capture_markdown(components.render_kpi_card, payload, payload, payload),
        _capture_markdown(components.render_notice_banner, payload, payload, variant="danger", show_dot=True),
        _capture_markdown(components.render_probability_bars, [(payload, 0.72)], subtitle=payload),
        _capture_markdown(components.render_policy_row, payload, payload, payload, "neutral"),
        _capture_markdown(
            components.render_step_card,
            payload,
            payload,
            [(payload, payload)],
            notice_title=payload,
            notice_body=payload,
        ),
        _capture_markdown(components.render_product_journey_stepper, active_stage=payload, stages=[(payload, payload)]),
        _capture_markdown(
            components.render_confidence_vs_reliability_card,
            raw_p_top=0.92,
            rescaled_confidence=0.81,
            outcome=payload,
            language_code=payload,
        ),
        _capture_markdown(components.render_readiness_indicators, [(payload, payload, payload)]),
    ]
    for chunk in html_chunks:
        assert "<script>" not in chunk.lower()
        assert escaped_sub in chunk


def test_components_probability_bar_clamping_and_non_finite():
    clamped_low, readout_low = components._safe_prob(-0.42)
    assert clamped_low == 0.0 and "-42.0%" in readout_low

    clamped_high, readout_high = components._safe_prob(1.75)
    assert clamped_high == 1.0 and "175.0%" in readout_high

    for bad in (float("nan"), float("inf"), float("-inf")):
        c_bad, r_bad = components._safe_prob(bad)
        assert c_bad == 0.0 and math.isfinite(c_bad) and r_bad == "N/A"

    rendered = _capture_markdown(
        components.render_probability_bars,
        [("over", 1.5), ("under", -0.25), ("nan_case", float("nan"))],
    )
    assert "width: 100.00%;" in rendered
    assert "width: 0.00%;" in rendered
    assert 'aria-valuenow="100.0"' in rendered
    assert 'aria-valuenow="0.0"' in rendered
    assert "N/A" in rendered


def test_confidence_vs_reliability_card_disclaimers_and_no_fabricated_gains():
    rendered = _capture_markdown(
        components.render_confidence_vs_reliability_card,
        raw_p_top=0.94,
        rescaled_confidence=0.82,
        outcome="REVIEW",
        language_code="kn-IN",
        cutoff=0.90,
    )
    assert "A threshold crossing does not certify correctness." in rendered
    assert "Confidence vs. Evidence-Bound Reliability" in rendered
    assert "Raw probability" in rendered
    assert "Rescaled confidence" in rendered
    assert "Crosses 0.90 cutoff" in rendered
    assert "External action blocked" in rendered
    assert "Not measured" in rendered
    assert "Missing" in rendered

    # Must not fabricate empirical improvement percentages
    assert not re.search(r"\+\d+(?:\.\d+)?%", rendered)
    assert not re.search(r"\d+(?:\.\d+)?%\s*(?:better|improvement|reduction|gain|higher|lower)", rendered, re.I)


# ---------------------------------------------------------------------------
# 3. End-to-end AppTest navigation across sidebar & 8 tabs
# ---------------------------------------------------------------------------


def test_apptest_sidebar_navigation_updates_workspace_tab_breadcrumb_and_title():
    at = _run_app()
    assert len(at.tabs) == 8
    assert [t.label for t in at.tabs] == list(EXPECTED_TAB_LABELS)

    expected_nav = [
        ("sidebar_nav_language_lab", "Language lab", "Workspace  /  Multilingual intelligence lab", "Multilingual intelligence lab"),
        ("sidebar_nav_evidence_and_policy", "Evidence & policy", "Workspace  /  Evidence & policy", "Evidence & policy"),
        ("sidebar_nav_product_readiness", "Product readiness", "Workspace  /  Product readiness", "Product readiness"),
        ("sidebar_nav_analyze", "Text", "Workspace  /  Reliability workbench", "Reliability workbench"),
    ]
    for btn_key, expected_tab, expected_bc, expected_title in expected_nav:
        at.button(key=btn_key).click().run()
        assert not at.exception
        assert len(at.tabs) == 8
        assert at.session_state["workspace_tab"] == expected_tab
        rendered = html.unescape(_collect_apptest_text(at))
        assert expected_bc in rendered
        assert expected_title in rendered


# ---------------------------------------------------------------------------
# 4. CP18-B & CP18-C Workbench progressive disclosure & confirmation gates
# ---------------------------------------------------------------------------


def test_workbench_initial_waiting_state_and_completed_decision_cp18b_cp18c():
    at = _run_app()
    # Home defaults to ta-IN (V-16 sync); select kn-IN explicitly for Kannada fixture checks.
    at.selectbox(key="wf_a_lang").select("kn-IN").run()
    assert not at.exception

    # Completed default state (fixture pre-populated for kn-IN)
    rendered = _collect_apptest_text(at)
    assert "Prediction Set" in rendered
    assert "Not available (uncalibrated)" in rendered
    assert "Rescaled Confidence" in rendered
    assert "Raw Top Probability" in rendered
    assert "can_execute_external_action=False" in rendered
    # CP18-C comparison card present in completed decision state
    assert "Confidence vs. Evidence-Bound Reliability" in rendered
    assert "A threshold crossing does not certify correctness." in rendered

    # Clearing wf_a_text_kn-IN switches Workflow A to waiting state
    at.text_area(key="wf_a_text_kn-IN").set_value("").run()
    assert not at.exception
    cleared_text = _collect_apptest_text(at)
    assert "Ready to analyze" in cleared_text
    assert "Waiting for input" in cleared_text
    assert "How this reliability check works" in cleared_text


def test_workbench_speech_document_translate_gates_and_odia_split():
    at = _run_app()
    # Home defaults to ta-IN (V-16 sync); select kn-IN explicitly for Kannada fixture checks.
    at.selectbox(key="wf_a_lang").select("kn-IN").run()
    assert not at.exception

    # Initially all 3 intake gates are unconfirmed -> waiting card
    initial = _collect_apptest_text(at)
    assert "Waiting for confirmed input" in initial

    # Confirm Speech gate (kn-IN)
    at.checkbox(key="wf_b_confirm_kn-IN").check().run()
    assert not at.exception
    speech_text = _collect_apptest_text(at)
    assert "Bulbul v4 Flash Spoken Explanation (Offline WAV Fixture)" in speech_text
    assert "Not available (uncalibrated)" in speech_text
    assert len(at.get("audio")) >= 1 or len(at.get("altair_chart")) >= 1 or "can_execute_external_action=False" in speech_text

    # Confirm Document gate with injection simulation enabled (kn-IN)
    at.checkbox(key="wf_c_confirm_kn-IN_True").check().run()
    assert not at.exception
    doc_text = _collect_apptest_text(at)
    assert "DISABLED_DATA_ONLY" in doc_text
    assert "Prompt-injection patterns flagged" in doc_text

    # Confirm Translate gate (kn-IN)
    at.checkbox(key="wf_d_confirm_kn-IN").check().run()
    assert not at.exception
    tr_text = _collect_apptest_text(at)
    assert "TRANSLATED_ROBUSTNESS_PATH" in tr_text
    assert "Native-policy certified ACCEPT is blocked" in tr_text

    # Workflow E: Odia od-IN -> Dictate or-IN split
    at.selectbox(key="wf_e_lang").select("od-IN").run()
    assert not at.exception
    odia_text = _collect_apptest_text(at)
    assert "or-IN" in odia_text
    assert "Verified Odia BCP-47 split active" in odia_text
    assert "can_override_decision=False" in odia_text
    assert "can_execute_external_action=False" in odia_text


# ---------------------------------------------------------------------------
# 5. CP18-D/E Language lab & fail-closed tamper behavior
# ---------------------------------------------------------------------------


def test_language_lab_cached_pilot_and_seven_readiness_indicators():
    at = _run_app()
    at.button(key="sidebar_nav_language_lab").click().run()
    assert not at.exception

    rendered = _collect_apptest_text(at)
    assert CACHED_PILOT_BANNER in rendered
    if ATTEMPTS_PATH.is_file():
        assert "20/24" in rendered
        assert "28/32" in rendered
        assert "10533" in rendered
        assert "15353" in rendered
        assert "CP17-V Audit Status:" in rendered
    else:
        assert "Private pilot evidence not included in public checkout" in rendered
        assert not at.error
        assert "20/24" not in rendered
        assert "28/32" not in rendered
        assert "CP17-V Audit Status:" not in rendered

    # All 7 scientific readiness indicators explicitly labeled (never "0")
    allowed_statuses = {"Not measured", "Insufficient evidence", "Not approved"}
    for title in EXPECTED_READINESS_TITLES:
        assert title in rendered, f"Missing readiness indicator: {title}"
    # Verify card HTML pairs each title with an allowed non-numeric status pill
    for title in EXPECTED_READINESS_TITLES:
        match = re.search(
            re.escape(title)
            + r'</div><span class="ci-pill[^"]*">(?:<span[^>]*></span>)?([^<]+)</span>',
            rendered,
            re.S,
        )
        assert match is not None, f"Could not inspect status pill for {title}"
        pill_label = html.unescape(match.group(1)).strip()
        assert pill_label in allowed_statuses, f"Unexpected status for {title}: {pill_label!r}"
        assert pill_label != "0"


def test_language_lab_fails_closed_on_tampered_pilot_jsonl(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
):
    bad_att = tmp_path / "tampered_attempts.jsonl"
    bad_att.write_text('{"dup": 1, "dup": 2}\n', encoding="utf-8")
    monkeypatch.setattr(cpv, "_DEFAULT_ATTEMPTS_PATH", bad_att)

    fail_view = cpv.load_cached_pilot_view()
    assert fail_view["available"] is False
    assert fail_view["audit_status"] is None

    at = _run_app()
    at.button(key="sidebar_nav_language_lab").click().run()
    assert not at.exception

    rendered = _collect_apptest_text(at)
    assert CACHED_PILOT_BANNER in rendered
    assert "DIGEST_MISMATCH" in rendered
    assert "CP17-V Audit Status:" not in rendered
    assert "20/24" not in rendered
    assert "28/32" not in rendered


# ---------------------------------------------------------------------------
# 6. CP18-G Evidence & policy + redaction
# ---------------------------------------------------------------------------


def test_evidence_and_policy_disclosure_tamper_matrix_and_redaction():
    scenarios = run_tamper_verification_scenarios()
    assert len(scenarios) == 7
    assert scenarios[0]["passed"] is True
    assert all(row["passed"] is False for row in scenarios[1:])

    at = _run_app()
    at.button(key="sidebar_nav_evidence_and_policy").click().run()
    assert not at.exception

    rendered = _collect_apptest_text(at)
    assert "Local hashes check internal consistency only; provider origin is not authenticated." in rendered
    assert "APPROVED_PLAN_SHA256" in rendered
    for row in scenarios:
        assert row["scenario"] in rendered, f"Missing tamper scenario in UI: {row['scenario']}"

    _assert_evidence_redacted(rendered, check_utterances=True)


# ---------------------------------------------------------------------------
# 7. CP18-H Product readiness honesty
# ---------------------------------------------------------------------------


def test_product_readiness_honest_statuses_token_factory_and_language_counts():
    at = _run_app()
    at.button(key="sidebar_nav_product_readiness").click().run()
    assert not at.exception

    rendered = _collect_apptest_text(at)

    def _policy_row_status(title: str) -> str:
        match = re.search(
            r'<div class="ci-policy-title">'
            + re.escape(title)
            + r'</div>.*?<span class="ci-pill[^"]*">(?:<span[^>]*></span>)?([^<]+)</span>',
            rendered,
            re.S,
        )
        assert match is not None, f"Missing policy row for {title}"
        return html.unescape(match.group(1)).strip()

    # All 7/7 ratified products show historical locale-scoped exploratory smoke
    # (never scientific certification; current public app is keyless fixture-only).
    for prod_title in (
        "Sarvam Prism",
        "Sarvam 105B",
        "Saaras v4 (STT)",
        "Bulbul v4 Flash (TTS)",
        "Mayura / Translate",
        "Document AI (Vision)",
        "Dictate",
    ):
        assert _policy_row_status(prod_title) == "Historical live smoke"

    pill_matches = re.findall(
        r'<span class="ci-pill[^"]*">(?:<span[^>]*></span>)?Historical live smoke</span>',
        rendered,
    )
    assert len(pill_matches) == 7
    assert "all 7 products live verified" not in rendered.lower()
    assert "never all products in every language" in rendered.lower()

    # KPI badges: 7/7 adapters, 11/11 Prism smoke, public Fixture-only mode
    assert "7/7" in rendered
    assert "11/11" in rendered
    assert "Fixture-only" in rendered
    assert "APPROVED_PLAN_SHA256 = None" in rendered
    assert "keyless" in rendered.lower()

    # Token Factory excluded note & 11 app languages vs 4 benchmark languages
    assert "Token Factory" in rendered
    assert "outside the active 7-product target" in rendered
    assert "10 Indian languages + English" in rendered
    assert "4 primary" in rendered


# ---------------------------------------------------------------------------
# 8. CP20-R2 Public Fixture-Only Demo, Missing-vs-Tampered, Cross-Tab Nav & A11y
# ---------------------------------------------------------------------------


def test_public_fixture_demo_distinct_examples_and_custom_text_warning():
    at = _run_app()
    # Home defaults to ta-IN (V-16 sync); select kn-IN explicitly for Kannada fixture checks.
    at.selectbox(key="wf_a_lang").select("kn-IN").run()
    assert not at.exception
    rendered = _collect_apptest_text(at)
    assert "Public Fixture-Only Demo" in rendered

    examples = get_curated_fixture_examples("kn-IN")
    assert len(examples) >= 3
    ex_select = at.selectbox(key="wf_a_example_kn-IN")
    assert len(ex_select.options) == len(examples)

    def _metric_pair(app: AppTest) -> tuple[str, str]:
        text = _collect_apptest_text(app)

        def _extract_kpi(label: str) -> str:
            m = re.search(
                r'<div class="ci-kpi-label">'
                + re.escape(label)
                + r'</div><div class="ci-kpi-value">([^<]+)</div>',
                text,
            )
            assert m is not None, f"Missing KPI card for {label!r}"
            return html.unescape(m.group(1)).strip()

        return _extract_kpi("Top Intent"), _extract_kpi("Raw Top Probability")

    seen_pairs: set[tuple[str | None, str | None]] = set()
    for ex in examples:
        at.selectbox(key="wf_a_example_kn-IN").select(ex.fixture_id).run()
        assert not at.exception
        seen_pairs.add(_metric_pair(at))
    assert len(seen_pairs) >= 3, f"Expected distinct Top Intent / Raw Top Probability values across examples, got {seen_pairs!r}"

    # Entering custom unmatched text must trigger explicit honesty notice
    at.text_area(key="wf_a_text_kn-IN").set_value(
        "Unmatched custom sentence for public fixture honesty check"
    ).run()
    assert not at.exception
    custom_rendered = _collect_apptest_text(at)
    assert "Custom text not scored — Public Fixture-Only Demo" in custom_rendered


def test_language_lab_missing_vs_tampered_distinction(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
):
    missing_att = tmp_path / "does_not_exist.jsonl"
    monkeypatch.setattr(cpv, "_DEFAULT_ATTEMPTS_PATH", missing_att)

    at_missing = _run_app()
    at_missing.button(key="sidebar_nav_language_lab").click().run()
    assert not at_missing.exception
    assert not at_missing.error
    rendered_missing = _collect_apptest_text(at_missing)
    assert "Private pilot evidence not included in public checkout" in rendered_missing
    assert "MISSING" in rendered_missing
    assert "CP17-V Audit Status:" not in rendered_missing

    tampered_att = tmp_path / "tampered.jsonl"
    tampered_att.write_text('{"dup": 1, "dup": 2}\n', encoding="utf-8")
    monkeypatch.setattr(cpv, "_DEFAULT_ATTEMPTS_PATH", tampered_att)

    at_tampered = _run_app()
    at_tampered.button(key="sidebar_nav_language_lab").click().run()
    assert not at_tampered.exception
    assert len(at_tampered.error) >= 1
    assert any("DIGEST_MISMATCH" in str(e.value) for e in at_tampered.error)
    rendered_tampered = _collect_apptest_text(at_tampered)
    assert "CP17-V Audit Status:" not in rendered_tampered


def test_observatory_cross_tab_navigation_buttons():
    at = _run_app()
    at.button(key="sidebar_nav_language_lab").click().run()
    assert not at.exception
    assert at.session_state["workspace_tab"] == "Language lab"

    at.button(key="obs_open_evidence_btn").click().run()
    assert not at.exception
    assert at.session_state["workspace_tab"] == "Evidence & policy"

    at.button(key="obs_return_to_analysis_btn").click().run()
    assert not at.exception
    assert at.session_state["workspace_tab"] == "Text"


def _wcag_relative_luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    rgb = [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]

    def _chan(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (_chan(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _wcag_contrast_ratio(fg: str, bg: str) -> float:
    l1 = _wcag_relative_luminance(fg)
    l2 = _wcag_relative_luminance(bg)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def test_a11y_muted_contrast_and_44px_targets():
    muted_hex = COLORS["muted"]
    assert muted_hex.upper() == "#5A6277"
    assert _wcag_contrast_ratio(muted_hex, "#FFFFFF") >= 4.5
    assert _wcag_contrast_ratio(muted_hex, "#FAFBFE") >= 4.5

    css = build_theme_css()
    assert re.search(
        r'\[data-baseweb="tab"\][^{]*\{[^}]*min-height:\s*44px',
        css,
        re.S,
    ), 'Expected min-height: 44px on [data-baseweb="tab"]'
    assert re.search(
        r'\.ci-nav-active \+ div button,\s*\.ci-nav-default \+ div button\s*\{[^}]*min-height:\s*44px',
        css,
        re.S,
    ), "Expected min-height: 44px on sidebar nav buttons"
    assert ".ci-nav-active-marker" not in css
