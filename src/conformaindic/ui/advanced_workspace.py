"""Secondary Advanced Workspace hosting all 8 preserved technical/scientific views.

Zero silent feature removals: every CP18 workbench, observatory, evidence inspector,
and product readiness view remains accessible here behind a secondary route while
keeping the primary homepage uncluttered and user-first.
"""

from __future__ import annotations

from typing import Callable

import pandas as pd
import streamlit as st

from conformaindic.app_service import run_workbench
from conformaindic.data.app_examples import get_curated_fixture_examples
from conformaindic.data.cached_pilot_view import load_cached_pilot_view
from conformaindic.data.languages import (
    APP_LANGUAGES,
    EXPLORATORY_LANGUAGE_CODES,
    PRIMARY_LANGUAGE_CODES,
)
from conformaindic.data.taxonomy import (
    TAXONOMY_ID_INTENTS_60,
    TAXONOMY_ID_SCENARIOS_18,
)
from conformaindic.governance.contracts import DecisionOutcome
from conformaindic.science import p0_evidence
from conformaindic.ui.components import (
    render_page_header,
    render_topbar,
)
from conformaindic.ui.observatory_views import (
    render_readiness_tab,
    render_workflow_f,
    render_workflow_g,
)
from conformaindic.ui.theme import TAB_LABELS, active_workspace_for_tab
from conformaindic.ui.workbench_views import (
    render_workflow_a,
    render_workflow_b,
    render_workflow_c,
    render_workflow_d,
    render_workflow_e,
)

_VALID_TAXONOMIES: tuple[str, ...] = (TAXONOMY_ID_SCENARIOS_18, TAXONOMY_ID_INTENTS_60)
_WF_LANG_KEYS: tuple[str, ...] = (
    "wf_a_lang",
    "wf_b_lang",
    "wf_c_lang",
    "wf_d_lang",
    "wf_e_lang",
)
_TAB_TO_LANG_KEY: dict[str, str] = {
    "Text": "wf_a_lang",
    "Speech": "wf_b_lang",
    "Document": "wf_c_lang",
    "Translate": "wf_d_lang",
    "Review + Dictate": "wf_e_lang",
}
_VALID_ADVANCED_LANGS: frozenset[str] = frozenset(
    [spec.code for spec in APP_LANGUAGES] + ["fr-FR"]
)


def _cb_sync_taxonomy() -> None:
    """Mirror widget-owned ``global_taxonomy`` into persistent ``cp30_taxonomy_id``."""
    chosen = st.session_state.get("global_taxonomy")
    if chosen in _VALID_TAXONOMIES:
        st.session_state["cp30_taxonomy_id"] = chosen


def _cb_sync_tab() -> None:
    """Mirror widget-owned ``workspace_tab`` into persistent ``cp30_advanced_tab``."""
    chosen = st.session_state.get("workspace_tab")
    if chosen in TAB_LABELS:
        st.session_state["cp30_advanced_tab"] = chosen


def _navigate_to(tab_label: str) -> None:
    if tab_label in TAB_LABELS:
        st.session_state["cp30_advanced_tab"] = tab_label
        st.session_state["workspace_tab"] = tab_label


def _resolve_and_sync_taxonomy(incoming_taxonomy_id: str) -> str:
    """Resolve persistent taxonomy across nav roundtrips without widget GC loss."""
    if st.session_state.get("cp30_taxonomy_id") not in _VALID_TAXONOMIES:
        seed = (
            incoming_taxonomy_id
            if incoming_taxonomy_id in _VALID_TAXONOMIES
            else TAXONOMY_ID_SCENARIOS_18
        )
        st.session_state["cp30_taxonomy_id"] = seed
    active_tax = str(st.session_state["cp30_taxonomy_id"])
    if st.session_state.get("global_taxonomy") != active_tax:
        st.session_state["global_taxonomy"] = active_tax
    return active_tax


def _sync_advanced_language(current_tab: str) -> str:
    """Bidirectionally sync Home ``cp30_language_code`` with Advanced ``wf_*_lang`` keys."""
    home_lang = str(st.session_state.get("cp30_language_code") or "ta-IN")
    if home_lang not in _VALID_ADVANCED_LANGS:
        home_lang = "ta-IN"
    last_synced = st.session_state.get("cp30_adv_last_synced_lang")

    changed_adv_lang: str | None = None
    if last_synced in _VALID_ADVANCED_LANGS and home_lang == last_synced:
        active_key = _TAB_TO_LANG_KEY.get(current_tab)
        ordered_keys = (
            (active_key, *(k for k in _WF_LANG_KEYS if k != active_key))
            if active_key
            else _WF_LANG_KEYS
        )
        for key in ordered_keys:
            val = st.session_state.get(key)
            if val in _VALID_ADVANCED_LANGS and val != last_synced:
                changed_adv_lang = str(val)
                break

    active_lang = changed_adv_lang or home_lang
    st.session_state["cp30_language_code"] = active_lang
    st.session_state["cp30_adv_last_synced_lang"] = active_lang
    for key in _WF_LANG_KEYS:
        if st.session_state.get(key) != active_lang:
            st.session_state[key] = active_lang
    return active_lang


def _safe_render_section(section_label: str, fn: Callable[[], None]) -> None:
    """Fail-closed UI error boundary preventing raw tracebacks in Advanced tabs."""
    try:
        fn()
    except Exception:
        st.error(
            f"Unable to render **{section_label}** (offline error). "
            "This view failed closed — no certification or external action was authorized. "
            "Try switching tabs, resetting the request from Home, or selecting another language or taxonomy."
        )


def _render_policy_comparison_expander(language_code: str, taxonomy_id: str) -> None:
    """Compact optional 3-policy comparison table bound to active Advanced language & taxonomy."""
    if language_code == "fr-FR":
        st.info("UNAVAILABLE · No policy comparison for an unsupported locale.")
        return
    tax_short = "18 scenarios" if taxonomy_id == TAXONOMY_ID_SCENARIOS_18 else "60 intents"
    plan_sha = p0_evidence.APPROVED_PLAN_SHA256
    plan_label = f"{plan_sha[:12]}…" if plan_sha and len(plan_sha) > 12 else (plan_sha or "None")
    header = (
        f"Policy comparison (3 curated fixtures · {language_code} · "
        f"{tax_short} · routing-only)"
    )
    with st.expander(header, expanded=False):
        try:
            rows = []
            for fx in get_curated_fixture_examples(language_code):
                wb = run_workbench(
                    input_pathway="text",
                    language_code=language_code,
                    taxonomy_id=taxonomy_id,
                    text_input=fx.utterance,
                    enable_105b_explanation=False,
                    enable_bulbul_audio=False,
                )
                p_top = float(wb.decision.top_probability)
                rows.append(
                    {
                        "Fixture": fx.label,
                        "Top Label": wb.decision.recommended_label or wb.record.top_label,
                        "Raw p_top": f"{p_top:.2f}",
                        "Margin": f"{wb.top_two_margin:.2f}",
                        "Top-1-only": "Routes to top-ranked intent",
                        "Fixed 0.90": (
                            "Routes above threshold" if p_top >= 0.90 else "Abstains below threshold"
                        ),
                        f"ConformaIndic ({wb.decision.outcome.value})": (
                            "Requires human review"
                            if wb.decision.outcome in (DecisionOutcome.REVIEW, DecisionOutcome.ABSTAIN)
                            else "Accept (routing-only)"
                        ),
                        "External Action": "Disabled (False)",
                    }
                )
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
            st.caption(
                f"Active scope: `{language_code}` · `{taxonomy_id}`. "
                "Mandatory REVIEW occurs here because approved empirical calibration and certification "
                f"are absent (APPROVED_PLAN_SHA256 = {plan_label}). External execution is disabled for every policy."
            )
        except Exception:
            st.error(
                f"Unable to build policy comparison for **{language_code}** / **{tax_short}** "
                f"(offline error). This panel failed closed — no certification or external "
                "action was authorized. Try choosing another language or taxonomy and retry."
            )


def render_advanced_workspace(taxonomy_id: str) -> str:
    """Render all 8 preserved technical tabs and research controls."""
    if st.session_state.get("cp30_advanced_tab") not in TAB_LABELS:
        seed_tab = st.session_state.get("workspace_tab")
        st.session_state["cp30_advanced_tab"] = (
            seed_tab if seed_tab in TAB_LABELS else TAB_LABELS[0]
        )
    current_tab = str(st.session_state["cp30_advanced_tab"])
    if st.session_state.get("workspace_tab") != current_tab:
        st.session_state["workspace_tab"] = current_tab

    selected_tax = _resolve_and_sync_taxonomy(taxonomy_id)
    active_lang = _sync_advanced_language(current_tab)

    ws = active_workspace_for_tab(current_tab)
    plan_sha = p0_evidence.APPROVED_PLAN_SHA256
    cert_label = "Certification off" if plan_sha is None else "Plan approved (replay pending)"
    render_topbar(ws["breadcrumb"], cert_label=cert_label)
    render_page_header(ws["page_title"], ws["page_subtitle"])

    q1, q2, q3, q4 = st.columns(4, gap="small")
    quick_nav = [
        (q1, "Analyze", "Text", "sidebar_nav_analyze"),
        (q2, "Language lab", "Language lab", "sidebar_nav_language_lab"),
        (q3, "Evidence & policy", "Evidence & policy", "sidebar_nav_evidence_and_policy"),
        (q4, "Product readiness", "Product readiness", "sidebar_nav_product_readiness"),
    ]
    for col, lbl, target, btn_key in quick_nav:
        with col:
            st.button(
                lbl,
                key=btn_key,
                type="primary" if ws["label"] == lbl else "secondary",
                use_container_width=True,
                on_click=_navigate_to,
                args=(target,),
            )

    c_tax, c_meta = st.columns([1.7, 1.3], gap="small", vertical_alignment="center")
    with c_tax:
        selected_tax = st.radio(
            "Version-bound taxonomy",
            options=list(_VALID_TAXONOMIES),
            format_func=lambda t: (
                "18 Scenarios (Day 1 demo)"
                if t == TAXONOMY_ID_SCENARIOS_18
                else "60 Intents (Frozen P0 spec)"
            ),
            horizontal=True,
            key="global_taxonomy",
            on_change=_cb_sync_taxonomy,
        )
        if selected_tax in _VALID_TAXONOMIES:
            st.session_state["cp30_taxonomy_id"] = selected_tax
    with c_meta:
        st.caption(
            f"Primary P0 ({len(PRIMARY_LANGUAGE_CODES)}): {', '.join(PRIMARY_LANGUAGE_CODES)} · "
            f"Exploratory ({len(EXPLORATORY_LANGUAGE_CODES)}): {', '.join(EXPLORATORY_LANGUAGE_CODES)}"
        )

    tabs = st.tabs(TAB_LABELS, key="workspace_tab", on_change=_cb_sync_tab)
    with tabs[0]:
        _safe_render_section(
            "Text workbench",
            lambda: render_workflow_a(selected_tax, navigate_to=_navigate_to),
        )
    with tabs[1]:
        _safe_render_section(
            "Speech workbench",
            lambda: render_workflow_b(selected_tax, navigate_to=_navigate_to),
        )
    with tabs[2]:
        _safe_render_section(
            "Document workbench",
            lambda: render_workflow_c(selected_tax, navigate_to=_navigate_to),
        )
    with tabs[3]:
        _safe_render_section(
            "Translate workbench",
            lambda: render_workflow_d(selected_tax, navigate_to=_navigate_to),
        )
    with tabs[4]:
        _safe_render_section(
            "Review + Dictate workbench",
            lambda: render_workflow_e(selected_tax, navigate_to=_navigate_to),
        )
    with tabs[5]:
        _safe_render_section(
            "Language lab",
            lambda: render_workflow_f(
                load_cached_pilot_view_fn=load_cached_pilot_view,
                navigate_to=_navigate_to,
            ),
        )
    with tabs[6]:
        _safe_render_section(
            "Evidence & policy",
            lambda: render_workflow_g(
                taxonomy_id=selected_tax,
                navigate_to=_navigate_to,
            ),
        )
        _render_policy_comparison_expander(active_lang, selected_tax)
    with tabs[7]:
        _safe_render_section(
            "Product readiness",
            lambda: render_readiness_tab(navigate_to=_navigate_to),
        )

    return selected_tax
