"""ConformaIndic — Reliability Command Center (CP18).

Local offline Streamlit workbench implementing the approved Figma design system
(`kIIQmzEUWju0AhETA3mZ62`, page `0:1`) across all eight preserved workflows:
Text, Speech, Document, Translate, Review + Dictate, Language lab,
Evidence & policy, and Product readiness.

Run locally with:
    PYTHONPATH=src streamlit run src/conformaindic/app.py

Zero live API calls are executed by this interface. Every offline fixture and
synthetic demonstration is explicitly labeled and separated from empirical
live metrics (`Not measured`).
"""

from __future__ import annotations

import streamlit as st

from conformaindic.data.cached_pilot_view import load_cached_pilot_view
from conformaindic.data.languages import EXPLORATORY_LANGUAGE_CODES, PRIMARY_LANGUAGE_CODES
from conformaindic.data.taxonomy import (
    TAXONOMY_ID_INTENTS_60,
    TAXONOMY_ID_SCENARIOS_18,
)
from conformaindic.ui import (
    TAB_LABELS,
    WORKSPACE_GROUPS,
    active_workspace_for_tab,
    inject_theme,
    render_page_header,
    render_sidebar_brand,
    render_sidebar_mode_card,
    render_topbar,
)
from conformaindic.ui.observatory_views import (
    render_readiness_tab,
    render_workflow_f,
    render_workflow_g,
)
from conformaindic.ui.workbench_views import (
    render_workflow_a,
    render_workflow_b,
    render_workflow_c,
    render_workflow_d,
    render_workflow_e,
)


def _navigate_to(tab_label: str) -> None:
    """Switch the active Streamlit tab and keep sidebar/header state synchronized."""
    if tab_label in TAB_LABELS:
        st.session_state["workspace_tab"] = tab_label


def _render_sidebar(active_workspace_label: str) -> str:
    """Render the Figma 236px light sidebar with 4 workspace areas and mode card."""
    with st.sidebar:
        render_sidebar_brand()
        for ws in WORKSPACE_GROUPS:
            label, target_tab, _members, _bc, _pt, _ps = ws
            is_active = label == active_workspace_label
            marker_cls = "ci-nav-active" if is_active else "ci-nav-default"
            st.markdown(f'<div class="{marker_cls}"></div>', unsafe_allow_html=True)
            st.button(
                label,
                key=f"sidebar_nav_{label.lower().replace(' ', '_').replace('&', 'and')}",
                use_container_width=True,
                on_click=_navigate_to,
                args=(target_tab,),
            )

        st.divider()
        taxonomy_id = st.radio(
            "Version-bound taxonomy",
            options=[TAXONOMY_ID_SCENARIOS_18, TAXONOMY_ID_INTENTS_60],
            format_func=lambda t: (
                "18 Scenarios (Day 1 demo)"
                if t == TAXONOMY_ID_SCENARIOS_18
                else "60 Intents (Frozen P0 spec)"
            ),
            key="global_taxonomy",
        )
        st.divider()
        render_sidebar_mode_card()
        st.caption(
            f"Primary P0 ({len(PRIMARY_LANGUAGE_CODES)}): "
            f"{', '.join(PRIMARY_LANGUAGE_CODES)}"
        )
        st.caption(
            f"Exploratory ({len(EXPLORATORY_LANGUAGE_CODES)}): "
            f"{', '.join(EXPLORATORY_LANGUAGE_CODES)}"
        )
    return taxonomy_id


def main() -> None:
    st.set_page_config(
        page_title="ConformaIndic — Reliability Command Center",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_theme()

    if st.session_state.get("workspace_tab") not in TAB_LABELS:
        st.session_state["workspace_tab"] = TAB_LABELS[0]
    current_tab = str(st.session_state["workspace_tab"])
    ws = active_workspace_for_tab(current_tab)

    taxonomy_id = _render_sidebar(ws["label"])

    render_topbar(ws["breadcrumb"], cert_label="Certification off")
    render_page_header(ws["page_title"], ws["page_subtitle"])

    tabs = st.tabs(TAB_LABELS, key="workspace_tab", on_change="rerun")
    with tabs[0]:
        render_workflow_a(taxonomy_id, navigate_to=_navigate_to)
    with tabs[1]:
        render_workflow_b(taxonomy_id, navigate_to=_navigate_to)
    with tabs[2]:
        render_workflow_c(taxonomy_id, navigate_to=_navigate_to)
    with tabs[3]:
        render_workflow_d(taxonomy_id, navigate_to=_navigate_to)
    with tabs[4]:
        render_workflow_e(taxonomy_id, navigate_to=_navigate_to)
    with tabs[5]:
        render_workflow_f(
            load_cached_pilot_view_fn=load_cached_pilot_view,
            navigate_to=_navigate_to,
        )
    with tabs[6]:
        render_workflow_g(navigate_to=_navigate_to)
    with tabs[7]:
        render_readiness_tab(navigate_to=_navigate_to)


if __name__ == "__main__":
    main()
