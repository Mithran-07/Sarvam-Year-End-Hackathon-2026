"""Focused CP30-R2 tests for advanced_workspace.py and observatory_views.py.

Covers:
- V-07: Fail-closed error boundaries in advanced_workspace policy expander, tab render calls,
  and observatory_views F/G/H (0 raw tracebacks, 0 fabricated certification).
- V-05: Persistent ``cp30_taxonomy_id`` mirrored from ``global_taxonomy`` across nav roundtrips.
- V-16: Bidirectional Home <-> Advanced language sync (no snap to kn-IN), persistent
  ``cp30_advanced_tab`` across nav roundtrips, and explicit language/taxonomy header on
  the policy comparison expander.
- V-18: Dynamic ``APPROVED_PLAN_SHA256``, ``PRODUCT_REGISTRY``, and ``APP_LANGUAGES`` derivation
  in observatory_views (CP31-safe).
- V-24: Taxonomy-aware Tab 6 (``render_workflow_g``) bundle binding.
"""

from __future__ import annotations

import json
import pathlib
from unittest.mock import patch

import pytest
from streamlit.testing.v1 import AppTest

from conformaindic.data.taxonomy import TAXONOMY_ID_INTENTS_60, TAXONOMY_ID_SCENARIOS_18
from conformaindic.integrations.common import ProductStatus
from conformaindic.integrations.registry import PRODUCT_REGISTRY
from conformaindic.science import p0_evidence
from conformaindic.ui import advanced_workspace, observatory_views

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
APP_PATH = str(REPO_ROOT / "src" / "conformaindic" / "app.py")


def _collect_text(at: AppTest) -> str:
    parts: list[str] = []
    for attr in (
        "subheader",
        "header",
        "title",
        "markdown",
        "caption",
        "text",
        "write",
        "info",
        "warning",
        "error",
        "success",
    ):
        for el in getattr(at, attr, ()):
            parts.append(str(getattr(el, "value", "")))
    for el in getattr(at, "expander", ()):
        parts.append(str(getattr(el, "label", "")))
    for el in getattr(at, "json", ()):
        parts.append(str(getattr(el, "value", "")))
    return "\n".join(parts)


def _enter_advanced(at: AppTest | None = None) -> AppTest:
    app = at or AppTest.from_file(APP_PATH, default_timeout=30)
    if at is None:
        app.run()
        assert not app.exception
    app.button(key="nav_advanced").click().run()
    assert not app.exception
    return app


# ---------------------------------------------------------------------------
# V-07: Fail-closed error boundaries (0 raw tracebacks)
# ---------------------------------------------------------------------------


def _app_policy_expander() -> None:
    from conformaindic.ui.advanced_workspace import _render_policy_comparison_expander

    _render_policy_comparison_expander("ta-IN", "massive-1.1-scenarios-18")


def _app_workflow_f_bad_loader() -> None:
    from conformaindic.ui.observatory_views import render_workflow_f

    def _bad():
        raise OSError("pilot disk failure")

    render_workflow_f(load_cached_pilot_view_fn=_bad)


def _app_workflow_f() -> None:
    from conformaindic.ui.observatory_views import render_workflow_f

    render_workflow_f()


def _app_workflow_g() -> None:
    from conformaindic.ui.observatory_views import render_workflow_g

    render_workflow_g()


def _app_workflow_g_18() -> None:
    import streamlit as st
    from conformaindic.ui.observatory_views import render_workflow_g

    st.session_state["cp30_taxonomy_id"] = "massive-1.1-scenarios-18"
    render_workflow_g()


def _app_workflow_g_60() -> None:
    import streamlit as st
    from conformaindic.ui.observatory_views import render_workflow_g

    st.session_state["cp30_taxonomy_id"] = "massive-1.1-intents-60"
    render_workflow_g()


def _app_readiness_tab() -> None:
    from conformaindic.ui.observatory_views import render_readiness_tab

    render_readiness_tab()


def test_v07_policy_comparison_expander_catches_backend_exception(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _boom(**_kwargs):
        raise RuntimeError("injected policy expander failure")

    monkeypatch.setattr(advanced_workspace, "run_workbench", _boom)

    at = AppTest.from_function(_app_policy_expander, default_timeout=30)
    at.run()
    assert not at.exception
    assert len(at.error) == 1
    msg = str(at.error[0].value)
    assert "failed closed" in msg.lower()
    assert "no certification" in msg.lower()
    assert "offline error" in msg
    assert "RuntimeError" not in msg
    assert "injected policy expander failure" not in msg
    assert "Traceback" not in msg


def test_v07_advanced_workspace_catches_tab_render_exception(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _boom(_taxonomy_id, navigate_to=None):
        raise ValueError("ACCEPT unsupported in dictation")

    monkeypatch.setattr(advanced_workspace, "render_workflow_e", _boom)
    at = _enter_advanced()
    assert not at.exception
    assert any("Review + Dictate workbench" in str(e.value) for e in at.error)
    assert any("failed closed" in str(e.value).lower() for e in at.error)
    assert len(at.tabs) == 8


def test_v07_workflow_f_catches_pilot_and_synthetic_exceptions() -> None:
    def _boom_synth():
        raise RuntimeError("synthetic dashboard failure")

    at_loader = AppTest.from_function(_app_workflow_f_bad_loader, default_timeout=30)
    at_loader.run()
    assert not at_loader.exception
    assert any("cached pilot summary" in str(e.value).lower() for e in at_loader.error)

    with patch.object(observatory_views, "run_synthetic_evaluation_dashboard", side_effect=_boom_synth):
        at_synth = AppTest.from_function(_app_workflow_f, default_timeout=30)
        at_synth.run()
    assert not at_synth.exception
    assert any("synthetic research observatory" in str(e.value).lower() for e in at_synth.error)


def test_v07_workflow_g_catches_bundle_and_tamper_exceptions() -> None:
    with patch.object(
        observatory_views,
        "build_default_artifact_bundle",
        side_effect=RuntimeError("bundle corrupt"),
    ):
        at_bundle = AppTest.from_function(_app_workflow_g, default_timeout=30)
        at_bundle.run()
    assert not at_bundle.exception
    assert len(at_bundle.error) == 1
    assert "evidence & verification bundle" in str(at_bundle.error[0].value).lower()
    assert "failed closed" in str(at_bundle.error[0].value).lower()
    # Must return cleanly rather than rendering partial/fake green rows
    assert "Input provenance" not in _collect_text(at_bundle)

    with patch.object(
        observatory_views,
        "run_tamper_verification_scenarios",
        side_effect=RuntimeError("tamper check failed"),
    ):
        at_tamper = AppTest.from_function(_app_workflow_g, default_timeout=30)
        at_tamper.run()
    assert not at_tamper.exception
    assert any("tamper detection matrix" in str(e.value).lower() for e in at_tamper.error)


def test_v07_readiness_tab_catches_registry_exception() -> None:
    with patch.object(
        observatory_views,
        "language_capability_matrix_rows",
        side_effect=RuntimeError("capability matrix boom"),
    ):
        at = AppTest.from_function(_app_readiness_tab, default_timeout=30)
        at.run()
    assert not at.exception
    assert len(at.error) == 1
    assert "product readiness registry" in str(at.error[0].value).lower()
    assert "failed closed" in str(at.error[0].value).lower()


# ---------------------------------------------------------------------------
# V-05 & V-16: Taxonomy, Language, Tab persistence & Policy expander header
# ---------------------------------------------------------------------------


def test_v05_taxonomy_persists_across_nav_roundtrip() -> None:
    at = _enter_advanced()
    assert at.session_state["cp30_taxonomy_id"] == TAXONOMY_ID_SCENARIOS_18
    at.radio(key="global_taxonomy").set_value(TAXONOMY_ID_INTENTS_60).run()
    assert not at.exception
    assert at.session_state["cp30_taxonomy_id"] == TAXONOMY_ID_INTENTS_60

    # Roundtrip Home -> Advanced (global_taxonomy gets GC'd on Home!)
    at.button(key="nav_home").click().run()
    assert not at.exception
    at.button(key="nav_advanced").click().run()
    assert not at.exception
    assert at.session_state["cp30_taxonomy_id"] == TAXONOMY_ID_INTENTS_60
    assert at.radio(key="global_taxonomy").value == TAXONOMY_ID_INTENTS_60


def test_v16_home_to_advanced_language_sync_and_reverse_mirror() -> None:
    # Fresh Home defaults to Tamil (ta-IN) -> Advanced MUST stay ta-IN (no snap to kn-IN)
    at = _enter_advanced()
    assert at.session_state["cp30_language_code"] == "ta-IN"
    for key in ("wf_a_lang", "wf_b_lang", "wf_c_lang", "wf_d_lang", "wf_e_lang"):
        assert at.selectbox(key=key).value == "ta-IN", f"{key} snapped away from ta-IN"

    # Policy expander header explicitly reflects active language & taxonomy
    expander_labels = [str(e.label) for e in at.expander]
    assert any(
        "Policy comparison" in lbl and "ta-IN" in lbl and "18 scenarios" in lbl
        for lbl in expander_labels
    )

    # Switch Home language to Hindi (hi-IN) -> Advanced follows hi-IN
    at.button(key="nav_home").click().run()
    at.selectbox(key="cp30_language_select").select("hi-IN").run()
    assert at.session_state["cp30_language_code"] == "hi-IN"
    at.button(key="nav_advanced").click().run()
    assert not at.exception
    for key in ("wf_a_lang", "wf_b_lang", "wf_c_lang", "wf_d_lang", "wf_e_lang"):
        assert at.selectbox(key=key).value == "hi-IN"

    # Switch language inside Advanced -> mirrors back to cp30_language_code & expander header
    at.selectbox(key="wf_a_lang").select("ml-IN").run()
    assert not at.exception
    assert at.session_state["cp30_language_code"] == "ml-IN"
    for key in ("wf_b_lang", "wf_c_lang", "wf_d_lang", "wf_e_lang"):
        assert at.selectbox(key=key).value == "ml-IN"
    expander_labels = [str(e.label) for e in at.expander]
    assert any(
        "Policy comparison" in lbl and "ml-IN" in lbl and "18 scenarios" in lbl
        for lbl in expander_labels
    )

    # Also updates header when switching taxonomy to 60 intents
    at.radio(key="global_taxonomy").set_value(TAXONOMY_ID_INTENTS_60).run()
    assert not at.exception
    expander_labels = [str(e.label) for e in at.expander]
    assert any(
        "Policy comparison" in lbl and "ml-IN" in lbl and "60 intents" in lbl
        for lbl in expander_labels
    )


def test_v16_advanced_tab_persists_across_nav_roundtrip() -> None:
    at = _enter_advanced()
    at.button(key="sidebar_nav_evidence_and_policy").click().run()
    assert not at.exception
    assert at.session_state["cp30_advanced_tab"] == "Evidence & policy"
    assert at.session_state["workspace_tab"] == "Evidence & policy"

    # Leave Advanced -> return -> must stay on Evidence & policy (NOT reset to Text)
    at.button(key="nav_home").click().run()
    assert not at.exception
    at.button(key="nav_advanced").click().run()
    assert not at.exception
    assert at.session_state["cp30_advanced_tab"] == "Evidence & policy"
    assert at.session_state["workspace_tab"] == "Evidence & policy"


# ---------------------------------------------------------------------------
# V-18 & V-24: Dynamic registries & taxonomy-aware Tab 6
# ---------------------------------------------------------------------------


def test_v18_dynamic_plan_approval_and_product_registry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_sha = "a" * 64
    monkeypatch.setattr(p0_evidence, "APPROVED_PLAN_SHA256", fake_sha)

    extra_product = ProductStatus(
        product_id="content-studio",
        display_name="Content Studio",
        role="Mock CP31 readiness entry",
        endpoint="POST /v2/content-studio",
        model_id="content-studio-v1",
        auth_error_statuses="403",
        pricing_summary="Offline test",
        supported_languages="11 locales",
        adapter_status="OFFLINE_ADAPTER_VERIFIED",
        live_verification_status="LIVE_SMOKE_VERIFIED",
        live_calls_executed=0,
        eligibility_note="Synthetic test row only.",
        docs_url="https://docs.sarvam.ai",
    )
    monkeypatch.setattr(
        observatory_views,
        "PRODUCT_REGISTRY",
        (*PRODUCT_REGISTRY, extra_product),
    )

    at = _enter_advanced()
    rendered = _collect_text(at)
    # Dynamic plan digest reflected without fabricating certification
    assert "aaaaaaaaaaaa…" in rendered
    assert "Approved (replay required)" in rendered
    assert "Plan approved (replay pending)" in rendered
    assert "Certified languages" in rendered
    # Dynamic product registry count updated from 7/7 -> 8/8
    assert "8/8" in rendered
    assert "8-product evidence status" in rendered
    assert "Content Studio" in rendered
    assert "0/8" not in rendered


def test_v18_v24_workflow_g_respects_active_taxonomy() -> None:
    at_18 = AppTest.from_function(_app_workflow_g_18, default_timeout=30)
    at_18.run()
    assert not at_18.exception
    txt_18 = _collect_text(at_18)
    assert "MASSIVE 1.1 · 18 scenarios" in txt_18
    assert "Full 18-option canonical vector check" in txt_18
    assert '"taxonomy_id": "massive-1.1-scenarios-18"' in txt_18 or any(
        isinstance(json.loads(el.value) if isinstance(el.value, str) else el.value, dict)
        and (json.loads(el.value) if isinstance(el.value, str) else el.value).get("taxonomy_id")
        == TAXONOMY_ID_SCENARIOS_18
        for el in at_18.json
    )

    at_60 = AppTest.from_function(_app_workflow_g_60, default_timeout=30)
    at_60.run()
    assert not at_60.exception
    txt_60 = _collect_text(at_60)
    assert "MASSIVE 1.1 · 60 intents" in txt_60
    assert "Full 60-option canonical vector check" in txt_60
    assert any(
        isinstance(json.loads(el.value) if isinstance(el.value, str) else el.value, dict)
        and (json.loads(el.value) if isinstance(el.value, str) else el.value).get("taxonomy_id")
        == TAXONOMY_ID_INTENTS_60
        for el in at_60.json
    )
